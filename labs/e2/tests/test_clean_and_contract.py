from __future__ import annotations

import json
import unittest

from _base import LAB, is_solution, load_mod


class CleanAndContractTests(unittest.TestCase):
    def test_normalize_helpers_on_the_solution(self):
        if not is_solution():
            self.skipTest("starter has no normalize helpers")
        clean = load_mod("clean")
        self.assertEqual(clean.normalize_date("11/18/2026"), "2026-11-18")
        self.assertEqual(clean.normalize_date("11/22/26"), "2026-11-22")
        self.assertEqual(clean.normalize_date("10 Nov 2026"), "2026-11-10")
        self.assertEqual(clean.normalize_date("2026.11.16"), "2026-11-16")
        self.assertEqual(clean.normalize_date(46293), "2026-09-28")
        self.assertEqual(clean.normalize_money("$42.00"), 42.00)
        self.assertEqual(clean.normalize_money("USD 27.00"), 27.00)
        self.assertEqual(clean.normalize_money("9,50"), 9.50)
        self.assertNotEqual(clean.normalize_money("9,50"), 950)
        self.assertEqual(clean.normalize_status("Canceled"), "cancelled")
        self.assertEqual(clean.normalize_status("in fulfillment"), "processing")
        self.assertEqual(clean.normalize_phone("(555) 010-0100"), "+1-555-010-0100")
        self.assertEqual(clean.normalize_phone("5550100100"), "+1-555-010-0100")

    def test_contract_rejects_a_bad_row_only_in_the_solution(self):
        validate = load_mod("validate")
        contract = json.loads((LAB / "data" / "contract.json").read_text())
        good = json.loads((LAB / "data" / "practice" / "expected.json").read_text())
        if is_solution():
            self.assertEqual(validate.validate(good, contract), [])
            bad = {
                "customers": list(good["customers"]),
                "orders": list(good["orders"]) + [{
                    "order_id": "ORD-999",
                    "customer_id": "CUS-999",
                    "placed_on": "11/18/2026",
                    "status": "Shipped",
                    "total_usd": "42.00",
                }],
                "invoices": list(good["invoices"]),
            }
            codes = {i["code"] for i in validate.validate(bad, contract)}
            self.assertTrue({"fk", "type", "enum"} & codes, codes)
        else:
            self.assertEqual(validate.validate(good, contract), [])
            self.assertEqual(validate.validate({"customers": [], "orders": [], "invoices": []}, contract), [])
