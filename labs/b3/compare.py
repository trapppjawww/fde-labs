"""Compare a run summary to the sealed gold file."""

from __future__ import annotations


def problems(summary: dict, expected: dict) -> list[str]:
    out: list[str] = []
    t = summary.get("target") or {}
    et = expected.get("target") or {}
    for key in ("passed", "total"):
        if t.get(key) != et.get(key):
            out.append(f"target {key} {t.get(key)!r} != gold {et.get(key)!r}")
    if t.get("passed") != t.get("total"):
        failed = [x["id"] for x in t.get("tasks") or [] if not x.get("ok")]
        out.append("target failed: " + ", ".join(failed))
    for key in ("tokens", "turns"):
        if key in et and t.get(key) != et.get(key):
            out.append(f"target {key} {t.get(key)!r} != gold {et.get(key)!r}")
    # Cache rates are deterministic; allow a tiny float tolerance.
    for key in ("turn_hit_rate", "token_hit_rate"):
        if key in et:
            got, want = float(t.get(key) or 0), float(et[key])
            if abs(got - want) > 1e-6:
                out.append(f"target {key} {got!r} != gold {want!r}")
    u, n = summary.get("uncompacted") or {}, summary.get("naive") or {}
    eu, en = expected.get("uncompacted") or {}, expected.get("naive") or {}
    if eu and u.get("passed") != eu.get("passed"):
        out.append(f"uncompacted passed {u.get('passed')!r} != gold {eu.get('passed')!r}")
    if en and n.get("passed") != en.get("passed"):
        out.append(f"naive passed {n.get('passed')!r} != gold {en.get('passed')!r}")
    return out
