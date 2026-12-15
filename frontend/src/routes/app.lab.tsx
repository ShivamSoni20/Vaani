import { createFileRoute } from "@tanstack/react-router";
import { SearchX } from "lucide-react";
import { useEffect, useState } from "react";

import { PageHeader, SectionPath, StyleChip, StyledText } from "@/components/triquery/primitives";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { pageHead } from "@/lib/head";
import { labPresets } from "@/lib/sampleData";
import { detectStyle } from "@/lib/triquery";
import { cn } from "@/lib/utils";

type LabSearch = { q?: string; view?: "list" };

export const Route = createFileRoute("/app/lab")({
  validateSearch: (search: Record<string, unknown>): LabSearch => {
    const out: LabSearch = {};
    const q = search["q"];
    if (typeof q === "string" && q.trim()) out.q = q;
    if (search["view"] === "list") out.view = "list";
    return out;
  },
  head: () =>
    pageHead(
      "Retrieval Lab",
      "Compare keyword, dense and hybrid rankings side by side for any query.",
    ),
  component: LabPage,
});

const DEFAULT_QUERY = labPresets[2]?.query ?? "";

function LabPage() {
  const search = Route.useSearch();
  const navigate = Route.useNavigate();
  const query = search.q ?? DEFAULT_QUERY;
  const listView = search.view === "list";
  const [draft, setDraft] = useState(query);
  useEffect(() => setDraft(query), [query]);

  const style = detectStyle(query);

  const go = (q: string, list: boolean) => {
    const next: LabSearch = {};
    if (q.trim()) next.q = q.trim();
    if (list) next.view = "list";
    void navigate({ to: ".", search: next });
  };

  return (
    <>
      <PageHeader
        title="Retrieval Lab"
        description="Compare retrieval methods once dense and hybrid indexes are available."
      />

      <form
        className="panel p-4"
        onSubmit={(e) => {
          e.preventDefault();
          go(draft, listView);
        }}
      >
        <label htmlFor="lab-query" className="text-sm font-medium text-foreground">
          Query
        </label>
        <div className="mt-2 flex flex-col gap-2 sm:flex-row">
          <input
            id="lab-query"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            className="h-11 min-w-0 flex-1 rounded-lg border border-input bg-background px-3 text-base text-foreground"
            placeholder="Type a query in any style"
          />
          <Button type="submit" className="h-11 px-6">
            Rank
          </Button>
        </div>
        <ul className="mt-3 flex flex-wrap gap-2">
          {labPresets.map((p) => (
            <li key={p.query}>
              <button
                type="button"
                onClick={() => go(p.query, listView)}
                className="inline-flex items-center gap-2 rounded-full border border-border bg-background px-3 py-1 text-sm text-foreground hover:bg-accent"
              >
                <StyleChip style={p.style} short className="border-0 bg-transparent px-0" />
                <StyledText style={p.style}>{p.query}</StyledText>
              </button>
            </li>
          ))}
        </ul>
      </form>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <p className="flex min-w-0 flex-wrap items-center gap-2 text-sm text-muted-foreground">
          Ranking for
          <StyledText
            style={style}
            className={cn("font-medium text-foreground", style === "hi" && "text-lg")}
          >
            {query || "—"}
          </StyledText>
          <StyleChip style={style} short />
        </p>
        <div
          role="radiogroup"
          aria-label="View"
          className="inline-flex rounded-lg border border-border bg-secondary p-0.5"
        >
          {[
            { label: "Columns", list: false },
            { label: "Top-20 list", list: true },
          ].map((v) => (
            <button
              key={v.label}
              type="button"
              role="radio"
              aria-checked={listView === v.list}
              onClick={() => go(query, v.list)}
              className={cn(
                "rounded-md px-3 py-1 text-sm transition-colors",
                listView === v.list
                  ? "bg-card font-medium text-foreground shadow-soft"
                  : "text-muted-foreground hover:text-foreground",
              )}
            >
              {v.label}
            </button>
          ))}
        </div>
      </div>

      <div className="panel mt-4 p-8 text-center">
        <p className="font-medium">Retrieval Lab is not wired to the index yet.</p>
        <p className="mt-2 text-sm text-muted-foreground">
          The BM25 API is available on Ask. Dense and hybrid comparisons are planned for Phase 4.
        </p>
      </div>
    </>
  );
}
