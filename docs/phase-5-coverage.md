# Phase 5 · Topic coverage for Shivam

Use this alongside the [collection guide](dataset-guide.md) and private master CSV.
These are planning slots. Only the totals and splits come from the
[frozen spec](evaluation-spec.md). The area balance and topics are suggestions.
Review each brief before assigning answerability or gold IDs.

| Guide | Dev answerable | Dev unanswerable | Hidden answerable | Hidden unanswerable | Intents |
|---|---:|---:|---:|---:|---:|
| Auth | 5 | 1 | 3 | 0 | 9 |
| Database | 5 | 1 | 3 | 1 | 10 |
| Storage | 5 | 1 | 2 | 0 | 8 |
| Edge Functions | 5 | 0 | 2 | 1 | 8 |
| Total | 20 | 3 | 10 | 2 | 35 |

## Topic rotation

Read each row left to right. Start with I01–I04 for one topic per area.
These candidate areas appear in the pinned guide catalogue. A topic alone
doesn't establish whether a specific request has an answer.

| Split | Auth | Database | Storage | Edge Functions |
|---|---|---|---|---|
| Dev | I01 passwordless email | I02 table design | I03 bucket creation | I04 local development |
| Dev | I05 session lifecycle | I06 row-level security | I07 object ownership | I08 secrets |
| Dev | I09 MFA | I10 connection pooling | I11 resumable uploads | I12 CORS |
| Dev | I13 sign-in redirects | I14 indexes | I15 downloads | I16 deployment |
| Dev | I17 Auth error codes | I18 joins | I19 CDN caching | I20 logging |
| Hidden | I24 anonymous users | I25 triggers | I26 image transformations | I27 scheduled functions |
| Hidden | I28 identity linking | I29 JSON data | I30 object versioning | I31 runtime limits |
| Hidden | I32 audit logs | I33 views | — | — |

## Reserve five slots for requests outside the snapshot

- Dev — I21 Auth, I22 Database, I23 Storage.
- Hidden — I34 Database, I35 Edge Functions.

Review plausible needs in those areas after drafting. Check synonyms,
related guides across all four areas and included partials. Record what you
checked in review_notes. If the docs answer the request, find a different
candidate for the slot. If evidence is ambiguous, leave it pending.
For confirmed unanswerable requests leave the gold cell empty.

Use the [solo authoring card](contributor-card.md) and [remaining briefs](phase-5-briefs-remaining.md). Keep this planning sheet closed while writing.
