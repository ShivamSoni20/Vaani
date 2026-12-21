"""Offline policy tests. Local peers are fixtures and never receive user data."""

import asyncio
import json
import os
import re
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from mcp.server.fastmcp.exceptions import ToolError

from app import local_llm, mcp_server, vaani
from audit_network import NetworkAudit


def test_audit_blocks_before_io():
    audit = NetworkAudit()
    sock = SimpleNamespace(family=socket.AF_INET)
    audit("socket.connect", (sock, ("127.0.0.1", 8000)))
    audit("socket.getaddrinfo", (b"::1", 8000))
    for event, args in [
        ("socket.connect", (sock, ("192.0.2.1", 443))),
        ("socket.sendto", (sock, ("192.0.2.1", 53))),
        ("socket.getaddrinfo", ("private.invalid", 443)),
        ("socket.getnameinfo", (("203.0.113.1", 0),)),
        ("socket.gethostbyname", ("private.invalid",)),
        ("socket.gethostbyaddr", ("203.0.113.1",)),
    ]:
        with pytest.raises(PermissionError):
            audit(event, args)
    assert audit.summary()["blocked"] == 6
    assert audit.summary()["loopback_hosts"] == {"127.0.0.1": 1, "::1": 1}
    assert "private" not in json.dumps(audit.summary())


def test_http_audit_guards_both_transports_before_connection():
    audit = NetworkAudit()

    async def exercise():
        async with httpx.AsyncClient(trust_env=False) as client:
            with pytest.raises(PermissionError):
                await client.post("https://private.invalid/private-doc")

    with audit.watch_http():
        with pytest.raises(PermissionError):
            httpx.get("https://private.invalid/private-doc", trust_env=False)
        asyncio.run(exercise())
    audit.check_http(httpx.Request("POST", "http://127.0.0.1:11434/api/chat"))
    assert audit.summary()["blocked"] == 2
    assert audit.summary()["httpx"] == {"/api/chat": 1}
    assert "private" not in json.dumps(audit.summary())


def test_local_clients_reject_proxies_and_redirects(monkeypatch):
    assert local_llm.HOST == "http://127.0.0.1:11434"
    calls = []

    class Peer(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            calls.append((self.command, self.path))
            # Drain the submitted JSON before closing. Unread request bytes can
            # reset the socket on Windows and hide the redirect from the client.
            self.rfile.read(int(self.headers.get("Content-Length", "0")))
            self.send_response(307)
            self.send_header("Location", "/unexpected")
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_POST = do_GET

    async def exercise():
        with pytest.raises(HTTPException) as exc:
            await local_llm.complete("fixture", {}, {})
        assert exc.value.status_code == 503
        with pytest.raises(ToolError, match="307"):
            await mcp_server.list_documents()
        with pytest.raises(ToolError, match="307"):
            await mcp_server.search_documents("fixture")

    with HTTPServer(("127.0.0.1", 0), Peer) as peer:
        origin = f"http://127.0.0.1:{peer.server_port}"
        monkeypatch.setattr(local_llm, "HOST", origin)
        monkeypatch.setenv("VAANI_API_PORT", str(peer.server_port))
        # A proxy would receive absolute URLs, which would fail the assertions below.
        for name in ("HTTP_PROXY", "http_proxy"):
            monkeypatch.setenv(name, origin)
        for name in ("NO_PROXY", "no_proxy"):
            monkeypatch.delenv(name, raising=False)
        thread = Thread(target=peer.serve_forever, daemon=True)
        thread.start()
        try:
            assert local_llm.setup()
            asyncio.run(exercise())
        finally:
            peer.shutdown()
            thread.join()
    assert calls == [
        ("GET", "/api/tags"),
        ("POST", "/api/chat"),
        ("GET", "/api/documents"),
        ("POST", "/api/tools/search_documents"),
    ]


def test_production_assets():
    dist = vaani.FRONTEND_DIST
    if not dist.is_dir() and os.getenv("VAANI_AUDIT_DIST") != "1":
        pytest.skip("Run pnpm.cmd build in frontend first")
    assert (dist / "index.html").exists(), "Run pnpm.cmd build in frontend first"
    with TestClient(vaani.app) as client:
        page = client.get("/").raise_for_status()
        policy = page.headers["Content-Security-Policy"].split("; ")
        assert "connect-src 'self'" in policy and "default-src 'none'" in policy
        assert "media-src blob:" in policy and "script-src 'self'" in policy
        assets = re.findall(r'(?:src|href)="([^"]+)"', page.text)
        assert assets
        for url in assets:
            if not url.startswith("data:"):
                assert url.startswith("/assets/")
                client.get(url).raise_for_status()

    # React includes namespace identifiers and an error-decoder address as text.
    # CSS comments contain the Tailwind project URL. Neither is an asset fetch.
    permitted = {
        "http://www.w3.org/1998/Math/MathML",
        "http://www.w3.org/1999/xlink",
        "http://www.w3.org/2000/svg",
        "http://www.w3.org/XML/1998/namespace",
        "https://react.dev/errors/",
    }
    found = set()
    for path in dist.rglob("*"):
        if path.suffix not in {".html", ".js", ".css", ".svg"}:
            continue
        source = path.read_text(encoding="utf8")
        if path.suffix == ".css":
            source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
            for url in re.findall(r"url\(([^)]+)\)", source):
                url = url.strip("\"'")
                if not url.startswith("data:"):
                    assert url.startswith("/assets/") and (dist / url[1:]).is_file()
        found.update(re.findall(r"""(?:https?|wss?)://[^"'\s)<>`]+""", source))
    assert not found - permitted
    print("Built UI URL literals excluding CSS comments:", sorted(found))
