# t0-3 changelog

Last verified: 2026-12-01, locally (mock server; Python 3.13). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- `.devcontainer/`: image pinned by digest (`python:1-3.12-bookworm@sha256:7876…ff39`), gitleaks download checked against its published SHA-256, `FDE_DEVCONTAINER=1` and a post-create marker for the L.5 check. No change to the lab.
- README: version line now matches the current tag.

## t0-3-v2 — 2026-12-01
- labkit 1.3.0 vendored. Live runs only; recorded mode and grading are unchanged.
  - Reasoning effort now comes from `labkit/reasoning.json`, per route and model, in each API's own field: OpenAI `reasoning_effort` (Chat) / `reasoning.effort` (Responses), Anthropic `output_config.effort` plus `thinking` (Haiku `disabled`, Sonnet `between_tools`; never `budget_tokens`), Gemini `thinkingConfig.thinkingLevel`, OpenRouter `reasoning.effort`. Defaults: `low` (Gemini flash-lite: `minimal`, its documented lowest). `none` is refused where reasoning is mandatory; `minimal` is refused for OpenAI. `LAB_REASONING_EFFORT` is now an override and empty by default.
  - Fixes: `temperature` is no longer sent where the model rejects it (Claude Haiku/Sonnet 5.5 always; OpenAI GPT-6 models when effort is not `none`); OpenAI Chat uses `max_completion_tokens`.
  - Reasoning tokens are read (`completion_tokens_details` / `output_tokens_details.reasoning_tokens`, Gemini `thoughtsTokenCount`) and logged with the effort and route; Gemini thought tokens are billed as output.
  - Gemini now uses native `generateContent` by default (`LAB_API=openai` keeps the OpenAI-compatible endpoint).
  - Native tool calling on every route (`tools=`), recorded in fixtures.
  - New `scripts/smoke_models.py` (opt-in live check, one call per model per route; refuses in CI and without `--yes-spend`) and `scripts/measured_cost.py` (averages from your own runs).
- `pricing.json`: OpenRouter long-context tiers confirmed from `/endpoints` (`pricing.overrides`, strictly above `min_prompt_tokens`): 272,000 for GPT-6 Luna / GPT-6.1 Terra, 100,000 for Claude Haiku 5.5, none for Sonnet 5.5. OpenRouter fee noted as 5.5% with a $0.80 minimum.
- `.gitleaks.toml`: the fixture request-hash allowance also covers fixture sets (`fixtures/<set>/`).
- labkit 1.2.0 (included here): `labkit.Budget`, fixture sets (`LAB_FIXTURE_SET`), `LAB_RECORD=missing`, recorded latency kept.
- `.gitleaks.toml`: allow the fixture request-hash `"key"` line (false positive as a generic API key).

## t0-3-v1 — 2026-12-01
- Timed (90 min) diagnostic: build `starter/client.py`, a chat client for OpenAI-compatible and Anthropic APIs.
- 12 graded tests against a local fault-injecting mock server: request shapes, retry on 429/5xx/timeout,
  no retry on 4xx, exponential backoff, Retry-After, JSON Schema validation, async with a concurrency cap, no key in errors.
- `diagnostic.py grade` reports gaps per skill with remediation links. Nothing is blocked.
- `try_live.py` compares your client with labkit on a real endpoint (Ollama for $0).
