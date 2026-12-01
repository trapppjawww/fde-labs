from __future__ import annotations
from typing import Any
from .hooks import HookSet
from .workspace import PathError, Workspace

SCHEMAS = (
    {"name": "read", "description": "Read a file.", "parameters": {"path": {"type": "string"}}},
    {"name": "write", "description": "Write a file (hooks may deny).", "parameters": {"path": {"type": "string"}, "content": {"type": "string"}}},
    {"name": "list", "description": "List a directory.", "parameters": {"path": {"type": "string"}}},
    {"name": "load_skill", "description": "Load a skill body by name.", "parameters": {"name": {"type": "string"}}},
    {"name": "conventions", "description": "MCP-like resource: read repo conventions.", "parameters": {}},
)

def format_result(name: str, args: dict, result: dict) -> str:
    if name == "load_skill":
        label = f"load_skill name={args.get('name', '')}"
    elif name == "conventions":
        label = "conventions"
    else:
        label = f"{name} path={args.get('path', '')}"
    status = "ok" if result.get("ok") else "error"
    return f"[tool:{label}]\nstatus={status}\n{result.get('content') or ''}\n[/tool]"


class ToolHost:
    def __init__(self, workspace: Workspace, hooks: HookSet) -> None:
        self.workspace = workspace
        self.hooks = hooks
        self.written: list[str] = []

    def schemas(self) -> list[dict]:
        return [dict(s) for s in SCHEMAS]

    def run(self, name: str, args: dict[str, Any] | None) -> dict:
        args = args or {}
        try:
            if name == "read":
                return {"ok": True, "content": self.workspace.read(str(args.get("path") or ""))}
            if name == "write":
                path = str(args.get("path") or "")
                content = str(args.get("content") or "")
                denied = self.hooks.pre_write(path, content)
                if denied:
                    return {"ok": False, "content": denied, "denied": True}
                msg = self.workspace.write(path, content)
                self.written.append(path)
                return {"ok": True, "content": msg}
            if name == "list":
                path = self.workspace.resolve(str(args.get("path") or "."))
                names = sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir())
                return {"ok": True, "content": "\n".join(names)}
            if name == "load_skill":
                skill = str(args.get("name") or "")
                return {"ok": True, "content": self.workspace.read(f"skills/{skill}.md")}
            if name == "conventions":
                if self.workspace.exists("CONVENTIONS.md"):
                    return {"ok": True, "content": self.workspace.read("CONVENTIONS.md")}
                return {"ok": False, "content": "no conventions resource"}
            return {"ok": False, "content": f"unknown tool: {name}"}
        except FileNotFoundError as exc:
            return {"ok": False, "content": f"not found: {exc}"}
        except (PathError, ValueError, OSError) as exc:
            return {"ok": False, "content": str(exc)}
