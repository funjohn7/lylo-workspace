"""Rank optional stops on already assigned driver runs."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
import re

import httpx
from playwright.async_api import async_playwright

from map_capture import BROWSER_CHANNEL, driving_duration

UNAVAILABLE = "没有可验证的新站点路线 / No route could be verified for this stop"


def candidates(roster, plans, nearby, now, departure=None, allow_past=False):
    for driver in roster:
        if not driver["trips"]:
            continue
        current = plans.get(driver["id"], {})
        if "pickup_conflict" in current.get("warnings",[]):
            continue
        if current.get("send_state") in {"sending", "sent", "unknown", "opened", "prepared"}:
            continue
        batches = current.get("batches")
        if not batches:
            grouped = {}
            for trip in sorted(driver["trips"],key=lambda t:(t["at"],t["drop_at"] or "~",t["dropoff"])):
                grouped.setdefault((trip["at"],trip["pickup"]),[]).append(trip["dropoff"])
            batches = [{"at":at,"pickup":origin,"drops":list(dict.fromkeys(stops))}
                       for (at,origin),stops in grouped.items()]
        known = nearby.get(driver["id"], [])
        schedule = sorted({(b["at"],b["pickup"]) for b in batches}
                          | {(entry[0],entry[1]) for entry in known})
        finishes = {}
        for trip in driver["trips"]:
            if trip.get("drop_at"):
                run = (trip["at"],trip["pickup"])
                finishes[run] = max(finishes.get(run, ("","")), (trip["drop_at"],trip["dropoff"]))
        for entry in known:
            if len(entry) == 4 and entry[2]:
                run = (entry[0],entry[1])
                finishes[run] = max(finishes.get(run, ("","")), (entry[2],entry[3]))
        for i,batch in enumerate(batches):
            at = datetime.fromisoformat(batch["at"])
            if (not allow_past and at <= now) or (departure and at != departure) or not batch["drops"]:
                continue
            if any(stamp == batch["at"] and place != batch["pickup"] for stamp,place in schedule):
                continue
            following = next(((time,place) for time,place in schedule if time > batch["at"]),None)
            earlier = next(((time,place) for time,place in reversed(schedule) if time < batch["at"]),None)
            yield driver, batches, i, following, current.get("id"), finishes.get(
                (batch["at"],batch["pickup"])), finishes.get(earlier)



@asynccontextmanager
async def estimator(navigation, road_costs, key):
    """Prefer the configured Routes API, otherwise read public directions estimates."""
    if key:
        async with httpx.AsyncClient(timeout=20) as client:
            matrices = {}
            async def from_matrix(stops):
                places = tuple(sorted(set(stops)))
                if places not in matrices:
                    matrices[places] = asyncio.create_task(road_costs(client,list(places),key))
                costs = await matrices[places]
                return sum(costs[a,b] for a,b in zip(stops,stops[1:]))
            yield from_matrix, "routes"
        return

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel=BROWSER_CHANNEL,headless=True,timeout=15000)
        try:
            context = await browser.new_context(locale="en-SG")
            slots = asyncio.Semaphore(4)
            pending = {}

            async def one(url):
                async with slots:
                    page = await context.new_page()
                    try:
                        return await driving_duration(page,url)
                    finally:
                        await page.close()

            async def from_directions(stops):
                urls = navigation(stops)
                jobs = []
                for url in urls:
                    if url not in pending:
                        pending[url] = asyncio.create_task(one(url))
                    jobs.append(pending[url])
                return sum(await asyncio.gather(*jobs))

            try:
                yield from_directions, "maps"
            finally:
                for task in pending.values():
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*pending.values(),return_exceptions=True)
        finally:
            await browser.close()


async def compare(options, destination, duration, delay_minutes=0):
    delay = timedelta(minutes=delay_minutes)

    def conflict(driver, scheduled, projected, stage):
        return dict(driver=driver["id"], name=driver["name"], scheduled=scheduled.isoformat(),
                    projected=projected.isoformat(), late=(projected-scheduled).total_seconds(),stage=stage)

    async def transfer(origin, destination):
        return 0 if origin.casefold() == destination.casefold() else await duration([origin,destination])

    async def score(driver,batches,index,following,base_id,planned_finish,previous_finish):
        batch = batches[index]
        drops = batch["drops"]
        pickup = batch["pickup"]
        stamp = datetime.fromisoformat(batch["at"])
        suffix = [following[1]] if following else []
        limit = datetime.fromisoformat(following[0]) if following else None

        # An earlier job may already occupy the driver when this pickup is due.
        if previous_finish:
            previous_end = datetime.fromisoformat(previous_finish[0])
            try:
                available = previous_end + delay + timedelta(seconds=await transfer(previous_finish[1],pickup))
            except Exception:
                return [], 1, []
            if available > stamp:
                return [], 0, [conflict(driver,stamp,available,"previous")]

        async def evaluated(stops):
            route = [pickup,*stops]
            check = route + suffix if suffix and suffix[0] != route[-1] else route
            return await duration(check)

        postal = destination.rsplit(" ",1)[-1]
        served = any(re.search(r"(?<![0-9])" + re.escape(postal) + r"(?![0-9])",stop) for stop in drops)
        insertions = [drops] if served else [
            drops[:position]+[destination]+drops[position:] for position in range(len(drops)+1)
        ]
        results = await asyncio.gather(evaluated(drops),*(evaluated(s) for s in insertions),return_exceptions=True)
        if isinstance(results[0],Exception):
            return [], len(insertions), []
        baseline = results[0]
        planned_ready = None
        if planned_finish and following:
            try:
                reposition = await transfer(planned_finish[1],following[1])
            except Exception:
                return [], len(insertions), []
            planned_ready = datetime.fromisoformat(planned_finish[0]) + timedelta(seconds=reposition)
        usable, conflicts = [], []
        failures = 0
        for stops, seconds in zip(insertions,results[1:]):
            if isinstance(seconds,Exception) or not seconds:
                failures += 1
                continue
            extra = seconds-baseline
            projected = stamp + timedelta(seconds=seconds)
            if planned_ready:
                projected = max(projected,planned_ready + timedelta(seconds=max(0,extra)))
            projected += delay
            if limit and projected > limit:
                conflicts.append(conflict(driver,limit,projected,"next"))
                continue
            revised = [dict(b,drops=stops) if i == index else b for i,b in enumerate(batches)]
            usable.append(dict(driver=driver["id"],name=driver["name"],at=batch["at"],pickup=pickup,
                               drops=stops,batches=revised,extra=extra,seconds=seconds,
                               next_pickup=following[0] if following else "",base_id=base_id,
                               projected_next=projected.isoformat() if following else ""))
        return usable, failures, conflicts

    results = await asyncio.gather(*(score(*option) for option in options))
    best = {}
    nearest_conflict = {}
    failed = 0
    for options, errors, conflicts in results:
        failed += errors
        for item in conflicts:
            group = (item["driver"],item["scheduled"],item["stage"])
            if group not in nearest_conflict or item["late"] < nearest_conflict[group]["late"]:
                nearest_conflict[group] = item
        for item in options:
            identity = item["driver"]
            ranking = (item["extra"],item["seconds"],item["at"],item["driver"])
            if identity not in best or ranking < best[identity][0]:
                best[identity] = ranking,item
    return [pair[1] for pair in sorted(best.values())], failed, sorted(
        nearest_conflict.values(),key=lambda item:(item["scheduled"],item["late"],item["name"]))
