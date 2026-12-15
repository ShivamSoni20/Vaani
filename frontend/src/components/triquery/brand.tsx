import { cn } from "@/lib/utils";

/** Three phrasings arriving at one section. */
export function BrandMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={cn("size-7", className)} aria-hidden="true">
      <rect width="32" height="32" rx="8" className="fill-primary" />
      <g fill="none" strokeWidth="2.6" strokeLinecap="round">
        <path d="M7 9 L23 16" className="stroke-en" />
        <path d="M7 16 L23 16" className="stroke-hi" />
        <path d="M7 23 L23 16" className="stroke-hing" />
      </g>
      <circle cx="24" cy="16" r="3.2" className="fill-primary-foreground" />
    </svg>
  );
}

export function Wordmark({ className }: { className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <BrandMark />
      <span className="text-[1.05rem] font-semibold tracking-tight text-foreground">TriQuery</span>
    </span>
  );
}
