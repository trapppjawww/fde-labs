"""YOUR connector. This first version was written straight from the vendor docs (docs/*.md), and it
works on a good day. Your job: make it survive the real APIs. Run `python run.py` to watch it fail,
and `python -m unittest discover -s tests` for the details.

Keep the class and method names and signatures: the tests, the sync job and agent_tools.py use them.

TODO list (the lesson explains each):
  1. Timeouts on every request.
  2. Retries: only for timeouts, connection errors, 429, 502, 503, 504; only when the request is
     safe to repeat (GET/HEAD/PUT/DELETE/OPTIONS, an Idempotency-Key header, or retry_unsafe=True);
     honor Retry-After, else exponential backoff with full jitter capped at max_delay; stop after
     max_attempts in total. Use self.sleep, never time.sleep directly (tests pass a fake).
  3. Errors: raise ApiError with the server's status, code and message; no retry on other 4xx.
  4. Never send credentials to another host (an absolute URL must match base_url's origin).
  5. Log each attempt through self.log (method, url, status, attempt, wait), never headers,
     bodies or secrets. Keep secrets out of error messages and repr() too.
  6. Helpdesk: the docs are wrong about pagination. Find out what the API really does.
  7. CRM: reuse the OAuth token; on 401 INVALID_SESSION_ID get a new one and retry once.
     Check the docs' claims about the Account external ID field and what an upsert returns.
"""

from __future__ import annotations

import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Iterator


class ApiError(Exception):
    def __init__(self, status: int | None, code: str, message: str, *, method: str = "", url: str = "",
                 attempts: int = 1):
        self.status, self.code, self.message = status, code, message
        self.method, self.url, self.attempts = method, url, attempts
        super().__init__(f"{method} {url}: {status} {code}: {message}")


@dataclass
class Response:
    status: int
    headers: dict
    data: object


@dataclass
class HttpClient:
    base_url: str
    auth: Callable[[], dict] | None = None
    timeout: float = 5.0
    max_attempts: int = 4
    base_delay: float = 0.5
    max_delay: float = 8.0
    sleep: Callable[[float], None] = time.sleep
    rng: random.Random = field(default_factory=lambda: random.Random(0))
    log: Callable[[dict], None] | None = None

    def request(self, method: str, path_or_url: str, *, params: dict | None = None, json_body=None,
                form: dict | None = None, headers: dict | None = None, retry_unsafe: bool = False,
                use_auth: bool = True) -> Response:
        url = path_or_url if path_or_url.startswith("http") else self.base_url.rstrip("/") + path_or_url
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params, safe="[]")
        h = dict(headers or {})
        if use_auth and self.auth:
            h.update(self.auth())
        body = None
        if json_body is not None:
            body, h["Content-Type"] = json.dumps(json_body).encode(), "application/json"
        elif form is not None:
            body, h["Content-Type"] = urllib.parse.urlencode(form).encode(), "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=body, method=method.upper(), headers=h)
        if self.log:
            self.log({"method": method, "url": url, "headers": h})  # TODO: this leaks the token
        try:
            with urllib.request.urlopen(req) as r:  # TODO: no timeout
                raw = r.read()
                return Response(r.status, dict(r.headers), json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:  # TODO: no retries, and the server's error details are dropped
            raise ApiError(e.code, "HTTP_ERROR", "request failed", method=method, url=url) from None


class HelpdeskClient:
    def __init__(self, base_url: str, token: str, **http):
        self.token = token
        self.http = HttpClient(base_url, auth=lambda: {"Authorization": f"Bearer {self.token}"}, **http)

    def iter_tickets(self, page_size: int = 10, max_pages: int = 1000) -> Iterator[dict]:
        page = 1  # as documented: ?page=N&per_page=N until next_page is null
        while page <= max_pages:
            data = self.http.request("GET", "/api/v2/tickets.json", params={"page": page, "per_page": page_size}).data
            yield from data["tickets"]
            if not data.get("next_page"):
                return
            page += 1

    def get_user(self, user_id) -> dict:
        return self.http.request("GET", f"/api/v2/users/{user_id}.json").data["user"]

    def set_external_id(self, ticket_id, external_id: str) -> dict:
        return self.http.request("PUT", f"/api/v2/tickets/{ticket_id}.json",
                                 json_body={"ticket": {"external_id": external_id}}).data["ticket"]


API = "/services/data/v62.0"


class CrmClient:
    def __init__(self, base_url: str, client_id: str, client_secret: str, **http):
        self.client_id, self.client_secret = client_id, client_secret
        self.http = HttpClient(base_url, auth=self._auth_header, **http)

    def _auth_header(self) -> dict:
        tok = self.http.request("POST", "/services/oauth2/token", use_auth=False, form={
            "grant_type": "client_credentials", "client_id": self.client_id,
            "client_secret": self.client_secret}).data["access_token"]  # TODO: a new token on every call
        return {"Authorization": f"Bearer {tok}"}

    def call(self, method: str, path: str, **kw) -> Response:
        """Any CRM call under /services/data/v62.0 (agent_tools.py uses this too)."""
        return self.http.request(method, API + path, **kw)

    def account_by_domain(self, domain: str) -> dict | None:
        try:
            return self.call("GET", f"/sobjects/Account/Domain__c/{domain}").data
        except ApiError as e:
            if e.status == 404:
                return None
            raise

    def upsert(self, obj: str, ext_field: str, value: str, fields: dict) -> dict:
        r = self.call("PATCH", f"/sobjects/{obj}/{ext_field}/{value}", json_body=fields)
        # The docs say 204 No Content, so look the record up to get its Id.
        return {"id": self.call("GET", f"/sobjects/{obj}/{ext_field}/{value}").data["Id"]}

    def upsert_contact(self, email: str, first: str, last: str, account_id: str) -> dict:
        return self.upsert("Contact", "Email__c", email, {"FirstName": first, "LastName": last, "AccountId": account_id})

    def upsert_case(self, ticket_id, fields: dict) -> dict:
        r = self.call("POST", "/sobjects/Case", json_body={**fields, "Helpdesk_Ticket_Id__c": str(ticket_id)})
        return {"id": r.data["id"]}  # TODO: what happens when this POST times out and the job is rerun?
