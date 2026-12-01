"""Per-request step and dollar budget. The starter never trips."""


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
        self.steps += 1

    def after_call(self, cost_usd: float, tokens: int = 0) -> None:
        self.usd += float(cost_usd or 0)

    def tripped(self) -> str | None:
        return None
