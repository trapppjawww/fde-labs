"""Official single-agent baseline: one worker per question, in series, no sub-agents."""

from __future__ import annotations

from runtime.archive import Archive
from runtime.clock import Clock
from runtime.worker import run_worker


def run_solo(archive: Archive, task: dict) -> dict:
    clock = Clock()
    tokens = 0
    answers: dict[str, str] = {}
    logs = []
    for slice_ in task["slices"]:
        # A single agent still pays a short instruction prefix per question.
        from tokens import count_tokens

        prefix = count_tokens("SOLO: " + slice_["question"])
        row = run_worker(archive, slice_, effort="deep")
        used = int(row["tokens"]) + prefix
        tokens += used
        clock.serial(used)
        answers[slice_["id"]] = row.get("answer") or ""
        logs.append(row)
    return {
        "label": "single",
        "answers": answers,
        "tokens": tokens,
        "lab_ms": clock.ms,
        "subagents": 0,
        "batches": 0,
        "artifacts": 0,
        "telephone": 0,
        "log": logs,
    }
