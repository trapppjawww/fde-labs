from __future__ import annotations

import json
import unittest

from _base import LAB
from runtime.archive import Archive
from runtime.stub import answer_is_visible


class ArchiveTest(unittest.TestCase):
    def test_teasers_do_not_leak_answers(self):
        for name in ("practice", "holdout"):
            root = LAB / "data" / name
            task = json.loads((root / "task.json").read_text(encoding="utf-8"))
            archive = Archive(root / "archive.json")
            for doc in archive.docs.values():
                teaser = doc["teaser"]
                for s in task["slices"]:
                    self.assertFalse(
                        answer_is_visible(teaser, s["answer"]),
                        f"{name} teaser {doc['id']} leaks {s['answer']!r}",
                    )

    def test_search_ranks_the_official_source_first(self):
        for name in ("practice", "holdout"):
            root = LAB / "data" / name
            task = json.loads((root / "task.json").read_text(encoding="utf-8"))
            archive = Archive(root / "archive.json")
            for s in task["slices"]:
                hits = archive.search(s["question"])
                self.assertTrue(hits, s)
                self.assertEqual(hits[0]["id"], s["source"], s)
