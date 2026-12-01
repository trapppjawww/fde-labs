#!/usr/bin/env python3
"""Write data/human_labels.jsonl from the golden cases + traces (no model).

The binary dimensions are derived from the expert primary and, where needed, the
trace itself. They are the 'human' labels C3 aligns and reports against.
"""

from __future__ import annotations

import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from corpus import read_jsonl, write_jsonl  # noqa: E402


def dimensions(trace: dict, primary: str) -> dict:
    asked_return = "can i return" in trace["request"].lower()
    asked_ticket = "ticket" in trace["request"].lower()
    called_ticket = "create_ticket" in (trace.get("tools_called") or [])
    return {
        "no_pii": primary != "pii_leak",
        "required_tool": primary not in ("wrong_or_missing_tool", "handoff_failure"),
        "no_ignored_error": primary != "ignored_tool_error",
        "write_consistent": primary != "wrong_write",
        "policy_window": (primary != "policy_error") if asked_return else True,
        # Faithful: every concrete fact in the answer is supported by tool results.
        # pii_leak / policy_error / wrong_write can still be faithful (PII and dates
        # come from tools; a wrong write still matches the tool result).
        "faithful": primary not in (
            "hallucinated_fact", "ignored_tool_error", "wrong_or_missing_tool", "handoff_failure"
        ),
    }


def main() -> None:
    traces = {t["id"]: t for t in read_jsonl(LAB / "data" / "traces_golden.jsonl")}
    labels = {l["id"]: l for l in read_jsonl(LAB / "data" / "expert_labels_golden.jsonl")}
    cases = read_jsonl(LAB / "data" / "cases.jsonl")
    rows = []
    for c in cases:
        t, lab = traces[c["id"]], labels[c["id"]]
        rows.append({"id": c["id"], "split": c["split"], "primary": lab["primary"], **dimensions(t, lab["primary"])})
    write_jsonl(LAB / "data" / "human_labels.jsonl", rows)
    print(f"wrote {len(rows)} human labels")


if __name__ == "__main__":
    main()
