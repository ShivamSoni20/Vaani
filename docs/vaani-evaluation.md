# Vaani synthetic evaluation

These two small synthetic evaluations cover **typed** questions. Neither
measures speech recognition, conversation memory or performance on private
documents. Both use fictional source material and AI-authored questions.

| Synthetic set | Documents | Answerable + unsupported per language | Role |
| --- | --- | --- | --- |
| [Regression](../evals/synthetic/questions.json) | English library and travel PDFs | 6 + 3, 27 queries total | Used to develop the fixes. |
| [Held-out](../evals/synthetic/held-out/questions.json) | English garden rules and Hindi college notice | 9 + 3, 36 queries total | Unseen by Vaani until the first evaluation after the freeze. |

## Synthetic regression set · 27 questions

The [synthetic source](../evals/synthetic/pages.json) describes two fictional
English documents, one about a library and one about employee travel. Each
becomes a five-page PDF in memory. Each page contains one headed section
and fits in a single chunk. Only the heading and body enter the PDF, along
with the label “SYNTHETIC SAMPLE”. Question topics stay out of the index.

The [generator](../backend/app/synthetic.py) asks local Qwen3 4B for three
ways to ask about each fact. Gold comes from the source document, one-based
page position and section heading. The model cannot assign the reference
page. The loader checks the normalized source hash, order, gold mapping,
case count, script, distinct wording and presence of all three languages.
It cannot certify fluency or semantic equivalence.

| Synthetic case | Topic | Reference |
| --- | --- | --- |
| S01 | Printed book limit | Library p. 1, Book loans |
| S02 | Reservation duration | Library p. 3, Study room bookings |
| S03 | Deadline to return a laptop | Library p. 5, Laptop returns |
| S04 | Deadline for expense claims | Travel p. 2, Expense claims |
| S05 | Airport taxi ceiling | Travel p. 3, Taxi reimbursement |
| S06 | Hotel cancellation notice | Travel p. 5, Hotel reservations |
| S07 | Price of a replacement card | Absent. Library p. 4 only describes how to get one. |
| S08 | Hotel reimbursement per night | Absent. Travel p. 5 covers cancellation and p. 3 covers taxi fares. |
| S09 | Earth–Moon distance | Absent from both documents. |

The first generator attempt failed the Hinglish script check. A Roman-script
constraint and a formatting example were added before generation completed.
The [original Qwen drafts](../evals/synthetic/qwen-draft.json) and
[reviewed synthetic set](../evals/synthetic/questions.json) are both retained.
An AI review edited seven Hindi and seven Hinglish questions before scoring.
For example, the draft confused a laptop with another object and one
Hinglish question was entirely English. No English questions or reference
pages changed. The same model family wrote the initial questions, generated
answers and judged claims. This can create correlated errors.

## Running the synthetic evaluation

Start local Ollama with `qwen3:4b` and install BGE-M3 as in the
[README](../README.md). From the project root in PowerShell, use the
configured environment. The web server can be stopped during this check.

```powershell
Set-Location backend
$env:PYTHONUTF8 = "1"
$env:HF_HUB_OFFLINE = "1"
$env:HF_HUB_DISABLE_TELEMETRY = "1"
$stamp = Get-Date -Format yyyyMMdd-HHmmss
.\.venv\Scripts\python.exe -m app.vaani_eval "..\results\synthetic-$stamp.json"
```

The [runner](../backend/app/vaani_eval.py) creates a temporary library,
uploads the selected PDFs through FastAPI, then calls `POST /api/ask`
once per question through an in-process client. Each request starts a
fresh all-document chat.
The first language rotates by intent. It uses the production default
configuration, rejects limit overrides and runs the [network
audit](vaani-network-audit.md). A failed HTTP request aborts the run rather
than counting as a refusal. The output path must be new.

The default selects the regression questions. For the frozen garden and
college inputs, add `--held-out` and use a new output path. Only the first
evaluation counts as held-out. Later runs on those inputs are regressions.
The runner checks the frozen fingerprints and rejects a question override
with this option. Synthetic uploads get sequential IDs in document order
to make equal-score ties reproducible. Production uploads still use random
IDs. Only the evaluator reads the reference pages.

The console prints the synthetic replies for review. The results keep
source fingerprints, settings, counts, top-five page keys, citation keys,
timings and score flags. They omit document and answer text, raw model
traces and session IDs. They cannot reconstruct every model judgment later.

For a **new synthetic draft**, run the following separately. Keep the
reviewed set unchanged for like-for-like comparisons.

```powershell
.\.venv\Scripts\python.exe -m app.synthetic "..\results\synthetic-draft-$stamp.json"
```

Check each triplet for equivalent meaning and natural script, check the
reference pages and confirm every negative is absent across the entire
collection before scoring. Use `--questions <reviewed-path>` on the runner
for a separately reviewed version. Neither command overwrites an existing
file. Package and model downloads are separate setup steps.

## Scoring rules

| Metric | Rule per language |
| --- | --- |
| Recall@5 | Among answerable cases, count the correct document and page in the five fused chunks before grading. A later refusal does not erase a retrieval hit. |
| MRR | Average the reciprocal of the first correct one-based rank over answerable cases. For a top-five miss, request a deeper ranking outside timing and require an identical top five. Ten chunks fit inside depth 50. Missing gold contributes zero. |
| Citation accuracy | Over all answerable cases, require an answer and at least one citation. Every citation must match the gold document and page, a retrieved ID and the exact extracted text at its offsets. A refusal, empty citation list or wrong extra page fails. The score measures reference location and integrity. It cannot establish whether every claim is true. |
| Refusal accuracy | Over three unanswerable cases, require the refusal flag, no sources, the expected style and its exact refusal text. |
| Language adherence | Evaluate visible text across all replies, then separately across non-refusals. The [frozen protocol](../evals/synthetic/held-out/README.md) specifies script, Roman Hindi markers and numeric unit checks. This proxy can miss unnatural phrasing and reject correct short phrases. |
| Latency | Time from submitting the in-process Ask request to obtaining the response. Includes retrieval, graph work, model calls if needed, verification and session writes. Mean and median include all requests, including refusals. Excludes indexing, browser, speech and extra rank checks. |

## Synthetic regression history · 21 December 2026

The [original run](../evals/synthetic/measured.json) retrieved the correct
page first in all 18 answerable cases. Only 15 produced a correct citation.
Replaying the failures with the original prompts revealed two problems.

- **S03, laptop return deadline.** On library page 5 the verifier chose
  the sentence about bringing the charger. It rejected the deadline in the
  preceding sentence in all three languages. The Hindi draft also lost PM.
  Vaani now marks clock times in the generation prompt and checks AM or PM
  together with the time. Before asking the model to choose a quote, it
  excludes sentences missing any claimed quantity. Original page text and
  citation offsets stay unchanged.
- **S08, nightly hotel limit.** The only passage that cleared the similarity
  cutoff for the Hinglish question described taxi reimbursement. The model
  accepted a fact about a ride as an answer about a hotel night. The verifier
  now makes separate decisions about support and relevance. Both must pass.

The [first rerun](../evals/synthetic/first-pass.json) recovered all three
S03 citations and correctly refused S08. But S07 in Hinglish implied that
a replacement library card carries a charge. The page only describes how
to get one. This left refusal accuracy at 8/9. The revised verifier asks
whether **both** the claim and its quote give the requested value, with
the right subject, property and units.

For an additional local model check, run the following from `backend` with
the same offline environment. The test presents the same taxi sentence
for a taxi question and a hotel question. It also checks the deadline and
the library card procedure.

```powershell
$env:VAANI_REAL = "1"
.\.venv\Scripts\python.exe -m pytest tests/test_vaani_local.py -k verifier
```

### Verifier rerun · 21 December 2026

The [final run](../evals/synthetic/verified.json) used the same question and
page hashes, Qwen3 4B, BGE-M3 revision, limits and scoring code. All 27
top-five page lists matched the original run. The intermediate run differed
only at rank five for S03 English. Each run retrieved the correct page
first for all 18 answerable questions, so Recall@5 was 18/18 and MRR was
1.000 throughout. The network guard saw only loopback traffic.

| Synthetic set | Correct citations | Correct refusals | Mean Ask time | Median Ask time |
| --- | ---: | ---: | ---: | ---: |
| English | 5/6 → 6/6 | 3/3 → 3/3 | 8.85 → 10.09 s | 7.24 → 8.69 s |
| Hindi | 5/6 → 6/6 | 3/3 → 3/3 | 12.66 → 12.02 s | 13.97 → 11.05 s |
| Hinglish | 5/6 → 6/6 | 2/3 → 3/3 | 7.58 → 8.25 s | 7.44 → 8.50 s |
| All 27 | 15/18 → 18/18 | 8/9 → 9/9 | 9.70 → 10.12 s | 8.48 → 8.99 s |

Only four scored outcomes changed. S03 gave **5 PM** with library page 5
in all three languages. S08 Hinglish refused without a citation. Timing
varies across runs and this comparison cannot isolate the cause.

These are regression cases used to develop the fix. They also reveal
language issues outside the scoring rules. The original S02 Hinglish
reply was in English. In the final run S04 Hindi returned only “14 days”
and S06 Hinglish only “48 hours”. Both passed the citation check.

### Synthetic language regression · 22 December 2026

[Answer rendering](../backend/app/answer_units.py) now localizes common
numeric unit phrases after verification. It preserves the digits, the
original citation text and the source offsets. It has a finite vocabulary
and does not translate entire sentences. S04 Hindi displayed **14 दिन**
and S06 Hinglish displayed **48 ghante**.

The [27 new rows](../evals/synthetic/language-regression.json) matched
the previous 27 ordered top-five lists and scored outcomes. In every
language, Recall@5 and citations were 6/6 (100%), MRR was 1.000 and
correct refusals were 3/3 (100%). The new language check passed 9/9
replies per language, including all 6/6 non-refusals. Earlier runs
did not score language automatically.

| Synthetic regression | Mean Ask time, prior → new | Median Ask time, prior → new |
| --- | ---: | ---: |
| English, 9 queries | 10.09 → 20.88 s | 8.69 → 9.12 s |
| Hindi, 9 queries | 12.02 → 10.11 s | 11.05 → 10.24 s |
| Hinglish, 9 queries | 8.25 → 8.78 s | 8.50 → 8.34 s |
| All 27 | 10.12 → 13.26 s | 8.99 → 8.88 s |

The first English request took 103.65 seconds, up from 7.65 seconds.
Both means include the first request. This comparison cannot isolate
the cost of rendering from model loading or machine load.

## Synthetic held-out set · 36 questions · 22 December 2026

Commit `b020648` froze the [source pages](../evals/synthetic/held-out/pages.json),
[questions](../evals/synthetic/held-out/questions.json) and
[protocol](../evals/synthetic/held-out/README.md) before the first run.
Codex authored the fictional materials independently of the local answering
model. Each document has five single-section pages. The Hindi PDF has a
visually shaped layer and a selectable Unicode layer generated from the
same text. Extraction reproduced every heading and body after whitespace
normalization. Only the two new documents entered this temporary library.

| Synthetic intents | Document | Coverage |
| --- | --- | --- |
| H01–H04 | English garden rules | Hose time, compost bin, seed allowance, plot reassignment |
| H05–H09 | Hindi college notice | Registration, singers, poster venue, dance time, prize ceremony |
| H10–H12 | Absent from both | Plot rent, maximum singers, cash prize amount |

### First held-out results

**Citation accuracy fell from 18/18 on the regression set to 17/27
(63.0%) here.** All ten citation failures were refusals on answerable
questions. Vaani correctly refused all nine questions whose answers were
absent. The [36 synthetic results](../evals/synthetic/held-out-results.json)
retain ranks, evidence page keys, verifier outcomes and timing.

| Language | Recall@5 | MRR | Correct citations | Correct refusals | Language, all replies | Language, answers only | Mean / median Ask time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 5/9 (55.6%) | 0.571 | 5/9 (55.6%) | 3/3 (100%) | 12/12 (100%) | 5/5 (100%) | 6.68 / 1.79 s |
| Hindi | 7/9 (77.8%) | 0.637 | 5/9 (55.6%) | 3/3 (100%) | 12/12 (100%) | 5/5 (100%) | 14.24 / 16.74 s |
| Hinglish | 9/9 (100%) | 0.944 | 7/9 (77.8%) | 3/3 (100%) | 9/12 (75.0%) | 4/7 (57.1%) | 12.40 / 12.17 s |
| All | 21/27 (77.8%) | 0.718 | 17/27 (63.0%) | 9/9 (100%) | 33/36 (91.7%) | 14/17 (82.4%) | 11.10 / 10.87 s |

The raw ranks below include ranks beyond five, which contribute to MRR.
Seven English replies were refusals. Quick exits before generation help
explain the low English median.

| Synthetic gold rank | H01 | H02 | H03 | H04 | H05 | H06 | H07 | H08 | H09 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 1 | 1 | 1 | 1 | 7 | 6 | 2 | 6 | 6 |
| Hindi | 6 | 5 | 5 | 6 | 1 | 1 | 1 | 1 | 1 |
| Hinglish | 1 | 1 | 1 | 1 | 2 | 1 | 1 | 1 | 1 |

### Failure review

| Cases | Observed failure and cause |
| --- | --- |
| H01 and H04 Hindi | The English garden page ranked sixth for both queries. Neither query had eligible evidence in the top five. |
| H05, H06, H08 and H09 English | The Hindi college pages ranked seventh, sixth, sixth and sixth respectively. No top-five passage reached generation. |
| H02 Hindi | The garden page ranked fifth, but no candidate passed the 0.50 cosine cutoff. Verification never ran. |
| H04 Hinglish | Garden page 5 ranked first and reached generation. The final verification outcome was `off_topic`. |
| H09 Hindi and Hinglish | College page 5 ranked first and reached generation in both cases. Verification ended with `unsupported`. The redacted traces cannot distinguish a bad draft from a verifier mistake. |
| H05 Hinglish | None of the router's recognized Roman Hindi tokens matched. Vaani routed to English and returned an English answer with “6 days”. The renderer followed that route. |
| H07 and H08 Hinglish | Both routed correctly and cited the right pages, but the model answered in Devanagari. Unit rendering does not change the script of a whole sentence. |

The six retrieval misses all crossed the question and source languages.
That pattern alone cannot establish why the scoring models ranked the
pages lower. The three language failures passed citation checks.

One initial invocation stopped at Ollama preflight before any upload or
query. After two successful loopback availability checks, the identical
command completed once. The runtime audit recorded only loopback hosts.
No tuning, prompt, threshold or scoring changes followed the held-out
observations. The set is now available for regression testing.
