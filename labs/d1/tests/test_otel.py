from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _base import LAB  # noqa: F401
from otel import KIND_CLIENT, Tracer, load_traces


class TracerTest(unittest.TestCase):
    def test_parent_child_and_duration(self):
        tr = Tracer()
        with tr.span("invoke_agent returns", **{"gen_ai.operation.name": "invoke_agent"}) as root:
            with tr.span("chat", kind=KIND_CLIENT, **{"gen_ai.operation.name": "chat"}):
                pass
        traces = tr.traces()
        self.assertEqual(len(traces), 1)
        spans = traces[0]["spans"]
        self.assertEqual([s["name"] for s in spans], ["invoke_agent returns", "chat"])
        self.assertIsNone(spans[0]["parent_span_id"])
        self.assertEqual(spans[1]["parent_span_id"], spans[0]["span_id"])
        self.assertEqual(spans[0]["trace_id"], spans[1]["trace_id"])
        self.assertEqual(len(spans[0]["trace_id"]), 32)
        self.assertEqual(len(spans[0]["span_id"]), 16)
        self.assertGreaterEqual(spans[0]["duration_ms"], spans[1]["duration_ms"])
        self.assertEqual(spans[0]["status"], "OK")

    def test_error_status_from_exception_and_export(self):
        tr = Tracer()
        with self.assertRaises(RuntimeError):
            with tr.span("execute_tool x"):
                raise RuntimeError("boom")
        sp = tr.spans[0].as_dict()
        self.assertEqual(sp["status"], "ERROR")
        self.assertEqual(sp["attributes"]["error.type"], "RuntimeError")
        otlp = tr.export_otlp()
        body = otlp["resourceSpans"][0]
        self.assertEqual(body["resource"]["attributes"][0]["value"]["stringValue"], "d1-agent")
        osp = body["scopeSpans"][0]["spans"][0]
        self.assertEqual(osp["status"]["code"], 2)
        self.assertEqual(len(osp["traceId"]), 32)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.json"
            tr.export_json(p)
            self.assertEqual(load_traces(p)[0]["spans"][0]["name"], "execute_tool x")


if __name__ == "__main__":
    unittest.main()
