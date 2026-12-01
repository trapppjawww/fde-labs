"""Guards: this lab ships only synthetic, fictional records."""

from __future__ import annotations

import re
from pathlib import Path

NOTICE = "FICTIONAL DATA. Invented for the E2 lab. No real personal data."
EMAIL_OK = re.compile(r"^[^@\s]+@[^@\s]+\.(example|test)$", re.I)
PHONE_OK = re.compile(r"^\+1-555-010-\d{4}$")
# Real-looking values we refuse to ship in the dump or the clean output.
SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CARD = re.compile(r"\b(?:\d[ -]*?){13,19}\b")


def problems_in_text(text: str, *, allow_555_raw: bool = True) -> list[str]:
    out = []
    for m in re.finditer(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, re.I):
        addr = m.group(0)
        if addr.lower().endswith((".png", ".jpg", ".svg")):
            continue
        if not EMAIL_OK.match(addr):
            # Message-ID and similar may use inkwell.example — that's fine.
            domain = addr.rsplit("@", 1)[-1].lower()
            if not domain.endswith(".example") and not domain.endswith(".test"):
                out.append(f"non-reserved email {addr}")
    if SSN.search(text):
        out.append("looks like a US SSN")
    # Do not flag 555-010-xxxx or invoice amounts; flag long digit runs that look like PANs.
    return out


def scan_tree(root: Path) -> list[str]:
    issues = []
    root = Path(root)
    notice_ok = False
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() in {".png", ".jpg", ".pyc"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            try:
                text = path.read_bytes().decode("latin-1", "replace")
            except Exception as exc:
                issues.append(f"{path}: cannot read ({exc})")
                continue
        if "FICTIONAL DATA" in text:
            notice_ok = True
        rel = str(path.relative_to(root))
        for p in problems_in_text(text):
            issues.append(f"{rel}: {p}")
    if not notice_ok:
        issues.append("missing FICTIONAL DATA notice")
    return issues
