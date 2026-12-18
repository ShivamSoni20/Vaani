import { createFileRoute } from "@tanstack/react-router";
import { ChevronDown, FilterX, Target } from "lucide-react";
import { Fragment, useState } from "react";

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
import {
  PROBLEM_CODES,
  STYLES,
  STYLE_LABEL,
  failures,
  getSection,
  problemCodes,
  type ProblemCode,
  type Style,
} from "@/lib/sampleData";
import { cn } from "@/lib/utils";

type FailureSearch = { code?: ProblemCode; style?: Style };

export const Route = createFileRoute("/app/failures")({
  validateSearch: (search: Record<string, unknown>): FailureSearch => {
    const out: FailureSearch = {};
    const code = PROBLEM_CODES.find((c) => c === search["code"]);
    const style = STYLES.find((s) => s === search["style"]);
    if (code) out.code = code;
    if (style) out.style = style;
    return out;
  },
  head: () =>
    pageHead(
      "Failures",
      "Every recorded failure, tagged with a problem code and style, with the gold section next to what was retrieved.",
    ),
  component: FailuresPage,
});

const chip = (active: boolean) =>
  cn(
    "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm transition-colors",
    active
      ? "border-foreground bg-foreground text-background"
      : "border-border bg-card text-foreground hover:bg-accent",
  );

function FailuresPage() {
  const search: FailureSearch = Route.useSearch();
  const navigate = Route.useNavigate();
  const [open, setOpen] = useState<string | null>(null);

  const set = (code: ProblemCode | undefined, style: Style | undefined) => {
    const next: FailureSearch = {};
    if (code) next.code = code;
    if (style) next.style = style;
    void navigate({ to: ".", search: next });
  };

  const rows = failures.filter(
    (f) => (!search.code || f.code === search.code) && (!search.style || f.style === search.style),
  );

  return (
    <>
      <PageHeader
        title="Failures"
        description="Each row is one question that went wrong, and why. Open a row to see the gold section beside what was retrieved."
      />

      <div className="panel space-y-4 p-4">
        <div>
          <p className="mb-2 text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Problem code
          </p>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by problem code">
            <button
              type="button"
              aria-pressed={!search.code}
              onClick={() => set(undefined, search.style)}
              className={chip(!search.code)}
            >
              All
            </button>
            {PROBLEM_CODES.map((c) => (
              <button
                key={c}
                type="button"
                aria-pressed={search.code === c}
                title={problemCodes[c]}
                onClick={() => set(search.code === c ? undefined : c, search.style)}
                className={cn(chip(search.code === c), "font-mono")}
              >
                {c}
              </button>
            ))}
          </div>
          {search.code && (
            <p className="mt-2 text-sm text-muted-foreground">
              <span className="font-mono text-foreground">{search.code}</span> ·{" "}
              {problemCodes[search.code]}
            </p>
          )}
        </div>
        <div>
          <p className="mb-2 text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Style
          </p>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by style">
            <button
              type="button"
              aria-pressed={!search.style}
              onClick={() => set(search.code, undefined)}
              className={chip(!search.style)}
            >
              All
            </button>
            {STYLES.map((s) => (
              <button
                key={s}
                type="button"
                aria-pressed={search.style === s}
                onClick={() => set(search.code, search.style === s ? undefined : s)}
                className={chip(search.style === s)}
              >
                {STYLE_LABEL[s]}
              </button>
            ))}
          </div>
        </div>
      </div>

      <p className="mt-4 text-sm text-muted-foreground" aria-live="polite">
        Showing {rows.length} of {failures.length} failures
      </p>

      {rows.length === 0 ? (
        <div className="mt-3 rounded-2xl border border-dashed border-border bg-card/60 p-10 text-center">
          <span className="mx-auto grid size-10 place-items-center rounded-full bg-secondary text-muted-foreground">
            <FilterX className="size-5" aria-hidden="true" />
          </span>
          <p className="mt-4 font-semibold text-foreground">No failures match these filters</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Try a different problem code or style.
          </p>
          <Button
            variant="outline"
            className="mt-4 bg-card shadow-none"
            onClick={() => set(undefined, undefined)}
          >
            Clear filters
          </Button>
        </div>
      ) : (
        <div className="panel mt-3 overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-16">ID</TableHead>
                <TableHead className="w-20">Code</TableHead>
                <TableHead className="w-28">Style</TableHead>
                <TableHead>Question</TableHead>
                <TableHead className="w-32">Intent</TableHead>
                <TableHead className="w-12">
                  <span className="sr-only">Details</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((f) => {
                const expanded = open === f.id;
                const gold = f.gold ? getSection(f.gold) : null;
                return (
                  <Fragment key={f.id}>
                    <TableRow className={cn(expanded && "bg-accent/40")}>
                      <TableCell className="font-mono text-xs text-muted-foreground">
                        {f.id}
                      </TableCell>
                      <TableCell>
                        <span
                          title={problemCodes[f.code]}
                          className="rounded-md border border-border bg-secondary px-1.5 py-0.5 font-mono text-xs text-foreground"
                        >
                          {f.code}
                        </span>
                      </TableCell>
                      <TableCell>
                        <StyleChip style={f.style} short />
                      </TableCell>
                      <TableCell className="min-w-64">
                        <StyledText
                          style={f.style}
                          className={cn("text-foreground", f.style === "hi" && "text-base")}
                        >
                          {f.query}
                        </StyledText>
                      </TableCell>
                      <TableCell className="whitespace-nowrap font-mono text-xs text-muted-foreground">
                        {f.intentId}
                      </TableCell>
                      <TableCell>
                        <Button
                          variant="ghost"
                          size="icon"
                          aria-expanded={expanded}
                          aria-label={`${expanded ? "Hide" : "Show"} details for ${f.id}`}
                          onClick={() => setOpen(expanded ? null : f.id)}
                        >
                          <ChevronDown
                            className={cn("transition-transform", expanded && "rotate-180")}
                          />
                        </Button>
                      </TableCell>
                    </TableRow>
                    {expanded && (
                      <TableRow className="hover:bg-transparent">
                        <TableCell colSpan={6} className="bg-background p-0">
                          <div className="grid gap-4 p-5 md:grid-cols-2">
                            <div className="rounded-xl border border-border bg-card p-4">
                              <p className="inline-flex items-center gap-1.5 text-xs font-medium uppercase tracking-wider text-muted-foreground">
                                <Target className="size-3.5" aria-hidden="true" />
                                Gold section
                              </p>
                              {gold ? (
                                <>
                                  <SectionPath path={gold.path} className="mt-2" />
                                  <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                                    {gold.snippet}
                                  </p>
                                </>
                              ) : (
                                <p className="mt-2 text-sm text-muted-foreground">
                                  None. The docs don’t cover this, so the right answer was a
                                  refusal.
                                </p>
                              )}
                              <p className="mt-4 border-t border-border pt-3 text-sm leading-relaxed text-foreground">
                                <span className="font-mono text-xs text-muted-foreground">
                                  {f.code} ·{" "}
                                </span>
                                {problemCodes[f.code]}. {f.note}
                              </p>
                            </div>
                            <div className="rounded-xl border border-border bg-card p-4">
                              <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                                Retrieved top-5
                              </p>
                              <ol className="mt-2 space-y-1.5">
                                {f.retrieved.map((id, i) => (
                                  <li
                                    key={id}
                                    className={cn(
                                      "grid grid-cols-[1.25rem_minmax(0,1fr)_auto] items-start gap-2 rounded-lg px-2 py-1",
                                      id === f.gold && "bg-success/10",
                                    )}
                                  >
                                    <span className="font-mono text-xs leading-6 text-muted-foreground">
                                      {i + 1}
                                    </span>
                                    <SectionPath path={getSection(id).path} />
                                    {id === f.gold && (
                                      <span className="text-xs font-medium leading-6 text-success">
                                        Gold
                                      </span>
                                    )}
                                  </li>
                                ))}
                              </ol>
                            </div>
                          </div>
                        </TableCell>
                      </TableRow>
                    )}
                  </Fragment>
                );
              })}
            </TableBody>
          </Table>
        </div>
      )}
    </>
  );
}
