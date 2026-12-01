from __future__ import annotations
from pathlib import Path

NOTICE = "FICTIONAL DATA. Invented for the B4 lab. No real personal data."

def render(summary: dict, dest: Path) -> None:
    sess_rows = []
    for s in summary.get("sessions") or []:
        sess_rows.append(
            "<tr>"
            f"<td>{s.get('id')}</td><td>{s.get('stop')}</td>"
            f"<td>{s.get('turns')}</td><td>{s.get('tokens')}</td>"
            f"<td>{_esc(', '.join(s.get('marked_after') or []) or '—')}</td>"
            "</tr>"
        )
    e2e_rows = []
    for c in (summary.get("e2e") or {}).get("checks") or []:
        e2e_rows.append(f"<tr><td>{_esc(c.get('id'))}</td><td>{'pass' if c.get('ok') else 'fail'}</td><td>{_esc(c.get('detail'))}</td></tr>")
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>B4 long-running write-up</title></head>
<body>
<p>{NOTICE} No real personal data.</p>
<h1>Long-running agents</h1>
<p>An <strong>initializer</strong> left a skeleton app with a feature list marked
<strong>failing</strong> and a <strong>progress</strong> file. The coding agent
took five <strong>session</strong>s, one feature at a time, ran the local
<strong>end-to-end</strong> toy <strong>browser</strong> to <strong>verify</strong>
each feature, wrote a <strong>checkpoint</strong>, and only then marked a
feature passing. It did not <strong>one-shot</strong> the app or mark work
done without verification. <strong>Hidden</strong> end-to-end tests, not the
JSON flags, decide what actually passes.</p>
<p>Set: {_esc(summary.get("set"))}. App: {_esc(summary.get("title"))}.
Hidden e2e: {summary.get("e2e_passed")}/{summary.get("e2e_total")}.
Sessions: {summary.get("session_count")}. One-shot: {summary.get("one_shot")}.</p>
<table>
<thead><tr><th>session</th><th>stop</th><th>turns</th><th>lab tokens</th><th>marked passing after</th></tr></thead>
<tbody>{"".join(sess_rows)}</tbody>
</table>
<h2>Hidden end-to-end</h2>
<table>
<thead><tr><th>feature</th><th>result</th><th>detail</th></tr></thead>
<tbody>{"".join(e2e_rows)}</tbody>
</table>
</body></html>
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")

def _esc(v) -> str:
    t = "" if v is None else str(v)
    return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")
