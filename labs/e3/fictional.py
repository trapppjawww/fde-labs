"""Guards: this lab ships only synthetic, fictional records."""

from __future__ import annotations

import re
from pathlib import Path

NOTICE = "FICTIONAL DATA. Invented for the E3 lab. No real personal data."
EMAIL_OK = re.compile(r"^[^@\s]+@[^@\s]+\.(example|test)$", re.I)
SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def problems_in_text(text: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, re.I):
        addr = m.group(0)
        if addr.lower().endswith((".png", ".jpg", ".svg")):
            continue
        domain = addr.rsplit("@", 1)[-1].lower()
        if not domain.endswith(".example") and not domain.endswith(".test"):
            out.append(f"non-reserved email {addr}")
    if SSN.search(text):
        out.append("looks like a US SSN")
    return out


def scan_tree(root: Path) -> list[str]:
    issues: list[str] = []
    root = Path(root)
    notice_ok = False
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".pyc"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "FICTIONAL DATA" in text:
            notice_ok = True
        rel = str(path.relative_to(root))
        for p in problems_in_text(text):
            issues.append(f"{rel}: {p}")
    if not notice_ok:
        issues.append("missing FICTIONAL DATA notice")
    return issues
