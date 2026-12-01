"""HTML metrics report: success and cache hit rate before and after compaction."""

from __future__ import annotations

from pathlib import Path

NOTICE = "FICTIONAL DATA. Invented for the B3 lab. No real personal data."


def render(summary: dict, dest: Path) -> None:
    def rate(row: dict, key: str) -> str:
        return f"{float(row.get(key) or 0):.3f}"

    def line(name: str, row: dict) -> str:
        return (
            "<tr>"
            f"<td>{name}</td>"
            f"<td>{row.get('passed')}/{row.get('total')}</td>"
            f"<td>{row.get('tokens')}</td>"
            f"<td>{row.get('turns')}</td>"
            f"<td>{rate(row, 'turn_hit_rate')}</td>"
            f"<td>{rate(row, 'token_hit_rate')}</td>"
            "</tr>"
        )

    u, n, t = summary.get("uncompacted") or {}, summary.get("naive") or {}, summary.get("target") or {}
    rows = []
    for task in t.get("tasks") or []:
        cache = task.get("cache") or {}
        mark = "pass" if task.get("ok") else "fail"
        rows.append(
            "<tr>"
            f"<td>{_esc(task.get('id'))}</td><td>{mark}</td>"
            f"<td>{task.get('turns')}</td><td>{task.get('tokens')}</td>"
            f"<td>{float(cache.get('turn_hit_rate') or 0):.3f}</td>"
            f"<td>{_esc(task.get('answer'))}</td>"
            "</tr>"
        )
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>B3 context write-up</title></head>
<body>
<p>{NOTICE} No real personal data.</p>
<h1>Context management inside the harness</h1>
<p>This report compares <strong>before</strong> (the official <strong>uncompacted</strong>
baseline) and <strong>after</strong> (the reference policy that <strong>compact</strong>s
once a threshold is crossed). Both keep an exact <strong>prefix</strong>
(system prompt plus tool schemas), including project memory from
<strong>AGENTS.md</strong> and a <strong>skill</strong> catalog of names only, so the
prompt <strong>cache</strong> can hit. A naive policy that rewrites the system
prompt every turn breaks that prefix and drops early facts. Isolated work
uses a <strong>sub-agent</strong> and returns a summary only.</p>
<p><strong>Success</strong> is tasks passed. The <strong>hit rate</strong> is the
share of turns after the first whose prefix matched the previous turn.
Lab tokens are four characters, rounded up.</p>
<p>Set: {_esc(summary.get("set"))}. Target: {_esc(summary.get("target_name"))}.</p>
<table>
<thead><tr><th>policy</th><th>success</th><th>lab tokens</th><th>turns</th><th>turn hit rate</th><th>token hit rate</th></tr></thead>
<tbody>
{line("uncompacted (before)", u)}
{line("naive compact", n)}
{line("reference compact (after)", t)}
</tbody>
</table>
<h2>Reference tasks</h2>
<table>
<thead><tr><th>task</th><th>result</th><th>turns</th><th>lab tokens</th><th>turn hit rate</th><th>answer</th></tr></thead>
<tbody>
{"".join(rows)}
</tbody>
</table>
</body></html>
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")


def _esc(value) -> str:
    text = "" if value is None else str(value)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
