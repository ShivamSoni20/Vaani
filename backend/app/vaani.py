"""Vaani local-only API."""

import asyncio
import os
import shutil
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import document_tools, harness, library, memory, voice
from app.harness import library_lock as lock
from app.local_llm import setup

# Apply before the first lazy import of the speech and embedding libraries.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend/dist"
app = FastAPI(title="Vaani", docs_url=None, redoc_url=None)
app.include_router(voice.router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    query: str = Field(min_length=1, max_length=500)
    document_id: UUID | None = None
    session_id: UUID | None = None


@app.get("/api/documents")
def listing():
    with lock:
        docs = library.documents()
    return dict(documents=docs, setup=setup())


@app.post("/api/documents")
def upload(file: UploadFile):
    if file.size and file.size > library.LIMIT:
        raise HTTPException(413, "File exceeds 50 MB.")
    with lock:
        return library.ingest(file.filename or "", file.file.read(library.LIMIT + 1))


@app.delete("/api/documents/{doc}")
def delete(doc: UUID):
    with lock:
        path = library.ROOT / doc.hex
        if not path.is_dir():
            raise HTTPException(404, "Document unavailable.")
        memory.forget_document(doc.hex)
        shutil.rmtree(path)
    return {"deleted": doc.hex}


@app.get("/api/sessions")
def sessions():
    with lock:
        return {"sessions": memory.listing()}


@app.get("/api/sessions/{sid}")
def history(sid: UUID):
    with lock:
        return memory.history(sid.hex)


@app.delete("/api/sessions/{sid}")
def clear_chat(sid: UUID):
    with lock:
        memory.delete(sid.hex)
    return {"deleted": sid.hex}


@app.post("/api/tools/search_documents")
def search_documents(request: document_tools.SearchInput):
    with lock:
        return {"results": document_tools.call("search_documents", **request.model_dump())}


@app.post("/api/tools/fetch_page")
def fetch_page(request: document_tools.PageInput):
    with lock:
        return document_tools.call("fetch_page", **request.model_dump())


def load_chat(request, comparison):
    with lock:
        return memory.open_session(
            request.session_id.hex if request.session_id else None,
            request.document_id.hex if request.document_id else None,
            comparison,
        )


async def execute(request: Question, comparison=None):
    trace = {}
    try:
        session = await asyncio.to_thread(load_chat, request, comparison)
        return await harness.run(
            request.query,
            session.document_id,
            session=session,
            comparison=list(session.comparison) if session.comparison else None,
            trace=trace,
        )
    except HTTPException as exc:
        if not trace:
            raise
        return JSONResponse({"detail": exc.detail, "trace": trace}, status_code=exc.status_code)
    except Exception:
        # Index and model exceptions may include private text or local paths.
        trace["outcome"] = "error"
        return JSONResponse({"detail": "Local processing failed.", "trace": trace}, status_code=500)


@app.post("/api/ask")
async def ask(request: Question):
    return await execute(request)


@app.post("/api/tools/summarize_document")
async def summarize_document(request: document_tools.SummaryInput):
    return await execute(
        Question(query="Summarize this document.", document_id=request.document_id)
    )


@app.post("/api/tools/compare_documents")
async def compare_documents(request: document_tools.ComparisonInput):
    return await execute(Question(query=request.query), [doc.hex for doc in request.document_ids])


if FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"))

    @app.get("/")
    def home():
        return FileResponse(
            FRONTEND_DIST / "index.html",
            headers={
                "Content-Security-Policy": (
                    "default-src 'none'; script-src 'self'; style-src 'self'; "
                    "connect-src 'self'; font-src 'self'; img-src 'self' data:; "
                    "media-src blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
                ),
                "Referrer-Policy": "no-referrer",
            },
        )
