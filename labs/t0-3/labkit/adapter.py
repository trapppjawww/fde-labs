"""The adapter: one ``complete()`` call, many providers, plus recorded mode.

Messages use one neutral shape on every provider:

  {"role": "user" | "assistant", "content": "text"}
  {"role": "assistant", "content": "text", "tool_calls": [{"id", "name", "arguments": {...}}]}
  {"role": "tool", "tool_call_id": "...", "name": "tool_name", "content": "result text"}

Tools use {"name", "description", "parameters": <JSON Schema>}. Append ``completion.message``
to your history to continue a tool loop; it carries any provider state (thinking blocks,
reasoning items, thought signatures) the provider needs back, under keys starting with "_".
Those keys never affect fixture keys.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import reasoning as _reasoning
from .config import Settings, load_settings
from .errors import LabError, ProviderError
from .reference import guard_reference_run
from .pricing import estimate_cost, load_prices

ANTHROPIC_VERSION = "2023-06-01"
_FIXTURE_LOCK = threading.Lock()  # parallel samples of one request share a fixture file


@dataclass
class Completion:
    text: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int  # billed output, reasoning/thinking tokens included
    latency_ms: int
    cost_usd: float | None
    mode: str  # "live" or "recorded"
    fixture: str | None = None
    recorded_latency_ms: int | None = None  # recorded mode: how long the original live call took
    reasoning_tokens: int | None = None  # hidden reasoning tokens, when the provider reports them
    reasoning_effort: str | None = None  # the effort labkit sent (None = provider default / not applicable)
    route: str = ""
    tool_calls: list = field(default_factory=list)  # [{"id", "name", "arguments": dict}]
    stop_reason: str | None = None
    raw: dict = field(default_factory=dict, repr=False)
    provider_state: dict = field(default_factory=dict, repr=False)

    @property
    def visible_output_tokens(self) -> int:
        return max(0, self.output_tokens - (self.reasoning_tokens or 0))

    @property
    def message(self) -> dict:
        """The assistant turn in neutral form, ready to append to your message history."""
        m: dict = {"role": "assistant", "content": self.text}
        if self.tool_calls:
            m["tool_calls"] = [dict(tc) for tc in self.tool_calls]
        m.update(self.provider_state)
        return m

    def summary(self) -> dict:
        d = asdict(self)
        for k in ("raw", "text", "provider_state", "tool_calls"):
            d.pop(k, None)
        d["tool_call_count"] = len(self.tool_calls)
        return d


def _neutral(messages: list[dict]) -> list[dict]:
    """Drop provider-state keys (leading underscore) so fixture keys stay provider-neutral."""
    return [{k: v for k, v in m.items() if not str(k).startswith("_")} for m in messages]


def request_key(messages: list[dict], system: str | None, max_tokens: int, temperature: float | None = None,
                tools: list[dict] | None = None, tool_choice: str | None = None) -> str:
    """Provider-neutral fixture key: same request -> same recording on any provider.

    Temperature, tools and tool_choice are part of the key only when set, so older
    recordings stay valid. Repeated samples of one request share a key.
    """
    payload = {"system": system or "", "messages": _neutral(messages), "max_tokens": max_tokens}
    if temperature is not None:
        payload["temperature"] = temperature
    if tools:
        payload["tools"] = tools
    if tool_choice:
        payload["tool_choice"] = tool_choice
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def describe_settings(s: Settings) -> str:
    key_state = "not needed" if s.key_env is None else ("set" if s.has_key else f"MISSING ({s.key_env})")
    model = s.model or "(default)"
    api = f" api={s.api}" if s.api else ""
    return f"provider={s.provider}{api} model={model} key={key_state} record={'on' if s.record else 'off'}"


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


def _args(value) -> dict:
    if isinstance(value, dict):
        return value
    try:
        out = json.loads(value or "{}")
        return out if isinstance(out, dict) else {"_value": out}
    except (TypeError, json.JSONDecodeError):
        return {"_unparsed": str(value)}


def _tool_text(m: dict) -> str:
    c = m.get("content", "")
    return c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)


@dataclass
class _Req:
    messages: list
    system: str | None
    max_tokens: int
    temperature: float | None
    tools: list | None
    tool_choice: str | None
    rplan: dict


@dataclass
class _Resp:
    text: str
    tin: int
    tout: int
    model: str
    raw: dict
    tool_calls: list = field(default_factory=list)
    stop: str | None = None
    state: dict = field(default_factory=dict)


# ---- OpenAI Chat Completions shape (openai chat, openrouter, gemini-openai, ollama, lmstudio)

def _call_openai_chat(s: Settings, r: _Req, route: str) -> _Resp:
    msgs = [{"role": "system", "content": r.system}] if r.system else []
    for m in r.messages:
        if m.get("role") == "tool":
            msgs.append({"role": "tool", "tool_call_id": m.get("tool_call_id", ""), "content": _tool_text(m)})
        elif m.get("role") == "assistant" and m.get("tool_calls"):
            msgs.append({"role": "assistant", "content": m.get("content") or "",
                         "tool_calls": [{"id": tc["id"], "type": "function",
                                         "function": {"name": tc["name"], "arguments": json.dumps(tc.get("arguments", {}))}}
                                        for tc in m["tool_calls"]]})
        else:
            msgs.append({"role": m["role"], "content": m.get("content", "")})
    body: dict = {"model": s.model, "messages": msgs}
    # OpenAI deprecates max_tokens for reasoning models; max_completion_tokens covers visible + reasoning.
    body["max_completion_tokens" if route == "openai-chat" else "max_tokens"] = r.max_tokens
    if r.temperature is not None and r.rplan["sampling"]:
        body["temperature"] = r.temperature
    if r.tools:
        body["tools"] = [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                                                          "parameters": t.get("parameters", {"type": "object", "properties": {}})}}
                         for t in r.tools]
        if r.tool_choice:
            body["tool_choice"] = r.tool_choice
    _reasoning.merge(body, r.rplan["fields"])
    headers = {"Authorization": f"Bearer {s.api_key}"} if s.api_key else {}
    raw = _post_json(f"{s.base_url}/chat/completions", headers, body, s.provider, s.timeout_s)
    try:
        choice = raw["choices"][0]
        msg = choice["message"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError(s.provider, None, "Unexpected response shape (no choices[0].message).") from None
    calls = [{"id": tc.get("id") or f"call_{i}", "name": (tc.get("function") or {}).get("name", ""),
              "arguments": _args((tc.get("function") or {}).get("arguments"))}
             for i, tc in enumerate(msg.get("tool_calls") or [])]
    usage = raw.get("usage") or {}
    return _Resp(msg.get("content") or "", int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)),
                 raw.get("model", s.model), raw, calls, choice.get("finish_reason"))


# ---- OpenAI Responses API

def _call_openai_responses(s: Settings, r: _Req, route: str) -> _Resp:
    items: list = []
    for m in r.messages:
        role = m.get("role")
        if role == "tool":
            items.append({"type": "function_call_output", "call_id": m.get("tool_call_id", ""), "output": _tool_text(m)})
        elif role == "assistant" and m.get("_openai_output"):
            items.extend(m["_openai_output"])  # reasoning items + function calls, unchanged and in order
        elif role == "assistant":
            if m.get("content"):
                items.append({"role": "assistant", "content": m["content"]})
            for tc in m.get("tool_calls") or []:
                items.append({"type": "function_call", "call_id": tc["id"], "name": tc["name"],
                              "arguments": json.dumps(tc.get("arguments", {}))})
        else:
            items.append({"role": role, "content": m.get("content", "")})
    body: dict = {"model": s.model, "input": items, "max_output_tokens": r.max_tokens, "store": False,
                  "include": ["reasoning.encrypted_content"]}
    if r.system:
        body["instructions"] = r.system
    if r.temperature is not None and r.rplan["sampling"]:
        body["temperature"] = r.temperature
    if r.tools:
        body["tools"] = [{"type": "function", "name": t["name"], "description": t.get("description", ""),
                          "parameters": t.get("parameters", {"type": "object", "properties": {}})} for t in r.tools]
        if r.tool_choice:
            body["tool_choice"] = r.tool_choice
    _reasoning.merge(body, r.rplan["fields"])
    raw = _post_json(f"{s.base_url}/responses", {"Authorization": f"Bearer {s.api_key}"}, body, s.provider, s.timeout_s)
    output = raw.get("output") or []
    text, calls = "", []
    for it in output:
        if it.get("type") == "message":
            text += "".join(c.get("text", "") for c in it.get("content") or [] if c.get("type") == "output_text")
        elif it.get("type") == "function_call":
            calls.append({"id": it.get("call_id") or it.get("id", ""), "name": it.get("name", ""),
                          "arguments": _args(it.get("arguments"))})
    usage = raw.get("usage") or {}
    return _Resp(text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0)), raw.get("model", s.model),
                 raw, calls, raw.get("status"), {"_openai_output": output})


# ---- Anthropic Messages API

def _call_anthropic(s: Settings, r: _Req, route: str) -> _Resp:
    msgs: list = []
    for m in r.messages:
        role = m.get("role")
        if role == "tool":
            block = {"type": "tool_result", "tool_use_id": m.get("tool_call_id", ""), "content": _tool_text(m)}
            if msgs and msgs[-1]["role"] == "user" and isinstance(msgs[-1]["content"], list) \
                    and all(b.get("type") == "tool_result" for b in msgs[-1]["content"]):
                msgs[-1]["content"].append(block)  # parallel results go back in one user turn
            else:
                msgs.append({"role": "user", "content": [block]})
        elif role == "assistant" and m.get("_anthropic_content"):
            msgs.append({"role": "assistant", "content": m["_anthropic_content"]})  # thinking blocks unchanged
        elif role == "assistant" and m.get("tool_calls"):
            blocks = [{"type": "text", "text": m["content"]}] if m.get("content") else []
            blocks += [{"type": "tool_use", "id": tc["id"], "name": tc["name"], "input": tc.get("arguments", {})}
                       for tc in m["tool_calls"]]
            msgs.append({"role": "assistant", "content": blocks})
        else:
            msgs.append({"role": role, "content": m.get("content", "")})
    body: dict = {"model": s.model, "messages": msgs, "max_tokens": r.max_tokens}
    if r.system:
        body["system"] = r.system
    if r.temperature is not None and r.rplan["sampling"]:
        body["temperature"] = r.temperature
    if r.tools:
        body["tools"] = [{"name": t["name"], "description": t.get("description", ""),
                          "input_schema": t.get("parameters", {"type": "object", "properties": {}})} for t in r.tools]
        if r.tool_choice in ("auto", "none"):
            body["tool_choice"] = {"type": r.tool_choice}
        elif r.tool_choice == "required":
            body["tool_choice"] = {"type": "any"}
    _reasoning.merge(body, r.rplan["fields"])
    headers = {"x-api-key": s.api_key, "anthropic-version": ANTHROPIC_VERSION}
    raw = _post_json(f"{s.base_url}/messages", headers, body, s.provider, s.timeout_s)
    parts = raw.get("content") or []
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text")
    calls = [{"id": p.get("id", ""), "name": p.get("name", ""), "arguments": _args(p.get("input"))}
             for p in parts if isinstance(p, dict) and p.get("type") == "tool_use"]
    usage = raw.get("usage") or {}
    return _Resp(text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0)), raw.get("model", s.model),
                 raw, calls, raw.get("stop_reason"), {"_anthropic_content": parts})


# ---- Gemini generateContent (native)

def _call_gemini_native(s: Settings, r: _Req, route: str) -> _Resp:
    contents: list = []
    for m in r.messages:
        role = m.get("role")
        if role == "tool":
            part = {"functionResponse": {"name": m.get("name", ""), "response": {"result": _tool_text(m)}}}
            tcid = m.get("tool_call_id", "")
            if tcid and not tcid.startswith("gem_"):
                part["functionResponse"]["id"] = tcid
            if contents and contents[-1]["role"] == "user" and all("functionResponse" in p for p in contents[-1]["parts"]):
                contents[-1]["parts"].append(part)
            else:
                contents.append({"role": "user", "parts": [part]})
        elif role == "assistant" and m.get("_gemini_parts"):
            contents.append({"role": "model", "parts": m["_gemini_parts"]})  # keeps thoughtSignature
        elif role == "assistant":
            parts = [{"text": m["content"]}] if m.get("content") else []
            parts += [{"functionCall": {"name": tc["name"], "args": tc.get("arguments", {})}} for tc in m.get("tool_calls") or []]
            contents.append({"role": "model", "parts": parts or [{"text": ""}]})
        else:
            contents.append({"role": "user", "parts": [{"text": m.get("content", "")}]})
    gen: dict = {"maxOutputTokens": r.max_tokens}
    if r.temperature is not None and r.rplan["sampling"]:
        gen["temperature"] = r.temperature
    body: dict = {"contents": contents, "generationConfig": gen}
    if r.system:
        body["systemInstruction"] = {"parts": [{"text": r.system}]}
    if r.tools:
        body["tools"] = [{"functionDeclarations": [{"name": t["name"], "description": t.get("description", ""),
                                                    "parameters": t.get("parameters", {"type": "object", "properties": {}})}
                                                   for t in r.tools]}]
        if r.tool_choice:
            mode = {"auto": "AUTO", "required": "ANY", "none": "NONE"}.get(r.tool_choice)
            if mode:
                body["toolConfig"] = {"functionCallingConfig": {"mode": mode}}
    _reasoning.merge(body, r.rplan["fields"])
    url = f"{s.base_url}/models/{urllib.parse.quote(s.model, safe='')}:generateContent"
    raw = _post_json(url, {"x-goog-api-key": s.api_key}, body, s.provider, s.timeout_s)
    try:
        cand = raw["candidates"][0]
    except (KeyError, IndexError, TypeError):
        raise ProviderError(s.provider, None, "Unexpected response shape (no candidates[0]).") from None
    parts = (cand.get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if "text" in p and not p.get("thought"))
    calls = []
    for i, p in enumerate(parts):
        fc = p.get("functionCall")
        if fc:
            calls.append({"id": fc.get("id") or f"gem_{i}", "name": fc.get("name", ""), "arguments": _args(fc.get("args"))})
    meta = raw.get("usageMetadata") or {}
    # candidatesTokenCount excludes thoughts; both are billed as output.
    tout = int(meta.get("candidatesTokenCount", 0)) + int(meta.get("thoughtsTokenCount", 0))
    return _Resp(text, int(meta.get("promptTokenCount", 0)), tout, raw.get("modelVersion", s.model), raw, calls,
                 cand.get("finishReason"), {"_gemini_parts": parts})


_CALLERS = {
    "openai-chat": _call_openai_chat,
    "openrouter": _call_openai_chat,
    "gemini-openai": _call_openai_chat,
    "local": _call_openai_chat,
    "openai-responses": _call_openai_responses,
    "anthropic": _call_anthropic,
    "gemini-native": _call_gemini_native,
}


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


def _save_fixture(lab_dir: Path, key: str, request: dict, sample, c: Completion, fixture_set: str = "") -> Path:
    with _FIXTURE_LOCK:
        return _save_fixture_locked(lab_dir, key, request, sample, c, fixture_set)


def _save_fixture_locked(lab_dir, key, request, sample, c, fixture_set) -> Path:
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
    if c.tool_calls:
        response["tool_calls"] = c.tool_calls
    if c.reasoning_tokens is not None:
        response["reasoning_tokens"] = c.reasoning_tokens
    if c.reasoning_effort:
        response["reasoning_effort"] = c.reasoning_effort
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
    tools: list[dict] | None = None,
    tool_choice: str | None = None,
) -> Completion:
    """Send one chat request through the configured provider (or replay it).

    ``sample`` numbers repeated runs of the same request (0, 1, 2, ...). In recorded mode it
    selects which saved response to replay; with LAB_RECORD=1 it stores each run separately.
    ``fixture_set`` (or LAB_FIXTURE_SET) keeps recordings from different models in fixtures/<set>/.
    ``tools`` ({"name","description","parameters"}) turns on native tool calling; the calls come
    back in ``completion.tool_calls``. ``tool_choice`` is "auto", "required" or "none".
    Reasoning effort comes from reasoning.json per route and model (LAB_REASONING_EFFORT overrides).
    """
    s = settings or load_settings(lab_dir)
    lab = Path(lab_dir) if lab_dir else s.lab_dir
    guard_reference_run(s)
    tools = list(tools) if tools else None
    if tool_choice not in (None, "auto", "required", "none"):
        raise LabError("tool_choice must be 'auto', 'required' or 'none'.")
    original_max_tokens = max_tokens
    if s.reference:
        # Hosted :free reasoning models need a higher output cap than the short
        # local write-up calls. Floor max_tokens from the route map. Local qwen
        # gold does not set LAB_REFERENCE and is left unchanged.
        lookup = "openrouter" if s.provider in ("openrouter", "recorded") else s.route(with_tools=bool(tools))
        cap = _reasoning.reference_max_tokens(_reasoning.load_map(lab), lookup, s.model)
        if cap is not None:
            max_tokens = max(int(max_tokens), cap)
    key = request_key(messages, system, max_tokens, temperature, tools, tool_choice)
    alt_key = (
        request_key(messages, system, original_max_tokens, temperature, tools, tool_choice)
        if original_max_tokens != max_tokens
        else None
    )
    prices = load_prices(lab)
    fset = s.fixture_set if fixture_set is None else fixture_set

    def _fixture_path(k: str):
        path = fixtures_dir(lab, fset) / f"{k}.json"
        return path if path.is_file() else None

    replay = s.provider == "recorded"
    if not replay and s.record_missing:
        path = _fixture_path(key) or ( _fixture_path(alt_key) if alt_key else None)
        if path is not None:
            fx0 = json.loads(path.read_text(encoding="utf-8"))
            if "responses" in fx0:
                replay = sample is not None and sample < len(fx0["responses"]) and fx0["responses"][sample] is not None
            else:
                replay = sample is None
            if replay and path.stem != key:
                key = path.stem
    if replay:
        if alt_key and not _fixture_path(key) and _fixture_path(alt_key):
            key = alt_key
        fx = _load_fixture(lab, key, fset)
        if "responses" in fx:
            pool = [r for r in fx["responses"] if r]
            r = pool[(sample or 0) % len(pool)]
        else:
            r = fx["response"]
        return Completion(
            text=r["text"],
            provider="recorded",
            model=r.get("model", "recorded"),
            input_tokens=int(r.get("input_tokens", 0)),
            output_tokens=int(r.get("output_tokens", 0)),
            latency_ms=0,
            cost_usd=0.0,  # nothing was spent
            mode="recorded",
            fixture=f"{key}.json",
            recorded_latency_ms=int(r["latency_ms"]) if r.get("latency_ms") is not None else None,
            reasoning_tokens=r.get("reasoning_tokens"),
            reasoning_effort=r.get("reasoning_effort"),
            route="recorded",
            tool_calls=[dict(tc) for tc in r.get("tool_calls") or []],
            raw=fx,
        )

    if s.key_env and not s.api_key:
        raise LabError(
            f"LAB_PROVIDER={s.provider} needs {s.key_env} in your .env file (copy .env.example to .env). "
            "Or use LAB_PROVIDER=recorded for the $0 route. Never paste a key into a website or chat."
        )
    if not s.model:
        raise LabError(f"Set LAB_MODEL in .env to a model your {s.provider} account can use.")

    route = s.route(with_tools=bool(tools))
    rplan = _reasoning.plan(route, s.model, s.reasoning_effort, lab)
    entry = rplan["entry"] or {}
    if tools and route == "openai-chat":
        rule = entry.get("chat_tools")
        if rule == "unsupported":
            raise LabError(f"{s.model} can't call tools through Chat Completions. Use LAB_API=auto or responses.")
        if rule == "effort_none" and rplan["effort"] != "none":
            raise LabError(f"{s.model} calls tools through Chat Completions only at reasoning effort none. "
                           "Set LAB_REASONING_EFFORT=none, or use LAB_API=auto (Responses) to keep reasoning on.")

    # Pre-flight budget guard: worst case = prompt chars/4 in + max_tokens out (reasoning counts toward max_tokens).
    if s.max_usd_per_run is not None:
        approx_in = (sum(len(json.dumps(_neutral([m]))) for m in messages) + len(system or "")
                     + (len(json.dumps(tools)) if tools else 0)) // 4
        worst = estimate_cost(prices, s.model, approx_in, max_tokens)
        if worst is not None and worst > s.max_usd_per_run:
            raise LabError(
                f"Budget guard: this call could cost up to ${worst:.4f}, above LAB_MAX_USD_PER_RUN="
                f"{s.max_usd_per_run}. Lower max_tokens or raise the limit."
            )

    req = _Req(list(messages), system, max_tokens, temperature, tools, tool_choice, rplan)
    t0 = time.monotonic()
    resp = _CALLERS[route](s, req, route)
    latency = int((time.monotonic() - t0) * 1000)
    c = Completion(
        text=resp.text,
        provider=s.provider,
        model=resp.model,
        input_tokens=resp.tin,
        output_tokens=resp.tout,
        latency_ms=latency,
        cost_usd=0.0 if s.provider in ("ollama", "lmstudio") else estimate_cost(prices, s.model, resp.tin, resp.tout),
        mode="live",
        reasoning_tokens=_reasoning.reasoning_tokens(resp.raw),
        reasoning_effort=rplan["effort"],
        route=route,
        tool_calls=resp.tool_calls,
        stop_reason=resp.stop,
        raw=resp.raw,
        provider_state=resp.state,
    )
    if s.record:
        request = {"system": system or "", "messages": _neutral(messages), "max_tokens": max_tokens}
        if temperature is not None:
            request["temperature"] = temperature
        if tools:
            request["tools"] = tools
        if tool_choice:
            request["tool_choice"] = tool_choice
        c.fixture = _save_fixture(lab, key, request, sample, c, fset).name
    return c
