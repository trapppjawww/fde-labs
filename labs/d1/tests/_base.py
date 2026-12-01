from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402
from otel import Tracer  # noqa: E402

instrument = load(LAB, "instrument")
redact_mod = load(LAB, "redact")
sample_mod = load(LAB, "sample")
diagnose = load(LAB, "diagnose")


def inst(tracer=None, **kw):
    return instrument.Instrument(tracer or Tracer(), **kw)


class Scripted:
    """A drop-in for labkit.complete that returns a pre-written sequence of turns."""

    def __init__(self, turns: list[dict]):
        self.turns, self.i = turns, 0

    def __call__(self, messages, **kw):
        if self.i >= len(self.turns):
            raise AssertionError("complete called more times than the script")
        t = self.turns[self.i]
        self.i += 1
        return SimpleNamespace(
            text=t.get("text", ""), provider=t.get("provider", "recorded"), model=t.get("model", "qwen2.5:3b"),
            input_tokens=t.get("input_tokens", 100), output_tokens=t.get("output_tokens", 20),
            reasoning_tokens=t.get("reasoning_tokens"), reasoning_effort=t.get("reasoning_effort"),
            tool_calls=t.get("tool_calls") or [], stop_reason=t.get("stop_reason", "stop"),
            message={"role": "assistant", "content": t.get("text", ""), "tool_calls": t.get("tool_calls") or []},
        )


def order_script():
    return Scripted([
        {"tool_calls": [{"id": "c1", "name": "lookup_order", "arguments": {"order_id": "O-1001"}}]},
        {"text": "Order O-1001 is delivered. Dana Lee bought a laptop bag for $84 on 2026-11-01."},
    ])


def billing_script():
    return Scripted([
        {"tool_calls": [{"id": "c1", "name": "ask_billing", "arguments": {"question": "Why was I charged twice on INV-44?"}}]},
        # the billing sub-agent consumes the next turns, then the returns agent finishes
        {"tool_calls": [{"id": "c2", "name": "lookup_invoice", "arguments": {"invoice_id": "INV-44"}}]},
        {"text": "Invoice INV-44 has a voided duplicate; Raj owes $120.00."},
        {"text": "Billing says the second charge on INV-44 was voided; you owe $120.00."},
    ])
