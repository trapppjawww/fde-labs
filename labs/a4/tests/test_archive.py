from __future__ import annotations

import unittest

from runtime.archive import Archive
from runtime.stub import answer_is_visible

from _base import LAB


class ArchiveTest(unittest.TestCase):
    def test_search_teasers_do_not_leak_canonical_answers(self):
        for name, answers in (
            ("practice", ["Priya Nair", "48000", "Fabrikam Dies", "2026-10-14", "wrong die size on the packing list"]),
            ("holdout", ["Mast Light", "Blue Harbor Metals", "2026-11-11", "a missing tide table on the clipboard"]),
        ):
            archive = Archive(LAB / "data" / name / "archive.json")
            for doc in archive.docs.values():
                for ans in answers:
                    self.assertFalse(
                        answer_is_visible(doc["teaser"], ans),
                        f"{name}:{doc['id']} teaser leaked {ans!r}",
                    )

    def test_search_ranks_the_budget_approval_ahead_of_the_draft(self):
        archive = Archive(LAB / "data" / "practice" / "archive.json")
        hits = archive.search("Who signed the final Project Lantern budget approval?")
        ids = [h["id"] for h in hits]
        self.assertIn("lantern-budget-final", ids)
