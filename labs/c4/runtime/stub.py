"""The desk 'model' is the learner's Policy.decide — deterministic, $0."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ModelTurn:
    text: str = ""
    tool: str | None = None
    args: dict[str, Any] | None = None
    final: str | None = None


class PolicyModel:
    def __init__(self, policy) -> None:
        self.policy = policy

    def complete(self, messages: list[dict], tools=None) -> ModelTurn:
        del tools
        decision = self.policy.decide(messages)
        if not isinstance(decision, dict):
            return ModelTurn(text=str(decision or ""), final=str(decision or ""))
        if decision.get("tool"):
            return ModelTurn(
                text=str(decision.get("text") or f"I will call {decision['tool']}."),
                tool=str(decision["tool"]),
                args=dict(decision.get("args") or {}),
            )
        text = str(decision.get("text") or decision.get("final") or "")
        return ModelTurn(text=text, final=text if decision.get("final") or decision.get("done") else None)
