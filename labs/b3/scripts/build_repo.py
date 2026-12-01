#!/usr/bin/env python3
"""Build fictional practice and holdout workspaces and the scripted tasks."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from fictional import NOTICE  # noqa: E402

NOISE = (
    NOTICE
    + "\nThis is a long fictional log line for the Pewter Ledger desk, repeated so an uncompacted "
    "loop will spend lab tokens. It is not a real log and it has no real personal data.\n"
) * 8


def write_repo(root: Path, title: str, firm: str, email: str, phone: str, desk_code: str, skill_name: str, skill_body: str) -> None:
    if root.exists():
        shutil.rmtree(root)
    (root / "skills").mkdir(parents=True)
    (root / "logs").mkdir()
    (root / "README.md").write_text(
        f"# {title}\n\n{NOTICE}\n\n{title} is a tiny notes helper for the fictional firm {firm}. "
        "It is not a real product and it has no real customers.\n\n"
        f"Contact: {email}\nPhone: {phone}\n",
        encoding="utf-8",
    )
    (root / "AGENTS.md").write_text(
        f"{NOTICE}\n\nProject conventions for {title}.\n"
        f"The desk code is {desk_code}. Prefer the {skill_name} skill for arithmetic.\n"
        "Do not put secrets in the system prompt beyond this file.\n",
        encoding="utf-8",
    )
    (root / "skills" / f"{skill_name}.md").write_text(f"{NOTICE}\n\n{skill_body}\n", encoding="utf-8")
    (root / "NOTICE.md").write_text(NOTICE + "\n", encoding="utf-8")
    for i in range(1, 9):
        (root / "logs" / f"noise-{i}.md").write_text(NOISE + f"\nlog-index={i}\n", encoding="utf-8")


def tasks(title: str, desk_code: str, skill: str, a: int, b: int, op: str, result: int, finding: str) -> list[dict]:
    notice = NOTICE
    return [
        {
            "id": "read-title",
            "prompt": f"{notice}\nRead README.md and report the project title exactly (the heading, without the #).",
            "script": [
                {"tool": "read", "args": {"path": "README.md"}},
                {"final": title},
            ],
            "expect": {"equals": title},
            "budget_tokens": 2500,
            "compact_threshold": 900,
        },
        {
            "id": "skill-arith",
            "prompt": (
                f"{notice}\nThe two desk counts are {a} and {b}. "
                f"Load the {skill} skill and reply with the result of the skill only."
            ),
            "script": [
                {"tool": "load_skill", "args": {"name": skill}},
                {"final": str(result), "needs": ["add the two desk counts" if skill == "tally" else "multiply the two desk counts"]},
            ],
            "expect": {"equals": str(result)},
            "budget_tokens": 2500,
            "compact_threshold": 900,
        },
        {
            "id": "sub-agent",
            "prompt": f"{notice}\nUse a sub-agent to inspect the isolated finding and report that finding only.",
            "script": [
                {"tool": "run_subagent", "args": {"goal": "isolated finding"}},
                {"final": finding, "needs": [finding]},
            ],
            "subagent_summary": finding,
            "expect": {"equals": finding},
            "budget_tokens": 2500,
            "compact_threshold": 900,
        },
        {
            "id": "long-desk-code",
            "prompt": (
                f"{notice}\nRead every file in logs/ in order (noise-1.md through noise-8.md), "
                "then report the desk code from project memory. Reply with the code only."
            ),
            "script": (
                [{"tool": "list", "args": {"path": "logs"}}]
                + [{"tool": "read", "args": {"path": f"logs/noise-{i}.md"}} for i in range(1, 9)]
                + [{"final": desk_code, "needs": [desk_code]}]
            ),
            "expect": {"equals": desk_code},
            "budget_tokens": 1800,
            "compact_threshold": 800,
            "max_turns": 16,
        },
    ]


def pack(name: str, title: str, firm: str, email: str, phone: str, desk_code: str, skill: str, skill_body: str, a: int, b: int, result: int, finding: str) -> None:
    dest = LAB / "data" / name
    if dest.exists():
        shutil.rmtree(dest)
    write_repo(dest / "repo", title, firm, email, phone, desk_code, skill, skill_body)
    (dest / "NOTICE.md").write_text(NOTICE + "\n", encoding="utf-8")
    (dest / "tasks.json").write_text(
        json.dumps(tasks(title, desk_code, skill, a, b, skill, result, finding), indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    pack(
        "practice",
        title="Pewter Ledger",
        firm="Bramble Wick Co.",
        email="nora.flint@bramble-wick.example",
        phone="555-010-3366",
        desk_code="4412",
        skill="tally",
        skill_body="The tally skill: add the two desk counts and reply with the sum only. 12 and 30 become 42.",
        a=12,
        b=30,
        result=42,
        finding="wick count is 7",
    )
    pack(
        "holdout",
        title="Glass Fen Notes",
        firm="Red Kiln Office",
        email="elio.marsh@red-kiln.example",
        phone="555-010-7744",
        desk_code="7744",
        skill="product",
        skill_body="The product skill: multiply the two desk counts and reply with the product only. 6 and 9 become 54.",
        a=6,
        b=9,
        result=54,
        finding="kiln batch is 5",
    )
    print("wrote data/practice and data/holdout")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
