from __future__ import annotations

from typing import Protocol

from .http import request


class ModelClient(Protocol):
    def complete(self, prompt: str) -> str: ...


class HttpModel:
    """OpenAI-compatible chat completions client. Point base_url at a hosted or on-prem gateway."""

    def __init__(self, base_url: str, model: str, timeout: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def complete(self, prompt: str) -> str:
        url = self.base_url + "/chat/completions"
        status, body = request(
            "POST",
            url,
            json_body={
                "model": self.model,
                "temperature": 0,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=self.timeout,
        )
        if status >= 400:
            raise RuntimeError(f"model HTTP {status} at {url}")
        if isinstance(body, dict):
            choices = body.get("choices") or []
            if choices:
                msg = (choices[0].get("message") or {}).get("content") or ""
                return str(msg)
        raise RuntimeError(f"unexpected model body from {url}")
