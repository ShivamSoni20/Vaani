# TriQuery frontend

Static React single-page application built with Vite, TypeScript, Tailwind CSS, and TanStack Router. Fonts are bundled locally with Fontsource.

## Commands

```powershell
pnpm install
pnpm dev
pnpm build
pnpm test
```

The Vite development server proxies `/api` to the local FastAPI server at `http://127.0.0.1:8000`. Production files are generated in `frontend/dist`; FastAPI serves that directory at `/` and provides SPA fallback for app routes. Ask and System use the real local API. Compare, Lab, Evals, Failures, and Dataset remain labelled sample-data screens.

