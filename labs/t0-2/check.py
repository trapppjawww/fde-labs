#!/usr/bin/env python3
"""t0-2 harness.

  python check.py        # grade YOUR starter/prompt_v1.txt (needs a holdout run on a local/live provider)
  python check.py --ci   # CI: setup + scorer tests + recorded v0 vs reference, $0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402

PASS_BAR = 70.0  # holdout pass rate your prompt must reach (reference: 80% on qwen2.5:3b)


def check_learner_prompt() -> list[Result]:
    starter = (LAB / "starter" / "prompt_v1.txt").read_text().strip()
    v0 = (LAB / "prompts" / "v0_brittle.txt").read_text().strip()
    out = [Result("prompt rewritten", starter != v0, "starter/prompt_v1.txt differs from v0" if starter != v0 else "still identical to v0")]
    res = {}
    for set_name in ("dev", "holdout"):
        p = LAB / "runs" / f"eval-starter-prompt_v1-{set_name}.json"
        res[set_name] = json.loads(p.read_text()) if p.is_file() else None
    if res["dev"] is None:
        out.append(Result("dev-set eval of your prompt", False,
                          "run: LAB_PROVIDER=ollama LAB_MODEL=<model> python eval.py starter/prompt_v1.txt  (or any provider)"))
    else:
        out.append(Result("dev-set eval of your prompt", True, f"pass {res['dev']['pass_pct']}% on {res['dev']['model']}"))
    h = res["holdout"]
    if h is None:
        out.append(Result(f"holdout pass rate >= {PASS_BAR:.0f}%", False, "when happy with dev, run once: python eval.py starter/prompt_v1.txt --set holdout"))
    else:
        out.append(Result(f"holdout pass rate >= {PASS_BAR:.0f}%", h["pass_pct"] >= PASS_BAR, f"{h['pass_pct']}% on {h['model']} (v0 scores 0%)"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args()
    print("t0-2 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [run_tests(LAB, "solution", name="scorer + recorded reference vs v0")]
    if not args.ci:
        results += check_learner_prompt()
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
