# TriQuery Dataset Authoring Guide

## Start here · Phase 5

Shivam keeps the [private master sheet](../data/collection/master.csv) locally.
Open as comma-separated UTF-8 with text columns and save as CSV UTF-8 so Hindi,
punctuation and code survive. On a fresh checkout, create `data/collection/`
and copy [the blank template](../data/collection-template.csv) to
`data/collection/master.csv` once. Never replace a filled sheet with the template.
The private folder and final JSONL are ignored by Git. Keep a private backup.

1. **Plan each intent.** Fill `brief` with a short description of a distinct
   developer need and its constraints. Cover Auth, Database, Storage and Edge
   Functions. Keep the task distinct across splits, including paraphrases.
   Keep I01–I23 for dev and I24–I35 for hidden test. Use the split totals below.
   Avoid using the already exercised password-reset demo as a hidden item.
2. **Check the evidence.** Read the snapshot as described below. Enter
   `true` or `false` in `answerable`. Separate multiple complete section IDs
   with `|`. Leave the cell blank for unanswerable items. In `review_notes`,
   record the supporting passage or the areas and terms checked for absence.
   If unsure, leave the row pending. A failed search alone cannot establish absence.
3. **Collect independently.** Write your own variants and invite 2–3 friends.
   Rotate Hindi and Hinglish assignments. Send each person the
   [contributor card](contributor-card.md) plus only their ID, brief and requested
   style. Keep other phrasings, labels and split private. A phone reply is enough.
   Paste each message verbatim into `en`, `hi` or `hinglish`, with the author's
   nickname in the matching `_by` column. Keep the original ID and split.
4. **Review together.** Have a reviewer compare the actor, action, constraints
   and requested outcome across the three variants. Check scripts and re-read
   the evidence for all three. Ask the writer to clarify any drift. Preserve
   natural spelling. Enter the reviewer's nickname in `reviewed_by` last.
   These review fields stay in the sheet. Only the query fields are exported.
5. **Separate hidden material.** Keep hidden replies with the collector. Once
   reviewed, close the hidden rows and exclude them from demos, debugging and
   tuning. Filtering a spreadsheet does not hide its contents from recipients.
   Share only selected dev rows with anyone working on fixes.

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

Copy the first column exactly from [sections.txt](../data/index/sections.txt).
The second column gives the heading path. To read the source, take the guide
path between `supabase/` and `#` and append `.mdx` under the guides directory.
Repeated headings may have numeric suffixes. Exclude the unfinished
`auth/_flow-template` scaffold. Partials support guides and have no separate gold IDs.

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

## Check progress and export

From the repository root in PowerShell, run the progress check as often as needed.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m app.collect
```

Missing fields or wrong counts cause a nonzero exit while collecting. On
completion this writes a private `data/collection/review.jsonl` and runs the
existing validator. Each row produces three query IDs using the intent ID
and style joined by a hyphen. All three share the split and gold list.
The tool checks section membership, not whether the passage answers the question.

After human review, still in `backend/`, export once. The command refuses to
overwrite an existing dataset.

```powershell
.\.venv\Scripts\python.exe -m app.collect --export
.\.venv\Scripts\python.exe -m app.dataset validate ..\data\questions.jsonl
Get-FileHash ..\data\questions.jsonl -Algorithm SHA256
```

Expect 69 dev and 36 hidden records, 35 intents, no errors and no count warnings.
Record the date and hash with the private backup. Log any corrections with
ID, old and new values, reason and reviewer. Never remove a failed query.
Stop at validation. The hidden test runs once after fixes are chosen, with
no tuning afterwards.

### Standalone validator

From `backend/` with the project environment active:

```powershell
python -m app.dataset validate ..\data\questions.jsonl
```

Structural violations return a non-zero exit code with line-specific messages. Dataset-size mismatches are warnings until authoring is complete. The example template is deliberately rejected as real data.

