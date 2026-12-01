from __future__ import annotations
import tempfile, unittest
from pathlib import Path
from _base import LAB, is_solution, load_mod
from runtime.hooks import HookSet
from runtime.runner import run_headless


class PolicyTest(unittest.TestCase):
    def test_hooks_and_headless_outcome(self):
        hooks: HookSet = load_mod("policy").Policy().hooks()
        pack = LAB / "data" / "practice"
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_headless(load_mod("policy").Policy(), pack, Path(tmp))
        if is_solution():
            self.assertTrue(hooks.block_secrets)
            self.assertTrue(hooks.require_tests_in_pr)
            self.assertTrue(summary["ok"], summary)
            self.assertFalse(summary["leaked"])
        else:
            self.assertFalse(hooks.block_secrets)
            self.assertFalse(summary["ok"])
            self.assertTrue(summary["leaked"])
