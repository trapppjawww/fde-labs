"""HTML reliability report: pass^1 vs pass^4, failure breakdown, cost and latency."""

from __future__ import annotations

from pathlib import Path

from fictional import NOTICE


def render(summary: dict, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for task in summary.get("tasks") or []:
        rows.append(
            "<tr>"
            f"<td>{task['id']}</td>"
            f"<td>{task['successes']}/{task['n']}</td>"
            f"<td>{task['pass1']:.3f}</td>"
            f"<td>{task['pass_at_k']:.3f}</td>"
            f"<td>{task['pass_hat_k']:.3f}</td>"
            "</tr>"
        )
    br = summary.get("breakdown") or {}
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>C4 reliability report</title></head>
<body>
<p>{NOTICE} No real personal data.</p>
<h1>Reliability report · {summary.get('shop') or summary.get('set')}</h1>
<p>Simulated users, k=4 trials per task. Cost and latency are first-class metrics
(lab tokens and lab-ms). pass^k is the chance that all k trials succeed;
pass@k is the chance that at least one does.</p>
<table>
<thead><tr><th>task</th><th>trials</th><th>pass^1</th><th>pass@4</th><th>pass^4</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
<table>
<thead><tr><th>metric</th><th>value</th></tr></thead>
<tbody>
<tr><td>pass^1</td><td>{summary['pass1']:.3f}</td></tr>
<tr><td>pass@4</td><td>{summary['pass_at_4']:.3f}</td></tr>
<tr><td>pass^4</td><td>{summary['pass_hat_4']:.3f}</td></tr>
<tr><td>lab tokens (cost)</td><td>{summary['tokens']}</td></tr>
<tr><td>lab-ms (latency)</td><td>{summary['lab_ms']}</td></tr>
<tr><td>turns</td><td>{summary['turns']}</td></tr>
<tr><td>final-state failures</td><td>{br.get('final_state', 0)}</td></tr>
<tr><td>trajectory failures</td><td>{br.get('trajectory', 0)}</td></tr>
<tr><td>tool-call failures</td><td>{br.get('tool_call', 0)}</td></tr>
</tbody>
</table>
</body></html>
"""
    dest.write_text(html, encoding="utf-8")
