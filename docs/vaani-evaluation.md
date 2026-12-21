# Vaani synthetic evaluation

This is a small regression check for **typed** questions. AI-generated
samples approximate a few user needs and cannot replace testing with people.
They do not measure speech recognition, conversation memory or performance
on a private library.

## What gets tested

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

## Run the regression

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
uploads both PDFs through FastAPI, then calls `POST /api/ask` 27 times
through an in-process client. Each request starts a fresh all-document chat.
The first language rotates by intent. It uses the production default
configuration, rejects limit overrides and runs the [network
audit](vaani-network-audit.md). A failed HTTP request aborts the run rather
than counting as a refusal. The output path must be new.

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
| Recall@5 | Among six answerable cases, count the correct document and page in the five fused chunks before grading. A later refusal does not erase a retrieval hit. |
| MRR | Average the reciprocal of the first correct one-based rank over the six answerable cases. For a top-five miss, request a deeper ranking outside timing and require an identical top five. Ten chunks fit inside depth 50. Missing gold contributes zero. |
| Citation accuracy | Over all six answerable cases, require an answer and at least one citation. Every citation must match the gold document and page, a retrieved ID and the exact extracted text at its offsets. A refusal, empty citation list or wrong extra page fails. This measures reference location and integrity, not the truth of every claim. |
| Refusal accuracy | Over three unanswerable cases, require the refusal flag, no sources, the expected style and its exact refusal text. |
| Latency | Time from submitting the in-process Ask request to obtaining the response. Includes retrieval, graph work, model calls if needed, verification and session writes. Mean and median include all nine requests, including refusals. Excludes indexing, browser, speech and extra rank checks. |

## Measured synthetic run · 21 December 2026

The [27 synthetic rows](../evals/synthetic/measured.json) and the
[README results](../README.md#synthetic-results) record one local run.
All 18 answerable questions ranked first. Only 15 produced a correct page
citation. The system refused S03 in all three styles despite retrieving the
right page. S08 in Hinglish cited the taxi page for a hotel expense.
These observations do not isolate a cause inside generation or verification.
The retained rows identify the requested style and route, not the fluency
of each answer. For example, S02 in Hinglish received an English answer.

The two PDFs are short and the topics are distinct. Synthetic results here
do not establish accuracy with real users. Before a release, rerun the same
reviewed set and compare failures by case. Enable retrieval upgrades only
when recall improves without reducing refusal accuracy. Recall is already
at the ceiling on this set. Use a harder, separately reviewed set to test
improvements. No reranker or rewrite upgrade was evaluated in this run.
