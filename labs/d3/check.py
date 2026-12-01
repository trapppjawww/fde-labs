#!/usr/bin/env python3
"""d3 harness.

  python check.py        # grade YOUR limiter, release manager, queue, page, and the sealed drill
  python check.py --ci   # CI: setup + reference tests + L.10 probes + sealed holdout drill, $0
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from config import client_leaks  # noqa: E402
from drill import l10_probes, run_drill  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import load  # noqa: E402
from server import start_demo  # noqa: E402


def _serve(target: str):
    # Wide limit so L.10 can install its own cap... L.10 uses the live limiter (8/10s).
    # For rate-limit probe we need a tight cap: construct the demo with limit=3.
    limiter = load(LAB, "limiter", target=target).RateLimiter(limit=3, window_s=60.0)
    release = load(LAB, "release", target=target).Release(stable="v1")
    return start_demo(target, limiter=limiter, release=release)


def l10_check(target: str) -> Result:
    demo, url = _serve(target)
    try:
        rec = l10_probes(url, demo.page.render(), demo.limiter, limit=3)
    finally:
        demo.stop()
    ok = rec["ok"]
    detail = (
        f"home={rec['home_status']} health={rec['health_status']} "
        f"leaks={rec['leaks'] or 'none'} rate={rec['rate_codes']}"
    )
    return Result("L.10: local URL, no key in the client, rate limit demonstrated", bool(ok), detail)


def page_check(target: str) -> Result:
    html = load(LAB, "page", target=target).render()
    leaks = client_leaks(html)
    return Result("demo page does not embed a key", not leaks, ", ".join(leaks) or "clean")


def drill_check(target: str, split: str) -> Result:
    limiter = load(LAB, "limiter", target=target).RateLimiter(limit=1000, window_s=60.0)
    release = load(LAB, "release", target=target).Release(stable="v1")
    demo, url = start_demo(target, limiter=limiter, release=release)
    try:
        rec = run_drill(url, demo.release, split=split)
    finally:
        demo.stop()
    name = f"{split} canary drill: automatic rollback to stable"
    detail = (
        f"rolled_back={rec['rolled_back']} canary_clear={rec['canary_clear']} "
        f"after_ok={rec['after_ok']} stats={rec['stats']}"
    )
    return Result(name, bool(rec["ok"]), detail)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else "starter"
    print("d3 harness" + (" (CI mode)" if a.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="limiter, release, queue, page and drill tests"),
        page_check(target),
        l10_check(target),
        drill_check(target, "dev"),
        drill_check(target, "holdout"),
    ]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
