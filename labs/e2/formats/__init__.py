"""Stdlib readers and writers for the lab's synthetic spreadsheet, PDF and mbox files."""

from .mboxutil import read_mbox, write_mbox
from .pdfutil import read_pdf_text, write_pdf
from .xlsxutil import read_xlsx, write_xlsx

__all__ = ["read_xlsx", "write_xlsx", "read_pdf_text", "write_pdf", "read_mbox", "write_mbox"]
