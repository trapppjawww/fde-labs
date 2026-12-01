from __future__ import annotations

import unittest

from runtime.stub import answer_is_visible
from runtime.telephone import abstract


class TelephoneTest(unittest.TestCase):
    def test_abstract_drops_gold_answers(self):
        text = "The signed work order was approved by Tamsin Quill at the desk."
        out = abstract(text, ["Tamsin Quill", "Lodestone Bindery", "2026-12-18"])
        self.assertFalse(answer_is_visible(out, "Tamsin Quill"))
        self.assertIn("[redacted]", out)
