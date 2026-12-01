from __future__ import annotations
import tempfile, unittest
from pathlib import Path
from _base import LAB, is_solution, load_mod
from runtime.uncompacted import Policy as Uncompacted
from starter.policy import Policy as Naive


class PolicyTest(unittest.TestCase):
    def test_reference_keeps_a_stable_prefix_and_beats_the_long_task(self):
        from runtime.runner import run_bundle
        pack = LAB / "data" / "practice"
        with tempfile.TemporaryDirectory() as tmp:
            Policy = load_mod("policy").Policy
            summary = run_bundle(Policy, pack, Path(tmp), Naive, Uncompacted)
        if is_solution():
            self.assertEqual(summary["target"]["passed"], 4, summary["target"]["tasks"])
            self.assertGreaterEqual(summary["target"]["turn_hit_rate"], 0.9)
            self.assertLess(summary["uncompacted"]["passed"], 4)
            self.assertLess(summary["naive"]["passed"], 4)
            self.assertLess(summary["naive"]["turn_hit_rate"], 0.2)
        else:
            self.assertLess(summary["target"]["passed"], 4)

    def test_solution_system_prompt_is_stable_and_includes_memory(self):
        if not is_solution():
            self.skipTest("stable AGENTS.md prefix is required of the reference")
        root = LAB / "data" / "practice" / "repo"
        p = load_mod("policy").Policy(root)
        a = p.system_prompt()
        b = p.system_prompt()
        self.assertEqual(a, b)
        self.assertIn("4412", a)
        self.assertIn("tally", a.lower())
        compacted = p.compact([
            {"role": "system", "content": a},
            {"role": "user", "content": "x" * 50},
        ], used=200, threshold=900)
        self.assertEqual(compacted[0]["content"], a)
