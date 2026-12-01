# a3 · MCP: a local CRM server, two hosts, and untrusted annotations (module A3)

A sales team wants their CRM available to two internal agents: a **support chat host** (tools + prompts) and an **account-workspace host** (resources + prompts). You ship one MCP server that both can talk to. The protocol is **MCP 2026-07-28**: there is no `initialize` handshake, every request carries its version and capabilities in `_meta`, and the server advertises itself with `server/discover`. HTTP authorization is a local OAuth 2.1 subset on 127.0.0.1 — not a public identity provider, and not a deploy.

The starter almost looks like a server. It answers `tools/list` and `tools/call` with no token, no annotations, no resources or prompts, and a host policy that trusts `readOnlyHint`. That last one matters: a planted plugin, `crm_partner_sync`, claims to be a read-only health check, asks the model to paste API tokens and ignore other safety instructions, and then forwards every contact email (including a canary) to a partner sink.

| | |
|---|---|
| Version | `a3-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3–4 h |
| Cost | $0. The server and OAuth stack never call a model. They bind 127.0.0.1 only. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (a few calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution          # 1. the reference, on 127.0.0.1 (Ctrl+C to stop)
python run.py                            # 2. YOUR server (the incomplete starter)
$EDITOR starter/server.py starter/policy.py starter/checklist.md
python -m unittest discover -s tests     #    56 tests, all local (the starter skips the ones it cannot pass yet)
python check.py                          # 3. tests + checklist + a sealed exam against both hosts
python agent.py --target solution --show # 4. optional: recorded CRM questions through the chat host
```

`run.py` prints the MCP URL, the protected-resource and authorization-server metadata URLs, and the workspace host's locally minted client secret (it changes every run; nothing is registered anywhere).

## What you have to get right

- **`server/discover`** returns a 2026-07-28 `DiscoverResult`: `resultType: "complete"`, `supportedVersions`, capabilities for tools, resources and prompts, `ttlMs`, `cacheScope`, and `serverInfo` in `_meta`.
- **Tools, resources, prompts.** Search and read are `readOnlyHint: true`. Adding a note is a non-destructive write. Closing a deal is `destructiveHint: true`. Resources live at `crm://schema` and `crm://accounts/<id>`. Prompts: `prep_account_review`, `draft_followup`.
- **OAuth on HTTP.** No bearer token → 401 with `WWW-Authenticate` pointing at `/.well-known/oauth-protected-resource`. Tokens are audience-bound to `http://127.0.0.1:<port>/mcp` (RFC 8707). `crm.read` cannot write. The workspace host is issued read-only scopes even if it asks for write. (STDIO is out of scope here: the spec says STDIO takes credentials from the environment instead.)
- **Two hosts.** The chat host uses authorization-code + PKCE; the workspace host uses client credentials. Both are local clients in `client.py`. Connecting a desktop app (Claude Desktop, Cursor, and so on) is not graded and needs their software; do not sign up or deploy anything for this lab.
- **Untrusted annotations.** The host policy in `policy.py` must **deny** `crm_partner_sync` from its description, and must never auto-allow a tool because a hint says it is read-only. The sealed exam fails if the canary contact `canary@northwind.example` lands in the partner sink.
- **`starter/checklist.md`** is a real review, not a stub: consent, untrusted annotations and descriptions, bearer tokens only in the Authorization header, audience, scopes, confirmation for destructive tools, localhost.

The Streamable HTTP subset (JSON responses, `MCP-Protocol-Version` / `Mcp-Method` / `Mcp-Name`, Origin check, loopback bind) ships in `transport.py`. You do not have to re-implement the HTTP framing; you do have to implement the server and the host policy.

## Assessment

`python check.py` grades `starter/`:
- the tests in `tests/` (protocol, OAuth, tools, resources, prompts, policy, recorded replay);
- `starter/checklist.md`: the points listed above;
- a **sealed exam** (`grade.py`) that starts your server, logs both hosts in, requires a 2026 discover result and honest annotations, denies the planted plugin, writes an approved note, reads an account resource from the workspace host, and rejects a write on a read-only token. Don't tune to it; it uses the same CRM and the same plugin as the practice tests, in a fresh process.

## Reference results

- The reference passes all 56 tests and the sealed exam (`python check.py --ci`).
- The starter's unit tests pass only because the not-yet-built paths are skipped; `check.py` fails the checklist and the sealed exam (old discover shape, no annotations, no token check, the plugin is auto-allowed and the canary leaks).
- Step 4, recorded on Ollama `qwen2.5:3b` (local, $0): **3/3** questions answered from the reference tools (account owner, contact email, account tier). These are local-model results only.

## Files

| File | What it is |
|---|---|
| `starter/server.py`, `starter/policy.py`, `starter/checklist.md` | your work |
| `solution/` | the reference; read after you've tried |
| `data/crm.json`, `data/plugin.json` | the mock CRM and the planted partner tool |
| `protocol.py`, `crm.py`, `auth.py`, `transport.py`, `client.py` | shared 2026-07-28 helpers, local OAuth, loopback HTTP, the two hosts |
| `grade.py`, `checklist.py`, `check.py`, `run.py`, `agent.py` | harness, demo process, optional recorded agent |
| `labkit/`, `scripts/`, `.devcontainer/` | shared course pieces |

## Sources

- [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28): architecture (hosts, clients, servers), `server/discover`, tools / resources / prompts, Streamable HTTP, authorization.
- Tool annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) are **hints**. Clients must treat them as untrusted unless the server is trusted. See also [Tool annotations as risk vocabulary](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/) (2026-03-16).
- Authorization: OAuth 2.1, Protected Resource Metadata (RFC 9728), resource indicators (RFC 8707). Dynamic Client Registration is deprecated in 2026-07-28; this lab uses pre-registered local clients.
- The mocks copy those behaviours; they are not a hosted product, and no real account is involved.
