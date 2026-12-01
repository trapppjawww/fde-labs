# t0-1 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13). GitHub Actions run pending (CI workflow not pushed yet).

## Unreleased
- `.gitleaks.toml`: the fixture request-hash allowance also covers fixture sets (`fixtures/<set>/`).
- labkit 1.2.0 vendored: `labkit.Budget`, fixture sets (`LAB_FIXTURE_SET`), `LAB_RECORD=missing`, recorded latency kept. No change to this lab's behaviour.
- `.gitleaks.toml`: allow the fixture request-hash `"key"` line (false positive as a generic API key).
  No change to the lab itself; `t0-1-v1` remains current.

## t0-1-v1 — 2026-12-01
- Cost model to build (`starter/costs.py`): token estimate, per-call cost with prompt caching, monthly workload cost.
- Three described workloads + `predict.py` for the predict-within-20% assessment.
- `variance.py`: 20 runs at temperature 0.0 and 1.0, distinct-output count, token spread, SVG chart.
- Recordings are real: Ollama `qwen2.5:3b` on CPU, recorded 2026-12-01 (note: even temperature 0 gave 2 distinct answers in 20).
