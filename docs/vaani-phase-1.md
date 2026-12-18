# Vaani · Core RAG preview

Build with `pnpm.cmd build` in frontend. From backend on the configured machine run
`.\.venv\Scripts\python.exe -m uvicorn app.vaani:app --host 127.0.0.1 --port 8000`
and visit http://127.0.0.1:8000. The original app.main entry point is the legacy study.
Use one worker. The local BGE-M3 folder is models/bge-m3. Ollama must serve
qwen3:4b on 127.0.0.1:11434 for answers. This app never pulls models.
Use OLLAMA_NO_CLOUD=1 and OLLAMA_MODELS pointing to models/ollama when starting
Ollama. Until the later guardrail review, use synthetic documents only.

The upload limit is 50 MiB per file. UTF-8 text and Markdown count as page 1.
PDF offsets refer to extracted text, zero-based with exclusive end. Empty pages
retain their page numbers. Image-only PDFs need OCR, which is unsupported.
Local data lives in data/vaani. Deletion removes the document directory and local
vectors. This is filesystem deletion, without secure disk wiping.

Each request rebuilds keyword search from the selected pages and queries local
Qdrant stores. Fuse the top 50 per method with reciprocal rank fusion (60),
then keep up to five with cosine at least 0.50. This provisional threshold has
no measured accuracy yet. The evidence cap uses a conservative 2,600 UTF-8
bytes within the 4,096-token context. Citation keys must exist in the supplied
passages. Claim verification and persistent conversation memory are pending.
The UI displays the cited chunk. No multilingual performance claims yet.
