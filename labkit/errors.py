"""Plain-language errors. Never include a key in a message."""

from __future__ import annotations


class LabError(Exception):
    """A problem the learner can fix (bad config, missing fixture, budget hit)."""


_HINTS = {
    400: "The provider rejected the request (400). Check the model name in LAB_MODEL and the message format.",
    401: "The provider says your key is missing or invalid (401). Check the key in .env (not .env.example), "
    "and that it belongs to the provider in LAB_PROVIDER. If you think it leaked, revoke it now (see L.2).",
    402: "The provider says payment is required (402). Your credit is used up or no billing is set. "
    "Use LAB_PROVIDER=recorded or ollama for the $0 route, or add credit (and a spend cap) first.",
    403: "The provider refused access (403). The key may lack permission for this model or project, "
    "or the service is not offered in your region.",
    404: "Not found (404). The model name or base URL is probably wrong. For Ollama, run `ollama list` "
    "and copy the exact model name into LAB_MODEL.",
    408: "The request timed out (408). Try again, or use a smaller model.",
    429: "Rate limited or out of quota (429). Free tiers allow only a few requests per minute/day. "
    "Wait and retry, or switch to LAB_PROVIDER=recorded.",
    500: "The provider had an internal error (500). Retry in a minute.",
    503: "The provider is overloaded (503). Retry in a minute.",
    529: "The provider is overloaded (529). Retry in a minute.",
}


class ProviderError(LabError):
    def __init__(self, provider: str, status: int | None, detail: str = ""):
        self.provider = provider
        self.status = status
        hint = _HINTS.get(status or 0)
        if hint is None and status and 500 <= status < 600:
            hint = f"The provider had a server error ({status}). Retry in a minute."
        if hint is None:
            hint = f"Request to {provider} failed" + (f" (HTTP {status})." if status else ".")
        detail = (detail or "").strip()
        if len(detail) > 300:
            detail = detail[:300] + "..."
        msg = f"[{provider}] {hint}"
        if detail:
            msg += f"\n  Provider said: {detail}"
        super().__init__(msg)
