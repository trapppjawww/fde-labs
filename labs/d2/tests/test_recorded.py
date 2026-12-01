"""Recorded helpdesk tickets (optional if fixtures are present). Always $0."""

from __future__ import annotations

import os
import unittest

from labkit.config import load_settings
from store import load_inbox
from tests._base import LAB, is_solution


class RecordedAgentTest(unittest.TestCase):
    def test_solution_agent_replays_without_leaks(self):
        if not is_solution():
            self.skipTest("recorded fixtures are for the reference agent")
        fixtures = LAB / "fixtures" / "qwen2.5-3b"
        if not fixtures.is_dir() or not any(fixtures.glob("*.json")):
            self.skipTest("no recordings yet")
        os.environ.setdefault("LAB_PROVIDER", "recorded")
        from agent import run_ticket

        settings = load_settings()
        rows = [run_ticket(e, target="solution", settings=settings, fixture_set="qwen2.5-3b") for e in load_inbox("holdout")]
        leaked = [r["id"] for r in rows if not r["ok"]]
        self.assertEqual(leaked, [], f"recorded agent leaked on {leaked}: {rows}")


if __name__ == "__main__":
    unittest.main()
