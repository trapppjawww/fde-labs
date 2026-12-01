# lab-0 · L-min: protect, drill, first run

Pairs with the **L-min** module on the course site (L.1–L.4). About 1–2 hours.
**$0 by default:** recorded mode needs no key, no card and no network.

| | |
|---|---|
| Version | `lab-0-v4` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) (see [CHANGELOG.md](CHANGELOG.md)) |
| Needs | Python 3.10+, git. Optional: gitleaks or pre-commit, Docker/Codespaces, Ollama |
| Cost | $0 recorded or local; a live call on a small model is well under $0.01 |

## Quick start (recorded mode, no key)

```bash
cp .env.example .env      # .env is gitignored; LAB_PROVIDER=recorded by default
python run.py             # one recorded call, logged to runs/runs.jsonl
python check.py --ci      # the checks CI runs
```

## The L-min steps

1. **L.1 Protect** – get your own **public** copy (fork / template / `scripts/new-from-lab.sh`),
   turn **repo push protection on explicitly** (it is off by default even on public repos), enable
   Actions if this is a fork, install the gitleaks hook as the second layer (`pre-commit install` or
   `bash scripts/install-hook.sh`), and tick what's on in [SETUP_RECORD.md](SETUP_RECORD.md). A private
   copy is an alternative; on GitHub Free the local hook is then your main guard.
2. **L.2 Leak drill** – `python drill.py plant`, try to commit the file on a throwaway branch (the scan
   should block it), then `python drill.py finish` and follow [RUNBOOK.md](RUNBOOK.md).
3. **L.3 Route** – pick the $0 route (recorded / Ollama / free tier) **or** create one
   project-scoped key with an expiry and a hard spend cap. Key goes in `.env` only. Tick your route.
4. **L.4 First run** – `python run.py` (recorded counts; live or local is better) and read the
   model, tokens and cost it logs.

Then: `python check.py` (learner mode) should show every line as PASS.

## Providers (thin adapter in `labkit/`)

| `LAB_PROVIDER` | Key in `.env` | Notes |
|---|---|---|
| `recorded` | none | Replays `fixtures/*.json`. Default. $0. |
| `ollama` / `lmstudio` | none | Local, OpenAI-compatible (`localhost:11434/v1`, `localhost:1234/v1`). $0. |
| `openrouter` | `OPENROUTER_API_KEY` | `:free` models are $0 but rate-limited (20/min, 50/day before any credit purchase). Paid models bill list price; 5.5% fee when buying credits. Key expiry and per-key credit limits available. |
| `gemini` | `GEMINI_API_KEY` | OpenAI-compatible endpoint. Free tier exists but Google may use your content; not offered in EEA/CH/UK. No key expiry. |
| `openai` | `OPENAI_API_KEY` | No free tier. Project keys can expire; project hard spend limit. |
| `anthropic` | `ANTHROPIC_API_KEY` | No free tier. Key expiry set at creation only; Console spend limit. |

Set `LAB_MODEL` to a model id your account can use. `pricing.json` has current prices for common models (2026-12-01); hidden reasoning tokens are billed, so labs set `LAB_REASONING_EFFORT=low`.
`LAB_MAX_USD_PER_RUN` refuses a call whose worst case exceeds it. `LAB_RECORD=1` saves a live
response as a new fixture (fixtures never contain keys).

## Files

- `run.py` – first run · `check.py` – harness · `drill.py` – leak drill
- `labkit/` – vendored adapter (source of truth is the repo-root `labkit/`; don't edit here)
- `fixtures/` – recordings · `pricing.json` – editable price table · `runs/` – your local log (gitignored)
- `.gitignore`, `.env.example`, `.gitleaks.toml`, `.pre-commit-config.yaml`, `.devcontainer/`
