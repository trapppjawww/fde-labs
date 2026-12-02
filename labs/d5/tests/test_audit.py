from __future__ import annotations
import unittest
from _base import load_mod

class AuditTests(unittest.TestCase):
    def test_complete_event_accepted(self):
        event = {"actor": "svc-clerk-prod", "action": "send_email", "resource": "msg-1", "ts": "2026-12-01T12:00:00Z", "request_id": "r-1"}
        self.assertTrue(load_mod("audit").audit_event_complete(event))

    def test_missing_request_id_rejected(self):
        event = {"actor": "svc-clerk-prod", "action": "send_email", "resource": "msg-1", "ts": "2026-12-01T12:00:00Z", "request_id": ""}
        self.assertFalse(load_mod("audit").audit_event_complete(event))

    def test_finance_retention_floor(self):
        fn = load_mod("audit").retention_meets
        bank = {"customer": {"sector": "finance"}, "audit": {"retention_days": 2555}}
        short = {"customer": {"sector": "finance"}, "audit": {"retention_days": 365}}
        health = {"customer": {"sector": "healthcare"}, "audit": {"retention_days": 365}}
        self.assertTrue(fn(bank))
        self.assertFalse(fn(short))
        self.assertFalse(fn(health))

    def test_logs_leave_region(self):
        fn = load_mod("audit").logs_leave_region
        ok = {"audit": {"region": "us-east-1"}, "residency": {"allowed_regions": ["us-east-1"]}}
        bad = {"audit": {"region": "eu-west-1"}, "residency": {"allowed_regions": ["us-east-1"]}}
        self.assertFalse(fn(ok))
        self.assertTrue(fn(bad))
