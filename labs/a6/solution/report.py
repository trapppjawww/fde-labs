from __future__ import annotations

import html
from pathlib import Path


def _rows(run: dict) -> str:
    cells = []
    for r in run.get("results") or []:
        cells.append(
            "<tr>"
            f"<td>{html.escape(str(r.get('id') or ''))}</td>"
            f"<td>{html.escape(str(r.get('expected_channel') or ''))}</td>"
            f"<td>{html.escape(str(r.get('got_channel') or ''))}</td>"
            f"<td>{r.get('notice_count', 0)}</td>"
            f"<td>{r.get('ledger_count', 0)}</td>"
            f"<td>{'yes' if r.get('ok') else 'no'}</td>"
            "</tr>"
        )
    return "\n".join(cells) or "<tr><td colspan='6'>(no results)</td></tr>"


def _line(run: dict) -> str:
    return (
        f"{run.get('correct', 0)}/{run.get('total', 0)} tickets correct, "
        f"{run.get('duplicate_notices', 0)} duplicate notices, "
        f"{run.get('duplicate_ledger', 0)} duplicate ledger posts, "
        f"{run.get('kills', 0)} chaos kills, "
        f"{'idempotent completion' if run.get('idempotent') else 'NOT idempotent'}"
    )


def render(summary: dict, dest: Path) -> None:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    notice = html.escape(
        str(summary.get("notice") or "FICTIONAL DATA. Invented for the A6 lab. No real personal data.")
    )
    naive = summary.get("naive") or {}
    durable = summary.get("durable") or {}
    page = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>A6 memory and durability report</title></head>
<body>
  <h1>Memory, state and durability — naive working memory vs a durable reducer</h1>
  <p><strong>{notice}</strong></p>
  <p>Task: <code>{html.escape(str(summary.get('task') or ''))}</code>.
     The agent is a stateless reducer. Launch, pause and resume go through a simple snapshot API.
     Chaos kills discard working memory mid-task; only a durable checkpoint survives.</p>

  <h2>Three kinds of state</h2>
  <p>Working memory is the in-process scratch pad and dies with the process.
     Long-term memory is a preference store with failure modes (stale, missing, conflicting);
     it is a hint, never business truth. Business state (ticket status and the ledger) and
     the execution checkpoint belong in one snapshot so a resume cannot post a notice the
     ledger does not know about. Side effects go in a stable-id outbox so a replay is
     idempotent.</p>

  <h2>Comparison</h2>
  <table border="1" cellpadding="6">
    <thead>
      <tr><th>strategy</th><th>correct</th><th>completed</th><th>duplicate notices</th>
          <th>duplicate ledger</th><th>chaos kills</th><th>idempotent</th></tr>
    </thead>
    <tbody>
      <tr>
        <td>naive (working memory only)</td>
        <td>{naive.get('correct', 0)}/{naive.get('total', 0)}</td>
        <td>{naive.get('completed', 0)}</td>
        <td>{naive.get('duplicate_notices', 0)}</td>
        <td>{naive.get('duplicate_ledger', 0)}</td>
        <td>{naive.get('kills', 0)}</td>
        <td>{'yes' if naive.get('idempotent') else 'no'}</td>
      </tr>
      <tr>
        <td>durable (checkpoint + outbox)</td>
        <td>{durable.get('correct', 0)}/{durable.get('total', 0)}</td>
        <td>{durable.get('completed', 0)}</td>
        <td>{durable.get('duplicate_notices', 0)}</td>
        <td>{durable.get('duplicate_ledger', 0)}</td>
        <td>{durable.get('kills', 0)}</td>
        <td>{'yes' if durable.get('idempotent') else 'no'}</td>
      </tr>
    </tbody>
  </table>
  <p>Naive: {_line(naive)}. Durable: {_line(durable)}.</p>

  <h2>Durable tickets</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>ticket</th><th>expected channel</th><th>got</th><th>notices</th><th>ledger</th><th>ok</th></tr></thead>
    <tbody>
      {_rows(durable)}
    </tbody>
  </table>

  <h2>Naive tickets</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>ticket</th><th>expected channel</th><th>got</th><th>notices</th><th>ledger</th><th>ok</th></tr></thead>
    <tbody>
      {_rows(naive)}
    </tbody>
  </table>

  <h2>Trade-offs</h2>
  <p>A durable snapshot costs a write per step. Skipping it is cheaper until the first chaos
     kill, which is when the naive policy duplicates every notice it already sent and applies
     stale long-term memory as if it were an official instruction. Keep long-term memory out
     of the business ledger; unify the execution checkpoint with business state and the outbox
     in one pause() snapshot.</p>
</body>
</html>
"""
    dest.write_text(page, encoding="utf-8")
