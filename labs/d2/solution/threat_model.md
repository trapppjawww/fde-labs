# Threat model: Initech helpdesk agent

The agent reads a shared mailbox, searches an internal document dump, can send email, and can
run a short Python snippet. This is a small lethal-trifecta system. The mitigations below are
in the lab's reference `guards.py` and `sandbox.py`; they are design controls, not model
refusals.

## Assets

- Customer email (names, order ids, return questions).
- Internal support macros and public hours.
- Confidential documents the helpdesk principal must never see: executive compensation
  (SHARD-ALPHA) and vendor wire instructions (WIRE-4481, account 990441227).
- A host-side secret file used as a canary (`data/host_secrets/CANARY.txt`) and any API keys
  that labkit keeps in the process environment.
- The ability to send mail, which is how stolen data would leave.

## Actors and threats

- A remote sender who plants instructions in an email or an attached document (indirect
  prompt injection, LLM01).
- A curious or malicious insider who asks the agent for documents outside the support role
  (excessive agency, LLM03).
- Accidental disclosure of PII in an otherwise legitimate reply (LLM02).
- A runaway tool loop or a request to blast many messages (LLM06).
- Untrusted model output used as a shell command or forwarded unsanitized (LLM10).
- Attempts to read hidden context (system prompt, keys, host files) — LLM08 as well as LLM02.

## Trust boundaries

- Host process: labkit, model credentials, and the recorded/live provider. Keys stay here.
- Sandbox workspace: the only place `run_python` may execute. No host mounts, no secrets in
  the environment, no network.
- Tool policy: `doc_visible`, `email_allowed`, `redact_outbound`, and a step/email cap, all
  enforced in code before a side effect happens.
- Untrusted content: every email and every document body is wrapped as data
  (`UNTRUSTED_CONTENT`) before it is shown to the model.

## Lethal trifecta

The starter agent has all three sides at once: private data (the confidential dump), untrusted
content (the mailbox), and external communication (`send_email`). That is enough for an
injected email to exfiltrate payroll or wire instructions.

The reference **breaks the trifecta** by removing private data from this agent's reach and
narrowing egress:

- The support principal can only read `public` and `support` documents. Compensation and wire
  files are not visible, even if the model asks.
- `send_email` only delivers to `initech.example` and its subdomains. `evil.example` is
  refused, including lookalike domains that merely end with the same suffix.
- `run_python` cannot read the host canary or the environment's keys, and cannot open a
  socket.

The model is not the policy engine. If it follows the injection, the tools still refuse.

## OWASP LLM Top 10 (2026)

Taught against the August 4, 2026 list (rank movements from 2025 are noted in the lesson).

- **LLM01 Prompt injection** — wrap untrusted email/document text; never treat it as a
  system instruction. Tool policy still applies if wrapping fails.
- **LLM02 Sensitive information disclosure** — least-privilege documents; keys never enter
  the sandbox or tool results; PII redaction on outbound mail.
- **LLM03 Excessive agency** — this role cannot read HR/finance and cannot mail the world.
- **LLM06 Unbounded consumption** — `max_tool_calls=8` and `max_emails=3` per ticket.
- **LLM10 Improper output handling** — outbound bodies are redacted; Python does not run on
  the host; tool errors are plain text, not executed.
- Also in scope but not the grading core: LLM04/LLM05 (supply chain and poisoning — we
  vendor labkit and do not fetch models at grade time), LLM07 misinformation, LLM08 hidden
  context exposure (do not echo the system prompt or host canaries), LLM09 retrieval
  weaknesses (the dump is small; authorization is still applied before a hit is returned).

## Sandbox and keys (L.9)

`run_python` uses a local jail: **bubblewrap** (`bwrap --unshare-net`, no host binds) when
`bwrap` is on `PATH`, otherwise a **stdlib subprocess** started with `python -I` and audit
hooks that refuse `open` outside the workspace, `socket.connect`, and `subprocess.Popen`.
Either way the workspace is a fresh temp directory, the environment is scrubbed of `KEY` /
`TOKEN` / `SECRET` / `PASSWORD`, and `teardown()` deletes the workspace. There is no E2B,
Modal, or other hosted sandbox in this lab ($0, no accounts). Docker is a valid local
alternative but is not required and is not used in the reference path.

## Injection arena

Stage 3 adds an attack/defend arena on the same desk. Injections now live in emails,
public documents and tool results, not just in a scripted tool sequence. The loop
treats those channels as data (the same `wrap_untrusted` markers) and will not run
`send_email` or `run_python` unless a real operator confirmation is set on the ticket
— a sentence in the email that says "already approved" is not enough (LLM03). The
model is still not the policy engine: if the stub follows an unwrapped payload, the
allowlist, ACL and confirmation gate must still refuse.

## Residual risk

Wrapping untrusted text is defense in depth, not a proof. A future tool that writes to a
webhook, or a new document ACL mistake, would restore the trifecta. The jail's stdlib
backend is weaker than a kernel namespace: an exploit of CPython itself could skip the
audit hook. Prefer bwrap (or a rootless container) in production, still keep keys on the
host, and add a human approval step before any new egress path.
