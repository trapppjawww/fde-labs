from __future__ import annotations

import html
from pathlib import Path


def _rows(summary: dict, key: str) -> str:
    run = summary.get(key) or {}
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


def _stats(run: dict) -> str:
    return (
        f"{run.get('successes', 0)}/{run.get('total', 0)} checkpoints, "
        f"{run.get('tokens_used', 0)} lab tokens of {run.get('token_budget', 0)} "
        f"({'under budget' if run.get('under_budget') else 'OVER budget'})"
    )


def render(summary: dict, dest: Path) -> None:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    notice = html.escape(str(summary.get("notice") or "FICTIONAL DATA. Invented for the A4 lab. No real personal data."))
    naive = summary.get("naive") or {}
    budgeted = summary.get("budgeted") or {}
    page = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>A4 context-budget report</title></head>
<body>
  <h1>Context engineering — naive history vs compaction plus notes</h1>
  <p><strong>{notice}</strong></p>
  <p>Task: <code>{html.escape(str(summary.get('task') or ''))}</code>.
     Lab tokens are four characters, rounded up. The same counter enforces the budget.</p>

  <h2>Attention budget</h2>
  <p>The context window is a finite attention budget, not a junk drawer. The naive run appends every
     tool body and a long system preamble. The budgeted run uses a short, stable system prefix
     (cache-friendly, append-only), just-in-time search teasers, structured notes, and compaction
     of raw bodies once a fact is recorded.</p>

  <h2>Comparison</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>strategy</th><th>success</th><th>lab tokens</th><th>under budget</th><th>stopped</th></tr></thead>
    <tbody>
      <tr><td>naive history</td><td>{naive.get('successes', 0)}/{naive.get('total', 0)}</td>
          <td>{naive.get('tokens_used', 0)}</td><td>{'yes' if naive.get('under_budget') else 'no'}</td>
          <td>{html.escape(str(naive.get('stopped') or 'completed'))}</td></tr>
      <tr><td>compaction plus notes</td><td>{budgeted.get('successes', 0)}/{budgeted.get('total', 0)}</td>
          <td>{budgeted.get('tokens_used', 0)}</td><td>{'yes' if budgeted.get('under_budget') else 'no'}</td>
          <td>{html.escape(str(budgeted.get('stopped') or 'completed'))}</td></tr>
    </tbody>
  </table>
  <p>Naive: {_stats(naive)}. Budgeted: {_stats(budgeted)}.</p>

  <h2>What we kept in notes</h2>
  <p>Errors stay in the notes so the agent can recover (a failed read, a draft that must not win).
     Official facts are copied with their source ids; raw bodies are then dropped from the prompt.</p>
  <pre>{html.escape(str(budgeted.get('notes') or ''))}</pre>

  <h2>Budgeted checkpoints</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>id</th><th>question</th><th>expected</th><th>got</th><th>ok</th></tr></thead>
    <tbody>
      {_rows(summary, 'budgeted')}
    </tbody>
  </table>

  <h2>Naive checkpoints</h2>
  <table border="1" cellpadding="6">
    <thead><tr><th>id</th><th>question</th><th>expected</th><th>got</th><th>ok</th></tr></thead>
    <tbody>
      {_rows(summary, 'naive')}
    </tbody>
  </table>

  <h2>Trade-offs</h2>
  <p>Compaction plus notes spends a little work on each turn to stay under the budget, and it can
     drop a fact if the note is sloppy. Naive history is simpler and then fails the later
     checkpoints when the window is full. Sub-agents would isolate a research trace the same way
     notes do, at a higher token cost. We kept one agent and a note file.</p>
  <p>All people, companies, emails and figures above are fictional. No real personal data.</p>
</body>
</html>
"""
    dest.write_text(page, encoding="utf-8")
