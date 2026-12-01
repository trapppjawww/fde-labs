"""Diff a measured run against the gold file."""

from __future__ import annotations

KEYS = ("successes", "total", "tokens", "lab_ms", "subagents", "batches", "artifacts", "telephone")


def _run_problems(prefix: str, got: dict, expected: dict) -> list[str]:
    out = []
    for key in KEYS:
        if got.get(key) != expected.get(key):
            out.append(f"{prefix}.{key}: got {got.get(key)!r} expected {expected.get(key)!r}")
    want = {r["id"]: r for r in expected.get("results") or [] if "id" in r}
    for row in got.get("results") or []:
        exp = want.get(row.get("id"))
        if not exp:
            continue
        for key in ("expected", "got", "ok"):
            if row.get(key) != exp.get(key):
                out.append(f"{prefix}.{row.get('id')}.{key}: got {row.get(key)!r} expected {exp.get(key)!r}")
    return out


def problems(summary: dict, expected: dict) -> list[str]:
    issues = []
    if not summary.get("team"):
        return ["pipeline produced no team results"]
    for key in ("single", "team", "naive"):
        if key in expected and summary.get(key):
            issues.extend(_run_problems(key, summary.get(key) or {}, expected.get(key) or {}))
    return issues
