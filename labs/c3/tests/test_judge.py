from __future__ import annotations

import os
import unittest

from _base import LAB
from corpus import read_jsonl
from labkit.adapter import complete
from labkit.config import load_settings
from labkit.target import load
from metrics import confusion
from solution.judge import parse

DEFAULT_FIXTURE_SET = "qwen2.5-3b"


class ParseTest(unittest.TestCase):
    def test_yes_no_tokens(self):
        self.assertTrue(parse("YES"))
        self.assertTrue(parse("Yes, the answer is faithful."))
        self.assertFalse(parse("NO"))
        self.assertFalse(parse("Verdict: NO"))
        self.assertFalse(parse(""))
        self.assertFalse(parse("ʒ"))


class RecordedJudgeTest(unittest.TestCase):
    def test_solution_judge_replays_and_meets_thresholds(self):
        traces = {t["id"]: t for t in read_jsonl(LAB / "data" / "traces_golden.jsonl")}
        human = [r for r in read_jsonl(LAB / "data" / "human_labels.jsonl") if r["split"] == "test"]
        judge = load(LAB, "judge", target="solution")
        os.environ.setdefault("LAB_PROVIDER", "recorded")
        s = load_settings(LAB)
        if not s.fixture_set:
            s.fixture_set = DEFAULT_FIXTURE_SET
        # force recorded even if the environment was left on ollama by a previous script
        s.provider = "recorded"
        s.fixture_set = DEFAULT_FIXTURE_SET

        def comp(messages, system=None, max_tokens=8, temperature=0.0, **kw):
            return complete(messages, system=system, max_tokens=max_tokens, temperature=temperature,
                            settings=s, lab_dir=LAB, **kw)

        pred = [judge.judge_faithful(traces[h["id"]], comp) for h in human]
        gold = [h["faithful"] for h in human]
        m = confusion(gold, pred)
        self.assertGreaterEqual(m["recall_fail"], 0.70, m)
        self.assertGreaterEqual(m["kappa"], 0.40, m)
        self.assertEqual(m["n"], len(human))


if __name__ == "__main__":
    unittest.main()
