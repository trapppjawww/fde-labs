"""t0-1 · Your cost model. Fill in the three TODOs, then run: python check.py

Prices are USD per million tokens (as on provider pricing pages):
    price = {"input_per_mtok": 0.10, "output_per_mtok": 0.50, "cached_input_per_mtok": 0.01}
"cached_input_per_mtok" is optional; if missing, cached input costs the same as normal input.
"""

from __future__ import annotations


def estimate_tokens(text: str) -> int:
    """Rough token count for English text: about 4 characters per token.

    Return at least 1 for non-empty text and 0 for empty text. Round to the nearest integer.
    """
    raise NotImplementedError("TODO: estimate_tokens")


def call_cost(price: dict, input_tokens: int, output_tokens: int, cached_input_tokens: int = 0) -> float:
    """Cost in USD of one call.

    ``cached_input_tokens`` is the part of ``input_tokens`` served from the prompt cache
    (so it is included in input_tokens, not added to it).
    """
    raise NotImplementedError("TODO: call_cost")


def monthly_cost(workload: dict, price: dict) -> float:
    """Cost in USD of a workload over a month.

    workload = {
        "requests_per_day": 2000,
        "days": 30,
        "input_tokens": 1500,        # per request, including any cached prefix
        "output_tokens": 300,        # per request
        "cached_fraction": 0.6,      # share of input tokens that hit the cache (0..1)
    }
    """
    raise NotImplementedError("TODO: monthly_cost")
