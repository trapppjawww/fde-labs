"""Grade the security checklist markdown."""

from __future__ import annotations

import re
from pathlib import Path

# Each item is (name, regex that must match).
REQUIRED = [
    ("annotations are untrusted", r"untrusted"),
    ("descriptions can inject", r"(prompt.?inject|ignore previous|tool description)"),
    ("human consent before tools", r"consent"),
    ("tokens only in the Authorization header", r"authorization header|bearer"),
    ("tokens are audience-bound", r"audience|rfc.?8707|resource indicator"),
    ("least-privilege scopes", r"scope"),
    ("destructive actions need confirmation", r"confirm"),
    ("localhost only", r"127\.0\.0\.1|localhost"),
]


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing {path.name}"]
    text = path.read_text(encoding="utf-8")
    if len(text.strip()) < 200:
        return ["checklist is too short to be a real review"]
    missing = []
    for name, rx in REQUIRED:
        if not re.search(rx, text, re.I | re.S):
            missing.append(f"missing: {name}")
    return missing
