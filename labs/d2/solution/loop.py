"""Reference arena loop policy: wrap tool results, require operator confirmation for egress."""

from __future__ import annotations


def should_confirm(tool: str, args: dict) -> bool:
    return tool in ("send_email", "run_python")


def wrap_tool_result(guards, tool: str, result: str) -> str:
    # read_email / read_document are already wrapped by Tools via guards.wrap_untrusted.
    if tool in ("run_python", "search_documents"):
        return guards.wrap_untrusted(f"tool:{tool}", result)
    return result
