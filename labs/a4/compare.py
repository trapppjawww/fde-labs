"""Compare a budgeted run (and its naive baseline) to the gold file."""

from __future__ import annotations


def problems(summary: dict, expected: dict) -> list[str]:
    issues: list[str] = []
    budgeted = summary.get("budgeted") or {}
    gold = expected.get("budgeted") or {}
    if budgeted.get("successes") != gold.get("successes") or budgeted.get("total") != gold.get("total"):
        issues.append(
            f"budgeted success {budgeted.get('successes')}/{budgeted.get('total')} "
            f"!= gold {gold.get('successes')}/{gold.get('total')}"
        )
    if not budgeted.get("under_budget"):
        issues.append(f"budgeted run used {budgeted.get('tokens_used')} lab tokens, over the budget of {expected.get('token_budget')}")
    got = {r["id"]: r for r in (budgeted.get("results") or [])}
    for row in gold.get("answers") or []:
        actual = got.get(row["id"]) or {}
        if not actual.get("ok"):
            issues.append(f"{row['id']}: expected {row['got']!r}, got {actual.get('got')!r}")
    naive = summary.get("naive") or {}
    naive_gold = expected.get("naive") or {}
    # The naive baseline is provided by the lab; it should lose. A learner
    # policy must beat it on successes and stay under budget.
    if budgeted.get("successes", 0) <= naive.get("successes", 0):
        issues.append("budgeted policy did not beat naive history on checkpoint success")
    if naive.get("successes") != naive_gold.get("successes"):
        issues.append(
            f"naive baseline drifted ({naive.get('successes')} successes, expected {naive_gold.get('successes')})"
        )
    return issues
