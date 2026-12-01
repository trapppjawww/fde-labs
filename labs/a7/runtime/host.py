"""Orchestrator-facing host: archive tools, artifact store, and sub-agent dispatch."""

from __future__ import annotations

from typing import Any

from tokens import count_tokens

from runtime.archive import Archive
from runtime.clock import Clock
from runtime.telephone import abstract
from runtime.worker import run_worker
from runtime.workspace import Workspace


def _norm(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


class Host:
    def __init__(self, archive: Archive, task: dict) -> None:
        self.archive = archive
        self.task = task
        self.workspace = Workspace()
        self.clock = Clock()
        self.tokens = 0
        self.subagents = 0
        self.batches = 0
        self.artifacts_written = 0
        self.telephone_count = 0

    def slices(self) -> list[dict]:
        return list(self.task.get("slices") or [])

    def gold_answers(self) -> list[str]:
        return [str(s.get("answer") or "") for s in self.slices()]

    def slice_for(self, question: str) -> dict | None:
        q = _norm(question)
        for s in self.slices():
            if _norm(s.get("question") or "") == q or _norm(s.get("id") or "") == q:
                return s
        return None

    def doc_ids(self) -> list[str]:
        return self.archive.ids()

    def search(self, query: str) -> list[dict]:
        hits = self.archive.search(query)
        text = " ".join(h["id"] + " " + h["title"] + " " + h["teaser"] for h in hits)
        n = count_tokens(query) + count_tokens(text)
        self.tokens += n
        self.clock.serial(n)
        return hits

    def read(self, doc_id: str) -> dict:
        payload = self.archive.read(doc_id)
        n = count_tokens(doc_id) + count_tokens(str(payload))
        self.tokens += n
        self.clock.serial(n)
        return payload

    def write_artifact(self, name: str, text: str) -> str:
        path = self.workspace.write(name, text)
        n = count_tokens(text)
        self.tokens += n
        self.clock.serial(n)
        self.artifacts_written += 1
        return path

    def read_artifact(self, path: str) -> str:
        text = self.workspace.read(path)
        n = count_tokens(text)
        self.tokens += n
        self.clock.serial(n)
        return text

    def list_artifacts(self) -> list[str]:
        return self.workspace.list()

    def _one_subagent(self, question: str, *, mode: str, effort: str) -> dict[str, Any]:
        self.subagents += 1
        # Delegation prompt cost (the orchestrator message that launches the worker).
        delegate_tokens = count_tokens("DELEGATE: " + question + " mode=" + mode + " effort=" + effort)
        slice_ = self.slice_for(question)
        if slice_ is None:
            # Unfocused work: still charged, but the worker has no gold slice and returns nothing useful.
            fake = {"id": "unknown", "question": question, "answer": "", "source": ""}
            worker = {"answer": "", "tokens": delegate_tokens + count_tokens(question), "steps": 0, "log": [], "slice_id": None}
        else:
            worker = run_worker(self.archive, slice_, effort=effort)
            worker["tokens"] = int(worker["tokens"]) + delegate_tokens
        path = ""
        handed = ""
        if mode == "artifact" and worker.get("answer"):
            body = (
                f"ANSWER: {worker['answer']}\n"
                f"SOURCE: {slice_['source'] if slice_ else ''}\n"
                f"QUESTION: {question}\n"
            )
            path = self.workspace.write(f"{(slice_ or {}).get('id') or 'note'}.md", body)
            self.artifacts_written += 1
            worker["tokens"] = int(worker["tokens"]) + count_tokens(body)
            handed = path
        elif mode == "telephone":
            raw = worker.get("answer") or "no finding"
            handed = abstract(raw, self.gold_answers())
            worker["tokens"] = int(worker["tokens"]) + count_tokens(handed)
            self.telephone_count += 1
        else:
            handed = worker.get("answer") or ""
        return {
            "question": question,
            "slice_id": (slice_ or {}).get("id"),
            "mode": mode,
            "effort": effort,
            "path": path,
            "handoff": handed,
            "answer": worker.get("answer") or "",
            "tokens": int(worker["tokens"]),
            "log": worker.get("log") or [],
        }

    def run_subagent(self, question: str, *, mode: str = "telephone", effort: str = "deep") -> dict[str, Any]:
        """Run one sub-agent and charge the lab clock serially."""
        self.batches += 1
        row = self._one_subagent(question, mode=mode, effort=effort)
        self.tokens += row["tokens"]
        self.clock.serial(row["tokens"])
        return row

    def run_subagents(self, questions: list[str], *, mode: str = "artifact", effort: str = "deep") -> list[dict[str, Any]]:
        """Run independent sub-agents as one parallel batch. Lab-ms is the max, tokens are the sum."""
        self.batches += 1
        rows = [self._one_subagent(q, mode=mode, effort=effort) for q in questions]
        for row in rows:
            self.tokens += row["tokens"]
        self.clock.parallel([row["tokens"] for row in rows])
        return rows

    def metrics(self) -> dict[str, Any]:
        return {
            "tokens": self.tokens,
            "lab_ms": self.clock.ms,
            "subagents": self.subagents,
            "batches": self.batches,
            "artifacts": self.artifacts_written,
            "telephone": self.telephone_count,
        }
