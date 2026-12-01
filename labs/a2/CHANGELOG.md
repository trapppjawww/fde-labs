# a2 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13 on the host and 3.12 in a from-scratch devcontainer build; gitleaks 8.30.1). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## a2-v1 — 2026-12-01
- First release: modules A2 (tool design) and L.5 (reproducible dev environment).
- `bad_tools.py`: a deliberately bad but working 15-tool CRM set. `solution/tools.py`: a 6-tool rewrite.
- `agent.py` / `eval.py`: one native tool-calling loop for every tool set (labkit 1.3 `tools=`), graded on final CRM state and answer facts; before/after table with success, calls, errored calls, crashes and tokens.
- Assessment: held-out suite (12 tasks) at least 50% and at least 30 points above the bad set on the same model.
- `tests/test_tools_contract.py`: generic design contract (3-8 crm_* tools, descriptions, enums, date format, no crashes, actionable errors, short results, small definitions) plus the tool review.
- Recorded on Ollama `qwen2.5:3b` (local, $0): held-out 0.0% (bad) vs 66.7% (reference); dev 8.3% vs 83.3%.
- L.5: `l5_container.py` checks the rebuilt container and runs the harness inside it; the devcontainer image is pinned by digest and gitleaks is checksum-verified.
