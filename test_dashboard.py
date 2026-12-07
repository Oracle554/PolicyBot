import http.cookiejar
import json
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest.mock import patch

import database
from app import app
from seed_demo import seed


class DashboardTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        override = patch.object(database, "DATABASE", self.folder / "policybot.db")
        override.start()
        self.addCleanup(override.stop)
        database.create_businesses_table()
        database.create_policies_table()
        database.add_business("Urban Threads", "")
        database.add_business("Tech Haven", "")
        seed()
        database.add_policy(2, "hours", {"schedule": "Tuesday only"})
        self.client = app.test_client()
        body = self.client.get("/dashboard").get_data(as_text=True)
        self.token = re.search(r'name="token" value="([^"]+)"', body)[1]

    def save(self, field, value, business="1", **overrides):
        data = dict(token=self.token, field=field, value=value, business=business)
        return self.client.post("/dashboard", data=data | overrides)

    def test_invalid_inputs_do_not_write(self):
        before = database.get_policies(1)
        for field, value in [("return_window_days", "-1"), ("unused_only", "maybe"), ("schedule", " "), ("unknown", "x")]:
            self.assertEqual(self.save(field,value).status_code, 400)
        self.assertEqual(self.save("schedule", "x", token="invalid").status_code, 400)
        self.assertEqual(self.save("schedule", "x", business="999").status_code, 404)
        self.assertEqual(database.get_policies(1), before)

    def test_update_and_create_fields(self):
        for field, value in [("return_window_days","14"), ("receipt_required","no"), ("unused_only","no"), ("final_sale_excluded","no"), ("method","Store credit"), ("estimate","Two days")]:
            self.assertEqual(self.save(field,value).status_code,303)
        reply = self.client.post("/api/chat", json={"business_id":1,"question":"What is the return policy?"})
        self.assertEqual(reply.json["answer"],"The return window is 14 days from purchase.")
        self.assertEqual(self.save("method","Cash",business="2").status_code,303)
        self.assertEqual(self.client.post("/api/chat",json={"business_id":2,"question":"Refund?"}).json["answer"], "Saved refund policy: Cash.")

    def test_preserve_extra_settings(self):
        database.add_policy(1,"shipping",{"carrier":"demo"})
        self.save("estimate","One week")
        self.assertEqual(database.get_policies(1)[-1]["settings"], {"carrier":"demo","estimate":"One week"})

    def test_live_dashboard_to_chat(self):
        from threading import Thread
        from werkzeug.serving import make_server

        server = make_server("127.0.0.1", 0, app)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        base = f"http://127.0.0.1:{server.server_port}"
        with opener.open(base + "/", timeout=3) as page:
            self.assertIn(b"Owner dashboard", page.read())

        def chat(store):
            payload = json.dumps({"business_id":store,"question":"Store hours?"}).encode()
            req = urllib.request.Request(base+"/api/chat", payload, {"Content-Type":"application/json"})
            with opener.open(req, timeout=3) as response:
                return json.load(response)["answer"]
        self.assertIn("Mon", chat(1))
        with opener.open(base+"/dashboard?business=1") as response:
            token = re.search(rb'name="token" value="([^"]+)"', response.read())[1].decode()
        data = urllib.parse.urlencode(dict(token=token,business=1,field="schedule",value="Friday noon")).encode()
        with opener.open(base+"/dashboard",data) as result:
            self.assertIn(b"Store hours saved for Urban Threads",result.read())
        with opener.open(base+"/dashboard?business=1") as reload:
            self.assertIn(b'value="Friday noon"', reload.read())
        self.assertIn("Friday noon",chat(1))
        self.assertIn("Tuesday only",chat(2))


