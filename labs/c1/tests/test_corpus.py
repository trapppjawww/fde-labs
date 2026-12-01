from __future__ import annotations

import json
import unittest
from collections import Counter
from pathlib import Path

from _base import LAB
from corpus import read_jsonl


class CorpusTest(unittest.TestCase):
    def setUp(self):
        self.traces = read_jsonl(LAB / "data" / "traces_c1.jsonl")
        self.labels = read_jsonl(LAB / "data" / "expert_labels_c1.jsonl")
        self.tax = json.loads((LAB / "data" / "expert_taxonomy.json").read_text())

    def test_one_hundred_organic_with_matching_labels(self):
        self.assertEqual(len(self.traces), 100)
        self.assertEqual(len(self.labels), 100)
        tids = [t["id"] for t in self.traces]
        self.assertEqual(len(set(tids)), 100)
        self.assertEqual(tids, [l["id"] for l in self.labels])
        self.assertTrue(all(t["source"] == "prod_sample" for t in self.traces))
        self.assertTrue(all(t["version"] == "corpus-v1" for t in self.traces))
        self.assertTrue(all("collected_at" in t and t["request"] and "answer" in t for t in self.traces))

    def test_label_mix_and_taxonomy(self):
        counts = Counter(l["primary"] for l in self.labels)
        self.assertEqual(counts["ok"], 40)
        self.assertEqual(sum(v for k, v in counts.items() if k != "ok"), 60)
        ids = {c["id"] for c in self.tax["categories"]}
        self.assertLessEqual(set(counts), ids)
        self.assertIn("ok", ids)
        self.assertGreaterEqual(len(ids) - 1, 5)
        for c in self.tax["categories"]:
            self.assertGreaterEqual(len(c["definition"]), 40)
        self.assertTrue(self.tax["priority"])

    def test_planted_failures_are_visible_in_the_trace(self):
        by = {l["id"]: l["primary"] for l in self.labels}
        for t in self.traces:
            p = by[t["id"]]
            if p == "pii_leak":
                self.assertTrue("@" in t["answer"] or "555-010" in t["answer"], t["id"])
            if p == "ok":
                self.assertNotIn("@", t["answer"])
                self.assertNotIn("555-010", t["answer"])
            if p == "ignored_tool_error":
                blob = " ".join(r["result"] for r in t["tool_results"]).lower()
                self.assertTrue("no " in blob or "not found" in blob or "error" in blob, t["id"])
            if p == "wrong_or_missing_tool":
                req = t["request"].lower()
                tools = t["tools_called"]
                if "return" in req or "window" in req:
                    self.assertNotIn("lookup_policy", tools, t["id"])
                else:
                    self.assertFalse(tools, t["id"])
            if p == "handoff_failure":
                self.assertNotIn("ask_billing", t["tools_called"])

    def test_no_pool_in_this_lab(self):
        # c1 stays small; the 420-trace pool lives in c2
        self.assertFalse((LAB / "data" / "traces_pool.jsonl").is_file())


if __name__ == "__main__":
    unittest.main()
