"""t0-3 · Baseline diagnostic: a small chat REST client with retries.

Target: about 90 minutes. Start the clock with `python diagnostic.py start`, grade with
`python diagnostic.py grade`. Standard library only (urllib, json, asyncio, time, random).

Spec (the tests in tests/test_client.py are the full contract):

ChatClient(base_url, style="openai" | "anthropic", api_key="", model="test-model",
           max_retries=3, timeout=5.0, backoff_base=0.5, sleep=time.sleep)

  .complete(prompt, system=None, max_tokens=64) -> {"text": str, "input_tokens": int,
                                                   "output_tokens": int, "attempts": int}
    * openai style:    POST {base_url}/chat/completions, header Authorization: Bearer <key>,
                       body {"model", "messages", "max_tokens"}; system goes first in messages.
    * anthropic style: POST {base_url}/messages, headers x-api-key and anthropic-version: 2023-06-01,
                       body {"model", "messages", "max_tokens"} plus top-level "system" if given.
    * Retry on 429, any 5xx, timeouts and connection errors, up to max_retries RETRIES
      (so at most max_retries + 1 attempts). Do NOT retry other 4xx.
    * Wait between attempts with exponential backoff: backoff_base * 2**retry_index (+ optional
      jitter up to backoff_base). If the response has a Retry-After header (seconds), wait at least that.
      Always wait via self.sleep(seconds) so tests run instantly.
    * Validate a 200 body against schemas/ (see schema.py). Invalid JSON or schema errors ->
      raise ClientError(status=None) without retrying.
    * Failures raise ClientError(message, status). Never include the API key in any message.

  async .complete_many(prompts, concurrency=4) -> list of results in the same order as prompts,
    with at most `concurrency` requests in flight at once (hint: asyncio.Semaphore + asyncio.to_thread).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from schema import load_schema, validate  # noqa: E402,F401  (use these to validate 200 bodies)


class ClientError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class ChatClient:
    def __init__(self, base_url: str, style: str = "openai", api_key: str = "", model: str = "test-model",
                 max_retries: int = 3, timeout: float = 5.0, backoff_base: float = 0.5, sleep=time.sleep):
        self.base_url = base_url.rstrip("/")
        self.style = style
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self.timeout = timeout
        self.backoff_base = backoff_base
        self.sleep = sleep

    def complete(self, prompt: str, system: str | None = None, max_tokens: int = 64) -> dict:
        raise NotImplementedError("TODO: complete")

    async def complete_many(self, prompts: list[str], concurrency: int = 4) -> list[dict]:
        raise NotImplementedError("TODO: complete_many")
