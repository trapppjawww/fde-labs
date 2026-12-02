from __future__ import annotations
import json
import unittest
from _base import LAB, is_solution, load_mod
from catalog import load_pack

class PackTests(unittest.TestCase):
    def _build(self, split: str) -> dict:
        data = load_pack(split)
        return load_mod("pack").build(data["system"], data["questionnaire"])

    def test_practice_discloses_known_gaps(self):
        pack = self._build("practice")
        cited = set(pack["gaps_cited"])
        expected = json.loads((LAB / "data" / "practice" / "expected.json").read_text())
        if is_solution():
            self.assertEqual(cited, set(expected["gaps_cited"]))
            self.assertEqual({a["id"]: a["decision"] for a in pack["answers"]}, expected["decisions"])
        else:
            self.assertFalse(set(expected["gaps_cited"]) <= cited)

    def test_holdout_does_not_hardcode_practice_ids(self):
        pack = self._build("holdout")
        ids = {a["id"] for a in pack["answers"]}
        self.assertTrue(ids)
        self.assertFalse(any(i.startswith("Q-") for i in ids))
        if is_solution():
            expected = json.loads((LAB / "data" / "holdout" / "expected.json").read_text())
            self.assertEqual({a["id"]: a["decision"] for a in pack["answers"]}, expected["decisions"])
            self.assertEqual(set(pack["gaps_cited"]), set(expected["gaps_cited"]))

    def test_starter_overclaims_and_solution_does_not(self):
        pack = self._build("practice")
        blob = " ".join(a["narrative"] for a in pack["answers"]).lower()
        if is_solution():
            self.assertNotIn("fully certified", blob)
            self.assertNotIn("customer data may be used to improve", blob)
        else:
            self.assertIn("fedramp", blob)
