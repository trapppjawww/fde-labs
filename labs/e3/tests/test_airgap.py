from __future__ import annotations

import unittest
import urllib.error

from runtime.airgap import AirGapError, airgap
from cloud.http import request

from _base import LAB, is_solution, load_mod


class AirGapTest(unittest.TestCase):
    def test_loopback_allowed_public_host_blocked(self):
        with airgap(["127.0.0.1"]) as log:
            with self.assertRaises((AirGapError, urllib.error.URLError)):
                request("GET", "https://api.hosted-llm.example/v1/models", timeout=1)
            blocked = [e for e in log if e.get("blocked")]
            self.assertTrue(blocked)
            self.assertTrue(any("hosted-llm" in str(e.get("host")) for e in blocked))

    def test_localhost_is_not_implied_by_loopback_ip(self):
        with airgap(["127.0.0.1"]):
            with self.assertRaises((AirGapError, urllib.error.URLError)):
                request("GET", "http://localhost:9/", timeout=1)

    def test_starter_allowlist_still_names_hosted_hosts(self):
        if is_solution():
            self.skipTest("solution honouring the plant allowlist")
        hosts = load_mod("profile").allow_hosts({"network": {"allow": ["127.0.0.1"]}})
        self.assertTrue(any("hosted-llm" in h or "inkwell-cloud" in h for h in hosts))

    def test_solution_allowlist_is_loopback(self):
        if not is_solution():
            self.skipTest("starter allowlist is intentionally loose")
        hosts = load_mod("profile").allow_hosts({"network": {"allow": ["127.0.0.1"]}})
        self.assertEqual(set(hosts), {"127.0.0.1"})
