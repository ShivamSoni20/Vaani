import { ChevronRight, FlaskConical } from "lucide-react";
import type { ReactNode } from "react";

import { SAMPLE_BADGE_TEXT, STYLE_LABEL, STYLE_SHORT, type Style } from "@/lib/sampleData";
import { cn } from "@/lib/utils";

/** Language colour coding, used for chips, columns and chart bars everywhere. */
export const tone: Record<
  Style,
  {
    text: string;
    bg: string;
    soft: string;
    border: string;
    barSoft: string;
    top: string;
    tab: string;
  }
> = {
  en: {
    text: "text-en-ink",
    bg: "bg-en",
    soft: "bg-en/10",
    border: "border-en/30",
    barSoft: "bg-en/35",
    top: "border-t-en",
    tab: "data-[state=active]:border-en/40 data-[state=active]:bg-en/10 data-[state=active]:text-en-ink",
  },
  hi: {
    text: "text-hi-ink",
    bg: "bg-hi",
    soft: "bg-hi/10",
    border: "border-hi/30",
    barSoft: "bg-hi/35",
    top: "border-t-hi",
    tab: "data-[state=active]:border-hi/40 data-[state=active]:bg-hi/10 data-[state=active]:text-hi-ink",
  },
  hing: {
    text: "text-hing-ink",
    bg: "bg-hing",
    soft: "bg-hing/10",
    border: "border-hing/35",
    barSoft: "bg-hing/35",
    top: "border-t-hing",
    tab: "data-[state=active]:border-hing/40 data-[state=active]:bg-hing/10 data-[state=active]:text-hing-ink",
  },
};

export function StyleChip({
  style,
  short = false,
  className,
}: {
  style: Style;
  short?: boolean;
  className?: string;
}) {
  const t = tone[style];
  return (
    <span
      className={cn(
        "inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        t.soft,
        t.border,
        t.text,
        className,
      )}
    >
      <span className={cn("size-1.5 rounded-full", t.bg)} aria-hidden="true" />
      {short ? STYLE_SHORT[style] : STYLE_LABEL[style]}
    </span>
  );
}

/** Text in one of the three styles. Devanagari gets its own face and room to breathe. */
export function StyledText({
  style,
  children,
  className,
}: {
  style: Style;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      lang={style === "en" ? "en" : style === "hi" ? "hi" : "hi-Latn"}
      className={cn(style === "hi" && "font-deva leading-[1.6]", className)}
    >
      {children}
    </span>
  );
}

export function SampleBadge({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border border-dashed border-hing/60 bg-hing/10 px-2.5 py-1 text-xs font-medium text-hing-ink",
        className,
      )}
    >
      <FlaskConical className="size-3.5 shrink-0" aria-hidden="true" />
      {SAMPLE_BADGE_TEXT}
    </span>
  );
}

export function SectionPath({ path, className }: { path: string[]; className?: string }) {
  return (
    <span className={cn("flex flex-wrap items-center gap-x-1 gap-y-0.5 text-sm", className)}>
      {path.map((part, i) => (
        <span key={part} className="inline-flex items-center gap-1">
          {i > 0 && <ChevronRight className="size-3 text-muted-foreground/70" aria-hidden="true" />}
          <span
            className={
              i === path.length - 1 ? "font-medium text-foreground" : "text-muted-foreground"
            }
          >
            {part}
          </span>
        </span>
      ))}
    </span>
  );
}

export function CitationChip({ n, className }: { n: number; className?: string }) {
  return (
    <span
      className={cn(
        "mx-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded-md border border-border bg-secondary px-1 align-[0.1em] font-mono text-[0.7rem] font-medium text-foreground",
        className,
      )}
      aria-label={`Citation ${n}`}
    >
      {n}
    </span>
  );
}

/** Renders `code` spans and [n] citation markers inside an answer. */
export function RichAnswer({ text }: { text: string }) {
  const parts = text.split(/(\[\d+\]|`[^`]+`)/g).filter(Boolean);
  return (
    <>
      {parts.map((part, i) => {
        const cite = /^\[(\d+)\]$/.exec(part);
        if (cite) return <CitationChip key={i} n={Number(cite[1])} />;
        if (part.startsWith("`")) {
          return (
            <code
              key={i}
              lang="en"
              className="rounded-md bg-secondary px-1.5 py-0.5 font-mono text-[0.85em] text-foreground"
            >
              {part.slice(1, -1)}
            </code>
          );
        }
        return <span key={i}>{part}</span>;
      })}
    </>
  );
}

export function PageHeader({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        <h1 className="text-2xl font-semibold tracking-tight text-foreground">{title}</h1>
        <p className="mt-1 max-w-2xl text-sm text-muted-foreground">{description}</p>
      </div>
      {children ? <div className="shrink-0">{children}</div> : null}
    </div>
  );
}

export function Eyebrow({ children }: { children: ReactNode }) {
  return (
    <p className="font-mono text-xs font-medium uppercase tracking-[0.14em] text-muted-foreground">
      {children}
    </p>
  );
}
