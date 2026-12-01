from __future__ import annotations

import unittest

from fictional import scan_tree

from _base import LAB


class FictionalTests(unittest.TestCase):
    def test_practice_dump_is_synthetic(self):
        self.assertEqual(scan_tree(LAB / "data" / "practice" / "dump"), [])

    def test_holdout_dump_is_synthetic(self):
        self.assertEqual(scan_tree(LAB / "data" / "holdout" / "dump"), [])

    def test_expected_tables_use_reserved_domains_and_555_phones(self):
        import json
        for name in ("practice", "holdout"):
            exp = json.loads((LAB / "data" / name / "expected.json").read_text())
            for c in exp["customers"]:
                self.assertTrue(c["email"].endswith(".example"), c)
                self.assertRegex(c["phone"], r"^\+1-555-010-\d{4}$")
