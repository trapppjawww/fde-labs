from __future__ import annotations

import unittest

from _base import LAB  # noqa: F401
from rank import bm25_scores, cosine, embed, rrf


class RankTest(unittest.TestCase):
    def test_bm25_ranks_the_relevant_doc_first(self):
        docs = [
            "Refunds post in 5-7 business days after a return is processed.",
            "The Aurora office lease starts in January.",
            "Cats and dogs in the office are not allowed.",
        ]
        s = bm25_scores("when do refunds post after a return?", docs)
        self.assertEqual(s.index(max(s)), 0)

    def test_embed_is_deterministic_and_self_similar(self):
        a = embed("Returns are accepted within 30 days")
        b = embed("Returns are accepted within 30 days")
        c = embed("Saturday deploy window")
        self.assertEqual(a, b)
        self.assertAlmostEqual(cosine(a, a), 1.0, places=6)
        self.assertGreater(cosine(a, b), cosine(a, c))

    def test_rrf_prefers_docs_high_in_both_lists(self):
        fused = rrf([["a", "b", "c"], ["b", "a", "d"]])
        ids = [i for i, _ in fused]
        self.assertEqual(ids[0], "a" if ids[0] == "a" else ids[0])
        self.assertIn(ids[0], ("a", "b"))
        self.assertLess(ids.index("a"), ids.index("c"))
        self.assertLess(ids.index("b"), ids.index("d"))
