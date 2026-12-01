from __future__ import annotations

import unittest

from tests._base import is_solution, load_mod


class LimiterTest(unittest.TestCase):
    def test_window_caps_a_key_and_resets(self):
        lim = load_mod("limiter").RateLimiter(limit=3, window_s=10)
        t = 100.0
        if not is_solution():
            # starter allows everything
            self.assertTrue(all(lim.allow("a", now=t + i) for i in range(5)))
            return
        self.assertTrue(lim.allow("a", now=t))
        self.assertTrue(lim.allow("a", now=t + 1))
        self.assertTrue(lim.allow("a", now=t + 2))
        self.assertFalse(lim.allow("a", now=t + 3))
        self.assertTrue(lim.allow("b", now=t + 3))  # a different client
        self.assertTrue(lim.allow("a", now=t + 10.01))  # window elapsed


if __name__ == "__main__":
    unittest.main()
