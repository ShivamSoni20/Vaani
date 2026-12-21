"""Opt-in integration check using the installed models and a public project document."""

import asyncio
import os
import re
import socket
from pathlib import Path

import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app import library, local_llm, synthetic, vaani, vaani_eval

pytestmark = pytest.mark.skipif(os.getenv("VAANI_REAL") != "1", reason="requires local models")
GUIDE = Path(__file__).resolve().parents[2] / "docs/vaani-phase-1.md"
HINDI = "वाणी में फ़ाइल अपलोड करने की अधिकतम सीमा कितनी है?"


@pytest.fixture
def loopback(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "ROOT", tmp_path)
    requests = []
    send = httpx.AsyncClient.send
    connect = socket.socket.connect

    async def ollama_only(client, request, **kwargs):
        requests.append(str(request.url))
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        return await send(client, request, **kwargs)

    def local_only(sock, address):
        # Windows asyncio uses ephemeral loopback ports for its socketpair.
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            assert address[0] in ("127.0.0.1", "::1")
        return connect(sock, address)

    monkeypatch.setattr(httpx.AsyncClient, "send", ollama_only)
    monkeypatch.setattr(socket.socket, "connect", local_only)
    return requests


@pytest.mark.parametrize(
    "case,document,page,expected",
    [
        ("S03", "synthetic-library.pdf", 5, True),
        ("S05", "synthetic-travel.pdf", 3, True),
        ("S07", "synthetic-library.pdf", 4, False),
        ("S08", "synthetic-travel.pdf", 3, False),
    ],
)
def test_local_verifier_checks_what_a_true_sentence_answers(
    loopback, case, document, page, expected
):
    """Hold the taxi claim fixed across two questions. Only one asks about taxis."""
    questions = {row["id"]: row["questions"]["Hinglish"] for row in synthetic.load_cases()}
    pages = synthetic.source()["documents"][document]
    text = library.extract(document, vaani_eval.make_pdf(pages))[page - 1]
    fact = pages[page - 1][1].split(". ", 1)[0] + "."
    claim = local_llm.Claim(source="1", text=fact)
    verdict = asyncio.run(local_llm.verify(questions[case], [claim], {"1": text}))
    assert len(loopback) == 1
    assert (verdict == "passed") is expected


def test_local_answers(loopback):
    text = GUIDE.read_text(encoding="utf8")
    with TestClient(vaani.app) as client:
        doc = (
            client.post("/api/documents", files={"file": (GUIDE.name, text.encode())})
            .raise_for_status()
            .json()["id"]
        )
        for language, query in [
            ("English", "What is the file upload size limit in Vaani?"),
            ("Hindi", HINDI),
            ("Hinglish", "Vaani mein file upload ki size limit kitni hai?"),
            ("English", "What is the orbital period of Neptune?"),
            ("Hindi", "वरुण ग्रह सूर्य की परिक्रमा कितने समय में करता है?"),
            ("Hinglish", "Neptune ka orbital period kitna hai?"),
        ]:
            result = (
                client.post("/api/ask", json={"query": query, "document_id": doc})
                .raise_for_status()
                .json()
            )
            citations = result["sources"]
            trace = result["trace"]
            print(
                language,
                result["answer"],
                [c["page"] for c in citations],
                trace["verification"],
                trace["elapsed_ms"],
                flush=True,
            )
            assert result["style"] == language
            if "Neptune" in query or "वरुण" in query:
                assert result["refused"] and not citations
                assert result["answer"] == vaani.harness.REFUSAL[language]
                continue
            assert trace["verification"] == "passed"
            answer = result["answer"]
            assert not result["refused"] and re.search(r"(?<![\d.])50\s*MiB\b", answer)
            assert bool(re.search(r"[\u0900-\u097f]", answer)) == (language == "Hindi")
            if language == "Hinglish":
                assert re.search(r"\b(hai|hain|ka|ki|mein|tak|sakte|kar)\b", answer, re.I)
            if language == "English":
                assert re.search(r"\b(is|the|per|you|can|limit)\b", answer, re.I)
            assert any("50 MiB" in c["text"] for c in citations)
            for c in citations:
                assert c["document_id"] == doc and c["page"] == 1
                assert text[c["start"] : c["end"]] == c["text"]
        client.delete(f"/api/documents/{doc}").raise_for_status()
        assert not library.documents()
        assert len(loopback) >= 6  # Generation and verification for each style.


def test_local_pdf_page_two(loopback):
    first, heading, rest = GUIDE.read_text(encoding="utf8").partition("The upload limit")
    assert heading
    with pymupdf.open() as pdf, TestClient(vaani.app) as client:
        for part in [first, heading + rest]:
            box = pymupdf.Rect(40, 40, 550, 800)
            assert pdf.new_page().insert_textbox(box, part, fontsize=10) >= 0
        upload = client.post("/api/documents", files={"file": ("guide.pdf", pdf.tobytes())})
        doc = upload.raise_for_status().json()["id"]
        response = client.post("/api/ask", json={"query": HINDI, "document_id": doc})
        result = response.raise_for_status().json()
        print(
            "PDF",
            result["answer"],
            [c["page"] for c in result["sources"]],
            result["trace"]["elapsed_ms"],
            flush=True,
        )
        assert len(loopback) >= 2 and result["trace"]["verification"] == "passed"
        assert "50 MiB" in result["answer"] and re.search(r"[\u0900-\u097f]", result["answer"])
        assert any(
            c["page"] == 2
            and "50 MiB" in c["text"]
            and c["text"] == pdf[1].get_text()[c["start"] : c["end"]]
            for c in result["sources"]
        )
        client.delete(f"/api/documents/{doc}").raise_for_status()
        assert [p.name for p in library.ROOT.iterdir()] == ["memory.sqlite3"]
        assert client.get("/api/sessions").json() == {"sessions": []}


def test_local_document_tools(loopback):
    sections = [
        ("vaani-phase-1.md", "The upload limit is 50 MiB per file."),
        ("vaani-phase-2.md", "The 50 MiB file limit still applies."),
    ]
    with TestClient(vaani.app) as client:
        ids = []
        for name, excerpt in sections:
            assert excerpt in " ".join(GUIDE.with_name(name).read_text(encoding="utf8").split())
            r = client.post("/api/documents", files={"file": (name, excerpt.encode())})
            ids.append(r.raise_for_status().json()["id"])
        page = client.post("/api/tools/fetch_page", json=dict(document_id=ids[0], page=1))
        assert page.raise_for_status().json()["text"] == sections[0][1]
        for tool, args, expected in [
            ("summarize_document", dict(document_id=ids[0]), ids[:1]),
            (
                "compare_documents",
                dict(document_ids=ids, query="What is the file upload limit?"),
                ids,
            ),
        ]:
            reply = client.post("/api/tools/" + tool, json=args).raise_for_status().json()
            print(tool, reply["answer"], reply["trace"]["verification"], flush=True)
            assert not reply["refused"] and "50 MiB" in reply["answer"]
            assert [s["document_id"] for s in reply["sources"]] == expected
        for doc in ids:
            client.delete("/api/documents/" + doc).raise_for_status()
        assert client.get("/api/sessions").json() == {"sessions": []}
