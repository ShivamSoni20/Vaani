"""Opt-in integration check using the installed models and a public project document."""

import os
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import library, vaani


@pytest.mark.skipif(os.getenv("VAANI_REAL") != "1", reason="requires local BGE and Ollama")
def test_local_answers(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "ROOT", tmp_path)
    path = Path(__file__).resolve().parents[2] / "docs/vaani-phase-1.md"
    text = path.read_text(encoding="utf8")
    with TestClient(vaani.app) as client:
        doc = client.post(
            "/api/documents", files={"file": (path.name, text.encode())}
        ).raise_for_status().json()["id"]
        for language, query in [
            ("English", "What is the file upload size limit in Vaani?"),
            ("Hindi", "वाणी में फ़ाइल अपलोड करने की अधिकतम सीमा कितनी है?"),
            ("Hinglish", "Vaani mein file upload ki size limit kitni hai?"),
            ("English", "What is the orbital period of Neptune?"),
        ]:
            result = client.post(
                "/api/ask", json={"query": query, "document_id": doc}
            ).raise_for_status().json()
            citations = result["sources"]
            print(language, result["answer"], [c["page"] for c in citations])
            assert result["style"] == language
            if "Neptune" in query:
                assert result["refused"] and not citations
                continue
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
