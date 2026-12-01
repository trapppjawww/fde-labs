from __future__ import annotations

import unittest

from fictional import scan_tree

from _base import LAB


class FictionalDataTest(unittest.TestCase):
    def test_practice_and_holdout_are_fictional(self):
        for name in ("practice", "holdout"):
            issues = scan_tree(LAB / "data" / name)
            self.assertEqual(issues, [], issues)
