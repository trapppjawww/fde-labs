"""Engineered path: exact-match cache, model cascade, parallel tools, a request budget."""

from __future__ import annotations

import time

from baseline import Turn
from models import complete_cheap, complete_expensive
from tools import LATENCY_NOTE, Tools

from .budget_alarm import BudgetAlarm, RequestBudget
from .cache import ResponseCache
from .router import needs_second_look, route


class Pipeline:
    def __init__(self, catalog: dict | None = None):
        self.catalog = catalog
        self.cache = ResponseCache()
        self.name = "engineered"

    def handle(self, question: str) -> Turn:
        t0 = time.perf_counter()
        cached = self.cache.get(question)
        if cached is not None:
            ms = (time.perf_counter() - t0) * 1000
            return Turn(
                answer=cached.answer,
                cost_usd=0.0,
                latency_ms=round(ms, 3),
                ttfb_ms=round(ms, 3),
                model="cache",
                cache_hit=True,
                calls=[],
                tools=[],
                alarm=None,
                latency_note=LATENCY_NOTE,
            )

        tools = Tools(self.catalog)
        budget = RequestBudget(max_steps=4)
        calls: list[dict] = []
        used: list[str] = []
        cost = 0.0
        alarm = None
        answer = ""
        model = "gpt-6-luna"
        try:
            choice = route(question)
            budget.before_call()
            if choice == "expensive":
                comp = complete_expensive(question, tools, parallel=True)
            else:
                comp = complete_cheap(question, tools, parallel=True)
            budget.after_call(comp.cost_usd)
            calls.extend(c.__dict__ for c in comp.calls)
            used.extend(comp.tools)
            cost += comp.cost_usd
            answer, model = comp.answer, comp.model
            if choice != "expensive" and needs_second_look(question, comp.answer):
                budget.before_call()
                ev = complete_expensive(question, tools, parallel=True)
                budget.after_call(ev.cost_usd)
                calls.extend(c.__dict__ for c in ev.calls)
                used.extend(ev.tools)
                cost += ev.cost_usd
                answer, model = ev.answer, ev.model
        except BudgetAlarm as exc:
            alarm = exc.reason
            if not answer:
                answer = f"Stopped: budget alarm ({exc.reason})."

        ms = (time.perf_counter() - t0) * 1000
        turn = Turn(
            answer=answer,
            cost_usd=round(cost, 8),
            latency_ms=round(ms, 3),
            ttfb_ms=round(ms, 3),
            model=model,
            cache_hit=False,
            calls=calls,
            tools=used,
            alarm=alarm,
            latency_note=LATENCY_NOTE,
        )
        if alarm is None:
            self.cache.put(question, turn)
        return turn
