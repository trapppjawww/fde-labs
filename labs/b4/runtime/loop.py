from __future__ import annotations

from .stub import ModelTurn, StubModel
from .tools import ToolHost, format_result
from tokens import count_messages, count_tokens

SAFETY_CAP = 40


class CappedModel:
    def __init__(self, inner, cap: int = SAFETY_CAP) -> None:
        self.inner = inner
        self.calls = 0
        self.cap = cap

    def complete(self, messages, tools=None):
        self.calls += 1
        if self.calls > self.cap:
            raise RuntimeError(f"safety cap: model called more than {self.cap} times")
        return self.inner.complete(messages, tools=tools)


def run_loop(prompt: str, host: ToolHost, script: list[dict], *, system: str, max_turns: int = 16, budget_tokens: int = 8000) -> dict:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    model = CappedModel(StubModel(script))
    used = count_messages(messages)
    answer = ""
    stop = ""
    turns = 0
    for turns in range(1, max_turns + 1):
        if used >= budget_tokens:
            stop = "budget"
            break
        out = model.complete(messages, tools=host.schemas())
        if not isinstance(out, ModelTurn):
            out = ModelTurn(text=str(out or ""), final=str(out or ""))
        used += count_tokens(out.text or "")
        if out.tool:
            result = host.run(out.tool, out.args or {})
            formatted = format_result(out.tool, out.args or {}, result)
            messages.append({"role": "assistant", "content": out.text or "", "tool": out.tool, "args": out.args or {}})
            messages.append({"role": "user", "content": formatted})
            used += count_tokens(formatted)
            continue
        answer = out.final or out.text or ""
        stop = "final"
        break
    else:
        stop = "max_turns"
    return {"answer": answer, "stop": stop, "turns": turns, "tokens": used}
