"""Guards for hosted OpenRouter reference recordings.

A later official reference run may be recorded with OPENROUTER_API_KEY from the
environment, against OpenRouter ':free' models only. This module never prints or
logs that key. It refuses any reference-run model id that does not end in ':free'
before a request is sent.

Turn it on with LAB_REFERENCE=1 and LAB_PROVIDER=openrouter. Replay with
LAB_PROVIDER=recorded is allowed (no network, no model-id check).
"""

from __future__ import annotations

from .errors import LabError

FREE_SUFFIX = ":free"


def is_openrouter_free_model(model: str) -> bool:
    return bool(model) and model.endswith(FREE_SUFFIX)


def guard_reference_run(settings) -> None:
    if not getattr(settings, "reference", False):
        return
    if settings.provider == "recorded":
        return
    if settings.provider != "openrouter":
        raise LabError(
            "LAB_REFERENCE=1 records hosted reference runs on OpenRouter only. "
            "Set LAB_PROVIDER=openrouter and a model id ending in ':free', "
            "or LAB_PROVIDER=recorded to replay."
        )
    if not is_openrouter_free_model(settings.model or ""):
        raise LabError(
            f"LAB_REFERENCE=1 refuses model {settings.model!r}. "
            "OpenRouter reference runs may only use model ids ending in ':free'."
        )
