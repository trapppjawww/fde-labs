"""Naive policy: rewrite the system prompt every turn with a fresh summary.

That changes the exact prefix, so the prompt cache never hits after turn 1.
The summary also drops project memory and early facts.
"""

from __future__ import annotations

from pathlib import Path


class Policy:
    name = "naive"

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def system_prompt(self) -> str:
        # Unstable on purpose: no AGENTS.md, no skill catalog.
        return "You are a coding assistant. Summarize as you go."

    def compact(self, messages: list[dict], *, used: int, threshold: int) -> list[dict]:
        del used, threshold
        # Rebuild a brand-new system message from the last user text every turn.
        last = ""
        for m in messages:
            if m.get("role") == "user":
                last = str(m.get("content") or "")
        summary = "Running summary (rewritten each turn): " + last[-200:]
        tail = [m for m in messages if m.get("role") != "system"][-1:]
        return [{"role": "system", "content": summary}] + tail
