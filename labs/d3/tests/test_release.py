from __future__ import annotations

import unittest

from tests._base import is_solution, load_mod


class ReleaseTest(unittest.TestCase):
    def test_canary_split_and_rollback(self):
        Release = load_mod("release").Release
        rel = Release(stable="v1", canary="v-bad", canary_percent=50, error_threshold=0.5, min_samples=6)
        if not is_solution():
            # starter sends everyone to the canary and never rolls back
            self.assertEqual(rel.pick("anything"), "canary")
            for i in range(12):
                rel.record("canary", False)
            self.assertFalse(rel.rolled_back)
            self.assertEqual(rel.canary, "v-bad")
            return
        # pick is deterministic and not 100% canary
        lanes = [rel.pick(f"dev-{i}") for i in range(40)]
        self.assertTrue(0 < lanes.count("canary") < 40)
        self.assertEqual(rel.pick("dev-0"), rel.pick("dev-0"))
        # enough canary failures trip rollback
        needed = 0
        i = 0
        while not rel.rolled_back and i < 40:
            rel.record(rel.pick(f"dev-{i}"), False if rel.pick(f"dev-{i}") == "canary" else True)
            i += 1
            needed += 1
        self.assertTrue(rel.rolled_back)
        self.assertIsNone(rel.canary)
        self.assertEqual(rel.canary_percent, 0)
        self.assertEqual(rel.pick("fresh"), "stable")

    def test_should_rollback_helper(self):
        if not is_solution():
            self.skipTest("starter has no helper")
        fn = load_mod("release").should_rollback
        self.assertFalse(fn(3, 5, 0.5, 6))  # not enough samples
        self.assertFalse(fn(2, 10, 0.5, 6))
        self.assertTrue(fn(5, 10, 0.5, 6))


if __name__ == "__main__":
    unittest.main()
