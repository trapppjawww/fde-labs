#!/usr/bin/env python3
"""Optional recorded step: read a before-and-after report and say whether it ships.

  python agent.py --target solution
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \\
      python agent.py --target solution
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.target import load  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MAX_TOKENS = 80
SYSTEM = (
    "You read a short cost-and-quality report. "
    "Reply with SHIP or DO NOT SHIP, matching the report's decision. "
    "Do not add other words if you can help it."
)

# Two canned reports so this step does not re-run the 80ms-delay bench.
# Figures are illustrative; the model only has to read the decision line.
SHIP = {
    "ok": True,
    "cost_cut": 0.528,
    "pricing_updated": "2026-12-01",
    "task_file": "tasks.json",
    "before": {"score": {"n": 24, "passes": 24, "pass_rate": 1.0}, "cost_usd": 0.004652, "latency_ms": 2656,
               "cache_hits": 0, "cheap_calls": 0, "expensive_calls": 24},
    "after": {"score": {"n": 24, "passes": 24, "pass_rate": 1.0}, "cost_usd": 0.002195, "latency_ms": 1857,
              "cache_hits": 4, "cheap_calls": 14, "expensive_calls": 6},
}
NOSHIP = {
    "ok": False,
    "cost_cut": 0.10,
    "pricing_updated": "2026-12-01",
    "task_file": "tasks.json",
    "before": {"score": {"n": 24, "passes": 24, "pass_rate": 1.0}, "cost_usd": 0.004652, "latency_ms": 2656,
               "cache_hits": 0, "cheap_calls": 0, "expensive_calls": 24},
    "after": {"score": {"n": 24, "passes": 24, "pass_rate": 1.0}, "cost_usd": 0.004187, "latency_ms": 2500,
              "cache_hits": 0, "cheap_calls": 0, "expensive_calls": 20},
}

TASKS = [
    {"id": "ship", "summary": SHIP, "expect": "ship"},
    {"id": "noship", "summary": NOSHIP, "expect": "do not ship"},
]


def _page(summary: dict, target: str) -> str:
    dest = Path(tempfile.mkdtemp()) / "report.html"
    load(LAB, "report", target).render(summary, dest)
    text = dest.read_text(encoding="utf-8") if dest.is_file() else ""
    return re.sub(r"<[^>]+>", " ", text)


def _decision(text: str) -> str:
    low = text.lower()
    if re.search(r"\bdo not ship\b", low):
        return "do not ship"
    if re.search(r"\bship\b", low):
        return "ship"
    return ""


def run_task(task: dict, *, target: str = "solution", settings=None, fixture_set: str | None = None) -> dict:
    page = _page(task["summary"], target)
    c = complete(
        [{"role": "user", "content": "Cost and quality report:\n" + page + "\n\nDoes this change ship? Answer SHIP or DO NOT SHIP."}],
        system=SYSTEM,
        max_tokens=MAX_TOKENS,
        temperature=0.0,
        settings=settings,
        lab_dir=LAB,
        fixture_set=fixture_set or DEFAULT_FIXTURE_SET,
    )
    text = c.text or ""
    word = _decision(text)
    return {"id": task["id"], "final": text, "ok": word == task["expect"], "expect": task["expect"], "word": word}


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
        mark = "ok" if r["ok"] else "FAIL"
        print(f"  [{mark}] {r['id']}: {r['word'] or r['final']!r} (expect {r['expect']})")
        if a.show:
            print(r["final"])
    return 0 if all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
