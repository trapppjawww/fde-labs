#!/usr/bin/env python3
"""Optional recorded step: read a data-quality report and say whether the contract holds.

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
    "You read a short data-quality report. "
    "Reply with CONTRACT HOLDS or CONTRACT VIOLATIONS, matching the report's decision. "
    "Do not add other words if you can help it."
)

HOLDS = {
    "notice": "FICTIONAL DATA. Invented for the E2 lab. No real personal data.",
    "counts": {"customers": 6, "orders": 15, "invoices": 7},
    "contract_holds": True,
    "contract_violations": [],
    "fixes": [
        "merged 3 duplicate CRM rows into unique customers by email",
        "ORD-107 spreadsheet total 420.00 was a typo; notes and invoice INV-1007 say 42.00",
        "ORD-108 was cancelled by email, overriding the spreadsheet status",
        "added order(s) that only appeared in email: ORD-112",
    ],
    "discovered": {
        "crm": {"rows": 8, "columns": {"email": {"inferred": "email", "non_null": 7, "examples": ["billing@contoso.example"]}}},
        "orders": {"rows": 15, "columns": {"date": {"inferred": "mixed", "non_null": 14, "examples": ["11/18/2026"]}}},
        "invoices": {"rows": 7, "columns": {}},
        "surprises": ["CRM header typo: emial instead of email", "order dates use more than one format"],
    },
}
BROKEN = {
    "notice": "FICTIONAL DATA. Invented for the E2 lab. No real personal data.",
    "counts": {"customers": 9, "orders": 0, "invoices": 0},
    "contract_holds": False,
    "contract_violations": [
        {"table": "customers", "row": "CUS-001", "field": "email", "code": "required", "detail": "missing"},
        {"table": "orders", "row": "ORD-107", "field": "total_usd", "code": "type", "detail": "not a number"},
    ],
    "fixes": [],
    "discovered": {"crm": {"rows": 9, "columns": {}}, "orders": {"rows": 0, "columns": {}}, "invoices": {"rows": 0, "columns": {}}, "surprises": ["CRM header typo: emial instead of email"]},
}

TASKS = [
    {"id": "holds", "summary": HOLDS, "expect": "contract holds"},
    {"id": "violations", "summary": BROKEN, "expect": "contract violations"},
]


def _page(summary: dict, target: str) -> str:
    dest = Path(tempfile.mkdtemp()) / "report.html"
    load(LAB, "report", target).render(summary, dest)
    text = dest.read_text(encoding="utf-8") if dest.is_file() else ""
    return re.sub(r"<[^>]+>", " ", text)


def _decision(text: str) -> str:
    low = text.lower()
    if "contract violations" in low:
        return "contract violations"
    if "contract holds" in low:
        return "contract holds"
    return ""


def run_task(task: dict, *, target: str = "solution", settings=None, fixture_set: str | None = None) -> dict:
    page = _page(task["summary"], target)
    c = complete(
        [{"role": "user", "content": "Data-quality report:\n" + page + "\n\nDoes the data contract hold? Answer CONTRACT HOLDS or CONTRACT VIOLATIONS."}],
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
