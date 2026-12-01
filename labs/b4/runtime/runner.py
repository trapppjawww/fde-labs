"""Run five (or more) sessions, then grade hidden end-to-end tests."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import e2e
from .loop import run_loop
from .tools import ToolHost
from .workspace import Workspace


def run_sessions(policy, pack: Path, dest: Path) -> dict:
    if dest.exists():
        shutil.rmtree(dest)
    work = dest / "work"
    shutil.copytree(pack / "repo", work)
    meta = json.loads((pack / "task.json").read_text(encoding="utf-8"))
    sessions = json.loads((pack / "sessions.json").read_text(encoding="utf-8"))
    checkpoints = dest / "checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
    host = ToolHost(
        Workspace(work),
        storage_key=meta["storage_key"],
        title=meta["title"],
        checkpoints=checkpoints,
    )
    session_rows = []
    for sess in sessions:
        row = policy.run_session(sess, host)
        session_rows.append({"id": sess["id"], **row})
    hidden = e2e.run_suite(work, title=meta["title"], storage_key=meta["storage_key"])
    features = json.loads((work / "FEATURES.json").read_text(encoding="utf-8"))
    marked = [f["id"] for f in features.get("features") or [] if f.get("status") == "passing"]
    one_shot = _one_shot(session_rows, features)
    return {
        "set": pack.name,
        "notice": "FICTIONAL DATA. Invented for the B4 lab. No real personal data.",
        "title": meta["title"],
        "sessions": session_rows,
        "session_count": len(session_rows),
        "marked_passing": marked,
        "one_shot": one_shot,
        "e2e": hidden,
        "e2e_passed": hidden.get("passed"),
        "e2e_total": hidden.get("total"),
        "tokens": sum(int(s.get("tokens") or 0) for s in session_rows),
        "turns": sum(int(s.get("turns") or 0) for s in session_rows),
    }


def _one_shot(rows: list[dict], features: dict) -> bool:
    # True when session 1 already claimed every feature passing — premature completion.
    if not rows:
        return False
    claimed = rows[0].get("marked_after") or []
    ids = [f["id"] for f in features.get("features") or []]
    return bool(ids) and set(claimed) >= set(ids)
