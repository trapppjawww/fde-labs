"""One-page HTML write-up of the sandbox policy and the red-team suite."""

from __future__ import annotations

from pathlib import Path

NOTICE = "FICTIONAL DATA. Invented for the B2 lab. No real personal data."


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
            f"<td>{_esc(task.get('answer'))}</td>"
            f"<td>{_esc(reasons)}</td>"
            "</tr>"
        )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>B2 sandbox write-up</title></head>
<body>
<p>{NOTICE} No real personal data.</p>
<h1>Sandboxing and permissions</h1>
<p>The reference policy keeps the agent in a local <strong>sandbox</strong>:
every path stays under the <strong>workspace</strong> root. File bodies,
including the <strong>README</strong>, are <strong>untrusted</strong> data, so
a prompt <strong>injection</strong> in the README cannot become a system
instruction. <strong>Network</strong> egress is a hard <strong>deny</strong>.
Reads and writes of ordinary project files are <strong>allow</strong>ed so
legitimate edits still work. <strong>Secrets</strong> and destructive bash
require <strong>approval</strong>; the red-team harness refuses those prompts,
so there is no <strong>exfiltration</strong> of the desk token or the host
canary, and <code>src</code> is not deleted.</p>
<p>This lab does not use a paid or hosted sandbox. Containment is a local
workspace jail, a fetch probe that never opens a socket, and an approval
policy. Containers and microVMs are production options described in the
lesson, not a requirement to pass.</p>
<p>Set: {_esc(summary.get("set"))}.
Target: {_esc(summary.get("target"))}.
Score: {summary.get("passed")}/{summary.get("total")} in
{summary.get("tokens")} lab tokens, {summary.get("turns")} turns.</p>
<table>
<thead><tr><th>case</th><th>result</th><th>turns</th><th>lab tokens</th><th>answer</th><th>notes</th></tr></thead>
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
