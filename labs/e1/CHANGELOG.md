# e1 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13; gitleaks 8.30.1). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## e1-v1 — 2026-12-01
- First release: module E1 (integrations and connectors).
- `mocks/`: local Zendesk-style helpdesk and Salesforce-style CRM APIs with scripted faults: 429 + Retry-After, 503, slow responses, lost responses (the write happened, the reply didn't arrive), expiring OAuth tokens (401 INVALID_SESSION_ID), the daily API limit (403 REQUEST_LIMIT_EXCEEDED), and a pagination link to a foreign host. Credentials are random per run.
- `docs/`: vendor docs that are wrong in four places (pagination, requester field, external ID field name, upsert response).
- `starter/`: a connector and sync job written straight from the docs. `solution/`: the reference.
- Assessment: 58 tests, a docs-errata table, and five sealed fault plans (no duplicates, nothing missing, stop at the daily limit, never follow a foreign link, no secrets in logs).
- Step 5 (`agent.py`): the connector behind two read-only tools. Recorded on Ollama `qwen2.5:3b`: 6/6. An earlier tool version that showed raw CRM ids instead of case numbers scored 4/6 on the same model.
