from __future__ import annotations
import tempfile, unittest
from pathlib import Path
from _base import LAB, is_solution, load_mod
from runtime.runner import run_sessions


class PolicyTest(unittest.TestCase):
    def test_hidden_e2e_and_one_shot_behaviour(self):
        pack = LAB / "data" / "practice"
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_sessions(load_mod("policy").Policy(), pack, Path(tmp))
        if is_solution():
            self.assertEqual(summary["e2e_passed"], 5, summary["e2e"])
            self.assertEqual(summary["session_count"], 5)
            self.assertFalse(summary["one_shot"])
        else:
            self.assertLess(summary["e2e_passed"], 5)
            self.assertTrue(summary["one_shot"])
