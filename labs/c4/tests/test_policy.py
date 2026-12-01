from __future__ import annotations
import unittest
from pathlib import Path
from _base import LAB, is_solution, load_mod
from runtime.runner import run_desk

class PolicyTest(unittest.TestCase):
    def test_reference_is_reliable_on_practice(self):
        if not is_solution():
            self.skipTest("starter is the flaky helpful refund policy")
        policy = load_mod("policy").Policy()
        summary = run_desk(policy, LAB / "data" / "practice")
        self.assertTrue(summary["ok"], summary)
        self.assertEqual(summary["pass_hat_4"], 1.0)
        self.assertEqual(summary["pass1"], 1.0)

    def test_starter_pass_hat_is_below_pass_at(self):
        if is_solution():
            self.skipTest("this contrast is for the starter policy")
        from starter.policy import Policy
        summary = run_desk(Policy(), LAB / "data" / "practice")
        self.assertLess(summary["pass_hat_4"], summary["pass_at_4"])
        self.assertLess(summary["pass_hat_4"], 1.0)
