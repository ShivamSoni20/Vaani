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
2. **Write in three passes.** Follow the [authoring card](contributor-card.md).
   Shivam writes all styles. This departs from the frozen spec's request for
   friend contributions. The dataset reflects one person's vocabulary and
   spelling habits. Report that limitation with results. Rotation cannot
   establish how other people would phrase these needs.
   Use only the neutral situation while writing. Hide prior versions, evidence
   and labels. Never translate the English version. Do not run search while writing.
   Set en_by, hi_by and hinglish_by to `Shivam` so every written_by is Shivam.
3. **Check the evidence after drafting.** Read the snapshot as described below. Enter
   `true` or `false` in `answerable`. Separate multiple complete section IDs
   with `|`. Leave the cell blank for unanswerable items. In `review_notes`,
   record the supporting passage or the areas and terms checked for absence.
   If unsure, leave the row pending. A failed search alone cannot establish absence.
4. **Self-review later.** Compare actor, action, constraints and outcome across
   the three variants. Recheck scripts and evidence. If meaning drifted, draft
   again from the brief. Preserve natural spelling. Enter `Shivam` in reviewed_by
   after checking and mark self-review in review_notes.
5. **Separate hidden material.** Keep hidden drafts private. Once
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
- Rotate the first style by intent, as shown on the authoring card.
- Use `Shivam` for every required `written_by`.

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
| `written_by` | Required author name, `Shivam`. |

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

