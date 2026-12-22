# Vaani known limitations

## Check the question and the source

- **Review every Hindi recording.** In the [voice smoke test](docs/vaani-phase-4.md),
  Whisper lost the words for “file upload” and an unedited question led to
  a refusal. The cited Hindi answer required a corrected draft. The short
  Devanagari cue can help script choice, but cannot guarantee accuracy.
  English transcription also makes mistakes. Use text for important details.
- **Open the citation.** The chip shows the extracted passage, which can be
  longer than the excerpt the model saw. Qwen drafts and judges its own
  claims. The number and negation checks can reject good paraphrases or miss
  a contradiction. A refusal may mean that search or verification failed
  to find support for a fact that is actually present.
- **Restate ambiguous questions.** Devanagari characters and a short list of
  Roman Hindi words guide style selection. Mixed scripts, alternate spellings
  and terse follow-ups can produce the wrong style or topic. The model gets
  only a bounded extract of chat history. Start a new chat to change scope.
- A short Hindi sentence may appear in Roman letters on a Hinglish retry.
  Spelling and vowel length can vary. Direction checks cover the four
  cardinal directions. Hindi words such as उत्तर also have other meanings.
  The number-word check covers standalone English counts from zero through
  twenty. Always check compound numbers, names and directions in the source.

## Inputs and coverage

| Area | Current behavior |
| --- | --- |
| Uploads | The UI says 50 MB. The enforced limit is 50 MiB per file. TXT and Markdown must be UTF-8. Locked or unreadable PDFs can fail extraction. |
| Scans and layout | There is no OCR. An image-only PDF is rejected. In a mixed PDF, image content can disappear from search. Columns and tables can lose reading order during extraction. |
| Retrieval | The five candidates can overlap. A provisional cosine cutoff and a fixed evidence budget can exclude the right passage. Rewrite retries default to zero. No reranker runs. |
| Summaries and comparisons | Summaries sample at most five passages. Comparisons cover two files and require evidence from both. The API starts comparisons. The browser can reopen a saved comparison. |
| Speech | Recording requires browser permission and is limited to 60 seconds and 8 MiB. Questions are limited to 500 characters. Hinglish playback uses the English voice. The muted browser test used synthesized input and cannot establish real microphone or speaker quality. |

The [README results](README.md) cover a [synthetic evaluation](docs/vaani-evaluation.md)
using AI-generated questions over fictional pages. Synthetic samples do not
replace human evaluation. Scores on this text set cannot establish voice
accuracy or predict performance on a particular private library.

## Privacy and operation

- Keep the service on loopback and use a trusted OS account. Other local
  clients can read the unauthenticated API. The app stores files, extracted
  text and chats without application-level encryption. Any connected MCP
  client receives private content and controls what happens to it next.
  See [network audit scope](docs/vaani-network-audit.md).
- Injection screening is heuristic. It can miss an attack or exclude an
  entire page, including a whole single-page text file. A sensitive-data
  warning leaves the original content intact.
- Deleting a document also deletes whole dependent conversations, even those
  involving other files. Deletion cannot erase external backups, screenshots
  or copies already held by clients. Multipart uploads may use temporary files.
- Model setup is manual. The UI can report missing services but has no complete
  model installer. Uploads show a combined indexing message without per-stage
  progress. Model loading, large libraries and repeated verification can be
  slow. A timed-out embedding job can keep the library busy until it finishes.
  Use a single backend worker.
