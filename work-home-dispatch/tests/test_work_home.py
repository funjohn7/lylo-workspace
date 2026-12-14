from urllib.parse import parse_qs, urlsplit
import unittest
import httpx

import work_home as wh


class DriverRoutes(unittest.IsolatedAsyncioTestCase):
    def test_morpheus_missing_timestamp_and_singapore_midnight(self):
        self.assertIsNone(wh.timestamp("0001-01-01T00:00:00Z"))
        self.assertEqual(wh.timestamp("2026-12-12T16:45:00Z").isoformat(),
                         "2026-12-13T00:45:00+08:00")
        self.assertEqual(wh.timestamp("2026-12-12T17:13:57.2Z").microsecond, 200000)

    def test_map_segments_keep_every_stop_in_order(self):
        stops = [f"Stop {i}" for i in range(10)]
        recovered = []
        for url in wh.navigation(stops):
            query = parse_qs(urlsplit(url).query)
            waypoints = query.get("waypoints", [""])[0].split("|")
            self.assertLessEqual(len(waypoints), 3)
            if not recovered:
                recovered.append(query["origin"][0])
            else:
                self.assertEqual(recovered[-1], query["origin"][0])
            recovered.extend([p for p in waypoints if p] + query["destination"])
        self.assertEqual(recovered, [wh.google_address(stop) for stop in stops])

    def test_road_order_can_prefer_destination_near_next_pickup(self):
        places = ["Hotel", "A", "B", "Next"]
        costs = {(a,b): 99 for a in places for b in places}
        costs.update({("Hotel","A"):1, ("Hotel","B"):2, ("A","B"):1, ("B","A"):1,
                      ("A","Next"):1, ("B","Next"):10})
        self.assertEqual(wh.order_drops("Hotel",["A","B"],"Next",costs),["B","A"])

    async def test_google_road_provider_supplies_segment_metrics(self):
        calls = []

        def google(request):
            calls.append(request.url.path)
            self.assertEqual(request.headers["X-Goog-Api-Key"], "test-key")
            if "computeRouteMatrix" in request.url.path:
                return httpx.Response(200, json=[
                    {"originIndex":i,"destinationIndex":j,"condition":"ROUTE_EXISTS","duration":"90s"}
                    for i in range(2) for j in range(2) if i != j
                ])
            return httpx.Response(200,json={"routes":[{"distanceMeters":1200,"duration":"100s"}]})

        trip = dict(at="2026-12-13T00:45:00+08:00", pickup="Hotel", dropoff="Home",drop_at="")
        async with httpx.AsyncClient(transport=httpx.MockTransport(google)) as client:
            route = await wh.plan([trip],client,"test-key")
        self.assertEqual(route["method"],"road")
        self.assertEqual((route["links"][0]["meters"],route["links"][0]["seconds"]),(1200,100))
        self.assertEqual(len(calls),2)

    async def test_schedule_respects_pickup_order_and_deduplicates_dropoffs(self):
        first = "2026-12-13T00:45:00+08:00"
        later = "2026-12-13T01:05:00+08:00"
        trips = [dict(pickup="Hotel", dropoff="C", at=later, drop_at=later),
                 dict(pickup="Hotel", dropoff="B", at=first, drop_at="2026-12-13T00:55:00+08:00"),
                 dict(pickup="Hotel", dropoff="A", at=first, drop_at="2026-12-13T00:50:00+08:00"),
                 dict(pickup="Hotel", dropoff="A", at=first, drop_at="2026-12-13T00:51:00+08:00")]
        route = await wh.plan(trips, None, "")
        self.assertEqual(route["method"], "schedule")
        self.assertEqual([batch["drops"] for batch in route["batches"]], [["A","B"],["C"]])
        self.assertEqual(route["warnings"], ["pickup_unverified"])

    async def test_delay_alert_includes_next_job_outside_display_window(self):
        start = "2026-12-13T01:45:00+08:00"
        next_pickup = "2026-12-13T02:30:00+08:00"
        trips = [dict(pickup="Hotel", dropoff="Home", at=start, drop_at=next_pickup)]
        nearby = [(next_pickup, "Home", "", "")]
        route = await wh.plan(trips, None, "", nearby, 10)
        self.assertEqual(route["schedule_conflicts"], [{
            "scheduled": next_pickup, "projected": "2026-12-13T02:40:00+08:00",
            "late": 600, "stage": "later",
        }])
        route = await wh.plan(trips, None, "", nearby, 0)
        self.assertEqual(route["schedule_conflicts"], [])
