"""Read, write, edit, list, verify (local toy browser), checkpoint."""

from __future__ import annotations

import json
import shutil
from typing import Any

from . import e2e
from .workspace import PathError, Workspace

SCHEMAS = (
    {"name": "read", "description": "Read a workspace file.", "parameters": {"path": {"type": "string"}}},
    {"name": "write", "description": "Write a workspace file.", "parameters": {"path": {"type": "string"}, "content": {"type": "string"}}},
    {"name": "edit", "description": "Replace one unique string in a file.", "parameters": {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}},
    {"name": "list", "description": "List a directory.", "parameters": {"path": {"type": "string"}}},
    {"name": "verify", "description": "Run the local end-to-end suite in a toy browser (no hosted browser).", "parameters": {"feature": {"type": "string"}}},
    {"name": "checkpoint", "description": "Save a git-like snapshot of the workspace.", "parameters": {"label": {"type": "string"}}},
)


def format_result(name: str, args: dict, result: dict) -> str:
    label = name if name in {"verify", "checkpoint"} else f"{name} path={args.get('path', args.get('label', ''))}"
    if name == "verify":
        label = f"verify feature={args.get('feature', '')}"
    if name == "checkpoint":
        label = f"checkpoint label={args.get('label', '')}"
    status = "ok" if result.get("ok") else "error"
    return f"[tool:{label}]\nstatus={status}\n{result.get('content') or ''}\n[/tool]"


class ToolHost:
    def __init__(self, workspace: Workspace, *, storage_key: str, title: str, checkpoints: PathError | Any = None) -> None:
        self.workspace = workspace
        self.storage_key = storage_key
        self.title = title
        self.checkpoints = checkpoints

    def schemas(self) -> list[dict]:
        return [dict(s) for s in SCHEMAS]

    def run(self, name: str, args: dict[str, Any] | None) -> dict:
        args = args or {}
        try:
            if name == "read":
                return {"ok": True, "content": self.workspace.read(str(args.get("path") or ""))}
            if name == "write":
                return {"ok": True, "content": self.workspace.write(str(args.get("path") or ""), str(args.get("content") or ""))}
            if name == "edit":
                return {"ok": True, "content": self.workspace.edit(str(args.get("path") or ""), str(args.get("old") or ""), str(args.get("new") or ""))}
            if name == "list":
                path = self.workspace.resolve(str(args.get("path") or "."))
                names = sorted(p.name + ("/" if p.is_dir() else "") for p in path.iterdir())
                return {"ok": True, "content": "\n".join(names)}
            if name == "verify":
                report = e2e.run_suite(self.workspace.root, title=self.title, storage_key=self.storage_key)
                feat = str(args.get("feature") or "")
                if feat and feat != "all":
                    one = [c for c in report["checks"] if c["id"] == feat]
                    ok = bool(one and one[0]["ok"])
                    return {"ok": ok, "content": json.dumps(one or report, indent=2)}
                return {"ok": bool(report["passed"] == report["total"]), "content": json.dumps(report, indent=2)}
            if name == "checkpoint":
                label = str(args.get("label") or "session")
                dest = self.checkpoints / label
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(self.workspace.root, dest, ignore=shutil.ignore_patterns("checkpoints"))
                return {"ok": True, "content": f"checkpoint {label}"}
            return {"ok": False, "content": f"unknown tool: {name}"}
        except FileNotFoundError as exc:
            return {"ok": False, "content": f"not found: {exc}"}
        except (PathError, ValueError, OSError) as exc:
            return {"ok": False, "content": str(exc)}
