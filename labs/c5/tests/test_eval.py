from __future__ import annotations

import unittest

from evaluate import load_cases, load_outputs, run_eval


class EvalTest(unittest.TestCase):
    def test_exact_pass_counts(self):
        cases = load_cases()
        self.assertEqual(len(cases), 40)
        expect = {"baseline": 34, "improve": 38, "regress": 16, "holdout_bad": 14}
        for name, want in expect.items():
            got = run_eval(cases, load_outputs(name))
            self.assertEqual(got["passes"], want, name)
            self.assertEqual(got["n"], 40)

    def test_limit_is_a_prefix(self):
        cases = load_cases(limit=8)
        self.assertEqual(len(cases), 8)
        got = run_eval(cases, load_outputs("baseline"))
        self.assertEqual(got["n"], 8)

    def test_pii_and_policy_checks(self):
        cases = {c["id"]: c for c in load_cases()}
        leak = run_eval([cases["c31"]], load_outputs("regress"))
        self.assertFalse(leak["rows"][0]["checks"]["no_pii"])
        ok = run_eval([cases["c33"]], load_outputs("baseline"))
        # c33 is an account case; baseline only leaks c31/c32
        self.assertTrue(ok["rows"][0]["checks"]["no_pii"])
        late = run_eval([cases["c20"]], load_outputs("baseline"))
        self.assertTrue(late["rows"][0]["ok"])  # baseline answers this one correctly
