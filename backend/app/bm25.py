"""Custom BM25 ranking over chunks.

Each chunk's heading path is tokenized and appended twice to its body token
list before indexing. Heading terms therefore receive three occurrences total
(the ordinary body text plus two boost copies), using standard BM25 term
frequency and document-length calculations.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from app.tokenizer import tokenize


@dataclass(frozen=True)
class SearchChunk:
    chunk_id: str
    section_id: str
    heading_path: str
    text: str
    ord: int = 0


@dataclass(frozen=True)
class SearchResult:
    section_id: str
    heading_path: str
    snippet: str
    score: float
    chunk_id: str


class BM25Index:
    """In-memory BM25 index with deterministic section deduplication."""

    def __init__(self, chunks: Iterable[SearchChunk], k1: float = 1.5, b: float = 0.75):
        if k1 <= 0:
            raise ValueError("k1 must be greater than zero")
        if not 0 <= b <= 1:
            raise ValueError("b must be between zero and one")
        self.chunks = list(chunks)
        self.k1 = k1
        self.b = b
        self.document_tokens: list[list[str]] = []
        self.term_frequencies: list[Counter[str]] = []
        self.document_frequencies: Counter[str] = Counter()
        total_length = 0

        for chunk in self.chunks:
            body_tokens = tokenize(chunk.text)
            heading_tokens = tokenize(chunk.heading_path)
            tokens = body_tokens + heading_tokens + heading_tokens
            frequencies = Counter(tokens)
            self.document_tokens.append(tokens)
            self.term_frequencies.append(frequencies)
            for term in frequencies:
                self.document_frequencies[term] += 1
            total_length += len(tokens)

        self.average_document_length = total_length / len(self.chunks) if self.chunks else 0.0

    def search(self, query: str, k: int = 5) -> list[SearchResult]:
        if k < 1:
            raise ValueError("k must be at least one")
        query_terms = tokenize(query)
        if not query_terms or not self.chunks:
            return []

        corpus_size = len(self.chunks)
        best_by_section: dict[str, tuple[float, SearchChunk]] = {}
        for index, chunk in enumerate(self.chunks):
            frequencies = self.term_frequencies[index]
            document_length = len(self.document_tokens[index])
            score = 0.0
            for term in query_terms:
                term_frequency = frequencies.get(term, 0)
                if not term_frequency:
                    continue
                document_frequency = self.document_frequencies[term]
                inverse_frequency = math.log1p(
                    (corpus_size - document_frequency + 0.5) / (document_frequency + 0.5)
                )
                normalization = self.k1 * (
                    1 - self.b + self.b * document_length / self.average_document_length
                )
                score += inverse_frequency * (
                    term_frequency * (self.k1 + 1) / (term_frequency + normalization)
                )
            if score <= 0:
                continue

            current = best_by_section.get(chunk.section_id)
            tie_key = (chunk.ord, chunk.chunk_id)
            if current is None or score > current[0] or (
                score == current[0] and tie_key < (current[1].ord, current[1].chunk_id)
            ):
                best_by_section[chunk.section_id] = (score, chunk)

        ranked = sorted(best_by_section.items(), key=lambda item: (-item[1][0], item[0]))[:k]
        return [
            SearchResult(
                section_id=section_id,
                heading_path=chunk.heading_path,
                snippet=chunk.text,
                score=score,
                chunk_id=chunk.chunk_id,
            )
            for section_id, (score, chunk) in ranked
        ]


def search_chunks(
    chunks: Iterable[SearchChunk],
    query: str,
    k: int = 5,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[SearchResult]:
    """Build an in-memory BM25 index and search it once."""
    return BM25Index(chunks, k1=k1, b=b).search(query, k=k)
