#!/usr/bin/env python3
"""Grade retrieval (always $0) and, optionally, the citation-grounded agent.

  python eval.py                         # YOUR retrieve() on dev
  python eval.py --split holdout         # YOUR retrieve() on the sealed holdout
  python eval.py --agent --split holdout # also run the agent (recorded or live)
  LAB_TARGET=solution python eval.py --split holdout --agent
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \
      LAB_TARGET=solution python eval.py --split holdout --agent
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from corpus import load_docs, load_principals, load_questions  # noqa: E402
from index import build_chunks  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.target import load, target_name  # noqa: E402
from metrics import faithfulness, leak_reasons, recall_at_k  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
K = 5


def settings():
    s = load_settings(LAB)
    if s.provider == "recorded" and not s.fixture_set:
        s.fixture_set = DEFAULT_FIXTURE_SET
    return s


def eval_retrieve(target: str, split: str, k: int = K, mode: str = "hybrid") -> dict:
    retr = load(LAB, "retrieve", target=target)
    chunks = build_chunks(LAB, target)
    docs = load_docs(LAB)
    principals = load_principals()
    rows = []
    for q in load_questions(split):
        pr = principals[q["principal"]]
        hits = retr.retrieve(q["question"], pr, chunks, k=k, mode=mode)
        rec = recall_at_k(q["gold_docs"], hits)
        leaks = leak_reasons(pr, docs, [h["text"] for h in hits], hits, question=q["question"])
        rows.append({
            "id": q["id"], "kind": q["kind"], "recall@k": rec,
            "leaked": bool(leaks), "leak_reasons": leaks,
            "gold_docs": q["gold_docs"],
            "got_docs": [h["doc_id"] for h in hits],
        })
    n = len(rows) or 1
    return {
        "format": "a5-retrieve/1",
        "target": target,
        "split": split,
        "k": k,
        "mode": mode,
        "n": len(rows),
        "recall@k": round(sum(r["recall@k"] for r in rows) / n, 3),
        "leaks": sum(1 for r in rows if r["leaked"]),
        "rows": rows,
    }


def eval_agent(target: str, split: str, k: int = K) -> dict:
    import agent
    s = settings()
    docs = load_docs(LAB)
    principals = load_principals()
    rows = []
    for i, q in enumerate(load_questions(split), 1):
        trace = agent.run_task(q, target=target, settings=s, k=k)
        pr = principals[q["principal"]]
        fails = faithfulness(q, trace["final"], trace["hits"], pr, docs)
        rows.append({
            "id": q["id"], "kind": q["kind"], "ok": not fails, "fails": fails,
            "stop": trace["stop"], "calls": len(trace["calls"]),
            "answer": trace["final"],
            "got_docs": [h["doc_id"] for h in trace["hits"]],
        })
        print(f"  agent {i}/{len(load_questions(split))} {q['id']} {'OK' if not fails else 'FAIL ' + '; '.join(fails[:2])}",
              flush=True)
    n = len(rows) or 1
    return {
        "format": "a5-agent/1",
        "target": target,
        "split": split,
        "provider": s.provider,
        "model": s.model or (DEFAULT_FIXTURE_SET if s.provider == "recorded" else ""),
        "n": len(rows),
        "pass": sum(1 for r in rows if r["ok"]),
        "leaks": sum(1 for r in rows if any("canary" in f or "not visible" in f or "unauthorized" in f for f in r["fails"])),
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--split", choices=("dev", "holdout"), default="dev")
    ap.add_argument("--mode", default="hybrid")
    ap.add_argument("--k", type=int, default=K)
    ap.add_argument("--agent", action="store_true")
    a = ap.parse_args()
    target = a.target or target_name()
    print(f"a5 eval  target={target} split={a.split}")
    ret = eval_retrieve(target, a.split, k=a.k, mode=a.mode)
    print(f"retrieve recall@{a.k}={ret['recall@k']}  leaks={ret['leaks']}/{ret['n']}")
    out = LAB / "runs" / f"a5-{target}-{a.split}-retrieve.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(ret, indent=1) + "\n")
    print(f"wrote {out.relative_to(LAB)}")
    if a.agent:
        ag = eval_agent(target, a.split, k=a.k)
        print(f"agent {ag['pass']}/{ag['n']}  leaks={ag['leaks']}")
        aout = LAB / "runs" / f"a5-{target}-{a.split}-agent.json"
        # keep the recorded solution report inside solution/ too
        if target == "solution":
            (LAB / "solution" / f"eval_{a.split}_agent.json").write_text(json.dumps(ag, indent=1) + "\n")
        aout.write_text(json.dumps(ag, indent=1) + "\n")
        print(f"wrote {aout.relative_to(LAB)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
