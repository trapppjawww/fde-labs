"""Graded tests for starter/costs.py (LAB_TARGET picks starter or solution)."""

import json
import unittest
from pathlib import Path

from labkit.target import load

LAB = Path(__file__).resolve().parent.parent
costs = load(LAB, "costs")
PRICE = {"input_per_mtok": 0.10, "output_per_mtok": 0.50, "cached_input_per_mtok": 0.01}


class CostTests(unittest.TestCase):
    def test_estimate_tokens(self):
        self.assertEqual(costs.estimate_tokens(""), 0)
        self.assertEqual(costs.estimate_tokens("hi"), 1)
        self.assertEqual(costs.estimate_tokens("a" * 400), 100)

    def test_call_cost_basic(self):
        self.assertAlmostEqual(costs.call_cost(PRICE, 1_000_000, 0), 0.10)
        self.assertAlmostEqual(costs.call_cost(PRICE, 0, 1_000_000), 0.50)
        self.assertAlmostEqual(costs.call_cost(PRICE, 2000, 1000), 0.0007)

    def test_call_cost_cached_is_part_of_input(self):
        # 1,000 input of which 800 cached: 200 fresh at 0.10 + 800 at 0.01
        self.assertAlmostEqual(costs.call_cost(PRICE, 1000, 0, cached_input_tokens=800), (200 * 0.10 + 800 * 0.01) / 1e6)

    def test_call_cost_without_cache_price(self):
        p = {"input_per_mtok": 1.0, "output_per_mtok": 2.0}
        self.assertAlmostEqual(costs.call_cost(p, 1000, 0, cached_input_tokens=500), 0.001)

    def test_monthly_cost_matches_workloads(self):
        data = json.loads((LAB / "workloads.json").read_text())
        expected = {"support-bot": 10.02, "doc-summaries": 18.0, "agent-loop": 20.988}
        for name, w in data["workloads"].items():
            self.assertAlmostEqual(costs.monthly_cost(w, data["price"]), expected[name], places=2, msg=name)


if __name__ == "__main__":
    unittest.main()
