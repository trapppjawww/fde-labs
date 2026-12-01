"""The adapter: one ``complete()`` call, many providers, plus recorded mode."""

from __future__ import annotations

import hashlib
import json
import threading
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .config import Settings, load_settings
from .errors import LabError, ProviderError
from .pricing import estimate_cost, load_prices

ANTHROPIC_VERSION = "2023-06-01"
_FIXTURE_LOCK = threading.Lock()  # parallel samples of one request share a fixture file


@dataclass
class Completion:
    text: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    cost_usd: float | None
    mode: str  # "live" or "recorded"
    fixture: str | None = None
    recorded_latency_ms: int | None = None  # recorded mode: how long the original live call took
    raw: dict = field(default_factory=dict, repr=False)

    def summary(self) -> dict:
        d = asdict(self)
        d.pop("raw", None)
        d.pop("text", None)
        return d


def request_key(messages: list[dict], system: str | None, max_tokens: int, temperature: float | None = None) -> str:
    """Provider-neutral fixture key: same request -> same recording on any provider.

    Temperature is part of the key only when set, so older recordings stay valid.
    Repeated samples of one request share a key; the fixture holds a list of responses.
    """
    payload = {"system": system or "", "messages": messages, "max_tokens": max_tokens}
    if temperature is not None:
        payload["temperature"] = temperature
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def describe_settings(s: Settings) -> str:
    key_state = "not needed" if s.key_env is None else ("set" if s.has_key else f"MISSING ({s.key_env})")
    model = s.model or "(default)"
    return f"provider={s.provider} model={model} key={key_state} record={'on' if s.record else 'off'}"


# ---------------------------------------------------------------- HTTP

def _post_json(url: str, headers: dict, body: dict, provider: str, timeout: float) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    for k, v in headers.items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail, payload = "", None
        try:
            payload = json.loads(e.read().decode("utf-8", "replace"))
            body = payload[0] if isinstance(payload, list) and payload else payload
            err = body.get("error", body) if isinstance(body, dict) else body
            detail = err.get("message", "") if isinstance(err, dict) else str(err)
        except Exception:  # noqa: BLE001 - best effort only
            pass
        raise ProviderError(provider, e.code, detail, payload) from None
    except urllib.error.URLError as e:
        hint = ""
        if provider in ("ollama", "lmstudio"):
            hint = " Is the local server running? (ollama serve / LM Studio 'Start Server')"
        raise ProviderError(provider, None, f"Could not connect to {url}: {e.reason}.{hint}") from None
    except TimeoutError:
        raise ProviderError(provider, 408, "") from None


def _call_openai_style(s: Settings, messages, system, max_tokens, temperature) -> tuple[str, int, int, str, dict]:
    msgs = ([{"role": "system", "content": system}] if system else []) + list(messages)
    body = {"model": s.model, "messages": msgs, "max_tokens": max_tokens}
    if temperature is not None:
        body["temperature"] = temperature
    # TODO(research): parameter shapes are best guesses pending Research: OpenAI/Gemini-compat
    # `reasoning_effort`, OpenRouter `reasoning: {effort}`; Anthropic effort control not sent yet.
    if s.reasoning_effort and s.provider in ("openai", "gemini"):
        body["reasoning_effort"] = s.reasoning_effort
    elif s.reasoning_effort and s.provider == "openrouter":
        body["reasoning"] = {"effort": s.reasoning_effort}
    headers = {}
    if s.api_key:
        headers["Authorization"] = f"Bearer {s.api_key}"
    raw = _post_json(f"{s.base_url}/chat/completions", headers, body, s.provider, s.timeout_s)
    try:
        text = raw["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError):
        raise ProviderError(s.provider, None, "Unexpected response shape (no choices[0].message).") from None
    usage = raw.get("usage") or {}
    return text, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)), raw.get("model", s.model), raw


def _call_anthropic(s: Settings, messages, system, max_tokens, temperature) -> tuple[str, int, int, str, dict]:
    body = {"model": s.model, "messages": list(messages), "max_tokens": max_tokens}
    if system:
        body["system"] = system
    if temperature is not None:
        body["temperature"] = temperature
    headers = {"x-api-key": s.api_key, "anthropic-version": ANTHROPIC_VERSION}
    raw = _post_json(f"{s.base_url}/messages", headers, body, s.provider, s.timeout_s)
    parts = raw.get("content") or []
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text")
    usage = raw.get("usage") or {}
    return text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0)), raw.get("model", s.model), raw


# ---------------------------------------------------------------- recorded

def fixtures_dir(lab_dir: Path, fixture_set: str = "") -> Path:
    """fixtures/ by default; fixtures/<set>/ when a lab keeps recordings from several models apart."""
    base = Path(lab_dir) / "fixtures"
    return base / fixture_set if fixture_set else base


def _load_fixture(lab_dir: Path, key: str, fixture_set: str = "") -> dict:
    path = fixtures_dir(lab_dir, fixture_set) / f"{key}.json"
    if not path.is_file():
        raise LabError(
            f"No recording for this request (fixture {key}.json not found in {fixtures_dir(lab_dir, fixture_set)}).\n"
            "  Recorded mode can only replay requests that were recorded. Use the lab's default prompt, "
            "or switch to a live provider (or Ollama) and set LAB_RECORD=1 to record a new fixture."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def _save_fixture(lab_dir: Path, key: str, messages, system, max_tokens, temperature, sample, c: Completion,
                  fixture_set: str = "") -> Path:
    with _FIXTURE_LOCK:
        return _save_fixture_locked(lab_dir, key, messages, system, max_tokens, temperature, sample, c, fixture_set)


def _save_fixture_locked(lab_dir, key, messages, system, max_tokens, temperature, sample, c, fixture_set) -> Path:
    d = fixtures_dir(lab_dir, fixture_set)
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{key}.json"
    response = {
        "text": c.text,
        "model": c.model,
        "provider": c.provider,
        "input_tokens": c.input_tokens,
        "output_tokens": c.output_tokens,
        "latency_ms": c.latency_ms,
    }
    request = {"system": system or "", "messages": messages, "max_tokens": max_tokens}
    if temperature is not None:
        request["temperature"] = temperature
    meta = {"recorded_at": time.strftime("%Y-%m-%d"), "source": "live recording via labkit LAB_RECORD=1"}
    if sample is None:
        fixture = {"key": key, "request": request, "response": response, "meta": meta}
    else:
        old = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        responses = list(old.get("responses", []))
        while len(responses) <= sample:
            responses.append(None)
        responses[sample] = response
        fixture = {"key": key, "request": request, "responses": responses, "meta": meta}
    path.write_text(json.dumps(fixture, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------- public API

def complete(
    messages: list[dict],
    *,
    system: str | None = None,
    max_tokens: int = 256,
    temperature: float | None = None,
    settings: Settings | None = None,
    lab_dir: Path | str | None = None,
    sample: int | None = None,
    fixture_set: str | None = None,
) -> Completion:
    """Send one chat request through the configured provider (or replay it).

    ``sample`` numbers repeated runs of the same request (0, 1, 2, ...). In recorded mode it
    selects which saved response to replay; with LAB_RECORD=1 it stores each run separately.
    ``fixture_set`` (or LAB_FIXTURE_SET) keeps recordings from different models in fixtures/<set>/.
    """
    s = settings or load_settings(lab_dir)
    lab = Path(lab_dir) if lab_dir else s.lab_dir
    key = request_key(messages, system, max_tokens, temperature)
    prices = load_prices(lab)
    fset = s.fixture_set if fixture_set is None else fixture_set

    replay = s.provider == "recorded"
    if not replay and s.record_missing:
        path = fixtures_dir(lab, fset) / f"{key}.json"
        if path.is_file():
            fx0 = json.loads(path.read_text(encoding="utf-8"))
            if "responses" in fx0:
                replay = sample is not None and sample < len(fx0["responses"]) and fx0["responses"][sample] is not None
            else:
                replay = sample is None
    if replay:
        fx = _load_fixture(lab, key, fset)
        if "responses" in fx:
            pool = [r for r in fx["responses"] if r]
            r = pool[(sample or 0) % len(pool)]
        else:
            r = fx["response"]
        model = r.get("model", "recorded")
        return Completion(
            text=r["text"],
            provider="recorded",
            model=model,
            input_tokens=int(r.get("input_tokens", 0)),
            output_tokens=int(r.get("output_tokens", 0)),
            latency_ms=0,
            cost_usd=0.0,  # nothing was spent
            mode="recorded",
            fixture=f"{key}.json",
            recorded_latency_ms=int(r["latency_ms"]) if r.get("latency_ms") is not None else None,
            raw=fx,
        )

    if s.key_env and not s.api_key:
        raise LabError(
            f"LAB_PROVIDER={s.provider} needs {s.key_env} in your .env file (copy .env.example to .env). "
            "Or use LAB_PROVIDER=recorded for the $0 route. Never paste a key into a website or chat."
        )
    if not s.model:
        raise LabError(f"Set LAB_MODEL in .env to a model your {s.provider} account can use.")

    # Simple pre-flight budget guard: worst case = prompt chars/4 in + max_tokens out.
    if s.max_usd_per_run is not None:
        approx_in = sum(len(str(m.get("content", ""))) for m in messages) // 4 + len(system or "") // 4
        worst = estimate_cost(prices, s.model, approx_in, max_tokens)
        if worst is not None and worst > s.max_usd_per_run:
            raise LabError(
                f"Budget guard: this call could cost up to ${worst:.4f}, above LAB_MAX_USD_PER_RUN="
                f"{s.max_usd_per_run}. Lower max_tokens or raise the limit."
            )

    call = _call_anthropic if s.style == "anthropic" else _call_openai_style
    t0 = time.monotonic()
    text, tin, tout, model, raw = call(s, messages, system, max_tokens, temperature)
    latency = int((time.monotonic() - t0) * 1000)
    c = Completion(
        text=text,
        provider=s.provider,
        model=model,
        input_tokens=tin,
        output_tokens=tout,
        latency_ms=latency,
        cost_usd=0.0 if s.provider in ("ollama", "lmstudio") else estimate_cost(prices, s.model, tin, tout),
        mode="live",
        raw=raw,
    )
    if s.record:
        c.fixture = _save_fixture(lab, key, messages, system, max_tokens, temperature, sample, c, fset).name
    return c
