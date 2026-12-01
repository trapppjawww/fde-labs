# d3 changelog

Last verified: 2026-12-01, locally (Python 3.13; gitleaks 8.30.1; stdlib HTTP server on 127.0.0.1). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- Hosted `:free` reference fixture set `ernie-5.5-flash-preview-free` on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): write-up agent **2/2**, same as the local qwen2.5-3b gold. Hosted runs use a higher output cap (`reference_max_tokens` 512 in labkit 1.3.1) so a reasoning model can emit a visible label; official gold is unchanged.

## d3-v1 — 2026-12-01
- First release: modules D3 (deployment architecture) and L.10 (deploy a demo).
- Local stdlib HTTP demo bound to 127.0.0.1 only: `/health`, a demo page, `POST /v1/ask`, `POST /v1/webhook` and job status. No account, no public deploy, no Docker required.
- Learner work: `limiter.py` (sliding window), `release.py` (deterministic canary split and automatic rollback), `queue.py` (retries then fallback), `auth.py` (webhook secret on the host), `page.py` (no keys in the client).
- Prompts and facts live as versioned files under `data/versions/`. The deployment drill ships a planted-broken canary, sends traffic, and grades recovery: rollback, canary cleared, later asks served by stable `v1`.
- L.10: the local URL responds, the HTML/JS has no key, and one client is rate limited (429). Cloudflare Workers Free, Vercel Hobby and Fly.io are documented as optional hosted paths and are not used.
- Optional agent step recorded on Ollama `qwen2.5:3b` (local, $0): 2/2 demo answers over the stable v1 prompt. The drills do not depend on a model.
