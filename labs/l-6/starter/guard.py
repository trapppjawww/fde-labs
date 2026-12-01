"""A budget guard for agent loops: step limit + dollar limit with a pre-flight worst-case check.

Call before_call() BEFORE every model call and after_call() AFTER it.
tests/test_guard.py is the contract. Run: python check.py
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
        # TODO: USD for this many tokens at the per-million-token prices above.
        return 0.0

    def before_call(self, input_tokens: int, max_output_tokens: int) -> None:
        # TODO 1: if max_steps calls have already been made, raise BudgetStop.
        # TODO 2: worst case for this call = cost(input_tokens, max_output_tokens).
        #         If spent_usd + worst case > max_usd, raise BudgetStop BEFORE the call happens.
        # TODO 3: otherwise count the step.
        pass

    def after_call(self, input_tokens: int, output_tokens: int) -> None:
        # TODO: add the call's actual cost to spent_usd.
        pass
