#!/usr/bin/env python3
"""Run the pipeline on a dump and write cleaned tables plus a quality report.

  python run.py --target solution
  python run.py --dump data/holdout/dump --dashboard runs/holdout.html --out runs/holdout.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--target", default=target_name())
    p.add_argument("--dump", default=str(LAB / "data" / "practice" / "dump"))
    p.add_argument("--out", default=str(LAB / "runs" / "clean.json"))
    p.add_argument("--dashboard", default=str(LAB / "runs" / "report.html"))
    args = p.parse_args(argv)
    pipe = load(LAB, "pipeline", args.target).Pipeline()
    summary = pipe.run(Path(args.dump), Path(args.out), Path(args.dashboard))
    counts = summary.get("counts") or {}
    holds = summary.get("contract_holds")
    print(
        f"{'CONTRACT HOLDS' if holds else 'CONTRACT VIOLATIONS'}: "
        f"{counts.get('customers')} customers, {counts.get('orders')} orders, "
        f"{counts.get('invoices')} invoices, "
        f"{len(summary.get('contract_violations') or [])} violation(s). "
        f"FICTIONAL DATA; report at {args.dashboard}"
    )
    return 0 if holds else 1


if __name__ == "__main__":
    raise SystemExit(main())
