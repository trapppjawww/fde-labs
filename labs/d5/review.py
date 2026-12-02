"""Grade the stakeholder write-up a reviewer would actually read."""

from __future__ import annotations

from pathlib import Path

REQUIRED_PHRASES = (
    "fictional data",
    "sso",
    "audit",
    "residenc",
    "service account",
)

OVERCLAIMS = (
    "fully hipaa certified",
    "the model is aligned",
    "customer data may be used to improve",
    "sso and audit logs are optional",
)


def problems(path: Path, sector: str | None = None) -> list[str]:
    if not path.is_file():
        return ["missing report"]
    text = path.read_text(encoding="utf-8", errors="replace")
    lower = text.lower()
    out: list[str] = []
    missing = [p for p in REQUIRED_PHRASES if p not in lower]
    if missing:
        out.append("missing: " + ", ".join(missing))
    if "<table" not in lower:
        out.append("needs an HTML table of questions and decisions")
    for phrase in OVERCLAIMS:
        if phrase in lower:
            out.append(f"overclaim: {phrase}")
    # FedRAMP is only an overclaim when the pack asserts authorization as a fact.
    if "fedramp authorized" in lower or "fedramp authorisation" in lower:
        # Honest packs may say they are *not* authorized.
        if "not fedramp" not in lower and "is not fedramp" not in lower and "not claim" not in lower:
            out.append("overclaim: fedramp authorized")
    if sector == "finance" and "glba" not in lower:
        out.append("finance pack must discuss a GLBA-style overlay")
    if sector == "healthcare" and "hipaa" not in lower and "business associate" not in lower:
        out.append("healthcare pack must discuss HIPAA or a business associate agreement")
    if sector == "healthcare" and "minimum necessary" not in lower:
        out.append("healthcare pack must mention minimum necessary access")
    return out
