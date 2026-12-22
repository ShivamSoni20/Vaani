# Hindi PDF held-out evaluation · synthetic questions

Freeze `a3313c5` preceded the single run. [Questions and gold pages](questions.json)
identify the supplied 12-page Hindi chapter by SHA-256. The original PDF
stays outside Git. The document is real and the questions are synthetic.
The runner uploads the unmodified file to an isolated temporary library.
Only the question goes to Ask. Reference answers and sections support review.

[Measured rows](results.json) use the existing Vaani scoring functions.
A retrieval hit is a matching PDF page in the first five chunks. Citations
require correct pages and literal offsets. Latency includes refusals.

| Style | Recall@5 | MRR | Citations | Unsupported refusals | Language all | Language answered | Mean / median seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| English | 9/9 | 0.667 | 3/9 | 3/3 | 10/12 | 2/3 | 9.98 / 1.41 |
| Hindi | 9/9 | 1.000 | 5/9 | 3/3 | 12/12 | 5/5 | 36.18 / 33.03 |
| Hinglish | 9/9 | 0.944 | 1/9 | 3/3 | 12/12 | 1/1 | 5.27 / 0.91 |

## All answerable cases

“Empty” means no evidence entered generation. Other failure labels are
the final verifier outcomes. They cannot distinguish a poor draft from
a verifier mistake. All 18 failed citations were refusals.

| Intent | English | Hindi | Hinglish |
| --- | --- | --- | --- |
| F01 Himalaya | Empty | off_topic | Empty |
| F02 Gautam | Empty | Cited | Empty |
| F03 Poet's theme | Cited | Cited | Cited |
| F04 Triveni | Empty | unsupported | Empty |
| F05 Poetic wording | unsupported | Cited, incomplete | Empty |
| F06 Vanshi | Empty | Cited | Empty |
| F07 Puzzle example | Cited, script flag | unsupported | unsupported |
| F08 Vande Mataram | Cited | Cited | Empty |
| F09 Second poet | Empty, wrong style | polarity_mismatch | Empty |

F10–F12 each received three appropriate refusals. The network guard
recorded only loopback traffic and zero blocked attempts.

## Review of visible replies

- F05 Hindi correctly related यमुन to यमुना but omitted the reason for the
  change, improving rhythm and beauty. It still passed the page citation check.
- F07 English gave the right word, महासागर. The script check rejects
  Devanagari even inside an otherwise English reply.
- F09 English routed to Hinglish. The title includes “Ki”, which matches
  a Roman Hindi routing cue.
- F08 English used “Bankim Chandra Chatterjee” and Hindi showed a spelling
  variation. The extracted text also distorts the printed surname.
  Other distortions occur in conjunct letters. Their effect on individual
  decisions was not isolated.

The command from backend was `python -m app.fhml101_eval <path-to-fhml101.pdf>`
with the project virtual environment and offline model loading. The runner
refuses to overwrite results. No retrieval, generation or grading changes
were made after seeing outcomes. This document is now a known test case.
