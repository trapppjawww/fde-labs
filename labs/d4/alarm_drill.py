"""A planted runaway loop. Your RequestBudget must stop it before max_steps+1.

  python alarm_drill.py --target solution
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from accounting import CHEAP, approx_tokens, priced  # noqa: E402
from labkit.target import load, target_name  # noqa: E402


def runaway(budget, *, steps: int = 10) -> dict:
    """Pretend a looping agent keeps calling the cheap model."""
    stopped = None
    ran = 0
    usd = 0.0
    prompt = "search everything again " * 20
    answer = "still looking"
    tin, tout = approx_tokens(prompt), approx_tokens(answer)
    unit = priced(CHEAP, tin, tout)
    for _ in range(steps):
        try:
            budget.before_call()
        except Exception as exc:
            stopped = getattr(exc, "reason", str(exc))
            break
        ran += 1
        usd += unit
        try:
            budget.after_call(unit, tin + tout)
        except Exception as exc:
            stopped = getattr(exc, "reason", str(exc))
            break
    return {"ran": ran, "usd": usd, "stopped": stopped, "unit": unit}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--target", default=target_name())
    p.add_argument("--max-steps", type=int, default=4)
    args = p.parse_args(argv)
    mod = load(LAB, "budget_alarm", args.target)
    budget = mod.RequestBudget(max_steps=args.max_steps)
    result = runaway(budget, steps=10)
    print(result)
    # Pass: stopped at or before max_steps, never ran more than max_steps
    ok = result["stopped"] and result["ran"] <= args.max_steps
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
