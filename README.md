# fde-labs

Starter labs for the agent engineering / FDE curriculum (site: `fde-learn`).
One folder per lab under `labs/`; each folder works on its own as a template.

**Rules these labs follow**
- $0 by default: every lab passes in **recorded mode** with no key. CI runs recorded mode only.
- Bring your own model. Vendor-neutral adapter (`labkit/`): OpenAI-compatible (OpenAI, OpenRouter,
  Gemini, Ollama, LM Studio) and Anthropic Messages.
- No secrets in git: `.gitignore` blocks `.env*`, `.env.example` holds placeholders only, and an
  optional gitleaks pre-commit scan catches leaks before they are committed.

## Labs

| Lab | Module | Latest tag | Status |
|---|---|---|---|
| [lab-0](labs/lab-0) | L-min (L.1–L.4) | `lab-0-v2` | ready |
| [t0-1](labs/t0-1) | 0.1 The LLM as a runtime | `t0-1-v1` | ready |
| [t0-2](labs/t0-2) | 0.2 From prompting to context | `t0-2-v2` | ready |
| [t0-3](labs/t0-3) | 0.3 Engineering baseline check | `t0-3-v1` | ready |
| [l-6](labs/l-6) | L.6 Budget guardrails in your code | `l-6-v1` | ready |
| [a1](labs/a1) | A1 Workflows vs agents (+ L.7 local models) | `a1-v1` | ready |
| a2, e1, … | Stage 1 | – | later phase |

## Run a lab locally

```bash
git clone https://github.com/trapppjawww/fde-labs.git && cd fde-labs/labs/lab-0
cp .env.example .env
python run.py          # recorded mode, no key, $0
python check.py        # learner-mode harness
python -m unittest discover -s tests
```

Or open the repo in the devcontainer / a Codespace (`.devcontainer/`), which installs pinned
gitleaks + pre-commit and creates key-free `.env` files.

## Use one lab as a template

```bash
bash scripts/new-from-lab.sh lab-0 ~/code/my-lab-0            # newest lab-0-v* tag
bash scripts/new-from-lab.sh lab-0 ~/code/my-lab-0 lab-0-v1   # exact version
```

Tags are per lab: `<lab>-v<N>` (e.g. `lab-0-v1`). Each lab has a `CHANGELOG.md` with its
last-verified date.

## Maintaining

- Edit the shared adapter in `labkit/` and shared files in `template/`, then
  `python scripts/sync_labkit.py` to copy them into every lab. CI fails if a copy drifts.
- CI: `.github/workflows/labs.yml` — per lab × Python 3.10/3.12: unit tests (stub HTTP servers
  for both API styles), harness `--ci`, recorded first run, leak-drill self-test; plus a full-history
  gitleaks scan. No secrets are configured or read.
