"""Wilson score interval and the sample-size rule used by the eval gate."""

from __future__ import annotations

import math


def wilson(passes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a binomial proportion (default z=1.96)."""
    if n <= 0:
        return (0.0, 1.0)
    p = passes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2 * n)) / denom
    margin = z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def pass_rate(passes: int, n: int) -> float:
    return 0.0 if n <= 0 else passes / n


def customers_affected(current_rate: float, baseline_rate: float, n: int) -> float:
    """Expected extra (or fewer) wrong answers per n typical cases vs baseline."""
    return (baseline_rate - current_rate) * n
