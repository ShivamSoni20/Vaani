import pymupdf
import pytest
from fastapi.testclient import TestClient

from app import library, local_llm, vaani


@pytest.mark.parametrize(
    "query,semantic,other",
    [
        ("Where is the station?", "रेलवे परिसर उत्तर दिशा में है।", "The unrelated passage."),
        ("स्टेशन कहाँ है?", "The railway terminus is north.", "पुस्तक नई है।"),
    ],
)
def test_top_semantic_hit_survives_five_keyword_distractors(
    tmp_path, monkeypatch, query, semantic, other
):
    monkeypatch.setattr(library, "ROOT", tmp_path)

    def embed(texts):
        return [
            [1.0, 0.0] + [0.0] * 1022 if t in (semantic, query) else [0.0, 1.0] + [0.0] * 1022
            for t in texts
        ]

    monkeypatch.setattr(library, "embed", embed)
    target = library.ingest("a.txt", semantic.encode())["id"]
    library.ingest("b.txt", ((other + " ") * 250).encode())
    results = library.retrieve(query)
    assert len(results) == 5
    assert results == library.retrieve(query, depth=50)[:5]
    match = next(row for row in results if row["document_id"] == target)
    assert match["dense"] == pytest.approx(1) and match["bm25"] is None
    assert match["score"] == pytest.approx(1 / 2)
    assert all(row["bm25"] for row in results if row["document_id"] != target)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "ROOT", tmp_path)

    def embed(texts):
        return [[float("blue" in t), float("blue" not in t)] + [0.0] * 1022 for t in texts]

    monkeypatch.setattr(library, "embed", embed)
    monkeypatch.setattr(vaani, "setup", lambda: None)

    async def fake_llm(system, data, schema):
        if "claim" in data:
            return {"answers_question": True, "supported": True, "quote": "blue"}
        return {"claims": [{"text": "blue", "source": "1"}]}

    monkeypatch.setattr(local_llm, "complete", fake_llm)
    return TestClient(vaani.app)


def pdf(blank=False):
    with pymupdf.open() as doc:
        for t in ["red", "blue"]:
            p = doc.new_page()
            if not blank:
                p.insert_text((72, 72), t)
        return doc.tobytes()


def test_pages_and_delete(client, tmp_path):
    doc = client.post("/api/documents", files={"file": ("sample.pdf", pdf())}).json()
    assert doc["pages"] == 2
    result = client.post("/api/ask", json={"query": "blue", "document_id": doc["id"]}).json()
    source = result["sources"][0]
    assert source["page"] == 2 and source["text"].strip() == "blue"
    assert source["start"] == 0 and source["end"] == len(source["text"])
    assert client.delete("/api/documents/" + doc["id"]).is_success
    assert [p.name for p in tmp_path.iterdir()] == ["memory.sqlite3"]
    assert client.get("/api/sessions").json() == {"sessions": []}
    assert client.get("/api/sessions/" + result["session_id"]).status_code == 404
    assert client.post("/api/ask", json={"query": "blue"}).json()["refused"]


@pytest.mark.parametrize("name", ["a.txt", "b.md"])
def test_text_refusal(client, name):
    assert client.post("/api/documents", files={"file": (name, b"blue")}).is_success
    result = client.post("/api/ask", json={"query": "कहाँ"}).json()
    assert result["refused"] and result["style"] == "Hindi"


def test_empty_pdf(client):
    r = client.post("/api/documents", files={"file": ("scan.pdf", pdf(True))})
    assert r.status_code == 422 and "OCR not supported yet" in r.text


def test_setup(client, monkeypatch):
    monkeypatch.setattr(vaani, "setup", lambda: "Start Ollama")
    assert client.get("/api/documents").json()["setup"] == "Start Ollama"
