from __future__ import annotations

import unittest

from _base import LAB
from fictional import NOTICE, scan_tree


class FictionalDataTest(unittest.TestCase):
    def test_notice_constant(self):
        self.assertIn("FICTIONAL DATA", NOTICE)
        self.assertIn("No real personal", NOTICE)

    def test_practice_and_holdout_are_fictional(self):
        for name in ("practice", "holdout"):
            issues = scan_tree(LAB / "data" / name)
            self.assertEqual(issues, [], issues)
