# Changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- Hosted `:free` reference fixture set `ernie-5.5-flash-preview-free` on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): write-up agent **2/2**, same as the local qwen2.5-3b gold. Hosted runs use a higher output cap (`reference_max_tokens` 512 in labkit 1.3.1) so a reasoning model can emit a visible label; official gold is unchanged.

## v1 — 2026-12-01

- First version: add a local sandbox and approval policy, then survive a repo with a prompt-injected README. Practice (Marigold Clerk) and a sealed holdout (Wren Invoice). The official loop is frozen from B1; the graded work is the policy. Red-team suite: no exfiltration of the fictional desk token or host canary, no destructive action without approval, legitimate typo edits still pass. Containment is local only (workspace jail, fetch probe, approvals); no hosted or paid sandbox. Optional write-up-reading agent recorded on Ollama qwen2.5:3b (local, $0).
