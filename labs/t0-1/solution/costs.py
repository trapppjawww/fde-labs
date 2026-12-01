"""t0-1 · Reference cost model (what CI runs). Try the starter first."""

from __future__ import annotations


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, round(len(text) / 4))


def call_cost(price: dict, input_tokens: int, output_tokens: int, cached_input_tokens: int = 0) -> float:
    cached = min(max(cached_input_tokens, 0), input_tokens)
    fresh = input_tokens - cached
    cached_price = price.get("cached_input_per_mtok", price["input_per_mtok"])
    return (
        fresh * price["input_per_mtok"]
        + cached * cached_price
        + output_tokens * price["output_per_mtok"]
    ) / 1_000_000


def monthly_cost(workload: dict, price: dict) -> float:
    n = workload["requests_per_day"] * workload.get("days", 30)
    tin = workload["input_tokens"]
    cached = round(tin * workload.get("cached_fraction", 0.0))
    return n * call_cost(price, tin, workload["output_tokens"], cached)
