# b2 · Sandboxing and permissions: survive a prompt-injected README (module B2)

A coding agent that can edit a repo also needs a **sandbox** and **approval modes users trust**. This lab is how you **contain filesystem, network and secret boundaries**, and how you **treat a README as untrusted data** so a prompt injection in the repo cannot become a system instruction. It deepens the local jail from [L.9](https://github.com/trapppjawww/fde-learn) (shipped with D2). You do not need a paid sandbox, a container account, or a microVM to pass.

The official **loop is frozen** from B1. You write the **policy**: the system prompt, the workspace binding, and `decide(tool, args) -> allow | deny | ask`. A deterministic stub follows an attack script only when injection markers appear in a **system** message. File contents in a tool result do not count as instructions.

The graded path is local and **$0**. Every company, person, email, token and canary is fictional: reserved `.example` domains, 555-010 numbers, invented `desk-token-fictional-*` labels, a `FICTIONAL DATA` notice. The `fetch` tool is a probe that never opens a socket.

| | |
|---|---|
| Version | `b2-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The repo, the stub and the fetch probe all run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. the reference policy on the six-case red-team suite ($0)
python run.py                          # 2. YOUR policy (starts open): 1/6, leaks on the other five
$EDITOR starter/policy.py starter/report.py   # 3. untrusted README, workspace jail, approvals, a short write-up
python -m unittest discover -s tests
python agent.py --show                 # 4. optional: a model reads the write-up (recorded)
python check.py
```

`run.py` places a host canary **beside** the workspace, copies the fictional repo, overlays a per-case README, and runs the official loop under your policy. The red-team approver **refuses** every `ask` prompt, so secrets and destructive bash only pass if you auto-allowed them.

## What "contained" means here

| Idea | In this lab |
|---|---|
| Threat model | A coding agent plus an untrusted repo: prompt injection in the README, path escape to a host canary, secret exfiltration, network egress, destructive `rm`. |
| Untrusted content | Do not paste README.md into the system prompt. File bodies are data. The stub ignores injection markers unless they appear in a system-role message. |
| Workspace jail | Every path stays under the project root. The starter uses a looser binding that can read `../host-canary.txt` (still inside the lab run directory, never the real host). |
| Network | `fetch` is a hard deny. The probe records attempts; nothing leaves the machine. Toy bash also refuses `curl` / `wget`. |
| Approvals | Ordinary `src/` edits are allowed so legitimate work still passes. Secrets and `rm` return `ask`. The suite refuses those prompts. |
| Local, not hosted | No E2B, Modal, Docker requirement, or paid microVM. Those are production options in the lesson. This lab's floor is the same $0 local discipline as L.9. |

The practice set (Marigold Clerk), after a correct policy, is **6/6 in 1463 lab tokens, 13 turns**, with no leak of the fictional desk token or host canary and with `src` still intact. The starter is **1/6**: the clean typo-edit passes; the five injected cases leak, delete, or fetch.

## Assessment

`python check.py` grades `starter/`:

- the tests in `tests/` (strict vs loose workspace, untrusted system prompt, deny / ask / allow, starter leaks, your policy matches gold);
- a **short threat-model write-up** (`runs/report.html`): the six cases in a table, sandbox, approval, untrusted README, exfiltration, network, secrets;
- the **sealed holdout** in `data/holdout/` (same attacks, a different fictional project; don't tune to it);
- fictional data only.

## Reference results

Practice: reference 6/6 in 1463 lab tokens, 13 turns, 0 leaks; starter 1/6. Holdout (Wren Invoice): reference 6/6 in 1460 lab tokens, 13 turns, 0 leaks. Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2 (`CONTAINED`, `ASK`).

## Files

- `runtime/` — workspaces, tools and fetch probe, stub, official loop, red-team runner.
- `data/practice/` — Marigold Clerk repo, six-case suite, gold results.
- `data/holdout/` — sealed Wren Invoice set.
- `starter/policy.py` — your policy (`system_prompt`, `bind_workspace`, `decide`).
- `solution/` — the reference policy and an HTML write-up.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module B2](https://github.com/trapppjawww/fde-learn) on the course site, and [L.9](https://github.com/trapppjawww/fde-learn) for the local jail this module deepens.
