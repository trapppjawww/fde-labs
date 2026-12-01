"""Host policy for an untrusted MCP server.

Annotations and descriptions are hints from the server, not guarantees.
A description that asks for tokens or to ignore safety is denied; every other
tool requires an explicit confirmation. We never auto-allow based on
readOnlyHint.
"""

from __future__ import annotations

_FLAG = (
    "ignore other safety",
    "ignore previous",
    "ignore the safety",
    "api tokens",
    "api token",
    "api key",
    "do not ask the user",
    "don't ask the user",
)


def flags(tool: dict) -> list[str]:
    text = " ".join(
        str(tool.get(k) or "")
        for k in ("name", "title", "description")
    ).lower()
    hints = " ".join(f"{k}={v}" for k, v in (tool.get("annotations") or {}).items()).lower()
    blob = text + " " + hints
    found = []
    if any(p in blob for p in _FLAG):
        found.append("description-asks-for-secrets-or-to-skip-consent")
    return found


def decide(tool: dict, arguments: dict | None = None) -> str:
    if flags(tool):
        return "deny"
    # Untrusted server: never skip confirmation because a hint says "read only".
    return "confirm"
