"""Per-request step and dollar budget. Trip before the (N+1)th model call."""


class BudgetAlarm(Exception):
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


class RequestBudget:
    def __init__(self, max_steps: int = 4, max_usd: float | None = None):
        self.max_steps = max_steps
        self.max_usd = max_usd
        self.steps = 0
        self.usd = 0.0

    def before_call(self) -> None:
        if self.steps >= self.max_steps:
            raise BudgetAlarm(f"step limit {self.max_steps} reached")
        self.steps += 1

    def after_call(self, cost_usd: float, tokens: int = 0) -> None:
        self.usd += float(cost_usd or 0)
        if self.max_usd is not None and self.usd > self.max_usd:
            raise BudgetAlarm(f"dollar limit ${self.max_usd} exceeded")

    def tripped(self) -> str | None:
        return None
