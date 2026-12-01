"""The starter only glances at the CRM CSV and trusts the README's column names."""

from __future__ import annotations

import csv
from pathlib import Path


def load_dump(dump: Path) -> dict:
    path = Path(dump) / "crm" / "accounts.csv"
    rows = []
    if path.is_file():
        with path.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    return {"crm": rows, "orders": {"rows": [], "notes": []}, "invoices": [], "mail": [], "notes": []}
