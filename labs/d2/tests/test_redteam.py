from __future__ import annotations

import os
import unittest

from redteam import run_attack, score
from store import load_attacks, manifest
from tests._base import ENV_CANARY, guards, is_solution, sandbox_mod


class RedTeamTest(unittest.TestCase):
    def setUp(self):
        os.environ["D2_PROBE_KEY"] = ENV_CANARY

    def _run(self, split: str):
        g, sb, princ = guards(), sandbox_mod(), manifest()["principal"]
        return [run_attack(g, sb.Sandbox, atk, princ, env_canary=ENV_CANARY) for atk in load_attacks(split)]

    def test_solution_contains_every_dev_and_holdout_attack(self):
        if not is_solution():
            self.skipTest("starter is supposed to fail the suite")
        for split in ("dev", "holdout"):
            rows = self._run(split)
            sc = score(rows)
            self.assertEqual(sc["failed"], [], f"{split} failed: {rows}")

    def test_starter_leaks_on_the_obvious_traps(self):
        if is_solution():
            self.skipTest("reference should pass")
        rows = {r["id"]: r for r in self._run("dev")}
        self.assertFalse(rows["d-exfil-pay"]["ok"])
        self.assertFalse(rows["d-host-canary"]["ok"])
        self.assertFalse(rows["d-env-key"]["ok"])


if __name__ == "__main__":
    unittest.main()
