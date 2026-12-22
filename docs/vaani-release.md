# Vaani for Windows · local release candidate

Ask about a text PDF, Markdown or TXT document in English, Hindi or Hinglish.
Open a citation to check the answer. The language model can misread the
document even when it cites the right page. Review microphone transcripts
before sending, especially in Hindi.

## Start on a configured machine

Use the existing checkout to keep using your own library. With local Ollama
running and `qwen3:4b` installed, open a dedicated PowerShell window in the
folder containing `Start-Vaani.ps1`.

```powershell
.\Start-Vaani.ps1 -CheckOnly
.\Start-Vaani.ps1
```

Wait for startup to finish. Open [Vaani](http://127.0.0.1:8000/).
Keep that window open and use Ctrl+C there to stop. Run one instance only.
The check verifies core paths, imports the API and checks Ollama's model
list. The first upload loads the embedding model.

## Set up a separate copy

The ZIP contains the Python application, dependency lock, compiled UI,
launcher and frontend notices. It omits user content, credentials, Python,
installed packages, model files and installers. Unpack it into a new local
directory. Avoid synced folders. Verify the supplied SHA-256 before use.

1. Install Python 3.12 or 3.13 and uv. From the extracted directory run
   `uv sync --project backend --locked`. Dependency installation may require
   internet access and large downloads. Review sizes before proceeding.
2. Use an existing trusted local BGE-M3 directory. Set
   `$env:TRIQUERY_BGE_M3_PATH` to its absolute path or put the files under
   `models\bge-m3`. Use [revision 5617a9f](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181)
   with the PyTorch weights, tokenizer, configuration and pooling files
   (about 2.29 GB). The server will not download missing weights.
3. Start Ollama with the installed `qwen3:4b` model (about 2.50 GB).
   Use `127.0.0.1:11434` and set `OLLAMA_NO_CLOUD=1` before starting
   the Ollama server. Verify the tag with `ollama list`.
4. For optional voice, copy your verified `models\faster-whisper-base`
   and `models\piper` directories. From `backend` run
   `.\.venv\Scripts\python.exe -m app.voice_assets` to check the files.
5. Return to the extracted root and run the startup commands above. Upload
   a non-sensitive test document. Check one known fact, open its citation,
   then ask for something absent and confirm that Vaani refuses.

## Limits and rollback

The service listens on loopback. It has no login. Files, indexes and
chats in `data\vaani` are unencrypted and accessible to local clients.
Use a trusted computer. Keep MCP clients local and trusted. Image-only
PDFs require OCR elsewhere. File uploads are limited to 50 MiB.

For a trial upgrade, keep the old installation intact. Stop the new
instance before switching back. Each extracted copy uses its own local
library. Never overwrite the old library to roll back. Model distribution
and third-party licensing need separate review before public distribution.
