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

## Try Vaani

1. Follow the [local setup](../README.md) and open the running Vaani app.
2. Upload a selectable-text PDF, Markdown file or TXT file. Check any import warnings.
3. Ask in English, Hindi or Hinglish. If you use the microphone, review the transcript before asking.
4. Open the cited page and compare the answer to the passage. Ask for an absent fact to check refusal.
5. Use Developer mode to inspect the retrieval and verification steps. Try a follow-up in the same session.

## Synthetic regression results

| Set | Correct citations | Required facts | Correct refusals |
| --- | ---: | ---: | ---: |
| [Library/travel](../evals/synthetic/verified-facts-27.json) | 18/18 | 18/18 | 9/9 |
| [Garden/college](../evals/synthetic/verified-facts-36.json) | 27/27 | 27/27 | 9/9 |
| [Hindi chapter](../evals/fhml101/source-fields.json) | 27/27 | 27/27 | 9/9 |

The Hindi PDF is real. The questions are synthetic. Citations improved from
9/27 to 18/27 to 27/27 during development. Hinglish style checks improved
from 8/12 to 12/12. Each set was used to develop fixes. See the
[evaluation history and limitations](vaani-evaluation.md).

## New synthetic document

The [observatory run](../evals/synthetic/observatory/results.json) was
frozen in `43e98c1` before testing. It had 27/27 retrieval hits, 21/27
correct citations, 18/27 required-fact matches and 8/9 correct refusals.
A correct page sometimes accompanied a wrong answer, including the
wrong entrance gate. See the [failure list](vaani-evaluation.md#every-flagged-synthetic-reply).

## Still outstanding

- Review six false refusals on the observatory guide, especially numerical checks and Hinglish evidence selection.
- Investigate the wrong gate direction and the weekday given for an instructor question. Preserve this run as the original measurement.

- Review fluency with real speakers. The language check still flags a correct bare number in English.
- Review extra claims, spelling and negation. Matching required terms cannot guarantee a fully correct answer.
- Test more document layouts and questions written by people.
- Improve Hindi speech recognition with separately approved resources if needed.

## Verify locally

From the backend directory, run

```powershell
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pytest -ra
```

Set `VAANI_REAL`, `VAANI_MCP_REAL`, `VAANI_VOICE_REAL` and
`VAANI_VOICE_BROWSER` to `1` for integration tests with installed engines
and Chrome. The original Hindi document remains outside Git.
