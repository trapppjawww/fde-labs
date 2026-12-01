# lab-0 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13; gitleaks 8.30.1). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## v4 — 2026-12-01

- L.1 now leads with a **public** copy as the main path. Repo push protection must be turned on
  explicitly (it is off by default even on public repos). Forks must enable Actions. gitleaks stays
  the second layer. A private copy remains an alternative (on GitHub Free, the local hook is then
  the main guard). SETUP_RECORD and the README match that order.

## Unreleased
- `.devcontainer/`: image pinned by digest (`python:1-3.12-bookworm@sha256:7876…ff39`), gitleaks download checked against its published SHA-256, `FDE_DEVCONTAINER=1` and a post-create marker for the L.5 check. No change to the lab.
- README: version line now matches the current tag.

## lab-0-v3 — 2026-12-01
- labkit 1.3.0 vendored. Live runs only; recorded mode and grading are unchanged.
  - Reasoning effort now comes from `labkit/reasoning.json`, per route and model, in each API's own field: OpenAI `reasoning_effort` (Chat) / `reasoning.effort` (Responses), Anthropic `output_config.effort` plus `thinking` (Haiku `disabled`, Sonnet `between_tools`; never `budget_tokens`), Gemini `thinkingConfig.thinkingLevel`, OpenRouter `reasoning.effort`. Defaults: `low` (Gemini flash-lite: `minimal`, its documented lowest). `none` is refused where reasoning is mandatory; `minimal` is refused for OpenAI. `LAB_REASONING_EFFORT` is now an override and empty by default.
  - Fixes: `temperature` is no longer sent where the model rejects it (Claude Haiku/Sonnet 5.5 always; OpenAI GPT-6 models when effort is not `none`); OpenAI Chat uses `max_completion_tokens`.
  - Reasoning tokens are read (`completion_tokens_details` / `output_tokens_details.reasoning_tokens`, Gemini `thoughtsTokenCount`) and logged with the effort and route; Gemini thought tokens are billed as output.
  - Gemini now uses native `generateContent` by default (`LAB_API=openai` keeps the OpenAI-compatible endpoint).
  - Native tool calling on every route (`tools=`), recorded in fixtures.
  - New `scripts/smoke_models.py` (opt-in live check, one call per model per route; refuses in CI and without `--yes-spend`) and `scripts/measured_cost.py` (averages from your own runs).
- `run.py` prints how many output tokens were hidden reasoning, and the effort sent.
- `pricing.json`: OpenRouter long-context tiers confirmed from `/endpoints` (`pricing.overrides`, strictly above `min_prompt_tokens`): 272,000 for GPT-6 Luna / GPT-6.1 Terra, 100,000 for Claude Haiku 5.5, none for Sonnet 5.5. OpenRouter fee noted as 5.5% with a $0.80 minimum.
- `.gitleaks.toml`: the fixture request-hash allowance also covers fixture sets (`fixtures/<set>/`).
- labkit 1.2.0 (included here): `labkit.Budget`, fixture sets (`LAB_FIXTURE_SET`), `LAB_RECORD=missing`, recorded latency kept.
- `.gitleaks.toml`: allow the fixture request-hash `"key"` line (false positive as a generic API key).

## lab-0-v2 — 2026-12-01
- Price table filled from providers' live pricing pages (2026-12-01), incl. long-context tiers; note that hidden reasoning tokens are billed; `LAB_REASONING_EFFORT=low` by default.
- labkit 1.1: provider-specific spend-stop messages (OpenAI 429 `project_spend_limit_exceeded`, Anthropic 400 own limit / 429 `enforced_spend_limit_reached`, OpenRouter 402/403 by `limit_source`, Gemini 402 / 429 `RESOURCE_EXHAUSTED`); repeated samples and temperature in recordings.
- SETUP_RECORD: GitHub items for both public and private copies (push protection must be turned on explicitly; Actions must be enabled on forks); paid-key confirmations corrected (expiry where offered; Gemini has none; prepaid with auto-reload off).

## lab-0-v1 — 2026-12-01
- First release: L-min (L.1–L.4) starter.
- `run.py` first call through labkit (recorded / OpenAI / Anthropic / OpenRouter / Gemini / Ollama / LM Studio), logging model, tokens, cost and latency to `runs/runs.jsonl`.
- `drill.py` leak drill with a generated fake key caught by the gitleaks rule in `.gitleaks.toml`.
- `check.py` harness (`--ci` for automatable checks; learner mode adds drill, setup record, first run).
- Seed recording is hand-authored (no live call made); re-record with `LAB_RECORD=1` on any live or local provider.
