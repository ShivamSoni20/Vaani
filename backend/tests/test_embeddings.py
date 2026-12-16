"""Embedding build tests use fake encoders and small temporary SQLite fixtures."""

import sqlite3

import numpy as np

from app import embeddings


def _database(path) -> None:
    with sqlite3.connect(path) as connection:
        connection.executescript(
            """
            CREATE TABLE sections (id TEXT PRIMARY KEY, heading_path TEXT);
            CREATE TABLE chunks (id TEXT PRIMARY KEY, section_id TEXT, text TEXT);
            INSERT INTO sections VALUES ('s1', 'Auth > Reset password');
            INSERT INTO chunks VALUES ('c1', 's1', 'reset password');
            INSERT INTO chunks VALUES ('c2', 's1', 'confirm by email');
            """
        )


class FakeEncoder:
    def encode(self, texts, **_kwargs):
        values = np.zeros((len(texts), embeddings.EMBEDDING_DIMENSION), dtype=np.float32)
        values[:, 0] = 3.0
        return values


def test_embedding_build_writes_mapping_and_reuses_matching_fingerprint(
    tmp_path, monkeypatch
) -> None:
    database_path = tmp_path / "fixture.db"
    _database(database_path)
    monkeypatch.setattr(embeddings, "INDEX_ROOT", tmp_path)
    monkeypatch.setattr(embeddings, "EMBEDDINGS_PATH", tmp_path / "embeddings.npy")
    monkeypatch.setattr(embeddings, "METADATA_PATH", tmp_path / "index_metadata.json")
    calls = []

    def model_factory(**kwargs):
        calls.append(kwargs)
        return FakeEncoder()

    built = embeddings.build_embeddings(database_path, model_factory=model_factory)
    reused = embeddings.build_embeddings(database_path, model_factory=model_factory)

    assert built.embedded_chunks == 2
    assert not built.reused
    assert built.matrix_shape == (2, embeddings.EMBEDDING_DIMENSION)
    assert reused.reused
    assert reused.embedded_chunks == 0
    assert len(calls) == 1
    matrix = np.load(tmp_path / "embeddings.npy")
    np.testing.assert_allclose(np.linalg.norm(matrix, axis=1), [1.0, 1.0])
    with sqlite3.connect(database_path) as connection:
        mapping = connection.execute(
            "SELECT chunk_id, embedding_row FROM embedding_map ORDER BY embedding_row"
        ).fetchall()
    assert mapping == [("c1", 0), ("c2", 1)]


def test_chunk_fingerprint_changes_when_chunk_text_changes() -> None:
    first = embeddings.chunk_fingerprint([("id", "section", "heading", "old text")])
    second = embeddings.chunk_fingerprint([("id", "section", "heading", "new text")])

    assert first != second


def test_cpu_checkpoints_resume_in_original_order(tmp_path):
    class Encoder:
        calls = []

        def tokenizer(self, texts, **kwargs):
            return {"input_ids": [range(int(text)) for text in texts]}

        def encode(self, texts, **kwargs):
            self.calls.append(texts)
            return np.eye(len(texts), embeddings.EMBEDDING_DIMENSION, k=int(texts[0]) % 10)

    encoder = Encoder()
    texts = ["2", "1025", "2049"]
    options = dict(batch_size=embeddings.CPU_BATCH_SIZE, checkpoint_dir=tmp_path)
    matrix = embeddings.encode_corpus_texts(encoder, texts, **options)
    assert matrix.argmax(axis=1).tolist() == [2, 5, 9]
    (tmp_path / "1.npy").unlink()
    encoder.calls.clear()
    resumed = embeddings.encode_corpus_texts(encoder, texts, **options)
    assert encoder.calls == [["1025"]]
    np.testing.assert_array_equal(matrix, resumed)
