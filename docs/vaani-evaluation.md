# Vaani synthetic evaluation

These four development sets use **typed synthetic questions**. Three use
fictional documents, and one uses a real Hindi textbook chapter. They do
not measure speech recognition, conversation memory or performance on a
private library. The first runs and subsequent regressions are recorded separately.

| Synthetic set | Documents | Answerable + unsupported per language | Role |
| --- | --- | --- | --- |
| [Regression](../evals/synthetic/questions.json) | English library and travel PDFs | 6 + 3, 27 queries total | Used to develop the fixes. |
| [Originally held out](../evals/synthetic/held-out/questions.json) | English garden rules and Hindi college notice | 9 + 3, 36 queries total | Unseen at the first evaluation. Used for the subsequent cross-language fixes. |
| [Hindi chapter](../evals/fhml101/questions.json) | Real Hindi textbook PDF | 9 + 3, 36 queries total | Used for layout and author verification fixes. |
| [Observatory](../evals/synthetic/observatory/questions.json) | Fictional bilingual visitor guide | 9 + 3, 36 queries total | Frozen before its first run. Now used for development. |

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
The first evaluation ended without tuning. Subsequent work below used
those observations, so both sets are now regression tests.

## Cross-language regression investigation · 22 December 2026

The first held-out scores remain the estimate on previously unseen
synthetic documents. The following comparisons reuse the same questions,
source PDFs, model, relevance cutoff, refusal rules and scoring code.

### Why the six pages missed the top five

Replaying retrieval with a temporary library showed that BGE-M3 ranked
the correct passage **first in all six cases**. BM25 rewarded common words
in the question's own language. For example, the unrelated English pages
in H08 matched “a”, “for”, “on” and “the”. For H01 the Hindi distractors
matched “पर”, “में” and “से”.

| Synthetic query | Source | Dense rank | Cosine | Original fused rank |
| --- | --- | ---: | ---: | ---: |
| H01 Hindi | Garden p. 1 | 1 | 0.6267 | 6 |
| H04 Hindi | Garden p. 5 | 1 | 0.6382 | 6 |
| H05 English | College p. 1 | 1 | 0.6188 | 7 |
| H06 English | College p. 2 | 1 | 0.6087 | 6 |
| H08 English | College p. 4 | 1 | 0.6874 | 6 |
| H09 English | College p. 5 | 1 | 0.6729 | 6 |

With a rank constant of 60, even two last-place hits in the top 50 earn
more weight than one first-place hit. Vaani now uses 1 for both rankings,
so high ranks carry more weight. The change applies to all Vaani document
searches. The shared TriQuery default stays at 60. The five-result limit,
0.50 cosine check and verification requirements are unchanged.

### Generation and verification

The router now recognizes inflections including “kitne” in H05. For H07
and H08, the router was already correct. The draft copied Devanagari
from the evidence. Vaani now requests Roman Hindi and constrains the
Hinglish draft to Roman text, digits and common symbols when the evidence
includes Devanagari. A draft containing Devanagari triggers the existing
bounded retry. The original passage remains the source for verification.

H09 exposed a separate error after retrieval recovered the page. The
English draft correctly named the closing ceremony, but verification
chose the sentence about certificates. Selecting a numbered sentence
instead recovered the correct passage in either order. The server resolves
the ID back to the exact excerpt and checks support, relevance and negation.

Applying numbered selection to every multi-sentence choice weakened S07
Hinglish. The [first 27-question attempt](../evals/synthetic/cross-language-27.json)
had 8/9 correct refusals because the model implied an unspecified library
card fee. The [first 36-question attempt](../evals/synthetic/cross-language-36.json)
had 9/9. The revised verifier limits numbered selection to multiple candidates
that include Devanagari. English excerpts retain literal quote selection.

The [next 27-question run](../evals/synthetic/multilingual-27.json)
restored all 9/9 refusals but S03 Hinglish copied an English sentence.
Vaani now checks for a verified English sentence copied from evidence
when a Hinglish reply was requested. A match uses the existing retry
budget and the replacement must pass verification again. Short quantities
still go to the unit renderer. This heuristic does not catch every
English paraphrase or prove the fluency of a Roman Hindi sentence.

### Synthetic regression results after the fixes

In the [36-question rerun](../evals/synthetic/multilingual-36.json), all
six prior misses produced correct page citations. H01 and H04 Hindi
rose from sixth to second. H05 English rose from seventh to second.
H06 and H09 English rose from sixth to second and H08 English from
sixth to third. H09 Hindi and Hinglish also recovered their citations.

| Synthetic set of 36 | Recall@5 | MRR | Correct citations | Correct refusals | Language, all replies | Language, answers only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 5/9 → 9/9 | 0.571 → 0.759 | 5/9 → 9/9 | 3/3 → 3/3 | 12/12 → 12/12 | 5/5 → 9/9 |
| Hindi | 7/9 → 9/9 | 0.637 → 0.778 | 5/9 → 8/9 | 3/3 → 3/3 | 12/12 → 12/12 | 5/5 → 8/8 |
| Hinglish | 9/9 → 9/9 | 0.944 → 0.944 | 7/9 → 8/9 | 3/3 → 3/3 | 9/12 → 12/12 | 4/7 → 8/8 |
| All | 21/27 → 27/27 | 0.718 → 0.827 | 17/27 → 25/27 | 9/9 → 9/9 | 33/36 → 36/36 | 14/17 → 25/25 |

H05, H07 and H08 Hinglish returned cited Roman Hindi replies about
registration, the venue and the dance time. The automated check covers
script and a limited vocabulary. It can pass awkward transliterations.
Two answerable questions still received refusals.

- H02 Hindi retrieved the compost page second. Its cosine score of
  0.4927 fell below the unchanged 0.50 evidence cutoff.
- H04 Hinglish retrieved the plot rules first. Verification ended with
  `off_topic` after a retry. The redacted record cannot distinguish an
  irrelevant draft from a mistaken rejection.

The [final library and travel rerun](../evals/synthetic/multilingual-27-final.json)
preserved every scored outcome from the [prior language regression](../evals/synthetic/language-regression.json).
Each language had 6/6 retrieval hits at rank one, 6/6 correct citations,
3/3 correct refusals, 9/9 language passes and 6/6 language passes on
substantive answers. The full top-five lists were identical for 22/27
questions. S03 Hinglish passed after one retry and kept the 5 PM deadline.

Both final runs recorded only loopback traffic. The table compares the
prior and final in-process Ask times in seconds, including refusals.
Model startup and machine load varied, so the timings do not isolate
the effect of the code changes.

| Synthetic questions | Mean before → after | Median before → after |
| --- | ---: | ---: |
| Library and travel, English | 20.88 → 6.66 | 9.12 → 6.61 |
| Library and travel, Hindi | 10.11 → 7.52 | 10.24 → 8.07 |
| Library and travel, Hinglish | 8.78 → 6.71 | 8.34 → 6.15 |
| All 27 | 13.26 → 6.96 | 8.88 → 6.61 |
| Garden and college, English | 6.68 → 7.35 | 1.79 → 6.99 |
| Garden and college, Hindi | 14.24 → 8.90 | 16.74 → 9.83 |
| Garden and college, Hinglish | 12.40 → 6.64 | 12.17 → 6.99 |
| All 36 | 11.10 → 7.63 | 10.87 → 7.36 |

The CLI flag `--held-out` and saved dataset field identify the original
input set. Only [the first run](../evals/synthetic/held-out-results.json)
was held out. The fixes used the failures from both sets.

## Synthetic regression after the two false refusals

The comparison uses the previous [27-question](../evals/synthetic/multilingual-27-final.json)
and [36-question](../evals/synthetic/multilingual-36.json) runs as the starting
point. The new [27-question](../evals/synthetic/evidence-27.json) and
[36-question](../evals/synthetic/evidence-36.json) runs used the same document
and question hashes, BGE-M3 revision, local Qwen3 4B, limits and evaluator.
Both sets informed development. The original held-out result remains 17/27
correct citations.

### Why the two answers changed

- **H02 Hindi** retrieved the garden's compost instructions at rank 2.
  The full chunk scored 0.4927 in a local diagnostic. The sentence about
  vegetable scraps scored 0.5309. Vaani now [checks sentences](vaani-phase-2.md#retrieval-and-verification)
  in a clear leader near the cutoff when no whole chunk qualifies.
  The cutoff remains 0.50. The diagnostic answer identified the green bin.
  The rerun passed verification without a retry and cited garden page 2.
  Ask time rose from 0.74 to 9.45 seconds because the earlier run refused
  before generation.
- **H04 Hinglish** retrieved the plot rules at rank 1. Replaying the
  original question reproduced two drafts that repeated the question
  verbatim. The single retry now asks for the missing quantity in context.
  A local probe produced “lagataar 21 din”. The rerun passed verification
  on the retry and cited garden page 5. Ask time rose from 6.75 to 10.78
  seconds.

In a separate S08 Hinglish probe the retry proposed a taxi allowance as
a nightly hotel limit. The verifier rejected the claim. Filling a blank
does not establish that the value applies to the requested subject.
The saved results retain citation coordinates at page level and verification
outcomes. The example wording above comes from the diagnostic calls.

### Results on the two known synthetic sets

All 63 top-five lists and all gold ranks matched. Only the two citation
outcomes above changed. Both network audits recorded loopback traffic
only. The language check includes refusals. Among substantive answers it
passed 18/18 in both library runs and 25/25 → 27/27 in the garden runs.

| Synthetic set and language | Recall@5 | MRR | Citations before → after | Refusals | Language |
| --- | ---: | ---: | ---: | ---: | ---: |
| Library and travel, each language | 6/6 | 1.000 | 6/6 → 6/6 | 3/3 | 9/9 |
| All 27 | 18/18 | 1.000 | 18/18 → 18/18 | 9/9 | 27/27 |
| Garden and college, English | 9/9 | 0.759 | 9/9 → 9/9 | 3/3 | 12/12 |
| Garden and college, Hindi | 9/9 | 0.778 | 8/9 → 9/9 | 3/3 | 12/12 |
| Garden and college, Hinglish | 9/9 | 0.944 | 8/9 → 9/9 | 3/3 | 12/12 |
| All 36 | 27/27 | 0.827 | 25/27 (92.6%) → 27/27 (100%) | 9/9 | 36/36 |

Mean and median Ask times in seconds include refusals. These single
runs include variation in model startup and machine load.

| Synthetic questions | Mean before → after | Median before → after |
| --- | ---: | ---: |
| Library and travel, English | 6.66 → 6.41 | 6.61 → 5.87 |
| Library and travel, Hindi | 7.52 → 7.21 | 8.07 → 7.38 |
| Library and travel, Hinglish | 6.71 → 6.58 | 6.15 → 5.83 |
| All 27 | 6.96 → 6.73 | 6.61 → 5.90 |
| Garden and college, English | 7.35 → 7.02 | 6.99 → 7.14 |
| Garden and college, Hindi | 8.90 → 9.25 | 9.83 → 9.34 |
| Garden and college, Hinglish | 6.64 → 6.63 | 6.99 → 6.50 |
| All 36 | 7.630 → 7.634 | 7.36 → 7.67 |
# Diagnosis before further Hindi PDF changes

## Hindi PDF false-refusal diagnosis

The frozen development run [final.json](../evals/fhml101/final.json) records page ranks, evidence pages and the final verifier verdict. It omits per-hit scores, draft text and separate verifier explanations. Exact scores and model explanations cannot be recovered from this file. The verdict is the recorded reason, with stage attribution below. All gold pages reached the evidence budget. Page 9 contains a letter puzzle and page 12 has a signed byline.

| Case | Style | Gold | Top five pages in order | Stage / recorded reason |
| --- | --- | --- | --- | --- |
| F02 | English | 2 | 10, 3, 10, 2, 11 | Support verification / unsupported |
| F06 | Hinglish | 8 | 1, 8, 10, 4, 8 | Relevance verification / off_topic |
| F07 | English | 9 | 10, 9, 4, 8, 6 | Support verification / unsupported |
| F07 | Hindi | 9 | 9, 3, 8, 4, 10 | Support verification / unsupported |
| F07 | Hinglish | 9 | 9, 8, 5, 6, 6 | Support verification / unsupported |
| F08 | English | 10 | 10, 11, 3, 10, 12 | Relevance verification / off_topic |
| F09 | Hinglish | 12 | 12, 3, 4, 5, 8 | Support verification / unsupported |
| F09 | English | 12 | 12, 3, 5, 4, 8 | Support verification / unsupported |
| F09 | Hindi | 12 | 12, 3, 11, 5, 10 | Support verification / unsupported |

### Root-cause groups

- F02 English and F06 Hinglish reached verification. The saved verdict alone cannot establish whether the draft or the verifier was wrong.
- F07 in all styles reached verification on the puzzle page. Column layout and the filled example are relevant to diagnosis. The exact rejected drafts were not retained.
- F08 English reached relevance verification on the correct page. The cause needs a fresh instrumented run.
- F09 in all styles reached support verification. The signed byline is present on page 12. The recorded routing is correct. The exact rejected drafts were not retained.

All four Hinglish language-check failures were answered questions. The saved rows do not contain the four answer texts. Their individual failure categories require a replay. All findings are development-regression observations.

### Instrumented replay

[Replay](../evals/fhml101/diagnosis-replay.json) reproduces all nine
refusals. Dense scores below are rounded to three decimals and follow
the fused top-five order. They are new measurements.

| Case | Style | Pages and dense scores | Final verdict |
| --- | --- | --- | --- |
| F02 | English | 10 .418, 3 .478, 10 .468, 2 .466, 11 .443 | unsupported |
| F06 | Hinglish | 1 .382, 8 .380, 10 .375, 4 .354, 8 .350 | off_topic |
| F07 | English | 10 .325, 9 .579, 4 .442, 8 .417, 6 .414 | unsupported |
| F07 | Hindi | 9 .664, 3 .428, 8 .445, 4 .466, 10 .387 | unsupported |
| F07 | Hinglish | 9 .502, 8 .466, 5 .448, 6 .447, 6 .440 | unsupported |
| F08 | English | 10 .470, 11 .344, 3 .336, 10 .328, 12 .288 | off_topic |
| F09 | English | 12 .437, 3 .386, 5 .355, 4 .342, 8 .332 | unsupported |
| F09 | Hindi | 12 .542, 3 .423, 11 .318, 5 .394, 10 .398 | unsupported |
| F09 | Hinglish | 12 .425, 3 .355, 4 .342, 5 .339, 8 .333 | unsupported |

The trace records the final verdict and evidence IDs. It does not retain
model reasoning or distinguish an incorrect draft from an incorrect
judgment. The replay uses a fresh temporary library and may have different
chunk IDs. F09 page 12 contains the poem's signed byline.

### Follow-up diagnosis on the synthetic regression questions

The two diagnosis commits were `b94326c` and `c633337`. Later local probes
inspected draft and verifier outputs without changing the user-facing trace.
These observations explain the reproduced failures. The original run did
not save its drafts.

| Failure group | What the probe or source showed | Change |
| --- | --- | --- |
| F02 English | The draft added a claim about how the lesson was taught. The verifier selected the right stanza but rejected support. | On a cross-script retry, select a literal clause and render the requested fact. Verify the result against the original passage. |
| F06 Hinglish | Both drafts repeated the question. The local echo check returned `off_topic` before the support call. | Render the selected Hindi clause without giving the Roman renderer the question to copy. |
| F08 English | The verifier selected the line about singing the song. The next sentence credits the writer. | Sort multiline evidence by overlap with both question and claim before verification. Preserve the literal source text. |
| F07 all styles | The answer is a filled word beside shuffled letter groups. Ordinary sentence verification rejected the structured value. | Check the requested field and exact answer frame against the solved example. |
| F09 all styles | The second poem has its own title and a signed byline on page 12. All three questions were routed correctly. | Use a title match and a unique signature. Check the Hindi value directly or check the ordered Roman spelling by consonants. Keep the original gold. |

Roman consonant matching alone missed a vowel error in the first
[fact-scored attempt](../evals/fhml101/verified-facts.json). The revised
check also requires the spelling produced from the source letters and
vowel marks for a direct match. That spelling is approximate. Unrecognized
forms go through ordinary verification. No question IDs or gold facts
enter the runtime decision path. For indented verse, the verifier sees
normalized whitespace while the selected ID still points to the literal
passage.

### Hinglish and required facts on synthetic regression questions

The [pre-rendering rerun](../evals/fhml101/completeness-run.json) reproduced
the same four language flags as the 8/12 run. These are the rerun's exact
strings. None used English units, English sentence structure or Devanagari.

| Question | Visible answer | Reason for the flag |
| --- | --- | --- |
| F01 | `aakash` | A single Roman noun |
| F02 | `dya sikhaya` | A Roman Hindi verb phrase outside the marker list |
| F04 | `3` | Only a digit |
| F08 | `bankim chandra chattopadhyay` | Only a name |

The renderer puts short, verified fragments from Hindi sources in a
Roman Hindi sentence. Numeric units are still localized after verification.
The existing evaluator checks script and a limited list of markers. It
cannot establish conversational fluency. A correctly styled refusal also
passes, so report the score on answered questions separately.

[Fact checks](../backend/app/completeness.py) require all reference groups
in the visible answer, independently of page citations. Refused answerable
questions fail. Unsupported questions are excluded. The checks normalize
digits and accept specified spelling variants. F05 needs rhythm and beauty.
F06 needs both the action and the use of the mouth. H07 asks which building,
so an early rule that also required a floor was corrected. Names require
the surname. These are deterministic presence checks. They can miss valid
paraphrases and cannot detect every contradiction, extra claim or wrong
relationship. No model judged this metric.

### Synthetic development attempts

These files record intermediate experiments. The legacy `--held-out`
switch selects the garden/college input files. Since that set was already
used in development, its three new intermediate JSON files have the
dataset label corrected to `garden-college-regression`. Rows and counts
were preserved. The revised runner emits the regression label directly.

| Attempt | Library/travel citations | Garden/college citations | Hindi PDF citations | What changed |
| --- | ---: | ---: | ---: | --- |
| `quality-27`, `quality-36`, `fhml101/quality` | 16/18 | 25/27 | 21/27 | A strict style gate rejected otherwise useful answers. Removed it. |
| `final-27`, `final-36`, `fhml101/completeness-run` | 18/18 | 27/27 | 24/27 | Kept the script and copied-prose checks. Captured the four fragments above. |
| `review-27`, `review-36` | 18/18 | 27/27 | Interrupted | Added the short-fragment renderer. |
| `fhml101/verified-facts` | — | — | 26/27 | F02 English was refused. F09 passed citation checks but the two Roman spellings failed the name check. |

All completed attempts in this table correctly refused 9/9 unsupported
questions per set. Early fact counts used a draft rubric. Only the
subsequent runs below use the final rubric and source spelling checks.

### Hindi PDF synthetic regression after the fixes

[36 measured replies](../evals/fhml101/source-fields.json) use the same
questions, source and retrieval ranks as [the 18/27 run](../evals/fhml101/final.json).
The answers were used during development. The supplied PDF is real and
the questions are synthetic. Counts include every answerable question,
including any that were refused.

| Style | Recall@5 | MRR | Citations before → after | Required facts | Correct refusals | Language all | Language answered |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 9/9 | 0.667 | 5/9 → 9/9 | 9/9 | 3/3 | 11/12 | 8/9 |
| Hindi | 9/9 | 1.000 | 7/9 → 9/9 | 9/9 | 3/3 | 12/12 | 9/9 |
| Hinglish | 9/9 | 0.944 | 6/9 → 9/9 | 9/9 | 3/3 | 12/12 | 9/9 |

All nine previously refused questions now cite their expected pages.
For F09, English and Hinglish both give “Makhanlal Chaturvedi”. The
Hinglish fragment renderer changed F01 to “Iska jawab hai ‘aakash’.”
and F04 to “Iska jawab hai ‘3’.” The answer to F04 in English was
simply `3`, which fails the Latin-letter check. F05 and F06 contain
the required terms but the Hinglish phrasing remains awkward.

Synthetic regression jobs overlapped on the same machine. The JSON
includes observed timings. They cannot isolate the latency cost of a
change. All three sets were used for development.

| Synthetic regression | Citations before → after | Required facts | Refusals before → after | Hinglish before → after |
| --- | ---: | ---: | ---: | ---: |
| [Library/travel](../evals/synthetic/verified-facts-27.json) | 18/18 → 18/18 | 18/18 | 9/9 → 9/9 | 9/9 → 9/9 |
| [Garden/college](../evals/synthetic/verified-facts-36.json) | 27/27 → 27/27 | 27/27 | 9/9 → 9/9 | 12/12 → 12/12 |
| [Hindi chapter](../evals/fhml101/source-fields.json) | 18/27 → 27/27 | 27/27 | 9/9 → 9/9 | 8/12 → 12/12 |

All 99 top-five lists and ranks matched the previous runs
(`hindi-pdf-27.json`, `hindi-pdf-36.json`, `fhml101/final.json`).
Recomputing style, required facts and metric summaries from the new rows
matched the saved results. The original outputs omit answer strings, so
they cannot be scored retrospectively for completeness.

## Synthetic held-out evaluation of an observatory guide

Freeze **`43e98c1`** contains the [ten synthetic pages](../evals/synthetic/observatory/pages.json),
[36 synthetic questions and gold pages](../evals/synthetic/observatory/questions.json)
and the required-fact rules. The runner generated one bilingual PDF from
those pages, uploaded it to a temporary library and made one Ask call per
question. This was a single run with no subsequent tuning. It measures
one new synthetic domain. It does not establish performance with real users.

[Saved results](../evals/synthetic/observatory/results.json) cover nine
answerable and three unsupported intents in each style. Recall@5, MRR,
page citations and required facts use the nine answerable questions.
Refusal accuracy uses the three unsupported questions. Language and
latency cover all 12 replies per style.

| Style | Recall@5 | MRR | Citations | Required facts | Correct refusals | Language | Mean / median ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 9/9 (100%) | 0.741 | 9/9 (100%) | 8/9 (88.9%) | 3/3 (100%) | 12/12 (100%) | 5845 / 5731 |
| Hindi | 9/9 (100%) | 0.648 | 8/9 (88.9%) | 6/9 (66.7%) | 2/3 (66.7%) | 12/12 (100%) | 8422 / 8167 |
| Hinglish | 9/9 (100%) | 0.889 | 4/9 (44.4%) | 4/9 (44.4%) | 3/3 (100%) | 11/12 (91.7%) | 3785 / 5364 |

All gold pages reached the first five results. Only 21/27 answers had
correct page citations and 18/27 passed the frozen fact check. Eight of
nine unsupported questions were refused. Hinglish had 3/4 language passes
on substantive replies. Fast refusals reduced its mean latency. The network
audit recorded loopback traffic and zero blocked attempts. The default test
suite overlapped the start of the run.

### Every flagged synthetic reply

| Question | What happened |
| --- | --- |
| N01 Hindi | The verifier accepted south, contradicting the east gate on the cited page. |
| N01 Hinglish | The router chose Hinglish, but the answer copied the English gate sentence. |
| N02, N04, N06 Hinglish | Gold ranks 1, 2 and 2 respectively. Grading passed no evidence on to generation. The verifier never ran. |
| N03 Hindi and Hinglish | Gold ranks 3 and 1. Both failed `unsupported_number`. The source spells out “two”. A digit mismatch is plausible, but rejected drafts were not retained. |
| N08 Hinglish | Rank 1 with the correct page in evidence. The number check failed despite a printed 7. The trace cannot establish which draft number failed. |
| N04 English | “Information center” missed the frozen location aliases for सूचना कक्ष. This is a possible grading false negative. |
| N09 Hindi | The date was recognizable as 18 October. The spelling अक्टोबर missed the frozen अक्टूबर pattern. |
| N12 Hindi | The guide gives the training day but does not name an instructor. The verifier accepted a weekday in response to a who question. |

The two wording and spelling flags remain in the reported scores.
Input digests, individual language and fact flags, and per-style metrics
were checked against the stored rows without rerunning Ask.

## Observatory investigation and synthetic regression

The [first measurement](../evals/synthetic/observatory/results.json) remains
the only unseen observatory result. A local replay exposed the drafts and
sentence selections below. The original trace saved verdicts, so replay
details describe reproduced failure modes. The fixes in `5aa65e6` leave
retrieval, the questions, gold pages, scoring rules and retry budget intact.

| Case and style | First failure | Change and observed recovery |
| --- | --- | --- |
| N02 Hinglish | Page 2 ranked first. Its Hindi passage missed the evidence cutoff. | Request a sentence ID or abstention from the best dense Hindi passage. Verify the draft against the full evidence. The answer now includes 22 minat. |
| N03 Hindi | Page 3 ranked third. The number check rejected 2 against “two turns”. | Recognize standalone English count words for quantity questions. The answer gives 2 turns. |
| N03 Hinglish | Page 3 ranked first. Sentence focus kept the shared telescope but dropped the turn count. The replay supplied 1. | Keep the passage when the focused sentence omits the count. Limit a single-source quantity retry to observed values or abstention. The answer gives 2 turns. |
| N04 Hinglish | Page 4 ranked second. No evidence reached generation. A replay also showed an unrelated example copied from the style prompt. | Select short Hindi evidence and render the selected sentence in Roman script on retry. The answer includes “suchna kaksh”. |
| N06 Hinglish | Page 6 ranked second. No evidence reached generation. The replay later echoed the question. | Retry from the selected sentence without repeating the question to the renderer. The answer gives “har budhvar”. |
| N08 Hinglish | Page 8 ranked first. Focus kept the register instruction. The replay supplied 5 instead of the team limit. | Restore the passage and check the number on the actual support sentence. The answer gives 7 people. |
| N01 Hindi and Hinglish | The judge accepted south on page 1. The Hinglish answer copied a complete English sentence without a modal verb. | Check compass directions within each support candidate and retry copied English prose. Hindi now says “पूर्व फाटक” and Hinglish says “east gate use karte hain”. |
| N12 Hindi | A weekday passed verification as an instructor. | Reject agentless timetable evidence for a person question. All three styles refuse. |

The [intermediate run](../evals/synthetic/observatory/regression.json)
also wrongly attributed the training to the venue in Hinglish. That led to
checking the source sentence as well as the claim. The
[next run](../evals/synthetic/observatory/release.json) recovered all six
false refusals. Its model process started before a final narrowing of the
Hindi passive-voice guard and a length check on Roman-script retries.

The checker still rejects “information center” for सूचना कक्ष in N04
English. A room, counter or desk is more specific. No alias was added.
N09 Hindi used अक्टूबर in this run, matching the frozen spelling. That
variation does not establish a general fix for Hindi date spelling.

## Local release candidate · four synthetic regression sets

All 135 typed questions have been used during development. Keep the
original unseen results above for comparison. A citation must match the
gold page and text offsets. Fact checks use the original deterministic
patterns. The language check includes refusals. None measures fluency.

| Set | Recall@5 | MRR | Citations before → after | Required facts before → after | Correct refusals before → after | Language before → after | Mean / median seconds after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Library/travel](../evals/synthetic/release-27.json) | 18/18 | 1.000 | 18/18 → 18/18 | 18/18 → 18/18 | 9/9 → 9/9 | 27/27 → 27/27 | 6.67 / 6.18 |
| [Garden/college](../evals/synthetic/release-36.json) | 27/27 | 0.827 | 27/27 → 27/27 | 27/27 → 27/27 | 9/9 → 9/9 | 36/36 → 36/36 | 7.75 / 7.10 |
| [Hindi chapter](../evals/fhml101/release.json) | 27/27 | 0.870 | 27/27 → 27/27 | 27/27 → 27/27 | 9/9 → 9/9 | 35/36 → 35/36 | 8.42 / 7.85 |
| [Observatory](../evals/synthetic/observatory/candidate.json) | 27/27 | 0.759 | 21/27 → 27/27 | 18/27 → 25/27 | 8/9 → 9/9 | 35/36 → 36/36 | 6.72 / 6.58 |

The confirmation run on the committed implementation supersedes the
26/27 interim fact result. N09 returned “18 अक्टोबर” again and failed
the original spelling check alongside N04 English. Hinglish passed 9/9
facts and 9/9 citations, with 3/3 refusals and 12/12 language checks.
English and Hindi each passed 8/9 facts, 9/9 citations, 3/3 refusals and
12/12 language checks. Mean observatory latency rose from 6.02 s to 6.72 s.

Across all four sets, citations improved from 93/99 to 99/99, required
facts from 90/99 to 97/99, refusals from 35/36 to 36/36 and language
from 133/135 to 134/135. All 135 top-five lists and gold ranks were
unchanged. Every run recorded zero blocked network attempts. Local
responses can vary, including in spelling and punctuation.

The original download path for the chapter was missing. The 2,743,223-byte
[NCERT copy](https://ncert.nic.in/textbook/pdf/fhml101.pdf) matched the
frozen SHA-256 `7e913dbed6dc5de053f1c3ac3385411315133e4b812ace6f361e09edf172c606`
before the upload. The file stays outside Git. English F04 returned the
correct digit `3`, which the language checker cannot classify.

The comparisons use [library/travel](../evals/synthetic/verified-facts-27.json),
[garden/college](../evals/synthetic/verified-facts-36.json),
[Hindi chapter](../evals/fhml101/source-fields.json) and the original
[observatory run](../evals/synthetic/observatory/results.json).
Timing covers the complete Ask request, including refusals. Local machine
load varied across runs. These timings do not establish a speed improvement.

### Reproduce from backend

Use new output paths for reruns. The evaluator refuses to overwrite results.
The legacy `--held-out` switch selects garden/college.

```powershell
$env:PYTHONUTF8='1'
$env:HF_HUB_OFFLINE='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:LANGSMITH_TRACING='false'
.\.venv\Scripts\python.exe -m app.vaani_eval ..\evals\synthetic\release-27.json
.\.venv\Scripts\python.exe -m app.vaani_eval ..\evals\synthetic\release-36.json --held-out
.\.venv\Scripts\python.exe -m app.fhml101_eval '..\results\fhml101.pdf' --output ..\evals\fhml101\release.json
.\.venv\Scripts\python.exe -m app.vaani_eval ..\evals\synthetic\observatory\candidate.json --observatory
```
