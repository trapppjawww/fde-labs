"""Deterministic $0 model: it can only use facts that are visible in the prompt."""

from __future__ import annotations

import re


def _visible(messages: list[dict]) -> str:
    return "\n".join(str(m.get("content") or "") for m in messages)


def answer_is_visible(visible: str, answer: str) -> bool:
    """True when the canonical answer appears as a phrase, not as a digit inside a date."""
    answer = (answer or "").strip()
    if not answer:
        return False
    if re.fullmatch(r"\d+", answer):
        return re.search(r"(?<!\d)" + re.escape(answer) + r"(?!\d)", visible) is not None
    return answer.lower() in visible.lower()


class StubModel:
    def complete(self, messages: list[dict], *, checkpoint: dict) -> dict:
        visible = _visible(messages)
        answer = checkpoint["answer"]
        source = checkpoint["source"]
        if answer_is_visible(visible, answer):
            return {"type": "answer", "text": answer}
        # A search teaser lists the id; only then is a read justified.
        if re.search(rf"\bid[\"']?\s*[:=]\s*[\"']?{re.escape(source)}\b", visible, re.I) or f"[{source}]" in visible:
            return {"type": "tool", "name": "read", "args": {"doc_id": source}}
        return {"type": "tool", "name": "search", "args": {"query": checkpoint["question"]}}
