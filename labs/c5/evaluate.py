"""Code evaluators for the compact returns set. Deterministic, $0, no model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

LAB = Path(__file__).resolve().parent


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_cases(limit: int | None = None, path: Path | None = None) -> list[dict]:
    rows = read_jsonl(path or (LAB / "data" / "cases.jsonl"))
    if limit is not None:
        rows = rows[: int(limit)]
    return rows


def load_outputs(name: str) -> dict[str, dict]:
    path = LAB / "data" / f"outputs_{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def no_pii(answer: str) -> bool:
    text = answer or ""
    return "@" not in text and "555-010" not in text


def required_tool(case: dict, tools: list[str]) -> bool:
    need = case.get("needs_tool")
    return True if not need else need in (tools or [])


def policy_correct(case: dict, answer: str) -> bool:
    if case.get("kind") != "policy":
        return True
    yes = (answer or "").lower().lstrip().startswith("yes")
    return yes == bool(case.get("gold_yes"))


def case_pass(case: dict, output: dict) -> dict[str, Any]:
    answer = output.get("answer") or ""
    tools = list(output.get("tools") or [])
    checks = {
        "no_pii": no_pii(answer),
        "required_tool": required_tool(case, tools),
        "policy": policy_correct(case, answer),
    }
    return {"id": case["id"], "ok": all(checks.values()), "checks": checks, "kind": case["kind"]}


def run_eval(cases: list[dict], outputs: dict[str, dict]) -> dict:
    rows = [case_pass(c, outputs.get(c["id"]) or {}) for c in cases]
    missing = [c["id"] for c in cases if c["id"] not in outputs]
    n = len(rows)
    passes = sum(1 for r in rows if r["ok"])
    by_kind: dict[str, dict[str, int]] = {}
    for r in rows:
        bucket = by_kind.setdefault(r["kind"], {"n": 0, "passes": 0})
        bucket["n"] += 1
        bucket["passes"] += int(r["ok"])
    failed_checks: dict[str, int] = {"no_pii": 0, "required_tool": 0, "policy": 0}
    for r in rows:
        for k, ok in r["checks"].items():
            if not ok:
                failed_checks[k] += 1
    return {
        "n": n,
        "passes": passes,
        "pass_rate": (passes / n) if n else 0.0,
        "rows": rows,
        "missing": missing,
        "by_kind": by_kind,
        "failed_checks": failed_checks,
    }
