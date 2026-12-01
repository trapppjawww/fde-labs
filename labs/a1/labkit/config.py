"""Settings from the environment and an optional, gitignored .env file.

Keys are read from the environment only. They are never printed, logged or
written anywhere by labkit.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROVIDERS = ("recorded", "openai", "openrouter", "gemini", "ollama", "lmstudio", "anthropic")

# provider -> (default base URL, env var holding the key or None, API style)
PROVIDER_INFO = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY", "openai"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openai"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "openai"),
    "ollama": ("http://localhost:11434/v1", None, "openai"),
    "lmstudio": ("http://localhost:1234/v1", None, "openai"),
    "anthropic": ("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", "anthropic"),
    "recorded": ("", None, "recorded"),
}


def load_dotenv(path: Path) -> dict[str, str]:
    """Tiny .env parser: KEY=VALUE lines, # comments, optional quotes."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):]
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].strip()
        values[key.strip()] = value
    return values


@dataclass
class Settings:
    provider: str = "recorded"
    model: str = ""
    base_url: str = ""
    api_key: str = field(default="", repr=False)  # never shown in repr
    key_env: str | None = None
    style: str = "recorded"
    record: bool = False
    record_missing: bool = False  # LAB_RECORD=missing: replay what exists, record only what's missing
    max_usd_per_run: float | None = None
    timeout_s: float = 60.0
    fixture_set: str = ""  # LAB_FIXTURE_SET: replay/record from fixtures/<set>/
    reasoning_effort: str = ""  # sent to openai/gemini/openrouter only; hidden reasoning tokens are billed
    lab_dir: Path = field(default_factory=Path.cwd)

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)


def load_settings(lab_dir: Path | str | None = None, env: dict[str, str] | None = None) -> Settings:
    lab_dir = Path(lab_dir) if lab_dir else Path.cwd()
    merged: dict[str, str] = {}
    merged.update(load_dotenv(lab_dir / ".env"))
    merged.update(os.environ if env is None else env)  # real env wins over .env

    provider = (merged.get("LAB_PROVIDER") or "recorded").strip().lower()
    if provider not in PROVIDERS:
        from .errors import LabError

        raise LabError(f"LAB_PROVIDER={provider!r} is not supported. Pick one of: {', '.join(PROVIDERS)}.")
    base_url, key_env, style = PROVIDER_INFO[provider]
    base_url = (merged.get("LAB_BASE_URL") or base_url).rstrip("/")
    api_key = merged.get(key_env, "") if key_env else ""
    max_usd = merged.get("LAB_MAX_USD_PER_RUN", "").strip()
    return Settings(
        provider=provider,
        model=(merged.get("LAB_MODEL") or "").strip(),
        base_url=base_url,
        api_key=api_key.strip(),
        key_env=key_env,
        style=style,
        record=(merged.get("LAB_RECORD", "").strip().lower() in ("1", "true", "yes", "missing")),
        record_missing=(merged.get("LAB_RECORD", "").strip().lower() == "missing"),
        max_usd_per_run=float(max_usd) if max_usd else None,
        timeout_s=float(merged.get("LAB_TIMEOUT_S", "60") or 60),
        reasoning_effort=(merged.get("LAB_REASONING_EFFORT") or "").strip().lower(),
        fixture_set=(merged.get("LAB_FIXTURE_SET") or "").strip(),
        lab_dir=lab_dir,
    )
