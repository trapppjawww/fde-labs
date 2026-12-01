"""Step, token and dollar budgets for agent loops (module L.6).

Use one Budget per run. Call ``budget.step()`` before each model call and
``budget.charge(completion)`` after it. Either raises BudgetExceeded when a
limit is crossed, so a looping agent stops in YOUR code, long before a
provider's spend limit (which always lags) has to.

Local and recorded runs cost $0. Pass ``price_as`` (a model id from
pricing.json) to also track what the same tokens would cost on that model.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .errors import LabError
from .pricing import estimate_cost, load_prices


class BudgetExceeded(LabError):
    def __init__(self, reason: str, budget: "Budget"):
        self.reason = reason
        self.budget = budget
        super().__init__(f"Budget stop: {reason} (steps={budget.steps}, tokens={budget.tokens}, usd={budget.usd:.4f})")


@dataclass
class Budget:
    max_steps: int | None = None
    max_tokens: int | None = None
    max_usd: float | None = None
    price_as: str | None = None
    lab_dir: Path | None = None
    steps: int = 0
    tokens: int = 0
    usd: float = 0.0
    history: list = field(default_factory=list, repr=False)

    def step(self) -> None:
        """Call BEFORE each model call. Refuses step N+1 when max_steps is N."""
        if self.max_steps is not None and self.steps >= self.max_steps:
            raise BudgetExceeded(f"step limit {self.max_steps} reached", self)
        self.steps += 1

    def charge(self, completion) -> None:
        """Call AFTER each model call with labkit's Completion (or anything with the same fields)."""
        tin, tout = int(completion.input_tokens), int(completion.output_tokens)
        cost = completion.cost_usd or 0.0
        if self.price_as:
            shadow = estimate_cost(load_prices(self.lab_dir or Path.cwd()), self.price_as, tin, tout)
            cost = shadow if shadow is not None else cost
        self.tokens += tin + tout
        self.usd += cost
        self.history.append({"step": self.steps, "input_tokens": tin, "output_tokens": tout, "usd": round(cost, 6)})
        if self.max_tokens is not None and self.tokens > self.max_tokens:
            raise BudgetExceeded(f"token limit {self.max_tokens} exceeded", self)
        if self.max_usd is not None and self.usd > self.max_usd:
            raise BudgetExceeded(f"dollar limit ${self.max_usd} exceeded", self)
