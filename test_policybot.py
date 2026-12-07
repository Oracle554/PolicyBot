import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import database
from app import app
from engine import answer, UNKNOWN
from seed_demo import seed


class PolicyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        setting = patch.object(database, "DATABASE", Path(tmp.name) / "test.db")
        setting.start()
        self.addCleanup(setting.stop)
        database.create_businesses_table()
        database.create_policies_table()
        database.add_business("Urban Threads", "")
        database.add_business("Tech Haven", "")
        database.add_policy(1, "returns", {"return_window_days": 30, "receipt_required": True})
        self.assertEqual(seed(), 4)
        self.client = app.test_client()
        self.facts = dict(purchase_date="2026-11-01", receipt=True, unused=True, final_sale=False)

    def decision(self, **changes):
        return answer(database.get_policies(1), "Can I return it?", self.facts | changes, date(2026,12,1))

    def test_seed_persists_without_replacing(self):
        self.assertEqual(seed(), 0)
        self.assertEqual(database.get_policies(1)[0]["settings"], {"return_window_days":30, "receipt_required":True})
        self.assertEqual(len(database.get_policies(1)), 5)

    def test_boundary(self):
        self.assertIn("is eligible", self.decision()["answer"])
        self.assertIn("Outside", self.decision(purchase_date="2026-10-31")["answer"])

    def test_bad_dates(self):
        for value in ("2026-12-02", "bad"):
            self.assertEqual(self.decision(purchase_date=value)["needed"], ["purchase_date"])

    def test_exclusions(self):
        for changes in ({"receipt":False},{"unused":False},{"final_sale":True}):
            self.assertIn("ineligible", self.decision(**changes)["answer"])

    def test_followup(self):
        response = self.client.post("/api/chat", json={"business_id":1,"question":"Can I return it?"})
        self.assertEqual(set(response.json["needed"]), set(self.facts))
        response = self.client.post("/api/chat", json={"business_id":1,"question":"Can I return it?", "facts":self.facts | {"purchase_date":date.today().isoformat()}})
        self.assertIn("is eligible", response.json["answer"])

    def test_store_separation(self):
        database.add_policy(2,"shipping",{"estimate":"Next day"})
        for store, expected in [(1,"3–5"), (2,"Next day")]:
            result = self.client.post("/api/chat",json={"business_id":store,"question":"Shipping?"})
            self.assertIn(expected,result.json["answer"])
        self.assertEqual(answer(database.get_policies(2),"Returns?",{})["answer"],UNKNOWN)

    def test_stored_answers_and_fallback(self):
        for q, expected in [("Refund method?", "Original"), ("Store hours?", "Mon–Sat"), ("Do you sell hats?",UNKNOWN)]:
            self.assertIn(expected,answer(database.get_policies(1),q,{})["answer"])

    def test_natural_language(self):
        result = answer(database.get_policies(1),"Can I return an unused shirt bought 30 days ago with a receipt, not final sale?",{})
        self.assertIn("is eligible",result["answer"])

    def test_http_validation(self):
        self.assertEqual(self.client.post("/api/chat",json=[]).status_code,400)
        self.assertEqual(self.client.post("/api/chat",json={"question":"hours?","business_id":999}).status_code,404)
        self.assertIn(b"Urban Threads",self.client.get("/").data)
