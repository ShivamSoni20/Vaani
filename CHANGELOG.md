# Vaani changelog

Local development milestones, newest first. See the [README](README.md) for
current setup and measured synthetic results.

## Local release candidate

- Recheck short Hindi passages for Roman Hindi questions. Keep the surrounding
  passage when a focused sentence omits a count. Preserve written counts and
  reject unsupported compass directions and timetable answers to agent questions.
- Retry copied English prose in Hinglish. Keep the selected source sentence
  available to the verifier on cross-script retries.
- Add a Windows launcher and a local ZIP builder with bundled UI notices.
  See the [release guide](docs/vaani-release.md).

## Phase 5 · Evaluation and runtime audit · Unreleased

- Recovered two synthetic false refusals. Vaani checks individual sentences
  when a clear leader narrowly misses the evidence cutoff. A draft that
  echoes a quantity question can use the existing retry to supply the value.
  Developer mode shows the sentence score separately from chunk eligibility.
- Adjusted Vaani's rank fusion for cross-language search. Improved Hinglish
  routing, script handling and selection of Devanagari evidence. Both
  synthetic sets now serve as regressions, with the original held-out
  scores retained for comparison.
- Localized numeric unit words in verified Hindi and Hinglish answers.
  Recorded the [synthetic language regression and separate held-out
  evaluation](docs/vaani-evaluation.md) with failures by intent.
- Fixed false refusals when a nearby sentence distracted the verifier from
  a deadline. Generation preserves AM and PM. Verification now requires
  separate judgments for factual support and relevance to the question.
- Added a [synthetic question generator](backend/app/synthetic.py) and
  [evaluation workflow](docs/vaani-evaluation.md) for English, Hindi and
  Hinglish. Reference pages and sections come from the sample documents.
  Synthetic examples cannot replace testing with people.
- Documented [runtime network calls](docs/vaani-network-audit.md),
  [architecture](ARCHITECTURE.md), [design decisions](DECISIONS.md) and
  [known limitations](KNOWN_LIMITATIONS.md).

## Phase 4 · Voice · 21 December 2026

- Added editable browser recordings, local faster-whisper transcription
  and Piper playback with stop and replay.
- Verified the speech files and exercised the browser with synthesized
  speech. Added Hindi script context and a repetition limit. [Hindi input
  still needs review](docs/vaani-phase-4.md).

## Phase 3 · Memory and tools · 20–21 December 2026

- Added SQLite chat history, scoped follow-ups, restored source passages and
  deletion of dependent conversations.
- Added typed search, page lookup, summary and comparison tools. Exposed list,
  search and ask through the [local MCP bridge](docs/vaani-phase-3.md).

## Phase 2 · Guardrails and diagnostics · 19 December 2026

- Added page screening and sensitive-data warnings, a bounded LangGraph
  workflow, per-claim verification and developer-mode retrieval traces.
  See the [workflow settings](docs/vaani-phase-2.md#diagnostics-and-configuration).

## Phase 1 · Document questions · 18–19 December 2026

- Added PDF, TXT and Markdown uploads, page-aware chunks, local BGE-M3
  vectors in Qdrant, BM25 search and rank fusion.
- Connected the React library and chat to FastAPI and local Qwen3 4B for
  cited answers and refusals.
