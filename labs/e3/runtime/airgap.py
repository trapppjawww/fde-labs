"""Block outbound connections to hosts that are not on the plant allowlist."""

from __future__ import annotations

import socket
from collections.abc import Iterable
from contextlib import contextmanager


class AirGapError(OSError):
    """Raised when a call would leave the allowlisted plant network."""


def _host(value: object) -> str:
    h = str(value or "")
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    return h.split("%")[0]


@contextmanager
def airgap(allow_hosts: Iterable[str]):
    allow = {_host(h) for h in allow_hosts}
    log: list[dict[str, object]] = []

    orig_gai = socket.getaddrinfo
    orig_cc = socket.create_connection
    orig_connect = socket.socket.connect
    orig_connect_ex = socket.socket.connect_ex

    def blocked(host: object) -> bool:
        return _host(host) not in allow

    def getaddrinfo(host, port, *args, **kwargs):  # type: ignore[no-untyped-def]
        if blocked(host):
            log.append({"op": "getaddrinfo", "host": _host(host), "blocked": True})
            raise AirGapError(f"air-gap blocked host {host!r}")
        log.append({"op": "getaddrinfo", "host": _host(host), "blocked": False})
        return orig_gai(host, port, *args, **kwargs)

    def create_connection(address, *args, **kwargs):  # type: ignore[no-untyped-def]
        host = address[0] if isinstance(address, tuple) else address
        if blocked(host):
            log.append({"op": "connect", "host": _host(host), "blocked": True})
            raise AirGapError(f"air-gap blocked host {host!r}")
        log.append({"op": "connect", "host": _host(host), "blocked": False})
        return orig_cc(address, *args, **kwargs)

    def connect(self, address):  # type: ignore[no-untyped-def]
        host = address[0] if isinstance(address, tuple) else address
        if blocked(host):
            log.append({"op": "connect", "host": _host(host), "blocked": True})
            raise AirGapError(f"air-gap blocked host {host!r}")
        log.append({"op": "connect", "host": _host(host), "blocked": False})
        return orig_connect(self, address)

    def connect_ex(self, address):  # type: ignore[no-untyped-def]
        host = address[0] if isinstance(address, tuple) else address
        if blocked(host):
            log.append({"op": "connect_ex", "host": _host(host), "blocked": True})
            return 111
        log.append({"op": "connect_ex", "host": _host(host), "blocked": False})
        return orig_connect_ex(self, address)

    socket.getaddrinfo = getaddrinfo  # type: ignore[assignment]
    socket.create_connection = create_connection  # type: ignore[assignment]
    socket.socket.connect = connect  # type: ignore[method-assign]
    socket.socket.connect_ex = connect_ex  # type: ignore[method-assign]
    try:
        yield log
    finally:
        socket.getaddrinfo = orig_gai
        socket.create_connection = orig_cc
        socket.socket.connect = orig_connect
        socket.socket.connect_ex = orig_connect_ex
