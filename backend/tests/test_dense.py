"""Deterministic dense ranking and RRF tests use synthetic vectors only."""

from types import SimpleNamespace

import numpy as np
import pytest

from app.dense import DenseHit, VectorChunk, cosine_section_search, reciprocal_rank_fusion
from app.embeddings import EMBEDDING_DIMENSION, encode_texts


def test_cosine_ranking_deduplicates_sections_and_ties_by_section_id() -> None:
    chunks = [
        VectorChunk("b::0", "b", "B", "weaker duplicate"),
        VectorChunk("a::0", "a", "A", "best A"),
        VectorChunk("b::1", "b", "B", "best B"),
        VectorChunk("c::0", "c", "C", "equal A score"),
    ]
    matrix = np.asarray(
        [
            [0.6, 0.8],
            [1.0, 0.0],
            [0.9, 0.1],
            [1.0, 0.0],
        ],
        dtype=np.float32,
    )

    ranked = cosine_section_search(np.asarray([1.0, 0.0]), matrix, chunks, k=3)

    assert [(hit.section_id, hit.chunk_id) for hit in ranked] == [
        ("a", "a::0"),
        ("c", "c::0"),
        ("b", "b::1"),
    ]
    assert ranked[0].score == pytest.approx(1.0)


def test_rrf_uses_one_based_rank_k_60_and_deterministic_order() -> None:
    bm25 = [
        SimpleNamespace(section_id="a", heading_path="A", snippet="a", score=5.0, chunk_id="a0"),
        SimpleNamespace(section_id="b", heading_path="B", snippet="b", score=4.0, chunk_id="b0"),
    ]
    dense = [DenseHit("b", "B", "b dense", 0.9, "b1")]

    fused = reciprocal_rank_fusion(bm25, dense, k=2)

    assert [hit.section_id for hit in fused] == ["b", "a"]
    assert fused[0].score == pytest.approx(1 / 61 + 1 / 62)
    assert fused[0].bm25_score == 4.0
    assert fused[0].dense_score == 0.9
    assert fused[1].dense_score is None


def test_encode_texts_normalizes_and_checks_dimension() -> None:
    class FakeModel:
        def encode(self, texts, **_kwargs):
            return np.ones((len(texts), EMBEDDING_DIMENSION), dtype=np.float64) * 2

    matrix = encode_texts(FakeModel(), ["a", "b"])

    assert matrix.shape == (2, EMBEDDING_DIMENSION)
    assert matrix.dtype == np.float32
    assert np.linalg.norm(matrix, axis=1) == pytest.approx([1.0, 1.0])
