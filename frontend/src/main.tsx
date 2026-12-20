import { useEffect, useRef, useState } from "react";
import ReactDOM from "react-dom/client";
import {
  AudioLines,
  FileText,
  ArrowUp,
  Plus,
  Trash2,
  ShieldCheck,
  TriangleAlert,
  History,
  MessageSquarePlus,
} from "lucide-react";
import { RunTrace, type Trace } from "./RunTrace";
import "./styles.css";

type Doc = { id: string; name: string; pages: number; warnings?: string[] };
type Source = { name: string; page: number; text: string; id: string };
type Reply = { answer: string; sources: Source[]; refused: boolean; style: string; trace?: Trace };
type Turn = Reply & { question: string };
type Session = { session_id: string; document_id: string | null; comparison?: string[] | null };
type SavedChat = Session & { updated_at: string; turn_count: number };
const sessionKey = "vaani.session";

function documentFor(docs: Doc[], id: string | null) {
  return docs.find((doc) => doc.id.replaceAll("-", "") === id?.replaceAll("-", ""));
}

function scopeLabel(docs: Doc[], ids: string | string[] | null) {
  const name = (id: string) => documentFor(docs, id)?.name ?? "Document unavailable";
  if (Array.isArray(ids)) return "Comparison · " + ids.map(name).join(" and ");
  return ids ? name(ids) : "All documents";
}

function storedSession() {
  try {
    const id = sessionStorage.getItem(sessionKey);
    return id && /^[a-f0-9]{32}$/i.test(id.replaceAll("-", "")) ? id : null;
  } catch {
    return null;
  }
}

class ApiError extends Error {
  constructor(
    message: string,
    readonly trace?: Trace,
    readonly status?: number,
  ) {
    super(message);
  }
}

async function api(path: string, options?: RequestInit) {
  const r = await fetch("/api/" + path, { cache: "no-store", ...options }).catch(() => {
    throw Error("Backend offline. Start Vaani on port 8000.");
  });
  if (!r.ok) {
    const body = await r.json().catch(() => null);
    throw new ApiError(body?.detail || "Cannot complete request.", body?.trace, r.status);
  }
  return r.status === 204 ? null : r.json();
}
export function Vaani() {
  const [docs, setDocs] = useState<Doc[]>([]),
    [scope, select] = useState<string | string[]>(""),
    [query, type] = useState(""),
    [error, fail] = useState<ApiError>(),
    [developerMode, setDeveloperMode] = useState(false),
    [busy, stage] = useState(""),
    [setup, warn] = useState(""),
    [history, chat] = useState<Turn[]>([]),
    [session, setSession] = useState<string | null>(null),
    [saved, setSaved] = useState<SavedChat[]>(),
    [source, show] = useState<Source>();
  // A saved comparison is scoped on the backend by its session ID.
  const documentId = Array.isArray(scope) ? "" : scope;
  function remember(id: string | null) {
    setSession(id);
    setSaved(undefined);
    try {
      if (id) sessionStorage.setItem(sessionKey, id);
      else sessionStorage.removeItem(sessionKey);
    } catch {
      // The backend still retains the conversation when browser storage is disabled.
    }
  }
  function changeChat(scope: string | string[], id: string | null = null, turns: Turn[] = []) {
    select(scope);
    remember(id);
    chat(turns);
    show(undefined);
    type("");
    fail(undefined);
  }
  async function run(label: string, task: () => Promise<void>) {
    stage(label);
    fail(undefined);
    try {
      await task();
    } catch (e) {
      fail(e instanceof ApiError ? e : new ApiError(String(e)));
    } finally {
      stage("");
    }
  }
  async function refresh() {
    const data = await api("documents");
    setDocs(data.documents);
    warn(data.setup || "");
    return data.documents as Doc[];
  }
  async function openChat(id: string, documents: Doc[]) {
    try {
      const details: Session & { turns: Turn[] } = await api("sessions/" + id);
      const doc = documentFor(documents, details.document_id);
      if (details.document_id && !doc) throw new ApiError("Document unavailable.", undefined, 404);
      changeChat(details.comparison ?? doc?.id ?? "", details.session_id, details.turns);
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 404)) throw e;
      changeChat("");
    }
  }
  async function connect() {
    const documents = await refresh();
    const id = storedSession();
    if (id) await openChat(id, documents);
  }
  const initialConnect = useRef(connect);
  useEffect(() => {
    void run("Connecting…", initialConnect.current);
  }, []);
  const action =
    "rounded-xl bg-indigo-600 px-4 py-3 text-white font-medium disabled:opacity-50 cursor-pointer";
  return (
    <main className="min-h-screen bg-[#faf8f4] text-slate-900 md:flex">
      <aside className="md:w-80 bg-white border-r p-6">
        <h1 className="flex gap-2 text-2xl font-bold">
          <AudioLines className="text-indigo-600" size={32} />
          Vaani
        </h1>
        <p className="my-6 flex gap-2 items-center text-xs text-teal-700">
          <ShieldCheck size={16} />
          Stored on this device
        </p>
        <label className={action + " flex items-center gap-2 justify-center focus-within:ring-4"}>
          <Plus size={18} />
          Add document
          <input
            className="sr-only"
            type="file"
            disabled={!!busy}
            accept=".pdf,.txt,.md"
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (!file) return;
              void run("Extracting text and indexing locally…", async () => {
                if (file.size > 50 * 1024 * 1024) throw Error("File exceeds 50 MB.");
                const form = new FormData();
                form.append("file", file);
                const d: Doc = await api("documents", { method: "POST", body: form });
                changeChat(d.id);
                setDocs((current) => [d, ...current]);
                await refresh();
              });
            }}
          />
        </label>
        <p className="mt-3 text-xs text-slate-600">PDF with text, TXT or MD · Up to 50 MB</p>
        <p className="mt-2 text-xs text-slate-600">
          Check for sensitive personal information before adding a document.
        </p>
        <h2 className="mt-9 mb-3 font-semibold">Library · {docs.length}</h2>
        {docs.map((d) => (
          <div key={d.id} className="py-3 border-b">
            <div className="flex items-center gap-2">
              <FileText size={16} />
              <button
                disabled={!!busy}
                className="truncate flex-1 text-left"
                onClick={() => {
                  if (scope !== d.id) changeChat(d.id);
                }}
              >
                {d.name}
              </button>
              <button
                disabled={!!busy}
                aria-label={"Delete " + d.name}
                onClick={() => {
                  if (confirm("Erase " + d.name + ", its index and related chats?"))
                    void run("Deleting…", async () => {
                      await api("documents/" + d.id, { method: "DELETE" });
                      changeChat("");
                      await refresh();
                    });
                }}
              >
                <Trash2 size={16} />
              </button>
            </div>
            {!!d.warnings?.length && (
              <div
                role="alert"
                className="mt-2 flex gap-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-900"
              >
                <TriangleAlert size={16} className="shrink-0" aria-hidden />
                <ul className="space-y-1">
                  {d.warnings.map((warning) => (
                    <li key={warning}>{warning}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ))}
        <button
          className="mt-6 flex items-center gap-2 font-medium text-indigo-700"
          aria-expanded={!!saved}
          disabled={!!busy}
          onClick={() => {
            if (saved) setSaved(undefined);
            else void run("Loading chats…", async () => setSaved((await api("sessions")).sessions));
          }}
        >
          <History size={18} /> Saved chats
        </button>
        {saved && (
          <div className="mt-2 max-h-72 overflow-auto">
            {!saved.length && <p className="text-sm text-slate-600">No saved chats yet.</p>}
            {saved.map((item) => {
              return (
                <button
                  key={item.session_id}
                  className="block w-full rounded-lg p-2 text-left text-sm hover:bg-indigo-50 aria-current:bg-indigo-50"
                  aria-current={item.session_id === session ? "true" : undefined}
                  disabled={!!busy}
                  onClick={() => void run("Opening chat…", () => openChat(item.session_id, docs))}
                >
                  <span className="block break-words">
                    {scopeLabel(docs, item.comparison ?? item.document_id)}
                  </span>
                  <small className="text-slate-600">
                    {new Date(item.updated_at).toLocaleString()} · {item.turn_count}{" "}
                    {item.turn_count === 1 ? "turn" : "turns"}
                  </small>
                </button>
              );
            })}
          </div>
        )}
      </aside>
      <section className="flex-1 max-w-4xl mx-auto p-6 md:p-12 min-w-0">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <select
            aria-label="Search scope"
            className="max-w-full rounded-xl border bg-white p-3"
            value={Array.isArray(scope) ? "comparison" : scope}
            disabled={!!busy}
            onChange={(e) => changeChat(e.target.value)}
          >
            {Array.isArray(scope) && (
              <option value="comparison" disabled>
                {scopeLabel(docs, scope)}
              </option>
            )}
            <option value="">All documents</option>
            {docs.map((d) => (
              <option value={d.id} key={d.id}>
                {d.name}
              </option>
            ))}
          </select>
          {session && (
            <div className="flex gap-4 text-sm">
              <button
                className="flex items-center gap-1 text-indigo-700"
                disabled={!!busy}
                onClick={() => changeChat(documentId)}
              >
                <MessageSquarePlus size={16} /> New chat
              </button>
              <button
                className="text-red-700"
                disabled={!!busy}
                onClick={() => {
                  if (confirm("Permanently erase this chat from this device?"))
                    void run("Clearing chat…", async () => {
                      try {
                        await api("sessions/" + session, { method: "DELETE" });
                      } catch (e) {
                        if (!(e instanceof ApiError && e.status === 404)) throw e;
                      }
                      changeChat(documentId);
                    });
                }}
              >
                Clear chat
              </button>
            </div>
          )}
          <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={developerMode}
              onChange={(event) => setDeveloperMode(event.target.checked)}
              className="size-4 accent-indigo-600"
            />
            Developer mode
          </label>
        </div>
        {setup && (
          <p className="my-5 bg-amber-50 p-4 rounded-xl">{setup} You can still index documents.</p>
        )}
        {!history.length && (
          <div className="py-16">
            <h2 className="text-4xl font-semibold tracking-tight">Ask your documents</h2>
            <p className="mt-4 text-slate-600">
              {docs.length
                ? "Type in English, Hindi or Hinglish. Select a citation to read its source."
                : "Add your first document to get started."}
            </p>
          </div>
        )}
        {history.map((h, i) => (
          <article key={i} className="my-6">
            <p className="ml-auto w-fit bg-indigo-100 p-4 rounded-2xl">{h.question}</p>
            <div className="mt-4 p-5 rounded-2xl bg-white border">
              <small>{h.refused ? "Insufficient evidence" : h.style}</small>
              <p className="whitespace-pre-wrap my-3">{h.answer}</p>
              {h.sources.map((s) => (
                <button
                  key={s.id}
                  onClick={() => show(s)}
                  className="text-sm text-indigo-700 bg-indigo-50 rounded-lg p-2 mr-2"
                >
                  [{s.name}, p.{s.page}]
                </button>
              ))}
              {developerMode && h.trace && <RunTrace trace={h.trace} />}
            </div>
          </article>
        ))}
        <p role="status">{busy}</p>
        {error && (
          <div role="alert" className="text-red-700 py-4">
            {error.message}{" "}
            <button
              className="underline"
              disabled={!!busy}
              onClick={() => void run("Connecting…", connect)}
            >
              Reconnect
            </button>
            {developerMode && error.trace && <RunTrace trace={error.trace} />}
          </div>
        )}
        <form
          className="bg-white flex gap-3 border rounded-2xl p-3 shadow-sm"
          onSubmit={(e) => {
            e.preventDefault();
            void run("Reading sources…", async () => {
              try {
                const r = await api("ask", {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({
                    query,
                    document_id: documentId || null,
                    session_id: session,
                  }),
                });
                remember(r.session_id);
                chat([...history, { ...r, question: query }]);
                type("");
              } catch (e) {
                if (e instanceof ApiError && (e.status === 404 || e.status === 409)) {
                  changeChat("");
                  await refresh();
                }
                throw e;
              }
            });
          }}
        >
          <input
            className="flex-1 min-w-0 px-2"
            aria-label="Question"
            placeholder="Ask a question…"
            value={query}
            maxLength={500}
            disabled={!!busy}
            onChange={(e) => type(e.target.value)}
          />
          <button
            className={action}
            aria-label="Ask"
            disabled={!docs.length || !!busy || !query.trim()}
          >
            <ArrowUp />
          </button>
        </form>
        {source && (
          <dialog
            open
            className="fixed inset-0 m-auto p-6 rounded-2xl max-w-xl w-full max-h-[80vh] overflow-auto shadow-xl"
          >
            <button className="float-right underline" onClick={() => show(undefined)}>
              Close
            </button>
            <strong>
              {source.name} · p.{source.page}
            </strong>
            <p className="whitespace-pre-wrap break-words mt-5">{source.text}</p>
          </dialog>
        )}
      </section>
    </main>
  );
}
const root = document.getElementById("root");
if (root) ReactDOM.createRoot(root).render(<Vaani />);
