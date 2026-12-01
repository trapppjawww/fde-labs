"""Reference instrumentation: GenAI-convention spans around the agent, each model call and each tool.

Span names follow the OpenTelemetry GenAI conventions (Development, checked 2026-12-01):
  invoke_agent {gen_ai.agent.name}
  chat                                          (operation name only: model names are high-cardinality)
  execute_tool {gen_ai.tool.name}
  plan {gen_ai.agent.name}                      (not used here; the returns agent does not plan separately)

Input messages, tool arguments and tool results are opt-in attributes and often contain PII,
so they are written only after redact().
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from otel import KIND_CLIENT, KIND_INTERNAL, Tracer
from solution.redact import redact

# Provider names the conventions list, plus the lab's other routes as custom values (allowed).
PROVIDER = {
    "openai": "openai", "anthropic": "anthropic", "gemini": "gcp.gen_ai",
    "openrouter": "openrouter", "ollama": "ollama", "recorded": "recorded",
}


class _Chat:
    def __init__(self, ctx, redact_on):
        self._ctx, self._redact = ctx, redact_on

    def record(self, completion, messages, system, elapsed_ms=None) -> None:
        c = completion
        attrs = {
            "gen_ai.operation.name": "chat",
            "gen_ai.provider.name": PROVIDER.get(getattr(c, "provider", "") or "", c.provider if hasattr(c, "provider") else None),
            "gen_ai.request.model": getattr(c, "model", None),
            "gen_ai.response.model": getattr(c, "model", None),
            "gen_ai.usage.input_tokens": getattr(c, "input_tokens", None),
            "gen_ai.usage.output_tokens": getattr(c, "output_tokens", None),
        }
        if getattr(c, "reasoning_tokens", None) is not None:
            attrs["gen_ai.usage.reasoning.output_tokens"] = c.reasoning_tokens
        if getattr(c, "reasoning_effort", None):
            attrs["gen_ai.request.reasoning.level"] = c.reasoning_effort
        if self._redact:
            attrs["gen_ai.system_instructions"] = redact(system)
            attrs["gen_ai.input.messages"] = redact(messages)
            attrs["gen_ai.output.messages"] = redact(getattr(c, "text", "") or "")
        if elapsed_ms is not None:
            attrs["d1.recorded_elapsed_ms"] = round(elapsed_ms, 3)  # lab-only; not a GenAI attribute
        self._ctx.set(**{k: v for k, v in attrs.items() if v is not None})
        if getattr(c, "stop_reason", None) == "error" or getattr(c, "text", None) is None and not getattr(c, "tool_calls", None):
            pass  # a missing answer is not automatically an error; the agent may retry

    def error(self, error_type: str, message: str | None = None) -> None:
        self._ctx.error(error_type, message)


class _Tool:
    def __init__(self, ctx, redact_on):
        self._ctx, self._redact = ctx, redact_on

    def result(self, value) -> None:
        if self._redact:
            self._ctx.set(**{"gen_ai.tool.call.result": redact(value)})

    def error(self, error_type: str, message: str | None = None) -> None:
        self._ctx.error(error_type, message)


class Instrument:
    def __init__(self, tracer: Tracer, *, redact_on: bool = True):
        self.tracer = tracer
        self.redact_on = redact_on
        self._conversation_id: str | None = None

    @contextmanager
    def agent(self, name: str, conversation_id: str | None = None) -> Iterator:
        if conversation_id:
            self._conversation_id = conversation_id
        attrs = {"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": name}
        if self._conversation_id:
            attrs["gen_ai.conversation.id"] = self._conversation_id
        with self.tracer.span(f"invoke_agent {name}", kind=KIND_INTERNAL, **attrs):
            yield

    @contextmanager
    def chat(self, agent_name: str) -> Iterator[_Chat]:
        attrs = {"gen_ai.operation.name": "chat", "gen_ai.agent.name": agent_name}
        if self._conversation_id:
            attrs["gen_ai.conversation.id"] = self._conversation_id
        with self.tracer.span("chat", kind=KIND_CLIENT, **attrs) as ctx:
            yield _Chat(ctx, self.redact_on)

    @contextmanager
    def tool(self, name: str, call_id, args: dict, agent_name: str) -> Iterator[_Tool]:
        attrs = {
            "gen_ai.operation.name": "execute_tool",
            "gen_ai.tool.name": name,
            "gen_ai.tool.type": "function",
            "gen_ai.agent.name": agent_name,
        }
        if call_id:
            attrs["gen_ai.tool.call.id"] = call_id
        if self._conversation_id:
            attrs["gen_ai.conversation.id"] = self._conversation_id
        if self.redact_on:
            attrs["gen_ai.tool.call.arguments"] = redact(args)
        with self.tracer.span(f"execute_tool {name}", kind=KIND_INTERNAL, **attrs) as ctx:
            yield _Tool(ctx, self.redact_on)
