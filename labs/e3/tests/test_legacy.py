from __future__ import annotations

import json
import unittest

from _base import LAB, is_solution, load_mod


class LegacyMapTest(unittest.TestCase):
    def test_practice_export_parses_with_the_profile(self):
        parse = load_mod("legacy").parse_export
        xml = (LAB / "data" / "practice" / "export.xml").read_text(encoding="utf-8")
        erp = json.loads((LAB / "data" / "practice" / "profile.json").read_text())["erp"]
        found = parse(xml, erp)
        self.assertEqual(found["WO-1001"]["status"], "in_shop")
        self.assertEqual(found["WO-1001"]["email"], "planning@oakmere.example")
        self.assertEqual(found["WO-1003"]["status"], "shipped")
        self.assertEqual(found["WO-1005"]["eta"], "2026-12-01")

    def test_holdout_dialect_needs_the_profile_map(self):
        parse = load_mod("legacy").parse_export
        xml = (LAB / "data" / "holdout" / "export.xml").read_text(encoding="utf-8")
        erp = json.loads((LAB / "data" / "holdout" / "profile.json").read_text())["erp"]
        found = parse(xml, erp)
        if is_solution():
            self.assertEqual(found["WO-2001"]["status"], "in_shop")
            self.assertEqual(found["WO-2001"]["email"], "scheduler@northshore.example")
            self.assertEqual(found["WO-2001"]["eta"], "2026-12-20")
            self.assertEqual(found["WO-2002"]["status"], "ready_for_ship")
        else:
            # Hard-coded Oakmere tags see none of the Northshore <WO> items.
            self.assertFalse(found)

    def test_solution_parser_follows_a_third_dialect(self):
        if not is_solution():
            self.skipTest("starter is hard-coded to Oakmere tags")
        parse = load_mod("legacy").parse_export
        xml = (
            '<Pack notice="FICTIONAL DATA. Invented for the E3 lab. No real personal data.">'
            '<Job job_id="J-1" addr="desk@contoso.example"><Name>Contoso Tooling</Name>'
            "<Code>WIP</Code><When>20261225</When></Job></Pack>"
        )
        erp = {
            "item": "Job",
            "fields": {
                "order_id": {"attr": "job_id"},
                "customer": {"path": "Name"},
                "email": {"attr": "addr"},
                "status": {"path": "Code"},
                "eta": {"path": "When", "date": "yyyymmdd"},
            },
            "status_map": {"WIP": "in_shop"},
        }
        found = parse(xml, erp)
        self.assertEqual(found["J-1"]["customer"], "Contoso Tooling")
        self.assertEqual(found["J-1"]["status"], "in_shop")
        self.assertEqual(found["J-1"]["eta"], "2026-12-25")
        self.assertEqual(found["J-1"]["email"], "desk@contoso.example")
