"""Your pipeline. The starter is the naive path: always expensive, serial, no cache."""

from __future__ import annotations

import time

from baseline import Turn
from models import complete_expensive
from tools import LATENCY_NOTE, Tools

from .budget_alarm import RequestBudget
from .cache import ResponseCache
from .router import needs_second_look, route


class Pipeline:
    def __init__(self, catalog: dict | None = None):
        self.catalog = catalog
        self.cache = ResponseCache()
        self.name = "engineered"

    def handle(self, question: str) -> Turn:
        tools = Tools(self.catalog)
        budget = RequestBudget()
        _ = (route, needs_second_look, budget, self.cache)  # starter ignores these
        t0 = time.perf_counter()
        comp = complete_expensive(question, tools, parallel=False)
        ms = (time.perf_counter() - t0) * 1000
        return Turn(
            answer=comp.answer,
            cost_usd=round(comp.cost_usd, 8),
            latency_ms=round(ms, 3),
            ttfb_ms=round(ms, 3),
            model=comp.model,
            cache_hit=False,
            calls=[c.__dict__ for c in comp.calls],
            tools=comp.tools,
            alarm=None,
            latency_note=LATENCY_NOTE,
        )
