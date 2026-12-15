"""API search and system endpoint tests with an isolated temporary database."""

import sqlite3

from fastapi.testclient import TestClient

from app import main


def _create_database(path) -> None:
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE sections (
                id TEXT PRIMARY KEY, page_path TEXT, heading_path TEXT,
                title TEXT, body_md TEXT, source_url TEXT
            );
            CREATE TABLE chunks (
                id TEXT PRIMARY KEY, section_id TEXT, ord INTEGER,
                text TEXT, token_count INTEGER
            );
            INSERT INTO sections VALUES
                ('supabase/auth/passwords#reset-password', 'auth/passwords',
                 'Password-based Auth > Reset password', 'Reset password',
                 'Send a password reset email to the user.',
                 'https://supabase.com/docs/guides/auth/passwords#reset-password');
            INSERT INTO chunks VALUES
                ('chunk-1', 'supabase/auth/passwords#reset-password', 0,
                 'Send a password reset email to the user.', 9);
            """
        )


def test_search_api_returns_bm25_result_and_rejects_other_methods(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "triquery.db"
    _create_database(database_path)
    monkeypatch.setattr(main, "DATABASE_PATH", database_path)
    monkeypatch.setattr(main, "_search_index", None)
    client = TestClient(main.app)

    request = {"query": "password reset", "method": "bm25"}
    response = client.post("/api/search", json=request)

    assert response.status_code == 200
    payload = response.json()
    assert payload["method"] == "bm25"
    assert payload["results"][0]["section_id"] == "supabase/auth/passwords#reset-password"
    assert payload["results"][0]["score"] > 0
    assert payload["results"][0]["source_url"].startswith("https://supabase.com/docs/")
    second_response = client.post("/api/search", json=request)
    assert second_response.status_code == 200
    assert main._search_index is not None
    assert client.post("/api/search", json={"query": "x", "method": "dense"}).status_code == 501


def test_system_api_reports_corpus_and_database_counts(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "triquery.db"
    _create_database(database_path)
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text('{"file_count": 357}', encoding="utf-8")
    monkeypatch.setattr(main, "DATABASE_PATH", database_path)
    monkeypatch.setattr(main, "MANIFEST_PATH", manifest_path)
    monkeypatch.setattr(main, "_search_index", None)
    async def ollama_unreachable() -> bool:
        return False

    monkeypatch.setattr(main, "ollama_is_reachable", ollama_unreachable)
    client = TestClient(main.app)

    response = client.get("/api/system")

    assert response.status_code == 200
    assert response.json() == {
        "corpus_file_count": 357,
        "section_count": 1,
        "chunk_count": 1,
        "index_present": True,
        "ollama_reachable": False,
        "model_label": "Qwen3 4B via Ollama (not configured)",
    }

