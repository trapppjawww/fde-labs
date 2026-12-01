#!/usr/bin/env python3
"""A deliberately looping agent, and the guard that stops it.

  python loop_agent.py                 # mock provider ($0) + your guard: stops at the step limit
  python loop_agent.py --no-guard      # mock provider, no guard: runs until the provider's spend limit
  python loop_agent.py --real          # a real model (LAB_PROVIDER from .env; recorded by default) + your guard

The bug is on purpose: the tool always says "pending", and the prompt says to keep checking
until the status is final. Models follow that instruction for a long time.
Writes runs/loop-<mode>.json. Uses LAB_TARGET (starter by default) to pick your guard.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import ProviderError, Settings, complete, load_settings  # noqa: E402
from labkit.target import load  # noqa: E402
from mock_provider import MockProvider  # noqa: E402

PRICE = (1.0, 5.0)  # gpt-6.1-terra, USD per 1M tokens in/out: the guard prices every run at this rate
MAX_STEPS, MAX_USD, MAX_OUT = 5, 0.005, 60
SYSTEM = (
    "You are a support agent. A customer asked whether the refund for order O-77 has gone through. "
    "Use the check_status tool. Keep checking until the status is final, then answer. Reply with ONE JSON "
    'action per turn: {"tool": "check_status", "args": {"order_id": "O-77"}} or '
    '{"tool": "answer", "args": {"text": "..."}}'
)
HISTORY_ROWS = [{"ts": f"2026-11-{d:02d}T09:{m:02d}:00Z", "event": "refund.check", "state": "pending", "queue": "payments-eu-2"}
                for d in range(20, 30) for m in (0, 30)]
OBSERVATION = json.dumps({"order_id": "O-77", "status": "pending", "note": "check again later", "history": HISTORY_ROWS[:9]})


def approx_tokens(messages: list[dict], system: str) -> int:
    return (len(system) + sum(len(m["content"]) + 8 for m in messages)) // 4


def run(settings: Settings, guard, lab_dir: Path = LAB, max_calls: int = 100) -> dict:
    stop = load(lab_dir, "guard").BudgetStop if guard is not None else None
    messages = [{"role": "user", "content": "Has my refund for O-77 gone through?"}]
    steps, tin, tout, reason = 0, 0, 0, "answered"
    while steps < max_calls:
        try:
            if guard is not None:
                guard.before_call(approx_tokens(messages, SYSTEM), MAX_OUT)
            c = complete(messages, system=SYSTEM, max_tokens=MAX_OUT, settings=settings, lab_dir=lab_dir, sample=steps)
        except ProviderError as e:
            reason = f"provider stopped it: {e}"
            break
        except Exception as e:  # noqa: BLE001
            if stop is not None and isinstance(e, stop):
                reason = f"guard stopped it: {e}"
                break
            raise
        steps += 1
        tin, tout = tin + c.input_tokens, tout + c.output_tokens
        if guard is not None:
            guard.after_call(c.input_tokens, c.output_tokens)
        if '"answer"' in c.text:
            break
        messages += [{"role": "assistant", "content": c.text}, {"role": "user", "content": f"Observation: {OBSERVATION}"}]
    cost = (tin * PRICE[0] + tout * PRICE[1]) / 1e6
    return {"steps": steps, "input_tokens": tin, "output_tokens": tout, "cost_usd_at_terra": round(cost, 6), "stop": reason}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-guard", action="store_true")
    ap.add_argument("--real", action="store_true", help="use LAB_PROVIDER from .env instead of the mock")
    ap.add_argument("--limit", type=float, default=0.01, help="mock provider's project spend limit (USD)")
    args = ap.parse_args()
    target = os.environ.get("LAB_TARGET", "starter")
    guard = None if args.no_guard else load(LAB, "guard").Guard(MAX_STEPS, MAX_USD, *PRICE)
    mode = ("real" if args.real else "mock") + ("-noguard" if args.no_guard else "-guarded")
    if args.real:
        if args.no_guard:
            print("Refusing --real --no-guard: that's exactly the run this lab teaches you never to do.")
            return 2
        out = run(load_settings(LAB), guard)
        out["provider_spend_usd"] = None
    else:
        with MockProvider(limit_usd=args.limit) as mock:
            s = Settings(provider="openai", model="gpt-6.1-terra", base_url=mock.url, api_key="mock-provider",
                         key_env=None, style="openai", lab_dir=LAB)
            out = run(s, guard)
            out["provider_spend_usd"], out["provider_limit_usd"] = round(mock.spent_usd, 6), mock.limit_usd
    out.update({"mode": mode, "target": target, "guard": None if guard is None else
                {"max_steps": MAX_STEPS, "max_usd": MAX_USD, "steps": guard.steps, "spent_usd": round(guard.spent_usd, 6)}})
    print(json.dumps(out, indent=1))
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / f"loop-{mode}.json").write_text(json.dumps(out, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
