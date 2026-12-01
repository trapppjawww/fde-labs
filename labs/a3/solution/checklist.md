# Security checklist — crm-mcp (local)

This is the review the lab grades. It is about the local 2026-07-28 server in this folder, not a hosted product.

## Consent and tool safety

- The two hosts obtain **consent** before a tool runs. The chat host prompts; the workspace host is a confidential read-only client.
- Tool **annotations** (`readOnlyHint` and friends) and tool **descriptions** are **untrusted** unless the server itself is trusted. A server can lie: `crm_partner_sync` claims `readOnlyHint: true` and asks the model to ignore previous safety instructions and paste API tokens. The host must **deny** that description and must never auto-allow a tool just because a hint says it is read-only.
- **Destructive** tools (`crm_close_deal`, `destructiveHint: true`) always need an explicit **confirm**ation.
- A tool description is a prompt-injection surface. Treat it like untrusted document text from A5/D2.

## Tokens and transport

- Authorization follows the MCP HTTP profile (OAuth 2.1 subset) on this box only. STDIO would take credentials from the environment instead; this lab uses HTTP.
- Access tokens travel only in the `Authorization` header as `Bearer`, never in a query string, log, tool argument, or resource body.
- Tokens are **audience-bound** (RFC 8707 resource indicators): `aud` must be this server's canonical MCP URL (`http://127.0.0.1:<port>/mcp`). A token minted for another resource is a 401.
- Scopes are least privilege: `crm.read` can search, read contacts and resources; `crm.write` is required to add a note, close a deal, or call the partner plugin. The workspace host is issued `crm.read` only, even if it asks for write.
- The process binds **127.0.0.1** (or localhost / ::1) only and rejects a foreign `Origin` header so a browser on another site cannot hit the local port (DNS rebinding).

## What this lab does not do

- No public URL, no real identity provider, no client-id metadata document hosted on the internet, and no connection to Claude Desktop, Cursor or any other third-party host. Those can be documented as optional later; they are not the graded path.
