# a1 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- `.devcontainer/`: image pinned by digest (`python:1-3.12-bookworm@sha256:7876…ff39`), gitleaks download checked against its published SHA-256, `FDE_DEVCONTAINER=1` and a post-create marker for the L.5 check. No change to the lab.
- README: version line now matches the current tag.

## a1-v2 — 2026-12-01
- labkit 1.3.0 vendored. Live runs only; recorded mode and grading are unchanged.
  - Reasoning effort now comes from `labkit/reasoning.json`, per route and model, in each API's own field: OpenAI `reasoning_effort` (Chat) / `reasoning.effort` (Responses), Anthropic `output_config.effort` plus `thinking` (Haiku `disabled`, Sonnet `between_tools`; never `budget_tokens`), Gemini `thinkingConfig.thinkingLevel`, OpenRouter `reasoning.effort`. Defaults: `low` (Gemini flash-lite: `minimal`, its documented lowest). `none` is refused where reasoning is mandatory; `minimal` is refused for OpenAI. `LAB_REASONING_EFFORT` is now an override and empty by default.
  - Fixes: `temperature` is no longer sent where the model rejects it (Claude Haiku/Sonnet 5.5 always; OpenAI GPT-6 models when effort is not `none`); OpenAI Chat uses `max_completion_tokens`.
  - Reasoning tokens are read (`completion_tokens_details` / `output_tokens_details.reasoning_tokens`, Gemini `thoughtsTokenCount`) and logged with the effort and route; Gemini thought tokens are billed as output.
  - Gemini now uses native `generateContent` by default (`LAB_API=openai` keeps the OpenAI-compatible endpoint).
  - Native tool calling on every route (`tools=`), recorded in fixtures.
  - New `scripts/smoke_models.py` (opt-in live check, one call per model per route; refuses in CI and without `--yes-spend`) and `scripts/measured_cost.py` (averages from your own runs).
- `pricing.json`: OpenRouter long-context tiers confirmed from `/endpoints` (`pricing.overrides`, strictly above `min_prompt_tokens`): 272,000 for GPT-6 Luna / GPT-6.1 Terra, 100,000 for Claude Haiku 5.5, none for Sonnet 5.5. OpenRouter fee noted as 5.5% with a $0.80 minimum.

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
