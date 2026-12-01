from __future__ import annotations

import unittest

from _base import LAB  # noqa: F401
from metrics import confusion


class MetricsTest(unittest.TestCase):
    def test_perfect_fail_class(self):
        gold = [False, False, True, True]  # two fails, two passes
        pred = [False, False, True, True]
        m = confusion(gold, pred)
        self.assertEqual(m["tp"], 2)
        self.assertEqual(m["tn"], 2)
        self.assertEqual(m["fp"], 0)
        self.assertEqual(m["fn"], 0)
        self.assertEqual(m["accuracy"], 1.0)
        self.assertEqual(m["recall_fail"], 1.0)
        self.assertEqual(m["precision_fail"], 1.0)
        self.assertEqual(m["kappa"], 1.0)

    def test_constant_no_has_recall_one_but_kappa_zero(self):
        # always predict fail (pred_pass=False)
        gold = [False, False, True, True]
        pred = [False, False, False, False]
        m = confusion(gold, pred)
        self.assertEqual(m["recall_fail"], 1.0)
        self.assertEqual(m["kappa"], 0.0)

    def test_missed_fails(self):
        gold = [False, False, True, True]
        pred = [True, True, True, True]  # always pass
        m = confusion(gold, pred)
        self.assertEqual(m["recall_fail"], 0.0)
        self.assertEqual(m["fn"], 2)


if __name__ == "__main__":
    unittest.main()
