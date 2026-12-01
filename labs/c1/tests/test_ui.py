from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

from _base import LAB
from annotate import Annotator


class UITest(unittest.TestCase):
    def test_serves_traces_without_expert_labels_and_saves(self):
        with tempfile.TemporaryDirectory() as d:
            # point a copy of starter annotations at a temp file by using starter and swapping path after init? 
            # Annotator writes to LAB/target/annotations.json; use a disposable target dir.
            pass
        with Annotator("starter", port=0) as app:
            with urlopen(app.url, timeout=2) as r:
                html = r.read().decode()
            self.assertIn("C1 annotation", html)
            self.assertIn("Primary category", html)
            with urlopen(app.url + "api/traces", timeout=2) as r:
                body = json.loads(r.read())
            self.assertEqual(len(body["traces"]), 100)
            t0 = body["traces"][0]
            self.assertIn("request", t0)
            self.assertIn("answer", t0)
            self.assertIn("spans", t0)
            self.assertNotIn("primary", t0)
            self.assertNotIn("expert", json.dumps(body))
            item = {t0["id"]: {"primary": "ok", "tags": [], "note": "ui-test"}}
            req = Request(app.url + "api/annotations", data=json.dumps({"items": item}).encode(),
                          headers={"Content-Type": "application/json"}, method="POST")
            with urlopen(req, timeout=2) as r:
                saved = json.loads(r.read())
            self.assertTrue(saved["ok"])
            on_disk = json.loads((LAB / "starter" / "annotations.json").read_text())
            self.assertEqual(on_disk["items"][t0["id"]]["note"], "ui-test")
            # leave starter clean for the harness (starter must stay unfinished)
            on_disk["items"].pop(t0["id"], None)
            (LAB / "starter" / "annotations.json").write_text(json.dumps(on_disk, indent=1) + "\n")

    def test_taxonomy_endpoint(self):
        with Annotator("starter", port=0) as app:
            with urlopen(app.url + "api/taxonomy", timeout=2) as r:
                tax = json.loads(r.read())
            self.assertIn("categories", tax)


if __name__ == "__main__":
    unittest.main()
