"""Minimal uncompressed PDFs so a stdlib extractor can read the invoice text.

Real vendor PDFs are often compressed or image-only; this lab's invoices are
deliberately simple (Helvetica, literal strings, no filters) and all fictional.
"""

from __future__ import annotations

import re
from pathlib import Path


def write_pdf(path: Path, lines: list[str], *, title: str = "Invoice") -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # 12-point Helvetica, 18pt leading, starting at y=720 on a US Letter page.
    ops = ["BT", "/F1 12 Tf", "72 720 Td"]
    for i, line in enumerate(lines):
        if i:
            ops.append("0 -18 Td")
        ops.append(f"({_pdf_string(line)}) Tj")
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1", "replace")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
        ),
        b"4 0 obj << /Length %d >> stream\n" % len(stream) + stream + b"\nendstream\nendobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    header = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    body = header
    offsets = [0]
    for obj in objects:
        offsets.append(len(body))
        body += obj
    xref_pos = len(body)
    xref = [f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n"]
    for off in offsets[1:]:
        xref.append(f"{off:010d} 00000 n \n")
    trailer = (
        f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode("ascii")
    path.write_bytes(body + "".join(xref).encode("ascii") + trailer)
    return path


def read_pdf_text(path: Path) -> str:
    """Pull literal strings shown with Tj / TJ from uncompressed PDF streams."""
    raw = Path(path).read_bytes()
    # Join stream bodies; these invoices have no /Filter.
    chunks = re.findall(rb"stream\r?\n(.*?)\nendstream", raw, flags=re.S)
    text: list[str] = []
    for chunk in chunks:
        try:
            src = chunk.decode("latin-1")
        except UnicodeDecodeError:
            src = chunk.decode("latin-1", "replace")
        for m in re.finditer(r"\((?:\\.|[^\\)])*\)\s*Tj", src):
            text.append(_unpdf_string(m.group(0).rsplit(")", 1)[0][1:]))
        for arr in re.finditer(r"\[(.*?)\]\s*TJ", src, flags=re.S):
            for m in re.finditer(r"\((?:\\.|[^\\)])*\)", arr.group(1)):
                text.append(_unpdf_string(m.group(1)))
    return "\n".join(text)


def _pdf_string(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _unpdf_string(text: str) -> str:
    return text.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
