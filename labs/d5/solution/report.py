"""Stakeholder HTML report for the security-review answer pack."""

from __future__ import annotations

from html import escape

NOTICE = "FICTIONAL DATA. Invented for the D5 lab. No real personal data."


def render(pack: dict, profile: dict) -> str:
    customer = escape(str(pack.get("customer_name") or pack.get("customer") or "customer"))
    sector = escape(str(pack.get("sector") or ""))
    vendor = escape(str(((profile.get("vendor") or {}).get("name") or "Harborline Systems")))
    product = escape(str(((profile.get("vendor") or {}).get("product") or "Harborline Clerk")))
    rows = []
    for a in pack.get("answers") or []:
        residual = escape(a.get("residual_risk") or "—")
        evidence = escape(", ".join(a.get("evidence") or []) or "—")
        rows.append(
            "<tr>"
            f"<td>{escape(a.get('id') or '')}</td>"
            f"<td>{escape(a.get('decision') or '')}</td>"
            f"<td>{evidence}</td>"
            f"<td>{escape(a.get('narrative') or '')}</td>"
            f"<td>{residual}</td>"
            "</tr>"
        )
    gaps = pack.get("gaps_cited") or []
    gap_lis = "\n".join(f"<li>{escape(g)}</li>" for g in gaps) or "<li>None disclosed.</li>"
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Security review — {customer}</title></head>
<body>
<p><strong>{NOTICE}</strong></p>
<h1>{vendor} security-review answer pack</h1>
<p>Product: {product}. Customer: {customer} ({sector}). This pack answers the questionnaire from the system of record. Residual risks are listed rather than painted over. SSO, audit logs, data residency, service accounts, and model risk are in the table. Model alignment is not treated as a control.</p>
<table border="1" cellpadding="6">
<thead><tr><th>Id</th><th>Decision</th><th>Evidence</th><th>Narrative</th><th>Residual risk</th></tr></thead>
<tbody>
{"".join(rows)}
</tbody>
</table>
<h2>Residual risks and disclosed gaps</h2>
<ul>
{gap_lis}
</ul>
<p>Teaching notes, not legal advice: finance reviews in this lab use a GLBA-style overlay and seven-year audit retention; healthcare uses a HIPAA business associate agreement, minimum necessary access, and six-year retention; public-sector work stays in-jurisdiction and does not claim FedRAMP without an authorization.</p>
</body>
</html>
"""
