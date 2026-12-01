"""Behaviour of the reference tool set (runs only with LAB_TARGET=solution). Read it for ideas."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from crm import CRM, ToolError  # noqa: E402

SOLUTION = os.environ.get("LAB_TARGET", "starter") == "solution"


@unittest.skipUnless(SOLUTION, "reference behaviour (LAB_TARGET=solution)")
class Reference(unittest.TestCase):
    def setUp(self):
        from solution import tools

        self.t = tools
        self.crm = CRM()

    def call(self, tool, **a):
        return self.t.call(self.crm, tool, a)

    def test_fuzzy_names_and_wrong_field_hint(self):
        self.assertIn("John Smith", self.call("crm_find_contacts", name="Jon Smyth", company="Northwind"))
        with self.assertRaisesRegex(ToolError, "is a company: pass it as company="):
            self.call("crm_find_contacts", name="CTO", title="Initech")

    def test_account_overview_has_totals(self):
        out = self.call("crm_get_account", company="globex")
        self.assertIn("total $127,000", out)
        self.assertLess(len(out), 1200)

    def test_deal_search_filters_sort_totals_truncation(self):
        out = self.call("crm_find_deals", owner="me", closing_from="2026-12-01", closing_to="2026-12-31")
        self.assertTrue(out.startswith("3 deals match"))
        out = self.call("crm_find_deals", limit=1)
        self.assertIn("Umbrella patient portal", out)
        self.assertIn("13 more not shown", out)

    def test_stage_enum_synonyms_and_errors(self):
        self.assertIn("-> closed_won", self.call("crm_update_deal_stage", deal="Globex expansion", stage="won"))
        with self.assertRaisesRegex(ToolError, "one of"):
            self.call("crm_update_deal_stage", deal="dl_305", stage="almost done")
        with self.assertRaisesRegex(ToolError, "no deal with id"):
            self.call("crm_update_deal_stage", deal="dl_999", stage="proposal")
        self.assertEqual(len(self.crm.writes), 1)

    def test_dates_resolved_or_refused(self):
        self.assertIn("due 2026-12-04 (Friday)", self.call("crm_create_task", title="Call Dana", due_date="this friday",
                                                          related_to="Dana Lee"))
        with self.assertRaisesRegex(ToolError, "ambiguous"):
            self.call("crm_create_task", title="x", due_date="next friday")
        with self.assertRaisesRegex(ToolError, "in the past"):
            self.call("crm_create_task", title="x", due_date="2026-11-01")

    def test_notes_by_name(self):
        self.assertIn("Umbrella Health (co_104)", self.call("crm_add_note", about="company", name="Umbrella", text="SOC 2"))


if __name__ == "__main__":
    unittest.main()
