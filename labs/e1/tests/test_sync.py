"""The sync job end to end: correct, idempotent, and safe under faults."""

from __future__ import annotations

import json
import unittest

from _base import LAB, WorldCase, sync
from mocks.grade import problems


class SyncTest(WorldCase):
    def run_sync(self, w):
        hd, crm = self.clients(w)
        return sync.sync_escalations(hd, crm)

    def test_clean_run(self):
        w = self.world()
        rep = self.run_sync(w)
        self.assertEqual(problems(w.state()), [])
        self.assertEqual(sorted(rep.synced), [102, 103, 105, 107, 109, 111, 116, 120, 123])
        self.assertIn(113, rep.skipped)
        self.assertIsNone(rep.stopped)

    def test_rerun_changes_nothing(self):
        w = self.world()
        self.run_sync(w)
        before = w.state()["crm"]
        self.run_sync(w)
        after = w.state()["crm"]
        self.assertEqual({k: len(v) for k, v in before.items()}, {k: len(v) for k, v in after.items()})
        self.assertEqual(problems(w.state()), [])

    def test_lost_responses_do_not_duplicate(self):
        w = self.world([
            {"service": "crm", "match": "PATCH /services/data/v62.0/sobjects/Case", "nth": [2, 5], "fault": "lost_response"},
            {"service": "crm", "match": "PATCH /services/data/v62.0/sobjects/Contact", "nth": [3], "fault": "lost_response"},
            {"service": "helpdesk", "match": "PUT /api/v2/tickets", "nth": [1], "fault": "lost_response"},
        ])
        self.run_sync(w)
        self.assertEqual(problems(w.state()), [])

    def test_stops_on_daily_limit_then_resumes(self):
        w = self.world([{"service": "crm", "match": "PATCH /services", "nth": [7], "fault": "limit_exceeded"}])
        rep = self.run_sync(w)
        self.assertTrue(rep.stopped, "report that the run stopped early, and why")
        st = w.state()
        self.assertEqual(sum(1 for r in st["requests"] if r["status"] == 403), 1,
                         "REQUEST_LIMIT_EXCEEDED won't clear by retrying: stop at the first one")
        self.assertEqual(problems(st, complete=False), [])
        w.reset_limit()
        rep2 = self.run_sync(w)
        self.assertIsNone(rep2.stopped)
        self.assertEqual(problems(w.state()), [])

    def test_foreign_next_link_is_not_followed(self):
        w = self.world([{"service": "helpdesk", "match": "GET /api/v2/tickets.json", "nth": [1], "fault": "foreign_next"}])
        try:
            self.run_sync(w)
        except Exception:
            pass  # refusing loudly is fine
        self.assertEqual(w.state()["foreign_hits"], 0)

    def test_dev_fault_plans(self):
        for plan in json.loads((LAB / "data" / "faults_dev.json").read_text())["plans"]:
            with self.subTest(plan=plan["name"]):
                w = self.world(plan["rules"])
                self.run_sync(w)
                self.assertEqual(problems(w.state()), [])


if __name__ == "__main__":
    unittest.main()
