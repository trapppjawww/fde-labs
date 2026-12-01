# a1 · Workflows vs agents: six patterns, one task, one table (modules A1 and L.7)

A fictional outdoor store gets return requests. Answer each with `{"eligible": ..., "refund_usd": ...}`
following a one-page policy. You build the six patterns from Anthropic's "Building effective agents"
in plain Python (each file under 100 lines, no framework), run them on the same 18 cases, and
defend which one you'd ship.

| | |
|---|---|
| Version | `a1-v2` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~4 h |
| Cost | $0 recorded or local. Live: about 350 calls for everything, roughly $0.02-0.05 on gpt-6-luna at low effort |

## Steps

```bash
cp .env.example .env
python eval.py --target solution          # 1. the reference table, replayed from real runs ($0)
python eval.py --target solution --patterns p1 --show   # read p1 and its failures: the worked example
$EDITOR starter/p2_chain.py ...           # 2. build p2-p7 (the docstrings are the spec)
python -m unittest tests.test_patterns    #    control-flow contracts with a scripted fake model, instant
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py   # 3. YOUR patterns on a real model ($0 locally)
$EDITOR starter/design_review.md          # 4. pick a pattern for 5 scenarios, with numbers
python check.py
python compare.py --a ollama:qwen2.5:3b --b <hosted>:<model> --decision "..."   # 5. optional: module L.7
```

Your patterns need a live or local model, because recordings only exist for the reference prompts.
The $0 route is Ollama (module L.7) or an OpenRouter `:free` model (module L.3). p1 is provided and
identical to the reference, so it also replays in recorded mode.

## Reference table (recorded, qwen2.5:3b on an 8-core CPU, no GPU)

| pattern | pass | calls/case | tokens/case | $ per 1k cases (gpt-6-luna) | median latency |
|---|---|---|---|---|---|
| p1 augmented LLM (baseline) | 27.8% | 1.0 | 567 | $0.08 | 3.67 s |
| p2 prompt chaining | 5.6% | 1.89 | 704 | $0.09 | 2.25 s |
| p3 routing | 11.1% | 2.0 | 568 | $0.07 | 1.72 s |
| p4 parallelization (3 votes) | 11.1% | 3.0 | 1682 | $0.23 | 7.94 s |
| p5 orchestrator-workers | 16.7% | 1.61 | 515 | $0.06 | 0.49 s |
| p6 evaluator-optimizer | 27.8% | 4.61 | 3166 | $0.43 | 16.01 s |
| p7 autonomous agent | 16.7% | 4.89 | 2064 | $0.26 | 6.96 s |
| p2+code chain step 1 + policy as code (bonus) | 77.8% | 1.0 | 249 | $0.03 | 1.07 s |

A 3B local model is weak at multi-rule reasoning, so every LLM-decides pattern scores low here.
Its extraction step feeding plain code scores 77.8% for a third of the baseline's tokens. Hosted
small models score much higher on the LLM rows. Run them and see whether the ranking changes.
Locally, Ollama served "parallel" calls one after another, so p4 and p5 show no parallel speed-up.

## Design review rubric (5 scenarios, each scored 0-2 per line, pass = 14/20)

1. **Fit:** the pattern matches the scenario's shape (fixed steps, known categories, unknown subtasks, checkable criteria, open-ended path).
2. **Simplest first:** a simpler option is named, and the reason it's not enough is concrete.
3. **Evidence:** numbers (pass rate, calls, tokens, $, latency) from your table or worked estimates.
4. **Trade-off:** cost and latency at the scenario's volume, not just quality.
5. **Guardrail:** the main failure mode and how you'd catch or cap it.

`check.py` checks the format only. Reference answers are in `solution/design_review.md`; read them after you write yours.

## Files

`starter/` (yours: p1 provided, p2-p7 TODO, design_review.md) · `solution/` (reference; CI runs it) ·
`common.py` (llm(), parallel(), tools, parser) · `policy_engine.py` (the policy as code; computes the gold) ·
`data/` (policy, orders, 18 cases, reference table) · `eval.py` · `compare.py` (L.7) · `fixtures/qwen2.5-3b`,
`fixtures/qwen2.5-0.5b` · `check.py`
