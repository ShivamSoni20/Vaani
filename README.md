# TriQuery

Ask English documentation in English, Hindi, or Hinglish, fully offline, with citations - and measure whether the same intent retrieves the same correct section in all three styles.

**Status:** Phase 1: repository scaffold + backend API shell. No frontend and no baseline results yet.

TriQuery is a small controlled retrieval study, not a SaaS product. It has no accounts, cloud model calls, payments, fine-tuning, analytics, or telemetry. The frontend is being built separately in Lovable and will be integrated in a later phase.

## Study question

Does the same user intent retrieve the same correct documentation section when asked in English, Hindi (Devanagari), and Hinglish (Roman script)?

The evaluation rules were frozen before any baseline run in [`docs/evaluation-spec.md`](docs/evaluation-spec.md).

## Planned stack

- FastAPI, Pydantic v2, and Uvicorn
- SQLite metadata and NumPy exact cosine search
- Custom BM25 keyword retrieval
- BAAI/bge-m3 multilingual embeddings
- Qwen3 4B through local Ollama
- Optional bge-reranker-v2-m3 only if measured R3 failures justify it
- Lovable frontend integrated later

Only the FastAPI shell exists in Phase 1. Retrieval, embeddings, evaluation, answer generation, the corpus, the question dataset, and the UI are not built yet.

## Phase 1 setup

The intended environment manager is `uv`:

```powershell
cd backend
uv sync --dev
uv run pytest
uv run ruff check .
uv run python -m app
```

If `uv` is unavailable, the Phase 1 backend can be verified with standard Python tooling:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m app
```

The server binds to `http://127.0.0.1:8000`. Available endpoints:

- `GET /api/health`
- `GET /api/system`
- `GET /` - backend-only status until a future `frontend/dist` exists

## Current limits

- There is no corpus or question dataset.
- No retrieval or model inference runs in Phase 1.
- System metadata is intentionally returned as `not-configured`.
- `/api/health` only performs a short real reachability check against local Ollama and reports that no index is present.

