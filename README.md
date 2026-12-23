# Vaani

[![Vaani checks](https://github.com/ShivamSoni20/Vaani/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ShivamSoni20/Vaani/actions/workflows/ci.yml?query=branch%3Amain)

Talk to your documents. In your language. On your device.

**Ongoing project · local beta · not shipped.** Hindi voice input is experimental.
Review transcripts before asking.

![Library with the fictional Paper Comet Club handbook](docs/assets/library.png)

| Check a citation | Ask for a missing fact |
|---|---|
| ![Open source passage for the borrowing limit](docs/assets/citation.png) | ![Refusal for the missing phone number](docs/assets/refusal.png) |

## What it does

- Upload selectable-text PDFs, Markdown or TXT files.
- Ask in English, Hindi or Hinglish and open the passage behind an answer.
- Continue a saved conversation or start a fresh chat.
- Review a microphone transcript and listen to replies with optional local speech models.
- Try the [fictional sample and six questions](examples/README.md), including a refusal.

## Synthetic results

| Synthetic questions | Citations | Required facts | Refusals | Language |
|---|---:|---:|---:|---:|
| [First garden/college holdout](evals/synthetic/held-out-results.json) | 17/27 | Unrecorded | 9/9 | 33/36 |
| [Four development regressions](BENCHMARKS.md) | 99/99 | 97/99 | 36/36 | 134/135 |

All four sets influenced development. Unseen-document performance is unproven.
See [benchmarks and sources](BENCHMARKS.md) and the [evaluation history](docs/vaani-evaluation.md).

## How it works

React talks to FastAPI on loopback. PyMuPDF extracts pages. Vaani combines
BM25 and CPU BGE-M3 search using local Qdrant and reciprocal rank fusion.
LangGraph coordinates local Qwen3 4B through Ollama to draft and check
claims. SQLite stores conversations. After setup, runtime works offline.

[Architecture](ARCHITECTURE.md) · [Decisions](DECISIONS.md) ·
[Known limitations](KNOWN_LIMITATIONS.md) · [Changelog](CHANGELOG.md) ·
[Third-party notices](THIRD_PARTY_NOTICES.md)

## One-time setup on Windows

Run [Setup-Vaani.ps1](Setup-Vaani.ps1) in a dedicated PowerShell window
from the checkout root with `.\Setup-Vaani.ps1`. By default it checks
tools, local Ollama and model assets without downloading anything. It also
recognizes Python and uv inside the backend environment. The commands below
assume uv is on PATH.

After installing the tools manually, use `.\Setup-Vaani.ps1 -Download`
only if you want prompts for missing assets. Review each source and size
before typing YES. Run the local Ollama server with the model directory
shown below before pulling Qwen. The tag can change and the script checks
the digest after pulling. Install the Ollama executable manually if needed.
The optional speech installer lists individual pinned files during setup.
Clean-machine installation remains unproven.

Setup is manual. The installer and two core models total about 6.87 GB, or 7.15 GB with voice, before package downloads.

The configured laptop uses 16 GB RAM and a 4 GB RTX 2050. Use Python 3.12
or 3.13, uv, Node.js and pnpm. Skip setup when the model files and build
are already present. Review download sizes before installing on a new
machine. Package downloads and local indexes take additional space.

| Item | Bytes observed on this machine | Destination |
| --- | ---: | --- |
| Ollama v0.40.24 installer | 2,080,988,552 | `models/installers/OllamaSetup.exe` |
| Qwen3 4B, Ollama tag `qwen3:4b` | 2,497,293,931 | `models/ollama/` |
| Pinned BGE-M3 files | 2,293,319,317 | `models/bge-m3/` |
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

Use the [pinned BGE-M3 revision](docs/vaani-release.md#set-up-a-separate-copy). Keep `pytorch_model.bin` (2,271,145,830 bytes),
`config.json`, `config_sentence_transformers.json`, `modules.json`,
`sentence_bert_config.json`, `sentencepiece.bpe.model`, `special_tokens_map.json`,
`tokenizer.json`, `tokenizer_config.json`, `1_Pooling/config.json` and
`sparse_linear.pt` under `models/bge-m3/`. Verify the weights against the
pinned file's published SHA-256. Use only this weight format. To install the
optional voices after approval, run
`.\.venv\Scripts\python.exe -m app.voice_assets --install` from `backend`.
Omit `--install` to verify them offline.

## Run on the configured Windows machine

With Ollama running, open a dedicated PowerShell window in the project root.
Run `.\Start-Vaani.ps1 -CheckOnly` for the local startup checks, then
`.\Start-Vaani.ps1` to serve the UI and API. See the
[release guide](docs/vaani-release.md) for the ZIP contents and rollback.
For a local package, build the UI and run
`.\backend\.venv\Scripts\python.exe backend\package_vaani.py` from a clean
checkout. The ZIP and checksum go under `results/`. The package excludes
models, documents, conversations, evaluations and the Python environment.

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

Open `http://127.0.0.1:8000/` after Uvicorn reports startup complete.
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
      "command": "<absolute-path-to-checkout>/backend/.venv/Scripts/python.exe",
      "args": ["-m", "app.mcp_server"],
      "env": {
        "PYTHONPATH": "<absolute-path-to-checkout>/backend",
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

## Limitations

Review the source before relying on answers. The model can accept an
incorrect claim. Scanned images need OCR elsewhere. Local files and chats
are unencrypted and the API has no login. Use a trusted computer.
See [known limitations](KNOWN_LIMITATIONS.md).

## Licence

[Third-party notices](THIRD_PARTY_NOTICES.md) · licence for Vaani's own code: to be added

[Archived TriQuery study and historical setup](docs/triquery-archive.md)
