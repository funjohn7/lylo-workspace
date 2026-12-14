from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from run import create_app
from work_home import mor
import dropoff


class DropoffTest(unittest.IsolatedAsyncioTestCase):
    async def test_ranks_insertions_and_checks_following_pickup(self):
        now = mor.now()
        at = (now + timedelta(minutes=5)).isoformat()
        next_at = (now + timedelta(minutes=12)).isoformat()
        roster = [
            {"id":key,"name":key,"trips":[{"at":at,"pickup":"Hotel","dropoff":end,"drop_at":""}]}
            for key,end in [("quick","A"),("safe","B"),("third","C")]
        ]
        options = list(dropoff.candidates(roster,{},{"quick":{(next_at,"Hotel")}},now))
        estimates = {
            ("Hotel","A","Hotel"):400, ("Hotel","A","Singapore 123456","Hotel"):430,
            ("Hotel","Singapore 123456","A","Hotel"):440,
            ("Hotel","B"):720, ("Hotel","B","Singapore 123456"):800, ("Hotel","Singapore 123456","B"):770,
            ("Hotel","C"):700, ("Hotel","C","Singapore 123456"):780, ("Hotel","Singapore 123456","C"):810,
        }
        async def duration(stops):
            return estimates[tuple(stops)]
        ranked, failures, conflicts = await dropoff.compare(options,"Singapore 123456",duration)
        self.assertEqual([r["driver"] for r in ranked],["safe","third"])
        self.assertEqual((ranked[0]["extra"],ranked[0]["drops"]),(50,["Singapore 123456","B"]))
        self.assertEqual(failures,0)

    async def test_ten_minute_delay_replans_and_reports_missed_next_pickup(self):
        from datetime import datetime
        now = datetime.fromisoformat("2026-12-13T01:30:00+08:00")
        at = "2026-12-13T01:45:00+08:00"
        due = "2026-12-13T02:30:00+08:00"
        roster = [
            {"id":"closest","name":"Closest driver","trips":[
                {"at":at,"pickup":"Hotel","dropoff":"A","drop_at":due}]},
            {"id":"alternate","name":"Alternative","trips":[
                {"at":at,"pickup":"Hotel","dropoff":"B","drop_at":""}]}
        ]
        options = list(dropoff.candidates(roster,{},{"closest":{(due,"A")}},now))

        async def duration(stops):
            if "A" in stops:
                return 25*60
            return (31 if len(stops)>2 else 25)*60

        ranked,failed,conflicts = await dropoff.compare(options,"Singapore 123456",duration,10)
        self.assertEqual([item["driver"] for item in ranked],["alternate"])
        self.assertEqual(failed,0)
        warning, = conflicts
        self.assertEqual(warning["driver"],"closest")
        self.assertEqual(warning["scheduled"],due)
        self.assertEqual(warning["projected"],"2026-12-13T02:40:00+08:00")

    async def test_delayed_previous_run_blocks_new_pickup(self):
        from datetime import datetime
        now = datetime.fromisoformat("2026-12-13T02:00:00+08:00")
        at = "2026-12-13T02:30:00+08:00"
        row = {"id":"d","name":"Driver","trips":[{"at":at,"pickup":"Hotel","dropoff":"End","drop_at":""}]}
        nearby = {"d":{("2026-12-13T01:45:00+08:00","Start",at,"Hotel")}}
        async def duration(stops):
            self.fail("Same-address transfer and excluded insertion need no route request")
        ranked,_,conflicts = await dropoff.compare(list(dropoff.candidates([row],{},nearby,now)),
                                                  "Singapore 123456",duration,10)
        self.assertEqual(ranked,[])
        warning, = conflicts
        self.assertEqual((warning["stage"],warning["projected"]),("previous","2026-12-13T02:40:00+08:00"))

    async def test_already_served_postal_code_is_not_added_twice(self):
        now = mor.now()
        at = (now+timedelta(minutes=1)).isoformat()
        row = {"id":"candidate","name":"Candidate","trips":[
            {"at":at,"pickup":"Hotel","dropoff":"123456, Singapore","drop_at":""}
        ]}
        async def duration(stops):
            self.assertEqual(stops,["Hotel","123456, Singapore"])
            return 600
        results,_,_ = await dropoff.compare(list(dropoff.candidates([row],{}, {},now)),"Singapore 123456",duration)
        self.assertEqual(results[0]["drops"],["123456, Singapore"])
        self.assertEqual(results[0]["extra"],0)


class DropoffFlow(unittest.TestCase):
    def test_compare_then_apply_creates_route_and_keeps_existing_stops(self):
        for historical in (False,True):
            with self.subTest(historical=historical):
                self.compare_then_apply(historical)

    def compare_then_apply(self, historical):
        with TemporaryDirectory() as root:
            app = create_app(Path(root),Path(root))
            with TestClient(app,base_url="http://127.0.0.1:8767") as client:
                workspace = app.state.workspace
                now = mor.now() - (timedelta(days=1) if historical else timedelta())
                at = (now+timedelta(minutes=30)).isoformat()
                workspace.work_home = dict(version="fixture",start=now.isoformat(),plans={},errors={},
                    roster=[dict(id="d",name="Driver",phone="",trips=[
                        dict(at=at,pickup="Hotel",dropoff="Existing",drop_at="",plate="TEST")])])
                @asynccontextmanager
                async def estimates(*args):
                    async def duration(stops):
                        return 120 * (len(stops)-1) + (60 if stops[-1] == "Existing" and len(stops)>2 else 0)
                    yield duration,"maps"

                headers={"X-Work-Home":"1"}
                with patch("dropoff.estimator",estimates), patch("map_capture.capture_route",return_value=b"test"):
                    res = client.post("/api/work-home/dropoff/compare",headers=headers,
                                      json={"version":"fixture","postal":"123456","drivers":["d"]})
                    self.assertEqual(res.status_code,200,res.text)
                    for _ in range(50):
                        state=client.get("/api/work-home/status",headers=headers).json()
                        if state.get("dropoff"):
                            break
                        time.sleep(.01)
                    self.assertEqual(state["plans"],{})
                    rec = state["dropoff"]
                    self.assertEqual(rec["historical"],historical)
                    applied = client.post("/api/work-home/dropoff/apply",headers=headers,
                                          json={"version":"fixture","comparison":rec["id"],"driver":"d"})
                    self.assertEqual(applied.status_code,200,applied.text)
                    route=client.get("/api/work-home/status",headers=headers).json()["plans"]["d"]
                    self.assertEqual(route["links"][0]["stops"],["Hotel","Existing","Singapore 123456"])
                    self.assertEqual(route["added_dropoffs"],["123456"])
