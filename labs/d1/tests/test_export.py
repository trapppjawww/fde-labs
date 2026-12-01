from __future__ import annotations

import json
import unittest

from _base import LAB
from collector import Collector
from l8_export import post, traces_to_otlp
from otel import load_traces


class ExportTest(unittest.TestCase):
    def test_local_collector_accepts_otlp_json(self):
        traces = load_traces(LAB / "data" / "incident.json")
        body = traces_to_otlp(traces)
        self.assertIn("resourceSpans", body)
        self.assertGreater(len(body["resourceSpans"][0]["scopeSpans"][0]["spans"]), 10)
        out = LAB / "runs" / "_test-otlp.json"
        with Collector(out) as col:
            status = post(col.url, body)
            self.assertEqual(status, 200)
            self.assertGreaterEqual(len(col.bodies), 1)
        saved = json.loads(out.read_text())
        self.assertEqual(saved["bodies"][0]["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["name"][:12],
                         "invoke_agent")
        out.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
