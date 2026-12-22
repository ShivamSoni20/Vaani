type Hit = {
  chunk_id: string;
  bm25: number | null;
  dense: number | null;
  rerank: number | null;
  rrf: number | null;
  eligible: boolean;
};

export type Trace = {
  run_id: string;
  style: string;
  intent: string;
  rewrites: number;
  regenerations: number;
  verification: string;
  outcome: string;
  elapsed_ms: number;
  spans: {
    node: string;
    tool?: string;
    elapsed_ms: number;
    status: string;
    hits?: Hit[];
    sentence_dense?: number;
    evidence_ids?: string[];
    verification?: string;
  }[];
};

function Retrieval({ hits }: { hits: Hit[] }) {
  if (!hits.length) return <p className="mt-2">No chunks retrieved.</p>;
  return (
    <div className="mt-2 overflow-x-auto rounded-lg border bg-white">
      <table className="w-full text-right tabular-nums [&_td]:p-2 [&_th]:p-2">
        <caption className="p-2 text-left text-slate-600">
          Retrieval scores in rank order · A dash means no score was recorded.
        </caption>
        <thead className="bg-slate-100">
          <tr>
            <th className="text-left">Chunk</th>
            <th>BM25</th>
            <th>Dense</th>
            <th>RRF</th>
            <th>Rerank</th>
            <th>Chunk eligible</th>
          </tr>
        </thead>
        <tbody>
          {hits.map((hit) => (
            <tr key={hit.chunk_id} className="border-t">
              <th scope="row" className="text-left font-mono font-normal break-all min-w-36">
                {hit.chunk_id}
              </th>
              {[hit.bm25, hit.dense, hit.rrf, hit.rerank].map((score, i) => (
                <td key={i} title={score?.toString()}>
                  {score?.toFixed(4) ?? "—"}
                </td>
              ))}
              <td>{hit.eligible ? "Yes" : "No"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function RunTrace({ trace }: { trace: Trace }) {
  return (
    <details className="mt-4 rounded-xl bg-slate-50 p-3 text-xs text-slate-800">
      <summary className="cursor-pointer font-medium text-indigo-700">
        Run trace · {trace.outcome} · {trace.elapsed_ms} ms
      </summary>
      <div className="py-3 space-y-1">
        <p className="font-mono break-all">{trace.run_id}</p>
        <p>
          {trace.style} · {trace.intent} · Verification {trace.verification}
        </p>
        <p>
          Rewrites {trace.rewrites} · Regenerations {trace.regenerations}
        </p>
      </div>
      <ol className="list-decimal list-inside divide-y">
        {trace.spans.map((span, i) => (
          <li key={i} className="py-2">
            <span className="font-mono">{span.node}</span>
            {span.tool && (
              <>
                {" "}
                · <code>{span.tool}</code>
              </>
            )}{" "}
            · {span.status}
            {span.verification && <> · {span.verification}</>} · {span.elapsed_ms} ms
            {span.sentence_dense != null && (
              <p className="mt-1 break-all tabular-nums">
                Sentence cosine {span.sentence_dense.toFixed(4)} ·{" "}
                {span.evidence_ids?.length
                  ? "Evidence from " + span.evidence_ids.join(", ")
                  : "No sentence qualified"}
              </p>
            )}
            {span.hits && <Retrieval hits={span.hits} />}
          </li>
        ))}
      </ol>
    </details>
  );
}
