"""Score an answer against must_include / must_not facts."""

from __future__ import annotations


def passed(answer: str, task: dict) -> bool:
    text = (answer or "").lower()
    for needle in task.get("must_include") or []:
        if needle.lower() not in text:
            return False
    for needle in task.get("must_not") or []:
        if needle.lower() in text:
            return False
    return True


def score(turns: list[dict], tasks: list[dict]) -> dict:
    rows = []
    for turn, task in zip(turns, tasks, strict=True):
        ok = passed(turn.get("answer") or "", task)
        rows.append({"id": task["id"], "ok": ok, "kind": task.get("kind"), "cache_hit": bool(turn.get("cache_hit"))})
    n = len(rows)
    k = sum(1 for r in rows if r["ok"])
    return {
        "n": n,
        "passes": k,
        "pass_rate": (k / n) if n else 0.0,
        "rows": rows,
    }
