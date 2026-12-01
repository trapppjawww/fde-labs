# t0-2 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13). GitHub Actions run pending (CI workflow not pushed yet).

## Unreleased
- `.gitleaks.toml`: the fixture request-hash allowance also covers fixture sets (`fixtures/<set>/`).
- labkit 1.2.0 vendored: `labkit.Budget`, fixture sets (`LAB_FIXTURE_SET`), `LAB_RECORD=missing`, recorded latency kept. No change to this lab's behaviour.

## t0-2-v2 — 2026-12-01
- Fix: the secret scan flagged the recorded fixtures' `"key"` field (a request hash, not a secret) as a
  generic API key, so committing a fresh copy of this lab with the pre-commit hook failed. `.gitleaks.toml`
  now allows exactly that line in `fixtures/*.json`. The leak drill is still caught.

## t0-2-v1 — 2026-12-01
- Ticket-triage task: 30 labelled dev cases + 10 held-out cases, strict JSON output contract.
- `eval.py`: pass / format / category / urgent rates, `--compare` lift, `--failures`.
- Real recordings on Ollama `qwen2.5:3b` (temperature 0): brittle v0 = 0% pass (no JSON at all);
  reference v1 = 90% dev, 80% holdout.
- Assessment: your prompt must reach 70% pass on the holdout set.
