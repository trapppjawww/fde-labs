"""YOUR instrumentation. The agent in agent.py already calls these hooks; fill them in.

Conventions (OpenTelemetry GenAI, Development, see the D1 lesson):
  - invoke_agent {agent}: gen_ai.operation.name=invoke_agent, gen_ai.agent.name, gen_ai.conversation.id
  - chat (kind CLIENT): gen_ai.operation.name=chat, gen_ai.provider.name, gen_ai.request.model,
    gen_ai.usage.input_tokens, gen_ai.usage.output_tokens, and (redacted) input/output messages
  - execute_tool {tool}: gen_ai.operation.name=execute_tool, gen_ai.tool.name, gen_ai.tool.call.id,
    and (redacted) arguments and result
  - On a failure: span status ERROR and error.type

Use `with self.tracer.span(name, kind=..., **attrs) as ctx` from otel.py.
Redact with starter.redact.redact before writing any message, argument or result.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from otel import Tracer  # noqa: F401  KIND_CLIENT, KIND_INTERNAL when you need them


class _Chat:
    def record(self, completion, messages, system, elapsed_ms=None) -> None:
        return  # TODO: write model, provider, tokens, redacted messages onto the chat span

    def error(self, error_type: str, message: str | None = None) -> None:
        return


class _Tool:
    def result(self, value) -> None:
        return  # TODO: write the redacted result

    def error(self, error_type: str, message: str | None = None) -> None:
        return


class Instrument:
    def __init__(self, tracer: Tracer, *, redact_on: bool = True):
        self.tracer = tracer
        self.redact_on = redact_on

    @contextmanager
    def agent(self, name: str, conversation_id: str | None = None) -> Iterator:
        yield  # TODO: a span named "invoke_agent {name}"

    @contextmanager
    def chat(self, agent_name: str) -> Iterator[_Chat]:
        yield _Chat()  # TODO: a span named "chat", kind CLIENT

    @contextmanager
    def tool(self, name: str, call_id, args: dict, agent_name: str) -> Iterator[_Tool]:
        yield _Tool()  # TODO: a span named "execute_tool {name}"
