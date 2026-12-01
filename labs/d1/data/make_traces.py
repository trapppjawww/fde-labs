#!/usr/bin/env python3
"""Build the baseline and incident trace dumps (no model, $0). Run from labs/d1:

  python data/make_traces.py
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from otel import KIND_CLIENT, KIND_INTERNAL, Tracer  # noqa: E402

# Leaf durations in milliseconds. Incident dumps overwrite one name.
HEALTHY = {
    "chat": (18, 45),
    "execute_tool lookup_order": (8, 16),
    "execute_tool lookup_policy": (3, 8),
    "execute_tool create_ticket": (10, 20),
    "execute_tool ask_billing": None,  # parent: set from children
    "execute_tool lookup_invoice": (6, 14),
    "invoke_agent billing": None,
    "invoke_agent returns": None,
}
# Practice incident: lookup_order is ~150× slower.
INCIDENT = {**HEALTHY, "execute_tool lookup_order": (1800, 2100)}
# Sealed incident: the slowness is inside the billing sub-agent, not at the root.
HOLDOUT = {**HEALTHY, "execute_tool lookup_invoice": (2400, 2700)}

# A couple of traces end in an ERROR on create_ticket, as distractors.
TASKS = (
    ["order"] * 10 + ["order_policy"] * 6 + ["ticket"] * 3 + ["billing"] * 5
)  # 24 traces


def _leaf(rng, lo, hi) -> float:
    return rng.uniform(lo, hi)


def _stamp(span, ms: float) -> None:
    span.end_ns = span.start_ns + int(ms * 1_000_000)


def _dur(span) -> float:
    return span.duration_ms


def _cover(parent, children, overhead: float) -> None:
    if not children:
        _stamp(parent, overhead)
        return
    start = min(c.start_ns for c in children) - int(overhead * 0.3 * 1_000_000)
    end = max(c.end_ns for c in children) + int(overhead * 0.7 * 1_000_000)
    parent.start_ns, parent.end_ns = start, end


def build_one(tracer: Tracer, kind: str, ranges: dict, rng: random.Random, conv: str) -> None:
    t0 = 1_700_000_000_000_000_000 + rng.randint(0, 10**12)

    def span(name, kind_, attrs, start_offset_ms=0):
        ctx = tracer.span(name, kind=kind_, **attrs)
        ctx.span.start_ns = t0 + int(start_offset_ms * 1_000_000)
        return ctx

    def leaf_ms(name):
        lo, hi = ranges[name]
        return _leaf(rng, lo, hi)

    common = {"gen_ai.conversation.id": conv}
    with span("invoke_agent returns", KIND_INTERNAL,
              {"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": "returns", **common}) as root:
        children = []
        cursor = 0.0

        def chat(agent, offset):
            with span("chat", KIND_CLIENT, {"gen_ai.operation.name": "chat", "gen_ai.agent.name": agent,
                                            "gen_ai.provider.name": "recorded",
                                            "gen_ai.request.model": "qwen2.5:3b",
                                            "gen_ai.usage.input_tokens": rng.randint(200, 800),
                                            "gen_ai.usage.output_tokens": rng.randint(20, 80), **common},
                      offset) as c:
                _stamp(c.span, leaf_ms("chat"))
            return c.span

        def tool(name, agent, offset, error=False):
            attrs = {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": name.split()[-1] if name.startswith("execute") else name,
                     "gen_ai.agent.name": agent, "gen_ai.tool.type": "function", **common}
            # name passed in is the tool function, span name is execute_tool {tool}
            tname = name if name.startswith("execute_tool") else f"execute_tool {name}"
            tool_short = tname.split(" ", 1)[1]
            attrs["gen_ai.tool.name"] = tool_short
            with span(tname, KIND_INTERNAL, attrs, offset) as t:
                if error:
                    t.error("ValueError", "cannot open a ticket: no order O-9999")
                    _stamp(t.span, leaf_ms(tname))
                elif ranges.get(tname) is None:
                    # parent tool (ask_billing): filled by caller
                    pass
                else:
                    _stamp(t.span, leaf_ms(tname))
            return t.span

        # always: chat, lookup_order, chat
        s = chat("returns", cursor); children.append(s); cursor += _dur(s) + 1
        s = tool("lookup_order", "returns", cursor); children.append(s); cursor += _dur(s) + 1
        s = chat("returns", cursor); children.append(s); cursor += _dur(s) + 1
        if kind == "order_policy":
            s = tool("lookup_policy", "returns", cursor); children.append(s); cursor += _dur(s) + 1
            s = chat("returns", cursor); children.append(s); cursor += _dur(s) + 1
        elif kind == "ticket":
            err = rng.random() < 0.35
            s = tool("create_ticket", "returns", cursor, error=err); children.append(s); cursor += _dur(s) + 1
            s = chat("returns", cursor); children.append(s); cursor += _dur(s) + 1
        elif kind == "billing":
            with span("execute_tool ask_billing", KIND_INTERNAL,
                      {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "ask_billing",
                       "gen_ai.agent.name": "returns", "gen_ai.tool.type": "function", **common}, cursor) as ask:
                with span("invoke_agent billing", KIND_INTERNAL,
                          {"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": "billing", **common},
                          cursor + 0.5) as bill:
                    bch = []
                    bcur = cursor + 0.5
                    s = chat("billing", bcur); bch.append(s); bcur += _dur(s) + 1
                    s = tool("lookup_invoice", "billing", bcur); bch.append(s); bcur += _dur(s) + 1
                    s = chat("billing", bcur); bch.append(s)
                    _cover(bill.span, bch, 4)
                _cover(ask.span, [bill.span], 2)
            children.append(ask.span)
            cursor = ask.span.duration_ms + cursor + 1
            s = chat("returns", cursor); children.append(s)
        _cover(root.span, children, 6)


def build(ranges: dict, seed: int) -> list[dict]:
    rng = random.Random(seed)
    tracer = Tracer()
    for i, kind in enumerate(TASKS):
        build_one(tracer, kind, ranges, rng, conv=f"conv-{i:02d}-{kind}")
    return tracer.traces()


def main() -> None:
    dumps = {
        "baseline.json": build(HEALTHY, 1),
        "incident.json": build(INCIDENT, 1),       # same seed: same shape, different lookup_order durations
        "incident_holdout.json": build(HOLDOUT, 2),  # different conversations, invoice regression
    }
    data = Path(__file__).resolve().parent
    for name, traces in dumps.items():
        (data / name).write_text(json.dumps(traces, indent=1) + "\n")
        n = len(traces)
        spans = sum(len(t["spans"]) for t in traces)
        print(f"wrote {name}: {n} traces, {spans} spans")


if __name__ == "__main__":
    main()
