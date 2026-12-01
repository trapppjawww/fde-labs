# lab-0 changelog

Last verified: 2026-12-01, locally (recorded mode, Python 3.13 on the build box, gitleaks 8.30.1). GitHub Actions run pending: the CI workflow is not pushed yet.

## lab-0-v1 — 2026-12-01
- First release: L-min (L.1–L.4) starter.
- `run.py` first call through labkit (recorded / OpenAI / Anthropic / OpenRouter / Gemini / Ollama / LM Studio), logging model, tokens, cost and latency to `runs/runs.jsonl`.
- `drill.py` leak drill with a generated fake key caught by the gitleaks rule in `.gitleaks.toml`.
- `check.py` harness (`--ci` for automatable checks; learner mode adds drill, setup record, first run).
- Seed recording is hand-authored (no live call made); re-record with `LAB_RECORD=1` on any live or local provider.
