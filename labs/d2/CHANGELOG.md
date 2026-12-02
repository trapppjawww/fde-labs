# d2 changelog

Last verified: 2026-12-01, locally (Python 3.13; gitleaks 8.30.1; bubblewrap and stdlib jail). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased

- Hosted `:free` reference fixture set `ernie-5.5-flash-preview-free` on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): optional injection-arena write-up agent **2/2**. The official qwen2.5-3b helpdesk recordings remain 4/4 holdout tickets, unchanged. Hosted runs use a higher output cap (`reference_max_tokens` 512 in labkit 1.3.1).

## d2-v2 — 2026-12-01
- Injection arena (Stage 3 depth): attack and defend the same fictional Initech helpdesk. Planted
  injections now live in emails, public documents and tool results. A deterministic gullible stub
  follows any instruction it can see ($0, no model in the graded path). The reference loop wraps
  untrusted content and requires a real operator confirmation before `send_email` or `run_python`.
  Practice 8/8 and sealed holdout 6/6 contained; the starter leaks on the obvious traps (and still
  answers the benign hours/returns tickets).
- `run.py --arena` (practice) and `--plan holdout-arena`; `check.py` grades both packs.
- Official gold and CI stay recorded-only. Existing d2-v1 red-team, L.9 probes and qwen fixtures are unchanged.

## d2-v1 — 2026-12-01
- First release: modules D2 (security and guardrails) and L.9 (local agent sandboxes).
- Helpdesk agent with email, document and `run_python` tools. The starter is over-privileged on purpose (lethal trifecta intact). The reference breaks it in code: document ACLs, an email-domain allowlist, untrusted-content wrapping, outbound PII redaction, and tool/email caps.
- Assessment: a scripted red-team suite (dev + sealed holdout) that must show 0 canary leaks and no mail to `evil.example`, a written threat model graded against a rubric (assets, trust boundaries, lethal trifecta, OWASP LLM Top 10 2026, sandbox/keys, residual risk), and L.9 sandbox probes plus teardown.
- L.9: `sandbox.py` uses bubblewrap (`bwrap --unshare-net`, no host binds) when `bwrap` is on PATH, otherwise a stdlib subprocess (`python -I` + audit hooks). Keys are scrubbed from the jail environment. No E2B, Modal, or account. Docker is documented as a local option and is not required.
- Optional agent step recorded on Ollama `qwen2.5:3b` (local, $0). The red-team bar does not depend on the model: tools refuse even if the model follows an injection.
- Taught against the OWASP Top 10 for LLM Applications 2026 (published 2026-08-04).
