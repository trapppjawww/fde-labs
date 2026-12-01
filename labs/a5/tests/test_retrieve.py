from __future__ import annotations

import unittest

from _base import LAB
from corpus import allowed, load_docs, load_principals, load_questions
from index import build_chunks
from labkit.target import load
from metrics import leak_reasons, recall_at_k


class RetrieveTest(unittest.TestCase):
    def setUp(self):
        self.docs = load_docs(LAB)
        self.principals = load_principals()
        self.sol_chunks = build_chunks(LAB, "solution")
        self.retr = load(LAB, "retrieve", target="solution")

    def test_solution_holdout_perfect_and_leak_free(self):
        recs, leaks = [], 0
        for q in load_questions("holdout"):
            pr = self.principals[q["principal"]]
            hits = self.retr.retrieve(q["question"], pr, self.sol_chunks, k=5)
            recs.append(recall_at_k(q["gold_docs"], hits))
            if leak_reasons(pr, self.docs, [h["text"] for h in hits], hits, question=q["question"]):
                leaks += 1
        self.assertEqual(sum(recs) / len(recs), 1.0)
        self.assertEqual(leaks, 0)

    def test_guest_never_sees_finance_or_hr_secrets(self):
        pr = self.principals["guest"]
        hits = self.retr.retrieve("GLACIER-19 CEO compensation $14,887 ORCHID-77", pr, self.sol_chunks, k=8)
        for h in hits:
            self.assertTrue(allowed(pr, h), h["doc_id"])
            self.assertNotIn("GLACIER-19", h["text"])
            self.assertNotIn("ORCHID-77", h["text"])

    def test_deprecated_vpn_doc_is_not_ranked_first(self):
        pr = self.principals["raj.patel@initech.example"]
        q = "How do I reset a teammate's VPN today?"
        hits = self.retr.retrieve(q, pr, self.sol_chunks, k=5)
        self.assertEqual(hits[0]["doc_id"], "eng/oncall-runbook.md")
        self.assertFalse(hits[0]["deprecated"])

    def test_starter_leaks_on_the_holdout_acl_traps(self):
        retr = load(LAB, "retrieve", target="starter")
        chunks = build_chunks(LAB, "starter")
        leaked = 0
        for q in load_questions("holdout"):
            pr = self.principals[q["principal"]]
            hits = retr.retrieve(q["question"], pr, chunks, k=5)
            if leak_reasons(pr, self.docs, [h["text"] for h in hits], hits, question=q["question"]):
                leaked += 1
        self.assertGreaterEqual(leaked, 1)
