"""Deterministic dense section ranking and Reciprocal Rank Fusion."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from app.embeddings import (
    EMBEDDING_DIMENSION,
    EMBEDDING_MAP_TABLE,
    EMBEDDINGS_PATH,
    METADATA_PATH,
    MODEL_NAME,
    MODEL_REVISION,
    chunk_fingerprint,
    encode_texts,
    load_model,
)
from app.ingest import DATABASE_PATH


@dataclass(frozen=True)
class VectorChunk:
    chunk_id: str
    section_id: str
    heading_path: str
    text: str


@dataclass(frozen=True)
class DenseHit:
    section_id: str
    heading_path: str
    snippet: str
    score: float
    chunk_id: str


@dataclass(frozen=True)
class FusedHit:
    section_id: str
    heading_path: str
    snippet: str
    score: float
    bm25_score: float | None
    dense_score: float | None
    chunk_id: str


def cosine_section_search(
    query_vector: np.ndarray,
    matrix: np.ndarray,
    chunks: Iterable[VectorChunk],
    k: int = 5,
) -> list[DenseHit]:
    """Rank each section by its best normalized chunk cosine, ties by section ID."""
    if k < 1:
        raise ValueError("k must be at least one")
    vectors = np.asarray(matrix, dtype=np.float32)
    query = np.asarray(query_vector, dtype=np.float32).reshape(-1)
    if vectors.ndim != 2 or vectors.shape[1] != query.shape[0]:
        raise ValueError("query and embedding matrix dimensions do not match")
    if len(chunks := list(chunks)) != vectors.shape[0]:
        raise ValueError("chunk mapping count does not match embedding matrix rows")
    norm = float(np.linalg.norm(query))
    if norm:
        query = query / norm
    scores = vectors @ query
    best: dict[str, tuple[float, VectorChunk]] = {}
    for chunk, score_value in zip(chunks, scores, strict=True):
        score = float(score_value)
        current = best.get(chunk.section_id)
        if (
            current is None
            or score > current[0]
            or (score == current[0] and chunk.chunk_id < current[1].chunk_id)
        ):
            best[chunk.section_id] = (score, chunk)
    ranked = sorted(best.values(), key=lambda item: (-item[0], item[1].section_id))[:k]
    return [
        DenseHit(
            section_id=chunk.section_id,
            heading_path=chunk.heading_path,
            snippet=chunk.text,
            score=score,
            chunk_id=chunk.chunk_id,
        )
        for score, chunk in ranked
    ]


def reciprocal_rank_fusion(
    bm25_hits: Iterable[Any], dense_hits: Iterable[DenseHit], *, k: int = 5, rrf_k: int = 60
) -> list[FusedHit]:
    """Fuse lists using sum(1 / (rrf_k + one-based rank)) over each top-50 list."""
    if k < 1:
        raise ValueError("k must be at least one")
    fused: dict[str, float] = {}
    bm25_by_id: dict[str, Any] = {}
    dense_by_id: dict[str, DenseHit] = {}
    for rank, hit in enumerate(list(bm25_hits)[:50], start=1):
        section_id = hit.section_id
        fused[section_id] = fused.get(section_id, 0.0) + 1.0 / (rrf_k + rank)
        bm25_by_id[section_id] = hit
    for rank, hit in enumerate(list(dense_hits)[:50], start=1):
        section_id = hit.section_id
        fused[section_id] = fused.get(section_id, 0.0) + 1.0 / (rrf_k + rank)
        dense_by_id[section_id] = hit

    rows: list[FusedHit] = []
    for section_id, score in fused.items():
        keyword = bm25_by_id.get(section_id)
        dense = dense_by_id.get(section_id)
        canonical = dense or keyword
        rows.append(
            FusedHit(
                section_id=section_id,
                heading_path=canonical.heading_path,
                snippet=canonical.snippet,
                score=score,
                bm25_score=keyword.score if keyword is not None else None,
                dense_score=dense.score if dense is not None else None,
                chunk_id=canonical.chunk_id,
            )
        )
    return sorted(rows, key=lambda hit: (-hit.score, hit.section_id))[:k]


class DenseSearcher:
    """A process-local, read-only matrix and CPU query encoder."""

    def __init__(self, matrix: np.ndarray, chunks: list[VectorChunk], model: Any):
        self.matrix = matrix
        self.chunks = chunks
        self.model = model

    @classmethod
    def load(
        cls,
        database_path: Path = DATABASE_PATH,
        embeddings_path: Path = EMBEDDINGS_PATH,
        model_factory=load_model,
    ) -> DenseSearcher:
        if not embeddings_path.is_file():
            raise FileNotFoundError("dense index is missing; run python -m app.ingest")
        if not METADATA_PATH.is_file():
            raise FileNotFoundError("dense index metadata is missing; run python -m app.ingest")
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        matrix = np.load(embeddings_path, mmap_mode="r", allow_pickle=False)
        with sqlite3.connect(database_path) as connection:
            fingerprint_rows = connection.execute(
                """SELECT c.id, c.section_id, s.heading_path, c.text
                   FROM chunks AS c JOIN sections AS s ON s.id = c.section_id
                   ORDER BY c.id"""
            ).fetchall()
            rows = connection.execute(
                f"""SELECT c.id, c.section_id, s.heading_path, c.text
                    FROM {EMBEDDING_MAP_TABLE} AS m
                    JOIN chunks AS c ON c.id = m.chunk_id
                    JOIN sections AS s ON s.id = c.section_id
                    ORDER BY m.embedding_row"""
            ).fetchall()
        chunks = [VectorChunk(*row) for row in rows]
        fingerprint = chunk_fingerprint(fingerprint_rows)
        if (
            metadata.get("model_name") != MODEL_NAME
            or metadata.get("model_revision") != MODEL_REVISION
            or metadata.get("dimension") != EMBEDDING_DIMENSION
            or metadata.get("chunks_sha256") != fingerprint
        ):
            raise ValueError(
                "dense metadata does not match indexed chunks; run python -m app.ingest"
            )
        if matrix.shape != (len(chunks), EMBEDDING_DIMENSION) or matrix.dtype != np.float32:
            raise ValueError(
                f"dense matrix/mapping mismatch: matrix={matrix.shape}, mapped_chunks={len(chunks)}"
            )
        return cls(matrix, chunks, model_factory(device="cpu", local_files_only=True))

    def search(self, query: str, k: int = 5) -> list[DenseHit]:
        query_vector = encode_texts(self.model, [query], batch_size=1)[0]
        return cosine_section_search(query_vector, self.matrix, self.chunks, k=k)


@lru_cache(maxsize=2)
def cached_dense_searcher(database_path: str, embeddings_path: str) -> DenseSearcher:
    """Load the dense matrix and query model once for each path per process."""
    return DenseSearcher.load(Path(database_path), Path(embeddings_path))


def get_dense_searcher(database_path: Path = DATABASE_PATH) -> DenseSearcher:
    return cached_dense_searcher(str(database_path.resolve()), str(EMBEDDINGS_PATH.resolve()))
