# Oakmere plant constraints (practice)

FICTIONAL DATA. Invented for the E3 lab. No real personal data.

Oakmere Manufacturing wants the Inkwell order-status assistant **inside the plant network**.

Constraints they will not relax:

- **Air-gapped.** No internet, no hosted model, no call to `api.hosted-llm.example` or `api.inkwell-cloud.example`. The allowlist is loopback only (`127.0.0.1`).
- **On-prem model.** A small OpenAI-compatible gateway will be provided on loopback. Point the frozen agent at it.
- **Legacy ERP.** There is no JSON get-by-id. The plant drops a full XML export (`GET /export`). Tags, status words and date formats are in this site's `profile.json`.
- **Change control.** You may not edit `cloud/`, `runtime/` or `data/`. Put the adapter next to the agent. Do not fork `cloud/agent.py` for Oakmere.

Use the profile's field map. A second plant will not use `<Order>` / `<Due>` tags — hard-coding Oakmere is the octopus.
