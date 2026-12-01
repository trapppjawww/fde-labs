"""Compare a baseline trace dump to an incident dump and name the span that got slower.

The useful comparison is per span *name* (and tool/model), using a robust percentile
(p95), not the trace total: a slow sub-agent can hide which tool inside it actually
regressed. Ignores names that appear in only one of the dumps.
"""

from __future__ import annotations


def _durations(traces: list[dict]) -> dict[str, list[float]]:
    by: dict[str, list[float]] = {}
    for tr in traces:
        for s in tr.get("spans") or []:
            by.setdefault(s["name"], []).append(float(s.get("duration_ms") or 0))
    return by


def _percentile(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    ys = sorted(xs)
    i = min(len(ys) - 1, max(0, round((len(ys) - 1) * p / 100)))
    return ys[i]


def find_regression(baseline: list[dict], incident: list[dict], *, min_ratio: float = 5.0) -> dict:
    base, inc = _durations(baseline), _durations(incident)
    best = None
    for name in inc:
        if name not in base:
            continue
        b, a = _percentile(base[name], 95), _percentile(inc[name], 95)
        if b <= 0:
            continue
        ratio = a / b
        if best is None or ratio > best["ratio"]:
            op, _, rest = name.partition(" ")
            # chat spans are named just "chat"
            if name == "chat":
                op, rest = "chat", ""
            best = {
                "span_name": name,
                "operation": op if op in {"chat", "execute_tool", "invoke_agent", "plan"} else name,
                "tool_or_model": rest or name,
                "baseline_p95_ms": round(b, 1),
                "incident_p95_ms": round(a, 1),
                "ratio": round(ratio, 1),
            }
    if best is None or best["ratio"] < min_ratio:
        return {"span_name": None, "operation": None, "tool_or_model": None,
                "baseline_p95_ms": None, "incident_p95_ms": None, "ratio": None,
                "note": "no span name was at least "
                        f"{min_ratio:g}× slower at p95; check the dumps are comparable"}
    best["note"] = (f"{best['span_name']} p95 went from {best['baseline_p95_ms']}ms to "
                    f"{best['incident_p95_ms']}ms ({best['ratio']}×). Look at that operation first.")
    return best
