# TriQuery Dataset Authoring Guide

This guide is for Shivam and friends who will write the study questions. Phase 2 contains tooling and placeholders only: do not turn `data/questions.template.jsonl` into study data, and do not invent gold labels before reading the pinned corpus.

The frozen rules remain in [`evaluation-spec.md`](evaluation-spec.md). If this guide and the frozen specification ever disagree, stop and resolve the discrepancy before writing data.

## Target dataset

Create 35 user intents, each expressed in all three styles:

- 30 answerable intents, producing 90 queries.
- 5 unanswerable intents, producing 15 queries.
- English (`en`), Hindi in Devanagari (`hi`), and Roman-script Hinglish (`hinglish`) for every intent.

The final dataset therefore contains 105 JSONL records. One line is one query style, not one intent.

## Split before writing variants

Assign an intent to one split before writing its three variants. Never split the styles of one intent across development and test.

| Split | Answerable intents | Unanswerable intents |
|---|---:|---:|
| Development (`dev`) | 20 | 3 |
| Hidden test (`test`) | 10 | 2 |

Keep hidden-test wording out of tuning discussions. The hidden test is run once only after fixes are chosen, as specified by the frozen evaluation rules.

## How to write natural variants

Write how a developer would genuinely ask, not a literal word-for-word translation.

- **English:** Natural developer English. Short forms, missing punctuation, or a realistic typo are welcome when authentic.
- **Hindi:** Use Devanagari for the sentence. Keep technical product names, commands, and error codes in the form a developer would actually use.
- **Hinglish:** Use Roman script and natural code-switching. Do not mechanically transliterate the Hindi sentence.
- Across all styles, preserve the same intent and answer requirements.
- Include realistic spelling variation and mixed words, but do not deliberately make every query noisy.
- Ask different people to contribute so the dataset does not represent one person's phrasing habits.
- Record the contributor in `written_by`; use a stable name or agreed pseudonym.

Do not copy the placeholder wording from the template into the real dataset.

## Answerability is explicit

Every record has an `answerable` boolean. Do not infer answerability from the intent name.

- `answerable: true` requires at least one `gold_section_ids` entry.
- `answerable: false` requires `gold_section_ids: []`.

All three records for an intent must use the same `answerable` value and split.

## Choosing gold sections

1. Read the pinned files under `data/corpus/supabase-docs/apps/docs/content/guides/`.
2. Find the smallest heading-delimited section that fully answers the intent.
3. A related section that does not answer the question is not gold.
4. More than one section is allowed only when each section independently and fully answers the question.
5. If no copied guide section answers the intent, mark it unanswerable and leave the gold list empty.
6. Do not use knowledge from the live website or another commit when assigning gold.

Gold section IDs use:

```text
supabase/<guide-path-without-.mdx>#<heading-slug>
```

Example format only:

```text
supabase/auth/passwords#reset-password
```

The path is relative to `apps/docs/content/guides/`. Convert the heading to a lowercase hyphenated slug by removing punctuation and replacing spaces with hyphens. The later ingestion phase must use the same deterministic rule. Partials support guide rendering but are not independently labelled as guide sections.

## JSONL record fields

| Field | Meaning |
|---|---|
| `query_id` | Unique ID for this style variant. |
| `intent_id` | Shared by the three style variants. |
| `style` | Exactly `en`, `hi`, or `hinglish`. |
| `text` | The natural query text. |
| `split` | Exactly `dev` or `test`; identical for an intent. |
| `answerable` | Explicit boolean shared by all styles of an intent. |
| `gold_section_ids` | Non-empty for answerable records; empty for unanswerable records. |
| `written_by` | Contributor name or stable pseudonym. |

The machine-readable contract is [`data/questions.schema.json`](../data/questions.schema.json).

## Validate before review

From `backend/` with the project environment active:

```powershell
python -m app.dataset validate ..\data\questions.jsonl
```

Structural violations return a non-zero exit code with line-specific messages. Dataset-size mismatches are warnings until authoring is complete. The example template is deliberately rejected as real data.

