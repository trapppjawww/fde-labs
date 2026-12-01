from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import review
from tests._base import LAB, is_solution, load_mod


class ConfigTest(unittest.TestCase):
    def test_loader_honors_a_one_line_outputs_swap(self):
        cfg_mod = load_mod("config")
        regress = cfg_mod.load_config(LAB / "experiments" / "regress.json")
        if is_solution():
            self.assertEqual(regress["outputs"], "regress")
            self.assertEqual(regress["prompt"], "v-bad")
            small = cfg_mod.load_config(LAB / "experiments" / "small.json")
            self.assertEqual(small.get("limit"), 8)
        else:
            # starter ignores the swap and always scores baseline
            self.assertEqual(regress["outputs"], "baseline")


class DashboardTest(unittest.TestCase):
    def test_reference_dashboard_covers_the_review(self):
        dash = load_mod("dashboard")
        result = {
            "n": 40, "passes": 16, "pass_rate": 0.4, "wilson95": [0.26, 0.55],
            "config": {"id": "regress", "model": "recorded", "prompt": "v-bad", "outputs": "regress"},
            "by_kind": {"policy": {"n": 20, "passes": 12}, "lookup": {"n": 10, "passes": 4}, "account": {"n": 10, "passes": 0}},
            "failed_checks": {"no_pii": 10, "required_tool": 5, "policy": 9},
        }
        baseline = {"n": 40, "passes": 34, "pass_rate": 0.85}
        decision = {"block": True, "reason": "pass rate dropped"}
        html = dash.render(result, baseline, decision)
        if is_solution():
            self.assertEqual(review.problems(html), [])
            self.assertIn("customers", html.lower())
            self.assertIn("95%", html)
            self.assertIn("do not ship", html.lower())
            self.assertIn("$0", html)
        else:
            self.assertTrue(review.problems(html))
