"""Local document storage. Each directory is one independently removable index."""

import json
import shutil
from functools import cache
from pathlib import Path
from uuid import uuid4

import pymupdf
from fastapi import HTTPException
from qdrant_client import QdrantClient, models

from app.bm25 import BM25Index, SearchChunk
from app.dense import DenseHit, reciprocal_rank_fusion
from app.embeddings import MODEL_PATH, encode_texts, load_model

ROOT = Path(__file__).resolve().parents[2] / "data/vaani"
LIMIT = 50 * 1024 * 1024


@cache
def encoder():
    if not (MODEL_PATH / "pytorch_model.bin").is_file():
        raise HTTPException(503, "Set up local BGE-M3 in models/bge-m3.")
    return load_model("cpu", local_files_only=True)


def embed(texts):
    return encode_texts(encoder(), texts).tolist()


def extract(name, raw):
    if len(raw) > LIMIT:
        raise HTTPException(413, "File exceeds the 50 MB limit.")
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".txt", ".md"}:
        raise HTTPException(415, "Choose a PDF, TXT or MD file.")
    if suffix == ".pdf":
        try:
            with pymupdf.open(stream=raw, filetype="pdf") as pdf:
                if not pdf.is_pdf or pdf.needs_pass:
                    raise HTTPException(422, "Choose an unlocked PDF.")
                pages = [page.get_text() for page in pdf]
        except (RuntimeError, ValueError) as exc:
            raise HTTPException(422, "Cannot read this PDF.") from exc
        if not any(t.strip() for t in pages):
            raise HTTPException(422, "OCR not supported yet. Choose a PDF with selectable text.")
    else:
        try:
            pages = [raw.decode("utf-8-sig")]
        except UnicodeError as exc:
            raise HTTPException(422, "Save text as UTF-8.") from exc
        if not pages[0].strip() or "\x00" in pages[0]:
            raise HTTPException(422, "Choose a nonempty UTF-8 text file.")
    return pages


def chunks(doc, pages):
    for page, text in enumerate(pages, 1):
        for start in range(0, len(text), 700):
            end = min(len(text), start + 800)
            if text[start:end].strip():
                yield dict(
                    document_id=doc,
                    page=page,
                    start=start,
                    end=end,
                    text=text[start:end],
                    id=f"{doc}:{page}:{start}",
                )
            if end == len(text):
                break


def documents():
    return [
        json.loads(p.read_text(encoding="utf8"))
        for p in sorted(ROOT.glob("*/meta.json"))
        if not p.parent.name.startswith(".")
    ]


def ingest(name, raw):
    pages = extract(name, raw)
    doc = uuid4().hex
    folder = ROOT / ("." + doc)
    folder.mkdir(parents=True)
    meta = dict(id=doc, name=name, pages=len(pages))
    try:
        (folder / "original").write_bytes(raw)
        (folder / "pages.json").write_text(json.dumps(pages), encoding="utf8")
        rows = list(chunks(doc, pages))
        client = QdrantClient(path=str(folder / "vectors"))
        try:
            client.create_collection(
                "pages",
                vectors_config=models.VectorParams(size=1024, distance=models.Distance.COSINE),
            )
            for first in range(0, len(rows), 32):
                batch = rows[first : first + 32]
                vectors = embed([r["text"] for r in batch])
                client.upsert(
                    "pages",
                    points=[
                        models.PointStruct(id=i, vector=v, payload=r)
                        for i, (r, v) in enumerate(zip(batch, vectors, strict=True), first)
                    ],
                )
        finally:
            client.close()
        (folder / "meta.json").write_text(json.dumps(meta), encoding="utf8")
        folder.rename(ROOT / doc)
    except Exception:
        shutil.rmtree(folder)
        raise
    return meta


def retrieve(query, doc=None):
    selected = [d for d in documents() if not doc or d["id"] == doc]
    if doc and not selected:
        raise HTTPException(404, "Document unavailable.")
    if not selected:
        return []
    vector = embed([query])[0]
    rows = {}
    dense = []
    for d in selected:
        folder = ROOT / d["id"]
        pages = json.loads((folder / "pages.json").read_text(encoding="utf8"))
        for row in chunks(d["id"], pages):
            rows[row["id"]] = dict(row, name=d["name"])
        client = QdrantClient(path=str(folder / "vectors"))
        try:
            for hit in client.query_points("pages", query=vector, limit=50).points:
                key = hit.payload["id"]
                dense.append(DenseHit(key, d["name"], rows[key]["text"], hit.score, key))
        finally:
            client.close()
    dense.sort(key=lambda h: (-h.score, h.chunk_id))
    keyword = BM25Index(SearchChunk(k, k, r["name"], r["text"]) for k, r in rows.items())
    hits = reciprocal_rank_fusion(keyword.search(query, 50), dense)
    return [
        dict(rows[h.chunk_id], score=h.score, dense=h.dense_score, bm25=h.bm25_score) for h in hits
    ]
