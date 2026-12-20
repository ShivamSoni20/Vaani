# Phase 3 · Local chats and document tools

Start Vaani using the [README](../README.md). The browser and any trusted
MCP clients share the same local library and FastAPI worker. The graph uses
the tool registry to retrieve evidence for the existing grade, generation
and verification steps.

## Use a saved chat

1. Choose a document or **All documents** and ask a question.
2. Ask a follow-up in the same tab. Reference resolution uses a limited set
   of English, Hindi and Hinglish cues and can misunderstand indirect wording.
   Restate the topic if needed.
3. Reload the page or choose **Saved chats** to reopen a chat. Only the
   session ID is placed in browser session storage. Traces last for the
   current page and are omitted when restoring turns.
4. **New chat** starts a separate conversation. **Clear chat** removes the
   selected conversation. Deleting a document removes the file, its local
   index and entire dependent chats, including mixed-document chats.

The database is `data/vaani/memory.sqlite3` under the ignored library directory.
It contains plaintext questions, answers, timestamps, document associations
and citation coordinates. Restored source text comes from the local pages.
SQLite foreign keys cascade on deletion and secure_delete is enabled. This
does not guarantee erasure from disk snapshots or backups. Use a trusted
local OS account. The service has no login and other local clients can
read the library and chats.

## Context and citations

The two most recent turns are available as short extracts. Each older turn
contributes a compact topic and first answer excerpt to a rolling summary,
newest first, capped at 440 characters. The input history for reference
resolution is bounded to 1,600 UTF-8 bytes. The full chat remains available
on disk until cleared. This extractive summary can lose details.

For a detected follow-up, local Qwen resolves the topic into a standalone
question. Retrieval searches again under the session scope. History is never
added as source evidence. The original question is saved, and the language
of the current question controls answer style. Verification still requires
a valid retrieved passage. Relevance-based experimental query rewriting
remains a separate setting described in [Phase 2](vaani-phase-2.md).

## Loopback API

| Request | Behavior |
| --- | --- |
| `POST /api/ask` | Send `query` and optionally `document_id` and `session_id`. Keep the returned session ID for follow-ups. |
| `GET /api/sessions` | List chat metadata, newest first. |
| `GET /api/sessions/{id}` | Restore questions, replies and cited sources. |
| `DELETE /api/sessions/{id}` | Erase a chat without deleting documents. |
| `POST /api/tools/search_documents` | Send `query`, optional `document_id` and optional `limit` between 1 and 5. Results are ranked candidates before answer grading. |
| `POST /api/tools/fetch_page` | Send `document_id` and a one-based `page`. Screened pages are unavailable. |
| `POST /api/tools/summarize_document` | Send `document_id` for a short cited summary. The chat also recognizes summary requests with a selected document. |
| `POST /api/tools/compare_documents` | Send one factual `query` and two distinct `document_ids` for separately verified answers side by side. Both documents must supply evidence. |

A summary samples up to five passages across usable pages. The model sees
a bounded sample, so a summary can omit material. No similarity score is
invented for these samples. Comparisons use separate source keys per file
and refuse if either side lacks support. Reopening a saved comparison preserves
the original two document IDs and the order of the files. Follow-up questions
in that chat run against the same pair.

Supplying a different document ID to a scoped chat returns HTTP 409.
Concurrent turns based on the same saved revision cannot overwrite each
other. Refresh before retrying a conflict. A missing or deleted chat
returns HTTP 404.

## Verification

From `backend` on a configured machine with local BGE-M3 and Ollama running,
use PowerShell to run all checks including real local inference.

```powershell
$env:PYTHONUTF8 = "1"
$env:HF_HUB_OFFLINE = "1"
$env:HF_HUB_DISABLE_TELEMETRY = "1"
$env:VAANI_REAL = "1"
$env:VAANI_MCP_REAL = "1"
.\.venv\Scripts\python.exe -m pytest -s -v --tb=short
.\.venv\Scripts\ruff.exe check .
```

The live MCP test starts an isolated loopback API with a temporary library
and a separate MCP stdio process. The SDK client discovers tools, lists and
searches the uploaded guide, asks a question and follows up in the same
session. It checks SQLite history and document deletion. The tests do not
require stopping your running app. Unset both real-test flags for the
fixture-only suite. Smoke tests are separate from the Phase 5 evaluation.
