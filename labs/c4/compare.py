from __future__ import annotations


def _close(a, b, tol: float = 1e-9) -> bool:
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return a == b


def problems(summary: dict, expected: dict) -> list[str]:
    out = []
    for key in ("ok", "n_tasks", "k", "n_trials", "tokens", "lab_ms", "turns"):
        if key in expected and summary.get(key) != expected.get(key):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    for key in ("pass1", "pass_at_4", "pass_hat_4"):
        if key in expected and not _close(summary.get(key), expected.get(key)):
            out.append(f"{key} {summary.get(key)!r} != gold {expected.get(key)!r}")
    gold_br = expected.get("breakdown") or {}
    got_br = summary.get("breakdown") or {}
    for kind, want in gold_br.items():
        if got_br.get(kind) != want:
            out.append(f"breakdown.{kind} {got_br.get(kind)!r} != gold {want!r}")
    return out
