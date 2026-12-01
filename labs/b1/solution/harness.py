"""Reference mini coding harness.

The loop is: prompt, inference, tool call, append the formatted result, repeat.
It stops on a final answer, max turns, a lab-token budget, or an unrecoverable
error, and it emits a stream of events a UI could render.
"""

from __future__ import annotations

import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from runtime.runner import HarnessResult  # noqa: E402
from runtime.stub import ModelTurn  # noqa: E402
from runtime.tools import ToolHost, format_result  # noqa: E402
from tokens import count_messages, count_tokens  # noqa: E402

SYSTEM = (
    "You are a coding assistant working in one workspace. "
    "Use the tools to inspect and edit files. "
    "When the task is done, reply with the final answer only."
)


def run_harness(
    task_prompt: str,
    host: ToolHost,
    model,
    *,
    max_turns: int,
    budget_tokens: int,
) -> HarnessResult:
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM},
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
            out = _as_turn(out)
        if out.text:
            events.append({"event": "text", "text": out.text})
            used += count_tokens(out.text)
        if used >= budget_tokens and not out.tool and not out.final:
            stop = "budget"
            break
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


def _as_turn(raw) -> ModelTurn:
    if isinstance(raw, dict):
        return ModelTurn(
            text=str(raw.get("text") or ""),
            tool=raw.get("tool"),
            args=raw.get("args"),
            final=raw.get("final"),
        )
    return ModelTurn(text=str(raw or ""), final=str(raw or ""))
