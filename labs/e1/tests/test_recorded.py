"""Recorded agent run (solution only): the reference connector behind two tools, qwen2.5:3b replies replayed."""

from __future__ import annotations

import os
import unittest

from _base import LAB  # noqa: F401
import agent  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.target import target_name  # noqa: E402


@unittest.skipUnless(target_name() == "solution", "the recordings match the reference connector's data")
class RecordedAgent(unittest.TestCase):
    def test_reference_answers_all_six(self):
        os.environ["LAB_PROVIDER"] = "recorded"
        s = load_settings(LAB)
        for task in agent.load_tasks():
            with self.subTest(task=task["id"]):
                tr = agent.run_task(task, "solution", settings=s, fixture_set=agent.DEFAULT_FIXTURE_SET)
                ok, why = agent.grade(task, tr)
                self.assertTrue(ok, why)


if __name__ == "__main__":
    unittest.main()
