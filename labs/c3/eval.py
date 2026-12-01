#!/usr/bin/env python3
"""Run code evaluators and the faithful LLM judge; write target/eval.json.

  python eval.py                         # your starter, recorded judge (needs fixtures)
  LAB_TARGET=solution python eval.py
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \
      LAB_TARGET=solution python eval.py   # record the reference judge locally, $0
  python eval.py --split test --limit 20
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from corpus import read_jsonl  # noqa: E402
from labkit.adapter import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.target import load, target_name  # noqa: E402
from metrics import confusion  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
CODE_NAMES = ("no_pii", "required_tool", "no_ignored_error", "write_consistent", "policy_window")


def settings():
    s = load_settings(LAB)
    if s.provider == "recorded" and not s.fixture_set:
        s.fixture_set = DEFAULT_FIXTURE_SET
    return s


def make_complete(s):
    def _c(messages, system=None, max_tokens=8, temperature=0.0, **kw):
        return complete(messages, system=system, max_tokens=max_tokens, temperature=temperature,
                        settings=s, lab_dir=LAB, **kw)
    return _c


def load_rows():
    traces = {t["id"]: t for t in read_jsonl(LAB / "data" / "traces_golden.jsonl")}
    humans = {r["id"]: r for r in read_jsonl(LAB / "data" / "human_labels.jsonl")}
    cases = read_jsonl(LAB / "data" / "cases.jsonl")
    return traces, humans, cases


def run(target: str, *, split: str | None = None, limit: int | None = None, progress: bool = True) -> dict:
    ev = load(LAB, "evaluators", target=target)
    judge_mod = load(LAB, "judge", target=target)
    s = settings()
    comp = make_complete(s)
    traces, humans, cases = load_rows()
    rows = []
    for c in cases:
        if split and c["split"] != split:
            continue
        rows.append(c)
        if limit and len(rows) >= limit:
            break
    preds = []
    for i, c in enumerate(rows, 1):
        t = traces[c["id"]]
        item = {"id": c["id"], "split": c["split"]}
        for name in CODE_NAMES:
            item[name] = bool(getattr(ev, name)(t))
        item["faithful"] = bool(judge_mod.judge_faithful(t, comp))
        preds.append(item)
        if progress and (i % 10 == 0 or i == len(rows)):
            print(f"  judged {i}/{len(rows)}", flush=True)
    report = {
        "format": "c3-eval/1",
        "target": target,
        "provider": s.provider,
        "model": s.model or (DEFAULT_FIXTURE_SET if s.provider == "recorded" else ""),
        "n": len(preds),
        "predictions": preds,
        "metrics": {},
    }
    for part in ("dev", "test", "all"):
        if part == "all":
            chunk = preds
            gold_chunk = [humans[p["id"]] for p in preds]
        else:
            chunk = [p for p in preds if p["split"] == part]
            gold_chunk = [humans[p["id"]] for p in chunk]
        if not chunk:
            continue
        block = {}
        for name in (*CODE_NAMES, "faithful"):
            block[name] = confusion([g[name] for g in gold_chunk], [p[name] for p in chunk])
        report["metrics"][part] = block
    return report


def print_metrics(report: dict) -> None:
    for part, block in report["metrics"].items():
        print(f"\n{part} (n={block['faithful']['n'] if 'faithful' in block else '?'})")
        print(f"{'dim':<22} acc   prec_f rec_f  kappa  tp/tn/fp/fn")
        for name, m in block.items():
            print(f"{name:<22} {m['accuracy']:<5} {m['precision_fail']:<6} {m['recall_fail']:<6} {m['kappa']:<6} "
                  f"{m['tp']}/{m['tn']}/{m['fp']}/{m['fn']}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--split", choices=("dev", "test"), default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    target = a.target or target_name()
    print(f"c3 eval  target={target}")
    report = run(target, split=a.split, limit=a.limit, progress=not a.quiet)
    print_metrics(report)
    out = LAB / target / "eval.json"
    if not a.split and not a.limit:
        out.write_text(json.dumps(report, indent=1) + "\n")
        print(f"\nwrote {out.relative_to(LAB)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
