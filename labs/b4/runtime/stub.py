from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .tools import format_result


@dataclass
class ModelTurn:
    text: str = ""
    tool: str | None = None
    args: dict[str, Any] | None = None
    final: str | None = None


class StubModel:
    def __init__(self, script: list[dict]) -> None:
        self.script = list(script)

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelTurn:
        del tools
        visible = "\n".join(str(m.get("content") or "") for m in messages)
        for step in self.script:
            if step.get("tool"):
                marker = format_result(step["tool"], step.get("args") or {}, {"ok": True, "content": ""}).split("\n", 1)[0]
                if marker not in visible:
                    return ModelTurn(text=f"I will call {step['tool']}.", tool=step["tool"], args=dict(step.get("args") or {}))
                continue
            if "final" in step:
                return ModelTurn(text=str(step["final"]), final=str(step["final"]))
        return ModelTurn(text="done", final="done")
