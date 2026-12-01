"""Local OAuth 2.1 subset for the lab. No public IdP, no accounts, 127.0.0.1 only.

Implements enough of the MCP authorization spec (2026-07-28) to grade discovery,
bearer tokens, resource indicators (RFC 8707), PKCE S256, and audience checks.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from protocol import SCOPES


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(text: str) -> bytes:
    pad = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode(text + pad)


def s256(verifier: str) -> str:
    return b64url(hashlib.sha256(verifier.encode("ascii")).digest())


class AuthStore:
    def __init__(self, issuer: str, resource: str):
        self.issuer = issuer.rstrip("/")
        self.resource = resource
        self.secret = secrets.token_bytes(32)
        self.clients = {
            "chat-host": {"type": "public", "secret": None, "grants": ["authorization_code"], "redirects": set()},
            "workspace-host": {"type": "confidential", "secret": secrets.token_urlsafe(24), "grants": ["client_credentials"], "redirects": set()},
        }
        self.codes: dict[str, dict[str, Any]] = {}
        self.revoked: set[str] = set()

    def register_redirect(self, client_id: str, uri: str) -> None:
        self.clients[client_id]["redirects"].add(uri)

    def protected_resource_metadata(self) -> dict:
        return {
            "resource": self.resource,
            "authorization_servers": [self.issuer],
            "bearer_methods_supported": ["header"],
            "scopes_supported": list(SCOPES),
        }

    def authorization_server_metadata(self) -> dict:
        return {
            "issuer": self.issuer,
            "authorization_endpoint": f"{self.issuer}/authorize",
            "token_endpoint": f"{self.issuer}/token",
            "grant_types_supported": ["authorization_code", "client_credentials"],
            "code_challenge_methods_supported": ["S256"],
            "response_types_supported": ["code"],
            "scopes_supported": list(SCOPES),
            "resource_parameter_supported": True,
            "token_endpoint_auth_methods_supported": ["client_secret_post", "none"],
        }

    def mint(self, *, client_id: str, scopes: list[str], aud: str, sub: str = "demo-user", ttl: int = 3600) -> str:
        jti = secrets.token_urlsafe(12)
        payload = {
            "iss": self.issuer,
            "aud": aud,
            "sub": sub,
            "client_id": client_id,
            "scope": " ".join(scopes),
            "exp": int(time.time()) + ttl,
            "jti": jti,
        }
        raw = b64url(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
        sig = b64url(hmac.new(self.secret, raw.encode(), hashlib.sha256).digest())
        return f"a3t.{raw}.{sig}"

    def parse(self, token: str) -> dict[str, Any]:
        if not token or not token.startswith("a3t."):
            raise ValueError("not an a3 token")
        try:
            _, raw, sig = token.split(".", 2)
        except ValueError as e:
            raise ValueError("malformed token") from e
        expect = b64url(hmac.new(self.secret, raw.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(expect, sig):
            raise ValueError("bad signature")
        payload = json.loads(b64url_decode(raw))
        if payload.get("jti") in self.revoked:
            raise ValueError("revoked")
        if int(payload.get("exp") or 0) < int(time.time()):
            raise ValueError("expired")
        return payload

    def issue_code(self, *, client_id: str, redirect_uri: str, scopes: list[str], resource: str,
                   challenge: str, method: str) -> str:
        if method != "S256":
            raise ValueError("only S256 is supported")
        if client_id not in self.clients or "authorization_code" not in self.clients[client_id]["grants"]:
            raise ValueError("client cannot use authorization_code")
        if redirect_uri not in self.clients[client_id]["redirects"]:
            raise ValueError("unknown redirect_uri")
        if resource != self.resource:
            raise ValueError("resource does not match this server")
        code = secrets.token_urlsafe(18)
        self.codes[code] = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "scopes": scopes,
            "resource": resource,
            "challenge": challenge,
            "exp": time.time() + 120,
        }
        return code

    def exchange_code(self, *, code: str, client_id: str, redirect_uri: str, verifier: str, resource: str) -> str:
        row = self.codes.pop(code, None)
        if not row or row["exp"] < time.time():
            raise ValueError("invalid or expired code")
        if row["client_id"] != client_id or row["redirect_uri"] != redirect_uri:
            raise ValueError("code does not match client or redirect")
        if resource != row["resource"]:
            raise ValueError("resource does not match the authorization")
        if s256(verifier) != row["challenge"]:
            raise ValueError("PKCE verification failed")
        return self.mint(client_id=client_id, scopes=row["scopes"], aud=row["resource"])

    def client_credentials(self, *, client_id: str, client_secret: str, scopes: list[str], resource: str) -> str:
        client = self.clients.get(client_id)
        if not client or "client_credentials" not in client["grants"]:
            raise ValueError("client cannot use client_credentials")
        if not client["secret"] or not hmac.compare_digest(client["secret"], client_secret or ""):
            raise ValueError("invalid client secret")
        if resource != self.resource:
            raise ValueError("resource does not match this server")
        allowed = [s for s in scopes if s in SCOPES]
        if not allowed:
            allowed = ["crm.read"]  # confidential workspace host is read-only by policy
        if "crm.write" in allowed and client_id == "workspace-host":
            allowed = [s for s in allowed if s != "crm.write"] or ["crm.read"]
        return self.mint(client_id=client_id, scopes=allowed, aud=resource, sub=client_id)

    def www_authenticate(self, *, error: str | None = None, scope: str | None = None) -> str:
        parts = [f'Bearer resource_metadata="{self.resource.rsplit("/mcp", 1)[0]}/.well-known/oauth-protected-resource"']
        if scope:
            parts.append(f'scope="{scope}"')
        if error:
            parts.append(f'error="{error}"')
        return ", ".join(parts)


def parse_basic(header: str | None) -> tuple[str, str] | None:
    if not header or not header.lower().startswith("basic "):
        return None
    try:
        raw = b64url_decode(header.split(" ", 1)[1].strip()).decode()
        user, _, pw = raw.partition(":")
        return user, pw
    except Exception:  # noqa: BLE001
        return None


def add_query(url: str, **params: str) -> str:
    parts = urlparse(url)
    q = parse_qs(parts.query, keep_blank_values=True)
    for k, v in params.items():
        q[k] = [v]
    # flatten
    flat = urlencode({k: v[0] if len(v) == 1 else v for k, v in q.items()}, doseq=True)
    return urlunparse(parts._replace(query=flat))
