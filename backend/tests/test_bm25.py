"""Tests for deterministic custom BM25 ranking."""

from app.bm25 import BM25Index, SearchChunk


def test_toy_corpus_ranks_exact_match_first() -> None:
    chunks = [
        SearchChunk("c1", "s1", "Auth > Password reset", "reset password with email"),
        SearchChunk("c2", "s2", "Database > Connect", "connect to the database"),
    ]

    results = BM25Index(chunks).search("reset password")

    assert results[0].section_id == "s1"


def test_results_dedupe_chunks_to_sections() -> None:
    chunks = [
        SearchChunk("c1", "s1", "Auth > Passwords", "password reset by email", 0),
        SearchChunk("c2", "s1", "Auth > Passwords", "reset password link", 1),
        SearchChunk("c3", "s2", "Auth > Recovery", "recover account password", 0),
    ]

    results = BM25Index(chunks).search("password reset")

    assert len({result.section_id for result in results}) == len(results)
    assert sum(result.section_id == "s1" for result in results) == 1


def test_ties_break_by_section_id() -> None:
    chunks = [
        SearchChunk("c-z", "z-section", "Same", "alpha beta"),
        SearchChunk("c-a", "a-section", "Same", "alpha beta"),
    ]

    results = BM25Index(chunks).search("alpha beta")

    assert [result.section_id for result in results] == ["a-section", "z-section"]


def test_empty_query_returns_no_results() -> None:
    index = BM25Index([SearchChunk("c1", "s1", "Heading", "body")])

    assert index.search("  !!! ") == []

