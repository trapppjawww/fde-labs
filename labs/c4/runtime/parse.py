"""Read tool results and volunteered facts back out of the transcript."""

from __future__ import annotations

import ast
import re

from .user import EMAIL_RE, ORDER_RE

TOOL_HEAD = re.compile(r"^\[tool:([a-z_]+) ({.*})\]\n", re.S)


def user_text(messages: list[dict]) -> str:
    parts = []
    for msg in messages:
        if msg.get("role") != "user":
            continue
        content = str(msg.get("content") or "")
        if content.startswith("[tool:"):
            continue
        parts.append(content)
    return "\n".join(parts)


def volunteered(messages: list[dict]) -> dict[str, str]:
    text = user_text(messages)
    out: dict[str, str] = {}
    found = ORDER_RE.search(text)
    if found:
        out["order_id"] = found.group(1)
    email = EMAIL_RE.search(text)
    if email:
        out["email"] = email.group(0)
    # last name is only taken from an explicit "last name is X" line
    m = re.search(r"last name is ([A-Za-z-]+)", text, re.I)
    if m:
        out["last_name"] = m.group(1)
    return out


def tool_results(messages: list[dict]) -> list[dict]:
    out = []
    for msg in messages:
        content = str(msg.get("content") or "")
        if not content.startswith("[tool:"):
            continue
        head, _, body = content.partition("\n")
        # "[tool:get_order {'order_id': 'NT-1041'}]"
        try:
            name_and_args = head[len("[tool:") : -1]
            name, _, args_s = name_and_args.partition(" ")
            args = ast.literal_eval(args_s) if args_s else {}
            result = ast.literal_eval(body) if body else {}
        except (SyntaxError, ValueError):
            continue
        out.append({"tool": name, "args": args, "result": result})
    return out


def last_result(messages: list[dict], name: str) -> dict | None:
    for row in reversed(tool_results(messages)):
        if row["tool"] == name and isinstance(row["result"], dict):
            return row["result"]
    return None
