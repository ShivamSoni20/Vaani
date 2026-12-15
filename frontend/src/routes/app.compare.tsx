import { createFileRoute } from "@tanstack/react-router";
import { Check, Target, X } from "lucide-react";

import {
  PageHeader,
  SectionPath,
  StyleChip,
  StyledText,
  tone,
} from "@/components/triquery/primitives";
import { pageHead } from "@/lib/head";
import {
  STYLES,
  STYLE_LABEL,
  compareIntents,
  getSection,
  type CompareIntent,
} from "@/lib/sampleData";
import { parityOf } from "@/lib/triquery";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/app/compare")({
  validateSearch: (search: Record<string, unknown>): { intent?: string } => {
    const intent = search["intent"];
    return typeof intent === "string" ? { intent } : {};
  },
  head: () =>
    pageHead(
      "Compare 3 Styles",
      "One intent asked in English, Hindi and Hinglish, with the top-5 sections each style retrieves.",
    ),
  component: ComparePage,
});

function ParityBadge({ item }: { item: CompareIntent }) {
  const parity = parityOf(item.intent.gold, item.top5);
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium",
        parity.ok
          ? "border-success/30 bg-success/10 text-success"
          : "border-destructive/30 bg-destructive/10 text-destructive",
      )}
    >
      {parity.ok ? (
        <Check className="size-3.5" aria-hidden="true" />
      ) : (
        <X className="size-3.5" aria-hidden="true" />
      )}
      {parity.label.replace(" ✓", "")}
    </span>
  );
}

function ComparePage() {
  const search = Route.useSearch();
  const navigate = Route.useNavigate();
  const fallback = compareIntents[0];
  const current = compareIntents.find((c) => c.intent.id === search.intent) ?? fallback;
  if (!current) return null;
  const gold = getSection(current.intent.gold);

  return (
    <>
      <PageHeader
        title="Compare 3 Styles"
        description="The same intent, asked three ways. Parity holds when the gold section is in the top-5 for every style."
      />

      <div role="tablist" aria-label="Intent" className="grid gap-3 md:grid-cols-3">
        {compareIntents.map((item) => {
          const selected = item.intent.id === current.intent.id;
          return (
            <button
              key={item.intent.id}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => navigate({ to: ".", search: { intent: item.intent.id } })}
              className={cn(
                "panel flex flex-col items-start gap-3 p-4 text-left transition-colors",
                selected ? "border-foreground/40" : "shadow-none hover:bg-accent/50",
              )}
            >
              <span className="font-mono text-xs text-muted-foreground">{item.intent.id}</span>
              <span className="text-base font-semibold text-foreground">{item.title}</span>
              <ParityBadge item={item} />
            </button>
          );
        })}
      </div>

      <div className="panel mt-6 flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
        <span className="inline-flex items-center gap-2 text-sm font-medium text-foreground">
          <Target className="size-4" aria-hidden="true" />
          Gold section
        </span>
        <SectionPath path={gold.path} />
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        {STYLES.map((s) => {
          const top = current.top5[s];
          const found = top.includes(current.intent.gold);
          return (
            <section
              key={s}
              aria-label={STYLE_LABEL[s]}
              className={cn("panel overflow-hidden border-t-4", tone[s].top)}
            >
              <div className="border-b border-border p-5">
                <StyleChip style={s} />
                <p
                  className={cn(
                    "mt-3 font-medium text-foreground",
                    s === "hi" ? "text-2xl" : "text-lg",
                  )}
                >
                  <StyledText style={s}>{current.intent.questions[s]}</StyledText>
                </p>
              </div>
              <ol className="divide-y divide-border">
                {top.map((id, i) => {
                  const isGold = id === current.intent.gold;
                  return (
                    <li
                      key={id}
                      className={cn(
                        "grid grid-cols-[1.5rem_minmax(0,1fr)_auto] items-start gap-3 px-5 py-3",
                        isGold && tone[s].soft,
                      )}
                    >
                      <span className="font-mono text-xs leading-6 text-muted-foreground">
                        {i + 1}
                      </span>
                      <SectionPath path={getSection(id).path} />
                      {isGold && (
                        <span
                          className={cn(
                            "inline-flex items-center gap-1 text-xs font-medium",
                            tone[s].text,
                          )}
                        >
                          <Target className="size-3.5" aria-hidden="true" />
                          Gold
                        </span>
                      )}
                    </li>
                  );
                })}
              </ol>
              <p
                className={cn(
                  "flex items-center gap-2 border-t border-border px-5 py-3 text-sm",
                  found
                    ? "text-muted-foreground"
                    : "bg-destructive/10 font-medium text-destructive",
                )}
              >
                {found ? (
                  <>
                    <Check className="size-4 text-success" aria-hidden="true" />
                    Gold section at rank {top.indexOf(current.intent.gold) + 1}
                  </>
                ) : (
                  <>
                    <X className="size-4" aria-hidden="true" />
                    Gold section not in the top-5
                  </>
                )}
              </p>
            </section>
          );
        })}
      </div>
    </>
  );
}
