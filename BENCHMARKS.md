# Vaani synthetic benchmarks

Typed questions use local Qwen3 4B and the BGE revision in each run file.
The evaluation records do not establish RAM, GPU, VRAM or encoder device.
See the [measurement history](docs/vaani-evaluation.md).

## First synthetic held-out run · 22 December 2026

[Garden and college results](evals/synthetic/held-out-results.json) before tuning.
Ask time includes refusals.

| Style | Recall@5 | MRR | Citations | Refusals | Language | Mean / median ms |
|---|---:|---:|---:|---:|---:|---:|
| English | 5/9 | 0.571 | 5/9 | 3/3 | 12/12 | 6677.964 / 1794.512 |
| Hindi | 7/9 | 0.637 | 5/9 | 3/3 | 12/12 | 14236.084 / 16740.577 |
| Hinglish | 9/9 | 0.944 | 7/9 | 3/3 | 9/12 | 12396.003 / 12170.410 |

## Synthetic development regressions

| Set and measured rows | Citations | Required facts | Refusals | Language |
|---|---:|---:|---:|---:|
| [Library and travel](evals/synthetic/release-27.json) | 18/18 | 18/18 | 9/9 | 27/27 |
| [Garden and college](evals/synthetic/release-36.json) | 27/27 | 27/27 | 9/9 | 36/36 |
| [Real Hindi chapter, synthetic questions](evals/fhml101/release.json) | 27/27 | 27/27 | 9/9 | 35/36 |
| [Observatory](evals/synthetic/observatory/candidate.json) | 27/27 | 25/27 | 9/9 | 36/36 |
| Combined | 99/99 | 97/99 | 36/36 | 134/135 |

## Limits

All four sets used AI-authored questions and influenced development.
Unseen-document performance is unproven. Human testing is outstanding.
These numbers exclude voice input, including experimental Hindi transcription.
Citation checks measure source pages and offsets. Required-fact patterns can
miss synonyms or overlook additional errors. Language checks include refusals.
