import { Link, Outlet, createFileRoute, useRouterState } from "@tanstack/react-router";
import {
  ChartColumn,
  Columns3,
  Cpu,
  Database,
  FlaskConical,
  Menu,
  MessageSquare,
  TriangleAlert,
} from "lucide-react";
import { useState } from "react";

import { Wordmark } from "@/components/triquery/brand";
import { SampleBadge } from "@/components/triquery/primitives";
import { ThemeToggle } from "@/components/triquery/theme-toggle";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";

export const Route = createFileRoute("/app")({
  component: DashboardLayout,
});

const NAV = [
  { to: "/app", label: "Ask", icon: MessageSquare },
  { to: "/app/compare", label: "Compare 3 Styles", icon: Columns3 },
  { to: "/app/lab", label: "Retrieval Lab", icon: FlaskConical },
  { to: "/app/evals", label: "Eval Results", icon: ChartColumn },
  { to: "/app/failures", label: "Failures", icon: TriangleAlert },
  { to: "/app/dataset", label: "Dataset", icon: Database },
  { to: "/app/system", label: "System", icon: Cpu },
] as const;

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center border-b border-border px-4">
        <Link to="/" className="rounded-md" aria-label="TriQuery home">
          <Wordmark />
        </Link>
      </div>
      <nav aria-label="Dashboard" className="flex-1 space-y-1 overflow-y-auto p-3">
        {NAV.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            activeOptions={{ exact: true }}
            {...(onNavigate ? { onClick: onNavigate } : {})}
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            activeProps={{ className: "bg-accent font-medium text-foreground" }}
          >
            <item.icon className="size-4 shrink-0" aria-hidden="true" />
            {item.label}
          </Link>
        ))}
      </nav>
      <div className="border-t border-border p-4 text-xs text-muted-foreground">
        Local-only research interface
      </div>
    </div>
  );
}

function DashboardLayout() {
  const [open, setOpen] = useState(false);
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const samplePage = /^\/app\/(compare|lab|evals|failures|dataset)$/.test(pathname);

  return (
    <div className="min-h-screen bg-background lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-primary focus:px-3 focus:py-2 focus:text-sm focus:text-primary-foreground"
      >
        Skip to content
      </a>
      <aside className="sticky top-0 hidden h-screen border-r border-border bg-card lg:block">
        <SidebarContent />
      </aside>

      <div className="min-w-0">
        <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur">
          <div className="flex h-14 items-center gap-3 px-4 sm:px-6">
            <Sheet open={open} onOpenChange={setOpen}>
              <SheetTrigger asChild>
                <Button
                  variant="outline"
                  size="icon"
                  className="bg-card shadow-none lg:hidden"
                  aria-label="Open menu"
                >
                  <Menu />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-72 p-0">
                <SheetTitle className="sr-only">TriQuery menu</SheetTitle>
                <SheetDescription className="sr-only">Dashboard pages</SheetDescription>
                <SidebarContent onNavigate={() => setOpen(false)} />
              </SheetContent>
            </Sheet>

            <span className="inline-flex shrink-0 items-center gap-2 rounded-full border border-border px-2.5 py-1 text-xs text-muted-foreground">
              Local API
            </span>

            <div className="ml-auto flex items-center gap-3">
              {samplePage ? (
                <SampleBadge className="hidden md:inline-flex" />
              ) : (
                <span className="text-xs text-muted-foreground">Backend wired</span>
              )}
              <ThemeToggle />
            </div>
          </div>
          <div className="border-t border-border px-4 py-2 md:hidden">
            {samplePage ? (
              <SampleBadge />
            ) : (
              <span className="text-xs text-muted-foreground">Backend wired</span>
            )}
          </div>
        </header>

        <main id="main" className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
