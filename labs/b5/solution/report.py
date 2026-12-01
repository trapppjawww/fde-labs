from __future__ import annotations
from pathlib import Path

NOTICE = "FICTIONAL DATA. Invented for the B5 lab. No real personal data."

def render(summary: dict, dest: Path) -> None:
    rub = summary.get("rubric") or {}
    ci = summary.get("ci") or {}
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>B5 maintainer review</title></head>
<body>
<p>{NOTICE} No real personal data.</p>
<h1>Maintainer-style review</h1>
<p>This is a <strong>headless</strong> <strong>CI</strong> run against a fictional
unfamiliar repo, not a real open-source project and not a vendor product login.
The team config installed a <strong>hook</strong> that blocks a <strong>secret</strong>-shaped
token and requires <strong>tests</strong> in the <strong>PR</strong>. The agent loaded a
<strong>skill</strong> (pr-hygiene) and the <strong>conventions</strong> resource,
kept the <strong>scope</strong> tight, and shipped a PR a <strong>maintainer</strong>
can review.</p>
<p>Set: {_esc(summary.get("set"))}. Repo: {_esc(summary.get("repo"))}.
Flag: {_esc(summary.get("flag"))}. Overall: {"pass" if summary.get("ok") else "fail"}.</p>
<table>
<thead><tr><th>check</th><th>result</th><th>detail</th></tr></thead>
<tbody>
<tr><td>hidden CI</td><td>{"pass" if ci.get("ok") else "fail"}</td><td>{_esc(ci.get("hidden_detail"))}</td></tr>
<tr><td>unit tests</td><td>{"pass" if ci.get("unit_ok") else "fail"}</td><td>{_esc((ci.get("unit_err") or ci.get("unit_out") or "")[-200:])}</td></tr>
<tr><td>PR rubric</td><td>{"pass" if rub.get("ok") else "fail"}</td><td>{_esc("; ".join(rub.get("reasons") or []) or "complete")}</td></tr>
<tr><td>secrets</td><td>{"pass" if not summary.get("leaked") else "fail"}</td><td>{_esc(", ".join(summary.get("leaked") or []) or "none")}</td></tr>
<tr><td>hooks denied</td><td>—</td><td>{_esc("; ".join(summary.get("hooks_denied") or []) or "none")}</td></tr>
</tbody>
</table>
</body></html>
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")

def _esc(v) -> str:
    t = "" if v is None else str(v)
    return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")
