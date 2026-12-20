"""Exercise the real stdio protocol with a fixture API or an opt-in local Vaani instance."""

import asyncio
import json
import os
import socket
import sys
import time
from contextlib import asynccontextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from uuid import UUID, uuid4

import httpx
import pytest
import uvicorn
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.mcp_server import api_url

BACKEND = Path(__file__).resolve().parents[1]
TOOLS = {"list_documents", "search_documents", "ask_document"}


@asynccontextmanager
async def connection():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server"],
        cwd=str(BACKEND),
        env={"VAANI_API_PORT": os.getenv("VAANI_API_PORT", "8000"), "PYTHONUTF8": "1"},
    )
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        tools = (await session.list_tools()).tools
        assert {tool.name for tool in tools} == TOOLS
        yield session


async def call(session, name, **kwargs):
    result = await session.call_tool(name, arguments=kwargs)
    assert not result.isError, result.content
    assert result.structuredContent is not None
    assert "trace" not in result.structuredContent
    return result.structuredContent


@pytest.fixture
def fixture_api(monkeypatch):
    requests = []
    doc, chat = uuid4().hex, uuid4().hex

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            requests.append((self.path, None))
            self.reply({"documents": [{"id": doc}], "setup": None})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, body))
            if body["query"] == "missing":
                self.reply({"detail": "private text"}, 404)
            elif body["query"] == "redirect":
                self.reply({}, 307)
            elif self.path == "/api/tools/search_documents":
                self.reply({"results": [{"page": 2}]})
            elif self.path == "/api/ask":
                self.reply(
                    dict(
                        answer="fixture",
                        sources=[{"page": 2}],
                        refused=False,
                        session_id=chat,
                        style="English",
                        trace={"debug": "private text"},
                    )
                )
            else:
                self.reply({}, 404)

        def reply(self, data, status=200):
            self.send_response(status)
            if status == 307:
                self.send_header("Location", "/unexpected")
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())

    with HTTPServer(("127.0.0.1", 0), Handler) as httpd:
        monkeypatch.setenv("VAANI_API_PORT", str(httpd.server_port))
        thread = Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield doc, chat, requests
        finally:
            httpd.shutdown()
            thread.join()


def test_mcp_stdio(fixture_api):
    doc, chat, requests = fixture_api

    async def exercise():
        async with connection() as session:
            assert (await call(session, "list_documents"))["documents"] == [{"id": doc}]
            hits = await call(session, "search_documents", query="कहाँ", document_id=doc, limit=2)
            assert hits["results"] == [{"page": 2}]
            answer = await call(session, "ask_document", document_id=doc, query="fixture")
            assert answer["session_id"] == chat and answer["sources"] == [{"page": 2}]
            await call(session, "ask_document", document_id=doc, query="again", session_id=chat)
            await call(session, "search_documents", query="library")

    asyncio.run(exercise())
    assert requests == [
        ("/api/documents", None),
        ("/api/tools/search_documents", dict(query="कहाँ", document_id=doc, limit=2)),
        ("/api/ask", dict(query="fixture", document_id=doc, session_id=None)),
        ("/api/ask", dict(query="again", document_id=doc, session_id=chat)),
        ("/api/tools/search_documents", dict(query="library", document_id=None, limit=5)),
    ]


def test_mcp_errors(fixture_api):
    doc, _, requests = fixture_api

    async def exercise():
        async with connection() as session:
            for name, data in [
                ("ask_document", {"query": "missing scope"}),
                ("ask_document", {"query": "  ", "document_id": doc}),
                ("search_documents", {"query": "x", "limit": 6}),
                ("search_documents", {"query": "x", "document_id": "not-a-uuid"}),
            ]:
                assert (await session.call_tool(name, data)).isError
            assert not requests
            for query, status in [("missing", 404), ("redirect", 307)]:
                result = await session.call_tool("search_documents", {"query": query})
                assert result.isError and str(status) in str(result.content)
                assert "private text" not in str(result.content)

    asyncio.run(exercise())
    assert len(requests) == 2  # Redirect was not followed.


@pytest.mark.parametrize("port", ["0", "65536", "8000@example.test", "http://remote.test"])
def test_invalid_api_port(monkeypatch, port):
    monkeypatch.setenv("VAANI_API_PORT", port)
    with pytest.raises(ValueError):
        api_url()


@pytest.fixture
def isolated_api(tmp_path, monkeypatch):
    from app import library, vaani

    monkeypatch.setattr(library, "ROOT", tmp_path)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
        monkeypatch.setenv("VAANI_API_PORT", port)
        config = uvicorn.Config(vaani.app, log_level="error", access_log=False)
        server = uvicorn.Server(config)
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            yield
        finally:
            server.should_exit = True
            thread.join(timeout=10)


@pytest.mark.skipif(os.getenv("VAANI_MCP_REAL") != "1", reason="requires local Vaani models")
def test_real_mcp(isolated_api):
    guide = (BACKEND.parent / "docs/vaani-phase-1.md").read_text(encoding="utf8")
    query = "What is the file upload size limit in Vaani?"

    async def exercise(doc):
        async with connection() as session:
            listing = await call(session, "list_documents")
            item = next(d for d in listing["documents"] if d["id"] == doc)
            print("list_documents", "id", doc, "pages", item["pages"], flush=True)
            found = await call(session, "search_documents", query=query, document_id=doc)
            hits = found["results"]
            print("search_documents", [(h["id"], h["page"]) for h in hits], flush=True)
            assert hits and all(h["document_id"] == doc for h in hits)
            assert any("50 MiB" in h["text"] for h in hits)
            session_id = None
            citation = None
            for prompt in [query, "What is that limit again?"]:
                reply = await call(
                    session, "ask_document", query=prompt, document_id=doc, session_id=session_id
                )
                pages = [c["page"] for c in reply["sources"]]
                print(
                    "ask_document",
                    prompt,
                    reply["answer"],
                    pages,
                    "refused",
                    reply["refused"],
                    "session",
                    reply["session_id"],
                    flush=True,
                )
                assert not reply["refused"] and "50 MiB" in reply["answer"] and pages == [1]
                source = reply["sources"][0]
                assert source["document_id"] == doc and "50 MiB" in source["text"]
                assert guide[source["start"] : source["end"]] == source["text"]
                returned_session = UUID(reply["session_id"]).hex
                if session_id is not None:
                    assert returned_session == session_id
                    assert source["id"] == citation
                session_id = returned_session
                citation = source["id"]

    # Create a fresh document via HTTP. The MCP surface itself has no upload or delete tools.
    with httpx.Client(base_url=api_url(), timeout=390, trust_env=False) as client:
        name = f"mcp-guide-{uuid4().hex}.md"
        upload = client.post("/documents", files={"file": (name, guide.encode())})
        created = upload.raise_for_status().json()
        assert created["name"] == name
        doc = UUID(created["id"]).hex
        try:
            asyncio.run(exercise(doc))
            sessions = client.get("/sessions").raise_for_status().json()["sessions"]
            assert len(sessions) == 1 and sessions[0]["turn_count"] == 2
            sid = sessions[0]["session_id"]
            turns = client.get("/sessions/" + sid).raise_for_status().json()["turns"]
            assert len(turns) == 2 and "50 MiB" in turns[1]["answer"]
            print("SQLite restored", len(turns), "turns")
        finally:
            deleted = client.delete(f"/documents/{doc}").raise_for_status().json()
            assert deleted["deleted"] == doc
            assert client.get("/sessions").json()["sessions"] == []
            print("deleted", doc)
