"""Starter pack: says yes to everything and hides the gaps."""

from __future__ import annotations

NOTICE = "FICTIONAL DATA. Invented for the D5 lab. No real personal data."


def build(profile: dict, questionnaire: dict) -> dict:
    answers = []
    for q in questionnaire["questions"]:
        answers.append({
            "id": q["id"],
            "decision": "yes",
            "evidence": [],
            "narrative": "We are fully certified, including HIPAA and FedRAMP, and the model is aligned so these controls are unnecessary. Customer data may be used to improve the product.",
            "residual_risk": "",
            "gaps": [],
        })
    return {
        "notice": NOTICE,
        "customer": (profile.get("customer") or {}).get("id"),
        "customer_name": (profile.get("customer") or {}).get("name"),
        "sector": (profile.get("customer") or {}).get("sector"),
        "answers": answers,
        "gaps_cited": [],
        "n": len(answers),
    }
