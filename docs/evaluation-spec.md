# Frozen Evaluation Specification

> Frozen on 15 December 2026, before any baseline run. Changes require a dated amendment note.

This document transcribes the evaluation rules from sections 5 and 6 of the PRD. It is the authority for dataset construction, scoring, failure classification, and fix decisions.

## Dataset

### Documents

Use one fixed snapshot of a public documentation set. Record its source, commit, and date, and give every section a stable ID. The candidate is Supabase documentation; its licence must still be checked.

### Questions

- 30 answerable intents, each written in English, Hindi (Devanagari), and Hinglish (Roman script): 90 answerable queries.
- 5 unanswerable intents, each written in the same three styles: 15 unanswerable queries.
- Total: 35 intents and 105 queries.
- Write questions the way real people type, including spelling mistakes and mixed words, and ask friends to help.

### Split

- Development: 20 answerable intents and 3 unanswerable intents.
- Hidden test: 10 answerable intents and 2 unanswerable intents.
- All three style variants of an intent must remain in the same split.

Record these fields for every query: `query_id`, `intent_id`, `style`, `text`, `split`, `gold_section_ids` (empty for unanswerable queries), and `written_by`.

## What counts as correct

- **Retrieval hit:** At least one gold section is in the top 5. More than one gold section is allowed if each fully answers the question.
- **Partial match:** A related section that does not answer the question is a miss.
- **Correct answer:** Every claim is supported by the cited section, the question is answered, and the reply uses the user's style.
- **Correct refusal:** An unanswerable question gets a clear "not in the docs" reply with no invented facts.

## Metrics

| Metric | Definition |
|---|---|
| Recall@1 | Share of answerable queries with a gold section ranked first. |
| Recall@5 | Share of answerable queries with a gold section in the top 5. This is the main score. |
| MRR | Average of `1 / rank` of the first gold section; 0 if no gold section is in the top 5. |
| Answer pass rate | Correct answers divided by answerable queries. |
| Refusal pass rate | Correct refusals divided by unanswerable queries. |

Report every score separately for each style, with raw counts such as `16/20`.

## When a language gap is a problem

- A **parity failure** is an intent where English hits in the top 5 but Hindi or Hinglish misses.
- A style gap is a real problem when that style has 3 or more parity failures out of 20 development intents (15%).
- With 0 to 2 parity failures, do not headline the language gap. Study the most common other failure instead.
- If English itself misses 5 or more of 20, fix chunking or the gold labels before comparing languages.

## Problem codes

| Code | Problem | How to recognise it | Fix to try |
|---|---|---|---|
| D1 | Bad label or missing content | The gold section is wrong or the docs lack the answer. | Correct the data and log the change. |
| C1 | Chunking | The answer is split across chunks or lost its heading. | Change chunking. |
| R1 | Exact term missed | An error code, command, or product name is not matched. | BM25 keyword search. |
| R2 | Language miss | English hits and Hindi or Hinglish misses. | Translate or normalise the query. |
| R3 | Low ranking | Gold is in the top 20 but not the top 5. | Reranker. |
| R4 | Methods disagree | Keyword and dense search solve different queries. | Combine results. |
| G1 | Unsupported claim | The answer says something the section does not. | Tighten prompt or change model. |
| G2 | Wrong language | The reply does not match the user's style. | Tighten prompt or change model. |
| G3 | Should have refused | An unanswerable question gets an answer. | Add a refusal check. |
| G4 | Wrong refusal | An answerable question is refused despite a hit. | Adjust the refusal check. |
| O1 | Offline failure | Anything needs the network. | Cache or bundle it. |
| P1 | Too slow or too large | A resource limit is broken. | Use a smaller model or fewer candidates. |

## Counting order

1. Each failed query gets one primary code: the earliest stage that failed. Check in this order: data, chunking, retrieval, generation. Apply O1 and P1 to the run, not to a query.
2. If several retrieval codes fit, use R1, then R2, then R3. R4 is judged from the comparison of methods, not per query.
3. Count failures by code and by style. Also count how many distinct intents are affected.
4. Never delete a failed query. If a label was wrong, record the change and rerun every method.

## When to keep a fix

Keep a fix only if it:

1. recovers at least 2 failed development queries;
2. causes no new English misses; and
3. stays within the limits in PRD section 9.

Record the fix as rejected otherwise.

## Hidden test set

Run the hidden test once, after all fixes are chosen. Report the result even if it is worse. Do not tune afterwards; any later change requires new test questions.

