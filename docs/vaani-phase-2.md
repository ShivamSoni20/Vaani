# Vaani Phase 2

The FastAPI entry point is `app.vaani:app`. Use a single worker. From the repository
root on this Windows installation, start the local model service if the Ollama app
isn't already serving the project model directory.

```powershell
$env:OLLAMA_MODELS = (Resolve-Path .\models\ollama).Path
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:OLLAMA_NO_CLOUD = "1"
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" serve
```

If the tray app starts with a different model directory after reboot, quit it
before using the command above. Check that `ollama list` includes `qwen3:4b`.
In a second PowerShell window, from the repository root, run the following.

```powershell
Set-Location frontend
pnpm.cmd build
Set-Location ..\backend
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe -m uvicorn app.vaani:app --host 127.0.0.1 --port 8000
```

Open [Vaani](http://127.0.0.1:8000). Add a document, ask a question and
select a citation to read its source. Turn on developer mode to inspect each
run. The browser keeps this history in memory until refresh or deletion.
LangGraph builds the current turn in request state without a persistent
checkpointer. Conversation recall and SQLite storage belong to Phase 3.

## Retrieval and verification

The router detects the question style and labels question or summary intent.
Both use the same document search. The grade step filters the five fused
hits by dense cosine. A missing dense score fails this check. Eligible passages
are packed in order into a conservative 2,600-byte evidence budget inside the
4,096-token model context. The final passage can be shortened or omitted.

For document questions only, if no chunk passes, the best dense hit must
be within 0.05 of the cutoff to get a sentence check. If there is a second
dense hit among the five, the leader must also beat it by at least 0.05.
Vaani scores up to seven complete sentence candidates from that passage
with the same local encoder. Short page headings can be left out for
scoring. A sentence must meet the configured cutoff on its own. Only
the best passing sentence goes to drafting. Verification retains the
budgeted passage and the citation keeps its original offsets. This check
does not reorder hits or run a second search.

With experimental rewriting enabled, weak hits can lead to a new local search
in the same document scope. An empty index or repeated query stops retries.
Generation and verification always use the original question. The PRD requires
measured recall improvement without worse refusal accuracy before shipping
rewriting by default. No such evaluation has been run.

Qwen proposes up to three claims with one evidence key each. For every claim
a second model call selects a verbatim excerpt from that source and assesses
support. The server checks the source key, excerpt, numeric values,
common storage units, percentages and explicit negation. If any check fails,
Vaani regenerates once and then refuses if still unsupported. For a draft
that repeats a question with one quantity prompt, the retry includes the
question and a statement with a blank. It must produce a single claim
with a numeric value. The same source and relevance checks still apply.
A model outage or timeout produces an error instead of an evidence refusal.

This uses the same small model for generation and assessment. It can miss
contradictions and refuse valid paraphrases. The numeric and negation checks
are heuristics. Upload screening excludes whole suspicious pages, including
the entire file for single-page text. It can miss attacks or exclude benign
examples. The PII warning detects some common identifiers and contact details.
It does not redact stored documents. The 50 MiB file limit still applies.

## Diagnostics and configuration

Each ask response contains a JSON trace. It records a run ID, style and
intent, outcome, rewrite and regeneration counts, elapsed milliseconds,
per-node spans, retrieved chunk IDs, score components and verification outcome.
A null rerank score means no reranker ran. Eligibility refers to the whole
chunk. The grade span records the best sentence score in `sentence_dense`
when checked and lists accepted chunk IDs in `evidence_ids`. Traces
omit prompts, document names, passages and answers. Source text is separately
returned for citation viewing. The graph disables hosted LangSmith tracing.

Set these environment variables before starting the backend.

| Setting | Default | Meaning |
| --- | ---: | --- |
| VAANI_MIN_COSINE | 0.50 | Provisional minimum for a chunk or focused sentence |
| VAANI_MAX_REWRITES | 0 | Experimental retries, 0 to 2 |
| VAANI_MAX_REGENERATIONS | 1 | Extra drafts after verification failure, 0 or 1 |
| VAANI_RETRIEVE_SECONDS | 180 | Per retrieval, including cold BGE loading |
| VAANI_MODEL_SECONDS | 240 | Per model node, including all checks within one verification |
| VAANI_RUN_SECONDS | 360 | Overall graph deadline |

A timeout returns HTTP 504. An already running local embedding worker can
finish after that deadline. Its directory lock stays held until it exits.

## Local smoke test

From `backend`, with both models present, run the following.

```powershell
$env:VAANI_REAL = "1"
$env:PYTHONUTF8 = "1"
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe -m pytest -s -v tests/test_vaani_local.py
```

The tests upload the project's Phase 1 Markdown guide to an isolated library
and render it as a temporary two-page PDF for a separate Hindi page check.
They check answers and unsupported questions in three styles, exact citation
offsets and deletion. They restrict Python socket.connect calls to loopback and
check async HTTP requests against the local Ollama endpoint. This does not
monitor the separate Ollama process or establish device-wide network isolation.
These checks do not establish language accuracy on other documents.
