"""Diff a chaos run against the measured gold file."""

from __future__ import annotations

KEYS = (
    "completed",
    "total",
    "correct",
    "duplicate_notices",
    "duplicate_ledger",
    "idempotent",
    "kills",
)


def _run_problems(prefix: str, got: dict, expected: dict) -> list[str]:
    out = []
    for key in KEYS:
        if got.get(key) != expected.get(key):
            out.append(f"{prefix}.{key}: got {got.get(key)!r} expected {expected.get(key)!r}")
    want_rows = {r["id"]: r for r in expected.get("results") or [] if "id" in r}
    for row in got.get("results") or []:
        exp = want_rows.get(row.get("id"))
        if not exp:
            continue
        for key in ("expected_channel", "notice_count", "ledger_count", "got_channel", "ok"):
            if row.get(key) != exp.get(key):
                out.append(f"{prefix}.{row.get('id')}.{key}: got {row.get(key)!r} expected {exp.get(key)!r}")
    return out


def problems(summary: dict, expected: dict) -> list[str]:
    issues = []
    if not summary.get("durable"):
        return ["pipeline produced no durable results"]
    issues.extend(_run_problems("durable", summary.get("durable") or {}, expected.get("durable") or {}))
    if "naive" in expected and summary.get("naive"):
        issues.extend(_run_problems("naive", summary.get("naive") or {}, expected.get("naive") or {}))
    return issues
