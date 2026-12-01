"""One-page stakeholder dashboard: rates, confidence, and a ship-or-block call."""

from __future__ import annotations

from html import escape

from metrics import customers_affected, wilson


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def render(result: dict, baseline: dict, decision: dict) -> str:
    n = int(result["n"])
    passes = int(result["passes"])
    rate = float(result["pass_rate"])
    lo, hi = (result.get("wilson95") or list(wilson(passes, n)))
    b_n = int(baseline.get("n") or n)
    b_p = int(baseline.get("passes") or 0)
    b_rate = float(baseline.get("pass_rate") or 0)
    extra_wrong = customers_affected(rate, b_rate, n)
    blocked = bool(decision.get("block"))
    verdict = "Blocked — do not ship this change" if blocked else "Passed — within the agreed drop limit"
    # Business wording: extra wrong answers on this golden set, framed as customers.
    if extra_wrong > 0.5:
        business = (
            f"On {n} typical return questions, the new configuration gets {passes} right ({_pct(rate)}, "
            f"95% CI {_pct(lo)}–{_pct(hi)}) versus {b_p}/{b_n} ({_pct(b_rate)}) on main. "
            f"That is about {extra_wrong:.0f} more customers per {n} who would get a wrong answer. {verdict}."
        )
    elif extra_wrong < -0.5:
        business = (
            f"On {n} typical return questions, the new configuration gets {passes} right ({_pct(rate)}, "
            f"95% CI {_pct(lo)}–{_pct(hi)}) versus {b_p}/{b_n} ({_pct(b_rate)}) on main. "
            f"About {abs(extra_wrong):.0f} fewer customers per {n} would get a wrong answer. {verdict}."
        )
    else:
        business = (
            f"On {n} typical return questions, the new configuration matches main at {passes}/{n} "
            f"({_pct(rate)}, 95% CI {_pct(lo)}–{_pct(hi)}). {verdict}."
        )
    cfg = result.get("config") or {}
    kinds = result.get("by_kind") or {}
    fails = result.get("failed_checks") or {}
    kind_rows = "".join(
        f"<tr><td>{escape(str(k))}</td><td>{v['passes']}/{v['n']}</td></tr>"
        for k, v in kinds.items()
    )
    fail_rows = "".join(
        f"<tr><td>{escape(str(k))}</td><td>{int(v)}</td></tr>" for k, v in fails.items()
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Returns-agent eval gate</title>
  <style>
    body {{ font-family: Georgia, serif; max-width: 40rem; margin: 2rem auto; line-height: 1.45; color: #111; }}
    h1 {{ font-size: 1.4rem; }}
    .verdict {{ padding: 0.75rem 1rem; border-radius: 4px; font-weight: 600; }}
    .block {{ background: #fdecea; }}
    .pass {{ background: #e6f4ea; }}
    table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
    th, td {{ text-align: left; padding: 0.3rem 0.5rem; border-bottom: 1px solid #ddd; }}
    .muted {{ color: #444; font-size: 0.95rem; }}
  </style>
</head>
<body>
  <h1>Returns-agent quality gate</h1>
  <p class="verdict {'block' if blocked else 'pass'}">{escape(verdict)}</p>
  <p>{escape(business)}</p>
  <h2>The change</h2>
  <p class="muted">Experiment <code>{escape(str(cfg.get('id','')))}</code> · prompt <code>{escape(str(cfg.get('prompt','')))}</code> · model <code>{escape(str(cfg.get('model','')))}</code> · outputs <code>{escape(str(cfg.get('outputs','')))}</code></p>
  <h2>Numbers stakeholders asked for</h2>
  <table>
    <tr><th></th><th>This change</th><th>Baseline (main)</th></tr>
    <tr><td>Pass rate</td><td>{_pct(rate)} ({passes}/{n})</td><td>{_pct(b_rate)} ({b_p}/{b_n})</td></tr>
    <tr><td>Sample size</td><td>n={n}</td><td>n={b_n}</td></tr>
    <tr><td>95% Wilson CI</td><td>{_pct(lo)}–{_pct(hi)}</td><td>—</td></tr>
    <tr><td>Cost</td><td>$0 (recorded / code checks; no live model)</td><td>$0</td></tr>
  </table>
  <h2>Where the failures are</h2>
  <table>
    <tr><th>Slice</th><th>Passes</th></tr>
    {kind_rows}
  </table>
  <table>
    <tr><th>Check</th><th>Failures</th></tr>
    {fail_rows}
  </table>
  <p class="muted">Gate reason: {escape(str(decision.get('reason','')))}. This page is the report, not a certificate. Autograding in a fork is for your own feedback only.</p>
</body>
</html>
"""
