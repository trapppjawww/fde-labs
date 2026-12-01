#!/usr/bin/env python3
"""Run the local demo, L.10 probes, or the canary/rollback drill ($0, no account).

  python run.py --target solution              # start the demo on 127.0.0.1 (Ctrl+C to stop)
  python run.py --target solution --drill holdout
  python run.py --l10
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from drill import l10_probes, run_drill  # noqa: E402
from labkit.target import target_name  # noqa: E402
from server import start_demo  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=("starter", "solution"), default=None)
    ap.add_argument("--drill", choices=("dev", "holdout"), default=None)
    ap.add_argument("--l10", action="store_true", help="L.10 probes: URL, no client keys, rate limit")
    ap.add_argument("--port", type=int, default=0)
    a = ap.parse_args()
    target = a.target or target_name()
    demo, url = start_demo(target)
    # port=0 already; Demo.start uses port 0
    print(f"demo on {url}  ({target})  bind=127.0.0.1")
    try:
        if a.l10 or a.drill:
            (LAB / "runs").mkdir(exist_ok=True)
        if a.l10:
            rec = l10_probes(url, demo.page.render(), demo.limiter)
            (LAB / "runs" / "l10.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
            print(json.dumps({k: rec[k] for k in rec if k != "page"}, indent=2))
            if a.drill is None:
                return 0 if rec["ok"] else 1
        if a.drill:
            # a roomier limiter so the drill is about rollback, not 429s
            demo.limiter.limit = 1000
            rec = run_drill(url, demo.release, split=a.drill)
            (LAB / "runs" / f"drill-{target}-{a.drill}.json").write_text(json.dumps({k: rec[k] for k in rec if k != "rows"}, indent=2), encoding="utf-8")
            print(f"drill {a.drill}: {'PASS' if rec['ok'] else 'FAIL'} rolled_back={rec['rolled_back']} after_ok={rec['after_ok']}")
            print("stats", rec["stats"])
            return 0 if rec["ok"] else 1
        print("GET /health  and  POST /v1/ask  (rate limited). Ctrl+C to stop.")
        try:
            while demo._thread and demo._thread.is_alive():
                demo._thread.join(timeout=0.5)
        except KeyboardInterrupt:
            print("\nstopping")
        return 0
    finally:
        demo.stop()


if __name__ == "__main__":
    raise SystemExit(main())
