# Phase 4 · Voice

Text chat works without speech models. Vaani never downloads models during
startup, recording, transcription or playback. The setup command below is
the only networked part of voice setup. Review sizes and obtain approval
before installing the files.

## Pinned files

Paths below are relative to the ignored `models/` directory.
The [multilingual faster-whisper Base repository](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66)
provides CTranslate2 weights, the tokenizer, vocabulary and configuration.
Piper's [Hindi Pratham](https://huggingface.co/rhasspy/piper-voices/tree/c6f97394e50f7b497d4c739188a49a0f1b532767/hi/hi_IN/pratham/medium)
and [English Lessac](https://huggingface.co/rhasspy/piper-voices/tree/c6f97394e50f7b497d4c739188a49a0f1b532767/en/en_US/lessac/medium)
directories contain the voices and their model cards.

| Local file | Bytes |
| --- | ---: |
| `faster-whisper-base/model.bin` | 145,217,532 |
| `faster-whisper-base/config.json` | 2,309 |
| `faster-whisper-base/tokenizer.json` | 2,203,239 |
| `faster-whisper-base/vocabulary.txt` | 459,861 |
| `piper/hi_IN-pratham-medium.onnx` | 63,516,050 |
| `piper/hi_IN-pratham-medium.onnx.json` | 4,970 |
| `piper/en_US-lessac-medium.onnx` | 63,201,294 |
| `piper/en_US-lessac-medium.onnx.json` | 4,885 |
| **Total** | **274,610,140** |

From `backend`, run `.\.venv\Scripts\python.exe -m app.voice_assets` to list
the URLs, byte sizes and destinations and verify any existing files offline.
A missing or invalid file produces a nonzero exit. After approval, append
`--install` for targeted HTTPS downloads with curl. The installer checks
size and SHA-256 for the weights and Git blob IDs for the small files before
renaming staged downloads. It leaves existing files intact. The backend
checks sizes for availability and verifies integrity again on first model load.

## Using voice

1. Open [Vaani](http://127.0.0.1:8000/) on the same computer. Upload a
   document or select a saved chat.
2. Choose automatic detection, English or Hindi. Start recording and allow
   microphone access in the browser. Stop recording when finished or cancel
   to discard it. The recording limit is one minute and 8 MiB.
3. Review the transcript in the question field. It is appended to any draft.
   Edit the question to fit the 500-character limit and press **Ask**.
   Normal document scope, retrieval, guardrails, citations and SQLite session
   behavior all apply to the submitted text.
4. Choose **Listen** on an answer or refusal. Use **Stop playback** to
   interrupt it. Hindi answers use Pratham. English and Roman-script Hinglish
   answers use Lessac. This English voice may pronounce Hindi words poorly.

## API and privacy

| Endpoint | Behavior |
| --- | --- |
| `GET /api/voice` | Local asset availability and recording limits. |
| `POST /api/voice/transcribe` | Upload `file` and form field `language` set to `auto`, `en` or `hi`. Returns text and detected or selected language. |
| `POST /api/voice/speak` | Send JSON with `text` and `style`. Returns a WAV stream for local playback. |

PyAV decodes local WebM, Ogg, MP4 or WAV audio to 16 kHz mono samples.
Faster Whisper uses CPU int8 with voice activity detection. For detected or
selected Hindi, Whisper gets a short Devanagari greeting as script context.
This can help with script selection. Short Hindi recordings can still lose
important words, particularly English loanwords. Check the question before
submitting it. Vaani does not automatically replace transcript text.
Piper runs on the CPU. Speech inference is serialized to limit memory use. Browser
cancellation stops playback or abandons a pending response. An inference
already running on the server may finish.

Vaani does not save audio in the library or in SQLite. FastAPI may spool
multipart uploads to temporary storage during a request. Only the text
submitted to Ask becomes conversation history. The browser uses its media
recorder and a local audio object URL. There is no browser speech service.

## Tests

From `frontend`, run `pnpm.cmd test` to exercise microphone, transcript review,
cancellation and playback with browser fakes. From `backend`, run
`.\.venv\Scripts\python.exe -m pytest -v tests/test_voice.py` for generated
audio and fake speech engines.

After installing verified assets, the opt-in command below synthesizes short
English and Hindi questions and transcribes their audio locally. It checks
WAV samples and a transcript keyword. It does not test a physical microphone,
human listening quality or transcription accuracy on a representative dataset.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:PYTHONUTF8 = "1"
$env:VAANI_VOICE_REAL = "1"
.\.venv\Scripts\python.exe -m pytest -s -v tests/test_voice_local.py
```

### Browser playback check

Build the frontend with `pnpm.cmd build` in `frontend` first. This separate,
opt-in test needs Chrome, the speech files, local BGE-M3 and Ollama serving
`qwen3:4b`. Set `VAANI_CHROME` to the browser executable if Chrome is installed
in a different location. Run from `backend` in PowerShell.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:PYTHONUTF8 = "1"
$env:VAANI_VOICE_BROWSER = "1"
.\.venv\Scripts\python.exe -m pytest -s -v tests/test_voice_browser.py
```

The test runs Vaani on an ephemeral loopback port with a temporary library and
browser profile. It uploads the project's Phase 1 guide. Piper supplies the
input speech in place of a physical microphone. Chrome records the stream and
Vaani transcribes it with the selected language. The test reports the raw
draft and requires a recognizable keyword before **Ask**. It sends the
English draft unchanged. For Hindi it exercises manual review by editing the
field to match the spoken question if needed. It reports the submitted text
and whether it was edited. It requires the upload limit and a page 1 citation
in each answer. It then stops **Listen** during playback and replays the
answer to the browser's natural end event.

Chrome runs muted. These checks exercise the speech engines and browser media
controls. They cannot establish microphone quality, speaker output, natural
pronunciation or transcription accuracy on human speech.

### What the local smoke test showed

On 21 December 2026, the eight pinned files passed verification at a combined
274,610,140 bytes. The direct English round trip reproduced “What is the file
upload size limit?” exactly. The Hindi recording of “फ़ाइल अपलोड करने की सीमा
कितनी है?” returned “बाला भूर करने की सीमाग कितनी है?”. The keyword check
matched part of “सीमाग” even though the transcript lost the upload terms.

An unedited Hindi draft in the browser led to an insufficient-evidence
refusal. In the review test, the English draft went through unchanged and the
test corrected the Hindi draft before submission. Both answers gave 50 MiB
and cited page 1 of `vaani-phase-1.md`. Chrome stopped and replayed both.
The English replay reached the end at 3.36 seconds and Hindi at 3.81 seconds.
Speech and timings vary across runs. This is a check of the review and
playback workflow. Accurate hands-free Hindi use remains unverified.

### Release candidate repeatability

During the release checks the same Hindi input yielded “बाला पूद करने किसी
मक कितनी है?” and failed the keyword assertion in the full suite. Repeating
the two speech tests without changing the code or test produced “पाल ए पूर
करने कि सीमा कितनी है?” and passed because सीमा survived. Both lost the
upload terms. The English repeat matched the sentence exactly. Keep manual
transcript review enabled and use typed questions for the most reliable demo.
