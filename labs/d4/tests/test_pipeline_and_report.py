from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from accounting import load_catalog, load_tasks
from baseline import Baseline
from eval_score import score
from review import problems

from _base import LAB, is_solution, load_mod


def _run(factory, tasks, catalog):
    pipe = factory(catalog)
    return [pipe.handle(t["question"]).as_dict() for t in tasks]


class PipelineTests(unittest.TestCase):
    def test_baseline_is_perfect_and_has_no_cache_hits(self):
        catalog = load_catalog()
        tasks = load_tasks("tasks.json")
        # delay_ms still applies inside Tools; keep this test on full 80ms? 24*80ms ~ 2s, ok.
        turns = _run(Baseline, tasks, catalog)
        sc = score(turns, tasks)
        self.assertEqual(sc["passes"], 24)
        self.assertTrue(all(not t["cache_hit"] for t in turns))
        self.assertTrue(all(t["cost_usd"] > 0 for t in turns))

    def test_engineered_path_matches_the_target(self):
        catalog = load_catalog()
        tasks = load_tasks("tasks.json")
        turns_b = _run(Baseline, tasks, catalog)
        turns_a = _run(lambda c: load_mod("pipeline").Pipeline(c), tasks, catalog)
        before = sum(t["cost_usd"] for t in turns_b)
        after = sum(t["cost_usd"] for t in turns_a)
        sc_b = score(turns_b, tasks)
        sc_a = score(turns_a, tasks)
        cut = (before - after) / before
        if is_solution():
            self.assertGreaterEqual(sc_a["pass_rate"], sc_b["pass_rate"])
            self.assertGreaterEqual(cut, 0.5)
            self.assertGreaterEqual(sum(1 for t in turns_a if t["cache_hit"]), 4)
        else:
            # starter is the naive path: no 50% cut
            self.assertLess(cut, 0.5)

    def test_solution_report_has_the_required_labels(self):
        if not is_solution():
            self.skipTest("starter dumps JSON, which review rejects; the exam grades the report")
        report = load_mod("report")
        summary = {
            "ok": True,
            "cost_cut": 0.62,
            "pricing_updated": "2026-12-01",
            "task_file": "tasks.json",
            "before": {"score": {"n": 24, "passes": 24, "pass_rate": 1.0}, "cost_usd": 0.004, "latency_ms": 2000,
                       "cache_hits": 0, "cheap_calls": 0, "expensive_calls": 24},
            "after": {"score": {"n": 24, "passes": 24, "pass_rate": 1.0}, "cost_usd": 0.0015, "latency_ms": 1400,
                      "cache_hits": 4, "cheap_calls": 14, "expensive_calls": 6},
        }
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "report.html"
            report.render(summary, dest)
            self.assertEqual(problems(dest), [])
