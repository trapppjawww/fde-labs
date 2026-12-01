"""Costs must come from pricing.json (Research, 2026-12-01), not a handwritten table."""

from __future__ import annotations

import unittest

from labkit.pricing import estimate_cost, load_prices

from _base import LAB
from accounting import CHEAP, EXPENSIVE, approx_tokens, priced, prices


class AccountingTests(unittest.TestCase):
    def test_prices_are_the_research_table(self):
        table = prices()
        file_table = load_prices(LAB)
        self.assertEqual(table[CHEAP], file_table[CHEAP])
        self.assertEqual(table[EXPENSIVE], file_table[EXPENSIVE])
        self.assertEqual(table[CHEAP]["input_per_mtok"], 0.1)
        self.assertEqual(table[CHEAP]["output_per_mtok"], 0.5)
        self.assertEqual(table[EXPENSIVE]["input_per_mtok"], 1.0)
        self.assertEqual(table[EXPENSIVE]["output_per_mtok"], 5.0)

    def test_priced_matches_labkit_estimate_cost(self):
        for model, tin, tout in ((CHEAP, 800, 80), (EXPENSIVE, 800, 200), (CHEAP, 12, 3)):
            self.assertEqual(priced(model, tin, tout), estimate_cost(load_prices(LAB), model, tin, tout))

    def test_known_envelopes(self):
        # 800 in + 200 out on terra: 800/1e6*1 + 200/1e6*5 = 0.0018
        self.assertAlmostEqual(priced(EXPENSIVE, 800, 200), 0.0018, places=8)
        # same tokens on luna: 800/1e6*0.1 + 200/1e6*0.5 = 0.00018
        self.assertAlmostEqual(priced(CHEAP, 800, 200), 0.00018, places=8)

    def test_long_context_applies_to_the_whole_request(self):
        # pricing.json: luna "above" kicks in when input is strictly greater than 272000
        below = priced(CHEAP, 272000, 0)
        above = priced(CHEAP, 272001, 0)
        self.assertAlmostEqual(below, 272000 / 1_000_000 * 0.1, places=8)
        self.assertAlmostEqual(above, 272001 / 1_000_000 * 0.2, places=8)

    def test_approx_tokens_is_chars_over_four(self):
        self.assertEqual(approx_tokens(""), 0)
        self.assertEqual(approx_tokens("abcd"), 1)
        self.assertEqual(approx_tokens("abcdefgh"), 2)
