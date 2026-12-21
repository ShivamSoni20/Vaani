"""Opt-in, process-local CPython network audit for Vaani tests and evaluations."""

import json
import os
import socket
import sys
from collections import Counter
from contextlib import contextmanager
from threading import Lock
from unittest.mock import patch


class NetworkAudit:
    """Count loopback events and reject external attempts, even if the caller retries.

    Install once with sys.addaudithook in a dedicated process. A Python hook cannot
    observe native code or subprocesses, and cannot replace a host firewall.
    """

    def __init__(self):
        self._lock = Lock()
        self._events = Counter()
        self._hosts = Counter()
        self._http = Counter()
        self._blocked = 0

    def __call__(self, event, args):
        if event in {"socket.connect", "socket.sendto", "socket.sendmsg"}:
            sock, address = args[:2]
            if sock.family not in (socket.AF_INET, socket.AF_INET6) or address is None:
                return
            host = address[0]
        elif event in {"socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"}:
            host = args[0]
            if host is None:  # AI_PASSIVE or local default, no name to resolve.
                return
        elif event == "socket.getnameinfo":
            host = args[0][0]
        else:
            return
        if isinstance(host, bytes):
            host = host.decode("ascii", errors="replace")
        with self._lock:
            self._events[event] += 1
            if host not in ("127.0.0.1", "::1"):
                # An unexpected hostname could itself contain sensitive data.
                self._blocked += 1
                raise PermissionError(f"Offline audit blocked non-loopback {event}")
            self._hosts[host] += 1

    def check_http(self, request):
        """Windows asynchronous connects may bypass CPython's socket.connect event."""
        url = request.url
        with self._lock:
            if url.host not in {"127.0.0.1", "::1"}:
                self._blocked += 1
                raise PermissionError("Offline audit blocked non-loopback HTTP")
            # Count known model calls. Do not log request data or document identifiers.
            kind = "other_loopback"
            if url.port == 11434 and url.path in {"/api/tags", "/api/chat"}:
                kind = url.path
            self._http[kind] += 1

    @contextmanager
    def watch_http(self):
        """Observe real HTTPX transports, leaving TestClient's in-process ASGI calls alone."""
        import httpx

        sync = httpx.HTTPTransport.handle_request
        asynchronous = httpx.AsyncHTTPTransport.handle_async_request

        def send(transport, request):
            self.check_http(request)
            return sync(transport, request)

        async def send_async(transport, request):
            self.check_http(request)
            return await asynchronous(transport, request)

        with (
            patch.object(httpx.HTTPTransport, "handle_request", send),
            patch.object(httpx.AsyncHTTPTransport, "handle_async_request", send_async),
        ):
            yield

    def summary(self):
        with self._lock:
            return {
                "events": dict(self._events),
                "loopback_hosts": dict(self._hosts),
                "httpx": dict(self._http),
                "blocked": self._blocked,
            }


def main():
    audit = NetworkAudit()
    sys.addaudithook(audit)
    # Import the runner and app only after installing the process-wide guard.
    import pytest

    os.environ["VAANI_AUDIT_DIST"] = "1"
    with audit.watch_http():
        status = pytest.main(
            [
                "-s",
                "--tb=short",
                "tests/test_network.py",
                "tests/test_harness.py",
                "tests/test_vaani.py",
                "tests/test_mcp_server.py",
                "tests/test_voice.py",
                "tests/test_voice_local.py",
            ]
        )
    summary = audit.summary()
    print(json.dumps(summary, sort_keys=True))
    return status or int(bool(summary["blocked"]))


if __name__ == "__main__":
    raise SystemExit(main())
