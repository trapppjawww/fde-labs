from __future__ import annotations

import unittest

from _base import LAB
from corpus import load_docs
from labkit.target import load
from textutil import extract_pdf, strip_html, write_text_pdf


class ParseTest(unittest.TestCase):
    def test_html_strips_nav_and_script(self):
        html = next(d for d in load_docs(LAB) if d["kind"] == "html")
        raw = html["text"]
        self.assertIn("<nav>", raw)
        self.assertIn("window.beacon", raw)
        chunk = load(LAB, "chunk", target="solution")
        text = chunk.parse_document(html)
        self.assertNotIn("<nav>", text)
        self.assertNotIn("window.beacon", text)
        self.assertIn("in_transit", text)
        self.assertIn("10 minutes", text)

    def test_pdf_round_trip(self):
        data = write_text_pdf(["Invoice INV-99", "Amount paid $12.00"])
        self.assertTrue(data.startswith(b"%PDF"))
        text = extract_pdf(data)
        self.assertIn("INV-99", text)
        self.assertIn("$12.00", text)
        doc = next(d for d in load_docs(LAB) if d["kind"] == "pdf")
        got = load(LAB, "chunk", target="solution").parse_document(doc)
        self.assertIn("O-1006", got)
        self.assertIn("$115.00", got)
        # starter does not extract PDFs
        starter = load(LAB, "chunk", target="starter").parse_document(doc)
        self.assertFalse(starter.strip())

    def test_ocr_drops_running_headers(self):
        doc = next(d for d in load_docs(LAB) if d["kind"] == "ocr")
        text = load(LAB, "chunk", target="solution").parse_document(doc)
        self.assertNotIn("Page 1 of 1", text)
        self.assertIn("INV-44", text)
