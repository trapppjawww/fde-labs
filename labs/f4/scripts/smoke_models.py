#!/usr/bin/env python3
"""OPTIONAL live smoke test: one tiny call per model per route in reasoning.json.

This spends real (small) money on every provider you have a key for, so it is opt-in:
  python scripts/smoke_models.py --dry-run           # prints what it would send; no network, $0
  python scripts/smoke_models.py --live --yes-spend  # one call per model/route you hold a key for
  python scripts/smoke_models.py --live --yes-spend --only anthropic

It refuses to run in CI and is not part of the tests. Each call asks for a one-word reply with
max_tokens=256 (reasoning counts toward it), prints the effort sent, the input / output /
reasoning tokens it measured and the cost from pricing.json, and appends to runs/smoke.jsonl.
Use those measured numbers, not guesses, when you estimate what a lab will cost.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from labkit import LabError, complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.reasoning import load_map, plan  # noqa: E402
from labkit.runlog import log_run  # noqa: E402

# route -> (LAB_PROVIDER, LAB_API)
ROUTES = {
    "openai-chat": ("openai", "chat"),
    "openai-responses": ("openai", "responses"),
    "anthropic": ("anthropic", ""),
    "gemini-native": ("gemini", "native"),
    "gemini-openai": ("gemini", "openai"),
    "openrouter": ("openrouter", ""),
}
PROMPT = [{"role": "user", "content": "Reply with the single word OK."}]
MAX_TOKENS = 256


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="show the plan; send nothing")
    mode.add_argument("--live", action="store_true", help="make real, billed calls (needs --yes-spend)")
    ap.add_argument("--yes-spend", action="store_true", help="confirm you accept a few cents of spend")
    ap.add_argument("--only", help="limit to one route, e.g. anthropic or gemini-native")
    args = ap.parse_args(argv)

    if args.live and (os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS")):
        print("Refusing: the live smoke test never runs in CI.", file=sys.stderr)
        return 2
    if args.live and not args.yes_spend:
        print("Refusing: --live makes billed calls. Add --yes-spend to confirm.", file=sys.stderr)
        return 2

    rmap = load_map(LAB)
    failures = 0
    for route, entries in rmap["routes"].items():
        if args.only and route != args.only:
            continue
        provider, api = ROUTES[route]
        env = dict(os.environ, LAB_PROVIDER=provider, LAB_API=api, LAB_RECORD="0")
        env.pop("LAB_REASONING_EFFORT", None)  # smoke-test the map's own choices
        for model in entries.get("models", {}):
            s = load_settings(LAB, env={**env, "LAB_MODEL": model})
            p = plan(route, model, "", LAB, rmap)
            label = f"{route:17} {model:30} effort={p['effort']}"
            if args.dry_run:
                print(f"{label}  fields={json.dumps(p['fields'])}  temperature={'kept' if p['sampling'] else 'dropped'}")
                continue
            if not s.has_key:
                print(f"{label}  skipped (no {s.key_env})")
                continue
            try:
                c = complete(PROMPT, max_tokens=MAX_TOKENS, settings=s, lab_dir=LAB)
            except LabError as e:
                failures += 1
                print(f"{label}  FAILED: {str(e).splitlines()[0]}")
                log_run(LAB, {"smoke": True, "ok": False, "route": route, "provider": provider, "model": model})
                continue
            cost = "?" if c.cost_usd is None else f"${c.cost_usd:.6f}"
            print(f"{label}  in={c.input_tokens} out={c.output_tokens} reasoning={c.reasoning_tokens} "
                  f"cost={cost} text={c.text.strip()[:20]!r}")
            log_run(LAB, {"smoke": True, "ok": True, **c.summary()})
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
