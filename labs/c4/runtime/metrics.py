"""pass@k vs pass^k. Combinations are exact; no sampling error term is added."""

from __future__ import annotations

from math import comb


def pass_at_k(successes: int, n: int, k: int) -> float:
    """P(at least one of k independent draws is a success), from c successes in n trials."""
    if n < 0 or k < 0 or successes < 0 or successes > n:
        raise ValueError("successes, n and k must describe a real trial set")
    if k == 0:
        return 1.0
    if k > n:
        raise ValueError("k cannot exceed n")
    failures = n - successes
    if failures >= k:
        return 1.0 - comb(failures, k) / comb(n, k)
    return 1.0 if successes else 0.0


def pass_hat_k(successes: int, n: int, k: int) -> float:
    """P(all k independent draws are successes), from c successes in n trials."""
    if n < 0 or k < 0 or successes < 0 or successes > n:
        raise ValueError("successes, n and k must describe a real trial set")
    if k == 0:
        return 1.0
    if k > n:
        raise ValueError("k cannot exceed n")
    if successes < k:
        return 0.0
    return comb(successes, k) / comb(n, k)


def task_rates(flags: list[bool], k: int | None = None) -> dict:
    n = len(flags)
    k = n if k is None else k
    c = sum(1 for ok in flags if ok)
    return {
        "n": n,
        "k": k,
        "successes": c,
        "pass1": (c / n) if n else 0.0,
        "pass_at_k": pass_at_k(c, n, k),
        "pass_hat_k": pass_hat_k(c, n, k),
    }


def macro_rates(tasks: list[dict], k: int) -> dict:
    if not tasks:
        return {"pass1": 0.0, "pass_at_k": 0.0, "pass_hat_k": 0.0, "n_tasks": 0, "k": k}
    return {
        "pass1": sum(t["pass1"] for t in tasks) / len(tasks),
        "pass_at_k": sum(t["pass_at_k"] for t in tasks) / len(tasks),
        "pass_hat_k": sum(t["pass_hat_k"] for t in tasks) / len(tasks),
        "n_tasks": len(tasks),
        "k": k,
    }
