"""Provided plumbing: tools, parser, policy engine, stats."""

import json
import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

import common  # noqa: E402
from policy_engine import decide, load_orders  # noqa: E402


class Tools(unittest.TestCase):
    def test_order_lookup_adds_days(self):
        rec = json.loads(common.get_order("O-1004"))
        self.assertEqual(rec["days_since_delivery"], 8)
        self.assertIn("error", json.loads(common.get_order("O-9999")))

    def test_policy_sections(self):
        self.assertIn("restocking fee", common.get_policy("electronics"))
        self.assertIn("unknown section", common.get_policy("nope"))

    def test_calculator_is_arithmetic_only(self):
        self.assertEqual(common.calculate("80 * 0.85 + (70 + 50)"), 188.0)
        for bad in ("__import__('os')", "open('x')", "2 ** 100000", "a + 1"):
            with self.assertRaises(Exception):
                common.calculate(bad)

    def test_parse_answer(self):
        self.assertEqual(common.parse_answer('Days 8 <= 15.\n{"eligible": true, "refund_usd": "34"}'),
                         {"eligible": True, "refund_usd": 34.0})
        self.assertIsNone(common.parse_answer('{"eligible": "yes", "refund_usd": 3}'))
        self.assertIsNone(common.parse_answer("no json here"))

    def test_parse_json_tail_prefers_the_outer_list(self):
        self.assertEqual(common.parse_json_tail('[\n {"item": "x", "condition": "opened"}\n]'),
                         [{"item": "x", "condition": "opened"}])
        self.assertEqual(common.parse_json_tail('{"tool": "a", "args": {"b": 1}}', "tool")["tool"], "a")


class Gold(unittest.TestCase):
    def test_cases_gold_matches_the_policy_engine(self):
        orders = load_orders()
        cases = common.load_cases()
        self.assertEqual(len(cases), 18)
        for c in cases:
            self.assertEqual(decide(orders[c["order_id"]], c["facts"]["conditions"]), c["gold"], c["id"])

    def test_every_rule_is_exercised(self):
        golds = {c["id"]: c["gold"]["refund_usd"] for c in common.load_cases()}
        self.assertEqual(golds["c05"], 34.0)   # restocking fee
        self.assertEqual(golds["c08"], 260.0)  # defective + shipping
        self.assertEqual(golds["c14"], 188.0)  # multi-item, plus tier
        self.assertEqual(golds["c15"], 0.0)    # defective but past 90 days


if __name__ == "__main__":
    unittest.main()
