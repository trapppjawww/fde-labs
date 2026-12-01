# Three field hacks — fictional only

FICTIONAL DATA. Invented for the field-craft labs. No real personal data.

These are three one-off builds from later visits in the same invented world as F1–F4. Your job is to generalize them into **one reusable component** and an **evidence-backed product request**. Do not treat any of this as a real customer or a real product backlog.

## Hack 1 — Hearth & Tally (Ledger Moth)

**Site:** Hearth & Tally, records desk. Contact: Quin Harbeck, clerk (quin.harbeck@hearth-tally.example, +1-555-010-0511); sponsor Maren Solway.

**What shipped:** a local script that drafts a register row from a counter form and waits for a clerk to accept. No unattended outbound email. Quin's spreadsheet macro remains the fallback.

**The one-off:** column names, accept UI, and the "do not send mail" check are hard-coded for this desk. Two other clerks can run it only if Quin is in the room to explain the flags.

**Evidence worth keeping:** night overtime dropped on days the draft was used; zero unattended emails; the union steward signed off because accept is required.

## Hack 2 — Moss Bank Registry

**Site:** Moss Bank Registry (invented). Contact: Leith Rowan, clerk (leith.rowan@moss-bank-registry.example, +1-555-010-0520).

**What shipped:** a nearly identical helper, copied from Hack 1 and edited over a weekend. Different register headings (`Book`, `Folio`, `Party`). The accept step is a signed line in a paper log, then a keypress in the script.

**The one-off:** a fork of the Hearth & Tally script. Bug fixes do not flow back. When the parser misses a box, the clerk has no shared recovery path — Leith wrote a personal note on a sticky.

**Evidence worth keeping:** same clerk-accept pattern; same "no hosted API" constraint; a second site, so this is no longer a single anecdote.

## Hack 3 — Quill Street Archives

**Site:** Quill Street Archives (invented). Contact: Oren Vale, night supervisor (oren.vale@quill-street-archives.example, +1-555-010-0530).

**What shipped:** a night batch that writes form fields straight into a CSV. There is **no** accept step. A once-wrong address was sent out in a mail merge the next morning (still fictional; no real person was mailed).

**The one-off:** faster on the clock, and the wrong abstraction. It "saved typing" by skipping the clerk. That is the failure the other two sites already refused.

**Evidence worth keeping:** a negative case. A reusable component should make the missing accept step hard to leave out, not easy to delete.

## What to produce

1. A one-page sketch of a reusable "clerk-accepted intake draft" building block: inputs, accept step, constraints it must not violate, and how a new desk would configure it without a fork.
2. A short product request: the pattern, the evidence (including Hack 3 as a counter-example), who needs it, and what you are not asking for (a public chatbot, unattended email, a hosted API).
