"""A data-quality report a stakeholder (and the customer) can read."""

from __future__ import annotations

import html
from pathlib import Path


def render(summary: dict, dest: Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    c = summary.get("counts") or {}
    disc = summary.get("discovered") or {}
    surprises = disc.get("surprises") or []
    fixes = summary.get("fixes") or []
    holds = summary.get("contract_holds")
    violations = summary.get("contract_violations") or []
    rows = []
    for table in ("crm", "orders", "invoices"):
        prof = disc.get(table) or {}
        cols = prof.get("columns") or {}
        if not cols:
            continue
        for name, info in cols.items():
            rows.append(
                f"<tr><td>{html.escape(table)}</td><td>{html.escape(str(name))}</td>"
                f"<td>{html.escape(str(info.get('inferred')))}</td>"
                f"<td>{info.get('non_null', 0)}/{prof.get('rows', 0)}</td>"
                f"<td>{html.escape(', '.join(str(x) for x in (info.get('examples') or [])[:3]))}</td></tr>"
            )
    surprise_l = "".join(f"<li>{html.escape(s)}</li>" for s in surprises) or "<li>None recorded.</li>"
    fix_l = "".join(f"<li>{html.escape(s)}</li>" for s in fixes) or "<li>None recorded.</li>"
    decision = "CONTRACT HOLDS" if holds else "CONTRACT VIOLATIONS"
    dest.write_text(
        f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>E2 data-quality report — {html.escape(decision)}</title>
<style>
  body {{ font-family: Georgia, serif; max-width: 46rem; margin: 2rem auto; line-height: 1.45; color: #111; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border-bottom: 1px solid #ddd; text-align: left; padding: 0.35rem 0.45rem; font-size: 0.95rem; }}
  .ok {{ color: #0a4; font-weight: bold; }}
  .bad {{ color: #a20; font-weight: bold; }}
  .note {{ background: #f4f1ea; padding: 0.75rem 1rem; }}
</style>
</head>
<body>
<h1>Data-quality report</h1>
<p class="note"><strong>FICTIONAL DATA.</strong> Invented for the E2 lab. No real personal data.
Emails use reserved <code>.example</code> domains. Phones use the fictional 555-010 range.</p>

<p>Cleaned output: {c.get('customers', 0)} customers, {c.get('orders', 0)} orders, {c.get('invoices', 0)} invoices.
Contract: <span class="{'ok' if holds else 'bad'}">{decision}</span>
({len(violations)} violation(s)).</p>

<h2>Schema discovery</h2>
<p>These are the columns the files actually contain, not the ones the customer's README guessed
(OrderID / Amount / State, and Name / Email / Phone). The CRM header typo <code>emial</code> is
real. Dates and money use more than one format.</p>
<table>
  <thead><tr><th>Source</th><th>Column</th><th>Inferred</th><th>Filled</th><th>Examples</th></tr></thead>
  <tbody>
    {''.join(rows)}
  </tbody>
</table>

<h2>Surprises in the dump</h2>
<ul>{surprise_l}</ul>

<h2>ETL fixes</h2>
<ul>{fix_l}</ul>

<h2>Data contract</h2>
<p>The cleaned tables are checked against <code>data/contract.json</code> (version 1.0, 2026-12-01):
required fields, ISO dates, a status enum, unique keys, reserved-domain emails, fictional 555
phones, and foreign keys from orders and invoices. A row that fails the contract does not ship.</p>
</body></html>
""",
        encoding="utf-8",
    )
    return dest
