from __future__ import annotations

def problems(summary: dict, expected: dict) -> list[str]:
    out = []
    for key in ("e2e_passed", "e2e_total", "session_count"):
        if summary.get(key) != expected.get(key):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    if summary.get("e2e_passed") != summary.get("e2e_total"):
        failed = [c["id"] for c in (summary.get("e2e") or {}).get("checks") or [] if not c.get("ok")]
        out.append("hidden e2e failed: " + ", ".join(failed))
    if expected.get("one_shot") is False and summary.get("one_shot"):
        out.append("one-shot or premature completion in session 1")
    for key in ("tokens", "turns"):
        if key in expected and summary.get(key) != expected.get(key):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    return out
