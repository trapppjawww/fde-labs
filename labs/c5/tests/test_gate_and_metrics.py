from __future__ import annotations

import unittest

from metrics import customers_affected, wilson
from tests._base import is_solution, load_mod


class MetricsTest(unittest.TestCase):
    def test_wilson_is_inside_unit_interval_and_widens_for_small_n(self):
        lo40, hi40 = wilson(34, 40)
        lo8, hi8 = wilson(7, 8)
        self.assertGreaterEqual(lo40, 0)
        self.assertLessEqual(hi40, 1)
        self.assertLess(lo40, 34 / 40)
        self.assertGreater(hi40, 34 / 40)
        self.assertGreater(hi8 - lo8, hi40 - lo40)

    def test_customers_affected_is_a_rate_gap_times_n(self):
        self.assertAlmostEqual(customers_affected(0.7, 0.85, 40), 6.0, places=9)
        self.assertAlmostEqual(customers_affected(0.9, 0.85, 40), -2.0, places=9)


class GateTest(unittest.TestCase):
    def test_gate_blocks_a_real_drop_and_a_tiny_sample(self):
        gate = load_mod("gate")
        baseline = {"pass_rate": 0.85, "n": 40, "passes": 34, "max_drop": 0.05, "min_samples": 30}
        drop = gate.decide({"n": 40, "passes": 16, "pass_rate": 0.4, "config": {}}, baseline)
        tiny = gate.decide({"n": 8, "passes": 7, "pass_rate": 0.875, "config": {}}, baseline)
        hold = gate.decide({"n": 40, "passes": 38, "pass_rate": 0.95, "config": {}}, baseline)
        same = gate.decide({"n": 40, "passes": 34, "pass_rate": 0.85, "config": {}}, baseline)
        if is_solution():
            self.assertTrue(drop["block"])
            self.assertTrue(tiny["block"])
            self.assertFalse(hold["block"])
            self.assertFalse(same["block"])
        else:
            self.assertFalse(drop["block"])
            self.assertFalse(tiny["block"])
