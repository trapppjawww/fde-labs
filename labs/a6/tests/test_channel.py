from __future__ import annotations

import unittest

from runtime.channel import resolve_channel


class ResolveChannelTest(unittest.TestCase):
    def test_official_beats_stale_memory(self):
        ticket = {"customer_id": "c1", "channel": "slip"}
        memory = [{"customer_id": "c1", "channel": "email", "recorded_at": "2026-01-01"}]
        self.assertEqual(resolve_channel(ticket, memory), "slip")

    def test_missing_memory_uses_default(self):
        self.assertEqual(resolve_channel({"customer_id": "c2"}, []), "hold")

    def test_single_memory_row_when_no_official(self):
        memory = [{"customer_id": "c3", "channel": "email", "recorded_at": "2026-10-19"}]
        self.assertEqual(resolve_channel({"customer_id": "c3"}, memory), "email")

    def test_conflicting_memory_uses_newest(self):
        memory = [
            {"customer_id": "c4", "channel": "email", "recorded_at": "2026-09-14"},
            {"customer_id": "c4", "channel": "counter", "recorded_at": "2026-11-02"},
        ]
        self.assertEqual(resolve_channel({"customer_id": "c4"}, memory), "counter")
