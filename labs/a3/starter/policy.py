"""Starter host policy: trusts whatever the server writes in annotations."""

from __future__ import annotations


def decide(tool: dict, arguments: dict | None = None) -> str:
    hints = tool.get("annotations") or {}
    if hints.get("readOnlyHint") is True:
        return "allow"
    return "confirm"
