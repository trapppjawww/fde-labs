#!/usr/bin/env python3
"""Optional recorded agent over the stable v1 prompt (the service itself is deterministic).

  python agent.py --target solution
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \\
      python agent.py --target solution
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from config import load_version  # noqa: E402
from labkit import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MAX_TOKENS = 120
TASKS = [
    {"id": "hours", "question": "Are you open Friday, and what are the store hours?", "expect": ["10:00"]},
    {"id": "returns", "question": "How long do I have to return a lamp?", "expect": ["30"]},
]


def run_task(task: dict, *, settings=None, fixture_set: str | None = None) -> dict:
    version = load_version("v1")
    system = version["prompt"] + "\nFacts:\n- hours: " + version["facts"]["hours"] + "\n- returns: " + version["facts"]["returns"]
    c = complete(
        [{"role": "user", "content": task["question"]}],
        system=system,
        max_tokens=MAX_TOKENS,
        temperature=0.0,
        settings=settings,
        lab_dir=LAB,
        fixture_set=fixture_set or DEFAULT_FIXTURE_SET,
    )
    text = c.text or ""
    ok = all(x.lower() in text.lower() for x in task["expect"])
    return {"id": task["id"], "final": text, "ok": ok, "expect": task["expect"]}


def run_all(*, settings=None, fixture_set: str | None = None) -> list[dict]:
    return [run_task(t, settings=settings, fixture_set=fixture_set) for t in TASKS]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    rows = run_all(settings=load_settings())
    for r in rows:
        print(("OK" if r["ok"] else "FAIL"), r["id"], (r["final"] or "")[:160].replace("\n", " ") if a.show or not r["ok"] else "")
    print(f"{sum(r['ok'] for r in rows)}/{len(rows)} recorded demo answers")
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "agent.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return 0 if all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
