from __future__ import annotations

import html
from pathlib import Path


def _rows(run: dict) -> str:
    cells = []
    for r in run.get("results") or []:
        cells.append(
            "<tr>"
            f"<td>{html.escape(str(r.get('id') or ''))}</td>"
            f"<td>{html.escape(str(r.get('question') or ''))}</td>"
            f"<td>{html.escape(str(r.get('expected') or ''))}</td>"
            f"<td>{html.escape(str(r.get('got') or ''))}</td>"
            f"<td>{'yes' if r.get('ok') else 'no'}</td>"
            "</tr>"
        )
    return "\n".join(cells) or "<tr><td colspan='5'>(no results)</td></tr>"


def _line(run: dict) -> str:
    return (
        f"{run.get('successes', 0)}/{run.get('total', 0)} quality, "
        f"{run.get('tokens', 0)} lab tokens, {run.get('lab_ms', 0)} lab-ms, "
        f"{run.get('subagents', 0)} sub-agents, {run.get('artifacts', 0)} artifacts"
    )


def _mult(team: dict, single: dict) -> str:
    st = single.get("tokens") or 0
    if not st:
        return "n/a"
    return f"{(team.get('tokens') or 0) / st:.2f}×"


def render(summary: dict, dest: Path) -> None:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    notice = html.escape(
        str(summary.get("notice") or "FICTIONAL DATA. Invented for the A7 lab. No real personal data.")
    )
    single = summary.get("single") or {}
    team = summary.get("team") or {}
    naive = summary.get("naive") or {}
    faster = "team" if (team.get("lab_ms") or 0) < (single.get("lab_ms") or 0) else "single"
    rec = (
        "Recommendation: use the orchestrator plus parallel sub-agents for this brief. "
        "Quality matches the single agent, lab-ms are lower because independent slices "
        "run as one batch (the wait is the max, not the sum), and facts come back as "
        "filesystem artifacts rather than a game of telephone. Pay the lab-token premium "
        f"({_mult(team, single)} the single-agent run) only because the slices are independent "
        "and latency matters. A one-question lookup would not earn that cost. "
        "Do not ship the naive telephone fan-out: it is cheaper only because the unfocused light sub-agents never read a source, and it answers nothing."
    )
    page = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>A7 multi-agent decision memo</title></head>
<body>
  <h1>Decision memo: single agent vs orchestrator plus sub-agents</h1>
  <p><strong>{notice}</strong></p>
  <p>Task: <code>{html.escape(str(summary.get('task') or ''))}</code>.
     Lab tokens are four characters, rounded up. Latency is <strong>lab-ms</strong>
     (one lab-ms per lab token on a call; a parallel batch is the max, not the sum).
     Lab-ms are not hosted-API latency and are not wall time measured on the box.</p>

  <h2>Measurements</h2>
  <table border="1" cellpadding="6">
    <thead>
      <tr><th>strategy</th><th>quality</th><th>lab tokens</th><th>lab-ms</th>
          <th>sub-agents</th><th>artifacts</th><th>telephone</th></tr>
    </thead>
    <tbody>
      <tr>
        <td>single agent</td>
        <td>{single.get('successes', 0)}/{single.get('total', 0)}</td>
        <td>{single.get('tokens', 0)}</td>
        <td>{single.get('lab_ms', 0)}</td>
        <td>{single.get('subagents', 0)}</td>
        <td>{single.get('artifacts', 0)}</td>
        <td>{single.get('telephone', 0)}</td>
      </tr>
      <tr>
        <td>orchestrator + sub-agents (artifacts, parallel)</td>
        <td>{team.get('successes', 0)}/{team.get('total', 0)}</td>
        <td>{team.get('tokens', 0)}</td>
        <td>{team.get('lab_ms', 0)}</td>
        <td>{team.get('subagents', 0)}</td>
        <td>{team.get('artifacts', 0)}</td>
        <td>{team.get('telephone', 0)}</td>
      </tr>
      <tr>
        <td>naive telephone fan-out</td>
        <td>{naive.get('successes', 0)}/{naive.get('total', 0)}</td>
        <td>{naive.get('tokens', 0)}</td>
        <td>{naive.get('lab_ms', 0)}</td>
        <td>{naive.get('subagents', 0)}</td>
        <td>{naive.get('artifacts', 0)}</td>
        <td>{naive.get('telephone', 0)}</td>
      </tr>
    </tbody>
  </table>
  <p>Single: {_line(single)}. Team: {_line(team)}. Naive: {_line(naive)}.
     Token multiplier (team / single): {_mult(team, single)}. Faster on the lab clock: {faster}.</p>

  <h2>What the numbers say</h2>
  <p>Why multi-agent: compression and separation of concerns. Each sub-agent keeps a tight
     context, writes an artifact, and the orchestrator reads those files instead of relaying
     lossy chat. Anthropic has reported that a multi-agent research system can use about
     15× the tokens of a chat run; this lab measures its own, smaller multiplier on a
     three-slice fictional brief, and the memo uses that measured figure, not the 15×
     headline. Delegation uses a focused question and deep effort (search then read).
     Light effort would stop at teasers, which do not leak answers.</p>
  <p>{html.escape(rec)}</p>

  <h2>Team answers</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>id</th><th>question</th><th>expected</th><th>got</th><th>ok</th></tr></thead>
    <tbody>
      {_rows(team)}
    </tbody>
  </table>

  <h2>Single-agent answers</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>id</th><th>question</th><th>expected</th><th>got</th><th>ok</th></tr></thead>
    <tbody>
      {_rows(single)}
    </tbody>
  </table>

  <h2>Frameworks, after building this from scratch</h2>
  <p>LangGraph abstracts a graph of nodes and a shared state. The OpenAI Agents SDK
     abstracts agents, tools and handoffs. The Claude Agent SDK abstracts a tool-using
     agent session. They are a later read: this lab's orchestrator, sub-agents and
     artifacts are the same ideas without a framework.</p>
</body>
</html>
"""
    dest.write_text(page, encoding="utf-8")
