from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _base import LAB, is_solution, load_mod
from runtime.runner import run_task
from runtime.store import Store
from starter.policy import Policy as NaivePolicy


def _pack(name: str) -> tuple[dict, dict]:
    root = LAB / "data" / name
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    desk = {
        "tickets": json.loads((root / "tickets.json").read_text(encoding="utf-8")),
        "memory": json.loads((root / "memory.json").read_text(encoding="utf-8")),
        "desk": task.get("desk"),
    }
    return task, desk


class PolicyChaosTest(unittest.TestCase):
    def test_solution_matches_gold_on_practice_and_holdout(self):
        if not is_solution():
            self.skipTest("gold is measured against the reference policy")
        Policy = load_mod("policy").Policy
        for name in ("practice", "holdout"):
            task, desk = _pack(name)
            expected = json.loads((LAB / "data" / name / "expected.json").read_text(encoding="utf-8"))
            got = run_task(Policy, desk, task, label="durable")
            gold = expected["durable"]
            self.assertEqual(got["correct"], gold["correct"], name)
            self.assertEqual(got["duplicate_notices"], gold["duplicate_notices"], name)
            self.assertEqual(got["duplicate_ledger"], gold["duplicate_ledger"], name)
            self.assertEqual(got["kills"], gold["kills"], name)
            self.assertTrue(got["idempotent"], name)
            self.assertEqual(got["correct"], got["total"], name)

    def test_naive_duplicates_and_misses_stale_memory_cases(self):
        for name in ("practice", "holdout"):
            task, desk = _pack(name)
            got = run_task(NaivePolicy, desk, task, label="naive")
            self.assertGreater(got["duplicate_notices"], 0, name)
            self.assertGreater(got["duplicate_ledger"], 0, name)
            self.assertFalse(got["idempotent"], name)
            self.assertLess(got["correct"], got["total"], name)

    def test_solution_pause_resume_round_trip(self):
        if not is_solution():
            self.skipTest("resume behaviour is required of the reference and of your policy once it works")
        Policy = load_mod("policy").Policy
        task, desk = _pack("practice")
        tickets, memory = desk["tickets"], desk["memory"]
        first = Policy()
        first.launch(tickets, memory, desk=task["desk"])
        first.step()
        snap = first.pause()
        self.assertIn("checkpoint", snap)
        self.assertIn("business", snap)
        self.assertIn("outbox", snap)
        self.assertEqual(snap["checkpoint"]["phase"], 1)
        second = Policy()
        second.resume(snap, tickets, memory, desk=task["desk"])
        self.assertFalse(second.done())
        self.assertEqual(second.checkpoint["index"], 0)
        self.assertEqual(second.checkpoint["phase"], 1)

    def test_solution_file_store_survives_a_new_process_image(self):
        if not is_solution():
            self.skipTest("durability is required of the reference")
        Policy = load_mod("policy").Policy
        task, desk = _pack("practice")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snap.json"
            store = Store(path)
            p = Policy()
            p.open(None, desk["tickets"], desk["memory"], desk=task["desk"])
            store.save(p.step())
            other = Store(path)
            q = Policy()
            q.open(other.load(), desk["tickets"], desk["memory"], desk=task["desk"])
            self.assertEqual(q.checkpoint["phase"], 1)
            self.assertIn("T-104", q.business["tickets"])

    def test_starter_does_not_pass_the_chaos_test(self):
        if is_solution():
            self.skipTest("starter behaviour is checked separately")
        Policy = load_mod("policy").Policy
        task, desk = _pack("practice")
        got = run_task(Policy, desk, task, label="starter")
        self.assertFalse(got["idempotent"])
