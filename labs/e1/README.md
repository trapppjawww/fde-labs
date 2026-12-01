# e1 · Integrations: a connector that survives real APIs (module E1)

A support team wants every escalated helpdesk ticket to show up as a Case in their CRM. You get two
APIs (a Zendesk-style helpdesk and a Salesforce-style CRM, both mocked locally), their vendor docs,
and a first connector written straight from those docs. It works on a good day. The real APIs
throttle, time out, lose responses after writing, expire tokens, run out of daily quota, and
disagree with their docs in four places. Make the sync correct under all of it: every open
escalation gets **exactly one** case, a rerun changes nothing, and no secret lands in a log.

| | |
|---|---|
| Version | `e1-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~4 h |
| Cost | $0. The connector never calls a model; the mocks run on 127.0.0.1. Step 5 (the agent) replays recordings, or runs on Ollama ($0) or a live key (about 12 calls, well under $0.01) |

## Steps

```bash
cp .env.example .env
python run.py --target solution             # 1. the reference: one sync, every request listed ($0)
python run.py                               # 2. YOUR connector (starts as the docs-driven version): watch what's missing
python run.py --plan "slow and lossy"       #    the same under one of data/faults_dev.json's fault plans
$EDITOR starter/connector.py starter/sync.py   # 3. fix it (the TODO list at the top of connector.py)
$EDITOR starter/docs_errata.md              #    every place the docs are wrong, and how you found out
python -m unittest discover -s tests        #    58 tests, all local
python agent.py --show                      # 4-5. your connector behind two tools for a model (recorded)
python check.py
```

`run.py` prints every request each mock received, with its status, so you can see a retry, a
duplicate POST or a missing page directly. The mocks generate new random credentials on each run
and pass them to your connector; there's nothing to configure. Against a real customer system the
same values would come from the environment (`E1_HELPDESK_URL`, `E1_HELPDESK_TOKEN`, `E1_CRM_URL`,
`E1_CRM_CLIENT_ID`, `E1_CRM_CLIENT_SECRET` in your gitignored `.env`), for a dedicated integration
user with only the permissions the sync needs.

## What the mocks do (see `mocks/server.py`)

| Fault | What happens | The right response |
|---|---|---|
| `429` | Too Many Requests with `Retry-After: <seconds>` (as Zendesk documents) | wait exactly that, then retry |
| `503` | temporarily unavailable, nothing processed | retry with capped exponential backoff and jitter |
| `slow` | the reply arrives after your timeout; nothing was written yet | time out, retry a safe request |
| `lost_response` | the write **happened**, then the reply was lost | only retry writes that are idempotent: an upsert by external ID, a PUT, or an `Idempotency-Key` |
| `expire_token` | the CRM token stops working: `401 INVALID_SESSION_ID` | get a new token (client credentials has no refresh token) and retry once |
| `limit_exceeded` | `403 REQUEST_LIMIT_EXCEEDED`: the org's daily quota is gone | stop at once, report it, let the next run finish |
| `foreign_next` | the page's `links.next` points at a different host | refuse: never send your token to a host you didn't configure |

## Assessment

`python check.py` grades `starter/`:
- the tests in `tests/` (HTTP client rules, the two clients, the sync job end to end under faults);
- `starter/docs_errata.md`: at least four rows covering the four real differences;
- five **sealed** fault plans in `data/faults_holdout.json` (same fault types as the practice plans,
  different places and combinations; don't tune to them): no duplicate cases or contacts, nothing
  missing, every field right, exactly one request after the daily limit and a report that says so,
  no request to the foreign host, and no secret in your request log.

## Reference results

- The reference passes all 58 tests and all five sealed plans (`python check.py --ci`).
- The docs-driven starter passes 39 of 58 tests and one of the five sealed plans (the foreign-link one, only
  because it never follows a link). With no faults at all it reports "synced 0, skipped 5": it reads 10 of 23
  tickets (the documented pagination), finds no `requester_email`, looks accounts up by a field that doesn't
  exist, and treats the resulting 404s as "no account". Nothing errors; the job just quietly does nothing.
- Step 5, recorded on Ollama `qwen2.5:3b` (local, $0): **6/6** questions answered from the
  reference connector, including saying "the CRM's daily limit is used up" instead of guessing.
  The first version of the helpdesk tool showed raw CRM record ids instead of case numbers, and the
  same model got 4/6: it reported the id as the case number, and gave the helpdesk priority where the
  CRM's was asked. That's A2's rule (return what the model needs, not internal ids) showing up in an
  integration. These are local-model results only.

## Files

| File | What it is |
|---|---|
| `docs/HELPDESK_API.md`, `docs/CRM_API.md` | the vendor docs (wrong in four places, on purpose) |
| `starter/connector.py`, `starter/sync.py`, `starter/docs_errata.md` | your work |
| `solution/` | the reference connector, sync and errata; read after you've tried |
| `mocks/server.py`, `mocks/data.py` | the two mock APIs and their data; `mocks/grade.py` checks the final state |
| `run.py` | one sync against the mocks, with the full request log |
| `agent_tools.py`, `agent.py`, `data/agent_tasks.jsonl` | step 5: the connector behind two read-only tools |
| `data/faults_dev.json` / `data/faults_holdout.json` | practice fault plans / the sealed graded ones |
| `check.py`, `errata.py` | the harness |
| `labkit/`, `scripts/`, `.devcontainer/` | shared course pieces (provider adapter, smoke and cost scripts, pinned container) |

## Sources

- Zendesk: rate limits (429 + `Retry-After`), cursor pagination (`page[size]`, `meta.has_more`, `links.next`),
  and `Idempotency-Key` on ticket creation (keys expire after two hours; same key with a different body is a 400).
- Salesforce: OAuth 2.0 client credentials flow (no refresh token; runs as an integration user), upsert by
  external ID (201 created / 200 updated since API v46.0; 204 before), `401 INVALID_SESSION_ID`,
  `403 REQUEST_LIMIT_EXCEEDED`, `Sforce-Limit-Info`.
- The mocks copy those behaviours; they are not the real products, and no real account is involved.
