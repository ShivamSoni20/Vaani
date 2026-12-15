"""Smoke tests for the Phase 1 API."""

from fastapi.testclient import TestClient

from app.main import app


def test_health() -> None:
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert isinstance(payload["ollama_reachable"], bool)
    assert payload["index_present"] is False

