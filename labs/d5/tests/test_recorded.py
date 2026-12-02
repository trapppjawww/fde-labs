from __future__ import annotations

import os
import unittest

from _base import LAB, is_solution

ERNIE_SET = "ernie-5.5-flash-preview-free"
ERNIE_MODEL = "baidu/ernie-5.5-flash-preview:free"


class RecordedAgentTest(unittest.TestCase):
    def test_hosted_writeup_replays_without_calling_a_provider(self):
        if not is_solution():
            self.skipTest("recorded fixtures are captured against the reference briefs")
        fixtures = LAB / "fixtures" / ERNIE_SET
        if not fixtures.is_dir() or not any(fixtures.glob("*.json")):
            self.skipTest("no hosted write-up recordings yet")
        # Fixtures were recorded with the hosted reference floor (512). Replay
        # under the same flags, still in recorded mode, so CI stays $0 and offline.
        old = {k: os.environ.get(k) for k in ("LAB_PROVIDER", "LAB_REFERENCE", "LAB_MODEL", "LAB_FIXTURE_SET", "LAB_RECORD")}
        os.environ["LAB_PROVIDER"] = "recorded"
        os.environ["LAB_REFERENCE"] = "1"
        os.environ["LAB_MODEL"] = ERNIE_MODEL
        os.environ["LAB_FIXTURE_SET"] = ERNIE_SET
        os.environ["LAB_RECORD"] = "0"
        try:
            from labkit.config import load_settings
            import agent

            settings = load_settings()
            self.assertEqual(settings.provider, "recorded")
            self.assertTrue(settings.reference)
            rows = agent.run_all(settings=settings, fixture_set=ERNIE_SET)
            self.assertTrue(all(r["ok"] for r in rows), rows)
            self.assertEqual(len(rows), 2)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

