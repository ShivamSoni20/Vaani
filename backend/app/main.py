"""FastAPI application for the TriQuery Phase 1 backend shell."""

import asyncio
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11434
OLLAMA_TIMEOUT_SECONDS = 0.5


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    ollama_reachable: bool
    index_present: Literal[False] = False


class ComponentStatus(BaseModel):
    status: Literal["not-configured"] = "not-configured"


class SystemResponse(BaseModel):
    status: Literal["not-configured"] = "not-configured"
    hardware: ComponentStatus
    model: ComponentStatus
    corpus: ComponentStatus


app = FastAPI(
    title="TriQuery API",
    description="Backend-only Phase 1 shell; retrieval and model inference are not implemented.",
    version="0.1.0",
)


async def ollama_is_reachable() -> bool:
    """Perform a bounded, real TCP reachability check against local Ollama."""
    try:
        _, writer = await asyncio.wait_for(
            asyncio.open_connection(OLLAMA_HOST, OLLAMA_PORT),
            timeout=OLLAMA_TIMEOUT_SECONDS,
        )
    except (TimeoutError, OSError):
        return False
    writer.close()
    await writer.wait_closed()
    return True


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(ollama_reachable=await ollama_is_reachable())


@app.get("/api/system", response_model=SystemResponse)
async def system() -> SystemResponse:
    not_configured = ComponentStatus()
    return SystemResponse(
        hardware=not_configured,
        model=not_configured,
        corpus=not_configured,
    )


if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
else:

    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "project": "TriQuery",
            "phase": "Phase 1 backend shell",
            "frontend": "not-configured; Lovable integration is planned for a later phase",
        }

