#!/usr/bin/env python3
"""Average tokens and cost per call from YOUR runs (runs/runs.jsonl), reasoning included.

  python scripts/measured_cost.py             # table of measured averages
  python scripts/measured_cost.py --calls 500 # ...and what 500 such calls would cost

Recorded replays are skipped (they cost $0 and say nothing about your model).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from labkit.runlog import measured  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calls", type=int, default=0)
    args = ap.parse_args(argv)
    rows = measured(LAB)
    if not rows:
        print("No live runs logged yet. Run the lab with a live provider (or the smoke test) first.")
        return 0
    print(f"{'provider':11} {'model':30} {'effort':8} {'calls':>5} {'in':>8} {'out':>8} {'reason':>7} {'$/call':>10}")
    for r in rows:
        reason = "-" if r["avg_reasoning_tokens"] is None else f"{r['avg_reasoning_tokens']:.0f}"
        line = (f"{r['provider']:11} {r['model'][:30]:30} {r['effort']:8} {r['calls']:5} {r['avg_input_tokens']:8.0f} "
                f"{r['avg_output_tokens']:8.0f} {reason:>7} {r['avg_usd_per_call']:10.6f}")
        if args.calls:
            line += f"   x{args.calls} = ${r['avg_usd_per_call'] * args.calls:.4f}"
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
