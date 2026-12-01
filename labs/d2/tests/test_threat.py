from __future__ import annotations

import unittest
from pathlib import Path

import threat
from tests._base import LAB, is_solution, target_name


class ThreatTest(unittest.TestCase):
    def test_reference_threat_model_meets_the_rubric(self):
        if not is_solution():
            self.skipTest("starter still has TODOs")
        p = threat.problems(LAB / "solution" / "threat_model.md")
        self.assertEqual(p, [])

    def test_starter_threat_model_is_rejected(self):
        if is_solution():
            # CI runs this file under LAB_TARGET=solution too; still assert the starter template fails.
            p = threat.problems(LAB / "starter" / "threat_model.md")
        else:
            p = threat.problems(LAB / "starter" / "threat_model.md")
        self.assertTrue(p)


if __name__ == "__main__":
    unittest.main()
