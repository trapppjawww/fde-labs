"""TODO: compare baseline traces to incident traces and name the span that got slower.

Return a dict with: span_name, operation, tool_or_model, baseline_p95_ms, incident_p95_ms, ratio, note.
Compare p95 duration per span name, not the trace total: a slow sub-agent can hide which tool inside
it actually regressed. See the D1 lesson and solution/diagnose.py after you've tried.
"""

from __future__ import annotations


def find_regression(baseline: list[dict], incident: list[dict], *, min_ratio: float = 5.0) -> dict:
    return {"span_name": None, "operation": None, "tool_or_model": None,
            "baseline_p95_ms": None, "incident_p95_ms": None, "ratio": None, "note": "not implemented"}
