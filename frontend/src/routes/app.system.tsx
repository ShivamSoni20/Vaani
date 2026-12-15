import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";

import { PageHeader } from "@/components/triquery/primitives";
import { pageHead } from "@/lib/head";

export const Route = createFileRoute("/app/system")({
  head: () => pageHead("System", "Live local corpus and model status."),
  component: SystemPage,
});

type System = {
  corpus_file_count: number;
  section_count: number;
  chunk_count: number;
  index_present: boolean;
  ollama_reachable: boolean;
  model_label: string;
};
type Health = { status: string; ollama_reachable: boolean; index_present: boolean };

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path} returned ${response.status}`);
  return (await response.json()) as T;
}

function SystemPage() {
  const system = useQuery({
    queryKey: ["system"],
    queryFn: () => fetchJson<System>("/api/system"),
  });
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => fetchJson<Health>("/api/health"),
  });
  return (
    <div className="space-y-6">
      <PageHeader title="System" description="Live status reported by the local FastAPI backend." />
      {(system.isError || health.isError) && (
        <p role="alert" className="rounded-xl border border-destructive/30 p-4 text-sm">
          Could not reach the local backend. Start it at 127.0.0.1:8000 and retry.
        </p>
      )}
      {system.isLoading || health.isLoading ? (
        <div role="status" className="panel p-5">
          Loading local system status…
        </div>
      ) : system.data && health.data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {[
              ["Corpus files", system.data.corpus_file_count],
              ["Sections", system.data.section_count],
              ["Chunks", system.data.chunk_count],
              ["Index", system.data.index_present ? "Present" : "Missing"],
              ["Ollama", health.data.ollama_reachable ? "Reachable" : "Not reachable"],
              ["Model", system.data.model_label],
            ].map(([label, value]) => (
              <div className="panel p-5" key={label}>
                <p className="text-sm text-muted-foreground">{label}</p>
                <p className="mt-2 break-words font-mono text-xl">{value}</p>
              </div>
            ))}
          </div>
          <p className="text-xs text-muted-foreground">Health status: {health.data.status}</p>
        </>
      ) : null}
    </div>
  );
}
