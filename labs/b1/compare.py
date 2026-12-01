"""Compare a run summary to the sealed gold file."""

from __future__ import annotations


def problems(summary: dict, expected: dict) -> list[str]:
    out: list[str] = []
    for key in ("passed", "total"):
        if summary.get(key) != expected.get(key):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    if summary.get("passed") != summary.get("total"):
        failed = [t["id"] for t in summary.get("tasks") or [] if not t.get("ok")]
        out.append("failed tasks: " + ", ".join(failed) or "unknown")
    # Stub runs are deterministic; token and turn totals should match gold exactly.
    for key in ("tokens", "turns"):
        if key in expected and summary.get(key) != expected.get(key):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    return out
