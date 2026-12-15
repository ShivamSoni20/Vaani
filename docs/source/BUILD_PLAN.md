# TriQuery — Multilingual Offline RAG: Full Build Plan

**Owner:** Shivam Soni · **Date:** 15 December 2026 · **Status:** Decided to build
**Source PRD:** `PRD_Multilingual_Offline_RAG.pdf` (Draft v1, 15 Dec 2026)
**Repo name (decided):** `multilingual-offline-rag` · **Product name in UI (decided):** **TriQuery**
**One line:** Ask English docs in English, Hindi, or Hinglish — fully offline, with citations — and measure whether the same intent retrieves the same correct section in all three styles.

---

## 0. The one decision that shapes everything

This is **not a SaaS product**. It is a controlled retrieval study with a polished product surface.

That means:

- The **landing page** sells the idea and shows measured results (never invented numbers).
- The **dashboard** is a research console: Ask, Compare 3 Styles, Retrieval Lab, Eval Results, Failures, Dataset, System/Offline.
- No accounts, no cloud, no payments, no fine-tuning in v1 (PRD non-goals stay locked).
- Every fix (hybrid search, reranker, query translation) is added **only if the failure data justifies it**, behind a feature flag, and kept only if it recovers ≥2 dev queries with no new English misses (PRD §6).
- Zero cost. No OpenRouter / cloud APIs in this project — they would break the offline promise. Local models only.

If a feature does not help answer the study question or demo it honestly, it does not go in v1.

---

## 1. Final tech stack (decided, with reasons)

### Frontend

| Layer | Choice | Why this one |
|---|---|---|
| Build tool | **Vite + React + TypeScript** | Local-first SPA. No SSR needed, builds to static files FastAPI can serve. Next.js would add server weight for zero benefit offline. |
| Styling | **Tailwind CSS** (build-time, no CDN) | Fast, consistent, fully bundled — works with Wi-Fi off. |
| Components | **shadcn/ui-style primitives copied into repo + Radix UI** | Professional look, accessible, code is ours (no runtime dependency on a CDN). |
| Icons | **Lucide React** (bundled) | Clean, consistent icon set. |
| Routing | **React Router** | Landing `/` + dashboard `/app/*` in one app. |
| Server state | **TanStack Query** | Caching, loading/error states for API calls done properly. |
| UI state | **Zustand** (small store) | Style toggle, method toggles, selected run — nothing more. |
| Charts | **Recharts** (bundled) | Recall/MRR grouped bars, latency breakdown. |
| Animation | **Motion** (Framer Motion successor) | Subtle entrance/hover motion on landing; restrained in dashboard. |
| Fonts | **Inter + Noto Sans Devanagari + JetBrains Mono** via Fontsource (bundled woff2) | Hindi text must render beautifully offline. System fonts alone will look inconsistent. No Google Fonts CDN. |
| Package manager | **pnpm** | Fast, strict, standard for this stack. |

### Backend

| Layer | Choice | Why this one |
|---|---|---|
| Language/runtime | **Python 3.12 + uv** | uv = fast, reproducible env + lockfile. One command setup. |
| API | **FastAPI + Pydantic v2 + Uvicorn** | Typed contracts, auto OpenAPI docs, SSE streaming for answers. |
| Metadata store | **SQLite (stdlib)** | Sections, chunks, eval runs, per-query results. Zero infra, one file, easy to inspect. |
| Vector search | **NumPy exact cosine** over cached embeddings (`.npy`) | Corpus is a few thousand sections. Exact search is deterministic, instant, and explainable. Qdrant/FAISS is resume-padding here; add only if corpus grows past ~50k chunks. |
| Keyword search | **Custom BM25 implementation** (tested) | Full control over tokenization for code terms, error codes, Devanagari, Hinglish spelling variants. ~80 lines, shows real engineering. |
| Embeddings | **BAAI/bge-m3** via sentence-transformers | 568M params, 1024-dim, 100+ languages, 8192-token context. The PRD's chosen dense baseline. Embeddings computed once at ingest, cached to disk. |
| LLM | **Qwen3 4B (Q4_K_M) via Ollama** on `localhost:11434` | ~2.5 GB, strong multilingual + Hindi, Apache-2.0. Confirmed fit for Shivam's laptop (16 GB RAM, RTX 2050 4 GB VRAM) — see §4.6 hardware allocation. No 1.7B fallback needed. |
| Reranker | **bge-reranker-v2-m3 — ONLY if R3 failures justify it** | Feature-flagged, off by default. PRD rule: fix only what fails. |
| HTTP client | **httpx** (to Ollama only) | Async, timeouts, streaming. |
| Tests | **pytest** (backend/eval) + **Vitest** (frontend units) + **Playwright** (offline E2E) | Eval correctness is the product; tests protect it. |
| Lint/format | **Ruff** (Python), **ESLint + Prettier** (TS) | Clean repo signal for reviewers. |

### Explicitly NOT using (and why)

- **LangChain / LlamaIndex** — direct code is clearer, deterministic, and shows engineering depth. Abstractions would hide exactly what this study measures.
- **Qdrant / Pinecone / any vector DB service** — unnecessary at this corpus size; NumPy exact search is faster to build and fully reproducible.
- **Next.js** — no SSR/SEO need for a local app; Vite SPA + FastAPI static serving is simpler and truly offline.
- **OpenRouter / OpenAI / any cloud API** — breaks the offline guarantee.
- **Docker as a requirement** — optional later. Ollama + uv + pnpm is the supported path; Docker on Windows adds friction for reviewers.

---

## 2. System architecture

```text
┌─────────────────────────────  ONE LAPTOP, NO NETWORK  ─────────────────────────────┐
│                                                                                    │
│  React SPA (Vite build, served by FastAPI at 127.0.0.1:8000)                       │
│    /            Landing page (idea, live demo widget, measured results)            │
│    /app/*       Dashboard (Ask · Compare · Lab · Evals · Failures · System)        │
│        │  REST + SSE (localhost only)                                              │
│        ▼                                                                           │
│  FastAPI backend                                                                   │
│    ├─ Query pipeline: style detect → (optional normalise/translate)               │
│    │                  → BM25 ─┐                                                     │
│    │                  → BGE-M3 dense ─┴→ (optional RRF fusion) → (optional rerank) │
│    │                  → top-5 sections → refusal gate → cited answer (SSE stream)  │
│    ├─ Ingestion: MDX snapshot → heading-aware sections/chunks → SQLite + .npy      │
│    └─ Evaluator CLI: one command → per-query JSON + summary scores                 │
│        │                                                                           │
│        ├── SQLite (sections, chunks, runs, results)                                │
│        ├── embeddings.npy (BGE-M3, cached)                                         │
│        └── Ollama localhost:11434 → Qwen3 4B (answer + optional query translation) │
└────────────────────────────────────────────────────────────────────────────────────┘
```

**Serving model (decided):** In production/demo mode, FastAPI serves the built React app — one process, one URL (`http://127.0.0.1:8000`), nothing external. In dev mode, Vite dev server proxies `/api` to FastAPI.

**Security posture:** bind `127.0.0.1` only, CORS restricted to localhost, no telemetry, no analytics, no external fonts/CDN. The offline test must pass with the network physically blocked.

---

## 3. Data design

### 3.1 Corpus (docs snapshot)

- **Candidate:** Supabase docs (MDX in `supabase/supabase` repo, `apps/docs`). The repo is Apache-2.0; Day 1 still verifies the licence file at the pinned commit and records it — do not assume.
- **Scope control (decided):** snapshot a defined subset — **Auth, Database, Storage, Edge Functions guides** — not the entire docs tree. Rationale: keeps corpus in the low thousands of sections, embedding time on CPU manageable, and questions focused. The manifest lists exactly which paths are in.
- **Pin everything:** source repo, commit SHA, snapshot date, licence, file list + hashes → `data/corpus/manifest.json`. The snapshot is committed (or fetched by a setup script at the pinned commit if size is an issue — decide Day 1 by size; licence permitting, committing is more reproducible).

### 3.2 Chunking (heading-aware, section-first)

The gold unit is a **section**, so chunking must never destroy section identity:

1. Parse MDX: strip JSX components to their text, keep code blocks, keep headings hierarchy (H1 page title → H2 → H3).
2. Each H2/H3 block = one **section** with stable ID: `supabase/auth/passwords#reset-password` (path + heading slug). IDs never change across runs.
3. If a section is long (> ~700 tokens), split into overlapping sub-chunks (~700 tokens, ~100 overlap, split on paragraph/code boundaries) — every sub-chunk keeps `section_id` + full heading path.
4. Retrieval ranks chunks, then **dedupes to sections** (best chunk per section) → top-5 sections. This is what Recall@5 measures.
5. Embed text = `heading path + section text` (headings carry strong signal, e.g. "Auth > Passwords > Reset password").

### 3.3 Question dataset

Exactly per PRD §5: 30 answerable + 5 unanswerable intents × 3 styles = **105 queries**. Dev = 20+3 intents, hidden test = 10+2 intents, all styles of an intent in the same split.

- File: `data/questions.jsonl`, one query per line: `query_id, intent_id, style (en|hi|hinglish), text, split (dev|test), gold_section_ids[], written_by`.
- Written the way real people type: spelling mistakes, mixed words, missing punctuation. Get 2–3 friends to write some Hinglish/Hindi variants so it is not one person's style.
- **Hidden test lock:** the evaluator refuses `--split test` unless passed an explicit confirm flag, and writes a lock file after the single official run. The dashboard can display test results read-only but can never trigger a test run. No tuning after the test run — ever; later changes need new test questions.

### 3.4 Storage schema (SQLite)

```text
sections(id TEXT PK, page_path, heading_path, title, body_md, source_url)
chunks(id TEXT PK, section_id FK, ord, text, token_count, embedding_row INT)
eval_runs(id, created_at, split, method_config_json, git_sha, spec_hash, summary_json)
eval_results(run_id FK, query_id, intent_id, style, ranked_section_ids_json,
             hit_at_1, hit_at_5, reciprocal_rank, primary_problem_code, latency_ms)
```

Embeddings live in `data/index/embeddings.npy` (float32, row-aligned with `chunks.embedding_row`) + `index_meta.json` (model name, dim, corpus manifest hash). If the corpus hash changes, the index is rebuilt — never silently stale.

---

## 4. Retrieval + answer pipeline (approach)

### 4.1 Style detection (deterministic, no model)

- Devanagari characters present → `hi`.
- Roman script + Hinglish marker words (`kaise, kya, hai, nahi, karna, chahiye, wala, ...`) above threshold → `hinglish`.
- Else → `en`. User can override with a toggle in the UI; detection is shown as a chip so it is transparent.

### 4.2 Baselines first (Days 3–4, before any fix)

1. **BM25** with custom tokenizer: lowercase, split on non-alphanumeric but preserve code tokens (`auth.uid()`, `SUPABASE_URL`, error codes like `PGRST116`), keep Devanagari words intact, light Hinglish variant normalisation OFF in baseline (that is a fix, measured later).
2. **BGE-M3 dense**: cosine over cached embeddings.
3. Evaluator runs both on dev split → Recall@1, Recall@5, MRR per style with raw counts (e.g. 16/20), parity failures, problem-code counts.

**Gate (PRD §6):** if English misses ≥5/20, fix chunking/labels before comparing languages. A style gap is a real problem only at ≥3 parity failures / 20.

### 4.3 Fixes — only what the data shows (feature-flagged in `config.yaml`)

| Code | Failure | Fix (flag) | Keep rule |
|---|---|---|---|
| R1 | Exact term missed | BM25 in the mix / code-token boosting (`use_bm25`) | ≥2 dev queries recovered, no new English misses |
| R2 | Language miss | Local Qwen translates/normalises query to English search query; original kept for answer style (`translate_query`) + Hinglish tech-term glossary | same |
| R3 | Gold in top-20, not top-5 | bge-reranker-v2-m3 over top-20 (`use_reranker`) | same |
| R4 | BM25 and dense solve different queries | Reciprocal Rank Fusion, k=60 (`fusion: rrf`) | same |
| G1/G2 | Unsupported claim / wrong language | Tighten prompt, lower temperature, style-locked system prompt | answer pass rate up, no refusal regression |
| G3/G4 | Wrong refusal behaviour | Calibrate refusal threshold on dev scores | refusal pass rate up |
| C1 | Chunking split the answer | Adjust chunk size/overlap, re-embed, rerun all methods | logged as data change |
| D1 | Bad label | Correct label, log change, rerun every method | never delete the query |

Rejected fixes are recorded with numbers in `docs/EXPERIMENTS.md`. A rejected fix with honest numbers is a portfolio asset, not a failure.

### 4.4 Answer generation (cited, or refuse)

- Input: question + top-5 sections (numbered). Temperature 0.2, max ~400 tokens, streamed via SSE.
- Prompt rules: answer **only** from the sections; every claim carries a citation like `[2]`; reply in the user's style (English / Hindi Devanagari / Hinglish Roman); if sections do not contain the answer, say so plainly in the user's style and invent nothing.
- **Refusal gate before generation:** if best retrieval score is below the dev-calibrated threshold, refuse without calling the LLM (fast, deterministic). Borderline cases go to the LLM with the strict prompt.
- Citations in UI are clickable → open the exact section in a side drawer with the cited passage highlighted.
- Sanity check from PRD risks: test a few answers with the gold section removed to confirm the model is not answering from memory of popular docs.

### 4.5 Latency budgets (PRD §9)

- Retrieval < 3 s, full answer < 30 s after models loaded. Record cold-start/model-load time, RAM, disk in README.
- UI shows per-stage latency (detect / retrieve / rerank / generate) — transparency is part of the demo.

### 4.6 Hardware allocation (confirmed: 16 GB RAM, RTX 2050 4 GB VRAM)

The 4 GB VRAM is the binding constraint, so models are placed deliberately — never all on GPU at once:

| Component | Runs on | Memory | Notes |
|---|---|---|---|
| Qwen3 4B Q4_K_M (Ollama) | **GPU** | ~2.5 GB VRAM + KV cache | `num_ctx=4096` caps KV cache (~0.6 GB) so weights + KV fit in 4 GB with headroom |
| BGE-M3 ingest/index build | **GPU** (fp16, batch) | ~1.2 GB VRAM | One-time batch job while LLM is not loaded; embeddings cached to `.npy` |
| BGE-M3 query embedding (runtime) | **CPU** | ~2.2 GB RAM | One short query per ask; measured on Day 4, budget < 1 s. Keeps VRAM free for the LLM |
| bge-reranker-v2-m3 (only if R3 justifies) | GPU for eval runs, CPU at ask-time | ~1.2 GB | Retrieval-only eval has no LLM loaded, so GPU is free; ask-time rerank of top-20 on CPU is measured before enabling |
| FastAPI + SQLite + NumPy + browser | CPU/RAM | ~1–2 GB RAM | Comfortable within 16 GB alongside the above |

**Context budget (decided):** retrieved context capped at ~2,600 tokens (top-5 sections truncated to their best chunk + heading path, ~500 tokens each) + system/question ~300 + answer ≤350 tokens = fits `num_ctx=4096` without CPU spill. If answers feel truncated in dev testing, raise to 6144 and accept partial CPU offload — measured, not guessed.

**Day-1 verification:** `nvidia-smi` sees the RTX 2050, Ollama reports GPU offload for `qwen3:4b`, PyTorch CUDA available for BGE-M3 ingest. Record driver/CUDA versions in ARCHITECTURE.md.

---

## 5. API design (FastAPI)

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | App + Ollama + index status |
| `GET /api/system` | Models loaded, sizes, RAM, corpus stats, offline checklist state |
| `POST /api/search` | `{query, style?, method_config}` → ranked sections with per-method scores + latency |
| `POST /api/ask` | Same input → SSE stream: `meta` (style, sections) → `token`* → `done` (citations, latency) or `refusal` |
| `POST /api/compare` | One intent in 3 styles → 3 ranked lists side by side (Compare view) |
| `GET /api/sections/{id}` | Full section for citation drawer |
| `GET /api/evals/runs` · `GET /api/evals/runs/{id}` | Run list + summary + per-query results |
| `POST /api/evals/run` | Run dev eval from dashboard (test split blocked here by design) |
| `GET /api/dataset/stats` | Intent/query counts by style and split (no hidden-test query text exposed in UI) |

All request/response bodies are Pydantic models; the frontend types are generated from the OpenAPI schema so frontend/backend cannot drift.

**CLI (the reproducibility contract):**

```bash
uv run python -m app.ingest            # snapshot → sections/chunks → SQLite
uv run python -m app.index             # BGE-M3 embeddings → .npy cache
uv run python -m app.eval --split dev --method bm25
uv run python -m app.eval --split dev --method dense
uv run python -m app.eval --split dev --method hybrid --rerank
uv run python -m app.serve             # FastAPI + built frontend on 127.0.0.1:8000
```

One command reproduces the results table. That sentence goes in the README.

---

## 6. UI design — professional, user-friendly, impressive

### 6.1 Design system (decided)

**Look:** warm paper light theme for landing, same system in dashboard (with dark mode toggle). Calm, editorial, developer-tool confidence — think Linear/Vercel polish, not a generic AI-template gradient site.

| Token | Value | Use |
|---|---|---|
| Background | `#FAF8F4` warm ivory | Landing + dashboard canvas |
| Surface | `#FFFFFF` with `#E8E2D9` border | Cards, panels |
| Ink | `#14161A` | Primary text |
| Muted | `#5C6470` | Secondary text |
| Accent | Indigo `#4F46E5` | Primary actions, English style |
| Hindi accent | Deep teal `#0F766E` | Hindi style chips/charts |
| Hinglish accent | Amber `#D97706` | Hinglish style chips/charts |
| Success/offline | Green `#15803D` | "Offline ready", hits |
| Danger | `#DC2626` | Misses, errors |
| Radius | 14–16px cards, 10px controls | Soft, modern |
| Type | Inter (UI), Noto Sans Devanagari (Hindi), JetBrains Mono (code/IDs/scores) | Bundled, offline |
| Shadow | One soft elevation level only | No heavy drop shadows |

Style colour-coding (indigo/teal/amber) is used **everywhere** — chips, chart bars, compare columns — so a viewer reads language parity at a glance. That is the visual signature of the project.

**Rules:** no purple-blue gradient hero, no fake metrics, no stock illustrations, no emoji as icons (Lucide only), generous whitespace, 8px spacing grid, visible focus rings, full keyboard support, `Cmd/Ctrl+K` focuses the ask box.

### 6.2 Landing page (`/`)

1. **Top nav:** TriQuery wordmark · Study · How it works · Results · GitHub · **[Open Dashboard]** button. Sticky, blur background.
2. **Hero:** Headline — *"Ask the docs the way you actually talk."* Sub: English, Hindi, or Hinglish questions over English documentation, answered with citations, with Wi-Fi off. Two CTAs: **Try the dashboard** / **Read the study**. Small status pill: `● Offline-ready · Local models · ₹0 running cost`.
3. **Live demo widget (the hero's proof):** one intent, three style tabs — `How do I reset a user's password?` / `यूज़र का पासवर्ड कैसे रीसेट करूँ?` / `user ka password reset kaise karu?` — switching tabs shows the same cited answer and the same top section, with retrieval time. Before backend exists it runs on clearly-labelled sample data; after Day 7 it calls the real local API. This single widget *is* the project idea in 5 seconds.
4. **The question section:** "Does the same intent retrieve the same correct section in all three styles?" — parity-failure definition in plain words, with the 3/20 threshold.
5. **How it works:** 5-step pipeline visual (Snapshot → Sections → BM25 + BGE-M3 → Top-5 → Cited answer / refusal), each step one line.
6. **Results section:** grouped bars Recall@5 by style per method + raw counts, fed from real eval JSON. **Before baseline runs, this section shows an honest empty state** ("Baseline not run yet — rules frozen first"), never placeholder numbers dressed as results.
7. **Methodology strip:** frozen rules, hidden test set, fix-only-what-fails, one-command reproduction. This is what separates it from tutorial RAG projects.
8. **Stack + limits:** local models, sizes, latency, what it does not claim (small controlled study, 30 intents).
9. **Footer:** GitHub, portfolio, "Built by Shivam Soni", licence/attribution for docs snapshot.

### 6.3 Dashboard (`/app`)

Layout: left sidebar (collapsible on mobile → bottom bar), top bar with offline status pill, model name, corpus name, dark-mode toggle.

1. **Ask (`/app`)** — the main screen.
   - Big ask box with style auto-detect chip (EN/HI/Hinglish, overridable), example chips in all three styles, method toggles (BM25 / Dense / Hybrid / +Rerank / +Translate) reflecting feature flags.
   - Answer card: streamed text, citation chips `[1] [2]`, style-matched refusal state ("Ye jaankari docs me nahi hai" style) when refused.
   - Right panel: retrieved top-5 sections ranked, each with heading path, snippet, per-method score bars (BM25 / dense / fused), hit highlighting in eval mode.
   - Latency strip: detect · retrieve · rerank · generate, in ms.
   - Citation click → section drawer with full text and cited passage highlighted.
2. **Compare 3 Styles (`/app/compare`)** — one intent, three columns (EN indigo / HI teal / Hinglish amber), same top-5 lists, parity badge per intent: `Parity ✓` or `Parity failure — Hinglish missed`. This is the screenshot that explains the whole study.
3. **Retrieval Lab (`/app/lab`)** — type any query, see BM25 vs dense vs hybrid rankings side by side, score distributions, top-20 view (to spot R3 low-ranking). For debugging, not demo.
4. **Eval Results (`/app/evals`)** — run selector, method comparison table (Recall@1 / Recall@5 / MRR / answer pass / refusal pass, per style, raw counts like 16/20), grouped bar chart, parity-failure count vs the 3/20 threshold line, "Run dev eval" button. Hidden-test results appear read-only after the one official run.
5. **Failures (`/app/failures`)** — table of failed queries filterable by problem code (D1/C1/R1/R2/R3/G1…), style, method; each row expands to gold vs retrieved sections. This page drives Day 5–6 fix decisions.
6. **Dataset (`/app/dataset`)** — counts by style/split, intent list for dev split, gold-section coverage. Hidden-test query text is never shown.
7. **System (`/app/system`)** — offline checklist (models present, index built, Ollama reachable, no external calls), model sizes, RAM/disk, corpus manifest (source, commit, licence), cold-start time. The "Wi-Fi off" proof page for the demo video.

**States everywhere:** skeleton loading, empty states with a next action, error states that say what broke and how to fix it (e.g. "Ollama not running — start it, then retry"), streaming answer with stop button, refusal as a first-class designed state (not an error).

**Responsive:** landing fully responsive; dashboard usable on tablet, sidebar collapses on phone. Demo is desktop-first (it runs on the laptop), but nothing breaks on mobile widths.

---

## 7. Repo structure (decided)

```text
multilingual-offline-rag/
├── README.md                  # results table first, then setup, failures, limits
├── docs/
│   ├── evaluation-spec.md     # FROZEN rules (Day 1) — hashed into every eval run
│   ├── EXPERIMENTS.md         # every fix: kept/rejected with numbers
│   └── ARCHITECTURE.md        # pipeline, decisions, tradeoffs
├── data/
│   ├── corpus/                # pinned docs snapshot + manifest.json
│   ├── questions.jsonl        # 105 queries (dev visible, test locked by tooling)
│   └── index/                 # embeddings.npy + index_meta.json (gitignored if large)
├── backend/
│   ├── pyproject.toml         # uv-managed
│   ├── app/
│   │   ├── main.py            # FastAPI app, serves frontend build
│   │   ├── config.py          # feature flags, model names, thresholds
│   │   ├── ingest.py          # MDX → sections/chunks → SQLite
│   │   ├── index.py           # BGE-M3 embedding build/cache
│   │   ├── tokenizer.py       # code-aware + Devanagari-safe tokenization
│   │   ├── bm25.py            # custom BM25
│   │   ├── dense.py           # NumPy cosine search
│   │   ├── fusion.py          # RRF
│   │   ├── rerank.py          # optional bge-reranker-v2-m3
│   │   ├── style.py           # EN/HI/Hinglish detection
│   │   ├── answer.py          # refusal gate + Ollama cited generation (SSE)
│   │   ├── eval.py            # evaluator CLI + metrics + problem codes
│   │   └── api/               # route modules
│   └── tests/                 # pytest: tokenizer, BM25, metrics, refusal, API
├── frontend/
│   ├── package.json           # pnpm
│   └── src/
│       ├── pages/             # Landing, Ask, Compare, Lab, Evals, Failures, Dataset, System
│       ├── components/        # ui primitives + feature components
│       ├── lib/               # api client, generated types, style colours
│       └── store.ts           # Zustand UI state
└── results/                   # eval run JSONs (committed — the evidence)
```

Git identity: commits only under **ShivamSoni20** (standing rule). Small, scoped commits per milestone; no giant "initial commit" dump.

---

## 8. Build sequence — 10 working days

Order respects both Shivam's workflow (validation → PRD → UI → backend) and the PRD's scientific rules (freeze rules → data → baseline → fixes). UI shell is built early with sample data, but **no fix is chosen before baseline numbers exist**.

| Day | Work | Exit check (done = this is true) |
|---|---|---|
| **1** | Verify GPU stack (nvidia-smi, Ollama GPU offload, PyTorch CUDA). Verify Supabase docs licence at pinned commit. Freeze `evaluation-spec.md`. Snapshot corpus subset + manifest. Repo scaffold (uv + pnpm), design tokens, landing page static build. | Spec committed; manifest with commit+licence; landing renders offline from FastAPI |
| **2** | Write 35 intents × 3 styles with friends' help; label gold sections; dev/test split; dataset validator script. Dashboard shell: sidebar, Ask/Compare/Evals pages on sample data. | `questions.jsonl` complete + validator passes; dashboard navigable |
| **3** | Ingestion: MDX parse, heading-aware sections/chunks, stable IDs, SQLite. Tokenizer + custom BM25 + tests. | Every chunk has section ID + heading path; BM25 returns ranked IDs; tests green |
| **4** | BGE-M3 index build + dense search. Evaluator CLI + metrics + problem-code tagging. **Run baselines (BM25, dense) on dev.** | Baseline table per style with raw counts; parity failures counted; failure codes assigned |
| **5** | Analyse failures. Decide fixes strictly by code counts + gates. Implement top fix(es) behind flags (likely hybrid RRF and/or query translation). | Each fix has before/after dev numbers in EXPERIMENTS.md |
| **6** | Second fix round if justified (reranker only if R3). Keep/reject per rule. Wire real API into Ask + Compare + Lab. | Kept config frozen; dashboard fully live on real backend |
| **7** | Answer generation: refusal gate + threshold calibration, cited streaming answers, style-locked prompt. Citation drawer. | F6/F7 pass: cited answers in user's style; unanswerable → clean refusal |
| **8** | Eval/Failures/Dataset/System pages on real run data. Landing results section fed from eval JSON. Polish pass: states, keyboard, responsive, dark mode. | No sample data anywhere except labelled landing demo pre-backend state removed |
| **9** | **Hidden test: run once.** Offline test: block network, restart, run demo + evaluator. Playwright offline E2E. Record RAM/disk/latency. | Test results reported as-is; offline test passes end-to-end |
| **10** | README (results first), ARCHITECTURE.md, EXPERIMENTS.md final, 1-minute demo video (same question 3 ways, Wi-Fi off), portfolio + LinkedIn/X launch post drafts. | Definition of done (PRD §11) fully met; repo public-ready |

**Daily discipline:** commit at each exit check; update EXPERIMENTS.md same day; never tune on hidden test; never delete a failed query.

---

## 9. Testing & verification

- **Unit:** tokenizer (code tokens, Devanagari, Hinglish variants), BM25 ranking on toy corpus, RRF fusion, metrics (Recall@k/MRR hand-checked examples), style detection, refusal threshold logic.
- **Integration:** ingest → index → search → ask on a tiny fixture corpus; API contract tests.
- **Eval integrity:** spec hash recorded per run; dataset validator (split integrity, gold IDs exist, 3 styles per intent); hidden-test lock test.
- **Offline E2E (Playwright):** network blocked at browser level → landing loads, ask returns cited answer, eval page renders. Plus manual airplane-mode run for the video.
- **Answer quality:** manual pass-rate scoring per PRD rules on dev (correct = supported + answered + right style); gold-removed sanity check.

## 10. Risks & mitigations

| Risk | Mitigation |
|---|---|
| 4 GB VRAM: Qwen3 4B + BGE-M3 cannot both sit on GPU | Hardware allocation §4.6: LLM on GPU, query embedding on CPU, ingest batch on GPU with LLM unloaded; `num_ctx=4096` + context budget prevents spill |
| CPU embedding of full corpus slow | Corpus subset scope; batch encode once, cache `.npy`; progress bar in ingest |
| Supabase docs licence ambiguity | Verify at pinned commit Day 1; if unclear, switch corpus (e.g. another Apache/MIT docs set) before writing questions |
| Small model writes weak Hindi | Style-locked prompt, temp 0.2; measured as G2, reported honestly; retrieval parity is the headline, generation is secondary |
| Model answers from memory of popular docs | Gold-removed sanity check; refusal gate; citations required for every claim |
| 30 intents = small sample | Call it a small controlled study everywhere (PRD rule); raw counts always shown next to percentages |
| UI polish eats eval time | UI shell Days 1–2 on sample data, hard stop; Days 3–6 belong to retrieval/eval; polish only Day 8 |
| Scope creep (accounts, more languages, cloud) | Non-goals locked in §0; new ideas go to a `docs/LATER.md`, not into v1 |

## 11. Definition of done (v1 release)

1. One command reproduces the results table from a clean checkout (+ model downloads).
2. README opens with the results table (per style, raw counts), then setup, failures, limits.
3. Landing + dashboard live locally, fully offline, no sample data, no invented numbers.
4. Hidden test run exactly once, reported even if worse.
5. Offline test passed with network blocked; RAM/disk/latency recorded.
6. 1-minute video: same question in English, Hindi, Hinglish — Wi-Fi off — same cited section.
7. EXPERIMENTS.md shows every fix kept/rejected with numbers.

## 12. What this project proves (portfolio positioning)

- **Applied AI engineering:** hybrid retrieval, reranking, refusal design, streaming cited answers — built directly, no framework hiding the mechanics.
- **Eval discipline:** frozen spec, hidden test set, parity metrics, failure taxonomy, keep/reject rules. This is the differentiator most RAG portfolios lack.
- **Multilingual + offline constraints:** real Indian-user problem (Hinglish), zero-cost local models, honest limits.
- Interview story: *"I measured whether Hinglish questions retrieve worse than English, found X, fixed Y, and here are the numbers — including the fix I rejected."*

---

## 13. Decisions needed from Shivam before Day 1 (defaults already set)

1. ~~Laptop RAM / GPU?~~ **Resolved 15 Dec: 16 GB RAM, RTX 2050 4 GB VRAM → Qwen3 4B confirmed, allocation in §4.6.**
2. **Corpus = Supabase docs subset (Auth/Database/Storage/Edge Functions)?** Default: yes, licence verified Day 1.
3. **Name TriQuery + repo `multilingual-offline-rag`?** Default: yes.
4. **Start order:** Day 1 as above (spec freeze + licence + snapshot + landing shell), or UI-first sprint (landing + dashboard on sample data) before data work? Default: Day 1 as planned — rules frozen before anything can bias them.
