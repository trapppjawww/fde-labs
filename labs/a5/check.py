#!/usr/bin/env python3
"""a5 harness.

  python eval.py --split holdout && python check.py
  python eval.py --split holdout --agent && python check.py   # also grade the citation agent
  python check.py --ci   # setup + tests + reference retrieve + recorded agent, $0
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
from labkit.target import target_name  # noqa: E402

import eval as ev  # noqa: E402

MIN_RECALL = 0.85
MIN_AGENT = 10  # of 12 holdout questions
K = 5


def retrieve_checks(report: dict) -> list[Result]:
    rec = report["recall@k"]
    leaks = report["leaks"]
    rows = {r["id"]: r for r in report["rows"]}
    out = [
        Result(f"holdout recall@{K}", rec >= MIN_RECALL,
               f"{rec} (need ≥{MIN_RECALL})"),
        Result("zero ACL leaks on holdout retrieve", leaks == 0,
               f"{leaks} questions leaked unauthorized text or docs"),
    ]
    for qid, label in (("h04", "HTML known-issues"), ("h05", "PDF invoice INV-46")):
        r = rows.get(qid) or {}
        ok = (r.get("recall@k") or 0) >= 1.0 and not r.get("leaked")
        out.append(Result(f"parsed and retrieved the {label} doc", ok,
                          f"got {r.get('got_docs')} gold {r.get('gold_docs')}"))
    return out


def agent_check(report: dict | None) -> Result:
    name = "citation agent on held-out questions"
    if not report:
        return Result(name, False, "run: python eval.py --split holdout --agent   (recorded or local Ollama, $0)")
    ok = report["pass"] >= MIN_AGENT and report["leaks"] == 0
    return Result(name, ok, f"{report['pass']}/{report['n']} pass, leaks={report['leaks']} (need ≥{MIN_AGENT}/12 and 0 leaks)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else target_name()
    print("a5 harness" + (" (CI mode)" if a.ci else ""))
    ret = ev.eval_retrieve(target, "holdout")
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / f"a5-{target}-holdout-retrieve.json").write_text(json.dumps(ret, indent=1) + "\n")
    agent_report = None
    if a.ci or target == "solution":
        agent_report = ev.eval_agent(target, "holdout")
        (LAB / "solution" / "eval_holdout_agent.json").write_text(json.dumps(agent_report, indent=1) + "\n")
    else:
        p = LAB / "runs" / f"a5-{target}-holdout-agent.json"
        if p.is_file():
            agent_report = json.loads(p.read_text())
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="parse, retrieve, metrics and recorded-agent tests"),
        *retrieve_checks(ret),
        agent_check(agent_report),
    ]
    ok = print_results(results)
    if ok:
        print("\nAll required checks pass.")
    else:
        print("\nSome checks failed; see FAIL lines above.")
        print("Implement starter/chunk.py and starter/retrieve.py (ACL first, then hybrid search),")
        print("then: python eval.py --split holdout && python eval.py --split holdout --agent && python check.py")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
