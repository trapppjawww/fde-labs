"""Starter dashboard: a raw dump, not something a stakeholder can read."""

from __future__ import annotations

import json


def render(result: dict, baseline: dict, decision: dict) -> str:
    return "<html><body><pre>" + json.dumps({"result": {k: result[k] for k in result if k != "rows"}, "decision": decision}, indent=2) + "</pre></body></html>"
