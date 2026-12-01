from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from compare import problems
from review import problems as report_problems

from _base import LAB, is_solution, load_mod


class PipelineTests(unittest.TestCase):
    def _run(self, dump: Path, tmp: Path):
        pipe = load_mod("pipeline").Pipeline()
        dest = tmp / "clean.json"
        dash = tmp / "report.html"
        summary = pipe.run(dump, dest, dash)
        return summary, dash

    def test_practice_matches_gold_only_for_the_solution(self):
        expected = json.loads((LAB / "data" / "practice" / "expected.json").read_text())
        with tempfile.TemporaryDirectory() as td:
            summary, dash = self._run(LAB / "data" / "practice" / "dump", Path(td))
            issues = problems(summary, expected)
            if is_solution():
                self.assertEqual(issues, [])
                self.assertTrue(summary.get("contract_holds"))
                self.assertEqual(report_problems(dash), [])
            else:
                self.assertTrue(issues)

    def test_starter_misses_the_non_csv_sources(self):
        if is_solution():
            self.skipTest("solution is complete")
        with tempfile.TemporaryDirectory() as td:
            summary, _ = self._run(LAB / "data" / "practice" / "dump", Path(td))
            self.assertEqual(summary.get("counts", {}).get("orders"), 0)
            self.assertEqual(summary.get("counts", {}).get("invoices"), 0)
