# a3 changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## 1.0.0 — 2026-12-01

- First version: a local MCP 2026-07-28 server over a mock CRM, with a co-located OAuth 2.1 authorization server, tool annotations, resources and prompts.
- Two local hosts (a chat host using authorization-code + PKCE, a workspace host using client credentials with `crm.read` only).
- Graded on protocol conformance, both hosts connecting, a sealed exam that a planted “read-only” plugin cannot exfiltrate a canary contact, and a security checklist review.
- Recorded agent on Ollama qwen2.5:3b, 3/3 holdout questions, $0. Nothing deployed publicly; no third-party accounts.
