"""Pinned BGE-M3 chunk embeddings and deterministic on-disk index metadata."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import warnings
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from app.ingest import DATABASE_PATH, INDEX_ROOT

MODEL_NAME = "BAAI/bge-m3"
MODEL_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "bge-m3"
MODEL_PATH = Path(os.environ.get("TRIQUERY_BGE_M3_PATH", DEFAULT_MODEL_PATH)).expanduser()
EMBEDDING_DIMENSION = 1024
EMBEDDINGS_PATH = INDEX_ROOT / "embeddings.npy"
METADATA_PATH = INDEX_ROOT / "index_metadata.json"
EMBEDDING_MAP_TABLE = "embedding_map"
CPU_BATCH_SIZE = 8
GPU_BATCH_SIZE = 32
CPU_MEDIUM_LENGTH = 1024
CPU_LONG_LENGTH = 2048


@dataclass(frozen=True)
class EmbeddingBuildResult:
    embedded_chunks: int
    reused: bool
    device: str
    wall_time_seconds: float
    matrix_shape: tuple[int, int]
    file_size_bytes: int
    fingerprint: str


def load_model(device: str = "cpu", *, local_files_only: bool = False) -> SentenceTransformer:
    """Load a local BGE-M3 copy when configured, otherwise the pinned Hub revision."""
    has_local_model = (MODEL_PATH / "config.json").is_file() and (
        (MODEL_PATH / "model.safetensors").is_file()
        or (MODEL_PATH / "pytorch_model.bin").is_file()
    )
    model_source = str(MODEL_PATH) if has_local_model else MODEL_NAME
    model = SentenceTransformer(
        model_source,
        revision=MODEL_REVISION if model_source == MODEL_NAME else None,
        device=device,
        local_files_only=local_files_only,
    )
    dimension = model.get_sentence_embedding_dimension()
    if dimension != EMBEDDING_DIMENSION:
        raise ValueError(
            f"{MODEL_NAME} produced dimension {dimension}; expected {EMBEDDING_DIMENSION}"
        )
    if device.startswith("cuda"):
        model.half()
    return model


def normalize_matrix(vectors: np.ndarray) -> np.ndarray:
    """Return a float32 matrix whose nonzero rows have unit L2 norm."""
    matrix = np.asarray(vectors, dtype=np.float32)
    if matrix.ndim != 2:
        raise ValueError(f"embedding matrix must be 2D, got shape {matrix.shape}")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return np.divide(matrix, norms, out=np.zeros_like(matrix), where=norms > 0)


def encode_texts(
    model: Any,
    texts: list[str],
    *,
    batch_size: int = CPU_BATCH_SIZE,
    show_progress_bar: bool = False,
) -> np.ndarray:
    """Encode and L2-normalize texts; supports small fake models in tests."""
    if not texts:
        return np.empty((0, EMBEDDING_DIMENSION), dtype=np.float32)
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=show_progress_bar,
    )
    matrix = normalize_matrix(np.asarray(vectors))
    if matrix.shape != (len(texts), EMBEDDING_DIMENSION):
        raise ValueError(
            f"model returned shape {matrix.shape}; expected ({len(texts)}, {EMBEDDING_DIMENSION})"
        )
    return matrix


def encode_corpus_texts(
    model: Any,
    texts: list[str],
    *,
    batch_size: int,
    checkpoint_dir: Path,
    show_progress_bar: bool = False,
) -> np.ndarray:
    """Use smaller CPU batches for long chunks and restore original chunk order."""
    tokenizer = getattr(model, "tokenizer", None)
    if tokenizer is None or batch_size != CPU_BATCH_SIZE or len(texts) < 2:
        return encode_texts(
            model, texts, batch_size=batch_size, show_progress_bar=show_progress_bar
        )

    tokenized = tokenizer(texts, add_special_tokens=True, truncation=False, padding=False)
    groups: dict[int, list[int]] = {}
    for index, input_ids in enumerate(tokenized["input_ids"]):
        length = len(input_ids)
        group_size = 1 if length > CPU_LONG_LENGTH else (
            2 if length > CPU_MEDIUM_LENGTH else CPU_BATCH_SIZE
        )
        groups.setdefault(group_size, []).append(index)

    vectors = np.empty((len(texts), EMBEDDING_DIMENSION), dtype=np.float32)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    completed = 0
    for group_size, indices in sorted(groups.items()):
        indices.sort(key=lambda i: len(tokenized["input_ids"][i]), reverse=True)
        for start in range(0, len(indices), group_size):
            batch = indices[start : start + group_size]
            path = checkpoint_dir / ("-".join(map(str, batch)) + ".npy")
            if path.exists():
                values = np.load(path, allow_pickle=False)
            else:
                values = encode_texts(model, [texts[i] for i in batch], batch_size=group_size)
                temp = path.with_suffix(".tmp")
                with temp.open("wb") as stream:
                    np.save(stream, values, allow_pickle=False)
                temp.replace(path)
            if values.shape != (len(batch), EMBEDDING_DIMENSION):
                raise ValueError(f"Invalid embedding checkpoint: {path}")
            vectors[batch] = values
            completed += len(batch)
            if show_progress_bar:
                print(f"Embedded or resumed {completed}/{len(texts)}", flush=True)
    return vectors


def chunk_fingerprint(rows: Iterable[tuple[str, str, str, str]]) -> str:
    """Hash ordered (chunk id, section id, heading path, text) records unambiguously."""
    digest = hashlib.sha256()
    for row in rows:
        digest.update(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def _read_chunk_rows(database_path: Path) -> list[tuple[str, str, str, str]]:
    with sqlite3.connect(database_path) as connection:
        return connection.execute(
            """SELECT c.id, c.section_id, s.heading_path, c.text
               FROM chunks AS c JOIN sections AS s ON s.id = c.section_id
               ORDER BY c.id"""
        ).fetchall()


def _write_embedding_map(database_path: Path, chunk_ids: list[str]) -> None:
    with sqlite3.connect(database_path) as connection:
        connection.execute(f"DROP TABLE IF EXISTS {EMBEDDING_MAP_TABLE}")
        connection.execute(
            f"""CREATE TABLE {EMBEDDING_MAP_TABLE} (
                chunk_id TEXT PRIMARY KEY REFERENCES chunks(id),
                embedding_row INTEGER NOT NULL UNIQUE
            )"""
        )
        connection.executemany(
            f"INSERT INTO {EMBEDDING_MAP_TABLE} (chunk_id, embedding_row) VALUES (?, ?)",
            [(chunk_id, row) for row, chunk_id in enumerate(chunk_ids)],
        )
        connection.commit()


def _cached_matrix_matches(fingerprint: str, row_count: int) -> tuple[bool, dict[str, Any]]:
    if not EMBEDDINGS_PATH.is_file() or not METADATA_PATH.is_file():
        return False, {}
    try:
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        matrix = np.load(EMBEDDINGS_PATH, mmap_mode="r", allow_pickle=False)
    except (OSError, ValueError, json.JSONDecodeError):
        return False, {}
    matches = (
        metadata.get("model_name") == MODEL_NAME
        and metadata.get("model_revision") == MODEL_REVISION
        and metadata.get("dimension") == EMBEDDING_DIMENSION
        and metadata.get("chunks_sha256") == fingerprint
        and matrix.shape == (row_count, EMBEDDING_DIMENSION)
        and matrix.dtype == np.float32
    )
    return matches, metadata


def build_embeddings(
    database_path: Path = DATABASE_PATH,
    *,
    force: bool = False,
    model_factory: Callable[..., Any] = load_model,
) -> EmbeddingBuildResult:
    """Reuse an identical chunk matrix or rebuild it and its SQLite row map."""
    started = time.perf_counter()
    rows = _read_chunk_rows(database_path)
    fingerprint = chunk_fingerprint(rows)
    chunk_ids = [row[0] for row in rows]
    INDEX_ROOT.mkdir(parents=True, exist_ok=True)

    reused, old_metadata = _cached_matrix_matches(fingerprint, len(rows))
    if reused and not force:
        _write_embedding_map(database_path, chunk_ids)
        matrix = np.load(EMBEDDINGS_PATH, mmap_mode="r", allow_pickle=False)
        return EmbeddingBuildResult(
            embedded_chunks=0,
            reused=True,
            device=str(old_metadata.get("device", "unknown")),
            wall_time_seconds=time.perf_counter() - started,
            matrix_shape=matrix.shape,
            file_size_bytes=EMBEDDINGS_PATH.stat().st_size,
            fingerprint=fingerprint,
        )

    if torch.cuda.is_available():
        device = "cuda"
        batch_size = GPU_BATCH_SIZE
    else:
        device = "cpu"
        batch_size = CPU_BATCH_SIZE
        warnings.warn(
            "CUDA is unavailable; embedding corpus chunks on CPU. "
            "This may take substantially longer.",
            RuntimeWarning,
            stacklevel=2,
        )
    model = model_factory(device=device, local_files_only=False)
    texts = [f"{heading_path}\n{text}" for _, _, heading_path, text in rows]
    checkpoints = INDEX_ROOT / "checkpoints" / MODEL_REVISION / fingerprint
    if force or device == "cuda":
        matrix = encode_texts(model, texts, batch_size=batch_size, show_progress_bar=True)
    else:
        matrix = encode_corpus_texts(
            model, texts, batch_size=batch_size, checkpoint_dir=checkpoints, show_progress_bar=True
        )
    temp_path = EMBEDDINGS_PATH.with_suffix(".npy.tmp")
    with temp_path.open("wb") as output:
        np.save(output, matrix, allow_pickle=False)
    temp_path.replace(EMBEDDINGS_PATH)
    metadata = {
        "model_name": MODEL_NAME,
        "model_revision": MODEL_REVISION,
        "dimension": EMBEDDING_DIMENSION,
        "chunks_sha256": fingerprint,
        "chunk_count": len(rows),
        "matrix_shape": list(matrix.shape),
        "dtype": "float32",
        "l2_normalized": True,
        "device": device,
        "batch_size": batch_size,
        "generated_at_utc": datetime.now(UTC).isoformat(),
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    _write_embedding_map(database_path, chunk_ids)
    return EmbeddingBuildResult(
        embedded_chunks=len(rows),
        reused=False,
        device=device,
        wall_time_seconds=time.perf_counter() - started,
        matrix_shape=matrix.shape,
        file_size_bytes=EMBEDDINGS_PATH.stat().st_size,
        fingerprint=fingerprint,
    )
