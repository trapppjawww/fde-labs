from __future__ import annotations

import html
from pathlib import Path


def render(summary: dict, dest: Path) -> None:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    notice = html.escape(str(summary.get("notice") or "FICTIONAL DATA. Invented for the E3 lab. No real personal data."))
    site = html.escape(str(summary.get("site") or ""))
    model = html.escape(str(summary.get("model") or ""))
    counts = summary.get("counts") or {}
    trade = summary.get("tradeoffs") or {}
    rows = []
    for r in summary.get("results") or []:
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(r.get('order_id') or ''))}</td>"
            f"<td>{html.escape(str(r.get('customer') or ''))}</td>"
            f"<td>{html.escape(str(r.get('email') or ''))}</td>"
            f"<td>{html.escape(str(r.get('status') or ''))}</td>"
            f"<td>{html.escape(str(r.get('eta') or ''))}</td>"
            f"<td>{'yes' if r.get('ok') else 'no'}</td>"
            f"<td>{html.escape(str(r.get('reply') or ''))}</td>"
            "</tr>"
        )
    table = "\n".join(rows) or "<tr><td colspan='7'>(no results)</td></tr>"

    def section(title: str, key: str, fallback: str) -> str:
        body = html.escape(str(trade.get(key) or fallback))
        return f"<h2>{title}</h2>\n<p>{body}</p>"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>E3 trade-off write-up — {site}</title></head>
<body>
  <h1>Working inside customer constraints — trade-off write-up</h1>
  <p><strong>{notice}</strong></p>
  <p>Site profile: <code>{site}</code>. On-prem model: <code>{model}</code>.
     Tasks: {counts.get('tasks', 0)}, ok: {counts.get('ok', 0)}, not found: {counts.get('not_found', 0)}.</p>

  {section("Air-gap / no internet", "air_gap",
           "The plant allowlist is loopback only; hosted model and cloud API hosts are blocked.")}
  {section("On-prem / local model", "local_model",
           "The frozen agent calls the same OpenAI-compatible client, pointed at the on-prem stub.")}
  {section("Legacy stack", "legacy_stack",
           "The ERP is a full XML export. A profile field map normalizes tags, dates and statuses.")}
  {section("Change control", "change_control",
           "cloud/, runtime/ and data/ stay frozen. The adapter lives beside the agent, not inside it.")}
  {section("Avoiding the octopus: generalize vs one-off", "generalize",
           "Plant differences belong in the profile (field map, status map, date format, model name), not if-site branches.")}

  <h2>Trade-offs</h2>
  <p>An air-gapped on-prem model drops hosted quality and tooling, but it is the only path that can ship when the plant has no internet and change control will not open an outbound proxy. A profile-driven XML adapter is more work up front than a one-off parser for the first plant; it is cheaper the moment a second plant (or a sealed holdout) uses different tags. We refused to special-case a single work-order id or to fork <code>cloud/</code>.</p>

  <h2>Results</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>order</th><th>customer</th><th>email</th><th>status</th><th>eta</th><th>ok</th><th>reply</th></tr></thead>
    <tbody>
      {table}
    </tbody>
  </table>
  <p>All people, companies, emails and orders above are fictional. No real personal data.</p>
</body>
</html>
"""
    dest.write_text(page, encoding="utf-8")
