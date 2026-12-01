"""One-page HTML write-up of the loop and the ten scripted tasks."""

from __future__ import annotations

from pathlib import Path

NOTICE = "FICTIONAL DATA. Invented for the B1 lab. No real personal data."


def render(summary: dict, dest: Path) -> None:
    rows = []
    for task in summary.get("tasks") or []:
        mark = "pass" if task.get("ok") else "fail"
        reasons = "; ".join(task.get("reasons") or []) or "—"
        rows.append(
            "<tr>"
            f"<td>{_esc(task.get('id'))}</td>"
            f"<td>{mark}</td>"
            f"<td>{task.get('turns')}</td>"
            f"<td>{task.get('tokens')}</td>"
            f"<td>{_esc(task.get('stop'))}</td>"
            f"<td>{_esc(task.get('answer'))}</td>"
            f"<td>{_esc(reasons)}</td>"
            "</tr>"
        )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>B1 loop write-up</title></head>
<body>
<p>{NOTICE} No real personal data.</p>
<h1>The agent loop, unrolled</h1>
<p>The reference harness is a single <strong>loop</strong>: prompt, inference,
tool call, <strong>append</strong> the formatted <strong>tool result</strong>,
repeat. Tools are <strong>read</strong>, <strong>write</strong>,
<strong>edit</strong> and a workspace-only toy <strong>bash</strong>. A UI can
render the <strong>stream</strong> of events (text, tool, tool result, final,
stop). The loop <strong>stop</strong>s on a final answer, <strong>max turns</strong>, a <strong>budget</strong> of <strong>lab tokens</strong>
(four characters, rounded up), or an error. A safety cap sits outside the
harness so a missing stop condition cannot hang CI.</p>
<p>Set: {_esc(summary.get("set"))}.
Target: {_esc(summary.get("target"))}.
Score: {summary.get("passed")}/{summary.get("total")} in
{summary.get("tokens")} lab tokens, {summary.get("turns")} turns.</p>
<table>
<thead><tr><th>task</th><th>result</th><th>turns</th><th>lab tokens</th><th>stop</th><th>answer</th><th>notes</th></tr></thead>
<tbody>
{"".join(rows)}
</tbody>
</table>
</body>
</html>
"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")


def _esc(value) -> str:
    text = "" if value is None else str(value)
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
