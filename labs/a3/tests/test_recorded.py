from __future__ import annotations

import unittest

from labkit.config import load_settings
from tests._base import LAB, is_solution


class RecordedAgentTest(unittest.TestCase):
    def test_solution_agent_replays_without_calling_a_provider(self):
        if not is_solution():
            self.skipTest("recorded fixtures are captured against the reference")
        import agent

        settings = load_settings()
        self.assertEqual(settings.provider, "recorded")
        rows = agent.run_all("solution", settings=settings, fixture_set="qwen2.5-3b")
        self.assertTrue(all(r["ok"] for r in rows), rows)
        self.assertEqual(len(rows), 3)
