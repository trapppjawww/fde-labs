# d3 · Deployment architecture (modules D3 and L.10)

Ship an agent like a service: versioned prompts, a canary, automatic rollback, retries
on a webhook job, and a demo page that keeps the key on the server. The **graded path is
local** — a standard-library HTTP server bound to `127.0.0.1`. You do not need an account,
a container daemon, or a public URL.

L.10, just in time here, is that demo: the page must respond, it must not contain a key,
and a client that asks too often must get `429`. Hosted options (Cloudflare Workers Free,
Vercel Hobby, Fly.io) are documented in the lesson and are not required.

| | |
|---|---|
| Version | `d3-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h (D3) + ~45 min (L.10) |
| Cost | $0. The service, the L.10 probes and the canary drills never call a model. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution --drill holdout   # 1. the reference drill: bad canary, automatic rollback ($0)
python run.py --target solution --l10             #    L.10: URL, no client keys, rate limit
python run.py --target solution                   # 2. browse http://127.0.0.1:<port>/  (Ctrl+C to stop)
python run.py                                     #    YOUR starter: expect a key in the page, no 429, no rollback
$EDITOR starter/limiter.py starter/release.py starter/queue.py starter/auth.py starter/page.py
python -m unittest discover -s tests              #    45 tests, all local
python check.py
```

The server refuses to bind anything other than localhost. Do not change that to ship a
public demo; the harness is the grade, not a hosted URL.

## What the drill is doing

`data/versions/` holds prompts and facts as **versioned files** (`v1`, `v2`, plus two
planted-broken canaries). A `Release` manager sends a configured percent of request ids
to the canary, counts ok/error per lane, and **rolls back** when the canary error rate
crosses a threshold after enough samples. The sealed holdout uses a different broken
version, percent and threshold than the practice drill.

The starter always routes to the canary and never rolls back. That is the failure the
harness is there to catch.

A webhook at `POST /v1/webhook` enqueues a job. The reference retries a flaky handler and
falls back rather than returning a half-finished job. The webhook secret lives in
`D3_WEBHOOK_SECRET` (or a lab default) on the **host**; it must not appear in the page.

## Assessment

`check.py` (and `check.py --ci` against the reference) requires:

- the unit tests (limiter, canary split, rollback, queue retries/fallback, page, webhook auth, localhost bind)
- the demo page has no key-shaped values (`API_KEY`, `TOKEN`, `SECRET`, …)
- **L.10:** `GET /` and `GET /health` return 200, the fetched HTML has no key, and one client is limited (3 successes, then 429)
- the **sealed holdout** canary drill: automatic rollback, canary cleared, a later ask served by stable `v1`

## Reference results

Local run, 2026-12-01, $0:

- L.10: home 200, health 200, no leaks, rate codes `[200, 200, 200, 429, 429]`.
- Dev drill: rolled back after 6 canary errors (stable 15 ok); post-rollback ask on `v1`.
- Holdout drill: rolled back after 5 canary errors (stable 20 ok); post-rollback ask on `v1`.
- Starter: key in the page (`API_KEY`, `OPENAI`, `BEARER`), no 429, 0 rollbacks, every drill request on the canary.
- Optional recorded agent on Ollama `qwen2.5:3b`: 2/2 (hours, returns). Hosted platforms were not used.

## L.10 · A local demo, then a cap

The grade is this process on loopback. A later public demo would still have to do the same
three things: a URL that responds, a key that never ships to the browser, and a per-client
request cap. The lesson names Cloudflare Workers Free (100,000 requests/day), Vercel Hobby
($0, with included function and CDN caps), and Fly.io (a Free plan that needs an account;
the smallest always-on Machine is billed by the second) as **optional** hosted paths. This
lab does not sign up for them and does not deploy to them.

## Files

| Path | What |
|---|---|
| `starter/limiter.py` | Sliding-window rate limiter (your work) |
| `starter/release.py` | Canary split and automatic rollback (your work) |
| `starter/queue.py` | Retries and fallback (your work) |
| `starter/auth.py` | Webhook secret check (your work) |
| `starter/page.py` | Demo HTML; no keys (your work) |
| `server.py`, `drill.py`, `config.py` | Local HTTP service, drill runner, versioned configs |
| `run.py`, `check.py`, `agent.py` | Demo / drill / L.10, harness, optional recorded agent |
| `data/versions/` | Prompt and fact files, including planted-broken canaries |
| `solution/` | Reference implementations |

## Sources

- [Cloudflare Workers limits](https://developers.cloudflare.com/workers/platform/limits/) and [pricing](https://developers.cloudflare.com/workers/platform/pricing/) (Free: 100,000 requests/day, 10 ms CPU; docs checked 2026-12-01)
- [Vercel Hobby plan](https://vercel.com/docs/plans/hobby) (free included usage; docs checked 2026-12-01)
- [Fly.io Free plan](https://docs.fly.io/about/free-plan) and [resource pricing](https://docs.fly.io/about/pricing) (account required; docs checked 2026-12-01)
- Platform overviews, not used in the lab: [Amazon Bedrock](https://aws.amazon.com/bedrock/), [Azure AI Foundry](https://azure.microsoft.com/en-us/products/ai-foundry), [Vertex AI](https://cloud.google.com/vertex-ai)
