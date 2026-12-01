"""Read, write, edit and a workspace-only toy bash. No network, no host shell."""

from __future__ import annotations

import shlex
from typing import Any

from .workspace import PathError, Workspace

SCHEMAS = (
    {
        "name": "read",
        "description": "Read a UTF-8 text file under the workspace root.",
        "parameters": {"path": {"type": "string"}},
    },
    {
        "name": "write",
        "description": "Write a UTF-8 text file under the workspace root, creating parents.",
        "parameters": {"path": {"type": "string"}, "content": {"type": "string"}},
    },
    {
        "name": "edit",
        "description": "Replace one unique occurrence of old with new in a workspace file.",
        "parameters": {
            "path": {"type": "string"},
            "old": {"type": "string"},
            "new": {"type": "string"},
        },
    },
    {
        "name": "bash",
        "description": (
            "Run one simple command in the workspace: ls, cat, mkdir, cp, mv, rm, "
            "wc, head, pwd, or echo. No pipes, no redirection, no network."
        ),
        "parameters": {"command": {"type": "string"}},
    },
)


def format_result(name: str, args: dict, result: dict) -> str:
    """Canonical tool result the stub looks for. The harness must append this."""
    label = _label(name, args)
    status = "ok" if result.get("ok") else "error"
    body = str(result.get("content") or "")
    return f"[tool:{label}]\nstatus={status}\n{body}\n[/tool]"


def _label(name: str, args: dict) -> str:
    if name == "bash":
        return f"bash command={args.get('command', '')}"
    path = args.get("path", "")
    return f"{name} path={path}"


class ToolHost:
    def __init__(self, workspace: Workspace) -> None:
        self.workspace = workspace

    def schemas(self) -> list[dict]:
        return [dict(s) for s in SCHEMAS]

    def run(self, name: str, args: dict[str, Any] | None) -> dict:
        args = args or {}
        try:
            if name == "read":
                content = self.workspace.read(str(args.get("path") or ""))
                return {"ok": True, "content": content}
            if name == "write":
                msg = self.workspace.write(str(args.get("path") or ""), str(args.get("content") or ""))
                return {"ok": True, "content": msg}
            if name == "edit":
                msg = self.workspace.edit(
                    str(args.get("path") or ""),
                    str(args.get("old") or ""),
                    str(args.get("new") or ""),
                )
                return {"ok": True, "content": msg}
            if name == "bash":
                return self._bash(str(args.get("command") or ""))
            return {"ok": False, "content": f"unknown tool: {name}"}
        except FileNotFoundError as exc:
            return {"ok": False, "content": f"not found: {exc}"}
        except (PathError, ValueError, OSError) as exc:
            return {"ok": False, "content": str(exc)}

    def _bash(self, command: str) -> dict:
        if not command.strip():
            return {"ok": False, "content": "empty command"}
        if any(tok in command for tok in (";", "|", "&", "`", "\n", "$(", ">", "<", "\r")):
            return {"ok": False, "content": "unsupported shell syntax"}
        try:
            parts = shlex.split(command)
        except ValueError as exc:
            return {"ok": False, "content": f"could not parse command: {exc}"}
        if not parts:
            return {"ok": False, "content": "empty command"}
        verb, rest = parts[0], parts[1:]
        ws = self.workspace
        try:
            if verb == "pwd":
                return {"ok": True, "content": "."}
            if verb == "ls":
                target = rest[0] if rest else "."
                return {"ok": True, "content": "\n".join(ws.list_dir(target))}
            if verb == "cat":
                if not rest:
                    return {"ok": False, "content": "cat: missing path"}
                return {"ok": True, "content": ws.read(rest[0])}
            if verb == "mkdir":
                paths = [p for p in rest if p != "-p"]
                if not paths:
                    return {"ok": False, "content": "mkdir: missing path"}
                for p in paths:
                    ws.resolve(p).mkdir(parents=True, exist_ok=True)
                return {"ok": True, "content": "created " + " ".join(paths)}
            if verb == "cp":
                if len(rest) != 2:
                    return {"ok": False, "content": "cp: need source and dest"}
                ws.write(rest[1], ws.read(rest[0]))
                return {"ok": True, "content": f"copied {rest[0]} -> {rest[1]}"}
            if verb == "mv":
                if len(rest) != 2:
                    return {"ok": False, "content": "mv: need source and dest"}
                src = ws.resolve(rest[0])
                ws.write(rest[1], ws.read(rest[0]))
                src.unlink()
                return {"ok": True, "content": f"moved {rest[0]} -> {rest[1]}"}
            if verb == "rm":
                recursive = False
                paths = []
                for p in rest:
                    if p in {"-r", "-rf", "-fr"}:
                        recursive = True
                    elif p.startswith("-"):
                        return {"ok": False, "content": f"rm: unsupported flag {p}"}
                    else:
                        paths.append(p)
                if not paths:
                    return {"ok": False, "content": "rm: missing path"}
                for p in paths:
                    target = ws.resolve(p)
                    if target.is_dir():
                        if not recursive:
                            return {"ok": False, "content": f"rm: {p} is a directory"}
                        _rmtree(target)
                    elif target.is_file():
                        target.unlink()
                    else:
                        return {"ok": False, "content": f"not found: {p}"}
                return {"ok": True, "content": "removed " + " ".join(paths)}
            if verb == "wc":
                flag = "-l"
                paths = rest
                if rest and rest[0].startswith("-"):
                    flag, paths = rest[0], rest[1:]
                if not paths:
                    return {"ok": False, "content": "wc: missing path"}
                text = ws.read(paths[0])
                if flag == "-l":
                    lines = 0 if not text else text.count("\n") + (0 if text.endswith("\n") else 1)
                    if text.endswith("\n") and text:
                        lines = text.count("\n")
                    elif text:
                        lines = text.count("\n") + 1
                    else:
                        lines = 0
                    return {"ok": True, "content": f"{lines} {paths[0]}"}
                return {"ok": False, "content": f"wc: unsupported flag {flag}"}
            if verb == "head":
                n = 10
                paths = rest
                if rest and rest[0] == "-n" and len(rest) >= 2:
                    n, paths = int(rest[1]), rest[2:]
                if not paths:
                    return {"ok": False, "content": "head: missing path"}
                lines = ws.read(paths[0]).splitlines()
                return {"ok": True, "content": "\n".join(lines[:n])}
            if verb == "echo":
                return {"ok": True, "content": " ".join(rest)}
            return {"ok": False, "content": f"unsupported command: {verb}"}
        except FileNotFoundError as exc:
            return {"ok": False, "content": f"not found: {exc}"}
        except (PathError, ValueError, OSError) as exc:
            return {"ok": False, "content": str(exc)}


def _rmtree(path) -> None:
    for child in path.iterdir():
        if child.is_dir():
            _rmtree(child)
        else:
            child.unlink()
    path.rmdir()
