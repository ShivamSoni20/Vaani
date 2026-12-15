import { createFileRoute } from "@tanstack/react-router";
import { Check, TriangleAlert } from "lucide-react";

import { PageHeader, SampleBadge, StyleChip, tone } from "@/components/triquery/primitives";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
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
  STYLES,
  STYLE_LABEL,
  defaultEvalRun,
  evalRuns,
  type Count,
  type StyleMetrics,
} from "@/lib/sampleData";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/evals")({
  validateSearch: (search: Record<string, unknown>): { run?: string } => {
    const run = search["run"];
    return typeof run === "string" ? { run } : {};
  },
  head: () =>
    pageHead(
      "Eval Results",
      "Recall, MRR, answer and refusal pass rates per style, with the parity-failure count against its threshold.",
    ),
  component: EvalsPage,
});

const METRICS: { key: keyof StyleMetrics; label: string }[] = [
  { key: "recall1", label: "Recall@1" },
  { key: "recall5", label: "Recall@5" },
  { key: "mrr", label: "MRR" },
  { key: "answerPass", label: "Answer pass" },
  { key: "refusalPass", label: "Refusal pass" },
];

const ratio = (v: number | Count) => (typeof v === "number" ? v : v.pass / v.total);

function EvalsPage() {
  const search = Route.useSearch();
  const navigate = Route.useNavigate();
  const run = evalRuns.find((r) => r.id === search.run) ?? defaultEvalRun;
  const within = run.parityFailures <= run.parityThreshold;
  const scale = Math.max(run.parityFailures, run.parityThreshold * 2, 1);

  return (
    <>
      <PageHeader
        title="Eval Results"
        description="How each style scores on the dev set. Every number on this page is a placeholder, not a measurement."
      >
        <div className="flex items-center gap-2">
          <label htmlFor="run-select" className="text-sm text-muted-foreground">
            Run
          </label>
          <Select
            value={run.id}
            onValueChange={(id) => void navigate({ to: ".", search: { run: id } })}
          >
            <SelectTrigger id="run-select" className="w-64 bg-card">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {evalRuns.map((r) => (
                <SelectItem key={r.id} value={r.id}>
                  {r.label} · {r.method}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </PageHeader>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_20rem]">
        <section className="panel overflow-hidden" aria-label="Metrics per style">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-5 py-3">
            <h2 className="text-sm font-semibold text-foreground">
              {run.label} <span className="font-normal text-muted-foreground">· {run.method}</span>
            </h2>
            <SampleBadge />
          </div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Style</TableHead>
                {METRICS.map((mt) => (
                  <TableHead key={mt.key} className="whitespace-nowrap text-right">
                    {mt.label}
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {STYLES.map((s) => (
                <TableRow key={s}>
                  <TableCell>
                    <StyleChip style={s} />
                  </TableCell>
                  {METRICS.map((mt) => {
                    const v = run.metrics[s][mt.key];
                    return (
                      <TableCell
                        key={mt.key}
                        className="whitespace-nowrap text-right font-mono text-sm"
                      >
                        {typeof v === "number" ? (
                          v.toFixed(2)
                        ) : (
                          <>
                            {v.pass}/{v.total}
                            <span className="ml-2 text-xs text-muted-foreground">
                              {Math.round(ratio(v) * 100)}%
                            </span>
                          </>
                        )}
                      </TableCell>
                    );
                  })}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </section>

        <section className="panel p-5" aria-label="Parity failures">
          <h2 className="text-sm font-semibold text-foreground">Parity failures</h2>
          <p className="mt-3 flex items-baseline gap-2">
            <span className="font-mono text-4xl font-semibold tracking-tight text-foreground">
              {run.parityFailures}
            </span>
            <span className="text-sm text-muted-foreground">of {run.intents} intents</span>
          </p>
          <div className="relative mt-5 h-2 rounded-full bg-secondary" aria-hidden="true">
            <span
              className={cn("block h-full rounded-full", within ? "bg-success" : "bg-destructive")}
              style={{ width: `${Math.min((run.parityFailures / scale) * 100, 100)}%` }}
            />
            <span
              className="absolute -top-1.5 h-5 w-0.5 rounded-full bg-foreground"
              style={{ left: `${(run.parityThreshold / scale) * 100}%` }}
            />
          </div>
          <p className="mt-2 font-mono text-xs text-muted-foreground">
            threshold: at most {run.parityThreshold}
          </p>
          <p
            className={cn(
              "mt-4 inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-xs font-medium",
              within
                ? "border-success/30 bg-success/10 text-success"
                : "border-destructive/30 bg-destructive/10 text-destructive",
            )}
          >
            {within ? (
              <Check className="size-3.5" aria-hidden="true" />
            ) : (
              <TriangleAlert className="size-3.5" aria-hidden="true" />
            )}
            {within ? "Within threshold" : "Over threshold"}
          </p>
        </section>
      </div>

      <section className="panel mt-4 p-5" aria-label="Metrics chart">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-foreground">By metric and style</h2>
          <ul className="flex flex-wrap gap-4 text-xs text-muted-foreground">
            {STYLES.map((s) => (
              <li key={s} className="inline-flex items-center gap-1.5">
                <span className={cn("size-2.5 rounded-sm", tone[s].bg)} aria-hidden="true" />
                {STYLE_LABEL[s]}
              </li>
            ))}
          </ul>
        </div>
        <div className="mt-2 overflow-x-auto pt-6">
          <div className="min-w-[34rem]">
            <div className="relative h-56">
              {[0, 25, 50, 75, 100].map((tick) => (
                <div
                  key={tick}
                  className="absolute inset-x-0 flex items-center gap-2"
                  style={{ bottom: `${tick}%` }}
                  aria-hidden="true"
                >
                  <span className="w-8 translate-y-1/2 text-right font-mono text-[0.65rem] text-muted-foreground">
                    {tick}%
                  </span>
                  <span className="h-px flex-1 translate-y-1/2 bg-border" />
                </div>
              ))}
              <div className="absolute inset-y-0 left-10 right-0 grid grid-cols-5 gap-4">
                {METRICS.map((mt) => (
                  <div
                    key={mt.key}
                    role="img"
                    aria-label={`${mt.label}: ${STYLES.map((s) => `${STYLE_LABEL[s]} ${Math.round(ratio(run.metrics[s][mt.key]) * 100)}%`).join(", ")}`}
                    className="flex h-full items-end justify-center gap-1.5"
                  >
                    {STYLES.map((s) => {
                      const pct = Math.round(ratio(run.metrics[s][mt.key]) * 100);
                      return (
                        <div key={s} className="flex h-full w-8 flex-col justify-end">
                          <span className="mb-1 text-center font-mono text-[0.65rem] text-muted-foreground">
                            {pct}
                          </span>
                          <span
                            className={cn(
                              "rounded-t-md transition-[height] duration-300",
                              tone[s].bg,
                            )}
                            style={{ height: `${Math.max(pct, 1)}%` }}
                          />
                        </div>
                      );
                    })}
                  </div>
                ))}
              </div>
            </div>
            <div className="ml-10 mt-2 grid grid-cols-5 gap-4 text-center text-xs text-muted-foreground">
              {METRICS.map((mt) => (
                <span key={mt.key}>{mt.label}</span>
              ))}
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
