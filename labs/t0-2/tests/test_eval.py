"""t0-2 tests: scorer behaviour + recorded results for v0 and the reference prompt ($0, no key)."""

import unittest
from pathlib import Path

import eval as ev
from labkit.config import Settings

LAB = Path(__file__).resolve().parent.parent
REC = Settings(provider="recorded", lab_dir=LAB)


class ScorerTests(unittest.TestCase):
    def test_parse_strict_contract(self):
        self.assertEqual(ev.parse('{"category": "billing", "urgent": false}'), {"category": "billing", "urgent": False})
        self.assertIsNone(ev.parse('```json\n{"category": "billing", "urgent": false}\n```'))
        self.assertIsNone(ev.parse('{"category": "Billing", "urgent": false}'))
        self.assertIsNone(ev.parse('{"category": "billing", "urgent": "no"}'))
        self.assertIsNone(ev.parse('{"category": "billing", "urgent": false, "why": "x"}'))
        self.assertIsNone(ev.parse("This is a billing ticket."))

    def test_score(self):
        cases = [{"id": "a", "category": "billing", "urgent": False}, {"id": "b", "category": "other", "urgent": True}]
        r = ev.score(cases, ['{"category": "billing", "urgent": false}', '{"category": "other", "urgent": false}'])
        self.assertEqual((r["format_pct"], r["category_pct"], r["urgent_pct"], r["pass_pct"]), (100.0, 100.0, 50.0, 50.0))

    def test_datasets(self):
        self.assertEqual(len(ev.load_cases("dev")), 30)
        self.assertEqual(len(ev.load_cases("holdout")), 10)


class RecordedTests(unittest.TestCase):
    def test_reference_prompt_beats_brittle_prompt_on_holdout(self):
        v0 = ev.run_prompt(LAB / "prompts" / "v0_brittle.txt", "holdout", REC)
        v1 = ev.run_prompt(LAB / "solution" / "prompt_v1.txt", "holdout", REC)
        self.assertGreaterEqual(v1["pass_pct"] - v0["pass_pct"], 50)
        self.assertEqual(v1["format_pct"], 100.0)

    def test_dev_recordings_complete(self):
        for p in ("prompts/v0_brittle.txt", "solution/prompt_v1.txt"):
            self.assertEqual(ev.run_prompt(LAB / p, "dev", REC)["n"], 30)


if __name__ == "__main__":
    unittest.main()
