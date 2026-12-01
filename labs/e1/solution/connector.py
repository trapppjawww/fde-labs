"""Reference connector: a small HTTP client that survives flaky APIs, plus helpdesk and CRM clients.

Standard library only (urllib). The design rules, in the order the lesson teaches them:
- Every request has a timeout.
- Retry only what is safe to retry: idempotent methods, or writes made idempotent
  (an Idempotency-Key header, or an upsert by external ID). Never retry a plain POST create.
- Retry only what can succeed later: timeouts, connection errors, 429, 502, 503, 504.
  Honor Retry-After; otherwise exponential backoff with full jitter, capped.
- Refresh an expired OAuth token once, then fail loudly.
- Never follow a link to another host with our credentials on it.
- Never put a secret in a log line or an error message.
"""

from __future__ import annotations

import json
import random
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Iterator

IDEMPOTENT_METHODS = {"GET", "HEAD", "PUT", "DELETE", "OPTIONS"}
RETRYABLE_STATUS = {429, 502, 503, 504}
MAX_RETRY_AFTER = 60.0


class ApiError(Exception):
    """A request that failed for good. Carries what a caller (or an agent) needs to decide what to do."""

    def __init__(self, status: int | None, code: str, message: str, *, method: str = "", url: str = "",
                 attempts: int = 1):
        self.status, self.code, self.message = status, code, message
        self.method, self.url, self.attempts = method, url, attempts
        where = f"{method} {url}".strip()
        super().__init__(f"{where}: {status or 'no response'} {code}: {message} (after {attempts} attempt(s))")


@dataclass
class Response:
    status: int
    headers: dict
    data: object


@dataclass
class HttpClient:
    base_url: str
    auth: Callable[[], dict] | None = None   # returns auth headers; called on every attempt
    timeout: float = 5.0
    max_attempts: int = 4
    base_delay: float = 0.5
    max_delay: float = 8.0
    sleep: Callable[[float], None] = time.sleep
    rng: random.Random = field(default_factory=lambda: random.Random(0))
    log: Callable[[dict], None] | None = None

    def _origin(self, url: str) -> tuple:
        u = urllib.parse.urlsplit(url)
        return (u.scheme, u.hostname, u.port)

    def url_for(self, path_or_url: str) -> str:
        if path_or_url.startswith(("http://", "https://")):
            if self._origin(path_or_url) != self._origin(self.base_url):
                raise ApiError(None, "FOREIGN_URL", "refusing to send credentials to another host "
                               f"({urllib.parse.urlsplit(path_or_url).netloc}); expected {urllib.parse.urlsplit(self.base_url).netloc}",
                               url=path_or_url)
            return path_or_url
        return self.base_url.rstrip("/") + "/" + path_or_url.lstrip("/")

    def _note(self, **kw):
        if self.log:
            self.log(kw)  # method, url, status, attempt, wait: never headers or bodies

    def request(self, method: str, path_or_url: str, *, params: dict | None = None, json_body=None,
                form: dict | None = None, headers: dict | None = None, retry_unsafe: bool = False,
                use_auth: bool = True) -> Response:
        method = method.upper()
        url = self.url_for(path_or_url)
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params, safe="[]")
        headers = dict(headers or {})
        safe = method in IDEMPOTENT_METHODS or retry_unsafe or "Idempotency-Key" in headers
        body = None
        if json_body is not None:
            body = json.dumps(json_body).encode()
            headers["Content-Type"] = "application/json"
        elif form is not None:
            body = urllib.parse.urlencode(form).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        last: ApiError | None = None
        for attempt in range(1, self.max_attempts + 1):
            h = dict(headers)
            if use_auth and self.auth:
                h.update(self.auth())
            req = urllib.request.Request(url, data=body, method=method, headers=h)
            retry_after = None
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    resp = Response(r.status, dict(r.headers), _decode(r.read()))
                self._note(method=method, url=_safe_url(url), status=resp.status, attempt=attempt)
                return resp
            except urllib.error.HTTPError as e:
                data = _decode(e.read())
                code, msg = _error_fields(data, e.code)
                last = ApiError(e.code, code, msg, method=method, url=_safe_url(url), attempts=attempt)
                self._note(method=method, url=_safe_url(url), status=e.code, attempt=attempt, code=code)
                if e.code not in RETRYABLE_STATUS:
                    raise last from None
                retry_after = _retry_after(e.headers.get("Retry-After"))
            except (TimeoutError, socket.timeout, urllib.error.URLError, ConnectionError) as e:
                reason = getattr(e, "reason", e)
                kind = "TIMEOUT" if isinstance(reason, (TimeoutError, socket.timeout)) or "timed out" in str(reason) \
                    else "CONNECTION_ERROR"
                last = ApiError(None, kind, f"no response within {self.timeout}s" if kind == "TIMEOUT"
                                else str(reason), method=method, url=_safe_url(url), attempts=attempt)
                self._note(method=method, url=_safe_url(url), status=None, attempt=attempt, code=kind)
            if not safe:
                last.message += ("; not retried: this write isn't idempotent, so it may or may not have"
                                 " happened. Check before retrying, or use an upsert or Idempotency-Key.")
                last.args = (str(last).split(" (after")[0] + f" (after {attempt} attempt(s))",)
                raise last
            if attempt == self.max_attempts:
                break
            if retry_after is not None and retry_after > MAX_RETRY_AFTER:
                last.message += f"; server asked to wait {retry_after:.0f}s, more than {MAX_RETRY_AFTER:.0f}s"
                break
            wait = retry_after if retry_after is not None else \
                self.rng.uniform(0, min(self.max_delay, self.base_delay * 2 ** (attempt - 1)))
            self._note(method=method, url=_safe_url(url), wait=round(wait, 3), attempt=attempt)
            self.sleep(wait)
        assert last is not None
        raise last


def _decode(raw: bytes):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return raw.decode("utf-8", "replace")[:500]


def _error_fields(data, status: int) -> tuple[str, str]:
    if isinstance(data, list) and data and isinstance(data[0], dict):  # Salesforce style
        return str(data[0].get("errorCode", status)), str(data[0].get("message", ""))
    if isinstance(data, dict):  # Zendesk / OAuth style
        return str(data.get("error", status)), str(data.get("description") or data.get("error_description") or "")
    return str(status), str(data or "")[:200]


def _retry_after(value) -> float | None:
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return None  # an HTTP-date is allowed too; we fall back to backoff


def _safe_url(url: str) -> str:
    """Drop the query values from logged URLs (they can carry emails or tokens); keep the keys."""
    u = urllib.parse.urlsplit(url)
    keys = [k for k, _ in urllib.parse.parse_qsl(u.query, keep_blank_values=True)]
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, "&".join(f"{k}=…" for k in keys), ""))


# ------------------------------------------------------------------ helpdesk
class HelpdeskClient:
    def __init__(self, base_url: str, token: str, **http):
        self._token = token
        self.http = HttpClient(base_url, auth=lambda: {"Authorization": f"Bearer {self._token}"}, **http)

    def __repr__(self):
        return f"HelpdeskClient({self.http.base_url!r})"  # no token

    def iter_tickets(self, page_size: int = 10, max_pages: int = 1000) -> Iterator[dict]:
        """Cursor pagination (the docs say offset; the API says cursor). Stops on has_more=false."""
        url, seen = "/api/v2/tickets.json", set()
        params: dict | None = {"page[size]": page_size}
        for _ in range(max_pages):
            data = self.http.request("GET", url, params=params).data
            for t in data["tickets"]:
                if t["id"] not in seen:
                    seen.add(t["id"])
                    yield t
            if not data.get("meta", {}).get("has_more"):
                return
            nxt = (data.get("links") or {}).get("next")
            if not nxt or nxt == url:
                raise ApiError(None, "PAGINATION", "has_more is true but there's no new links.next", url=url)
            url, params = nxt, None
        raise ApiError(None, "PAGINATION", f"more than {max_pages} pages; stopping", url=url)

    def get_user(self, user_id) -> dict:
        return self.http.request("GET", f"/api/v2/users/{int(user_id)}.json").data["user"]

    def set_external_id(self, ticket_id, external_id: str) -> dict:
        return self.http.request("PUT", f"/api/v2/tickets/{int(ticket_id)}.json",
                                 json_body={"ticket": {"external_id": external_id}}).data["ticket"]


# ------------------------------------------------------------------ CRM
API = "/services/data/v62.0"


class CrmClient:
    def __init__(self, base_url: str, client_id: str, client_secret: str, **http):
        self._cid, self._secret = client_id, client_secret
        self._token: str | None = None
        self.http = HttpClient(base_url, auth=self._auth_header, **http)

    def __repr__(self):
        return f"CrmClient({self.http.base_url!r})"  # no secrets

    def _auth_header(self) -> dict:
        if self._token is None:
            self._token = self._fetch_token()
        return {"Authorization": f"Bearer {self._token}"}

    def _fetch_token(self) -> str:
        r = self.http.request("POST", "/services/oauth2/token", use_auth=False, retry_unsafe=True,
                              form={"grant_type": "client_credentials", "client_id": self._cid,
                                    "client_secret": self._secret})
        return r.data["access_token"]

    def call(self, method: str, path: str, **kw) -> Response:
        try:
            return self.http.request(method, API + path, **kw)
        except ApiError as e:
            if e.status == 401 and e.code == "INVALID_SESSION_ID":
                self._token = None  # expired: get a new one, once
                return self.http.request(method, API + path, **kw)
            raise

    def account_by_domain(self, domain: str) -> dict | None:
        try:
            return self.call("GET", f"/sobjects/Account/Email_Domain__c/{_q(domain)}").data
        except ApiError as e:
            if e.status == 404 and e.code == "NOT_FOUND" and "external ID field" not in e.message:
                return None
            raise

    def upsert(self, obj: str, ext_field: str, value: str, fields: dict) -> dict:
        """PATCH by external ID: safe to retry, because doing it twice leaves one record."""
        r = self.call("PATCH", f"/sobjects/{obj}/{ext_field}/{_q(value)}", json_body=fields, retry_unsafe=True)
        if not isinstance(r.data, dict) or "id" not in r.data:  # the docs promised 204 No Content
            raise ApiError(r.status, "UNEXPECTED", "upsert returned no id", method="PATCH", url=obj)
        return r.data

    def upsert_contact(self, email: str, first: str, last: str, account_id: str) -> dict:
        return self.upsert("Contact", "Email__c", email, {"FirstName": first, "LastName": last, "AccountId": account_id})

    def upsert_case(self, ticket_id, fields: dict) -> dict:
        return self.upsert("Case", "Helpdesk_Ticket_Id__c", str(ticket_id), fields)


def _q(v: str) -> str:
    return urllib.parse.quote(str(v), safe="")
