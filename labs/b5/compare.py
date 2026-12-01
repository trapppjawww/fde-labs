from __future__ import annotations

def problems(summary: dict, expected: dict) -> list[str]:
    out = []
    for key in ("ok", "ci_ok", "rubric_ok"):
        if summary.get(key) != expected.get(key):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    if summary.get("leaked"):
        out.append("secret-shaped token leaked in " + ", ".join(summary["leaked"]))
    if not summary.get("ok"):
        reasons = (summary.get("rubric") or {}).get("reasons") or []
        if not summary.get("ci_ok"):
            reasons = ["ci failed"] + reasons
        out.append("; ".join(reasons) or "headless run failed")
    for key in ("tokens", "turns"):
        if key in expected and summary.get(key) != expected.get(key):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    return out
