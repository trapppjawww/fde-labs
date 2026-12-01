#!/usr/bin/env python3
"""lab-0 / L.4 first run: one model call, logged with model, tokens and cost.

  python run.py                 # uses LAB_PROVIDER from .env (default: recorded, $0)
  python run.py --provider recorded
  python run.py --prompt "..."  # live/local providers only (no recording exists)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import LabError, complete, describe_settings, load_settings  # noqa: E402
from labkit.runlog import log_run, short_hash  # noqa: E402

SYSTEM = "You are a concise assistant for a course on agent engineering."
DEFAULT_PROMPT = "In two sentences, explain what a forward deployed engineer does."
MAX_TOKENS = 200


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", help="override LAB_PROVIDER for this run")
    ap.add_argument("--model", help="override LAB_MODEL for this run")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--no-log", action="store_true", help="do not append to runs/runs.jsonl")
    args = ap.parse_args(argv)

    import os

    if args.provider:
        os.environ["LAB_PROVIDER"] = args.provider
    if args.model:
        os.environ["LAB_MODEL"] = args.model

    try:
        settings = load_settings(LAB)
    except LabError as e:
        print(f"Config problem: {e}", file=sys.stderr)
        return 2
    print(f"lab-0 first run  ({describe_settings(settings)})")

    messages = [{"role": "user", "content": args.prompt}]
    base = {"lab": "lab-0", "provider": settings.provider, "prompt_hash": short_hash(args.prompt)}
    try:
        c = complete(messages, system=SYSTEM, max_tokens=MAX_TOKENS, settings=settings, lab_dir=LAB)
    except LabError as e:
        print(f"\n{e}", file=sys.stderr)
        if not args.no_log:
            log_run(LAB, {**base, "ok": False, "status": getattr(e, "status", None), "model": settings.model})
        return 1

    cost = "unknown (add your model to pricing.json)" if c.cost_usd is None else f"${c.cost_usd:.6f}"
    if c.mode == "recorded":
        cost = "$0 (recorded replay; nothing was sent anywhere)"
    print("\n" + c.text.strip() + "\n")
    print(f"  mode:      {c.mode}" + (f"  (fixture {c.fixture})" if c.fixture else ""))
    print(f"  model:     {c.model}")
    print(f"  tokens:    {c.input_tokens} in / {c.output_tokens} out")
    if c.reasoning_tokens is not None:  # billed as output even though you never see them
        print(f"  reasoning: {c.reasoning_tokens} of those output tokens were hidden reasoning "
              f"(effort={c.reasoning_effort or 'provider default'})")
    print(f"  cost:      {cost}")
    print(f"  latency:   {c.latency_ms} ms")
    if not args.no_log:
        path = log_run(LAB, {**base, "ok": True, **c.summary()})
        print(f"  logged to: {path.relative_to(LAB)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
