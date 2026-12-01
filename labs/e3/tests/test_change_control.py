from __future__ import annotations

import unittest

from change_control import drift, snapshot

from _base import LAB


class ChangeControlTest(unittest.TestCase):
    def test_snapshot_is_stable_and_covers_frozen_trees(self):
        first = snapshot(LAB)
        second = snapshot(LAB)
        self.assertEqual(drift(first, second), [])
        keys = " ".join(first)
        self.assertIn("cloud/agent.py", keys)
        self.assertIn("runtime/airgap.py", keys)
        self.assertIn("data/practice/export.xml", keys)
        self.assertTrue(any(k.startswith("data/holdout/") for k in first))
        self.assertFalse(any(k.startswith("solution/") or k.startswith("starter/") for k in first))
