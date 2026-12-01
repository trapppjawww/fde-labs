"""Recorded agent run (solution only): the instrumented agent behind qwen2.5:3b replies, $0."""

from __future__ import annotations

import json
import os
import unittest

import agent
from _base import LAB, inst, target_name
from labkit.config import load_settings
from otel import Tracer


@unittest.skipUnless(target_name() == "solution", "recordings match the reference agent's traces only loosely; the replies are what we recorded")
@unittest.skipUnless((LAB / "fixtures" / "qwen2.5-3b").exists() and any((LAB / "fixtures" / "qwen2.5-3b").iterdir()),
                     "no recordings yet")
class RecordedAgent(unittest.TestCase):
    def test_recorded_run_emits_a_full_tree(self):
        os.environ["LAB_PROVIDER"] = "recorded"
        s = load_settings(LAB)
        tracer = Tracer()
        instrument = inst(tracer)
        # first task only, so this stays fast
        task = agent.load_tasks("dev")[0]
        agent.run_task(task["request"], instrument, settings=s, fixture_set=agent.DEFAULT_FIXTURE_SET,
                       conversation_id=task["id"])
        traces = tracer.traces()
        self.assertTrue(traces)
        names = [sp["name"] for sp in traces[0]["spans"]]
        self.assertIn("invoke_agent returns", names)
        self.assertIn("chat", names)
        blob = json.dumps(traces)
        self.assertNotIn("dana.lee@initech.example", blob)


if __name__ == "__main__":
    unittest.main()
