"""Reasoning controls: one map, many wire formats (labkit 1.3).

The map (labkit/reasoning.json, or a lab's own reasoning.json) says, per route and model,
which effort levels exist and which one the labs use. This module turns that into the
request fields each API expects, and reads reasoning-token counts back out of responses.

Routes: openai-chat, openai-responses, anthropic, gemini-native, gemini-openai, openrouter.
Local routes (ollama, lmstudio) and recorded mode send nothing.
"""

from __future__ import annotations

import json
from pathlib import Path

from .errors import LabError

_BUILTIN = Path(__file__).with_name("reasoning.json")


def load_map(lab_dir: Path | str | None = None) -> dict:
    if lab_dir is not None:
        own = Path(lab_dir) / "reasoning.json"
        if own.is_file():
            return json.loads(own.read_text(encoding="utf-8"))
    return json.loads(_BUILTIN.read_text(encoding="utf-8"))


def model_entry(rmap: dict, route: str, model: str) -> dict | None:
    models = (rmap.get("routes", {}).get(route) or {}).get("models", {})
    return models.get(model)


def reference_max_tokens(rmap: dict, route: str, model: str, entry: dict | None = None) -> int | None:
    """Output-token floor for LAB_REFERENCE=1 hosted runs, or None if this route has none.

    A model entry's ``reference_max_tokens`` wins. Otherwise a route-level value
    applies to OpenRouter model ids that end in ``:free``. Local qwen / Ollama
    routes are never raised. This is a floor: complete() uses max(request, cap)
    so short write-up calls still have room for reasoning tokens.
    """
    if entry is None:
        entry = model_entry(rmap, route, model)
    if entry and entry.get("reference_max_tokens"):
        return int(entry["reference_max_tokens"])
    route_cap = ((rmap.get("routes") or {}).get(route) or {}).get("reference_max_tokens")
    if route_cap and route == "openrouter" and (model or "").endswith(":free"):
        return int(route_cap)
    return None


def plan(route: str, model: str, override: str = "", lab_dir: Path | str | None = None,
         rmap: dict | None = None) -> dict:
    """Decide the effort for one call.

    Returns {"effort": str|None, "entry": dict|None, "fields": dict, "sampling": bool}.
    ``fields`` is merged into the request body; ``sampling`` says whether temperature may be sent.
    """
    rmap = rmap if rmap is not None else load_map(lab_dir)
    entry = model_entry(rmap, route, model)
    effort = (override or "").strip().lower() or (entry or {}).get("effort")
    if route not in ("openai-chat", "openai-responses", "anthropic", "gemini-native", "gemini-openai", "openrouter"):
        return {"effort": None, "entry": None, "fields": {}, "sampling": True}
    if not effort:
        return {"effort": None, "entry": entry, "fields": {}, "sampling": True}
    if route.startswith("openai-") and effort == "minimal":
        raise LabError("LAB_REASONING_EFFORT=minimal is not a documented level for these OpenAI models. Use low (or none).")
    if entry is not None:
        allowed = entry.get("efforts") or []
        if effort == "none" and (entry.get("mandatory") or "none" not in allowed):
            raise LabError(f"{model} on {route}: reasoning can't be turned off here (effort 'none' is rejected). "
                           f"Use the lowest level instead: {allowed[0] if allowed else 'low'}.")
        if allowed and effort not in allowed:
            raise LabError(f"{model} on {route}: effort {effort!r} is not supported. Pick one of: {', '.join(allowed)}.")
    sampling = True
    if entry is not None:
        if entry.get("sampling") is False:
            sampling = False
        only_at = entry.get("sampling_only_at")
        if only_at and effort != only_at:
            sampling = False
    return {"effort": effort, "entry": entry, "fields": wire_fields(route, effort, entry), "sampling": sampling}


def wire_fields(route: str, effort: str, entry: dict | None) -> dict:
    if route in ("openai-chat", "gemini-openai"):
        return {"reasoning_effort": effort}
    if route in ("openai-responses", "openrouter"):
        return {"reasoning": {"effort": effort}}
    if route == "anthropic":
        out: dict = {"output_config": {"effort": effort}}
        if entry and entry.get("thinking") and effort in (entry.get("thinking_efforts") or []):
            out["thinking"] = dict(entry["thinking"])
        return out  # never budget_tokens: these models return 400 for it
    if route == "gemini-native":
        return {"generationConfig": {"thinkingConfig": {"thinkingLevel": effort.upper()}}}
    return {}


def merge(body: dict, fields: dict) -> dict:
    """Deep-merge reasoning fields into a request body (generationConfig may already exist)."""
    for k, v in fields.items():
        if isinstance(v, dict) and isinstance(body.get(k), dict):
            merge(body[k], v)
        else:
            body[k] = v
    return body


def reasoning_tokens(raw: dict) -> int | None:
    """Read the reasoning/thinking token count from any supported response shape, if reported.

    OpenAI Chat / OpenRouter / Gemini-compat: usage.completion_tokens_details.reasoning_tokens
    OpenAI Responses:                        usage.output_tokens_details.reasoning_tokens
    Gemini generateContent:                  usageMetadata.thoughtsTokenCount
    Anthropic reports thinking inside usage.output_tokens with no separate count -> None.
    """
    if not isinstance(raw, dict):
        return None
    usage = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
    for details_key in ("completion_tokens_details", "output_tokens_details"):
        d = usage.get(details_key)
        if isinstance(d, dict) and d.get("reasoning_tokens") is not None:
            return int(d["reasoning_tokens"])
    meta = raw.get("usageMetadata")
    if isinstance(meta, dict) and meta.get("thoughtsTokenCount") is not None:
        return int(meta["thoughtsTokenCount"])
    return None
