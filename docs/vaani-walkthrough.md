# Vaani development walkthrough

## Completed

- Local document upload, retrieval, citations and refusal workflow.
- English, Hindi and Hinglish question handling.
- SQLite conversation memory, typed tools and MCP integration.
- Local voice input and speech output. Hindi transcription has limitations.
- Synthetic evaluation runner and network audit.
- Cross-language retrieval and Hindi PDF layout handling.
- Signed bylines, solved word examples and cross-script evidence checks.
- Separate deterministic checks for required facts and citation accuracy.
- Cross-script sentence selection, count verification, compass checks and rejection of agentless schedules.
- [Windows launcher, local packaging and rollback instructions](vaani-release.md).

## Try Vaani

1. Follow the [local setup](../README.md) and open the running Vaani app.
2. Upload a selectable-text PDF, Markdown file or TXT file. Check any import warnings.
3. Ask in English, Hindi or Hinglish. If you use the microphone, review the transcript before asking.
4. Open the cited page and compare the answer to the passage. Ask for an absent fact to check refusal.
5. Use Developer mode to inspect the retrieval and verification steps. Try a follow-up in the same session.

## Synthetic regression results

| Set | Correct citations | Required facts | Correct refusals |
| --- | ---: | ---: | ---: |
| [Library/travel](../evals/synthetic/release-27.json) | 18/18 | 18/18 | 9/9 |
| [Garden/college](../evals/synthetic/release-36.json) | 27/27 | 27/27 | 9/9 |
| [Hindi chapter](../evals/fhml101/release.json) | 27/27 | 27/27 | 9/9 |
| [Observatory](../evals/synthetic/observatory/candidate.json) | 27/27 | 25/27 | 9/9 |

The Hindi PDF is real. The questions are synthetic. Citations improved from
9/27 to 18/27 to 27/27 during development. Hinglish style checks improved
from 8/12 to 12/12. Each set was used to develop fixes. See the
[evaluation history and limitations](vaani-evaluation.md).

## Original synthetic observatory run

The [observatory run](../evals/synthetic/observatory/results.json) was
frozen in `43e98c1` before testing. It had 27/27 retrieval hits, 21/27
correct citations, 18/27 required-fact matches and 8/9 correct refusals.
A correct page sometimes accompanied a wrong answer, including the
wrong entrance gate. See the [failure list](vaani-evaluation.md#every-flagged-synthetic-reply).

On the regression run, Vaani recovered all six false refusals, gave the east
gate in all styles and refused to name an instructor. The two required-fact
misses were an imprecise location in English and a Hindi month spelling.
The original unseen results remain the basis for assessing generalization.

## Still outstanding

- Review the specificity of translated place names such as “information center” for सूचना कक्ष.
- Review fluency with real speakers. The language check still flags a correct bare number in English.
- Review extra claims, spelling and negation. Matching required terms cannot guarantee a fully correct answer.
- Test more document layouts and questions written by people.
- Improve Hindi speech recognition. The synthetic voice round trip can drop the upload keywords even when a keyword test passes.

## Verify locally

From the backend directory, run

```powershell
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pytest -ra
```

Set `VAANI_REAL`, `VAANI_MCP_REAL`, `VAANI_VOICE_REAL` and
`VAANI_VOICE_BROWSER` to `1` for integration tests with installed engines
and Chrome. The original Hindi document remains outside Git.
