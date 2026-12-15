"""CLI entry point for BM25, dense and hybrid section search."""

from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.bm25 import BM25Index, SearchChunk
from app.dense import DenseHit, FusedHit, get_dense_searcher, reciprocal_rank_fusion
from app.ingest import DATABASE_PATH


@dataclass(frozen=True)
class RankedSection:
    section_id: str
    heading_path: str
    snippet: str
    score: float
    chunk_id: str
    bm25_score: float | None
    dense_score: float | None


@lru_cache(maxsize=4)
def load_index(database_path: Path = DATABASE_PATH) -> BM25Index:
    if not database_path.is_file():
        raise FileNotFoundError(
            f"search index is missing: {database_path}; run python -m app.ingest"
        )
    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            """SELECT c.id, c.section_id, s.heading_path, c.text, c.ord
               FROM chunks AS c JOIN sections AS s ON s.id = c.section_id
               ORDER BY c.id"""
        ).fetchall()
    chunks = [SearchChunk(*row) for row in rows]
    return BM25Index(chunks)


def _as_ranked(hit, *, bm25_score: float | None, dense_score: float | None) -> RankedSection:
    return RankedSection(
        section_id=hit.section_id,
        heading_path=hit.heading_path,
        snippet=hit.snippet,
        score=hit.score,
        chunk_id=hit.chunk_id,
        bm25_score=bm25_score,
        dense_score=dense_score,
    )


def search(
    query: str, method: str = "bm25", k: int = 5, database_path: Path = DATABASE_PATH
) -> list[RankedSection]:
    if method not in {"bm25", "dense", "hybrid"}:
        raise NotImplementedError(f"search method {method!r} is not implemented")
    if method == "bm25":
        return [
            _as_ranked(hit, bm25_score=hit.score, dense_score=None)
            for hit in load_index(database_path).search(query, k=k)
        ]
    dense_searcher = get_dense_searcher(database_path)
    if method == "dense":
        return [
            _as_ranked(hit, bm25_score=None, dense_score=hit.score)
            for hit in dense_searcher.search(query, k=k)
        ]
    keyword_hits = load_index(database_path).search(query, k=50)
    dense_hits: list[DenseHit] = dense_searcher.search(query, k=50)
    fused_hits: list[FusedHit] = reciprocal_rank_fusion(keyword_hits, dense_hits, k=k)
    return [
        _as_ranked(
            hit,
            bm25_score=hit.bm25_score,
            dense_score=hit.dense_score,
        )
        for hit in fused_hits
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="search query")
    parser.add_argument("--method", choices=("bm25", "dense", "hybrid"), default="bm25")
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args(argv)
    started = time.perf_counter()
    try:
        results = search(args.query, method=args.method, k=args.k)
    except (OSError, sqlite3.Error, NotImplementedError, ValueError) as exc:
        print(f"search failed: {exc}", file=sys.stderr)
        return 1
    elapsed_ms = (time.perf_counter() - started) * 1000
    print(f"method={args.method} latency_ms={elapsed_ms:.2f} results={len(results)}")
    for rank, result in enumerate(results, start=1):
        print(
            f"{rank}. {result.section_id}\t{result.heading_path}\tscore={result.score:.6f}"
            f"\tbm25_score={result.bm25_score}\tdense_score={result.dense_score}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
