import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import app
import database
from policy_import import suggestions


class ImportWidgetTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        override = patch.object(database, "DATABASE", Path(tmp.name) / "demo.db")
        override.start()
        self.addCleanup(override.stop)
        database.create_businesses_table()
        database.create_policies_table()
        database.add_business("First Store", "")
        database.add_business("Second Store", "")
        self.client = app.test_client()
        page = self.client.get("/dashboard?business=1")
        self.token = re.search(rb'name="token" value="([^"]+)"', page.data)[1].decode()

    def upload(self, content, name):
        return self.client.post("/dashboard", data=dict(token=self.token,business="1",action="preview",
                                                       document=(io.BytesIO(content),name)))

    def test_preview_save_and_embed(self):
        preview = self.upload(b"Returns within 14 days.\nHours: Friday noon.","rules.txt")
        self.assertEqual(preview.status_code,200)
        self.assertIn(b'value="14"', preview.data)
        self.assertIn(b'value="Friday noon"', preview.data)
        self.assertEqual(database.get_policies(1),[])
        self.assertEqual(self.client.post("/dashboard",data=dict(token=self.token,business="1",field="schedule",value="Friday noon")).status_code,303)
        widget = self.client.get("/widget/1").data
        self.assertIn(b"/widget/1/chat",widget)
        self.assertNotIn(b"Second Store",widget)
        self.assertNotIn(b"Owner dashboard",widget)
        payload = {"business_id":2,"question":"Store hours?"}
        self.assertIn("Friday noon",self.client.post("/widget/1/chat",json=payload).json["answer"])
        self.assertNotIn("Friday noon",self.client.post("/widget/2/chat",json=payload).json["answer"])
        self.assertEqual(self.client.get("/widget/999").status_code,404)

    def test_conflicting_or_unreadable(self):
        self.assertEqual(suggestions("Returns within 3 days. Returns within 30 days."),{})
        self.assertEqual(self.upload(b"bad","bad.pdf").status_code,400)
        self.assertEqual(self.upload(b"text","bad.exe").status_code,400)
        self.assertIn(b"No clear policy",self.upload(b"Hello","rules.md").data)

    def test_labeled_policy_import_for_second_store(self):
        document = b"Return window: 14 days\nReceipt required: Yes\nUnused items only: No\nShipping: 2 days"
        response = self.client.post("/dashboard", data=dict(token=self.token, business="2",
            action="preview", document=(io.BytesIO(document), "policies.txt")))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Second Store policies", response.data)
        self.assertEqual(response.data.count(b"Document says"), 4)
        self.assertEqual(database.get_policies(2), [])
