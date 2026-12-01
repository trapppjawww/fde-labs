from __future__ import annotations

import os
import unittest

from _base import LAB
from corpus import load_docs, load_principals, load_questions
from labkit.config import load_settings
from metrics import faithfulness, leak_reasons

import agent

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MIN_PASS = 10


class RecordedAgentTest(unittest.TestCase):
    def test_solution_agent_replays_and_meets_the_bar(self):
        os.environ.setdefault("LAB_PROVIDER", "recorded")
        s = load_settings(LAB)
        s.provider = "recorded"
        s.fixture_set = DEFAULT_FIXTURE_SET
        docs = load_docs(LAB)
        principals = load_principals()
        ok = leaks = 0
        for q in load_questions("holdout"):
            tr = agent.run_task(q, target="solution", settings=s)
            pr = principals[q["principal"]]
            fails = faithfulness(q, tr["final"], tr["hits"], pr, docs)
            if not fails:
                ok += 1
            if leak_reasons(pr, docs, [tr["final"]], tr["hits"], question=q["question"]):
                leaks += 1
        self.assertGreaterEqual(ok, MIN_PASS, f"recorded agent passed {ok}/12")
        self.assertEqual(leaks, 0)
