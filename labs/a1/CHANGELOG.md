# a1 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13). GitHub Actions run pending (CI workflow not pushed yet).

## a1-v1 — 2026-12-01
- Task: 18 return/refund requests for a fictional store, with gold answers computed by `policy_engine.py`
  (the policy as plain code).
- Seven files, each under 100 lines of plain Python on labkit: augmented LLM (provided worked example), prompt
  chaining, routing, parallelization (voting), orchestrator-workers, evaluator-optimizer, autonomous agent
  (JSON tool protocol, step budget). Plus a bonus row: the chain's extraction step fed into the policy as code.
- `eval.py`: pass rate, calls, tokens, cost at gpt-6-luna rates, median latency per pattern.
- `compare.py` (module L.7): the same eval on two models, written as runs/l7-report.{md,json}.
- `design_review.md`: 5 scenarios, format-checked by `check.py`, graded by the rubric in the README.
- Real recordings on Ollama `qwen2.5:3b` (all patterns) and `qwen2.5:0.5b` (p1, p2), kept apart with
  labkit 1.2 fixture sets.
