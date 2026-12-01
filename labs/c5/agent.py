#!/usr/bin/env python3
"""Optional recorded step: read a dashboard and say whether the change ships.

  python agent.py --target solution
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \\
      python agent.py --target solution
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MAX_TOKENS = 80
SYSTEM = (
    "You read a short quality-gate report. "
    "Reply with one word, BLOCKED or PASSED, matching the report's decision. "
    "Do not add other words if you can help it."
)
TASKS = [
    {"id": "regress", "config": "experiments/regress.json", "expect": "blocked"},
    {"id": "improve", "config": "experiments/improve.json", "expect": "passed"},
]


def _dashboard(config: str, target: str) -> str:
    dash = Path(tempfile.mkdtemp()) / "dashboard.html"
    proc = subprocess.run(
        [sys.executable, str(LAB / "run_ci.py"), "--config", config, "--target", target,
         "--dashboard", str(dash)],
        cwd=LAB, capture_output=True, text=True,
    )
    text = dash.read_text(encoding="utf-8") if dash.is_file() else proc.stdout
    # Strip tags so the model sees the prose, not CSS.
    return re.sub(r"<[^>]+>", " ", text)


def run_task(task: dict, *, target: str = "solution", settings=None, fixture_set: str | None = None) -> dict:
    page = _dashboard(task["config"], target)
    c = complete(
        [{"role": "user", "content": "Quality-gate report:\n" + page + "\n\nDoes this change ship? Answer BLOCKED or PASSED."}],
        system=SYSTEM,
        max_tokens=MAX_TOKENS,
        temperature=0.0,
        settings=settings,
        lab_dir=LAB,
        fixture_set=fixture_set or DEFAULT_FIXTURE_SET,
    )
    text = c.text or ""
    word = "blocked" if re.search(r"\bblocked\b", text, re.I) else ("passed" if re.search(r"\bpassed\b", text, re.I) else "")
    ok = word == task["expect"]
    return {"id": task["id"], "final": text, "ok": ok, "expect": task["expect"], "word": word}


def run_all(*, target: str = "solution", settings=None, fixture_set: str | None = None) -> list[dict]:
    return [run_task(t, target=target, settings=settings, fixture_set=fixture_set) for t in TASKS]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="solution")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    if a.target:
        os.environ["LAB_TARGET"] = a.target
    rows = run_all(target=a.target, settings=load_settings())
    for r in rows:
        print(("OK" if r["ok"] else "FAIL"), r["id"], (r["final"] or "")[:200].replace("\n", " ") if a.show or not r["ok"] else "")
    print(f"{sum(r['ok'] for r in rows)}/{len(rows)} recorded dashboard calls")
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "agent.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return 0 if all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
