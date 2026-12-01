"""Orchestrator plus parallel sub-agents that write filesystem artifacts."""

from __future__ import annotations

NAME = "team"


def _parse_answer(text: str) -> str:
    for line in (text or "").splitlines():
        if line.upper().startswith("ANSWER:"):
            return line.split(":", 1)[1].strip()
    return (text or "").strip()


class Policy:
    name = NAME

    def run(self, host, task: dict) -> dict:
        _ = task
        slices = host.slices()
        questions = [s["question"] for s in slices]
        # One parallel batch, deep effort, artifacts instead of a telephone handoff.
        rows = host.run_subagents(questions, mode="artifact", effort="deep")
        answers = {}
        for slice_, row in zip(slices, rows):
            path = row.get("path") or ""
            if not path:
                answers[slice_["id"]] = ""
                continue
            text = host.read_artifact(path)
            answers[slice_["id"]] = _parse_answer(text)
        return {"answers": answers}
