from io import BytesIO
import json
import sqlite3
import unittest

from openpyxl import Workbook
import driver_contacts as contacts


class DriverContacts(unittest.TestCase):
    def test_ops_workbook_lookup_keeps_full_row_and_rejects_ambiguity(self):
        book = Workbook()
        sheet = book.active
        sheet.title = "Ops"
        sheet.append(["Weekly roster"])
        sheet.append(["Driver ID", "Driver Name", "Number", "Vendor", "Vendor"])
        sheet.append(["V17", "Lee", 6591234567, "Fleet A", "Shift 2"])
        sheet.append([None, "Tan", "9123 0001", "Fleet B"])
        sheet.append([None, "Tan", "9123 0002", "Fleet B"])
        sheet.append(["STALE", "Lim", "91230003", "Fleet B"])
        buffer = BytesIO()
        book.save(buffer)
        rows = contacts.parse(buffer.getvalue())
        with sqlite3.connect(":memory:") as db:
            contacts.install(db)
            contacts.store(db, "ops.xlsx", rows)
            stats, records = contacts.active(db)
            fields = json.loads(db.execute("SELECT fields FROM contact_rows WHERE line=3").fetchone()[0])
        self.assertEqual(stats["valid_numbers"], 4)
        self.assertEqual([item["value"] for item in fields[-2:]], ["Fleet A", "Shift 2"])
        roster = [
            {"id":"driver:v17", "name":"Lee", "phone":""},
            {"id":"driver:v18", "name":"Tan", "phone":"+6590000001"},
            {"id":"driver:v19", "name":"Lim", "phone":""},
            {"id":"driver:v20", "name":"Lee", "phone":""}
        ]
        result = contacts.enrich(roster, records)
        self.assertEqual(result[0]["phone"], "+6591234567")
        self.assertEqual(result[1]["phone_source"], "conflict")
        self.assertEqual(result[1]["phone"], "")
        self.assertEqual(result[2]["phone"], "")
        self.assertEqual(result[3]["phone"], "")

    def test_ops_bare_id_is_treated_as_driver_id(self):
        fields = [{"column":"Name","value":"Unknown Display Name"},{"column":"ID","value":"D17"},
                  {"column":"Carplate","value":"SMM8007G"},{"column":"Number","value":"91234567"}]
        self.assertEqual(contacts.identifiers(fields),["d17"])
        self.assertEqual(contacts.identifiers(fields[1:2]),[])
        with sqlite3.connect(":memory:") as db:
            contacts.install(db)
            contacts.store(db,"Legacy.xlsx",[("121226",2,"+6591234567",[],["unknown display name"],fields)])
            contacts.install(db)
            _, rows = contacts.active(db)
            driver, = contacts.enrich([{"id":"driver:d17","name":"Some Other Label","phone":""}],rows)
        self.assertEqual(driver["phone_source"],"excel")

    def test_recipient_change_updates_conflicting_rows_and_preserves_excel_fields(self):
        roster = [{"id":"driver:d17","name":"Lee","phone":""}]
        with sqlite3.connect(":memory:") as db:
            contacts.install(db)
            contacts.store(db,"ops.xlsx",[
                ("Ops", line, number, ["d17"], ["lee"], [
                    {"column":"Number","value":number}, {"column":"Fleet","value":"Fleet A"}])
                for line, number in [(2,"+6591234567"),(3,"+6591234568")]
            ])
            contacts.save_recipient(db,roster,roster[0],"+6591234569")
            _, records = contacts.active(db)
            self.assertEqual(contacts.enrich(roster,records)[0]["phone"],"+6591234569")
            fields = [json.loads(r[0]) for r in db.execute("SELECT fields FROM contact_rows")]
            self.assertTrue(all(row == [{"column":"Number","value":"+6591234569"},
                                        {"column":"Fleet","value":"Fleet A"}] for row in fields))

    def test_rejects_non_excel(self):
        with self.assertRaisesRegex(ValueError, "valid"):
            contacts.parse(b"not an xlsx")
