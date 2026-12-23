# Vaani web interface

The active entry point is [src/main.tsx](src/main.tsx). Upload a PDF, TXT
or Markdown file, select a document, ask a question and open the citation.
Saved sessions and optional speech use the real FastAPI service. Review
experimental Hindi transcripts before sending.

Start the backend using the [Windows guide](../README.md). From this directory
run `pnpm.cmd install --frozen-lockfile` then `pnpm.cmd dev`. The development
server proxies /api to 127.0.0.1 on port 8000. It needs the local models for
document processing. The production build goes to dist and FastAPI serves it.

```powershell
pnpm.cmd lint
pnpm.cmd exec tsc --noEmit
pnpm.cmd test
pnpm.cmd build
```
