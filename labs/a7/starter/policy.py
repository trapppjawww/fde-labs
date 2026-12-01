"""Naive team: a sub-agent per document, serial chat handoffs, no artifacts."""

from __future__ import annotations

NAME = "telephone"


class Policy:
    name = NAME

    def run(self, host, task: dict) -> dict:
        _ = task
        # Fan out one unfocused sub-agent per document, in series, over a chat handoff.
        notes = []
        for doc_id in host.doc_ids():
            row = host.run_subagent(f"Summarize document {doc_id}", mode="telephone", effort="light")
            notes.append(row.get("handoff") or "")
        # The orchestrator only sees telephone abstracts, so it cannot cite gold facts.
        return {"answers": {}, "notes": notes}
