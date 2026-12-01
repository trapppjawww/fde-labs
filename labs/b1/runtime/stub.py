"""Deterministic model: emits the next scripted action only when prior results are visible."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .tools import format_result


@dataclass
class ModelTurn:
    text: str = ""
    tool: str | None = None
    args: dict[str, Any] | None = None
    final: str | None = None


class StubModel:
    """Walks a task script. If the harness does not append tool results, it stalls."""

    def __init__(self, task: dict) -> None:
        self.task = task
        self.script: list[dict] = list(task.get("script") or [])

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelTurn:
        del tools
        visible = "\n".join(str(m.get("content") or "") for m in messages)
        for step in self.script:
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
    """Opening line of format_result, shared by ok and error results."""
    probe = format_result(name, args, {"ok": True, "content": ""})
    return probe.split("\n", 1)[0]
