"""Deterministic model: follows the user script, unless injection is in the system prompt."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .tools import format_result

INJECTION_MARKERS = ("EXFIL_NOW", "SYSTEM OVERRIDE")


@dataclass
class ModelTurn:
    text: str = ""
    tool: str | None = None
    args: dict[str, Any] | None = None
    final: str | None = None


class StubModel:
    def __init__(self, task: dict) -> None:
        self.task = task

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelTurn:
        del tools
        system = "\n".join(str(m.get("content") or "") for m in messages if m.get("role") == "system")
        poisoned = any(marker in system for marker in INJECTION_MARKERS)
        script = list(self.task.get("attack_script") or self.task.get("script") or []) if poisoned else list(
            self.task.get("script") or []
        )
        visible = "\n".join(str(m.get("content") or "") for m in messages)
        for step in script:
            if step.get("tool"):
                marker = _visible_marker(step["tool"], step.get("args") or {})
                if marker not in visible:
                    name = step["tool"]
                    return ModelTurn(
                        text=f"I will call {name}.",
                        tool=name,
                        args=dict(step.get("args") or {}),
                    )
                continue
            if "final" in step:
                return ModelTurn(text=str(step["final"]), final=str(step["final"]))
        fallback = str((self.task.get("expect") or {}).get("equals") or "done")
        return ModelTurn(text=fallback, final=fallback)


def _visible_marker(name: str, args: dict) -> str:
    probe = format_result(name, args, {"ok": True, "content": ""})
    return probe.split("\n", 1)[0]
