from __future__ import annotations
import unittest
from _base import load_mod

class IndustryTests(unittest.TestCase):
    def test_required_controls_by_sector(self):
        fn = load_mod("industry").required_controls
        self.assertIn("glba", fn("finance"))
        self.assertIn("hipaa_baa", fn("healthcare"))
        self.assertIn("minimum_necessary", fn("healthcare"))
        self.assertIn("residency_in_jurisdiction", fn("public"))
        self.assertNotIn("hipaa_baa", fn("finance"))

    def test_fedramp_without_authorization_is_an_overclaim(self):
        fn = load_mod("industry").overclaims
        self.assertIn("fedramp", fn("public", ["fedramp"], {"fedramp": False}))
        self.assertEqual(fn("public", ["fedramp"], {"fedramp": True}), [])

    def test_hipaa_is_not_cover_for_a_bank_review(self):
        fn = load_mod("industry").overclaims
        self.assertIn("hipaa_as_bank_cover", fn("finance", ["hipaa_baa"], {}))
