# lab-0 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13; gitleaks 8.30.1). GitHub Actions run pending: the CI workflow is not pushed yet.

## Unreleased
- `.gitleaks.toml`: the fixture request-hash allowance also covers fixture sets (`fixtures/<set>/`).
- labkit 1.2.0 vendored: `labkit.Budget`, fixture sets (`LAB_FIXTURE_SET`), `LAB_RECORD=missing`, recorded latency kept. No change to this lab's behaviour.
- `.gitleaks.toml`: allow the fixture request-hash `"key"` line (false positive as a generic API key).
  No change to the lab itself; `lab-0-v2` remains current.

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
