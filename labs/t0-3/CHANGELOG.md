# t0-3 changelog

Last verified: 2026-12-01, locally (mock server; Python 3.13). GitHub Actions run pending (CI workflow not pushed yet).

## Unreleased
- `.gitleaks.toml`: the fixture request-hash allowance also covers fixture sets (`fixtures/<set>/`).
- labkit 1.2.0 vendored: `labkit.Budget`, fixture sets (`LAB_FIXTURE_SET`), `LAB_RECORD=missing`, recorded latency kept. No change to this lab's behaviour.
- `.gitleaks.toml`: allow the fixture request-hash `"key"` line (false positive as a generic API key).
  No change to the lab itself; `t0-3-v1` remains current.

## t0-3-v1 — 2026-12-01
- Timed (90 min) diagnostic: build `starter/client.py`, a chat client for OpenAI-compatible and Anthropic APIs.
- 12 graded tests against a local fault-injecting mock server: request shapes, retry on 429/5xx/timeout,
  no retry on 4xx, exponential backoff, Retry-After, JSON Schema validation, async with a concurrency cap, no key in errors.
- `diagnostic.py grade` reports gaps per skill with remediation links. Nothing is blocked.
- `try_live.py` compares your client with labkit on a real endpoint (Ollama for $0).
