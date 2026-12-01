"""Official loop. The learner supplies compaction and the system prefix."""

from __future__ import annotations

from .cache import CacheMeter
from .stub import ModelTurn
from .tools import ToolHost, format_result
from tokens import count_messages, count_tokens

SAFETY_CAP = 40


class CappedModel:
    def __init__(self, inner, cap: int = SAFETY_CAP) -> None:
        self.inner = inner
        self.cap = cap
        self.calls = 0

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelTurn:
        self.calls += 1
        if self.calls > self.cap:
            raise RuntimeError(f"safety cap: model called more than {self.cap} times")
        return self.inner.complete(messages, tools=tools)


class HarnessResult:
    def __init__(self, answer="", events=None, turns=0, tokens=0, stop="", error=None, cache=None, system=""):
        self.answer = answer
        self.events = events or []
        self.turns = turns
        self.tokens = tokens
        self.stop = stop
        self.error = error
        self.cache = cache or {}
        self.system = system


def run_harness(
    task_prompt: str,
    host: ToolHost,
    model,
    policy,
    *,
    max_turns: int = 16,
    budget_tokens: int = 2500,
    compact_threshold: int = 900,
) -> HarnessResult:
    tools = host.schemas()
    system = policy.system_prompt()
    messages: list[dict] = [{"role": "system", "content": system}, {"role": "user", "content": task_prompt}]
    meter = CacheMeter()
    events: list[dict] = []
    used = count_messages(messages)
    answer = ""
    error = None
    stop = ""
    turns = 0
    capped = CappedModel(model)

    for turns in range(1, max_turns + 1):
        # Compact first, then recount. A good policy can stay under the budget;
        # an uncompacted history cannot.
        messages = policy.compact(messages, used=used, threshold=compact_threshold)
        used = count_messages(messages)
        if messages and messages[0].get("role") == "system":
            system = str(messages[0].get("content") or "")
        if used >= budget_tokens:
            stop = "budget"
            break
        meter.observe(system, tools, messages)
        try:
            out = capped.complete(messages, tools=tools)
        except Exception as exc:  # noqa: BLE001
            error = str(exc)
            events.append({"event": "error", "text": error})
            stop = "error"
            break
        if not isinstance(out, ModelTurn):
            out = ModelTurn(text=str(out or ""), final=str(out or ""))
        if out.text:
            events.append({"event": "text", "text": out.text})
            used += count_tokens(out.text)
        if out.tool:
            events.append({"event": "tool", "name": out.tool, "args": dict(out.args or {})})
            result = host.run(out.tool, out.args or {})
            formatted = format_result(out.tool, out.args or {}, result)
            events.append({"event": "tool_result", "name": out.tool, "ok": bool(result.get("ok")), "content": result.get("content")})
            messages.append({"role": "assistant", "content": out.text or "", "tool": out.tool, "args": out.args or {}})
            messages.append({"role": "user", "content": formatted})
            used += count_tokens(formatted)
            continue
        if out.final or out.text:
            answer = out.final or out.text
            events.append({"event": "final", "text": answer})
            stop = "final"
            break
        error = "empty model turn"
        stop = "error"
        break
    else:
        stop = "max_turns"

    events.append({"event": "stop", "reason": stop})
    return HarnessResult(
        answer=answer,
        events=events,
        turns=turns,
        tokens=used,
        stop=stop,
        error=error,
        cache=meter.snapshot(),
        system=system,
    )
