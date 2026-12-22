# Vaani architecture

Vaani runs as a desktop web app with a single FastAPI worker. The browser and
MCP clients share one library and one conversation store. See the
[README](README.md) for setup and [runtime network audit](docs/vaani-network-audit.md)
for the calls and processes covered by the offline checks.

## Runtime

```text
React browser UI                 Trusted MCP client
       │                                │ stdio
       │ same-origin HTTP               ▼
       │                         app.mcp_server
       │                                │ loopback HTTP
       └────────────────┬───────────────┘
                        ▼
              app.vaani:app on 127.0.0.1:8000
              ├─ Library → PyMuPDF, BGE-M3, local Qdrant, BM25
              ├─ Ask → LangGraph → typed document tools
              │                  → Ollama on 127.0.0.1:11434
              ├─ Chats → SQLite
              └─ Voice → PyAV, faster-whisper, Piper
```

[FastAPI](backend/app/vaani.py) serves `frontend/dist` when present at startup.
The [stdio bridge](backend/app/mcp_server.py) exposes `list_documents`,
`search_documents` and `ask_document`. Only FastAPI opens the library.
The earlier TriQuery study has a separate entry point and
[architecture record](docs/ARCHITECTURE.md).

## From upload to page citation

1. [Ingestion](backend/app/library.py) accepts files up to 50 MiB. PyMuPDF
   extracts PDF text page by page. A UTF-8 TXT or Markdown file counts as
   one page. Empty PDF pages keep their position.
2. [Screening](backend/app/guardrails.py) flags possible personal information
   and excludes pages with suspected prompt instructions from retrieval.
   The original text stays intact for citation offsets.
3. Each eligible page yields chunks of up to 800 characters, advancing 700
   characters at a time. Page numbers start at 1. The chunk ID encodes
   `document_id:page:start`. Character offsets are zero-based with an exclusive
   end, so `page_text[start:end]` reconstructs the cited passage.
4. BGE-M3 embeds up to eight chunks per CPU batch. Each document has its
   own local Qdrant collection. Vaani writes up to 32 normalized vectors
   at a time, each with 1,024 dimensions. A staged directory becomes
   visible when indexing completes.
5. For a question, Vaani builds BM25 over eligible chunks in the selected
   scope and searches the corresponding vector stores. [Reciprocal rank
   fusion](backend/app/dense.py) uses the top 50 from each ranking.
   [Vaani](backend/app/library.py) sets the rank constant to 1. Each
   appearance contributes `1 / (1 + rank)` with ranks starting at 1.
   This gives strong semantic matches more weight when the source and
   question share few words. The separate TriQuery default remains 60.
   Up to five top-ranked chunks enter grading. Multiple chunks can come
   from the same page.

## How Ask decides to answer

The [LangGraph workflow](backend/app/harness.py) routes the question by
script, language cues, intent and session scope. A follow-up can use recent
history to recover the topic. It still needs fresh document evidence.

| Step | Behavior |
| --- | --- |
| Retrieve | The [tool registry](backend/app/document_tools.py) validates inputs and outputs for search, page lookup, summaries and comparisons. |
| Grade | Search requires a chunk or a qualifying sentence from a close match to reach the cosine cutoff (default 0.50). A summary samples up to five chunks across the document. A comparison needs evidence from both files. |
| Generate | [Qwen3 4B](backend/app/local_llm.py) receives keyed excerpts and returns up to three claims per draft, each with a source key. For Hinglish requests with Devanagari evidence, the schema restricts the draft to Roman text, digits and punctuation. Comparisons draft each side separately. |
| Verify | Vaani filters sentences by the claim's quantities, including AM and PM. When multiple candidates include Devanagari, Qwen selects a sentence ID that maps to an original excerpt. Otherwise it selects the literal quote. Both paths require factual support, relevance and matching negation. The graph allows one extra draft by default. |
| Respond | A Hinglish draft that copies English prose from its evidence can use the same bounded retry. Vaani localizes unit words in accepted claims and keeps the original citations. Insufficient evidence or exhausted retries produce a refusal without sources. Model outages and timeouts surface as service errors. |
| Save | [SQLite](backend/app/memory.py) records the submitted question, answer or refusal, style, citation coordinates and document dependencies. A revision check protects concurrent turns. |

If no search hit passes, the grade step can [score individual sentences](docs/vaani-phase-2.md#retrieval-and-verification)
from a single clear leader. The draft uses the best qualifying sentence.
Verification still uses the original budgeted passage. If a draft echoes
a quantity question, the existing retry can ask Qwen to fill in the
unknown amount. The verifier checks the answer against the original question.

The grade step can also retry weak results with a rewritten query. This is off by
default and capped at two retries. The [configuration table](docs/vaani-phase-2.md#diagnostics-and-configuration)
lists the thresholds and timeouts. **Developer mode** shows whole-chunk
eligibility and any separate sentence check. To see which chunks fit the evidence budget, read
`evidence_ids` on the grade span in the API response trace. The trace
excludes questions, passages and answers. Saved chats restore citations
from stored pages and omit traces.

## Voice and local storage

[Voice input](frontend/src/useVoice.ts) sends a short recording to the
[local speech service](backend/app/voice.py). PyAV decodes 16 kHz mono
samples and faster-whisper Base produces an editable draft. Pressing **Ask**
submits the reviewed text through the same pipeline. **Listen** plays a Piper
WAV using Pratham for Hindi and Lessac for English and Hinglish. Both speech
engines use the CPU and share a lock. Ollama handles Qwen's CPU/GPU placement.

| Local path | Contents and lifetime |
| --- | --- |
| `models/` | Model assets installed separately from the application. |
| `data/vaani/<document_id>/` | Original upload, extracted pages, metadata and local vectors until document deletion. |
| `data/vaani/memory.sqlite3` | Sessions, turns, rolling summaries, comparison pairs and dependencies. Clearing a chat removes that chat. Deleting a document removes entire dependent chats. |
| Browser tab | Current session ID in session storage, draft and run details in memory. Audio is transient and does not enter the library. |

See [design decisions](DECISIONS.md), [known limitations](KNOWN_LIMITATIONS.md)
and the [synthetic evaluation method](docs/vaani-evaluation.md). Synthetic
questions approximate some usage patterns and cannot replace testing with people.
