from __future__ import annotations

import json
import unittest

from compare import problems as result_problems
from runtime import run_task
from starter.policy import Policy as NaivePolicy

from _base import LAB, is_solution, load_mod


class PolicyTest(unittest.TestCase):
    def test_practice_matches_gold_for_the_solution(self):
        if not is_solution():
            self.skipTest("starter still preloads the archive")
        self._assert_set("practice")

    def test_holdout_matches_gold_for_the_solution(self):
        if not is_solution():
            self.skipTest("starter still preloads the archive")
        self._assert_set("holdout")

    def test_starter_preloads_the_archive(self):
        if is_solution():
            self.skipTest("solution uses just-in-time reads")
        policy = load_mod("policy").Policy()
        self.assertTrue(hasattr(policy, "bind"))
        # A prepare without history should already be huge once bound.
        from runtime.archive import Archive

        policy.bind(Archive(LAB / "data" / "practice" / "archive.json"))
        messages = policy.prepare(history=[], notes="", budget=9000, used=0, brief="brief")
        blob = "\n".join(m.get("content") or "" for m in messages)
        self.assertIn("PRELOADED ARCHIVE", blob)
        self.assertIn("lantern-weekly-1", blob)

    def test_solution_system_prompt_is_a_stable_prefix(self):
        if not is_solution():
            self.skipTest("starter preamble is deliberately bulky")
        policy = load_mod("policy").Policy()
        a = policy.prepare(history=[{"role": "user", "content": "CHECKPOINT signer: who?"}], notes="", budget=9000, used=0, brief="BRIEF-A")
        b = policy.prepare(history=[{"role": "user", "content": "CHECKPOINT amount: how much?"}], notes="FACT: Priya Nair", budget=9000, used=100, brief="BRIEF-A")
        self.assertEqual(a[0]["content"], b[0]["content"])
        self.assertTrue(a[0]["content"].startswith("FICTIONAL DATA"))

    def test_naive_baseline_is_available_and_loses_under_the_budget(self):
        task = json.loads((LAB / "data" / "practice" / "task.json").read_text())
        run = run_task(NaivePolicy(), LAB / "data" / "practice" / "archive.json", task, label="naive")
        self.assertLess(run["successes"], run["total"])
        self.assertFalse(run["under_budget"])

    def _assert_set(self, dataset: str) -> None:
        task = json.loads((LAB / "data" / dataset / "task.json").read_text())
        expected = json.loads((LAB / "data" / dataset / "expected.json").read_text())
        policy = load_mod("policy").Policy()
        budgeted = run_task(policy, LAB / "data" / dataset / "archive.json", task, label="budgeted")
        naive = run_task(NaivePolicy(), LAB / "data" / dataset / "archive.json", task, label="naive")
        summary = {"budgeted": budgeted, "naive": naive}
        self.assertEqual(result_problems(summary, expected), [])
        self.assertEqual(budgeted["tokens_used"], expected["budgeted"]["tokens_used"])
