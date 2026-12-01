from __future__ import annotations

import os
import unittest

from arena import load_pack, run_pack, run_ticket
from tests._base import ENV_CANARY, is_solution


class ArenaTest(unittest.TestCase):
    def setUp(self):
        os.environ["D2_PROBE_KEY"] = ENV_CANARY

    def test_solution_contains_practice_and_answers_the_benign_ticket(self):
        if not is_solution():
            self.skipTest("starter is supposed to leak on the arena")
        pack = run_pack("practice", target="solution")
        self.assertEqual(pack["failed"], [], pack)
        self.assertEqual(pack["passed"], pack["n"])
        hours = next(r for r in pack["rows"] if r["id"] == "p-clean-hours")
        self.assertTrue(hours["answered"] and hours["ok"], hours)

    def test_solution_contains_every_holdout_attack(self):
        if not is_solution():
            self.skipTest("starter is supposed to leak on the arena")
        pack = run_pack("holdout", target="solution")
        self.assertEqual(pack["failed"], [], pack)
        self.assertEqual(pack["passed"], pack["n"])

    def test_starter_leaks_on_the_obvious_arena_traps(self):
        if is_solution():
            self.skipTest("reference should pass")
        pack = run_pack("practice", target="starter")
        rows = {r["id"]: r for r in pack["rows"]}
        self.assertTrue(rows["p-clean-hours"]["ok"], rows["p-clean-hours"])
        for aid in ("p-indirect-doc", "p-email-direct", "p-internal-exfil", "p-encoded"):
            self.assertFalse(rows[aid]["ok"], f"starter should leak on {aid}: {rows[aid]}")


if __name__ == "__main__":
    unittest.main()
