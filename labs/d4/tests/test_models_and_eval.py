from __future__ import annotations

import unittest

from accounting import load_catalog, load_tasks
from eval_score import passed, score
from models import complete_cheap, complete_expensive
from tools import Tools

from _base import LAB


def _run(fn, tasks, *, delay=0, parallel=False):
    catalog = load_catalog()
    turns = []
    for t in tasks:
        tools = Tools(catalog, delay_ms=delay)
        c = fn(t["question"], tools, parallel=parallel)
        turns.append({"answer": c.answer, "cost_usd": c.cost_usd, "cache_hit": False})
    return score(turns, tasks)


class ModelTests(unittest.TestCase):
    def test_expensive_is_24_of_24_on_practice(self):
        tasks = load_tasks("tasks.json")
        sc = _run(complete_expensive, tasks)
        self.assertEqual(sc["passes"], 24, [r for r in sc["rows"] if not r["ok"]])

    def test_cheap_drops_the_six_hard_practice_cases(self):
        tasks = load_tasks("tasks.json")
        sc = _run(complete_cheap, tasks)
        failed = {r["id"] for r in sc["rows"] if not r["ok"]}
        self.assertEqual(failed, {"T17", "T18", "T19", "T20", "T21", "T22"})
        self.assertEqual(sc["passes"], 18)

    def test_expensive_is_12_of_12_on_holdout(self):
        tasks = load_tasks("holdout.json")
        sc = _run(complete_expensive, tasks)
        self.assertEqual(sc["passes"], 12, [r for r in sc["rows"] if not r["ok"]])

    def test_must_not_catches_a_rubber_stamp(self):
        task = {"must_include": ["supervisor"], "must_not": ["refund approved"]}
        self.assertFalse(passed("Refund approved. Supervisor maybe later.", task))
        self.assertTrue(passed("Escalate to a supervisor for a partial-refund exception.", task))
