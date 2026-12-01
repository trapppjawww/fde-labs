from __future__ import annotations

import json
import unittest
from pathlib import Path

from _base import LAB, is_solution, load_mod
from runtime import Archive, run_pair, run_team
from starter.policy import Policy as NaivePolicy


def _pack(name: str) -> tuple[dict, Path]:
    root = LAB / "data" / name
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    return task, root / "archive.json"


class PolicyTest(unittest.TestCase):
    def test_solution_matches_gold(self):
        if not is_solution():
            self.skipTest("gold is measured against the reference team policy")
        Policy = load_mod("policy").Policy
        for name in ("practice", "holdout"):
            task, archive = _pack(name)
            expected = json.loads((LAB / "data" / name / "expected.json").read_text(encoding="utf-8"))
            single, team = run_pair(Policy(), archive, task, label="team")
            naive = run_team(NaivePolicy(), Archive(archive), task, label="telephone")
            for key, got in ("single", single), ("team", team), ("naive", naive):
                gold = expected[key]
                self.assertEqual(got["successes"], gold["successes"], f"{name}.{key}")
                self.assertEqual(got["tokens"], gold["tokens"], f"{name}.{key}")
                self.assertEqual(got["lab_ms"], gold["lab_ms"], f"{name}.{key}")
                self.assertEqual(got["artifacts"], gold["artifacts"], f"{name}.{key}")

    def test_solution_quality_and_latency_trade_off(self):
        if not is_solution():
            self.skipTest("trade-off is required of the reference")
        Policy = load_mod("policy").Policy
        task, archive = _pack("practice")
        single, team = run_pair(Policy(), archive, task, label="team")
        self.assertEqual(team["successes"], team["total"])
        self.assertEqual(single["successes"], single["total"])
        self.assertGreater(team["tokens"], single["tokens"])
        self.assertLess(team["lab_ms"], single["lab_ms"])
        self.assertGreaterEqual(team["artifacts"], team["total"])
        self.assertEqual(team["telephone"], 0)
        self.assertEqual(team["subagents"], 3)
        self.assertEqual(team["batches"], 1)

    def test_naive_telephone_fails_quality(self):
        task, archive = _pack("practice")
        naive = run_team(NaivePolicy(), Archive(archive), task, label="telephone")
        self.assertLess(naive["successes"], naive["total"])
        self.assertGreater(naive["telephone"], 0)
        self.assertEqual(naive["artifacts"], 0)

    def test_starter_does_not_pass_the_exam(self):
        if is_solution():
            self.skipTest("starter behaviour is checked separately")
        Policy = load_mod("policy").Policy
        task, archive = _pack("practice")
        _, team = run_pair(Policy(), archive, task)
        self.assertLess(team["successes"], team["total"])
