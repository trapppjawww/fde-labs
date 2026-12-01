from __future__ import annotations

import unittest

from runtime.clock import Clock


class ClockTest(unittest.TestCase):
    def test_parallel_is_max_not_sum(self):
        c = Clock()
        c.serial(10)
        c.parallel([40, 25, 10])
        c.serial(5)
        self.assertEqual(c.ms, 10 + 40 + 5)
