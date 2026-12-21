# Vaani design decisions

These choices explain the [current architecture](ARCHITECTURE.md). The
[known limitations](KNOWN_LIMITATIONS.md) describe what users should check.

## Keep the library under one local process

The FastAPI worker owns Qdrant directories, SQLite sessions and the cached
embedding model. The browser and stdio MCP bridge both use that worker.
A process-local lock keeps search, ingestion and deletion from interfering
with the same files. Running multiple workers would bypass that coordination.

Each upload gets an independent document ID and vector directory. Deletion
can remove the full index for one document. Searches over the whole library
pay the cost of opening several stores and rebuilding BM25 for the selected
scope. This suits a small personal library.

## Keep citations tied to extracted text

A chunk stays on one page and carries offsets into the original extraction.
The screening pass normalizes a separate copy so matching suspicious text
cannot shift those offsets. A suspicious page is excluded as a unit, which
can also discard useful information. Saved citations store coordinates and
read the passage back when the user reopens the chat.

## Bound inference on a 16 GB RAM, 4 GB VRAM machine

BGE-M3, faster-whisper Base in int8 mode, and Piper run on the CPU. Ollama
manages Qwen3 4B and any GPU offload. Speech operations run one at a time.
The app loads model weights locally on demand, so first use can be slow.

The Qwen request sets a 4,096-token context and a 350-token output limit.
The serialized evidence object has a separate **2,600-byte UTF-8 cap**.
This conservative bound avoids another tokenizer dependency. It can shorten
or omit passages and leaves less room for text that takes more bytes per
character. The grade trace records which chunks fit.

## Prefer a refusal when support is missing

Hybrid retrieval combines exact terms and semantic matches by rank because
BM25 and cosine scores have different scales. A separate cosine threshold
controls which hits can support an answer. An experimental rewrite can
retry weak retrieval. It defaults to off. There is no reranker in this path.

Vaani uses a rank constant of 1 for reciprocal rank fusion. With the
previous constant of 60, weak matches to common words in the query's
language could displace the first semantic match in another language.
The smaller constant gives more influence to either list's top ranks.
This also makes errors near the top of a list more influential. We keep
the independent cosine cutoff and check both retrieval and refusals
on the [synthetic regressions](docs/vaani-evaluation.md).

Generation returns claims with source keys. A second pass judges each
claim against a specific excerpt. Code also checks numbers and negation.
The same model performs both passes, which saves memory but allows correlated
errors. One extra draft is the default limit before refusing.

## Separate conversation context from evidence

A chat keeps its document scope. For reference resolution, Vaani supplies
extracts of the last two turns plus an extractive summary capped at 440
characters. This history is limited to 1,600 UTF-8 bytes in total. Citations
must come from the current retrieval. Deleting a document removes dependent
chats in full because later turns and summaries can retain earlier facts.

## Keep voice review explicit

A transcript is a draft. Users can correct it before it changes chat history
or drives retrieval. [Hindi speech tests](docs/vaani-phase-4.md) showed why
the extra step matters. Transcription errors can change the subject enough
to cause a refusal.

## Measure changes before enabling them

Use the [synthetic evaluation](docs/vaani-evaluation.md) before a release.
Compare retrieval changes on the same examples and settings. A retrieval
upgrade needs better recall without a drop in refusal accuracy. A single
configuration's results alone cannot establish that improvement. Synthetic
questions do not replace testing with people. The [README](README.md)
reports measured results and the [network audit](docs/vaani-network-audit.md)
records the scope of offline verification.
