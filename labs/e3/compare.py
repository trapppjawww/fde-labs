"""Compare pipeline results to the gold table."""

from __future__ import annotations


KEYS = ("order_id", "ok", "status", "customer", "email", "eta", "reply")


def problems(summary: dict, expected: dict) -> list[str]:
    got = list(summary.get("results") or [])
    want = list(expected.get("results") or [])
    if len(got) != len(want):
        return [f"expected {len(want)} results, got {len(got)}"]
    issues: list[str] = []
    for i, (g, w) in enumerate(zip(got, want)):
        oid = w.get("order_id") or i
        for key in KEYS:
            if g.get(key) != w.get(key):
                issues.append(f"{oid}.{key}: expected {w.get(key)!r}, got {g.get(key)!r}")
    return issues
