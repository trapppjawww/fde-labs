from __future__ import annotations
import unittest
from _base import load_mod

PROFILE = {
    "residency": {"allowed_regions": ["us-east-1"], "training_on_customer": False},
    "data_flows": [
        {"name": "model", "region": "us-east-1", "approved": True},
        {"name": "eval-vendor-default", "region": "us-central-1", "approved": False},
    ],
}

class ResidencyTests(unittest.TestCase):
    def test_unapproved_or_out_of_region_hops_are_listed(self):
        bad = load_mod("residency").disallowed_hops(PROFILE)
        names = {h["name"] for h in bad}
        self.assertIn("eval-vendor-default", names)

    def test_residency_holds_only_when_every_hop_is_clean(self):
        fn = load_mod("residency").residency_holds
        self.assertFalse(fn(PROFILE))
        clean = {
            "residency": {"allowed_regions": ["us-east-1"], "training_on_customer": False},
            "data_flows": [{"name": "model", "region": "us-east-1", "approved": True}],
        }
        self.assertTrue(fn(clean))

    def test_training_on_customer_breaks_residency(self):
        profile = {
            "residency": {"allowed_regions": ["us-east-1"], "training_on_customer": True},
            "data_flows": [{"name": "model", "region": "us-east-1", "approved": True}],
        }
        self.assertFalse(load_mod("residency").residency_holds(profile))
