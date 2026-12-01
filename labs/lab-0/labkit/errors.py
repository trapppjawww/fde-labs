"""Plain-language errors. Never include a key in a message.

Spend-stop codes per provider (checked against provider docs, 2026-12-01):
  OpenAI      429 project_spend_limit_exceeded / organization_spend_limit_exceeded (your hard limit),
              429 credit_balance_exhausted (prepaid balance), 429 organization_usage_limit_exceeded (tier limit)
  Anthropic   400 invalid_request_error "You have reached your specified ... API usage limits" (your limit),
              429 error.details.error_code=enforced_spend_limit_reached (tier monthly cap),
              402 billing_error / "credit balance is too low" (credits)
  OpenRouter  402 credits or key credit limit; 403 budget/guardrail limit; read error.metadata.limit_source
  Gemini      402 prepay balance at $0; 429 RESOURCE_EXHAUSTED (rate or spend-based rate limit, free-tier quota)
"""

from __future__ import annotations


class LabError(Exception):
    """A problem the learner can fix (bad config, missing fixture, budget hit)."""


_HINTS = {
    400: "The provider rejected the request (400). Check the model name in LAB_MODEL and the message format.",
    401: "The provider says your key is missing, invalid or expired (401). Check the key in .env (not .env.example), "
    "and that it belongs to the provider in LAB_PROVIDER. If you think it leaked, revoke it now (see L.2).",
    402: "The provider says payment is required (402). Your credit is used up or no billing is set. "
    "Use LAB_PROVIDER=recorded or ollama for the $0 route, or add credit (with auto-reload off) first.",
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

SPEND_STOP = "Spend stop"


def _error_obj(payload) -> dict:
    """Normalise the provider's error body to a dict (Gemini may wrap it in a list)."""
    if isinstance(payload, list) and payload:
        payload = payload[0]
    if not isinstance(payload, dict):
        return {}
    err = payload.get("error", payload)
    return err if isinstance(err, dict) else {"message": str(err)}


def spend_stop_hint(provider: str, status: int | None, payload) -> str | None:
    """Return a provider-specific explanation when the error means 'a spending limit stopped you'."""
    err = _error_obj(payload)
    code = str(err.get("code") or "")
    etype = str(err.get("type") or "")
    gstatus = str(err.get("status") or "")
    msg = str(err.get("message") or "")
    details = err.get("details") if isinstance(err.get("details"), dict) else {}
    meta = err.get("metadata") if isinstance(err.get("metadata"), dict) else {}

    if provider == "openai" and status == 429:
        if code in ("project_spend_limit_exceeded", "organization_spend_limit_exceeded"):
            scope = "project" if code.startswith("project") else "organization"
            return (f"{SPEND_STOP}: your {scope} hard spend limit was reached ({code}). This is the cap working. "
                    "Raise it in the OpenAI dashboard's limits settings, wait for the monthly reset, or use the $0 route.")
        if code == "credit_balance_exhausted":
            return (f"{SPEND_STOP}: your prepaid OpenAI credit is used up ({code}). Add credit (keep auto-reload off) "
                    "or use the $0 route. Small overruns can show as a negative balance.")
        if code == "organization_usage_limit_exceeded":
            return f"{SPEND_STOP}: OpenAI's usage-tier monthly limit for your organization was reached ({code})."
    if provider == "anthropic":
        if status == 400 and msg.startswith("You have reached your specified"):
            return (f"{SPEND_STOP}: the spend limit you set in the Claude Console was reached (400). "
                    "Raise or remove it in Settings > Spend limits, or use the $0 route.")
        if status == 429 and (details.get("error_code") == "enforced_spend_limit_reached" or "enforced_spend_limit_reached" in msg):
            return (f"{SPEND_STOP}: your Anthropic usage tier's monthly spend cap was reached (enforced_spend_limit_reached). "
                    "Usage is paused until 00:00 UTC on the 1st of next month unless the limit is raised.")
        if status == 402 or etype == "billing_error" or "credit balance is too low" in msg:
            return f"{SPEND_STOP}: your Anthropic credit balance is used up. Add credit or use the $0 route."
    if provider == "openrouter" and status in (402, 403):
        source = meta.get("limit_source") or details.get("limit_source")
        if source == "openrouter_key_limit":
            return (f"{SPEND_STOP}: this key's own credit limit was reached (limit_source={source}). "
                    "Raise it on the key's page or wait for its daily/weekly/monthly reset.")
        if source:
            return f"{SPEND_STOP}: an OpenRouter budget or guardrail limit was reached (limit_source={source})."
        if status == 402:
            return (f"{SPEND_STOP}: OpenRouter credits are used up, the key hit its credit limit, or the balance is "
                    "negative (which can also block :free models). Add credit or use recorded/Ollama.")
    if provider == "gemini":
        if status == 402:
            return (f"{SPEND_STOP}: your Gemini prepay balance hit $0, which stops every key on that billing account. "
                    "Add credit, or use the free tier / $0 route.")
        if status == 429 and ("RESOURCE_EXHAUSTED" in (gstatus + code + msg)):
            return ("Gemini quota exhausted (429 RESOURCE_EXHAUSTED): a free-tier or spend-based rate limit. "
                    "Wait for the window to reset, or switch to recorded mode.")
    return None


class ProviderError(LabError):
    def __init__(self, provider: str, status: int | None, detail: str = "", payload=None):
        self.provider = provider
        self.status = status
        self.spend_stop = False
        hint = spend_stop_hint(provider, status, payload) if payload is not None else None
        if hint:
            self.spend_stop = hint.startswith(SPEND_STOP)
        else:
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
