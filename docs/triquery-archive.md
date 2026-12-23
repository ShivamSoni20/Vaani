# TriQuery archive

Historical setup and UI notes for the earlier retrieval study.

<details>
<summary>Archived TriQuery study notes and historical setup</summary>

## TriQuery

Ask English documentation in English, Hindi, or Hinglish, fully offline, with citations - and measure whether the same intent retrieves the same correct section in all three styles.

**Status:** Phase 3: deterministic corpus ingestion and BM25 retrieval with a local static UI shell. No evaluation baseline has been run.

TriQuery is a small controlled retrieval study, not a SaaS product. It has no accounts, cloud model calls, payments, fine-tuning, analytics, or telemetry. The frontend is a local static application served by FastAPI.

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
- Vite + React + TypeScript + Tailwind static frontend

The current backend ingests the pinned documentation snapshot and supports deterministic BM25 section search. Dense retrieval, evaluation runs, answer generation, and a real question dataset are not built yet. UI example content is explicitly marked sample data and is not a study dataset or a measured result.

## Setup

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

- The corpus snapshot exists; there is no real question dataset yet.
- BM25 retrieval runs locally from the generated SQLite index; build it with `uv run python -m app.ingest` from `backend/`.
- Dense retrieval, answer generation, and evaluation are not implemented yet.
- `/api/health` performs a short real reachability check against local Ollama; it does not make a model call.
- Search results are retrieved sections, not generated answers.

## Frontend

The static Vite UI lives in `frontend/`. From that directory, run `pnpm install`, `pnpm dev`, `pnpm build`, or `pnpm test`. The dev server proxies `/api` to FastAPI at `127.0.0.1:8000`; production output is served by FastAPI from `frontend/dist`. Ask uses the local BM25 API, and System displays live backend status. Compare, Eval Results, Failures, and Dataset remain sample-only layouts until real evaluation data exists.

</details>
