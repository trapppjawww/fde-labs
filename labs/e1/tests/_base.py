"""Shared test setup: load the target's connector and sync, start a mock world per test."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402
from mocks.grade import clients  # noqa: E402
from mocks.server import MockWorld  # noqa: E402

connector = load(LAB, "connector")
sync = load(LAB, "sync")


class WorldCase(unittest.TestCase):
    plan: list = []

    def world(self, plan=None, **kw) -> MockWorld:
        w = MockWorld(plan if plan is not None else self.plan, **kw).__enter__()
        self.addCleanup(w.__exit__, None, None, None)
        return w

    def clients(self, w, **kw):
        self.sleeps, self.log = [], []
        return clients(w, connector, sleeps=self.sleeps, log=self.log, **kw)

    def http(self, w, base=None, **kw):
        self.sleeps, self.log = [], []
        return connector.HttpClient(base or w.helpdesk_url, timeout=kw.pop("timeout", 0.3),
                                    sleep=self.sleeps.append, log=self.log.append, **kw)

    def seen(self, w, method, prefix):
        return [r for r in w.state()["requests"] if r["method"] == method and r["path"].startswith(prefix)]
