import { createFileRoute } from "@tanstack/react-router";
import { CornerDownLeft } from "lucide-react";
import { useRef, useState } from "react";

import { PageHeader, SectionPath, StyleChip, StyledText } from "@/components/triquery/primitives";
import { Button } from "@/components/ui/button";
import { type Style } from "@/lib/sampleData";
import { detectStyle } from "@/lib/triquery";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/")({ component: AskPage });

type Result = {
  section_id: string;
  heading_path: string;
  snippet: string;
  score: number;
  source_url: string;
};
type SearchResponse = { query: string; method: "bm25"; latency_ms: number; results: Result[] };

const examples: { style: Style; query: string }[] = [
  { style: "en", query: "how do I reset a user's password" },
  { style: "hi", query: "यूज़र का पासवर्ड कैसे रीसेट करूँ?" },
  { style: "hing", query: "user ka password reset kaise karu?" },
];

function AskPage() {
  const input = useRef<HTMLTextAreaElement>(null);
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [detectMs, setDetectMs] = useState<number | null>(null);
  const style = detectStyle(query);

  async function search(value = query) {
    if (!value.trim()) return;
    setQuery(value);
    setError("");
    const detectStarted = performance.now();
    detectStyle(value.trim());
    setDetectMs(performance.now() - detectStarted);
    setLoading(true);
    try {
      const response = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: value.trim(), method: "bm25", k: 5 }),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(body?.detail ?? `Search failed (${response.status})`);
      }
      setResult((await response.json()) as SearchResponse);
    } catch (cause) {
      setResult(null);
      setError(cause instanceof Error ? cause.message : "Could not reach the local backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Ask"
        description="Search the local English documentation index with BM25. Answers and model generation arrive in Phase 6."
      />
      <section className="panel p-5">
        <label htmlFor="ask-query" className="text-sm font-medium">
          Your question
        </label>
        <textarea
          ref={input}
          id="ask-query"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if ((event.metaKey || event.ctrlKey) && event.key === "Enter") void search();
          }}
          rows={3}
          className="mt-2 w-full resize-y rounded-lg border border-input bg-background p-3 text-base focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          placeholder="Ask in English, हिन्दी, or Hinglish"
        />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            Detected style <StyleChip style={style} short />
            <span className="hidden sm:inline">· BM25 keyword search</span>
          </div>
          <Button onClick={() => void search()} disabled={!query.trim() || loading}>
            {loading ? (
              "Searching…"
            ) : (
              <>
                Search <CornerDownLeft className="ml-2 size-4" aria-hidden="true" />
              </>
            )}
          </Button>
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-border pt-4">
          <span className="mr-1 text-xs font-medium text-muted-foreground">Method</span>
          <button
            type="button"
            aria-pressed="true"
            className="rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground"
          >
            BM25
          </button>
          <button
            type="button"
            disabled
            title="Available in Phase 4"
            className="cursor-not-allowed rounded-md border border-border px-3 py-1.5 text-xs text-muted-foreground opacity-60"
          >
            Dense · Phase 4
          </button>
          <button
            type="button"
            disabled
            title="Available in Phase 4"
            className="cursor-not-allowed rounded-md border border-border px-3 py-1.5 text-xs text-muted-foreground opacity-60"
          >
            Hybrid · Phase 4
          </button>
          <span className="ml-2 text-xs text-muted-foreground">Optional:</span>
          <button
            type="button"
            disabled
            className="cursor-not-allowed rounded-md border border-border px-2.5 py-1.5 text-xs text-muted-foreground opacity-60"
          >
            + Rerank
          </button>
          <button
            type="button"
            disabled
            className="cursor-not-allowed rounded-md border border-border px-2.5 py-1.5 text-xs text-muted-foreground opacity-60"
          >
            + Translate
          </button>
          <span className="basis-full text-xs text-muted-foreground sm:basis-auto">
            Rerank and translation only if failure data justifies it.
          </span>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          {examples.map((example) => (
            <button
              key={example.style}
              type="button"
              onClick={() => {
                setQuery(example.query);
                void search(example.query);
              }}
              className="rounded-full border border-border px-3 py-1.5 text-left text-sm hover:bg-accent"
            >
              <StyleChip
                style={example.style}
                short
                className="mr-2 border-0 bg-transparent px-0"
              />
              <StyledText style={example.style}>{example.query}</StyledText>
            </button>
          ))}
        </div>
      </section>
      {error && (
        <p role="alert" className="rounded-xl border border-destructive/30 p-4 text-sm">
          {error}. Start the local backend and corpus index, then retry.
        </p>
      )}
      {result && (
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_20rem]">
          <section className="panel p-5">
            <h2 className="font-semibold">
              Top retrieved section — answer generation arrives in Phase 6
            </h2>
            {result.results[0] ? (
              <div className="mt-4 rounded-lg border border-border p-4">
                <SectionPath path={result.results[0].heading_path.split(" / ")} />
                <p className="mt-3 text-sm leading-relaxed">{result.results[0].snippet}</p>
                <a
                  className="mt-3 inline-block text-sm text-primary underline"
                  href={result.results[0].source_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  [1] Open cited source section
                </a>
              </div>
            ) : (
              <p className="mt-4 rounded-lg bg-secondary p-4 text-sm text-muted-foreground">
                No sections matched — keyword search cannot bridge Devanagari to English docs. Dense
                search arrives in Phase 4.
              </p>
            )}
          </section>
          <section className="panel p-5">
            <h2 className="font-semibold">Top 5 retrieved sections</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              BM25 results for <StyledText style={style}>{result.query}</StyledText>
            </p>
            {result.results.length ? (
              <ol className="mt-4 space-y-3">
                {result.results.map((row, index) => (
                  <li key={row.section_id} className="rounded-lg border border-border p-4">
                    <div className="flex items-start justify-between gap-3">
                      <SectionPath path={row.heading_path.split(" / ")} />
                      <span className="shrink-0 text-right">
                        <span className="block font-mono text-xs">{row.score.toFixed(3)}</span>
                        <span className="text-[10px] text-muted-foreground">BM25 score</span>
                      </span>
                    </div>
                    <p className="mt-2 text-sm text-muted-foreground">{row.snippet}</p>
                    <a
                      className="mt-2 inline-block text-xs text-primary underline"
                      href={row.source_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open source section {index + 1}
                    </a>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="mt-5 rounded-lg bg-secondary p-4 text-sm text-muted-foreground">
                No sections matched — keyword search cannot bridge Devanagari to English docs. Dense
                search arrives in Phase 4.
              </p>
            )}
          </section>
          <aside className="panel p-5 lg:col-span-2">
            <h2 className="font-semibold">Search details</h2>
            <dl className="mt-4 space-y-3 text-sm">
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Method</dt>
                <dd>BM25</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Results</dt>
                <dd>{result.results.length}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Style detect</dt>
                <dd>{detectMs === null ? "—" : `${detectMs.toFixed(2)} ms`}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">API retrieval</dt>
                <dd>{result.latency_ms.toFixed(1)} ms</dd>
              </div>
            </dl>
            <p className="mt-5 border-t border-border pt-4 text-xs text-muted-foreground">
              The citation contains the retrieved section snippet. TriQuery does not generate an
              answer in this phase.
            </p>
          </aside>
        </div>
      )}
    </div>
  );
}
