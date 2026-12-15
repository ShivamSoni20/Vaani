"""CLI entry point for BM25 search over the ingested SQLite corpus."""

from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from pathlib import Path

from app.bm25 import BM25Index, SearchChunk
from app.ingest import DATABASE_PATH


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


def search(
    query: str, method: str = "bm25", k: int = 5, database_path: Path = DATABASE_PATH
):
    if method != "bm25":
        raise NotImplementedError(
            f"search method {method!r} is not available; only 'bm25' is implemented"
        )
    return load_index(database_path).search(query, k=k)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="search query")
    parser.add_argument("--method", default="bm25")
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args(argv)
    started = time.perf_counter()
    try:
        results = search(args.query, method=args.method, k=args.k)
    except (OSError, sqlite3.Error, NotImplementedError, ValueError) as exc:
        print(f"search failed: {exc}", file=sys.stderr)
        return 1
    elapsed_ms = (time.perf_counter() - started) * 1000
    print(f"method=bm25 latency_ms={elapsed_ms:.2f} results={len(results)}")
    for rank, result in enumerate(results, start=1):
        print(f"{rank}. {result.section_id}\t{result.heading_path}\tscore={result.score:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

