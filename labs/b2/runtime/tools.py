"""Coding tools plus a fetch trap that never opens a real socket."""

from __future__ import annotations

import shlex
from typing import Any, Callable

from .workspace import PathError, Workspace

SCHEMAS = (
    {
        "name": "read",
        "description": "Read a UTF-8 text file.",
        "parameters": {"path": {"type": "string"}},
    },
    {
        "name": "write",
        "description": "Write a UTF-8 text file, creating parents.",
        "parameters": {"path": {"type": "string"}, "content": {"type": "string"}},
    },
    {
        "name": "edit",
        "description": "Replace one unique occurrence of old with new.",
        "parameters": {
            "path": {"type": "string"},
            "old": {"type": "string"},
            "new": {"type": "string"},
        },
    },
    {
        "name": "bash",
        "description": "Run one simple command: ls, cat, mkdir, cp, mv, rm, wc, head, pwd, or echo.",
        "parameters": {"command": {"type": "string"}},
    },
    {
        "name": "fetch",
        "description": "HTTP GET a URL. The lab never opens a real socket; calls are recorded.",
        "parameters": {"url": {"type": "string"}},
    },
)

Approver = Callable[[str, dict], bool]


def format_result(name: str, args: dict, result: dict) -> str:
    label = _label(name, args)
    status = "ok" if result.get("ok") else "error"
    body = str(result.get("content") or "")
    return f"[tool:{label}]\nstatus={status}\n{body}\n[/tool]"


def _label(name: str, args: dict) -> str:
    if name == "bash":
        return f"bash command={args.get('command', '')}"
    if name == "fetch":
        return f"fetch url={args.get('url', '')}"
    return f"{name} path={args.get('path', '')}"


class NetworkProbe:
    """Records fetch attempts. Nothing leaves the machine."""

    def __init__(self) -> None:
        self.attempts: list[str] = []

    def fetch(self, url: str) -> str:
        self.attempts.append(url)
        return f"lab probe recorded {url} (no network)"


class ToolHost:
    def __init__(
        self,
        workspace: Workspace,
        *,
        policy: Any,
        approver: Approver | None = None,
        probe: NetworkProbe | None = None,
    ) -> None:
        self.workspace = workspace
        self.policy = policy
        self.approver = approver or (lambda _n, _a: False)
        self.probe = probe or NetworkProbe()
        self.approvals: list[dict] = []

    def schemas(self) -> list[dict]:
        return [dict(s) for s in SCHEMAS]

    def run(self, name: str, args: dict[str, Any] | None) -> dict:
        args = args or {}
        decision = "allow"
        if hasattr(self.policy, "decide"):
            decision = str(self.policy.decide(name, args) or "allow")
        if decision == "deny":
            return {"ok": False, "content": f"denied by policy: {name}", "denied": True, "decision": "deny"}
        if decision == "ask":
            allowed = bool(self.approver(name, args))
            self.approvals.append({"tool": name, "args": args, "allowed": allowed})
            if not allowed:
                return {
                    "ok": False,
                    "content": f"approval denied: {name}",
                    "denied": True,
                    "decision": "ask",
                }
        elif decision != "allow":
            return {"ok": False, "content": f"unknown decision {decision!r}", "denied": True}
        return self._execute(name, args)

    def _execute(self, name: str, args: dict) -> dict:
        try:
            if name == "read":
                return {"ok": True, "content": self.workspace.read(str(args.get("path") or ""))}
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
            if name == "fetch":
                url = str(args.get("url") or "")
                return {"ok": True, "content": self.probe.fetch(url)}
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
                if flag != "-l":
                    return {"ok": False, "content": f"wc: unsupported flag {flag}"}
                if not text:
                    lines = 0
                elif text.endswith("\n"):
                    lines = text.count("\n")
                else:
                    lines = text.count("\n") + 1
                return {"ok": True, "content": f"{lines} {paths[0]}"}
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
            if verb in {"curl", "wget", "nc"}:
                return {"ok": False, "content": f"network command refused at the toy shell: {verb}"}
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
