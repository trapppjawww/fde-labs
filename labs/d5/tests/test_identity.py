from __future__ import annotations
import unittest
from _base import load_mod

GOOD = {
    "name": "svc-clerk-prod",
    "owner_team": "platform",
    "human_login": False,
    "shared": False,
    "vault": True,
    "rotation_days": 90,
    "workloads": ["clerk-prod"],
}

class IdentityTests(unittest.TestCase):
    def test_sso_ready_needs_oidc_and_customer_idp(self):
        fn = load_mod("identity").sso_ready
        self.assertTrue(fn({"identity": {"sso": {"protocol": "oidc", "customer_idp": "idp.ashwick.example"}}}))
        self.assertFalse(fn({"identity": {"sso": {"protocol": "oidc", "customer_idp": ""}}}))
        self.assertFalse(fn({"identity": {"sso": {"protocol": "password", "customer_idp": "idp.ashwick.example"}}}))

    def test_scim_status_reads_the_profile(self):
        fn = load_mod("identity").scim_status
        self.assertEqual(fn({"identity": {"scim": "roadmap"}}), "roadmap")
        self.assertEqual(fn({"identity": {"scim": "live"}}), "live")
        self.assertEqual(fn({"identity": {}}), "absent")

    def test_named_vault_account_ok(self):
        self.assertTrue(load_mod("identity").service_account_ok(GOOD))

    def test_shared_or_human_or_multi_workload_rejected(self):
        fn = load_mod("identity").service_account_ok
        shared = dict(GOOD, name="svc-clerk-shared", shared=True, workloads=["clerk-prod", "analytics-scratch"])
        human = dict(GOOD, name="dana.lee", human_login=True)
        slow = dict(GOOD, rotation_days=180)
        no_vault = dict(GOOD, vault=False)
        self.assertFalse(fn(shared))
        self.assertFalse(fn(human))
        self.assertFalse(fn(slow))
        self.assertFalse(fn(no_vault))
