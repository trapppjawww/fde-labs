from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _base import LAB
import review
from corpus import accuracy, cohen_kappa


class KappaTest(unittest.TestCase):
    def test_perfect_and_chance(self):
        self.assertEqual(cohen_kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"]), 1.0)
        self.assertEqual(accuracy(["a", "b"], ["a", "x"]), 0.5)
        # two raters, balanced labels, no agreement beyond the base rate of 0.5
        k = cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"])
        self.assertEqual(k, 0.0)


class ReviewTest(unittest.TestCase):
    def test_solution_matches_expert(self):
        r = review.evaluate(LAB / "solution", LAB)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["agreement"]["n"], 100)
        self.assertEqual(r["agreement"]["kappa"], 1.0)
        self.assertEqual(r["agreement"]["accuracy"], 1.0)

    def test_starter_is_not_done(self):
        r = review.evaluate(LAB / "starter", LAB)
        self.assertFalse(r["ok"])
        self.assertTrue(r["problems"])

    def test_mapping_renamed_ids(self):
        tax = json.loads((LAB / "data" / "expert_taxonomy.json").read_text())
        # rename one failure id
        for c in tax["categories"]:
            if c["id"] == "pii_leak":
                c["id"] = "leaked_contact"
        tax["priority"] = [("leaked_contact" if x == "pii_leak" else x) for x in tax["priority"]]
        ann = json.loads((LAB / "solution" / "annotations.json").read_text())
        for item in ann["items"].values():
            if item["primary"] == "pii_leak":
                item["primary"] = "leaked_contact"
            item["tags"] = ["leaked_contact" if t == "pii_leak" else t for t in item.get("tags") or []]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "taxonomy.json").write_text(json.dumps(tax))
            (p / "annotations.json").write_text(json.dumps(ann))
            (p / "mapping.json").write_text(json.dumps({"leaked_contact": "pii_leak"}))
            r = review.evaluate(p, LAB)
            self.assertTrue(r["ok"], r)
            self.assertEqual(r["agreement"]["kappa"], 1.0)


if __name__ == "__main__":
    unittest.main()
