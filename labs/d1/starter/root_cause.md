# Root-cause note (practice incident)

Fill this in after you have compared `data/baseline.json` to `data/incident.json` (and, optionally,
looked at the same traces in Phoenix or Langfuse). `check.py` looks for a named span, a magnitude,
and a next step. The sealed incident is graded automatically by your `diagnose.py`, not by this note.

- **What got slower:** TODO (span name, e.g. `execute_tool …` or `chat`)
- **By how much:** TODO (p95 baseline vs incident, and the ratio)
- **How I know:** TODO (what you compared)
- **What I would check next:** TODO
