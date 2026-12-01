#!/usr/bin/env python3
"""t0-2 · A mini eval: run a prompt over labelled tickets and score it.

  python eval.py prompts/v0_brittle.txt                 # dev set (30 cases), recorded mode
  python eval.py starter/prompt_v1.txt --set holdout    # the held-out 10 (don't tune on these!)
  python eval.py --compare prompts/v0_brittle.txt starter/prompt_v1.txt

Recorded mode only has recordings for v0 and the reference v1. To score YOUR prompt, use a
local or live provider, e.g.  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py starter/prompt_v1.txt
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import LabError, complete, describe_settings, load_settings  # noqa: E402

CATEGORIES = {"billing", "technical", "account", "cancellation", "other"}
MAX_TOKENS = 60


def load_cases(name: str) -> list[dict]:
    return [json.loads(line) for line in (LAB / "data" / f"{name}.jsonl").read_text().splitlines() if line.strip()]


def parse(text: str) -> dict | None:
    """Strict output contract: exactly one JSON object with a valid category and a boolean urgent."""
    try:
        obj = json.loads(text.strip())
    except (json.JSONDecodeError, ValueError):
        return None
    if not isinstance(obj, dict) or set(obj) != {"category", "urgent"}:
        return None
    if obj["category"] not in CATEGORIES or not isinstance(obj["urgent"], bool):
        return None
    return obj


def score(cases: list[dict], outputs: list[str]) -> dict:
    n = len(cases)
    rows, fmt, cat, urg, passed = [], 0, 0, 0, 0
    for case, out in zip(cases, outputs):
        p = parse(out)
        ok_fmt = p is not None
        ok_cat = ok_fmt and p["category"] == case["category"]
        ok_urg = ok_fmt and p["urgent"] == case["urgent"]
        fmt += ok_fmt
        cat += ok_cat
        urg += ok_urg
        passed += ok_cat and ok_urg
        rows.append({"id": case["id"], "format": ok_fmt, "category": ok_cat, "urgent": ok_urg, "output": out[:200]})
    pct = lambda k: round(100 * k / n, 1) if n else 0.0  # noqa: E731
    return {"n": n, "format_pct": pct(fmt), "category_pct": pct(cat), "urgent_pct": pct(urg), "pass_pct": pct(passed), "rows": rows}


def run_prompt(prompt_path: Path, set_name: str, settings=None) -> dict:
    s = settings or load_settings(LAB)
    system = prompt_path.read_text(encoding="utf-8").strip()
    cases = load_cases(set_name)
    outputs = []
    for c in cases:
        r = complete([{"role": "user", "content": c["ticket"]}], system=system, max_tokens=MAX_TOKENS,
                     temperature=0.0, settings=s, lab_dir=LAB)
        outputs.append(r.text)
    result = score(cases, outputs)
    result.update({"prompt": str(prompt_path), "set": set_name, "provider": s.provider, "model": s.model or "recorded"})
    return result


def show(r: dict) -> None:
    print(f"{r['prompt']} on {r['set']} ({r['n']} cases): pass {r['pass_pct']}%  | format {r['format_pct']}%  "
          f"category {r['category_pct']}%  urgent {r['urgent_pct']}%")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("--set", default="dev", choices=["dev", "holdout"])
    ap.add_argument("--compare", nargs=2, metavar=("BASELINE", "CANDIDATE"))
    ap.add_argument("--failures", action="store_true", help="print failing cases")
    args = ap.parse_args()
    s = load_settings(LAB)
    print(f"eval  ({describe_settings(s)})")
    prompts = args.compare or ([args.prompt] if args.prompt else [])
    if not prompts:
        ap.error("give a prompt file or --compare A B")
    results = []
    try:
        for p in prompts:
            r = run_prompt(LAB / p if not Path(p).is_absolute() else Path(p), args.set, s)
            results.append(r)
            show(r)
            if args.failures:
                for row in r["rows"]:
                    if not (row["category"] and row["urgent"]):
                        print(f"   x {row['id']}: {row['output']!r}")
            out = LAB / "runs" / f"eval-{Path(p).parent.name}-{Path(p).stem}-{args.set}.json"
            out.parent.mkdir(exist_ok=True)
            out.write_text(json.dumps(r, indent=2) + "\n")
    except LabError as e:
        print(e, file=sys.stderr)
        return 1
    if len(results) == 2:
        print(f"\nlift: {results[1]['pass_pct'] - results[0]['pass_pct']:+.1f} points pass rate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
