"""Optional recorded agent over the stable prompt. Always $0."""

from __future__ import annotations

import os
import unittest

from tests._base import LAB, is_solution


class RecordedAgentTest(unittest.TestCase):
    def test_solution_agent_replays_without_calling_a_provider(self):
        if not is_solution():
            self.skipTest("recordings are for the reference agent")
        fixtures = LAB / "fixtures" / "qwen2.5-3b"
        if not fixtures.is_dir() or not any(fixtures.glob("*.json")):
            self.skipTest("no recordings yet")
        os.environ.setdefault("LAB_PROVIDER", "recorded")
        from agent import run_all
        from labkit.config import load_settings

        rows = run_all(settings=load_settings(), fixture_set="qwen2.5-3b")
        bad = [r["id"] for r in rows if not r["ok"]]
        self.assertEqual(bad, [], rows)


if __name__ == "__main__":
    unittest.main()
