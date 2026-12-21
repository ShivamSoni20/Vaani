"""Local document storage. Each directory is one independently removable index."""

import json
import shutil
from functools import cache
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException

from app.bm25 import BM25Index, SearchChunk
from app.guardrails import blocked_pages, document_warnings

ROOT = Path(__file__).resolve().parents[2] / "data/vaani"
LIMIT = 50 * 1024 * 1024


@cache
def encoder():
    # Keep the web UI and saved chats available before the first model load.
    from app.embeddings import MODEL_PATH, load_model

    if MODEL_PATH.as_posix().startswith("//") or not all(
        (MODEL_PATH / name).is_file() for name in ("config.json", "pytorch_model.bin")
    ):
        raise HTTPException(503, "Set up local BGE-M3 in models/bge-m3.")
    return load_model("cpu", local_files_only=True)


def embed(texts):
    from app.embeddings import encode_texts

    return encode_texts(encoder(), texts).tolist()


def extract(name, raw):
    if len(raw) > LIMIT:
        raise HTTPException(413, "File exceeds the 50 MB limit.")
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".txt", ".md"}:
        raise HTTPException(415, "Choose a PDF, TXT or MD file.")
    if suffix == ".pdf":
        import pymupdf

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


def chunks(doc, pages, blocked):
    excluded = set(blocked)
    for page, text in enumerate(pages, 1):
        if page in excluded:
            continue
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


def _pages(folder):
    return json.loads((folder / "pages.json").read_text(encoding="utf8"))


def documents():
    docs = []
    for path in sorted(ROOT.glob("*/meta.json")):
        if path.parent.name.startswith("."):
            continue
        meta = json.loads(path.read_text(encoding="utf8"))
        if "warnings" not in meta:  # Libraries indexed before screening was introduced.
            pages = _pages(path.parent)
            meta["warnings"] = document_warnings(pages, blocked_pages(pages))
        docs.append(meta)
    return docs


def ingest(name, raw):
    from qdrant_client import QdrantClient, models

    pages = extract(name, raw)
    blocked = blocked_pages(pages)
    doc = uuid4().hex
    folder = ROOT / ("." + doc)
    folder.mkdir(parents=True)
    meta = dict(id=doc, name=name, pages=len(pages), warnings=document_warnings(pages, blocked))
    try:
        (folder / "original").write_bytes(raw)
        (folder / "pages.json").write_text(json.dumps(pages), encoding="utf8")
        rows = list(chunks(doc, pages, blocked))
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


def retrieve(query, doc=None, *, depth=5):
    selected = [d for d in documents() if not doc or d["id"] == doc]
    if doc and not selected:
        raise HTTPException(404, "Document unavailable.")
    if not selected:
        return []
    from qdrant_client import QdrantClient, models

    from app.dense import DenseHit, reciprocal_rank_fusion

    vector = None
    rows = {}
    dense = []
    for d in selected:
        folder = ROOT / d["id"]
        pages = _pages(folder)
        blocked = blocked_pages(pages)
        if len(blocked) == len(pages):
            continue
        for row in chunks(d["id"], pages, blocked):
            rows[row["id"]] = dict(row, name=d["name"])
        if vector is None:
            vector = embed([query])[0]
        # Legacy stores can contain unsafe points. Filter before ranking so
        # they cannot displace eligible chunks from the top 50.
        query_filter = None
        if blocked:
            query_filter = models.Filter(
                must_not=[models.FieldCondition(key="page", match=models.MatchAny(any=blocked))]
            )
        client = QdrantClient(path=str(folder / "vectors"))
        try:
            for hit in client.query_points(
                "pages", query=vector, query_filter=query_filter, limit=50
            ).points:
                key = hit.payload["id"]
                if key not in rows:
                    continue
                dense.append(DenseHit(key, d["name"], rows[key]["text"], hit.score, key))
        finally:
            client.close()
    dense.sort(key=lambda h: (-h.score, h.chunk_id))
    keyword = BM25Index(SearchChunk(k, k, r["name"], r["text"]) for k, r in rows.items())
    # At 60 even the last hit in both lists beats a semantic-only rank 1.
    # At 1 a top hit earns 1/2, so weak same-script overlap cannot crowd
    # the strongest cross-script match out of the five evidence candidates.
    hits = reciprocal_rank_fusion(keyword.search(query, 50), dense, k=depth, rrf_k=1)
    return [
        dict(rows[h.chunk_id], score=h.score, dense=h.dense_score, bm25=h.bm25_score) for h in hits
    ]
