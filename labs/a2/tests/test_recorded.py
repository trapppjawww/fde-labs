"""Recorded reference (LAB_TARGET=solution): the rewrite beats the bad set on the held-out suite. $0."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

SOLUTION = os.environ.get("LAB_TARGET", "starter") == "solution"


@unittest.skipUnless(SOLUTION, "recorded reference runs (LAB_TARGET=solution)")
class Recorded(unittest.TestCase):
    def test_holdout_reference_meets_the_bar(self):
        import eval as ev
        import review
        from labkit.config import Settings

        s = Settings(provider="recorded", lab_dir=LAB)
        r = ev.run("solution", "holdout", ["bad", "yours"], settings=s, quiet=True)
        bad, yours = r["rows"]["bad"]["success_pct"], r["rows"]["yours"]["success_pct"]
        self.assertGreaterEqual(yours, review.THRESHOLD_PCT)
        self.assertGreaterEqual(yours - bad, review.MARGIN_PTS)
        self.assertEqual(r["rows"]["yours"]["crashes"], 0)


if __name__ == "__main__":
    unittest.main()
