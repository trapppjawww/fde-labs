from __future__ import annotations

import unittest

from _base import LAB  # noqa: F401
from metrics import citations, normalize, recall_at_k


class MetricsTest(unittest.TestCase):
    def test_recall_at_k(self):
        hits = [{"doc_id": "a"}, {"doc_id": "b"}]
        self.assertEqual(recall_at_k(["a"], hits), 1.0)
        self.assertEqual(recall_at_k(["a", "c"], hits), 0.5)
        self.assertEqual(recall_at_k([], hits), 1.0)

    def test_normalize_months_and_times(self):
        self.assertIn(normalize("12-month"), normalize("a 12 months warranty"))
        self.assertIn(normalize("10:00-14:00"), normalize("from 10:00 to 14:00 Pacific"))

    def test_citations_bracket_and_backtick(self):
        self.assertEqual(citations("See [public/warranty.md] please."), ["public/warranty.md"])
        self.assertEqual(citations("See `eng/deploy.md`."), ["eng/deploy.md"])
