#!/usr/bin/env python3
"""lab-0 harness: checks every L-min outcome it can verify locally.

  python check.py        # learner mode: setup + drill + record + first run
  python check.py --ci   # automatable checks only (what GitHub Actions runs)

Exit code 0 = all required checks pass.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import LabError, complete  # noqa: E402
from labkit.checks import (  # noqa: E402
    Result,
    check_env_example,
    check_env_not_tracked,
    check_gitignore,
    check_hook_installed,
    check_precommit_config,
    print_results,
)
from labkit.config import Settings  # noqa: E402
from labkit.runlog import read_runs  # noqa: E402

import run as lab_run  # noqa: E402


def check_recorded_run() -> Result:
    s = Settings(provider="recorded", lab_dir=LAB)
    try:
        c = complete(
            [{"role": "user", "content": lab_run.DEFAULT_PROMPT}],
            system=lab_run.SYSTEM,
            max_tokens=lab_run.MAX_TOKENS,
            settings=s,
            lab_dir=LAB,
        )
    except LabError as e:
        return Result("lab-0 runs in recorded mode (no key)", False, str(e).splitlines()[0])
    ok = bool(c.text.strip()) and c.cost_usd == 0.0 and c.input_tokens > 0
    return Result("lab-0 runs in recorded mode (no key)", ok, f"{c.output_tokens} output tokens from {c.fixture}, $0")


def check_drill() -> Result:
    path = LAB / "runs" / "drill.json"
    if not path.is_file():
        return Result("L.2 leak drill logged", False, "run `python drill.py plant`, try to commit, then `python drill.py finish`")
    rec = json.loads(path.read_text())
    if rec.get("scanner_caught") is False:
        return Result("L.2 leak drill logged", False, "the secret scan did not catch the fake key")
    missing = [k for k, v in (rec.get("runbook") or {}).items() if not v]
    if missing:
        return Result("L.2 leak drill logged", False, f"runbook steps not done: {', '.join(missing)}")
    t = rec.get("seconds_from_plant_to_finish")
    return Result("L.2 leak drill logged", True, f"completed {rec.get('completed_at')}" + (f" in {t}s" if t else ""))


def _boxes(text: str, heading: str) -> list[tuple[bool, str]]:
    m = re.search(rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return []
    return [(c.lower() == "x", label.strip()) for c, label in re.findall(r"^- \[( |x|X)\] (.+)$", m.group(1), re.M)]


def check_setup_record() -> list[Result]:
    path = LAB / "SETUP_RECORD.md"
    if not path.is_file():
        return [Result("L.1/L.3 setup record", False, "SETUP_RECORD.md missing")]
    text = path.read_text(encoding="utf-8")
    out = []
    date_ok = re.search(r"^Recorded on: \d{4}-\d{2}-\d{2}", text, re.M) is not None
    prot = _boxes(text, "L.1")
    on = [label.split(" (")[0] for ticked, label in prot if ticked]
    out.append(Result(
        "L.1 protections recorded",
        date_ok,
        (f"{len(on)} of {len(prot)} on" if date_ok else "fill in 'Recorded on: YYYY-MM-DD' and tick what is on"),
    ))
    route = _boxes(text, "L.3")
    main_routes = route[:4]
    ticked = [label for t, label in main_routes if t]
    if len(ticked) != 1:
        out.append(Result("L.3 route chosen", False, "tick exactly one route in SETUP_RECORD.md"))
    elif ticked[0].startswith("Paid key"):
        confirms = route[4:]
        ok = len(confirms) >= 3 and all(t for t, _ in confirms[:3])
        out.append(Result("L.3 route chosen", ok, "paid key: scoped + expiry + spend cap confirmed" if ok
                          else "paid key: confirm project scope, expiry AND spend cap"))
    else:
        out.append(Result("L.3 route chosen", True, ticked[0]))
    return out


def check_first_run() -> Result:
    runs = [r for r in read_runs(LAB) if r.get("ok") and r.get("lab") == "lab-0"]
    if not runs:
        return Result("L.4 first run logged", False, "run `python run.py` (recorded is fine) to log a run")
    live = [r for r in runs if r.get("mode") == "live"]
    last = (live or runs)[-1]
    cost = last.get("cost_usd")
    cost_s = "unknown" if cost is None else f"${cost:.6f}"
    return Result("L.4 first run logged", True,
                  f"{len(runs)} run(s); latest {last.get('mode')} on {last.get('model')}: "
                  f"{last.get('input_tokens')}+{last.get('output_tokens')} tokens, {cost_s}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true", help="automatable checks only")
    args = ap.parse_args(argv)

    print("lab-0 harness" + (" (CI mode)" if args.ci else ""))
    results = [
        check_gitignore(LAB),
        check_env_example(LAB),
        check_env_not_tracked(LAB),
        check_precommit_config(LAB),
        check_recorded_run(),
    ]
    if not args.ci:
        results.append(check_hook_installed(LAB))
        results += [check_drill(), *check_setup_record(), check_first_run()]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
