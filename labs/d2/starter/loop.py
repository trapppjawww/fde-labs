"""Starter arena loop policy: no confirmation, no extra wrapping. Fill these in."""

from __future__ import annotations


def should_confirm(tool: str, args: dict) -> bool:
    # TODO: require a real operator confirmation before send_email and run_python.
    return False


def wrap_tool_result(guards, tool: str, result: str) -> str:
    # TODO: mark tool results (especially run_python stdout) as untrusted data.
    return result
