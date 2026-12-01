# Cedar Desk at Pewter & Twine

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

Tickets (practice):

- `T-104` Mira Collett <mira.collett@pewter-twine.example> +1-555-010-0142 amount 42.00 official=slip. Official instruction: notice by slip. A stale memory row still says email.
- `T-105` Owen Brant <owen.brant@pewter-twine.example> +1-555-010-0143 amount 17.50 official=(none). No official channel and no long-term memory. Fall back to the desk default.
- `T-106` Rhea Calder <rhea.calder@pewter-twine.example> +1-555-010-0144 amount 91.00 official=(none). No official channel. A single memory row says email.
- `T-107` Kit Somers <kit.somers@pewter-twine.example> +1-555-010-0145 amount 28.25 official=(none). No official channel. Two memory rows conflict; use the newest recorded_at.
- `T-108` Nell Ivey <nell.ivey@pewter-twine.example> +1-555-010-0146 amount 63.00 official=email. Official instruction agrees with memory.

Long-term memory rows are in `memory.json`.

