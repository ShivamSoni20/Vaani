import { Link, createFileRoute } from "@tanstack/react-router";
import {
  ArrowRight,
  ChartColumn,
  Check,
  EyeOff,
  FileText,
  Github,
  Layers,
  ListOrdered,
  Lock,
  Quote,
  Search,
  Terminal,
  Timer,
  WifiOff,
  Wrench,
  X,
} from "lucide-react";

import { Wordmark } from "@/components/triquery/brand";
import {
  CitationChip,
  Eyebrow,
  RichAnswer,
  SampleBadge,
  SectionPath,
  StyleChip,
  StyledText,
  tone,
} from "@/components/triquery/primitives";
import { ThemeToggle } from "@/components/triquery/theme-toggle";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  GITHUB_URL,
  STYLES,
  STYLE_LABEL,
  getSection,
  landingDemo,
  type Style,
} from "@/lib/sampleData";
import { pageHead } from "@/lib/head";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/")({
  head: () =>
    pageHead(
      "Ask the docs the way you actually talk",
      "TriQuery answers English, Hindi and Hinglish questions over English documentation, with citations, fully offline. A controlled study of whether all three styles find the same section.",
    ),
  component: Landing,
});

const NAV_LINKS = [
  { href: "#study", label: "Study" },
  { href: "#how", label: "How it works" },
  { href: "#results", label: "Results" },
];

function Landing() {
  return (
    <div className="min-h-screen bg-background">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-primary focus:px-3 focus:py-2 focus:text-sm focus:text-primary-foreground"
      >
        Skip to content
      </a>
      <header className="sticky top-0 z-40 border-b border-border bg-background/85 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4 sm:px-6">
          <Link to="/" className="rounded-md" aria-label="TriQuery home">
            <Wordmark />
          </Link>
          <nav aria-label="Main" className="ml-auto hidden items-center gap-6 text-sm md:flex">
            {NAV_LINKS.map((l) => (
              <a
                key={l.href}
                href={l.href}
                className="rounded-sm text-muted-foreground transition-colors hover:text-foreground"
              >
                {l.label}
              </a>
            ))}
            <a
              href={GITHUB_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              <Github className="size-4" aria-hidden="true" />
              GitHub
            </a>
          </nav>
          <div className="ml-auto flex items-center gap-2 md:ml-0">
            <ThemeToggle />
            <Button asChild>
              <Link to="/app">Open Dashboard</Link>
            </Button>
          </div>
        </div>
      </header>

      <main id="main">
        {/* Hero */}
        <section className="mx-auto grid max-w-6xl gap-12 px-4 pb-20 pt-14 sm:px-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,30rem)] lg:gap-14 lg:pb-28 lg:pt-20">
          <div className="min-w-0">
            <span className="rise inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1.5 text-xs font-medium text-foreground shadow-soft">
              <WifiOff className="size-3.5 text-success" aria-hidden="true" />
              Offline-ready · Local models · Zero running cost
            </span>
            <h1
              className="rise mt-6 text-balance text-5xl font-semibold leading-[1.04] tracking-tight text-foreground sm:text-6xl lg:text-[4.25rem]"
              style={{ animationDelay: "80ms" }}
            >
              Ask the docs the way you{" "}
              <span className="relative whitespace-nowrap">
                actually talk.
                <span
                  aria-hidden="true"
                  className="absolute inset-x-0 -bottom-2 flex h-1.5 gap-1.5"
                >
                  <span className="flex-1 rounded-full bg-en" />
                  <span className="flex-1 rounded-full bg-hi" />
                  <span className="flex-1 rounded-full bg-hing" />
                </span>
              </span>
            </h1>
            <p
              className="rise mt-8 max-w-xl text-lg leading-relaxed text-muted-foreground"
              style={{ animationDelay: "160ms" }}
            >
              English, Hindi, or Hinglish questions over English documentation, answered with
              citations, with Wi-Fi off.
            </p>
            <div className="rise mt-8 flex flex-wrap gap-3" style={{ animationDelay: "240ms" }}>
              <Button asChild size="lg" className="px-6">
                <Link to="/app">
                  Try the dashboard
                  <ArrowRight />
                </Link>
              </Button>
              <Button asChild size="lg" variant="outline" className="bg-card px-6 shadow-none">
                <a href="#study">Read the study</a>
              </Button>
            </div>
            <ul
              className="rise mt-12 space-y-3 border-l border-border pl-5"
              style={{ animationDelay: "320ms" }}
              aria-label="The same question in three styles"
            >
              {STYLES.map((s) => (
                <li key={s} className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                  <span
                    className={cn(
                      "w-16 shrink-0 font-mono text-xs uppercase tracking-wider",
                      tone[s].text,
                    )}
                  >
                    {STYLE_LABEL[s]}
                  </span>
                  <StyledText
                    style={s}
                    className={cn("text-foreground", s === "hi" ? "text-xl" : "text-base")}
                  >
                    {landingDemo.questions[s]}
                  </StyledText>
                </li>
              ))}
            </ul>
          </div>

          <div className="rise min-w-0" style={{ animationDelay: "200ms" }}>
            <DemoWidget />
          </div>
        </section>

        {/* Study */}
        <section id="study" className="scroll-mt-20 border-t border-border bg-card">
          <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 lg:py-24">
            <div className="reveal max-w-3xl">
              <Eyebrow>The study question</Eyebrow>
              <h2 className="mt-4 text-balance text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Does the same intent retrieve the same correct section in all three styles?
              </h2>
              <p className="mt-5 text-lg leading-relaxed text-muted-foreground">
                One person types in English, another in Hindi, a third in Hinglish. All three want
                the same thing. If the tool finds the right page for one and the wrong page for
                another, that is a{" "}
                <strong className="font-semibold text-foreground">parity failure</strong>: the
                answer you get depends on how you happen to type, not on what you asked.
              </p>
            </div>

            <div className="reveal mt-12 grid gap-4 md:grid-cols-3">
              {STUDY_CARDS.map((c) => (
                <article
                  key={c.style}
                  className={cn(
                    "rounded-2xl border border-t-4 border-border bg-background p-6",
                    tone[c.style].top,
                  )}
                >
                  <StyleChip style={c.style} />
                  <p
                    className={cn(
                      "mt-4 text-foreground",
                      c.style === "hi" ? "text-2xl" : "text-lg font-medium",
                    )}
                  >
                    <StyledText style={c.style}>{landingDemo.questions[c.style]}</StyledText>
                  </p>
                  <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{c.body}</p>
                </article>
              ))}
            </div>

            <div className="reveal mt-6 grid gap-4 md:grid-cols-2">
              <ParityDiagram ok />
              <ParityDiagram ok={false} />
            </div>
          </div>
        </section>

        {/* How it works */}
        <section id="how" className="scroll-mt-20 border-t border-border">
          <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 lg:py-24">
            <div className="reveal max-w-2xl">
              <Eyebrow>How it works</Eyebrow>
              <h2 className="mt-4 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Five steps, all on your machine.
              </h2>
            </div>
            <ol className="reveal mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              {STEPS.map((step, i) => (
                <li key={step.title} className="panel relative p-5">
                  <div className="flex items-center justify-between">
                    <span className="grid size-9 place-items-center rounded-lg bg-secondary text-foreground">
                      <step.icon className="size-4" aria-hidden="true" />
                    </span>
                    <span className="font-mono text-xs text-muted-foreground">0{i + 1}</span>
                  </div>
                  <h3 className="mt-4 text-base font-semibold text-foreground">{step.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                    {step.body}
                  </p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* Results */}
        <section id="results" className="scroll-mt-20 border-t border-border bg-card">
          <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 lg:py-24">
            <div className="reveal max-w-2xl">
              <Eyebrow>Results</Eyebrow>
              <h2 className="mt-4 text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Nothing to report yet. On purpose.
              </h2>
            </div>
            <div className="reveal mt-10 rounded-2xl border border-dashed border-border bg-background p-8 sm:p-12">
              <div className="mx-auto flex max-w-xl flex-col items-center text-center">
                <div className="flex h-24 items-end gap-2" aria-hidden="true">
                  {[40, 64, 52, 80, 58, 70].map((h, i) => (
                    <span
                      key={i}
                      className="w-5 rounded-t-md border border-dashed border-border bg-secondary"
                      style={{ height: `${h}%` }}
                    />
                  ))}
                </div>
                <span className="mt-6 inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1 text-xs font-medium text-muted-foreground">
                  <ChartColumn className="size-3.5" aria-hidden="true" />
                  No measured results
                </span>
                <p className="mt-4 text-xl font-semibold text-foreground">Baseline not run yet.</p>
                <p className="mt-2 text-muted-foreground">
                  Rules are frozen first, results come after measurement.
                </p>
                <Button asChild variant="outline" className="mt-6 bg-card shadow-none">
                  <Link to="/app/evals">
                    See how results will be laid out
                    <ArrowRight />
                  </Link>
                </Button>
                <p className="mt-3 text-xs text-muted-foreground">
                  The dashboard shows clearly labelled sample data only.
                </p>
              </div>
            </div>

            <ul className="reveal mt-6 grid gap-px overflow-hidden rounded-2xl border border-border bg-border sm:grid-cols-2 lg:grid-cols-4">
              {METHOD.map((item) => (
                <li key={item.title} className="bg-background p-6">
                  <item.icon className="size-5 text-foreground" aria-hidden="true" />
                  <h3 className="mt-4 text-sm font-semibold text-foreground">{item.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                    {item.body}
                  </p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* Stack and limits */}
        <section className="border-t border-border">
          <div className="reveal mx-auto grid max-w-6xl gap-4 px-4 py-20 sm:px-6 md:grid-cols-2 lg:py-24">
            <div className="panel p-7">
              <Eyebrow>Stack</Eyebrow>
              <h2 className="mt-3 text-xl font-semibold text-foreground">
                Local models, nothing rented.
              </h2>
              <dl className="mt-6 divide-y divide-border text-sm">
                {STACK.map(([k, v]) => (
                  <div key={k} className="grid grid-cols-[7rem_minmax(0,1fr)] gap-4 py-3">
                    <dt className="text-muted-foreground">{k}</dt>
                    <dd className="font-mono text-[0.8rem] text-foreground">{v}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <div className="panel p-7">
              <Eyebrow>Limits</Eyebrow>
              <h2 className="mt-3 text-xl font-semibold text-foreground">
                A small controlled study, not a benchmark.
              </h2>
              <ul className="mt-6 space-y-3 text-sm leading-relaxed text-muted-foreground">
                {LIMITS.map((l) => (
                  <li key={l} className="flex gap-3">
                    <span
                      className="mt-2 size-1.5 shrink-0 rounded-full bg-muted-foreground/50"
                      aria-hidden="true"
                    />
                    {l}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border bg-card">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 text-sm sm:px-6 md:flex-row md:items-start md:justify-between">
          <div>
            <Wordmark />
            <p className="mt-3 text-muted-foreground">Built by Shivam Soni.</p>
          </div>
          <p className="max-w-md leading-relaxed text-muted-foreground">
            The study uses a fixed snapshot of the Supabase documentation. Documentation content
            belongs to its original authors and is used under its licence.
          </p>
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 self-start rounded-sm text-foreground underline-offset-4 hover:underline"
          >
            <Github className="size-4" aria-hidden="true" />
            GitHub
          </a>
        </div>
      </footer>
    </div>
  );
}

function DemoWidget() {
  const section = getSection(landingDemo.sectionId);
  return (
    <div className="panel overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-5 py-3">
        <span className="text-sm font-medium text-foreground">One intent, three styles</span>
        <SampleBadge />
      </div>
      <Tabs defaultValue="en" className="p-5">
        <TabsList
          className="grid h-auto w-full grid-cols-3 gap-1.5 bg-transparent p-0"
          aria-label="Question style"
        >
          {STYLES.map((s: Style) => (
            <TabsTrigger
              key={s}
              value={s}
              className={cn(
                "rounded-lg border border-border bg-background py-2 text-sm text-muted-foreground shadow-none data-[state=active]:shadow-none",
                tone[s].tab,
              )}
            >
              {STYLE_LABEL[s]}
            </TabsTrigger>
          ))}
        </TabsList>
        {STYLES.map((s) => (
          <TabsContent
            key={s}
            value={s}
            className="mt-5 animate-in fade-in slide-in-from-bottom-1 duration-300"
          >
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              Question
            </p>
            <p
              className={cn(
                "mt-1.5 font-medium text-foreground",
                s === "hi" ? "text-[1.7rem]" : "text-xl",
              )}
            >
              <StyledText style={s}>{landingDemo.questions[s]}</StyledText>
            </p>
            <p className="mt-5 text-xs font-medium uppercase tracking-wider text-muted-foreground">
              Answer
            </p>
            <p
              className={cn(
                "mt-1.5 text-foreground",
                s === "hi" ? "text-lg" : "text-[0.95rem] leading-relaxed",
              )}
            >
              <StyledText style={s}>
                <RichAnswer text={landingDemo.answers[s]} />
              </StyledText>
            </p>
          </TabsContent>
        ))}
        <div className="mt-5 rounded-xl border border-border bg-background p-4">
          <div className="flex items-start gap-3">
            <CitationChip n={1} className="mx-0 mt-0.5" />
            <div className="min-w-0">
              <SectionPath path={section.path} />
              <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                {section.snippet}
              </p>
            </div>
          </div>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3 text-xs text-muted-foreground">
            <span>Same source section for all three styles</span>
            <span className="inline-flex items-center gap-1.5 font-mono">
              <Timer className="size-3.5" aria-hidden="true" />
              retrieved in {landingDemo.retrievalMs} ms
            </span>
          </div>
        </div>
      </Tabs>
    </div>
  );
}

function ParityDiagram({ ok }: { ok: boolean }) {
  return (
    <figure className="rounded-2xl border border-border bg-background p-6">
      <figcaption className="flex items-center gap-2 text-sm font-semibold text-foreground">
        <span
          className={cn(
            "grid size-6 place-items-center rounded-full",
            ok ? "bg-success/15 text-success" : "bg-destructive/15 text-destructive",
          )}
        >
          {ok ? (
            <Check className="size-3.5" aria-hidden="true" />
          ) : (
            <X className="size-3.5" aria-hidden="true" />
          )}
        </span>
        {ok ? "Parity" : "Parity failure"}
      </figcaption>
      <ul className="mt-5 space-y-2.5">
        {STYLES.map((s) => {
          const miss = !ok && s === "hing";
          return (
            <li key={s} className="grid grid-cols-[5.5rem_minmax(0,1fr)_auto] items-center gap-3">
              <StyleChip style={s} className="justify-self-start" />
              <span
                className={cn(
                  "h-px",
                  miss ? "border-t border-dashed border-destructive/60" : tone[s].bg,
                )}
                aria-hidden="true"
              />
              <span
                className={cn(
                  "rounded-lg border px-2.5 py-1 text-xs font-medium",
                  miss
                    ? "border-destructive/40 bg-destructive/10 text-destructive"
                    : "border-border bg-card text-foreground",
                )}
              >
                {miss ? "Update password" : "Reset password"}
              </span>
            </li>
          );
        })}
      </ul>
      <p className="mt-5 text-sm leading-relaxed text-muted-foreground">
        {ok
          ? "All three phrasings land on the section that actually answers the question."
          : "Two phrasings find the right section. The third lands on a neighbour, so that person gets a worse answer."}
      </p>
    </figure>
  );
}

const STUDY_CARDS: { style: Style; body: string }[] = [
  {
    style: "en",
    body: "Same language and script as the documentation. Keyword search has plenty to hold on to. This is the easy case.",
  },
  {
    style: "hi",
    body: "A different script entirely. The question shares no letters with the docs, so keyword matching finds nothing and meaning has to do all the work.",
  },
  {
    style: "hing",
    body: "Hindi grammar in Roman letters with English nouns mixed in. Spelling is up to the writer: karu, karoon and kru are all the same word.",
  },
];

const STEPS = [
  {
    icon: FileText,
    title: "Docs snapshot",
    body: "A fixed copy of the English documentation, pinned to one commit.",
  },
  {
    icon: Layers,
    title: "Sections",
    body: "Each page is split by heading, so every chunk has a clear heading path.",
  },
  {
    icon: Search,
    title: "BM25 + BGE-M3 search",
    body: "Keyword and multilingual meaning search run side by side, then merge.",
  },
  {
    icon: ListOrdered,
    title: "Top-5 sections",
    body: "The five best sections are handed to the local model, nothing else.",
  },
  {
    icon: Quote,
    title: "Cited answer or honest refusal",
    body: "The answer cites its sections. If the docs don't cover it, it says so.",
  },
];

const METHOD = [
  {
    icon: Lock,
    title: "Frozen evaluation rules",
    body: "What counts as a pass is written down before a single number is looked at.",
  },
  {
    icon: EyeOff,
    title: "Hidden test set",
    body: "Test questions stay unseen while the system is tuned on the dev set.",
  },
  {
    icon: Wrench,
    title: "Fix only what fails",
    body: "Every change answers a recorded failure. No speculative tuning.",
  },
  {
    icon: Terminal,
    title: "One-command reproduction",
    body: "A single command rebuilds the index and re-runs the whole evaluation.",
  },
];

const STACK: [string, string][] = [
  ["Embeddings", "BGE-M3"],
  ["Keyword search", "BM25"],
  ["Answer model", "Qwen3 4B via Ollama"],
  ["Network", "None required"],
];

const LIMITS = [
  "30 intents, each written in three styles. Enough to see patterns, not enough for sweeping claims.",
  "One documentation corpus. Findings may not carry over to other docs or domains.",
  "Hinglish spelling varies widely; the study covers a few common habits, not all of them.",
  "Small local models. Answers are judged on citations and honesty, not on eloquence.",
];
