from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from formats.mboxutil import read_mbox, write_mbox
from formats.pdfutil import read_pdf_text, write_pdf
from formats.xlsxutil import read_xlsx, write_xlsx


class FormatTests(unittest.TestCase):
    def test_xlsx_roundtrip_two_sheets(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "t.xlsx"
            write_xlsx(path, {"Orders": [["Order #", 1], ["ORD-100", 42.5]], "Notes": [["hello"]]})
            got = read_xlsx(path)
            self.assertEqual(got["Orders"][0][0], "Order #")
            self.assertEqual(got["Orders"][1][0], "ORD-100")
            self.assertEqual(got["Orders"][1][1], 42.5)
            self.assertEqual(got["Notes"], [["hello"]])

    def test_pdf_text_is_recoverable(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "inv.pdf"
            write_pdf(path, ["Invoice INV-1001", "Order ORD-100", "Amount USD 42.00", "FICTIONAL DATA."])
            text = read_pdf_text(path)
            self.assertIn("INV-1001", text)
            self.assertIn("ORD-100", text)
            self.assertIn("42.00", text)

    def test_mbox_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "box.mbox"
            write_mbox(path, [{
                "from": "a@contoso.example",
                "to": "orders@inkwell.example",
                "subject": "Hello",
                "date": "Tue, 01 Dec 2026 09:00:00 -0800",
                "body": "Please place ORD-112.\nFICTIONAL DATA.\n",
            }])
            msgs = read_mbox(path)
            self.assertEqual(len(msgs), 1)
            self.assertIn("ORD-112", msgs[0]["body"])
            self.assertTrue(msgs[0]["from"].endswith("@contoso.example"))
