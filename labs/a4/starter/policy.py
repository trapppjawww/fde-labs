"""Naive policy: prepend a long catalog, append every tool body, never compact.

TODO: give the model a short stable system prompt, keep notes, and drop raw
bodies once you have the fact — otherwise the token budget will run out
before the last checkpoints.
"""

from __future__ import annotations

NAME = "naive"

# A long, changing-looking preamble is the opposite of a cache-friendly prefix.
# It also wastes budget on catalog text the tools already provide just-in-time.
SYSTEM = (
    "You are an archive agent. Dump everything you see into the next prompt.\n"
    "Here is a reminder list of filing shelves you might never need: "
    + ("shelf A1, shelf A2, shelf A3, " * 30)
    + "end of shelves.\n"
    "Always keep every previous tool result in full."
)


class Policy:
    name = NAME

    def __init__(self) -> None:
        self._catalog = ""

    def bind(self, archive) -> None:
        # Anti-pattern: preload every body, every turn.
        chunks = []
        for doc in archive.docs.values():
            chunks.append(f"[{doc['id']}] {doc['title']}\n{doc['body']}")
        self._catalog = "PRELOADED ARCHIVE:\n" + "\n\n".join(chunks)

    def observe(self, history: list[dict], notes: str, observation: str) -> tuple[list[dict], str]:
        return list(history) + [{"role": "user", "content": observation}], notes

    def prepare(self, *, history: list[dict], notes: str, budget: int, used: int, brief: str) -> list[dict]:
        _ = notes, budget, used
        messages = [{"role": "system", "content": SYSTEM + "\n\nTASK BRIEF:\n" + brief}]
        if self._catalog:
            messages.append({"role": "user", "content": self._catalog})
        messages.extend(history)
        return messages

    def after(self, history: list[dict], notes: str, action: dict, *, observation: str) -> tuple[list[dict], str]:
        _ = action
        return list(history) + [{"role": "assistant", "content": "ok"}, {"role": "user", "content": observation}], notes
