# TriQuery Architecture

This document records the decided architecture and current implementation boundary. Phase 1 contains only the backend shell and frozen study documentation. The user interface will be created separately in Lovable and integrated later.

## Stack

| Layer | Choice | Reason | Status |
|---|---|---|---|
| Runtime | Python 3.12 with uv | Fast, reproducible environment and lockfile workflow. | Phase 1 scaffold; local verification used Python 3.13 and pip because uv is unavailable. |
| API | FastAPI, Pydantic v2, Uvicorn | Typed contracts, OpenAPI, and a lightweight local server. | Phase 1 stub. |
| HTTP client | httpx | Planned async communication with the local Ollama API. | Declared in Phase 1; model communication is not built yet. |
| Metadata | SQLite from the Python standard library | Zero infrastructure and easy inspection. | Phase 3 - not built yet. |
| Vector search | NumPy exact cosine over cached `.npy` embeddings | Deterministic and sufficient for a corpus of a few thousand sections. | Phase 4 - not built yet. |
| Keyword search | Custom BM25 | Full control over code, Devanagari, and Hinglish tokenisation. | Phase 3 - not built yet. |
| Embeddings | BAAI/bge-m3 via sentence-transformers | Multilingual dense baseline with long context support. | Phase 4 - not built yet. |
| Answer model | Qwen3 4B Q4_K_M via local Ollama | Fits the confirmed laptop allocation and keeps inference offline. | Phase 6 - not built yet. |
| Optional reranker | bge-reranker-v2-m3 | Enabled only if R3 failures justify it. | Later phase - not built yet. |
| UI | Lovable project, integrated later | Frontend implementation is outside the revised Phase 1 scope. | Not built yet. |

The project intentionally does not use LangChain, LlamaIndex, a hosted vector database, cloud model APIs, analytics, or telemetry.

## Architecture

```text
ONE LAPTOP - NO NETWORK

Lovable UI (later; not in this repository yet)
                 |
                 | localhost REST / SSE
                 v
FastAPI backend (Phase 1 stub)
  |-- GET /api/health: application, Ollama reachability, index status
  |-- GET /api/system: explicitly unconfigured system placeholders
  |
  |-- style detection                         Phase 3 - not built yet
  |-- BM25 + BGE-M3 retrieval                 Phase 3/4 - not built yet
  |-- optional fusion / translation / rerank  Later phase - not built yet
  |-- top-5 refusal gate + cited answer        Phase 6 - not built yet
  |-- evaluator and frozen metrics             Phase 4 - not built yet
  |
  |-- SQLite metadata                          Phase 3 - not built yet
  |-- cached NumPy embeddings                  Phase 4 - not built yet
  `-- Ollama at localhost:11434                Phase 6 - not built yet
```

When a future `frontend/dist` exists, FastAPI will serve it at `/`. Until then, `/` returns an explicit backend-only Phase 1 status response. The supported server bind address is `127.0.0.1`.

## Planned request pipeline

```text
question
  -> deterministic style detection
  -> optional normalisation or translation
  -> BM25 and BGE-M3 dense retrieval
  -> optional reciprocal-rank fusion
  -> optional reranking when justified by R3 failures
  -> top 5 deduplicated sections
  -> refusal gate
  -> cited answer in the user's style, or a clear refusal
```

This pipeline is planned only; Phase 1 makes no claim that retrieval, evaluation, or generation works.

## Hardware allocation

Confirmed host hardware: 16 GB RAM and NVIDIA RTX 2050 with 4 GB VRAM. Runtime detection and measurements are not configured in Phase 1.

| Component | Planned placement | Planned memory | Status |
|---|---|---|---|
| Qwen3 4B Q4_K_M | GPU through Ollama | Approximately 2.5 GB VRAM plus KV cache; `num_ctx=4096` is planned. | Phase 6 - not built yet. |
| BGE-M3 corpus ingest | GPU in fp16 batches while the LLM is unloaded | Approximately 1.2 GB VRAM. | Phase 4 - not built yet. |
| BGE-M3 query embedding | CPU | Approximately 2.2 GB RAM. | Phase 4 - not built yet. |
| Optional bge-reranker-v2-m3 | GPU for retrieval-only evaluation; CPU at ask time | Approximately 1.2 GB when used on GPU. | Later phase - not built yet. |
| FastAPI, SQLite, NumPy, and UI | CPU and system RAM | Planned combined working allocation of approximately 1-2 GB RAM. | Only FastAPI stub exists in Phase 1. |

The planned context budget is about 2,600 retrieved tokens, about 300 system/question tokens, and at most 350 answer tokens within `num_ctx=4096`. These are design allocations from the build plan, not measured Phase 1 results.

