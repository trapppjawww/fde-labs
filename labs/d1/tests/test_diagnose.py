from __future__ import annotations

import unittest

from _base import LAB, diagnose
from otel import load_traces


class DiagnoseTest(unittest.TestCase):
    def test_practice_incident_is_lookup_order(self):
        r = diagnose.find_regression(load_traces(LAB / "data" / "baseline.json"),
                                     load_traces(LAB / "data" / "incident.json"))
        self.assertEqual(r["span_name"], "execute_tool lookup_order")
        self.assertEqual(r["operation"], "execute_tool")
        self.assertEqual(r["tool_or_model"], "lookup_order")
        self.assertGreaterEqual(r["ratio"], 50)

    def test_does_not_blame_the_parent_agent(self):
        # The parent invoke_agent is also slower (it contains the tool), but the leaf is the cause.
        r = diagnose.find_regression(load_traces(LAB / "data" / "baseline.json"),
                                     load_traces(LAB / "data" / "incident.json"))
        self.assertNotEqual(r["span_name"], "invoke_agent returns")


if __name__ == "__main__":
    unittest.main()
