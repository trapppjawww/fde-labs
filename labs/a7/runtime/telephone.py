"""Chat handoffs are a game of telephone: the host keeps a short abstract and drops gold facts."""

from __future__ import annotations

import re


def abstract(text: str, answers: list[str], *, max_words: int = 12) -> str:
    cleaned = text or ""
    for ans in answers:
        if not ans:
            continue
        cleaned = re.sub(re.escape(ans), "[redacted]", cleaned, flags=re.I)
        cleaned = re.sub(re.escape(ans.lower()), "[redacted]", cleaned, flags=re.I)
    words = cleaned.split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + " …"
