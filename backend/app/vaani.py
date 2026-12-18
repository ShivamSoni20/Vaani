"""Vaani local-only API."""

import asyncio
import shutil
from uuid import UUID

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import harness, library
from app.harness import library_lock as lock
from app.local_llm import setup
from app.main import FRONTEND_DIST

app = FastAPI(title="Vaani", docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    query: str = Field(min_length=1, max_length=500)
    document_id: UUID | None = None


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
        shutil.rmtree(path)
    return {"deleted": doc.hex}


def sources_available(sources):
    # Another tab can erase a document while the model is responding.
    with lock:
        return all((library.ROOT / row["document_id"] / "meta.json").is_file() for row in sources)


@app.post("/api/ask")
async def ask(request: Question):
    trace = {}
    try:
        reply = await harness.run(
            request.query,
            request.document_id.hex if request.document_id else None,
            trace=trace,
        )
        if reply["sources"] and not await asyncio.to_thread(sources_available, reply["sources"]):
            trace["outcome"] = "error"
            raise HTTPException(404, "Document unavailable.")
        return reply
    except HTTPException as exc:
        return JSONResponse({"detail": exc.detail, "trace": trace}, status_code=exc.status_code)
    except Exception:
        # Index and model exceptions may include private text or local paths.
        trace["outcome"] = "error"
        return JSONResponse({"detail": "Local processing failed.", "trace": trace}, status_code=500)


if FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"))

    @app.get("/")
    def home():
        return FileResponse(FRONTEND_DIST / "index.html")
