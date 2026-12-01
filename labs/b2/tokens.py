"""Lab token counter.

This is not a vendor tokenizer. One lab token is four characters, rounded up.
"""

from __future__ import annotations


def count_tokens(text: str | None) -> int:
    if not text:
        return 0
    return (len(text) + 3) // 4


def count_messages(messages: list[dict]) -> int:
    total = 0
    for msg in messages:
        total += count_tokens(str(msg.get("role") or ""))
        total += count_tokens(str(msg.get("content") or ""))
        total += count_tokens(str(msg.get("name") or ""))
        if msg.get("tool"):
            total += count_tokens(str(msg.get("tool")))
        if msg.get("args"):
            total += count_tokens(str(msg.get("args")))
    return total
