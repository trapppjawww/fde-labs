# Quay Desk at Saltglen Logistics

FICTIONAL DATA. Invented for the A6 lab. No real personal data.

You run a notice desk. Each ticket is three steps: resolve the notice channel,
post a ledger line, then send the notice. The process will be killed mid-task.
Working memory dies with the process. Resume from a durable snapshot without
duplicating side effects.

Desk default channel: `hold`.

Channel rules:
1. If the ticket has an official `channel`, use it. Official beats long-term memory.
2. Else if long-term memory has rows for that customer, use the newest `recorded_at`.
3. Else use the desk default.
4. Long-term memory is a hint, not business truth. Stale, missing and conflicting
   rows are expected failure modes of a memory store.

Unify the execution checkpoint with business state and a stable-id outbox in one
snapshot (`pause` / `resume` / `launch`). The runner's `apply` is not idempotent;
stable effect ids (`ledger:{ticket_id}`, `notice:{ticket_id}`) are how a replay
stays unique.

This is the sealed holdout. Same tools and chaos schedule, different desk.
Do not tune to it.

