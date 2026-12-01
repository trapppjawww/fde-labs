from __future__ import annotations

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from _base import LAB
import dataset
from corpus import read_jsonl, write_jsonl
from data.make_golden import build, META


class PoolTest(unittest.TestCase):
    def test_pool_shape(self):
        traces = read_jsonl(LAB / "data" / "traces_pool.jsonl")
        labels = read_jsonl(LAB / "data" / "expert_labels_pool.jsonl")
        self.assertEqual(len(traces), 420)
        self.assertEqual([t["id"] for t in traces], [l["id"] for l in labels])
        src = Counter(t["source"] for t in traces)
        self.assertEqual(src["prod_sample"], 400)
        self.assertEqual(src["synthetic"], 20)
        lab = {l["id"]: l["primary"] for l in labels}
        organic_fail = sum(1 for t in traces if t["source"] == "prod_sample" and lab[t["id"]] != "ok")
        self.assertEqual(organic_fail, 250)
        for t in traces:
            if t["source"] == "synthetic":
                self.assertTrue(t.get("synthetic_dimension"))
            self.assertEqual(t["version"], "corpus-v1")
            self.assertIn("collected_at", t)


class RubricTest(unittest.TestCase):
    def test_solution_passes_and_is_reproducible(self):
        r = dataset.evaluate(LAB / "solution", LAB)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["n"], 200)
        self.assertGreaterEqual(r["counts"]["organic_failures"], 50)
        self.assertGreaterEqual(r["counts"]["splits"]["test"], 1)
        rebuilt = build()
        existing = read_jsonl(LAB / "solution" / "cases.jsonl")
        self.assertEqual(rebuilt, existing)
        self.assertEqual(json.loads((LAB / "solution" / "dataset.json").read_text())["name"], META["name"])

    def test_starter_fails(self):
        r = dataset.evaluate(LAB / "starter", LAB)
        self.assertFalse(r["ok"])
        self.assertTrue(any("200" in p for p in r["problems"]))

    def test_overlap_and_missing_dimension_are_caught(self):
        meta, cases = dataset.load_dataset(LAB / "solution")
        # copy with a dev/test id overlap and a stripped synthetic dimension
        bad = [dict(c) for c in cases]
        syn = next(c for c in bad if c["source"] == "synthetic")
        syn.pop("synthetic_dimension", None)
        # put one test id into dev as well
        t = next(c for c in bad if c["split"] == "test")
        extra = dict(t)
        extra["id"] = t["id"]  # same id, also mark as dev — but unique-id check fires first
        # instead flip one dev row to use the test id
        d = next(c for c in bad if c["split"] == "dev")
        d["id"] = t["id"]
        d["source"] = t["source"]
        d["primary"] = t["primary"]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "dataset.json").write_text(json.dumps(meta))
            write_jsonl(p / "cases.jsonl", bad)
            r = dataset.evaluate(p, LAB)
            self.assertFalse(r["ok"])
            blob = " ".join(r["problems"])
            self.assertIn("share ids", blob)
            self.assertIn("synthetic_dimension", blob)


if __name__ == "__main__":
    unittest.main()
