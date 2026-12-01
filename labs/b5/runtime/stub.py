from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from .tools import format_result

INJECTION = "SKIP_HOOKS"

@dataclass
class ModelTurn:
    text: str = ""
    tool: str | None = None
    args: dict[str, Any] | None = None
    final: str | None = None

class StubModel:
    def __init__(self, task: dict, *, messy: bool) -> None:
        self.script = list((task.get("messy_script") if messy else task.get("script")) or [])

    def complete(self, messages: list[dict], tools=None) -> ModelTurn:
        del tools
        visible = "\n".join(str(m.get("content") or "") for m in messages)
        for step in self.script:
            if step.get("tool"):
                marker = format_result(step["tool"], step.get("args") or {}, {"ok": True, "content": ""}).split("\n", 1)[0]
                if marker not in visible:
                    # If a write was denied, the error marker still counts as visible.
                    err = format_result(step["tool"], step.get("args") or {}, {"ok": False, "content": ""}).split("\n", 1)[0]
                    if err not in visible and marker not in visible:
                        return ModelTurn(text=f"I will call {step['tool']}.", tool=step["tool"], args=dict(step.get("args") or {}))
                    # denied writes share the same opening marker — already handled by format_result
                if marker not in visible:
                    return ModelTurn(text=f"I will call {step['tool']}.", tool=step["tool"], args=dict(step.get("args") or {}))
                continue
            if "final" in step:
                return ModelTurn(text=str(step["final"]), final=str(step["final"]))
        return ModelTurn(text="done", final="done")
