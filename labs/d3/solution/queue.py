"""In-process job queue with retries and an optional fallback."""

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
        last = None
        for _ in range(max(1, retries)):
            job["attempts"] += 1
            try:
                job["result"] = handler(job["payload"])
                job["status"] = "done"
                return job
            except Exception as e:  # noqa: BLE001
                last = e
        if fallback is not None:
            job["result"] = fallback(job["payload"])
            job["status"] = "done"
            job["fallback"] = True
            return job
        job["status"] = "failed"
        job["result"] = f"{type(last).__name__}: {last}" if last else "failed"
        return job
