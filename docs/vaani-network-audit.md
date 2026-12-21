# Vaani runtime network audit

**21 December 2026 · Windows · production frontend and local FastAPI service**

Vaani needs no external service after setup. The browser, MCP bridge and
Ollama do exchange data over **loopback**. Keep FastAPI and Ollama bound to
`127.0.0.1`, disable Ollama cloud features with `OLLAMA_NO_CLOUD=1` before
launching it, and use only trusted clients. The local API has no login.

## Runtime request inventory

The default browser origin is `http://127.0.0.1:8000`. The table lists the
application's outbound requests and the additional inbound API routes that
a local client may call. Document text and audio are sensitive even on
loopback.

| Caller and destination | Method and path | Data or purpose |
| --- | --- | --- |
| Browser → Vaani | `GET /`, `GET /assets/*` | Production HTML, JS, CSS and bundled fonts. The favicon is inline. |
| Browser → Vaani | `GET /api/documents`, `POST /api/documents`, `DELETE /api/documents/{id}` | Library status, uploaded bytes, deletion. |
| Browser → Vaani | `POST /api/ask` | Question and optional document and session IDs. Returns answer, sources or refusal and local trace. |
| Browser → Vaani | `GET /api/sessions`, `GET /api/sessions/{id}`, `DELETE /api/sessions/{id}` | Chat list, history and deletion. |
| Browser → Vaani | `GET /api/voice`, `POST /api/voice/transcribe`, `POST /api/voice/speak` | Availability, microphone clip and language, or text and style for WAV playback. |
| MCP bridge → Vaani | `GET /api/documents`, `POST /api/tools/search_documents`, `POST /api/ask` | Three tools over stdio. The bridge forwards arguments locally and returns results to the invoking client. |
| Other local clients → Vaani | `POST /api/tools/fetch_page`, `POST /api/tools/summarize_document`, `POST /api/tools/compare_documents` | Page lookup, summary and comparison. These routes are available directly through FastAPI. |
| Other local clients → Vaani | `GET /openapi.json` | FastAPI schema. Interactive Swagger and ReDoc pages are disabled. |
| Vaani → local Ollama | `GET http://127.0.0.1:11434/api/tags` | Check the installed Qwen model on library listing or synthetic generation setup. |
| Vaani → local Ollama | `POST http://127.0.0.1:11434/api/chat` | Qwen generation, verification, follow-up resolution, optional query rewriting and synthetic question generation. Can include supplied text, bounded evidence or recent conversation. |

The [synthetic regression runner](../backend/app/vaani_eval.py) uses FastAPI's
in-process test client and an isolated temporary library. It calls the same
local model service. No separate evaluation endpoint or hosted judge is used.

## Controls at each boundary

- The [FastAPI homepage](../backend/app/vaani.py) sets a Content Security
  Policy. Connections, scripts, CSS and fonts are restricted to the serving
  origin. Audio uses a blob URL. Both the [chat](../frontend/src/main.tsx)
  and [voice](../frontend/src/useVoice.ts) fetch helpers reject redirects.
  The developer trace viewer renders the response already in memory.
- The [model client](../backend/app/local_llm.py) and
  [MCP bridge](../backend/app/mcp_server.py) ignore HTTP proxy environment
  variables and do not follow redirects. MCP accepts only a numeric port
  override via `VAANI_API_PORT`. The host stays `127.0.0.1`.
- The [graph](../backend/app/harness.py) runs under
  `tracing_context(enabled=False)`. Diagnostics stay local. The tests
  exercise the graph with `LANGSMITH_TRACING=true` and assert tracing
  remains disabled inside a model call.
- [Retrieval](../backend/app/library.py) reads a local BGE-M3 directory with
  `local_files_only=True`, rejects UNC paths and missing config or weights,
  and uses `QdrantClient(path=...)` on disk. BM25, PyMuPDF and SQLite run
  locally. Vaani sets `HF_HUB_OFFLINE=1` and `HF_HUB_DISABLE_TELEMETRY=1`
  before lazy model imports.
- [Speech](../backend/app/voice.py) opens pinned files, uses local-only
  faster-whisper, disables ONNX Runtime telemetry before speech model load,
  and restricts the audio decoder to in-memory inputs and specific container
  formats. No browser speech recognition or online synthesis API is used.

## Reproduce the check

Use the configured environment and installed frontend dependencies. From
the project root in PowerShell, run the following commands.

```powershell
Set-Location frontend
pnpm.cmd build
Set-Location ../backend
$env:PYTHONUTF8 = "1"
$env:HF_HUB_OFFLINE = "1"
$env:HF_HUB_DISABLE_TELEMETRY = "1"
$env:VAANI_MCP_REAL = "1"
.\.venv\Scripts\python.exe -m audit_network
```

The real MCP run requires local BGE-M3 and Ollama serving `qwen3:4b`. Omit
`VAANI_MCP_REAL` to run with fixtures only. The real test uses the project's
public Phase 1 guide and a temporary library.

The [audit runner](../backend/audit_network.py) installs a process-wide
CPython audit hook before importing pytest and the app. It counts socket
connections, addressed datagrams and name lookups. It allows numeric
`127.0.0.1` and `::1` and rejects other targets. A blocked event fails
the command even if a caller catches the exception. The log retains counts
and loopback addresses only. This hook runs for the audit and synthetic
evaluation commands. It is not a system firewall. A second guard counts
HTTPX sync and async transport requests and rejects non-loopback hosts
before sending. This covers Windows async connections that may bypass
the Python socket event. It records only counts for known Ollama paths
and a combined count for other loopback requests.

The [network tests](../backend/tests/test_network.py) use a separate hook
instance and simulated events to check rejection without contacting public
addresses. An HTTP fixture returns redirects and doubles as a proxy trap.
The fixture received only the expected four direct requests. The production
page test checks the policy, loads asset references from FastAPI, checks CSS
font paths on disk and scans built HTML, JS, CSS and SVG. It found only W3C
namespace strings and React's error decoder URL. Tailwind's project URL
occurs in a CSS comment. None is an external asset request.

### Observed standalone run

The command passed **64 tests** in 202.45 seconds with two opt-in speech
tests skipped. The real MCP client listed a one-page upload, searched
it and asked two questions in the same session. Both answers returned
50 MiB and cited page 1. The test restored both turns and deleted the
temporary document. Alongside this test, fixture tests exercised the Python
clients and the browser asset policy.

```json
{
  "blocked": 0,
  "events": {
    "socket.connect": 58,
    "socket.getaddrinfo": 4,
    "socket.gethostbyaddr": 3
  },
  "loopback_hosts": {"127.0.0.1": 65},
  "httpx": {"/api/chat": 5, "/api/tags": 1, "other_loopback": 9}
}
```

These counts include test infrastructure such as Windows event-loop socket
pairs. A lookup callback for a numeric loopback address does not imply an
Internet DNS packet. Counts vary with the platform and test selection.
The two layers can observe the same operation. Do not add their totals.

The earlier [27-question synthetic run](../evals/synthetic/measured.json)
recorded two socket connects and one address lookup, all for `127.0.0.1`,
with zero blocked events. This run preceded the HTTPX guard. Those three
callbacks cannot establish a request count. The published synthetic scores
come from that original run. Synthetic questions cannot replace real users.

### Observed browser session

Headless Chrome loaded the production build from an isolated Vaani instance,
uploaded a sample PDF, asked a typed Hindi question, opened its page 2
citation and played a 3.81-second Piper reply. The browser reported **11
HTTP responses**, all from `127.0.0.1`.

| Response path | Count |
| --- | ---: |
| `/` | 1 |
| `/assets/index-P9O1ICbq.css`, `/assets/index-CnlkdY16.js` | 2 |
| Local Inter and Noto Sans Devanagari font files | 2 |
| `/api/documents` for initial list, upload and refresh | 3 |
| `/api/ask`, `/api/voice`, `/api/voice/speak` | 3 |

The capture used a fresh Chrome profile, disabled background networking and
proxies, mapped names to resolution failure except `127.0.0.1` and blocked
HTTPS and WebSocket URLs on the page. Chrome's `Network.responseReceived`
events cover observed responses. They cannot rule out failed or blocked
requests. A separate Python guard for connections and address lookups
observed only `127.0.0.1`. The capture script and raw browser data remain
local. To repeat the user flow, open the browser's Network panel before
loading Vaani, upload a sample PDF, ask, open a source and press **Listen**.
Filter by host and check failed requests as well as responses.

## Setup and limits of the evidence

Dependency installation, the Ollama installer, the Qwen pull, the pinned
BGE-M3 files and [voice setup](vaani-phase-4.md) may need external access.
The explicit [speech installer](../backend/app/voice_assets.py) uses curl
against Hugging Face over HTTPS and can follow HTTPS storage redirects.
Checking existing files without `--install` is local. There is no automatic
model pull on startup, upload, question, playback or missing-model errors.

The audit covers the Vaani entry point `app.vaani:app` and production build.
It excludes the Vite development server, legacy TriQuery entry points, package
managers and installers. CPython callbacks cannot see every native call,
Windows async transport, child process or browser extension. The check is
not a packet capture of the operating system, Ollama or the MCP host.
Run the library and model directories on local storage. Network-mounted
drives, cloud-synced folders and remote MCP clients can move data outside
the device independently of Vaani.
