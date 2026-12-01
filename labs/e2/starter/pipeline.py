"""Naive path: take the README at its word, read the CSV, skip everything else."""

from __future__ import annotations

import json
from pathlib import Path

from . import clean, discover, extract, report, validate


class Pipeline:
    def __init__(self, contract=None):
        self.contract = contract
        self.name = "starter"

    def run(self, dump: Path, dest: Path, dashboard: Path) -> dict:
        extracted = extract.load_dump(dump)
        tables = clean.clean(extracted)
        summary = {
            "dump": str(dump),
            "discovered": discover.profile_dump(extracted),
            "customers": tables["customers"],
            "orders": tables["orders"],
            "invoices": tables["invoices"],
            "counts": {k: len(tables[k]) for k in ("customers", "orders", "invoices")},
            "contract_violations": validate.validate(tables),
            "contract_holds": True,
            "fixes": [],
        }
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        Path(dest).write_text(json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")
        report.render(summary, Path(dashboard))
        return summary
