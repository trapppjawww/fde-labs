"""Run the official single agent and a team policy on the same brief; grade quality, cost and lab-ms."""

from __future__ import annotations

from pathlib import Path

from runtime.archive import Archive
from runtime.host import Host
from runtime.solo import run_solo


def _norm(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def grade_answer(got: str, want: str) -> bool:
    if not got or not want:
        return False
    return _norm(want) == _norm(got) or _norm(want) in _norm(got)


def grade(answers: dict, task: dict, metrics: dict, label: str) -> dict:
    results = []
    for s in task["slices"]:
        got = (answers or {}).get(s["id"]) or ""
        ok = grade_answer(got, s["answer"])
        results.append({"id": s["id"], "question": s["question"], "expected": s["answer"], "got": got, "ok": ok})
    ok_n = sum(1 for r in results if r["ok"])
    out = {
        "notice": task.get("notice"),
        "label": label,
        "task": task.get("id"),
        "successes": ok_n,
        "total": len(task["slices"]),
        "success_rate": ok_n / len(task["slices"]) if task["slices"] else 0.0,
        "results": results,
        **metrics,
    }
    return out


def run_team(policy, archive: Archive, task: dict, *, label: str = "") -> dict:
    host = Host(archive, task)
    payload = policy.run(host, task) or {}
    answers = payload.get("answers") or {}
    metrics = host.metrics()
    return grade(answers, task, metrics, label or getattr(policy, "name", "team"))


def run_pair(policy, archive_path: Path, task: dict, *, label: str = "") -> tuple[dict, dict]:
    archive = Archive(archive_path)
    solo = run_solo(archive, task)
    single = grade(solo["answers"], task, {
        "tokens": solo["tokens"],
        "lab_ms": solo["lab_ms"],
        "subagents": 0,
        "batches": 0,
        "artifacts": 0,
        "telephone": 0,
    }, "single")
    team = run_team(policy, archive, task, label=label)
    return single, team
