"""A budget guard for agent loops: step limit + dollar limit with a pre-flight worst-case check.

Call before_call() BEFORE every model call and after_call() AFTER it.
"""

from __future__ import annotations


class BudgetStop(Exception):
    """Raised when the next call would break the budget. The loop must stop."""


class Guard:
    def __init__(self, max_steps: int, max_usd: float, input_per_mtok: float, output_per_mtok: float):
        self.max_steps = max_steps
        self.max_usd = max_usd
        self.input_per_mtok = input_per_mtok
        self.output_per_mtok = output_per_mtok
        self.steps = 0
        self.spent_usd = 0.0

    def cost(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self.input_per_mtok + output_tokens * self.output_per_mtok) / 1_000_000

    def before_call(self, input_tokens: int, max_output_tokens: int) -> None:
        if self.steps >= self.max_steps:
            raise BudgetStop(f"step limit: {self.max_steps} steps used")
        worst = self.cost(input_tokens, max_output_tokens)
        if self.spent_usd + worst > self.max_usd:
            raise BudgetStop(
                f"dollar limit: ${self.spent_usd:.5f} spent + up to ${worst:.5f} for this call > ${self.max_usd}"
            )
        self.steps += 1

    def after_call(self, input_tokens: int, output_tokens: int) -> None:
        self.spent_usd += self.cost(input_tokens, output_tokens)
