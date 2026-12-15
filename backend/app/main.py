"""FastAPI application for local TriQuery retrieval and system status."""

import asyncio
import contextlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.bm25 import BM25Index, SearchChunk
from app.dense import DenseSearcher, get_dense_searcher, reciprocal_rank_fusion
from app.ingest import DATABASE_PATH, MANIFEST_PATH

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11434
OLLAMA_TIMEOUT_SECONDS = 0.5


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    ollama_reachable: bool
    index_present: Literal[False] = False


class ComponentStatus(BaseModel):
    status: Literal["not-configured"] = "not-configured"


class SystemResponse(BaseModel):
    corpus_file_count: int
    section_count: int
    chunk_count: int
    index_present: bool
    ollama_reachable: bool
    model_label: str


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    method: str = "bm25"
    k: int = Field(default=5, ge=1, le=50)


class SearchResultModel(BaseModel):
    section_id: str
    heading_path: str
    snippet: str
    score: float
    bm25_score: float | None = None
    dense_score: float | None = None
    source_url: str


class SearchResponse(BaseModel):
    query: str
    method: str
    latency_ms: float
    results: list[SearchResultModel]


app = FastAPI(
    title="TriQuery API",
    description="Local TriQuery API with deterministic BM25 retrieval.",
    version="0.1.0",
)
_search_index: BM25Index | None = None
_dense_searcher: DenseSearcher | None = None


def get_search_index() -> BM25Index:
    """Load the indexed corpus once per process; restart to invalidate the cache."""
    global _search_index
    if _search_index is None:
        if not DATABASE_PATH.is_file():
            raise FileNotFoundError("search index is missing; run python -m app.ingest")
        with sqlite3.connect(DATABASE_PATH) as connection:
            rows = connection.execute(
                """SELECT c.id, c.section_id, s.heading_path, c.text, c.ord
                   FROM chunks AS c JOIN sections AS s ON s.id = c.section_id
                   ORDER BY c.id"""
            ).fetchall()
        _search_index = BM25Index(SearchChunk(*row) for row in rows)
    return _search_index


async def ollama_is_reachable() -> bool:
    """Perform a bounded request to the local Ollama tags endpoint."""
    writer: asyncio.StreamWriter | None = None
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(OLLAMA_HOST, OLLAMA_PORT),
            timeout=OLLAMA_TIMEOUT_SECONDS,
        )
        writer.write(
            b"GET /api/tags HTTP/1.1\r\nHost: 127.0.0.1:11434\r\nConnection: close\r\n\r\n"
        )
        await asyncio.wait_for(writer.drain(), timeout=OLLAMA_TIMEOUT_SECONDS)
        status_line = await asyncio.wait_for(
            reader.readline(),
            timeout=OLLAMA_TIMEOUT_SECONDS,
        )
        return status_line.startswith((b"HTTP/1.1 200", b"HTTP/1.0 200"))
    except (TimeoutError, OSError):
        return False
    finally:
        if writer is not None:
            writer.close()
            with contextlib.suppress(OSError):
                await writer.wait_closed()


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(ollama_reachable=await ollama_is_reachable())


@app.get("/api/system", response_model=SystemResponse)
async def system() -> SystemResponse:
    corpus_file_count = 0
    if MANIFEST_PATH.is_file():
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8-sig"))
        corpus_file_count = int(manifest.get("file_count", 0))
    section_count = 0
    chunk_count = 0
    index_present = DATABASE_PATH.is_file()
    if index_present:
        with sqlite3.connect(DATABASE_PATH) as connection:
            section_count = connection.execute("SELECT COUNT(*) FROM sections").fetchone()[0]
            chunk_count = connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    return SystemResponse(
        corpus_file_count=corpus_file_count,
        section_count=section_count,
        chunk_count=chunk_count,
        index_present=index_present,
        ollama_reachable=await ollama_is_reachable(),
        model_label="Qwen3 4B via Ollama (not configured)",
    )


@app.post("/api/search", response_model=SearchResponse)
async def api_search(request: SearchRequest) -> SearchResponse:
    if request.method not in {"bm25", "dense", "hybrid"}:
        raise HTTPException(
            status_code=501,
            detail=f"Search method '{request.method}' is not implemented.",
        )
    started = time.perf_counter()
    try:
        with sqlite3.connect(DATABASE_PATH) as connection:
            source_urls = dict(connection.execute("SELECT id, source_url FROM sections").fetchall())
        index = get_search_index()
        if request.method in {"dense", "hybrid"}:
            global _dense_searcher
            if _dense_searcher is None:
                _dense_searcher = get_dense_searcher()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail=f"Could not read search index: {exc}") from exc
    if request.method == "bm25":
        bm25_hits = index.search(request.query, request.k)
        ranked = [(hit, hit.score, None, hit.score) for hit in bm25_hits]
    elif request.method == "dense":
        assert _dense_searcher is not None
        dense_hits = _dense_searcher.search(request.query, request.k)
        ranked = [(hit, None, hit.score, hit.score) for hit in dense_hits]
    else:
        assert _dense_searcher is not None
        bm25_hits = index.search(request.query, 50)
        dense_hits = _dense_searcher.search(request.query, 50)
        fused_hits = reciprocal_rank_fusion(bm25_hits, dense_hits, k=request.k)
        ranked = [(hit, hit.bm25_score, hit.dense_score, hit.score) for hit in fused_hits]
    elapsed_ms = (time.perf_counter() - started) * 1000
    return SearchResponse(
        query=request.query,
        method="bm25",
        latency_ms=elapsed_ms,
        results=[
            SearchResultModel(
                section_id=hit.section_id,
                heading_path=hit.heading_path,
                snippet=hit.snippet[:1000],
                score=score,
                bm25_score=bm25_score,
                dense_score=dense_score,
                source_url=source_urls[hit.section_id],
            )
            for hit, bm25_score, dense_score, score in ranked
        ],
    )


if FRONTEND_DIST.is_dir():

    @app.get("/{full_path:path}", include_in_schema=False)
    async def frontend_spa(full_path: str) -> FileResponse:
        candidate = (FRONTEND_DIST / full_path).resolve()
        if candidate.is_file() and FRONTEND_DIST.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:

    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "project": "TriQuery",
            "phase": "Phase 1 backend shell",
            "frontend": "not-configured; Lovable integration is planned for a later phase",
        }
