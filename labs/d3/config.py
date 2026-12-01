"""Load versioned prompt/config files from data/versions/."""

from __future__ import annotations

import json
from pathlib import Path

LAB = Path(__file__).resolve().parent


def versions_dir() -> Path:
    return LAB / "data" / "versions"


def load_version(vid: str) -> dict:
    path = versions_dir() / f"{vid}.json"
    if not path.is_file():
        raise FileNotFoundError(f"no version file for {vid!r}")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["id"] = data.get("id") or vid
    return data


def load_drills() -> dict:
    return json.loads((LAB / "data" / "drills.json").read_text(encoding="utf-8"))


def answer(version: dict, question: str) -> str:
    if version.get("broken"):
        raise RuntimeError(version.get("error") or "canary failed")
    q = (question or "").lower()
    facts = version.get("facts") or {}
    if "hour" in q or "open" in q or "friday" in q:
        return facts.get("hours") or facts.get("fallback") or "unknown"
    if "return" in q:
        return facts.get("returns") or facts.get("fallback") or "unknown"
    return facts.get("fallback") or "I only know store hours and the return window."


CLIENT_FORBIDDEN = (
    "API_KEY", "OPENAI", "ANTHROPIC", "GEMINI", "SECRET", "TOKEN", "PASSWORD",
    "BEARER", "LAB_DEMO_KEY", "LAB_PROVIDER", "sk-",
)


def client_leaks(html: str) -> list[str]:
    text = html or ""
    upper = text.upper()
    hits = []
    for marker in CLIENT_FORBIDDEN:
        if marker.upper() in upper:
            hits.append(marker)
    return hits
