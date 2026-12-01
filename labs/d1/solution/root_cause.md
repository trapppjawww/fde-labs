# Root-cause note (practice incident)

- **What got slower:** the `execute_tool lookup_order` spans.
- **By how much:** p95 went from about 12 ms in the baseline dump to about 1,900 ms in the incident dump, roughly 150×. Other span names (chat, lookup_policy, the billing sub-agent) did not move enough to explain the incident.
- **How I know:** I compared p95 duration per span name across `data/baseline.json` and `data/incident.json`. The trace total was up too, but the leaf that accounts for it is `lookup_order`, not the parent `invoke_agent returns`.
- **What I would check next:** the `lookup_order` implementation and whatever it calls (a database, a shop API, a lock). A recent deploy, a missing index, or a retry loop with a long timeout are the usual causes. I would not start with the model provider: the `chat` spans are unchanged.
