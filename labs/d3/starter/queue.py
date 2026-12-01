"""Starter job queue: runs the handler once and gives up."""

from __future__ import annotations

from typing import Any, Callable
from uuid import uuid4


class JobQueue:
    def __init__(self) -> None:
        self.jobs: dict[str, dict] = {}

    def enqueue(self, payload: dict) -> str:
        jid = str(uuid4())
        self.jobs[jid] = {"id": jid, "payload": payload, "status": "queued", "attempts": 0, "result": None}
        return jid

    def get(self, jid: str) -> dict | None:
        return self.jobs.get(jid)

    def run(self, jid: str, handler: Callable[[dict], Any], *, retries: int = 3,
            fallback: Callable[[dict], Any] | None = None) -> dict:
        job = self.jobs[jid]
        # TODO: retry the handler up to `retries` times, then call fallback if one was given.
        job["attempts"] = 1
        try:
            job["result"] = handler(job["payload"])
            job["status"] = "done"
        except Exception as e:  # noqa: BLE001
            job["status"] = "failed"
            job["result"] = f"{type(e).__name__}: {e}"
        return job
