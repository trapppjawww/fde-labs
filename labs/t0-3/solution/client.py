"""t0-3 · Reference client (what CI runs). Try the starter first."""

from __future__ import annotations

import asyncio
import json
import random
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from schema import load_schema, validate  # noqa: E402

RETRYABLE = {429}


class ClientError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class ChatClient:
    def __init__(self, base_url: str, style: str = "openai", api_key: str = "", model: str = "test-model",
                 max_retries: int = 3, timeout: float = 5.0, backoff_base: float = 0.5, sleep=time.sleep):
        if style not in ("openai", "anthropic"):
            raise ValueError("style must be 'openai' or 'anthropic'")
        self.base_url = base_url.rstrip("/")
        self.style = style
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self.timeout = timeout
        self.backoff_base = backoff_base
        self.sleep = sleep
        self._schema = load_schema("openai_chat_response" if style == "openai" else "anthropic_messages_response")

    # -- request shaping ------------------------------------------------------
    def _request(self, prompt: str, system: str | None, max_tokens: int) -> urllib.request.Request:
        if self.style == "openai":
            msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
            body = {"model": self.model, "messages": msgs, "max_tokens": max_tokens}
            url, headers = f"{self.base_url}/chat/completions", {"Authorization": f"Bearer {self.api_key}"}
        else:
            body = {"model": self.model, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens}
            if system:
                body["system"] = system
            url = f"{self.base_url}/messages"
            headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
        req.add_header("Content-Type", "application/json")
        for k, v in headers.items():
            req.add_header(k, v)
        return req

    def _parse(self, payload: dict) -> tuple[str, int, int]:
        if self.style == "openai":
            return (payload["choices"][0]["message"]["content"], payload["usage"]["prompt_tokens"],
                    payload["usage"]["completion_tokens"])
        text = "".join(p.get("text", "") for p in payload["content"] if p.get("type") == "text")
        return text, payload["usage"]["input_tokens"], payload["usage"]["output_tokens"]

    def _wait(self, retry_index: int, retry_after: str | None) -> None:
        delay = self.backoff_base * (2 ** retry_index) + random.uniform(0, self.backoff_base)
        if retry_after:
            try:
                delay = max(delay, float(retry_after))
            except ValueError:
                pass
        self.sleep(delay)

    # -- public API -------------------------------------------------------------
    def complete(self, prompt: str, system: str | None = None, max_tokens: int = 64) -> dict:
        last: ClientError | None = None
        for attempt in range(self.max_retries + 1):
            retry_after = None
            try:
                with urllib.request.urlopen(self._request(prompt, system, max_tokens), timeout=self.timeout) as resp:
                    raw = resp.read()
                try:
                    payload = json.loads(raw)
                except (json.JSONDecodeError, UnicodeDecodeError):
                    raise ClientError("response body is not valid JSON", None) from None
                errors = validate(payload, self._schema)
                if errors:
                    raise ClientError("response failed schema validation: " + "; ".join(errors[:3]), None)
                text, tin, tout = self._parse(payload)
                return {"text": text, "input_tokens": tin, "output_tokens": tout, "attempts": attempt + 1}
            except urllib.error.HTTPError as e:
                if e.code not in RETRYABLE and not 500 <= e.code < 600:
                    raise ClientError(f"request failed with HTTP {e.code} (not retryable)", e.code) from None
                retry_after = e.headers.get("Retry-After")
                last = ClientError(f"HTTP {e.code} after {attempt + 1} attempt(s)", e.code)
            except (TimeoutError, socket.timeout):
                last = ClientError(f"timed out after {attempt + 1} attempt(s)", None)
            except urllib.error.URLError as e:
                if isinstance(e.reason, (TimeoutError, socket.timeout)):
                    last = ClientError(f"timed out after {attempt + 1} attempt(s)", None)
                else:
                    last = ClientError(f"connection error: {e.reason}", None)
            if attempt < self.max_retries:
                self._wait(attempt, retry_after)
        assert last is not None
        raise last

    async def complete_many(self, prompts: list[str], concurrency: int = 4) -> list[dict]:
        sem = asyncio.Semaphore(concurrency)

        async def one(p: str) -> dict:
            async with sem:
                return await asyncio.to_thread(self.complete, p)

        return list(await asyncio.gather(*(one(p) for p in prompts)))
