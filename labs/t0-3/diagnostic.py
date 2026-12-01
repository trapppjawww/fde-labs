#!/usr/bin/env python3
"""t0-3 · Timed baseline diagnostic. Failing items unlock remediation; they never block you.

  python diagnostic.py start     # start the 90-minute clock
  python diagnostic.py grade     # grade starter/client.py by skill, with remediation links
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
import time
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
STATE = LAB / "runs" / "diagnostic.json"
TARGET_MIN = 90

SKILLS = {
    "http": ("HTTP requests and API shapes", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview"),
    "retries": ("Retries, backoff, timeouts", "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/"),
    "schema": ("JSON and JSON Schema validation", "https://json-schema.org/learn/getting-started-step-by-step"),
    "async": ("Python asyncio concurrency", "https://docs.python.org/3/library/asyncio-task.html"),
    "security": ("Handling secrets in code", "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html"),
}


def grade(target: str = "starter") -> dict:
    os.environ["LAB_TARGET"] = target
    suite = unittest.defaultTestLoader.discover(str(LAB / "tests"), pattern="test_client.py", top_level_dir=str(LAB / "tests"))
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    failed = {t.id().split(".")[-1] for t, _ in res.failures + res.errors}
    names = re.findall(r"def (test_\w+)", (LAB / "tests" / "test_client.py").read_text())
    if not res.testsRun or any(".client" in f or "test_client" == f for f in failed) or res.testsRun < len(names):
        failed = set(names)  # module failed to import: nothing passes
    by_skill: dict[str, list[bool]] = {}
    for n in names:
        skill = n.split("_")[1]
        by_skill.setdefault(skill, []).append(n not in failed)
    return {k: {"passed": sum(v), "total": len(v)} for k, v in by_skill.items()}


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "start":
        STATE.parent.mkdir(exist_ok=True)
        STATE.write_text(json.dumps({"started": time.time()}))
        print(f"Clock started. Target: {TARGET_MIN} minutes. Edit starter/client.py, then: python diagnostic.py grade")
        return 0
    if cmd != "grade":
        print(__doc__)
        return 0
    result = grade()
    state = json.loads(STATE.read_text()) if STATE.is_file() else {}
    minutes = round((time.time() - state["started"]) / 60) if "started" in state else None
    print("Baseline diagnostic: REST client with retries\n")
    gaps = []
    for skill, (label, link) in SKILLS.items():
        r = result.get(skill, {"passed": 0, "total": 0})
        ok = r["total"] and r["passed"] == r["total"]
        print(f"  [{'PASS' if ok else 'GAP '}] {label:<34} {r['passed']}/{r['total']}")
        if not ok:
            gaps.append((label, link))
    if minutes is not None:
        print(f"\n  time: {minutes} min (target {TARGET_MIN})")
    if gaps:
        print("\nRemediation (study, then retry; nothing is blocked):")
        for label, link in gaps:
            print(f"  - {label}: {link}")
    else:
        print("\nNo gaps found in this lab. Do the site's quiz for TypeScript async, SQL, git and Docker.")
    state.update({"graded": time.time(), "result": result, "minutes": minutes})
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
