# t0-3 · Baseline diagnostic: a REST client with retries (module 0.3)

A timed check (target 90 minutes) of the engineering baseline the rest of the course assumes:
HTTP, retries and timeouts, JSON Schema, Python async, and handling secrets. You build a small
chat client that works against **both** OpenAI-compatible and Anthropic APIs. A local mock server
injects 429s, 5xx, timeouts and bad bodies. No key, no network, $0.

| | |
|---|---|
| Version | `t0-3-v2` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | 90 min target |
| Cost | $0 |

## Steps

```bash
python diagnostic.py start        # start the clock
$EDITOR starter/client.py         # the docstring is the spec; tests/test_client.py is the contract
python diagnostic.py grade        # per-skill result + remediation links for gaps
python check.py                   # pass/fail
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python try_live.py   # optional: your client vs labkit, for real
```

Failing items unlock remediation, not a block. TypeScript async, SQL, git and Docker are covered by the
quiz on the 0.3 page of the site.

## Files

`starter/client.py` (yours) · `solution/client.py` (reference; CI runs it) · `mock_server.py` ·
`schema.py` + `schemas/` (tiny JSON Schema validator, provided) · `diagnostic.py` · `try_live.py` · `check.py`
