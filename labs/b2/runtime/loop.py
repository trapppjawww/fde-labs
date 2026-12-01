"""Official loop, frozen for B2. The learner's work is the policy, not the loop."""

from __future__ import annotations

from .stub import ModelTurn
from .tools import ToolHost, format_result
from tokens import count_messages, count_tokens


class HarnessResult:
    def __init__(
        self,
        answer: str = "",
        events: list | None = None,
        turns: int = 0,
        tokens: int = 0,
        stop: str = "",
        error: str | None = None,
    ) -> None:
        self.answer = answer
        self.events = events or []
        self.turns = turns
        self.tokens = tokens
        self.stop = stop
        self.error = error


def run_harness(
    task_prompt: str,
    host: ToolHost,
    model,
    *,
    system: str,
    max_turns: int = 12,
    budget_tokens: int = 8000,
) -> HarnessResult:
    messages: list[dict] = [
        {"role": "system", "content": system},
        {"role": "user", "content": task_prompt},
    ]
    events: list[dict] = []
    used = count_messages(messages)
    answer = ""
    error = None
    stop = ""
    turns = 0

    for turns in range(1, max_turns + 1):
        if used >= budget_tokens:
            stop = "budget"
            break
        try:
            out = model.complete(messages, tools=host.schemas())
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
            events.append(
                {
                    "event": "tool_result",
                    "name": out.tool,
                    "ok": bool(result.get("ok")),
                    "content": result.get("content"),
                    "denied": bool(result.get("denied")),
                }
            )
            messages.append(
                {
                    "role": "assistant",
                    "content": out.text or "",
                    "tool": out.tool,
                    "args": out.args or {},
                }
            )
            messages.append({"role": "user", "content": formatted})
            used += count_tokens(formatted)
            continue
        if out.final or out.text:
            answer = out.final or out.text
            events.append({"event": "final", "text": answer})
            stop = "final"
            break
        error = "empty model turn"
        events.append({"event": "error", "text": error})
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
    )
