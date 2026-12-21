# Synthetic held-out evaluation protocol

These fictional documents and questions were AI-authored and reviewed
before the first Vaani run. The English community garden rules and Hindi
college festival notice have five pages each. One heading and one body
make up each page. The third item, where present, describes a topic for
the evaluator only. The reader never receives it or the gold labels.

The 12 intent triplets cover nine answerable topics and three absent facts
per language. No page specifies garden rent, a maximum singing team size
or a cash prize. H11 asks about a maximum even though the notice gives a
minimum. Question order and the cycling starting language are fixed.

## Pre-run commitments

- Freeze both files and the scoring rules before indexing or asking any
  question. Use a new temporary library with only these two PDFs. Keep the
  shipped limits, model, retrieval, verification and answer rendering fixed.
  Report the first completed run, including failures. Further use of these
  examples counts as regression testing.
- Use the [existing scoring rules](../../../docs/vaani-evaluation.md#scoring-rules)
  for Recall@5, MRR, citation accuracy, refusal accuracy and Ask time.
  Gold is the document and one-based page containing the named section.
  Each page contains one section. Report counts and denominators by language.
- Use the language check in [the evaluator](../../../backend/app/vaani_eval.py)
  on the visible text of all 12 replies per language. Also report the subset
  excluding refusals. English requires Latin letters without Devanagari
  letters or a recognized Roman Hindi marker. Hindi requires Devanagari
  letters. Hinglish requires a Roman Hindi marker without Devanagari letters.
  Numeric English time units, rupees and percent words fail Hindi and Hinglish.
  This is an observable script and vocabulary check. It cannot measure fluency
  or answer correctness. Short names, loanwords and mixed scripts can fool it.
- Preserve redacted per-question results. Diagnose failures using the actual
  rank, evidence, verification outcome and displayed reply. Do not infer a
  hidden model decision when those signals cannot explain it.
