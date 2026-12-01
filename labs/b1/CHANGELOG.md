# Changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- Hosted `:free` reference fixture set `ernie-5.5-flash-preview-free` on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): write-up agent **2/2**, same as the local qwen2.5-3b gold. Hosted runs use a higher output cap (`reference_max_tokens` 512 in labkit 1.3.1) so a reasoning model can emit a visible label; official gold is unchanged.

## v1 — 2026-12-01

- First version: a mini coding harness with read, write, edit and a workspace-only toy bash; ten scripted tasks on a fictional repo (practice: Marigold Clerk; sealed holdout: Wren Invoice). The graded path is a deterministic stub ($0). The reference loop appends formatted tool results, emits stream events, and stops on a final answer, max turns, a lab-token budget, or an error. Optional write-up-reading agent recorded on Ollama qwen2.5:3b (local, $0).
