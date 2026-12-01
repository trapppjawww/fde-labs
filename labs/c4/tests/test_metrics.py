from __future__ import annotations
import unittest
from runtime.metrics import pass_at_k, pass_hat_k, task_rates

class MetricsTest(unittest.TestCase):
    def test_n_equals_k_four(self):
        self.assertEqual(pass_at_k(4, 4, 4), 1.0)
        self.assertEqual(pass_hat_k(4, 4, 4), 1.0)
        self.assertEqual(pass_at_k(3, 4, 4), 1.0)
        self.assertEqual(pass_hat_k(3, 4, 4), 0.0)
        self.assertEqual(pass_at_k(0, 4, 4), 0.0)
        self.assertEqual(pass_hat_k(0, 4, 4), 0.0)

    def test_task_rates_for_two_of_four(self):
        rates = task_rates([True, True, False, False], k=4)
        self.assertEqual(rates["successes"], 2)
        self.assertEqual(rates["pass1"], 0.5)
        self.assertEqual(rates["pass_at_k"], 1.0)
        self.assertEqual(rates["pass_hat_k"], 0.0)
