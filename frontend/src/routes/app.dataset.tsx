import { createFileRoute } from "@tanstack/react-router";
import { EyeOff } from "lucide-react";

import {
  PageHeader,
  SectionPath,
  StyleChip,
  StyledText,
  tone,
} from "@/components/triquery/primitives";
import { pageHead } from "@/lib/head";
import { STYLES, STYLE_LABEL, datasetStats, devIntents, getSection } from "@/lib/sampleData";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/dataset")({
  head: () =>
    pageHead(
      "Dataset",
      "The study's intents and questions: counts per style, the dev and test split, and the dev intent list.",
    ),
  component: DatasetPage,
});

function Stat({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="panel p-5">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className="mt-2 font-mono text-3xl font-semibold tracking-tight text-foreground">
        {value}
      </p>
      <p className="mt-1 text-xs text-muted-foreground">{hint}</p>
    </div>
  );
}

function DatasetPage() {
  const devPct = (datasetStats.dev / datasetStats.intents) * 100;
  return (
    <>
      <PageHeader
        title="Dataset"
        description="Every intent is one thing a person wants to do, written three ways. The system is tuned on dev intents only."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat
          label="Intents"
          value={String(datasetStats.intents)}
          hint="Distinct things people want to do"
        />
        <Stat
          label="Queries"
          value={String(datasetStats.queries)}
          hint="Each intent in three styles"
        />
        <div className="panel p-5">
          <p className="text-sm text-muted-foreground">Queries per style</p>
          <dl className="mt-3 space-y-2">
            {STYLES.map((s) => (
              <div key={s} className="flex items-center justify-between gap-3">
                <dt className="inline-flex items-center gap-2 text-sm text-foreground">
                  <span className={cn("size-2 rounded-full", tone[s].bg)} aria-hidden="true" />
                  {STYLE_LABEL[s]}
                </dt>
                <dd className="font-mono text-sm font-medium text-foreground">
                  {datasetStats.perStyle[s]}
                </dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="panel p-5">
          <p className="text-sm text-muted-foreground">Dev / test split</p>
          <p className="mt-2 font-mono text-3xl font-semibold tracking-tight text-foreground">
            {datasetStats.dev} <span className="text-muted-foreground">/</span> {datasetStats.test}
          </p>
          <div className="mt-3 flex h-2 gap-0.5 overflow-hidden rounded-full" aria-hidden="true">
            <span className="rounded-full bg-foreground" style={{ width: `${devPct}%` }} />
            <span className="flex-1 rounded-full bg-foreground/25" />
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            Plus {datasetStats.refusalProbes} refusal probes the docs can’t answer
          </p>
        </div>
      </div>

      <div className="mt-4 flex items-start gap-3 rounded-2xl border border-dashed border-border bg-card/60 p-4">
        <span className="grid size-9 shrink-0 place-items-center rounded-full bg-secondary text-muted-foreground">
          <EyeOff className="size-4" aria-hidden="true" />
        </span>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-foreground">
            Hidden test questions are never shown
          </p>
          <p className="mt-0.5 text-sm text-muted-foreground">
            The {datasetStats.test} test intents stay out of this dashboard entirely, so nothing
            here can be tuned against them.
          </p>
        </div>
      </div>

      <h2 className="mb-3 mt-8 text-base font-semibold text-foreground">
        Dev intents{" "}
        <span className="font-mono text-sm font-normal text-muted-foreground">
          {devIntents.length}
        </span>
      </h2>
      <ul className="grid gap-3 lg:grid-cols-2">
        {devIntents.map((intent) => (
          <li key={intent.id} className="panel p-5 shadow-none">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <span className="font-mono text-xs text-muted-foreground">{intent.id}</span>
              <span className="rounded-md border border-border bg-secondary px-1.5 py-0.5 text-xs text-foreground">
                {intent.area}
              </span>
              <SectionPath path={getSection(intent.gold).path} className="text-xs" />
            </div>
            <dl className="mt-4 space-y-2.5">
              {STYLES.map((s) => (
                <div
                  key={s}
                  className="grid grid-cols-[4.75rem_minmax(0,1fr)] items-baseline gap-3"
                >
                  <dt>
                    <StyleChip style={s} short />
                  </dt>
                  <dd className={cn("text-foreground", s === "hi" ? "text-lg" : "text-sm")}>
                    <StyledText style={s}>{intent.questions[s]}</StyledText>
                  </dd>
                </div>
              ))}
            </dl>
          </li>
        ))}
      </ul>
    </>
  );
}
