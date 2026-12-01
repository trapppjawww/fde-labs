"""Lab token counter for the A4 budget.

This is not a vendor tokenizer. One lab token is four characters, rounded up.
The same function is used to enforce the budget and to report usage, so the
units stay consistent whether you run recorded, local, or live.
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
    return total
