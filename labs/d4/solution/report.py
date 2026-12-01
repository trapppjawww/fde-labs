"""A before-and-after report a stakeholder can read."""

from __future__ import annotations

import html
from pathlib import Path

from accounting import CHEAP, EXPENSIVE, price_row
from tools import LATENCY_NOTE


def render(summary: dict, dest: Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    before, after = summary["before"], summary["after"]
    cut = summary["cost_cut"]
    drop = after["score"]["pass_rate"] >= before["score"]["pass_rate"]
    decision = "SHIP" if summary["ok"] else "DO NOT SHIP"
    cheap = price_row(CHEAP)
    terra = price_row(EXPENSIVE)
    dest.write_text(_html(
        decision=decision,
        before=before,
        after=after,
        cut=cut,
        drop=drop,
        cheap=cheap,
        terra=terra,
        pricing_updated=summary.get("pricing_updated", "2026-12-01"),
        note=LATENCY_NOTE,
        source=summary.get("task_file", "tasks.json"),
    ), encoding="utf-8")
    return dest


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def _usd(x: float) -> str:
    return f"${x:.6f}"


def _html(*, decision, before, after, cut, drop, cheap, terra, pricing_updated, note, source) -> str:
    b, a = before, after
    quality = "no quality drop" if drop else "quality dropped — do not ship on cost alone"
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>D4 cost and latency report — {html.escape(decision)}</title>
<style>
  body {{ font-family: Georgia, serif; max-width: 42rem; margin: 2rem auto; line-height: 1.45; color: #111; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border-bottom: 1px solid #ddd; text-align: left; padding: 0.4rem 0.5rem; }}
  .ship {{ color: #0a4; font-weight: bold; }}
  .block {{ color: #a20; font-weight: bold; }}
  .note {{ background: #f4f1ea; padding: 0.75rem 1rem; }}
</style>
</head>
<body>
<h1>Before-and-after report</h1>
<p>Inkwell Office support agent. Eval set: {html.escape(str(source))},
n={b['score']['n']}. Decision: <span class="{'ship' if decision == 'SHIP' else 'block'}">{decision}</span>.</p>

<table>
  <thead><tr><th></th><th>Before (always {html.escape(EXPENSIVE)}, no cache, serial tools)</th><th>After (cache + cascade + parallel tools)</th></tr></thead>
  <tbody>
    <tr><td>Pass rate</td><td>{b['score']['passes']}/{b['score']['n']} ({_pct(b['score']['pass_rate'])})</td>
        <td>{a['score']['passes']}/{a['score']['n']} ({_pct(a['score']['pass_rate'])})</td></tr>
    <tr><td>Cost (USD)</td><td>{_usd(b['cost_usd'])}</td><td>{_usd(a['cost_usd'])}</td></tr>
    <tr><td>Cost cut</td><td colspan="2">{_pct(cut)} (target: at least 50%)</td></tr>
    <tr><td>Wall time</td><td>{b['latency_ms']:.1f} ms</td><td>{a['latency_ms']:.1f} ms</td></tr>
  </tbody>
</table>

<p>{quality}. Cache hits: {a.get('cache_hits', 0)}. Cheap ({html.escape(CHEAP)}) calls: {a.get('cheap_calls', 0)}.
Expensive ({html.escape(EXPENSIVE)}) calls: {a.get('expensive_calls', 0)}.</p>

<h2>Where the money numbers come from</h2>
<p>Every model call is priced from this lab's <code>pricing.json</code> (Research, updated {html.escape(pricing_updated)}),
USD per 1M tokens, standard on-demand tier:</p>
<ul>
  <li>{html.escape(CHEAP)}: input ${cheap['input_per_mtok']}, output ${cheap['output_per_mtok']}</li>
  <li>{html.escape(EXPENSIVE)}: input ${terra['input_per_mtok']}, output ${terra['output_per_mtok']}</li>
</ul>
<p>Token counts use the lab's chars/4 envelope (the same approximation labkit uses for a pre-flight check),
so the dollar figures stay reproducible. Actual spend on the graded path is $0 — no live provider was called.
A cache hit is billed at $0 because the model is not called. This file does not invent a cached-input rate;
pricing.json does not list one.</p>

<h2>Latency</h2>
<p>All wall times are <strong>{html.escape(note)}</strong>. Tool lookups sleep 80 ms to stand in for I/O,
which is why parallel tool calls and cache hits show up in the totals. These numbers are not a hosted-API
latency and should not be quoted as one.</p>

<h2>Decision</h2>
<p>SHIP only when the cost cut is at least 50% <em>and</em> the after pass rate is at least the before pass rate.
Anything else is DO NOT SHIP.</p>
</body></html>
"""
