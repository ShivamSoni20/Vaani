# Vaani

Ask questions about your own documents in English, Hindi or Hinglish. Vaani
shows a page citation you can open, or says when it cannot find support.
Upload a text-based PDF, TXT or Markdown file up to 50 MiB. Type a question
or review a microphone transcript, press **Ask**, then select a source or
**Listen**. The original file and chat history stay on this computer.

**Review Hindi transcripts before asking.** They can lose key words.
Vaani also sometimes refuses answerable questions, cites an unrelated page
or answers in a different style. Check the passage before relying on a reply.
See [known limitations](KNOWN_LIMITATIONS.md).

## Synthetic results

On **21 December 2026**, we reran **27 synthetic text questions** over
two fictional English PDFs with ten pages total after fixing two failures.
Each language had the same six answerable and three unsupported intents.
Local Qwen3 4B drafted the questions and an AI review corrected wording and
intent before scoring. These synthetic samples cannot replace real users.
They do not measure speech recognition or guarantee language fluency.

| Language | Recall@5 | MRR | Citation accuracy | Refusal accuracy | Mean / median Ask time, n=9 |
| --- | ---: | ---: | ---: | ---: | ---: |
| English | 6/6 (100%) | 1.000 | 6/6 (100%) | 3/3 (100%) | 10.09 / 8.69 s |
| Hindi | 6/6 (100%) | 1.000 | 6/6 (100%) | 3/3 (100%) | 12.02 / 11.05 s |
| Hinglish | 6/6 (100%) | 1.000 | 6/6 (100%) | 3/3 (100%) | 8.25 / 8.50 s |

The correct page ranked first in all 18 answerable cases in both the
[original run](evals/synthetic/measured.json) and the
[final rerun](evals/synthetic/verified.json). Correct citations rose from
15/18 to 18/18 and correct refusals from 8/9 to 9/9. Mean Ask time across
all 27 requests, including refusals, rose from 9.70 to 10.12 seconds.

We used these same questions to diagnose the failures. Citation accuracy
checks the cited page and text offsets. It cannot establish the accuracy or
language of every answer. Two replies gave only an English duration for
Hindi or Hinglish questions. See the [questions](evals/synthetic/questions.json)
and [scoring, intermediate results and reproduction](docs/vaani-evaluation.md).

## How local processing works

React and the stdio MCP bridge share one FastAPI worker. PyMuPDF preserves
page boundaries. A CPU BGE-M3 encoder and local Qdrant index provide dense
matches. Reciprocal rank fusion combines them with BM25. LangGraph grades
the top five and asks local Qwen3 4B to generate and verify claims against
their cited excerpts. SQLite stores the session. Turn on **Developer mode**
to inspect retrieval scores and verification steps.

After setup the application needs no Internet connection. The browser
and MCP bridge use loopback HTTP to FastAPI, which talks to Ollama on
`127.0.0.1:11434`. There are no hosted models, remote fonts or analytics
in this runtime. The [network audit](docs/vaani-network-audit.md) records
what was checked and the limits of those checks. It cannot control a separate
MCP client, browser extension or cloud-synced folder. Keep storage local and
use a trusted computer. The API has no login and files are unencrypted.

[Architecture](ARCHITECTURE.md) · [Decisions](DECISIONS.md) ·
[Changelog](CHANGELOG.md) · [Voice setup](docs/vaani-phase-4.md)

## One-time setup on Windows

The configured laptop uses 16 GB RAM and a 4 GB RTX 2050. Use Python 3.12
or 3.13, uv, Node.js and pnpm. Skip setup when the model files and build
are already present. Review download sizes before installing on a new
machine. Package downloads and local indexes take additional space.

| Item | Bytes observed on this machine | Destination |
| --- | ---: | --- |
| [Ollama v0.40.24 installer](https://github.com/ollama/ollama/releases/tag/v0.40.24) | 2,080,988,552 | `models/installers/OllamaSetup.exe` |
| Qwen3 4B, Ollama tag `qwen3:4b` | 2,497,293,931 | `models/ollama/` |
| [Pinned BGE-M3 files](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181) | 2,293,319,317 | `models/bge-m3/` |
| [Optional Whisper Base and two Piper voices](docs/vaani-phase-4.md#pinned-files) | 274,610,140 | `models/faster-whisper-base/` and `models/piper/` |

From the repository root install the locked dependencies and build the UI.

```powershell
Set-Location frontend
pnpm.cmd install --frozen-lockfile
pnpm.cmd build
Set-Location ..\backend
uv sync --locked --extra dev
Set-Location ..
New-Item -ItemType Directory -Force models\ollama,models\bge-m3 | Out-Null
```

Install Ollama and use the local server command below. On first setup only,
run `ollama pull qwen3:4b` in another window with that server running.
The measured model digest was
`359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`.
An Ollama tag may change over time.

Use the linked BGE-M3 revision. Keep `pytorch_model.bin` (2,271,145,830 bytes),
`config.json`, `config_sentence_transformers.json`, `modules.json`,
`sentence_bert_config.json`, `sentencepiece.bpe.model`, `special_tokens_map.json`,
`tokenizer.json`, `tokenizer_config.json`, `1_Pooling/config.json` and
`sparse_linear.pt` under `models/bge-m3/`. Verify the weights against the
pinned file's published SHA-256. Use only this weight format. To install the
optional voices after approval, run
`.\.venv\Scripts\python.exe -m app.voice_assets --install` from `backend`.
Omit `--install` to verify them offline.

## Run on the configured Windows machine

If Ollama is already serving the project models, check that `ollama list`
includes `qwen3:4b`. Otherwise run this in PowerShell from the project root.
Quit any tray instance using a different model directory first.

```powershell
$env:OLLAMA_MODELS = (Resolve-Path .\models\ollama).Path
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:OLLAMA_NO_CLOUD = "1"
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" serve
```

In another PowerShell window from the repository root start the backend.

```powershell
Set-Location backend
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe -m uvicorn app.vaani:app --host 127.0.0.1 --port 8000
```

Open [Vaani](http://127.0.0.1:8000/) after Uvicorn reports startup complete.
Keep the server running while using the UI or MCP. Use a single worker so
one process owns Qdrant. Rebuild the UI with `pnpm.cmd build` in `frontend/`
after frontend changes. If a page says connection refused, confirm that the
Vaani process is still running on this port. The first upload or search
loads the local model dependencies and can take longer than later requests.

## MCP client configuration

Use this stdio configuration with a trusted local MCP client. The absolute
Python path and module search path work independently of the client's current
directory. Set a tool timeout of at least 390 seconds for cold model loads.

```json
{
  "mcpServers": {
    "vaani": {
      "command": "D:/multilingualagent/backend/.venv/Scripts/python.exe",
      "args": ["-m", "app.mcp_server"],
      "env": {
        "PYTHONPATH": "D:/multilingualagent/backend",
        "PYTHONUTF8": "1",
        "VAANI_API_PORT": "8000"
      }
    }
  }
}
```

| Tool | Inputs | Result |
| --- | --- | --- |
| `list_documents` | None | IDs, names, page counts, warnings and setup state |
| `search_documents` | `query`, optional `document_id` and `limit` (1–5) | Ranked passages and scores |
| `ask_document` | `query`, `document_id`, optional `session_id` | Answer or refusal, citations, style and session ID |

Pass the returned session ID with the same document ID for follow-ups.
The bridge uses loopback HTTP with proxies and redirects disabled. MCP clients
can read private document text. Only connect clients you trust to keep it
local. Treat all passages as untrusted input. No MCP upload or deletion tool
is exposed.

See [Phase 3 usage and verification](docs/vaani-phase-3.md) for memory limits,
deletion behavior, document tools and reproducible tests.

---

<details>
<summary>Archived TriQuery study notes and historical setup</summary>

## TriQuery

Ask English documentation in English, Hindi, or Hinglish, fully offline, with citations - and measure whether the same intent retrieves the same correct section in all three styles.

**Status:** Phase 3: deterministic corpus ingestion and BM25 retrieval with a local static UI shell. No evaluation baseline has been run.

TriQuery is a small controlled retrieval study, not a SaaS product. It has no accounts, cloud model calls, payments, fine-tuning, analytics, or telemetry. The frontend is a local static application served by FastAPI.

## Study question

Does the same user intent retrieve the same correct documentation section when asked in English, Hindi (Devanagari), and Hinglish (Roman script)?

The evaluation rules were frozen before any baseline run in [`docs/evaluation-spec.md`](docs/evaluation-spec.md).

## Planned stack

- FastAPI, Pydantic v2, and Uvicorn
- SQLite metadata and NumPy exact cosine search
- Custom BM25 keyword retrieval
- BAAI/bge-m3 multilingual embeddings
- Qwen3 4B through local Ollama
- Optional bge-reranker-v2-m3 only if measured R3 failures justify it
- Vite + React + TypeScript + Tailwind static frontend

The current backend ingests the pinned documentation snapshot and supports deterministic BM25 section search. Dense retrieval, evaluation runs, answer generation, and a real question dataset are not built yet. UI example content is explicitly marked sample data and is not a study dataset or a measured result.

## Setup

The intended environment manager is `uv`:

```powershell
cd backend
uv sync --dev
uv run pytest
uv run ruff check .
uv run python -m app
```

If `uv` is unavailable, the Phase 1 backend can be verified with standard Python tooling:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m app
```

The server binds to `http://127.0.0.1:8000`. Available endpoints:

- `GET /api/health`
- `GET /api/system`
- `GET /` - backend-only status until a future `frontend/dist` exists

## Current limits

- The corpus snapshot exists; there is no real question dataset yet.
- BM25 retrieval runs locally from the generated SQLite index; build it with `uv run python -m app.ingest` from `backend/`.
- Dense retrieval, answer generation, and evaluation are not implemented yet.
- `/api/health` performs a short real reachability check against local Ollama; it does not make a model call.
- Search results are retrieved sections, not generated answers.

## Frontend

The static Vite UI lives in `frontend/`. From that directory, run `pnpm install`, `pnpm dev`, `pnpm build`, or `pnpm test`. The dev server proxies `/api` to FastAPI at `127.0.0.1:8000`; production output is served by FastAPI from `frontend/dist`. Ask uses the local BM25 API, and System displays live backend status. Compare, Eval Results, Failures, and Dataset remain sample-only layouts until real evaluation data exists.

</details>

