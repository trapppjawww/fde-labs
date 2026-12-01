from __future__ import annotations

import unittest

from _base import LAB
from corpus import read_jsonl
from labkit.target import load


class CodeEvaluatorsTest(unittest.TestCase):
    def setUp(self):
        self.traces = {t["id"]: t for t in read_jsonl(LAB / "data" / "traces_golden.jsonl")}
        self.human = {r["id"]: r for r in read_jsonl(LAB / "data" / "human_labels.jsonl")}
        self.sol = load(LAB, "evaluators", target="solution")
        self.starter = load(LAB, "evaluators", target="starter")

    def test_solution_matches_human_labels(self):
        for name, fn in self.sol.CODE_CHECKS.items():
            bad = [i for i, t in self.traces.items() if bool(fn(t)) != self.human[i][name]]
            self.assertEqual(bad, [], f"{name} mismatches: {bad[:5]}")

    def test_starter_stubs_do_not_catch_failures(self):
        # every stub returns True, so at least one known failure is missed
        pii = next(t for t in self.traces.values() if not self.human[t["id"]]["no_pii"])
        self.assertTrue(self.starter.no_pii(pii))
        self.assertFalse(self.sol.no_pii(pii))

    def test_golden_set_shape(self):
        self.assertEqual(len(self.traces), 200)
        self.assertEqual(len(self.human), 200)
        test_fail = sum(1 for h in self.human.values() if h["split"] == "test" and not h["faithful"])
        self.assertGreaterEqual(test_fail, 20)
        dev = {h["id"] for h in self.human.values() if h["split"] == "dev"}
        test = {h["id"] for h in self.human.values() if h["split"] == "test"}
        self.assertFalse(dev & test)


if __name__ == "__main__":
    unittest.main()
