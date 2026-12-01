# t0-2 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13). GitHub Actions run pending (CI workflow not pushed yet).

## t0-2-v1 — 2026-12-01
- Ticket-triage task: 30 labelled dev cases + 10 held-out cases, strict JSON output contract.
- `eval.py`: pass / format / category / urgent rates, `--compare` lift, `--failures`.
- Real recordings on Ollama `qwen2.5:3b` (temperature 0): brittle v0 = 0% pass (no JSON at all);
  reference v1 = 90% dev, 80% holdout.
- Assessment: your prompt must reach 70% pass on the holdout set.
