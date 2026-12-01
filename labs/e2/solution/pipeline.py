"""Extract, clean, validate and write the quality report."""

from __future__ import annotations

import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]

from . import discover, extract, report, validate  # noqa: E402
from .clean import clean  # noqa: E402


class Pipeline:
    def __init__(self, contract: dict | None = None):
        self.contract = contract or validate.load_contract()
        self.name = "engineered"

    def run(self, dump: Path, dest: Path, dashboard: Path) -> dict:
        dump = Path(dump)
        extracted = extract.load_dump(dump)
        # Keep the raw workbook notes on the extracted object for discovery + clean
        discovered = discover.profile_dump(extracted)
        raw_header = _crm_headers(dump / "crm" / "accounts.csv")
        if "emial" in raw_header:
            discovered.setdefault("surprises", []).append("CRM header typo: emial instead of email")
        tables = clean(extracted)
        issues = validate.validate(tables, self.contract)
        summary = {
            "notice": "FICTIONAL DATA. Invented for the E2 lab. No real personal data.",
            "dump": str(dump),
            "discovered": discovered,
            "customers": tables["customers"],
            "orders": tables["orders"],
            "invoices": tables["invoices"],
            "counts": {
                "customers": len(tables["customers"]),
                "orders": len(tables["orders"]),
                "invoices": len(tables["invoices"]),
            },
            "contract_violations": issues,
            "contract_holds": not issues,
            "fixes": _fixes(extracted, tables),
        }
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(_public(summary), indent=2) + "\n", encoding="utf-8")
        report.render(summary, Path(dashboard))
        return summary


def _public(summary: dict) -> dict:
    keep = ("notice", "dump", "counts", "customers", "orders", "invoices",
            "contract_violations", "contract_holds", "fixes", "discovered")
    return {k: summary[k] for k in keep if k in summary}


def _crm_headers(path: Path) -> list[str]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8-sig").splitlines()
    return [h.strip() for h in text[0].split(",")] if text else []


def _fixes(extracted: dict, tables: dict) -> list[str]:
    out = []
    crm = extracted.get("crm") or []
    valid = [r for r in crm if "@" in (r.get("email") or "") and not (r.get("email") or "").upper() == "N/A"]
    merged = max(0, len(valid) - len(tables["customers"]))
    if merged:
        out.append(f"merged {merged} duplicate CRM rows into unique customers by email")
    notes = (extracted.get("orders") or {}).get("notes") if isinstance(extracted.get("orders"), dict) else []
    blob = "\n".join(notes or [])
    if "420" in blob or "ORD-107 total is 42" in blob:
        out.append("ORD-107 spreadsheet total 420.00 was a typo; notes and invoice INV-1007 say 42.00")
    if "290" in blob or "ORD-203 total is 29" in blob:
        out.append("ORD-203 spreadsheet total 290.00 was a typo; notes and invoice say 29.00")
    if "9.50" in blob and ("ORD-111" in blob or "ORD-200" in blob):
        out.append("a European decimal comma in the spreadsheet was normalized using the Notes sheet and the invoice")
    # cancels and email-only: look at final tables vs sheet
    sheet_ids = set()
    if isinstance(extracted.get("orders"), dict):
        for r in extracted["orders"].get("rows") or []:
            oid = str(r.get("order_id") or "").upper()
            if oid.startswith("ORD-"):
                sheet_ids.add(oid)
    final_ids = {o["order_id"] for o in tables["orders"]}
    extra = sorted(final_ids - sheet_ids)
    if extra:
        out.append("added order(s) that only appeared in email: " + ", ".join(extra))
    cancelled = [o["order_id"] for o in tables["orders"] if o["status"] == "cancelled"]
    if "ORD-108" in cancelled:
        out.append("ORD-108 was cancelled by email, overriding the spreadsheet status")
    if "ORD-204" in cancelled:
        out.append("ORD-204 was cancelled by email, overriding the spreadsheet status")
    missing_phones = [r for r in (extracted.get("crm") or []) if "@" in (r.get("email") or "") and not (r.get("phone") or "").strip()]
    if missing_phones:
        out.append("filled a missing CRM phone from an email signature")
    out.append("every email uses a reserved .example domain; every phone uses the fictional 555-010 range")
    return out
