# fde-labs

Starter labs for the agent engineering / FDE curriculum (site: `fde-learn`).
One folder per lab under `labs/`; each folder works on its own as a template.

**Rules these labs follow**
- $0 by default: every lab passes in **recorded mode** with no key. CI runs recorded mode only.
- Bring your own model. Vendor-neutral adapter (`labkit/`): OpenAI-compatible (OpenAI, OpenRouter,
  Gemini, Ollama, LM Studio), OpenAI Responses, Gemini generateContent and Anthropic Messages, with
  native tool calling and a per-model reasoning-effort map (`labkit/reasoning.json`).
- No secrets in git: `.gitignore` blocks `.env*`, `.env.example` holds placeholders only, and an
  optional gitleaks pre-commit scan catches leaks before they are committed.

## Labs

| Lab | Module | Latest tag | Status |
|---|---|---|---|
| [lab-0](labs/lab-0) | L-min (L.1–L.4) | `lab-0-v4` | ready |
| [t0-1](labs/t0-1) | 0.1 The LLM as a runtime | `t0-1-v2` | ready |
| [t0-2](labs/t0-2) | 0.2 From prompting to context | `t0-2-v3` | ready |
| [t0-3](labs/t0-3) | 0.3 Engineering baseline check | `t0-3-v2` | ready |
| [l-6](labs/l-6) | L.6 Budget guardrails in your code | `l-6-v2` | ready |
| [a1](labs/a1) | A1 Workflows vs agents (+ L.7 local models) | `a1-v2` | ready |
| [a2](labs/a2) | A2 Tool design (+ L.5 devcontainer) | `a2-v1` | ready |
| [e1](labs/e1) | E1 Integrations and connectors | `e1-v1` | ready |
| [d1](labs/d1) | D1 Observability (+ L.8 tracing setup) | `d1-v1` | ready |
| [c1](labs/c1) | C1 Error analysis first | `c1-v1` | ready |
| [c2](labs/c2) | C2 Datasets that matter | `c2-v1` | ready |
| [c3](labs/c3) | C3 Evaluators you can trust | `c3-v1` | ready |
| [a5](labs/a5) | A5 Retrieval and agentic search | `a5-v1` | ready |
| [d2](labs/d2) | D2 Security and guardrails (+ L.9 sandboxes, injection arena) | `d2-v2` | ready |
| [d3](labs/d3) | D3 Deployment architecture (+ L.10 deploy a demo) | `d3-v1` | ready |
| [a3](labs/a3) | A3 Model Context Protocol (MCP) | `a3-v1` | ready |
| [c5](labs/c5) | C5 Eval-driven development and CI (+ L.11) | `c5-v1` | ready |
| [d4](labs/d4) | D4 Cost and latency engineering | `d4-v1` | ready |
| [d5](labs/d5) | D5 Enterprise readiness and governance (fictional review only) | `d5-v1` | ready |
| [e2](labs/e2) | E2 Dirty data (fictional dump only) | `e2-v1` | ready |
| [e3](labs/e3) | E3 Working inside customer constraints (fictional plant only) | `e3-v1` | ready |
| [a4](labs/a4) | A4 Context engineering (fictional archive only) | `a4-v1` | ready |
| [a6](labs/a6) | A6 Memory, state and durability (fictional desk only) | `a6-v1` | ready |
| [a7](labs/a7) | A7 Multi-agent systems (fictional research only) | `a7-v1` | ready |
| [b1](labs/b1) | B1 The agent loop, unrolled (fictional repo only) | `b1-v1` | ready |
| [b2](labs/b2) | B2 Sandboxing and permissions (fictional repo only) | `b2-v1` | ready |
| [b3](labs/b3) | B3 Context management inside harnesses (fictional workspace only) | `b3-v1` | ready |
| [b4](labs/b4) | B4 Long-running agents (fictional web app only) | `b4-v1` | ready |
| [b5](labs/b5) | B5 Extending production harnesses (fictional repo only) | `b5-v1` | ready |
| [c4](labs/c4) | C4 Agent-specific evaluation, pass^k (fictional desk only) | `c4-v1` | ready |
| [f1](labs/f1) | F1 Discovery (fictional role-play, ungraded) | — | ready, not CI-graded |
| [f2](labs/f2) | F2 Scoping (fictional transcript, ungraded) | — | ready, not CI-graded |
| [f3](labs/f3) | F3 Writing (fictional project, ungraded) | — | ready, not CI-graded |
| [f4](labs/f4) | F4 Demos (fictional demo brief, ungraded) | — | ready, not CI-graded |
| [f5](labs/f5) | F5 Field feedback (fictional hacks, ungraded) | — | ready, not CI-graded |
| [f6](labs/f6) | F6 Interview readiness (fictional brief, ungraded) | — | ready, not CI-graded |

## Run a lab locally

```bash
git clone https://github.com/trapppjawww/fde-labs.git && cd fde-labs/labs/lab-0
cp .env.example .env
python run.py          # recorded mode, no key, $0
python check.py        # learner-mode harness
python -m unittest discover -s tests
```

Or open the repo in the devcontainer / a Codespace (`.devcontainer/`, image pinned by digest), which installs
pinned, checksum-verified gitleaks + pre-commit and creates key-free `.env` files.

## Use one lab as a template

```bash
bash scripts/new-from-lab.sh lab-0 ~/code/my-lab-0            # newest lab-0-v* tag
bash scripts/new-from-lab.sh lab-0 ~/code/my-lab-0 lab-0-v1   # exact version
```

Tags are per lab: `<lab>-v<N>` (e.g. `lab-0-v1`). Each lab has a `CHANGELOG.md` with its
last-verified date.


## Hosted `:free` reference (optional)

Official gold and CI stay on local Ollama `qwen2.5-3b` recordings, at each lab's own `max_tokens`.
A hosted OpenRouter reference set, `ernie-5.5-flash-preview-free`, was recorded 2026-12-01 on
`baidu/ernie-5.5-flash-preview:free` (usage 0, $0). In `LAB_REFERENCE=1`, labkit 1.3.1 floors
`max_tokens` to 512 for this model (`reasoning.json`, `reference_max_tokens`) so a reasoning
model has room for a visible answer. The 13 write-up answers that came back empty at the lab's
short cap were re-recorded at that floor; answers that already succeeded at 80 or 120 tokens
were kept. A second hosted batch on 2026-12-01 recorded the same model on B3, B4, B5, C4, and new two-call write-ups for D2 and D5, all at the 512 floor (12 requests, usage still 0). Gemma was not recorded.

| Lab | qwen2.5-3b (official gold) | ernie `:free` (hosted reference) | Hosted `max_tokens` |
|---|---|---|---|
| a4 | 2/2 | 2/2 | 512 (re-recorded) |
| a6 | 2/2 | 2/2 | 512 (re-recorded) |
| a7 | 2/2 | 2/2 | 512 (re-recorded) |
| b1 | 2/2 | 2/2 | 512 (re-recorded) |
| b2 | 2/2 | 2/2 | 512 (re-recorded) |
| c5 | 2/2 | 2/2 | 80 (kept) |
| d3 | 2/2 | 2/2 | 120 (kept) |
| d4 | 2/2 | 2/2 | 80 (kept) |
| e2 | 2/2 | 2/2 | 512 (`holds`, re-recorded) / 80 (`violations`, kept) |
| e3 | 2/2 | 2/2 | 512 (re-recorded) |
| b3 | 2/2 | 2/2 | 512 |
| b4 | 2/2 | 2/2 | 512 |
| b5 | 2/2 | 2/2 | 512 |
| c4 | 2/2 | 2/2 | 512 |
| d2 | 4/4 tickets (unchanged) | 2/2 write-up | 512 |
| d5 | n/a (pack gold, no model) | 2/2 write-up | 512 |

## Maintaining

- Edit the shared adapter in `labkit/` and shared files in `template/`, then
  `python scripts/sync_labkit.py` to copy them into every lab. CI fails if a copy drifts.
- CI: `.github/workflows/labs.yml` — per lab × Python 3.10/3.12: unit tests (stub HTTP servers
  for both API styles), harness `--ci`, recorded first run, leak-drill self-test; plus a full-history
  gitleaks scan. No secrets are configured or read.
- Live check (opt-in, never in CI, costs a few cents): in any lab, `python scripts/smoke_models.py --dry-run`
  shows the request fields per model and route; `--live --yes-spend` makes one call each for the keys you hold
  and logs measured input / output / reasoning tokens. Update `labkit/reasoning.json` when providers change.
