"""The 'before' pipeline: always bill gpt-6.1-terra, no cache, serial tools, no budget.

This is the system you are trying to beat by 50% cost with no eval drop.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from models import complete_expensive
from tools import LATENCY_NOTE, Tools


@dataclass
class Turn:
    answer: str
    cost_usd: float
    latency_ms: float
    ttfb_ms: float
    model: str
    cache_hit: bool
    calls: list[dict] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    alarm: str | None = None
    latency_note: str = LATENCY_NOTE

    def as_dict(self) -> dict:
        return asdict(self)


class Baseline:
    def __init__(self, catalog: dict | None = None):
        self.catalog = catalog
        self.name = "baseline"

    def handle(self, question: str) -> Turn:
        tools = Tools(self.catalog)
        t0 = time.perf_counter()
        comp = complete_expensive(question, tools, parallel=False)
        ms = (time.perf_counter() - t0) * 1000
        return Turn(
            answer=comp.answer,
            cost_usd=round(comp.cost_usd, 8),
            latency_ms=round(ms, 3),
            ttfb_ms=round(ms, 3),  # no streaming: first byte arrives with the full answer
            model=comp.model,
            cache_hit=False,
            calls=[c.__dict__ for c in comp.calls],
            tools=comp.tools,
            alarm=None,
        )
