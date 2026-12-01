from __future__ import annotations

import time
import unittest

from accounting import load_catalog
from tools import Tools


class ParallelTests(unittest.TestCase):
    def test_parallel_is_faster_than_serial_on_this_box(self):
        catalog = load_catalog()
        calls = [("lookup_order", "ORD-100"), ("lookup_policy", "shipping")]
        serial = Tools(catalog, delay_ms=80)
        t0 = time.perf_counter()
        a = serial.run(calls, parallel=False)
        serial_ms = (time.perf_counter() - t0) * 1000
        par = Tools(catalog, delay_ms=80)
        t1 = time.perf_counter()
        b = par.run(calls, parallel=True)
        par_ms = (time.perf_counter() - t1) * 1000
        self.assertEqual(a[0]["id"], "ORD-100")
        self.assertEqual(b[0]["id"], "ORD-100")
        self.assertEqual(a[1]["topic"], "shipping")
        # two 80ms waits vs one: leave a wide margin for a busy box
        self.assertGreater(serial_ms, 140)
        self.assertLess(par_ms, serial_ms - 40)
