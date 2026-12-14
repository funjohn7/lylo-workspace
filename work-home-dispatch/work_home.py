"""Work to Home dispatch planning using the operator's Morpheus session."""
import asyncio
from collections import defaultdict
from contextlib import suppress
from datetime import datetime, timedelta
from functools import lru_cache
import os
import re
from typing import Optional
from urllib.parse import urlencode, urljoin, urlsplit

import httpx
from fastapi import File, Request, UploadFile
from fastapi.responses import Response
from playwright.async_api import Error as BrowserError, expect
from playwright.async_api import TimeoutError as BrowserTimeout
from pydantic import BaseModel, Field

from autoentry import morpheus as mor
import driver_contacts
import dropoff
from map_capture import BROWSER_CHANNEL

SERVICE = os.getenv("MORPHEUS_SERVICE_PREFIX", "").strip()
BOARD = mor.ORIGIN + "/v2/service_sessions?" + urlencode(mor.SCOPE)
DRIVERS = mor.ORIGIN + "/v2/drivers?" + urlencode(mor.SCOPE)
DRIVER_SUFFIX = re.compile(r"\(([^()]+)\)\s*$")
BOOKING_API = "https://swatbiz.swatrider.com/v1/bs/pickups/live"


def require_morpheus_config():
    if not SERVICE or not all(mor.SCOPE.values()):
        raise ValueError("请先配置 Morpheus 项目、组织和服务 / Configure the Morpheus project, organization and service first")


async def table_rows(page, columns):
    tables = page.locator("table:visible")
    for table in await tables.all():
        rows = await table.evaluate(r"""(table, names) => {
            const cols = [...(table.tHead?.rows[0]?.cells || [])].map(c => c.innerText.trim().split('\n')[0]);
            if (!names.every(n => cols.includes(n))) return null;
            return [...(table.tBodies[0]?.rows || [])].map(r =>
                Object.fromEntries(names.map(n => [n, r.cells[cols.indexOf(n)]?.innerText.trim() || ''])));
        }""", columns)
        if rows is not None:
            return rows
    raise ValueError("找不到 Morpheus 所需的数据列 / Required Morpheus columns are missing")


async def paged(page, columns, settle=0):
    previous = None
    while True:
        bounds = await mor.pager(page)
        if not bounds[2]:
            return
        if previous and (bounds[0] != previous[1] + 1 or bounds[2] != previous[2]):
            raise ValueError("Morpheus 列表已变化，请重新读取 / Morpheus list changed. Reload it.")
        await expect(page.locator("table:visible tbody > tr")).to_have_count(bounds[1] - bounds[0] + 1, timeout=15000)
        records = await table_rows(page, columns)
        if len(records) != bounds[1] - bounds[0] + 1:
            raise ValueError("Morpheus 列表已变化，请重新读取 / Morpheus list changed. Reload it.")
        yield records
        if bounds[1] >= bounds[2]:
            return
        previous = bounds
        await mor.advance(page, bounds)
        if settle:
            # The Drivers directory still reconciles its row query after rendering the new range.
            await asyncio.sleep(settle)


def timestamp(value):
    if not value or value.startswith("0001-01-01"):
        return None
    normalized = re.sub(r"\.(\d+)", lambda match: "." + match[1].ljust(6, "0")[:6], value)
    moment = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    if moment.tzinfo is None:
        raise ValueError("Morpheus 时间缺少时区 / Morpheus timestamp is missing its timezone")
    return moment.astimezone(mor.SG)


async def booking_records(page, url):
    # Read the first-party response requested by Morpheus in the authorized
    # browser session. Session credentials stay inside the browser.
    def is_booking_response(response):
        return response.url.partition("?")[0] == BOOKING_API and response.request.method == "GET"

    try:
        async with page.expect_response(is_booking_response, timeout=20000) as incoming:
            await mor.goto(page, url)
        response = await incoming.value
    except BrowserTimeout:
        raise ValueError("未收到 Morpheus 行程接口的响应 / No response from the Morpheus trips API") from None
    if response.status in (401, 403):
        raise ValueError("Morpheus 会话需要重新授权 / Morpheus session needs authorization")
    if not response.ok:
        raise ValueError(f"Morpheus trips API HTTP {response.status}")
    data = (await response.json())["data"]
    records, meta = data["pickups"], data["pickups_meta"]
    if not isinstance(records, list) or meta["count"] != len(records):
        raise ValueError("Morpheus 行程接口返回不完整 / Morpheus returned an incomplete trips page")
    if len({row["id"] for row in records}) != len(records):
        raise ValueError("Morpheus 行程接口返回重复记录 / Morpheus returned duplicate trips")
    return records


def clean(value):
    return value if value.strip(" -–—") and value.casefold() not in {"unassigned", "n/a"} else ""


async def session_urls(page, start):
    await mor.goto(page, BOARD)
    dates = {start.date(), (start + timedelta(hours=3)).date(), start.date() - timedelta(days=1)}
    checked = set()
    for past in (False, True):
        if past:
            if min(dates) > mor.now().date():
                break
            current = await page.locator("table:visible tbody").all_text_contents()
            await page.get_by_text("Past", exact=True).click()
            if any(text.strip() for text in current):
                await page.wait_for_function(
                    """previous => JSON.stringify([...document.querySelectorAll('table tbody')]
                        .filter(el => el.offsetWidth).map(el => el.textContent)) !== JSON.stringify(previous)""",
                    arg=current, timeout=15000)
        async for rows in paged(page, ("Date", "Service", "Bookings")):
            buttons = page.get_by_role("button", name="more_vert", exact=True)
            for index, row in enumerate(rows):
                if (not row["Service"].startswith(SERVICE) or mor.day(row["Date"]) not in dates
                        or row["Bookings"] in {"", "0"}):
                    continue
                await buttons.nth(index).click()
                link = page.get_by_role("link", name="View", exact=True)
                parts = urlsplit(urljoin(mor.ORIGIN, await link.get_attribute("href")))
                await link.press("Escape")
                if await link.is_visible():
                    await page.locator("body").dispatch_event("click")
                await link.wait_for(state="hidden", timeout=3000)
                if parts.netloc != urlsplit(mor.ORIGIN).netloc or not re.fullmatch(
                        f"/v2/service_sessions/{mor.UUID}/pickups/?", parts.path):
                    raise ValueError("Morpheus 场次链接已变化 / Morpheus session link changed")
                if parts.path not in checked:
                    checked.add(parts.path)
                    yield mor.ORIGIN + parts.path + "?" + urlencode(mor.SCOPE)
            if past and rows and all(mor.day(row["Date"]) < min(dates) for row in rows):
                break


async def read_window(browser, start, nearby=None):
    if not browser.context or not browser.context.pages:
        raise ValueError("请在专用窗口登录 Morpheus")
    created = []
    trips = defaultdict(list)
    display_names = {}
    excluded = 0
    sessions = 0
    historical = start + timedelta(hours=1) <= mor.now()
    try:
        for _ in range(2):
            created.append(await browser.context.new_page())
        listing, details = created
        if not re.fullmatch(r"/v2/service_sessions/?", urlsplit(browser.page.url).path):
            raise ValueError("Morpheus 会话需要重新授权 / Morpheus session needs authorization")
        async for url in session_urls(listing, start):
            sessions += 1
            for row in await booking_records(details, url):
                completed = row["state"].casefold() == "completed"
                if ((mor.FINAL.search(row["state"]) and not (historical and completed))
                        or timestamp(row.get("cancel_time"))):
                    continue
                pickup = timestamp(row.get("departure_time") or row.get("offer_pickup_time"))
                if not pickup or not start - timedelta(hours=2) <= pickup < start + timedelta(hours=3):
                    continue
                within = start <= pickup < start + timedelta(hours=1)
                driver = clean(row.get("driver_name") or "")
                username = clean(row.get("driver_username") or "")
                origin = clean(row.get("pickup_location_name") or row.get("offer_pickup_location") or "")
                destination = clean(row.get("dropoff_location_name") or row.get("offer_dropoff_location") or "")
                if not driver or not origin or not destination:
                    excluded += int(within)
                    continue
                suffix = DRIVER_SUFFIX.search(driver)
                driver_key = suffix[1].strip() if suffix else username
                ident = "driver:" + driver_key.casefold() if driver_key else "name:" + driver.casefold()
                drop = timestamp(row.get("offer_dropoff_time") or row.get("estimated_destination_time"))
                if nearby is not None:
                    nearby.setdefault(ident, set()).add((pickup.isoformat(),origin,drop.isoformat() if drop else "",destination))
                if not within:
                    continue
                display_names[ident] = driver
                trips[ident].append(dict(pickup=origin, dropoff=destination,
                                        at=pickup.isoformat(), drop_at=drop.isoformat() if drop else "",
                                        completed=completed,
                                        plate=clean(row.get("vehicle_number") or "")))
        directory = defaultdict(list)
        await mor.goto(details, DRIVERS)
        await details.bring_to_front()
        drivers_tab = details.get_by_text("Drivers", exact=True)
        driver_header = details.get_by_role("columnheader", name="Driver ID", exact=True)
        for _ in range(2):
            await drivers_tab.click()
            try:
                await driver_header.wait_for(timeout=4500)
                break
            except BrowserTimeout:
                continue
        await driver_header.wait_for(timeout=4500)
        # The directory initializes its search filter asynchronously when the tab mounts.
        await asyncio.sleep(1.5)
        async for records in paged(details, ("Name", "Driver ID", "Mobile"), settle=0.65):
            for row in records:
                if row["Name"]:
                    driver_id = row["Driver ID"].casefold()
                    ident = "driver:" + driver_id if driver_id else "name:" + row["Name"].casefold()
                    directory[ident].append(row)
        roster = []
        for ident, records in directory.items():
            row = records[0]
            roster.append(dict(id=ident, name=row["Name"], phone=mor.mobile(row["Mobile"]) if len(records) == 1 else "",
                               trips=trips.pop(ident, []), ambiguous=len(records) != 1))
        for ident, items in trips.items():
            roster.append(dict(id=ident, name=display_names[ident], phone="", trips=items, ambiguous=True, unlisted=True))
        roster.sort(key=lambda row: (not row["trips"], row["name"].casefold()))
        return roster, excluded, sessions
    finally:
        for page in created:
            await page.close()


def google_address(address):
    return address if "singapore" in address.casefold() else address + ", Singapore"


def navigation(stops):
    links = []
    for start in range(0, len(stops) - 1, 4):
        segment = stops[start:start + 5]
        addresses = [google_address(stop) for stop in segment]
        query = dict(api=1, origin=addresses[0], destination=addresses[-1], travelmode="driving")
        if len(segment) > 2:
            query["waypoints"] = "|".join(addresses[1:-1])
        links.append("https://www.google.com/maps/dir/?" + urlencode(query))
    return links


def order_drops(origin, destinations, next_origin, costs):
    """Open route; include travel to the next pickup in the objective when known."""
    if len(destinations) > 11:
        remaining = set(destinations)
        ordered = []
        while remaining:
            origin = min(remaining, key=lambda stop: (costs[origin, stop], stop))
            ordered.append(origin)
            remaining.remove(origin)
        return ordered

    @lru_cache(maxsize=None)
    def shortest(last, mask):
        if not mask:
            return (costs[last, next_origin] if next_origin else 0), ()
        return min((costs[last, stop] + result[0], (stop,) + result[1])
                   for i, stop in enumerate(destinations) if mask & (1 << i)
                   for result in (shortest(stop, mask ^ (1 << i)),))

    return list(shortest(origin, (1 << len(destinations)) - 1)[1])


async def road_costs(client, places, key):
    if len(places) > 25:
        raise ValueError("站点超过路线矩阵限制 / Too many stops for the route matrix")
    points = [{"waypoint": {"address": google_address(address)}}
              for address in places]
    response = await client.post("https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix",
                                 headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask":
                                          "originIndex,destinationIndex,status,condition,duration"},
                                 json={"origins": points, "destinations": points, "travelMode": "DRIVE",
                                       "routingPreference": "TRAFFIC_AWARE"})
    response.raise_for_status()
    costs = {(place, place): 0 for place in places}
    for item in response.json():
        if item.get("condition") == "ROUTE_EXISTS" and not item.get("status", {}).get("code"):
            origin = places[item.get("originIndex", 0)]
            destination = places[item.get("destinationIndex", 0)]
            costs[origin, destination] = float(item["duration"].rstrip("s"))
    if len(costs) != len(places) ** 2:
        raise ValueError("Google 无法计算部分站点 / Google could not route some stops")
    return costs


async def route_shape(client, stops, key):
    waypoints = [{"address": google_address(stop)} for stop in stops]
    response = await client.post(
        "https://routes.googleapis.com/directions/v2:computeRoutes",
        headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": "routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline"},
        json={"origin": waypoints[0], "destination": waypoints[-1], "intermediates": waypoints[1:-1],
              "travelMode": "DRIVE", "routingPreference": "TRAFFIC_AWARE"},
    )
    response.raise_for_status()
    routes = response.json().get("routes", [])
    if not routes:
        raise ValueError("Google Maps 无法绘制路线 / Google Maps could not calculate the route")
    result = routes[0]
    return {"meters": result["distanceMeters"], "seconds": float(result["duration"].rstrip("s")),
            "polyline": result.get("polyline", {}).get("encodedPolyline", "")}


async def plan(trips, client, key, nearby=(), delay_minutes=10):
    groups = defaultdict(list)
    for trip in trips:
        groups[trip["at"], trip["pickup"]].append(trip)
    known = set(nearby)
    known.update((t["at"], t["pickup"], t["drop_at"], t["dropoff"]) for t in trips)
    schedule = sorted({(at, pickup) for at, pickup, _, _ in known})
    finishes = {}
    for at, pickup, drop_at, dropoff in known:
        if drop_at and drop_at >= at:
            run = (at, pickup)
            finishes[run] = max(finishes.get(run, ("", "")), (drop_at, dropoff))
    relevant = set(groups)
    for before, after in zip(schedule, schedule[1:]):
        if before in groups or after in groups:
            relevant.update((before, after))
    places = sorted({t[field] for t in trips for field in ("pickup", "dropoff")}
                    | {run[1] for run in relevant}
                    | {finishes[run][1] for run in relevant if run in finishes})
    costs = await road_costs(client, places, key) if key else None
    batches = sorted(groups)
    stop_list, urls, warnings = [], [], []
    road_ready = {}
    conflicts = []
    approximate = False
    following = dict(zip(schedule, schedule[1:]))
    for at, pickup in batches:
        group = sorted(groups[at, pickup], key=lambda t: (t["drop_at"] or "~", t["dropoff"]))
        drops = list(dict.fromkeys(t["dropoff"] for t in group))
        next_pickup = following.get((at, pickup))
        if costs:
            approximate |= len(drops) > 11
            drops = order_drops(pickup, drops, next_pickup[1] if next_pickup else None, costs)
        stops = [pickup, *drops]
        links = navigation(stops)
        if not links:
            raise ValueError("没有可导航的下车站 / No navigable drop-off stops")
        for index, url in enumerate(links):
            segment = stops[index * 4:index * 4 + 5]
            item = {"at": at, "url": url, "stops": segment}
            if costs:
                item.update(await route_shape(client, segment, key))
            urls.append(item)
        stop_list.append(dict(at=at, pickup=pickup, drops=drops))
        if next_pickup:
            if costs:
                seconds = sum(costs[a, b] for a, b in zip(stops, [*stops[1:], next_pickup[1]]))
                road_ready[at, pickup] = datetime.fromisoformat(at) + timedelta(seconds=seconds)
                if road_ready[at, pickup] > datetime.fromisoformat(next_pickup[0]):
                    warnings.append("pickup_conflict")
            else:
                warnings.append("pickup_unverified")
    for before, after in zip(schedule, schedule[1:]):
        if (before not in groups and after not in groups) or before[0] == after[0]:
            continue
        available = road_ready.get(before)
        if before in finishes:
            end, last_stop = finishes[before]
            reposition = costs[last_stop, after[1]] if costs else 0
            planned = datetime.fromisoformat(end) + timedelta(seconds=reposition)
            available = max(available, planned) if available else planned
        if available is None:
            continue
        scheduled = datetime.fromisoformat(after[0])
        projected = available + timedelta(minutes=delay_minutes)
        if projected > scheduled:
            conflicts.append(dict(scheduled=scheduled.isoformat(), projected=projected.isoformat(),
                                  late=(projected-scheduled).total_seconds(),
                                  stage="later" if before in groups else "previous"))
    return dict(batches=stop_list, links=urls, method="heuristic" if approximate else "road" if costs else "schedule",
                warnings=list(dict.fromkeys(warnings)), schedule_conflicts=conflicts, delay_minutes=delay_minutes)


class Window(BaseModel):
    start: datetime


class PlanRequest(BaseModel):
    drivers: list[str] = Field(min_length=1)
    version: str
    delay_minutes: int = Field(default=10, ge=0, le=180)


class DropoffRequest(BaseModel):
    version: str
    postal: str = Field(pattern=r"^[0-9]{6}$")
    drivers: list[str] = Field(default_factory=list)
    departure: Optional[datetime] = None
    delay_minutes: int = Field(default=10, ge=0, le=180)


class ApplyDropoffRequest(BaseModel):
    version: str
    comparison: str
    driver: str


class RecipientRequest(BaseModel):
    driver: str
    plan: str
    phone: str = Field(max_length=40)


class ReviewRequest(BaseModel):
    driver: str
    plan: str
    message: Optional[str] = Field(default=None, max_length=12000)
    phone: Optional[str] = Field(default=None, max_length=40)


class SendRequest(BaseModel):
    driver: str
    plan: str
    confirmation: str


class MapSetup(BaseModel):
    routes: str = Field(default="", max_length=128)


MAP_SETTINGS = {
    "routes":"LYLO_GOOGLE_ROUTES_KEY",
}


def map_key(workspace, kind):
    configured = os.getenv(MAP_SETTINGS[kind])
    if configured:
        return configured
    saved = workspace.db.execute("SELECT value FROM map_keys WHERE kind=?", (kind,)).fetchone()
    return saved[0] if saved else ""


class ContactLink(BaseModel):
    url: str = Field(max_length=4096)


class ContactEdit(BaseModel):
    upload: Optional[int] = None
    sheet: Optional[str] = None
    line: Optional[int] = None
    driver_id: str = Field(default="", max_length=150)
    name: str = Field(default="", max_length=200)
    phone: str = Field(max_length=40)


def whatsapp_draft_url(number, message):
    return "whatsapp://send?" + urlencode({"phone":number[1:],"text":message})


async def prepare_whatsapp_draft(number, message):
    """Hand the draft to the Mac app without opening a browser or sending."""
    url = whatsapp_draft_url(number,message)
    try:
        process = await asyncio.create_subprocess_exec(
            "/usr/bin/open", "-b", "net.whatsapp.WhatsApp", url,
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
    except OSError:
        raise ValueError("无法启动 WhatsApp App / Unable to open the WhatsApp app") from None
    try:
        code = await asyncio.wait_for(process.wait(), 10)
    except (asyncio.TimeoutError, asyncio.CancelledError):
        with suppress(ProcessLookupError):
            process.kill()
        await process.wait()
        raise
    if code:
        raise ValueError("无法打开 WhatsApp App，请确认已安装 Mac 版 / Could not open WhatsApp. Check that the Mac app is installed.")


def install(app):
    from secrets import token_urlsafe

    def tool(request):
        return request.app.state.workspace

    @app.get("/api/work-home/status")
    async def status(request: Request):
        workspace = tool(request)
        state = {key:value for key,value in workspace.work_home.items() if key != "nearby"}
        info, records = driver_contacts.active(workspace.db)
        if info:
            active_roster = driver_contacts.enrich(state.get("roster", []), records)
            info["matched"] = sum(r.get("phone_source") == "excel" for r in active_roster)
            info["conflicts"] = sum(r.get("phone_source") == "conflict" for r in active_roster)
            state.update(roster=active_roster, contacts=info)
        state["busy"] = workspace.morpheus.busy()
        state["whatsapp_authorizing"] = bool(workspace.whatsapp_task and not workspace.whatsapp_task.done())
        state["whatsapp_auth"] = workspace.whatsapp_auth
        state["whatsapp_problem"] = workspace.whatsapp_problem
        state["problem"] = workspace.morpheus.problem if workspace.work_home_job else ""
        state["road_ready"] = bool(map_key(workspace, "routes"))
        captures = workspace.captures
        links = [link["url"] for route in state.get("plans", {}).values() for link in route["links"]]
        state["captures"] = {
            "total": len(links),
            "ready": sum(captures.ready(url) for url in links),
            "pending": sum(url in captures.pending for url in links),
            "failed": sum(url in captures.failed for url in links),
        }
        state["access_ready"] = bool(state.get("version"))
        state["operation"] = getattr(workspace, "operation", "") if state["busy"] else ""
        return state

    @app.get("/api/work-home/contacts")
    async def contact_details(request: Request, page: int = 1, q: str = ""):
        import json
        db = tool(request).db
        term = q.strip().lower()[:150]
        digits = re.sub(r"[\s()+-]", "", term)
        scope = """FROM contact_rows AS contact
            WHERE upload_id=(SELECT MAX(id) FROM contact_uploads)
            AND (?='' OR (?<>'' AND instr(phone, ?) > 0)
                 OR EXISTS (SELECT 1 FROM json_each(contact.fields)
                    WHERE instr(lower(CAST(json_extract(value,'$.value') AS TEXT)), ?) > 0))"""
        number = digits if digits.isdigit() else ""
        params = (term,number,number,term)
        total = db.execute("SELECT COUNT(*) " + scope, params).fetchone()[0]
        page = min(max(1,page), max(1,(total + 19) // 20))
        records = db.execute("SELECT upload_id,sheet,line,fields " + scope +
                             " ORDER BY sheet,line LIMIT 20 OFFSET ?", (*params,(page - 1) * 20))
        return {"total": total, "page":page, "rows": [
            {"upload": upload, "sheet": sheet, "line": line, "fields": json.loads(fields)} for upload, sheet, line, fields in records
        ]}

    @app.post("/api/work-home/contacts")
    async def upload_contacts(request: Request, file: UploadFile = File(...)):
        workspace = tool(request)
        if workspace.morpheus.busy():
            raise ValueError("请等当前任务完成后再上传 / Upload after the current operation finishes")
        filename = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
        if not filename.lower().endswith(".xlsx"):
            raise ValueError("请上传 .xlsx 文件 / Upload an .xlsx workbook")
        content = await file.read(driver_contacts.LIMIT + 1)
        rows = await asyncio.to_thread(driver_contacts.parse, content)
        if workspace.morpheus.busy():
            raise ValueError("请等当前任务完成后再上传 / Upload after the current operation finishes")
        driver_contacts.store(workspace.db, filename, rows)
        workspace.confirmations.clear()
        return {"ok": True}

    @app.post("/api/work-home/map/setup")
    async def configure_maps(body: MapSetup, request: Request):
        workspace = tool(request)
        keys = [(kind,getattr(body,kind).strip()) for kind in MAP_SETTINGS if getattr(body,kind).strip()]
        if not keys or any(not re.fullmatch(r"AIza[\w-]{30,55}",value) for _,value in keys):
            raise ValueError("请填入有效格式的 Google API 密钥 / Enter Google API keys in the expected format")
        with workspace.db:
            workspace.db.executemany("INSERT OR REPLACE INTO map_keys VALUES (?,?)",keys)
        return {"ok":True}

    @app.post("/api/work-home/contacts/link")
    async def import_link(body: ContactLink, request: Request):
        workspace = tool(request)
        contents = await driver_contacts.download_workbook(body.url.strip())
        rows = await asyncio.to_thread(driver_contacts.parse, contents)
        if workspace.morpheus.busy():
            raise ValueError("请等当前任务完成后再导入 / Import after the current operation finishes")
        driver_contacts.store(workspace.db, "Online workbook.xlsx", rows)
        workspace.confirmations.clear()
        return {"ok":True}

    @app.post("/api/work-home/contacts/edit")
    async def edit_contact(body: ContactEdit, request: Request):
        workspace = tool(request)
        if workspace.morpheus.busy():
            raise ValueError("请等当前任务完成后再编辑 / Edit after the current operation finishes")
        driver_contacts.edit(workspace.db, body.upload, body.sheet, body.line, body.driver_id, body.name, body.phone)
        workspace.confirmations.clear()
        return {"ok":True}

    @app.post("/api/work-home/load")
    async def load(body: Window, request: Request):
        require_morpheus_config()
        workspace = tool(request)
        if body.start.tzinfo is None:
            raise ValueError("请选择新加坡时间 / Choose a Singapore time")
        start = body.start.astimezone(mor.SG)

        async def read():
            source = workspace.morpheus.source
            for attempt in range(2):
                try:
                    try:
                        if not source.context or not source.context.pages:
                            await asyncio.wait_for(source.open(BOARD, BROWSER_CHANNEL), 50)
                        nearby = {}
                        roster, excluded, sessions = await asyncio.wait_for(read_window(source, start, nearby), 90)
                    finally:
                        # Chrome shutdown can time out after a successful read.
                        with suppress(asyncio.TimeoutError):
                            await asyncio.wait_for(source.close(), 15)
                    break
                except (BrowserError, AssertionError, asyncio.TimeoutError):
                    if attempt:
                        raise ValueError("Morpheus 后台读取超时，请点击读取行程重试 / Morpheus data load timed out. Select Load trips to retry.") from None
            workspace.confirmations.clear()
            workspace.work_home = dict(version=token_urlsafe(), start=start.isoformat(), roster=roster,
                                       excluded=excluded, sessions=sessions, plans={}, errors={}, nearby=nearby,
                                       source="morpheus_session_api", loaded_at=mor.now().isoformat(),
                                       historical=start + timedelta(hours=1) <= mor.now())

        workspace.morpheus.start(read)
        workspace.operation = "load"
        workspace.work_home_job = True
        return {"ok": True}

    @app.post("/api/work-home/plan")
    async def create_plan(body: PlanRequest, request: Request):
        workspace = tool(request)
        state = workspace.work_home
        if state.get("version") != body.version:
            raise ValueError("请重新读取此时段 / Reload this time window")
        selected = set(body.drivers)
        roster = [row for row in state["roster"] if row["id"] in selected and row["trips"]]
        if selected != {row["id"] for row in roster}:
            raise ValueError("所选司机没有可规划行程 / Selected drivers have no trips")

        async def generate():
            key = "" if state.get("historical") else map_key(workspace, "routes")
            async with httpx.AsyncClient(timeout=20) as client:
                for row in roster:
                    ident = row["id"]
                    if state["plans"].get(ident, {}).get("added_dropoffs"):
                        continue
                    previous = state["plans"].pop(ident, None)
                    if previous:
                        workspace.confirmations.pop(previous["id"], None)
                    state["errors"].pop(ident, None)
                    try:
                        route = await plan(row["trips"], client, key, state.get("nearby", {}).get(ident, ()),
                                           body.delay_minutes)
                    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
                        state["errors"][ident] = "routing_failed"
                        continue
                    route["id"] = token_urlsafe()
                    state["plans"][ident] = route
                    for link in route["links"]:
                        workspace.captures.warm(link["url"])

        workspace.morpheus.start(generate)
        workspace.operation = "plan"
        workspace.work_home_job = True
        return {"ok": True}

    @app.post("/api/work-home/dropoff/compare")
    async def compare_dropoff(body: DropoffRequest, request: Request):
        workspace = tool(request)
        state = workspace.work_home
        if state.get("version") != body.version:
            raise ValueError("请重新读取此时段 / Reload this time window")
        if body.departure and body.departure.tzinfo is None:
            raise ValueError("请选择新加坡时间 / Choose a Singapore time")
        eligible = [r for r in state["roster"] if not body.drivers or r["id"] in body.drivers]
        now = mor.now()
        destination = "Singapore " + body.postal
        historical = datetime.fromisoformat(state["start"]) + timedelta(hours=1) <= now
        options = list(dropoff.candidates(eligible,state["plans"],state.get("nearby",{}),now,body.departure,
                                          allow_past=historical))
        if not options:
            raise ValueError("所选司机没有可插入下车点的行程 / No selected run is eligible for this stop")

        async def compare():
            state["dropoff"] = None
            try:
                async with dropoff.estimator(navigation,road_costs,map_key(workspace,"routes")) as (duration,source):
                    ranked, failures, conflicts = await asyncio.wait_for(
                        dropoff.compare(options,destination,duration,body.delay_minutes),180)
            except (BrowserError, asyncio.TimeoutError, httpx.HTTPError):
                raise ValueError("道路估算未完成，请重试或选择较少司机 / Road estimates did not complete. Retry or select fewer drivers.") from None
            if not ranked and not conflicts:
                raise ValueError("没有能验证且符合接车安排的路线 / No verified route fits the pickup schedule")
            state["dropoff"] = {"id":token_urlsafe(),"postal":body.postal,"choices":ranked,
                                "unverified":failures,"source":source,"conflicts":conflicts,
                                "delay_minutes":body.delay_minutes,
                                "can_expand":bool(body.drivers),"historical":historical}

        workspace.morpheus.start(compare)
        workspace.operation = "compare_dropoff"
        workspace.work_home_job = True
        return {"ok":True}

    @app.post("/api/work-home/dropoff/apply")
    async def apply_dropoff(body: ApplyDropoffRequest, request: Request):
        workspace = tool(request)
        state = workspace.work_home
        result = state.get("dropoff")
        if (workspace.morpheus.busy() or state.get("version") != body.version
                or not result or result["id"] != body.comparison):
            raise ValueError("推荐已过期，请重新比较 / Recommendation expired. Compare again.")
        chosen = next((r for r in result["choices"] if r["driver"] == body.driver),None)
        previous = state["plans"].get(body.driver,{})
        if (not chosen or chosen["base_id"] != previous.get("id")
                or previous.get("send_state") in {"sending","sent","unknown","opened","prepared"}
                or (not result.get("historical") and datetime.fromisoformat(chosen["at"]) <= mor.now())):
            raise ValueError("司机或路线状态已变化，请重新比较 / Driver or route changed. Compare again.")
        batches = chosen["batches"]
        links = []
        for batch in batches:
            stops = [batch["pickup"],*batch["drops"]]
            for index,url in enumerate(navigation(stops)):
                links.append({"at":batch["at"],"url":url,"stops":stops[index*4:index*4+5]})
        workspace.confirmations.pop(previous.get("id"),None)
        state["plans"][body.driver] = dict(id=token_urlsafe(),batches=batches,links=links,method="insertion",
                                           warnings=previous.get("warnings",[]),
                                           added_dropoffs=[*previous.get("added_dropoffs",[]),result["postal"]],
                                           delay_minutes=result["delay_minutes"])
        state["errors"].pop(body.driver,None)
        state["dropoff"] = None
        for link in links:
            workspace.captures.warm(link["url"])
        return {"ok":True,"driver":body.driver}

    def map_segment(request, plan_id, segment):
        state = tool(request).work_home
        route = next((r for r in state.get("plans", {}).values() if r["id"] == plan_id), None)
        if not route or not 0 <= segment < len(route["links"]):
            raise ValueError("路线不可用，请重新规划 / Route unavailable. Plan it again")
        return route["links"][segment]

    @app.get("/api/work-home/map/{plan_id}/{segment}/image")
    async def map_image(plan_id: str, segment: int, request: Request):
        link = map_segment(request, plan_id, segment)
        image = await tool(request).captures.get(link["url"])
        return Response(image, media_type="image/png")

    def review_context(workspace, body):
        state = workspace.work_home
        route = state.get("plans", {}).get(body.driver)
        _, records = driver_contacts.active(workspace.db)
        roster = driver_contacts.enrich(state.get("roster", []), records)
        row = next((r for r in roster if r["id"] == body.driver), None)
        if not row or not route or route["id"] != body.plan:
            raise ValueError("请核对路线和司机号码 / Review the route and driver number")
        if "pickup_conflict" in route["warnings"]:
            raise ValueError("接车时间冲突，请先调整安排 / Resolve the pickup-time conflict first")
        if route.get("send_state") in {"sent","unknown"}:
            raise ValueError("请先核对 WhatsApp 聊天记录 / Check the WhatsApp chat first")
        return state, route, row

    def message_for(state, route):
        lines = [f"{i}. {link['at'][11:16]} SGT — {link['url']}" for i, link in enumerate(route["links"], 1)]
        previous = datetime.fromisoformat(state["start"]) + timedelta(hours=1) <= mor.now()
        intro = ("Here is the Work to Home drop-off route for reference." if previous
                 else "Please open each section in order.")
        return (f"Hi, this is Lylo Transport Operator. Work to Home route for {state['start'][:10]} "
                f"(Singapore time). {intro}\n\n" + "\n\n".join(lines))
    @app.post("/api/work-home/recipient")
    async def update_recipient(body: RecipientRequest, request: Request):
        workspace = tool(request)
        if workspace.morpheus.busy():
            raise ValueError("当前有任务运行 / Another operation is running")
        state = workspace.work_home
        roster = state.get("roster", [])
        row = next((driver for driver in roster if driver["id"] == body.driver), None)
        route = state.get("plans", {}).get(body.driver)
        if not row or not route or route["id"] != body.plan:
            raise ValueError("请重新打开司机路线 / Reopen the driver route")
        number = driver_contacts.phone(body.phone)
        if not number:
            raise ValueError("请输入有效的 WhatsApp 收件号码 / Enter a valid WhatsApp recipient number")
        driver_contacts.save_recipient(workspace.db,roster,row,number)
        workspace.confirmations.pop(route["id"],None)
        return {"phone":number}

    @app.post("/api/work-home/confirm")
    async def confirm(body: ReviewRequest, request: Request):
        workspace = tool(request)
        if workspace.morpheus.busy():
            raise ValueError("当前有任务运行 / Another operation is running")
        state, route, row = review_context(workspace, body)
        number = driver_contacts.phone(body.phone) if body.phone is not None else (
            row["phone"] if row.get("phone_source") == "excel" else "")
        if not number:
            raise ValueError("请输入有效的 WhatsApp 收件号码 / Enter a valid WhatsApp recipient number")
        message = message_for(state, route) if body.message is None else body.message.strip()
        if not message or any(link["url"] not in message for link in route["links"]):
            raise ValueError("请保留本路线的 Google Maps 链接 / Keep the Google Maps links for this route")
        saved = body.phone is not None and (row.get("phone_source") != "excel" or number != row.get("phone"))
        if saved:
            driver_contacts.save_recipient(workspace.db,state.get("roster",[]),row,number)
        token = token_urlsafe()
        workspace.confirmations[route["id"]] = (token, number, message)
        return {"confirmation":token, "phone":number, "message":message, "saved_phone":saved}

    @app.post("/api/work-home/send")
    async def send(body: SendRequest, request: Request):
        workspace = tool(request)
        if workspace.whatsapp_task and not workspace.whatsapp_task.done():
            raise ValueError("正在打开 WhatsApp App，请稍候 / Opening the WhatsApp app. Please wait.")
        _, route, _ = review_context(workspace, body)
        confirmed = workspace.confirmations.get(body.plan)
        if not confirmed or confirmed[0] != body.confirmation:
            raise ValueError("请重新确认草稿 / Confirm the draft again")
        _, number, message = confirmed
        from hashlib import sha256
        fingerprint = sha256((number + "\n" + message).encode()).hexdigest()
        db = workspace.db
        existing = db.execute("SELECT state FROM driver_route_sends WHERE id=?", (fingerprint,)).fetchone()
        if existing and existing[0] in {"sending", "sent", "unknown"}:
            raise ValueError("此路线已有发送记录，请先核对聊天记录 / Check the existing WhatsApp send record")

        if os.getenv("WORK_HOME_WHATSAPP_HANDOFF") == "browser":
            workspace.confirmations.pop(body.plan, None)
            return {"ok":True, "whatsapp_url":whatsapp_draft_url(number,message)}

        async def open_draft():
            workspace.whatsapp_auth = "opening"
            workspace.whatsapp_problem = ""
            route["send_state"] = "opening"
            try:
                await prepare_whatsapp_draft(number,message)
                route["send_state"] = "opened"
                workspace.whatsapp_auth = "opened"
            except asyncio.CancelledError:
                route["send_state"] = "cancelled"
                workspace.whatsapp_auth = "cancelled"
                raise
            except ValueError as exc:
                route["send_state"] = "failed"
                workspace.whatsapp_auth = "failed"
                workspace.whatsapp_problem = str(exc)
            except asyncio.TimeoutError:
                route["send_state"] = "failed"
                workspace.whatsapp_auth = "failed"
                workspace.whatsapp_problem = "打开 WhatsApp App 超时，请重试 / Opening the WhatsApp app timed out. Try again."

        workspace.whatsapp_task = asyncio.create_task(open_draft())
        workspace.confirmations.pop(body.plan, None)
        return {"ok": True}
