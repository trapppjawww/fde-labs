# t0-1 · Tokens, cost and sampling (module 0.1)

Build a token and cost calculator, predict what three workloads cost per month, then run one
prompt 20 times at two temperatures and see how much the output moves.

| | |
|---|---|
| Version | `t0-1-v2` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~90 min |
| Cost | $0 recorded or local. Live: 40 tiny calls, well under $0.01 on a small model |

## Steps

```bash
cp .env.example .env              # recorded mode by default
python predict.py                 # 1. predict the three workloads FIRST (writes predictions.json)
$EDITOR starter/costs.py          # 2. implement estimate_tokens, call_cost, monthly_cost
python -m unittest tests.test_costs   # (run from this folder) or just: python check.py
python variance.py                # 3. 20 runs x 2 temperatures (recorded: real Ollama runs)
python check.py                   # all PASS = done
```

Make it yours: set `LAB_PROVIDER=ollama` (or any provider) and `LAB_MODEL`, rerun `variance.py`,
and compare your chart with the recorded one. Add `LAB_RECORD=1` to save your runs as fixtures.

## Files

- `starter/costs.py` – your code (TODOs) · `solution/costs.py` – reference (CI runs it; try first)
- `workloads.json` – the three described workloads and the price table
- `variance.py` – the sampling experiment · `fixtures/` – 2 recordings x 20 runs
- `check.py` – harness (`--ci` grades the reference solution)
