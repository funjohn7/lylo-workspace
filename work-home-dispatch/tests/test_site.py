from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import Workbook

from run import create_app
import work_home


HEADERS = {"X-Work-Home":"1"}


class Site(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory()) if hasattr(self, "enterContext") else None
        if root is None:
            temp = TemporaryDirectory()
            self.addCleanup(temp.cleanup)
            root = temp.name
        self.app = create_app(Path(root), Path(root))
        self.client = TestClient(self.app, base_url="http://127.0.0.1:8767")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.workspace = self.app.state.workspace
        start = (work_home.mor.now() + timedelta(hours=1)).isoformat()
        stops = ["Start, Singapore", "Via, Singapore", "Finish, Singapore"]
        self.workspace.work_home = {
            "version":"sample", "start":start, "errors":{}, "roster":[{"id":"driver:d1","name":"Demo Driver","phone":"","trips":[]}],
            "plans":{"driver:d1":{"id":"plan","links":[{"at":start,"stops":stops,"url":work_home.navigation(stops)[0],
                                                     "polyline":"example"}],"warnings":[]}}
        }

    def test_import_api_and_use_database_contact_for_send(self):
        workbook = Workbook()
        workbook.active.append(["Driver ID","Driver Name","Number","Vendor"])
        workbook.active.append(["D1","Demo Driver",91234567,"Sample Taxi"])
        file = BytesIO()
        workbook.save(file)
        upload = self.client.post("/api/work-home/contacts",headers=HEADERS,
                                  files={"file":("test.xlsx",file.getvalue())})
        self.assertEqual(upload.status_code,200,upload.text)
        status = self.client.get("/api/work-home/status",headers=HEADERS).json()
        self.assertEqual(status["roster"][0]["phone"],"+6591234567")
        self.assertEqual(status["contacts"]["matched"],1)
        details = self.client.get("/api/work-home/contacts",headers=HEADERS).json()
        self.assertEqual(details["rows"][0]["fields"][-1]["value"],"Sample Taxi")
        with patch("work_home.prepare_whatsapp_draft") as send:
            payload = {"driver":"driver:d1","plan":"plan"}
            review = self.client.post("/api/work-home/confirm",json=payload,headers=HEADERS)
            self.assertEqual(review.status_code,200,review.text)
            self.assertEqual(send.call_count,0)
            self.assertEqual(review.json()["phone"],"+6591234567")
            payload["message"] = "Updated route\n" + review.json()["message"]
            corrected = self.client.post("/api/work-home/confirm",json=payload,headers=HEADERS)
            self.assertEqual(corrected.status_code,200)
            attempt = {"driver":"driver:d1","plan":"plan","confirmation":review.json()["confirmation"]}
            self.assertEqual(self.client.post("/api/work-home/send",json=attempt,headers=HEADERS).status_code,400)
            attempt["confirmation"] = corrected.json()["confirmation"]
            self.assertEqual(self.client.post("/api/work-home/send",json=attempt,headers=HEADERS).status_code,200)
            self.assertEqual(self.wait_for_whatsapp()["whatsapp_auth"],"opened")
            send.assert_awaited_once()
            self.assertEqual(self.client.post("/api/work-home/send",json=attempt,headers=HEADERS).status_code,400)

    def test_maintain_contacts_and_reject_unsupported_links(self):
        response = self.client.post("/api/work-home/contacts/edit",headers=HEADERS,
                                   json={"driver_id":"d1","name":"Test","phone":"90000001"})
        self.assertEqual(response.status_code,200,response.text)
        record, = self.client.get("/api/work-home/contacts",headers=HEADERS).json()["rows"]
        self.assertEqual(record["sheet"],"Manual")
        response = self.client.post("/api/work-home/contacts/link",headers=HEADERS,json={"url":"http://127.0.0.1/"})
        self.assertEqual(response.status_code,400)

    def test_link_import_replaces_active_table_and_ignores_blank_shift_numbers(self):
        workbook = Workbook()
        workbook.active.append(["ID","Name","Carplate","Number"])
        workbook.active.append(["d1","Demo Driver","SAMPLE","+6591234567"])
        workbook.active.append(["d1","Demo Driver","SAMPLE",None])
        file = BytesIO()
        workbook.save(file)
        with patch("driver_contacts.download_workbook",return_value=file.getvalue()):
            result = self.client.post("/api/work-home/contacts/link",headers=HEADERS,
                                      json={"url":"https://example.test/driver.xlsx"})
        self.assertEqual(result.status_code,200)
        table = self.client.get("/api/work-home/contacts",headers=HEADERS).json()
        self.assertEqual(table["total"],2)
        driver, = self.client.get("/api/work-home/status",headers=HEADERS).json()["roster"]
        self.assertEqual((driver["phone_source"],driver["phone"]),("excel","+6591234567"))

    def test_search_contacts_by_name_phone_and_details(self):
        book = Workbook()
        book.active.append(["Driver Name","Number","Team"])
        for index in range(30):
            name = "Demo Driver" if index == 27 else "Other Driver"
            number = "+6591234567" if index == 27 else "+6591230000"
            book.active.append([name,number,"West Fleet" if index == 27 else "East"])
        file = BytesIO()
        book.save(file)
        response = self.client.post("/api/work-home/contacts",headers=HEADERS,
                                    files={"file":("sample.xlsx",file.getvalue())})
        self.assertEqual(response.status_code,200)
        for query in ["demo driver","9123 4567","west fleet"]:
            result = self.client.get("/api/work-home/contacts",params={"page":1,"q":query},headers=HEADERS).json()
            self.assertEqual((result["total"],result["rows"][0]["line"]),(1,29))
        self.assertEqual(self.client.get("/api/work-home/contacts",params={"q":"MISSING"},headers=HEADERS).json()["rows"],[])

    def test_public_pages_cannot_call_local_api(self):
        headers = {**HEADERS,"Origin":"https://funjohn7.github.io"}
        self.assertEqual(self.client.get("/api/work-home/status",headers=headers).status_code,403)
        self.assertEqual(self.client.get("/api/work-home/status",headers=HEADERS).status_code,200)

    def test_browser_cleanup_timeout_keeps_loaded_trips(self):
        import asyncio
        import time
        roster = [{"id":"driver:new","name":"Loaded","phone":"","trips":[]}]
        start = self.workspace.work_home["start"]
        with patch("work_home.require_morpheus_config",create=True), \
             patch.object(self.workspace.morpheus.source,"open"), \
             patch.object(self.workspace.morpheus.source,"close",side_effect=asyncio.TimeoutError), \
             patch("work_home.read_window",return_value=(roster,0,1)) as load:
            reply = self.client.post("/api/work-home/load",headers=HEADERS,json={"start":start})
            self.assertEqual(reply.status_code,200)
            deadline = time.monotonic() + 2
            while True:
                state = self.client.get("/api/work-home/status",headers=HEADERS).json()
                if not state["busy"] or time.monotonic() >= deadline:
                    break
            self.assertFalse(state["busy"])
            self.assertEqual(state["roster"],roster)
            self.assertFalse(state["problem"])
            load.assert_awaited_once()

    def test_planning_prepares_each_segment_without_opening_driver(self):
        import time
        state = self.workspace.work_home
        state["roster"][0]["trips"] = [{"at":state["start"],"pickup":"Start, Singapore",
                                       "dropoff":"End, Singapore","drop_at":"","plate":"SAMPLE"}]
        with patch("map_capture.capture_route", return_value=b"captured") as capture:
            reply = self.client.post("/api/work-home/plan",headers=HEADERS,
                                     json={"version":state["version"],"drivers":["driver:d1"]})
            self.assertEqual(reply.status_code,200)
            deadline = time.monotonic()+2
            while True:
                status = self.client.get("/api/work-home/status",headers=HEADERS).json()
                if status["captures"]["ready"] or time.monotonic() >= deadline:
                    break
            self.assertEqual(status["captures"],{"total":1,"ready":1,"pending":0,"failed":0})
            capture.assert_awaited_once()

    def wait_for_whatsapp(self):
        import time
        deadline = time.monotonic()+2
        while True:
            state = self.client.get("/api/work-home/status",headers=HEADERS).json()
            if not state["whatsapp_authorizing"] or time.monotonic()>=deadline:
                return state

    def test_opening_native_whatsapp_does_not_lock_main_workspace(self):
        import asyncio
        async def new_event():
            return asyncio.Event()

        ready = self.client.portal.call(new_event)

        async def launch(*args):
            await ready.wait()

        with patch("work_home.prepare_whatsapp_draft",side_effect=launch):
            payload = {"driver":"driver:d1","plan":"plan"}
            confirmed = self.client.post("/api/work-home/confirm",headers=HEADERS,
                                         json={**payload,"phone":"+6591234567"}).json()
            request = self.client.post("/api/work-home/send",headers=HEADERS,
                                       json={**payload,"confirmation":confirmed["confirmation"]})
            self.assertEqual(request.status_code,200)
            status = self.client.get("/api/work-home/status",headers=HEADERS).json()
            self.assertTrue(status["whatsapp_authorizing"])
            self.assertFalse(status["busy"])
            self.client.portal.call(ready.set)
            self.assertEqual(self.wait_for_whatsapp()["whatsapp_auth"],"opened")

    def test_manual_recipient_updates_directory_and_requires_reconfirmation(self):
        payload = {"driver":"driver:d1","plan":"plan"}
        missing = self.client.post("/api/work-home/confirm",headers=HEADERS,json=payload)
        self.assertEqual(missing.status_code,400)
        with patch("work_home.prepare_whatsapp_draft") as dispatch:
            first = self.client.post("/api/work-home/confirm",headers=HEADERS,
                                     json={**payload,"phone":"+6591234567"}).json()
            second = self.client.post("/api/work-home/confirm",headers=HEADERS,
                                      json={**payload,"phone":"91234568"}).json()
            self.assertEqual(second["phone"],"+6591234568")
            stale = self.client.post("/api/work-home/send",headers=HEADERS,
                                     json={**payload,"confirmation":first["confirmation"]})
            self.assertEqual(stale.status_code,400)
            self.assertEqual(dispatch.call_count,0)
            sent = self.client.post("/api/work-home/send",headers=HEADERS,
                                    json={**payload,"confirmation":second["confirmation"]})
            self.assertEqual(sent.status_code,200)
            self.assertEqual(self.wait_for_whatsapp()["whatsapp_auth"],"opened")
            dispatch.assert_awaited_once()
        driver, = self.client.get("/api/work-home/status",headers=HEADERS).json()["roster"]
        self.assertEqual(driver["phone"], "+6591234568")
        entries = self.client.get("/api/work-home/contacts",headers=HEADERS).json()["rows"]
        self.assertEqual(len(entries),1)
        self.assertIn({"column":"Number", "value":"+6591234568"},entries[0]["fields"])
        again = self.client.post("/api/work-home/confirm",headers=HEADERS,json=payload).json()
        self.assertEqual(again["phone"], "+6591234568")
        self.assertFalse(again["saved_phone"])

    def test_historical_route_can_save_recipient_and_confirm_draft(self):
        self.workspace.work_home["start"] = "2026-01-01T01:30:00+08:00"
        self.workspace.work_home["historical"] = True
        payload = {"driver":"driver:d1","plan":"plan","phone":"91234568"}
        saved = self.client.post("/api/work-home/recipient",headers=HEADERS,json=payload)
        self.assertEqual(saved.json(), {"phone":"+6591234568"})
        status = self.client.get("/api/work-home/status",headers=HEADERS).json()
        self.assertEqual(status["roster"][0]["phone"],"+6591234568")
        confirm = self.client.post("/api/work-home/confirm",headers=HEADERS,json=payload)
        self.assertEqual(confirm.status_code,200)
        self.assertIn("for reference",confirm.json()["message"])
        self.assertTrue(confirm.json()["confirmation"])

    def test_browser_handoff_returns_confirmed_draft_without_launching_host_app(self):
        from urllib.parse import parse_qs, urlsplit
        payload = {"driver":"driver:d1","plan":"plan"}
        draft = self.client.post("/api/work-home/confirm",headers=HEADERS,
                                 json={**payload,"phone":"+6591234567"}).json()
        with patch.dict("os.environ", {"WORK_HOME_WHATSAPP_HANDOFF":"browser"}), \
             patch("work_home.prepare_whatsapp_draft") as dispatch:
            response = self.client.post("/api/work-home/send",headers=HEADERS,
                                        json={**payload,"confirmation":draft["confirmation"]})
            self.assertEqual(response.status_code,200)
            uri = urlsplit(response.json()["whatsapp_url"])
            self.assertEqual((uri.scheme,uri.netloc),("whatsapp","send"))
            self.assertEqual(parse_qs(uri.query),{"phone":["6591234567"],"text":[draft["message"]]})
            dispatch.assert_not_called()

    def test_map_png_uses_planned_directions_link(self):
        png = b"\x89PNG\r\n\x1a\nfixture"
        with patch("map_capture.capture_route", return_value=png) as capture:
            image = self.client.get("/api/work-home/map/plan/0/image",headers=HEADERS)
            second = self.client.get("/api/work-home/map/plan/0/image",headers=HEADERS)
            self.assertEqual(image.content,png)
            self.assertEqual(second.content,png)
            self.assertEqual(image.headers["content-type"],"image/png")
            capture.assert_awaited_once_with(self.workspace.work_home["plans"]["driver:d1"]["links"][0]["url"])
            self.assertEqual(self.client.get("/api/work-home/map/plan/1/image",headers=HEADERS).status_code,400)
