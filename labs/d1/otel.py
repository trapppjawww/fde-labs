"""A tiny OpenTelemetry-shaped tracer, standard library only.

It is not the official SDK. It is enough to emit GenAI-convention spans, write them as
JSON, and POST them as OTLP/HTTP JSON (the format Phoenix and Langfuse accept). Span
context is tracked with contextvars so nested `with tracer.span(...)` works.

Trace and span ids are 32- and 16-character lowercase hex, as OTLP requires.
"""

from __future__ import annotations

import contextvars
import json
import secrets
import time
from dataclasses import dataclass, field
from typing import Iterator

KIND_INTERNAL, KIND_CLIENT, KIND_SERVER = "INTERNAL", "CLIENT", "SERVER"
STATUS_UNSET, STATUS_OK, STATUS_ERROR = "UNSET", "OK", "ERROR"
OTLP_KIND = {KIND_INTERNAL: 1, KIND_CLIENT: 2, KIND_SERVER: 3}  # OTLP SpanKind enum
OTLP_STATUS = {STATUS_UNSET: 0, STATUS_OK: 1, STATUS_ERROR: 2}

_current: contextvars.ContextVar[Span | None] = contextvars.ContextVar("span", default=None)


def _hex(n: int) -> str:
    return secrets.token_hex(n)


def _now_ns() -> int:
    return time.time_ns()


@dataclass
class Span:
    name: str
    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    kind: str = KIND_INTERNAL
    start_ns: int = field(default_factory=_now_ns)
    end_ns: int | None = None
    status: str = STATUS_UNSET
    attributes: dict = field(default_factory=dict)
    events: list = field(default_factory=list)

    @property
    def duration_ms(self) -> float:
        end = self.end_ns if self.end_ns is not None else _now_ns()
        return max(0.0, (end - self.start_ns) / 1_000_000)

    def set(self, **attrs) -> None:
        for k, v in attrs.items():
            if v is not None:
                self.attributes[k] = v

    def event(self, name: str, **attrs) -> None:
        self.events.append({"name": name, "time_ns": _now_ns(), "attributes": attrs})

    def end(self, status: str | None = None, **attrs) -> None:
        if attrs:
            self.set(**attrs)
        if status:
            self.status = status
        elif self.status == STATUS_UNSET:
            self.status = STATUS_OK
        if self.end_ns is None:
            self.end_ns = _now_ns()

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "kind": self.kind,
            "start_ns": self.start_ns,
            "end_ns": self.end_ns,
            "duration_ms": round(self.duration_ms, 3),
            "status": self.status,
            "attributes": dict(self.attributes),
            "events": list(self.events),
        }


class SpanContext:
    """The object `with tracer.span(...) as sp` yields. Call `sp.set(...)` inside the block."""

    def __init__(self, tracer: Tracer, span: Span, token):
        self._tracer, self.span, self._token = tracer, span, token

    def set(self, **attrs) -> None:
        self.span.set(**attrs)

    def event(self, name: str, **attrs) -> None:
        self.span.event(name, **attrs)

    def error(self, error_type: str, message: str | None = None) -> None:
        self.span.status = STATUS_ERROR
        self.span.set(**{"error.type": error_type})
        if message:
            self.span.event("exception", **{"exception.message": message, "exception.type": error_type})

    def __enter__(self) -> SpanContext:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None and self.span.status != STATUS_ERROR:
            self.error(getattr(exc_type, "__name__", "error"), str(exc)[:300] if exc else None)
        self.span.end()
        _current.reset(self._token)


class Tracer:
    def __init__(self, service_name: str = "d1-agent"):
        self.service_name = service_name
        self.spans: list[Span] = []

    def span(self, name: str, *, kind: str = KIND_INTERNAL, **attrs) -> SpanContext:
        parent = _current.get()
        sp = Span(
            name=name,
            trace_id=parent.trace_id if parent else _hex(16),
            span_id=_hex(8),
            parent_span_id=parent.span_id if parent else None,
            kind=kind,
        )
        sp.set(**attrs)
        self.spans.append(sp)
        return SpanContext(self, sp, _current.set(sp))

    def traces(self) -> list[dict]:
        """Group ended spans by trace_id, root first, then start time."""
        by: dict[str, list[Span]] = {}
        for s in self.spans:
            by.setdefault(s.trace_id, []).append(s)
        out = []
        for tid, spans in by.items():
            spans = sorted(spans, key=lambda s: (s.parent_span_id is not None, s.start_ns))
            out.append({"trace_id": tid, "spans": [s.as_dict() for s in spans]})
        return out

    def export_json(self, path) -> None:
        path = __import__("pathlib").Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.traces(), indent=1) + "\n", encoding="utf-8")

    def export_otlp(self) -> dict:
        """OTLP/HTTP JSON body: {"resourceSpans": [...]}."""
        otlp_spans = [_to_otlp(s) for s in self.spans if s.end_ns is not None]
        return {
            "resourceSpans": [{
                "resource": {"attributes": [
                    {"key": "service.name", "value": {"stringValue": self.service_name}},
                ]},
                "scopeSpans": [{
                    "scope": {"name": "fde-labs.d1", "version": "1"},
                    "spans": otlp_spans,
                }],
            }]
        }

    def clear(self) -> None:
        self.spans.clear()


def _to_otlp(s: Span) -> dict:
    d = {
        "traceId": s.trace_id,
        "spanId": s.span_id,
        "name": s.name,
        "kind": OTLP_KIND.get(s.kind, 1),
        "startTimeUnixNano": str(s.start_ns),
        "endTimeUnixNano": str(s.end_ns or s.start_ns),
        "attributes": [_otlp_attr(k, v) for k, v in s.attributes.items()],
        "status": {"code": OTLP_STATUS.get(s.status, 0)},
    }
    if s.parent_span_id:
        d["parentSpanId"] = s.parent_span_id
    if s.events:
        d["events"] = [{
            "timeUnixNano": str(e["time_ns"]),
            "name": e["name"],
            "attributes": [_otlp_attr(k, v) for k, v in e.get("attributes", {}).items()],
        } for e in s.events]
    return d


def _otlp_attr(key: str, value) -> dict:
    if isinstance(value, bool):
        v = {"boolValue": value}
    elif isinstance(value, int) and not isinstance(value, bool):
        v = {"intValue": str(value)}
    elif isinstance(value, float):
        v = {"doubleValue": value}
    elif isinstance(value, (list, dict)):
        v = {"stringValue": json.dumps(value)}
    else:
        v = {"stringValue": str(value)}
    return {"key": key, "value": v}


def load_traces(path) -> list[dict]:
    raw = json.loads(__import__("pathlib").Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "traces" in raw:
        return raw["traces"]
    return raw
