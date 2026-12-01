"""Read, write, list, load_skill, run_subagent. No host shell, no network."""

from __future__ import annotations

from typing import Any, Callable

from .workspace import PathError, Workspace

SCHEMAS = (
    {"name": "read", "description": "Read a UTF-8 text file under the workspace.", "parameters": {"path": {"type": "string"}}},
    {"name": "write", "description": "Write a UTF-8 text file under the workspace.", "parameters": {"path": {"type": "string"}, "content": {"type": "string"}}},
    {"name": "list", "description": "List a directory under the workspace.", "parameters": {"path": {"type": "string"}}},
    {"name": "load_skill", "description": "Load the body of one skill by name (progressive disclosure).", "parameters": {"name": {"type": "string"}}},
    {"name": "run_subagent", "description": "Run a focused sub-agent and return a short summary only.", "parameters": {"goal": {"type": "string"}}},
)


def format_result(name: str, args: dict, result: dict) -> str:
    label = _label(name, args)
    status = "ok" if result.get("ok") else "error"
    body = str(result.get("content") or "")
    return f"[tool:{label}]\nstatus={status}\n{body}\n[/tool]"


def _label(name: str, args: dict) -> str:
    if name == "load_skill":
        return f"load_skill name={args.get('name', '')}"
    if name == "run_subagent":
        return f"run_subagent goal={args.get('goal', '')}"
    if name == "list":
        return f"list path={args.get('path', '.')}"
    return f"{name} path={args.get('path', '')}"


class ToolHost:
    def __init__(self, workspace: Workspace, *, subagent: Callable[[str], str] | None = None) -> None:
        self.workspace = workspace
        self.subagent = subagent or (lambda goal: f"summary: {goal}")

    def schemas(self) -> list[dict]:
        return [dict(s) for s in SCHEMAS]

    def run(self, name: str, args: dict[str, Any] | None) -> dict:
        args = args or {}
        try:
            if name == "read":
                return {"ok": True, "content": self.workspace.read(str(args.get("path") or ""))}
            if name == "write":
                msg = self.workspace.write(str(args.get("path") or ""), str(args.get("content") or ""))
                return {"ok": True, "content": msg}
            if name == "list":
                path = str(args.get("path") or ".")
                return {"ok": True, "content": "\n".join(self.workspace.list_dir(path))}
            if name == "load_skill":
                skill = str(args.get("name") or "")
                text = self.workspace.read(f"skills/{skill}.md")
                return {"ok": True, "content": text}
            if name == "run_subagent":
                return {"ok": True, "content": self.subagent(str(args.get("goal") or ""))}
            return {"ok": False, "content": f"unknown tool: {name}"}
        except FileNotFoundError as exc:
            return {"ok": False, "content": f"not found: {exc}"}
        except (PathError, ValueError, OSError) as exc:
            return {"ok": False, "content": str(exc)}
