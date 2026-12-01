"""Reference long-running policy: one feature a session, verify, then mark."""

from __future__ import annotations

import json
from pathlib import Path

from runtime.loop import run_loop

SYSTEM = (
    "You are the coding agent for a fictional web app. "
    "Read FEATURES.json and PROGRESS.md to get up to speed. "
    "Implement only the next failing feature. "
    "Run verify for that feature. Mark it passing only if verify succeeded. "
    "Update PROGRESS.md and write a checkpoint. Do not one-shot the project."
)


class Policy:
    name = "sessions"

    def run_session(self, sess: dict, host) -> dict:
        marked_before = _passing(host)
        result = run_loop(sess["prompt"], host, sess["script"], system=SYSTEM)
        marked_after = _passing(host)
        return {**result, "marked_before": marked_before, "marked_after": marked_after}


def _passing(host) -> list[str]:
    raw = host.workspace.read("FEATURES.json")
    data = json.loads(raw)
    return [f["id"] for f in data.get("features") or [] if f.get("status") == "passing"]
