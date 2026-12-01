"""Stdlib text helpers: tokenize, strip HTML, extract text from a simple PDF."""

from __future__ import annotations

import re

_TAG = re.compile(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>", re.I)
_WS = re.compile(r"\s+")
_TOKEN = re.compile(r"[a-z0-9]+(?:'[a-z]+)?", re.I)
_TJ = re.compile(r"\(([^\\()]*(?:\\.[^\\()]*)*)\)\s*Tj")
_HEADER = re.compile(r"(?im)^(page\s+\d+(\s+of\s+\d+)?|confidential|internal use only)\s*$")


def normalize(text: str) -> str:
    return _WS.sub(" ", (text or "").replace("\u00ad", "").replace("\u2011", "-")).strip().lower()


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text or "")]


def strip_html(text: str) -> str:
    return _WS.sub(" ", _TAG.sub(" ", text or "")).strip()


def drop_running_headers(text: str) -> str:
    lines = []
    for line in (text or "").splitlines():
        if _HEADER.match(line.strip()):
            continue
        lines.append(line)
    return "\n".join(lines)


def extract_pdf(data: bytes | str) -> str:
    """Pull literal strings from simple (unencrypted, Tj-only) PDFs. Not a full PDF parser."""
    raw = data.decode("latin-1", errors="replace") if isinstance(data, bytes) else data
    parts = []
    for m in _TJ.finditer(raw):
        s = m.group(1).replace("\\n", "\n").replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
        parts.append(s)
    return " ".join(parts).strip()


def write_text_pdf(lines: list[str], font_size: int = 12) -> bytes:
    """A one-page Helvetica PDF with one Tj per line. Good enough for the lab extractor."""
    # build content stream
    y = 720
    cmds = ["BT /F1 %d Tf" % font_size]
    for i, line in enumerate(lines):
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if i == 0:
            cmds.append("72 %d Td (%s) Tj" % (y, safe))
        else:
            cmds.append("0 -%d Td (%s) Tj" % (font_size + 4, safe))
    cmds.append("ET")
    stream = "\n".join(cmds).encode("latin-1", errors="replace")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.1\n")
    offsets = [0]
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out.extend(b"%d 0 obj\n" % i)
        out.extend(body)
        out.extend(b"\nendobj\n")
    xref = len(out)
    out.extend(b"xref\n0 %d\n" % (len(objs) + 1))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(b"%010d 00000 n \n" % off)
    out.extend(b"trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref))
    return bytes(out)
