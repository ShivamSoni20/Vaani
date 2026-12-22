import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Vaani } from "../main";
import { RunTrace, type Trace } from "../RunTrace";

const doc = { id: "fixture", name: "fixture.txt", pages: 1 };
const trace: Trace = {
  run_id: "fixture-run",
  style: "English",
  intent: "question",
  rewrites: 1,
  regenerations: 0,
  verification: "skipped",
  outcome: "refused",
  elapsed_ms: 30,
  spans: [
    { node: "retrieve", status: "ok", elapsed_ms: 4, hits: [] },
    { node: "rewrite", status: "ok", elapsed_ms: 14 },
    {
      node: "retrieve",
      tool: "search_documents",
      status: "ok",
      elapsed_ms: 11,
      hits: [
        {
          chunk_id: "fixture:1:0",
          bm25: 0,
          dense: 0.23,
          rrf: 0.01639,
          rerank: null,
          eligible: false,
        },
      ],
    },
    { node: "refuse", status: "ok", elapsed_ms: 1 },
  ],
};

afterEach(() => {
  vi.unstubAllGlobals();
  sessionStorage.clear();
});

async function ask(response: Response) {
  const request = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ documents: [doc] }))
    .mockResolvedValueOnce(response);
  vi.stubGlobal("fetch", request);
  render(<Vaani />);
  await screen.findByRole("option", { name: doc.name });
  fireEvent.change(screen.getByLabelText("Question"), { target: { value: "fixture" } });
  fireEvent.click(screen.getByRole("button", { name: "Ask" }));
}

it("displays warnings for previously indexed documents and new uploads", async () => {
  const existing = { ...doc, warnings: ["Possible personal data"] };
  const upload = {
    ...doc,
    id: "new",
    name: "new.md",
    warnings: ["Possible document instructions"],
  };
  const request = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ documents: [existing] }))
    .mockResolvedValueOnce(Response.json(upload))
    .mockResolvedValueOnce(Response.json({ documents: [existing, upload] }));
  vi.stubGlobal("fetch", request);
  render(<Vaani />);
  expect(await screen.findByText(existing.warnings[0]!)).toBeVisible();
  fireEvent.change(screen.getByLabelText("Add document"), {
    target: { files: [new File(["test"], upload.name)] },
  });
  expect(await screen.findByText(upload.warnings[0]!)).toBeVisible();
  expect(screen.getByLabelText("Search scope")).toHaveValue(upload.id);
});

it("shows each retrieval attempt only in developer mode and distinguishes null from zero", async () => {
  await ask(
    Response.json({ answer: "No evidence", sources: [], style: "English", refused: true, trace }),
  );
  expect(await screen.findByText("No evidence")).toBeVisible();
  expect(screen.queryByText(/Run trace/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByLabelText("Developer mode"));
  fireEvent.click(screen.getByText(/Run trace · refused/));
  expect(screen.getByText("No chunks retrieved.")).toBeVisible();
  expect(screen.getByText("search_documents")).toBeVisible();
  const table = within(screen.getByRole("table"));
  for (const value of ["fixture:1:0", "0.0000", "0.2300", "0.0164", "—", "No"]) {
    expect(table.getByText(value)).toBeVisible();
  }
  fireEvent.click(screen.getByLabelText("Developer mode"));
  expect(screen.queryByText(trace.run_id)).not.toBeInTheDocument();
});

it("shows a sentence check separately from whole-chunk eligibility", () => {
  const grade = { node: "grade", status: "ok", elapsed_ms: 2 };
  const spans = [
    { ...grade, sentence_dense: 0.47, evidence_ids: [] },
    { ...grade, sentence_dense: 0.58, evidence_ids: ["fixture:1:0"] },
  ];
  render(<RunTrace trace={{ ...trace, spans, outcome: "answered" }} />);
  fireEvent.click(screen.getByText(/Run trace · answered/));
  expect(screen.getByText("Sentence cosine 0.4700 · No sentence qualified")).toBeVisible();
  expect(screen.getByText("Sentence cosine 0.5800 · Evidence from fixture:1:0")).toBeVisible();
});

it("preserves a failed run's trace next to the error", async () => {
  await ask(
    Response.json(
      { detail: "Local timeout", trace: { ...trace, outcome: "timeout" } },
      { status: 504 },
    ),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent("Local timeout");
  expect(screen.queryByText(/Run trace/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByLabelText("Developer mode"));
  expect(screen.getByText(/Run trace · timeout/)).toBeVisible();
});

const sessionId = "d00c0001-bbbb-4444-8888-aaaaaaaaaaaa";
const documentId = "0f1046e7-2222-4422-8888-a1b1c1d1e1f1";
const scope = { ...doc, id: documentId.replaceAll("-", "") };
const answer = {
  session_id: sessionId,
  answer: "Private fixture answer",
  sources: [{ name: scope.name, id: "one", page: 2, text: "Private excerpt" }],
  style: "English",
  refused: false,
};
const details = {
  session_id: sessionId,
  document_id: documentId,
  turns: [{ ...answer, question: "Private fixture question" }],
};

function send(text: string) {
  fireEvent.change(screen.getByLabelText("Question"), { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: "Ask" }));
}

function renderChat(...responses: Response[]) {
  const request = vi.fn().mockResolvedValueOnce(Response.json({ documents: [scope] }));
  for (const response of responses) request.mockResolvedValueOnce(response);
  vi.stubGlobal("fetch", request);
  render(<Vaani />);
  return request;
}

it("sends the session on follow-ups and stores only its ID in this tab", async () => {
  const request = renderChat(
    Response.json(answer),
    Response.json({ ...answer, answer: "Second response" }),
  );
  await screen.findByRole("option", { name: scope.name });
  send("First question");
  await screen.findByText(answer.answer);
  expect(JSON.parse(request.mock.calls[1]![1].body)).toEqual({
    query: "First question",
    document_id: null,
    session_id: null,
  });
  expect(Object.entries(sessionStorage)).toEqual([["vaani.session", sessionId]]);
  send("Second question");
  await screen.findByText("Second response");
  expect(JSON.parse(request.mock.calls[2]![1].body).session_id).toBe(sessionId);
  fireEvent.click(screen.getByRole("button", { name: "New chat" }));
  expect(sessionStorage.length).toBe(0);
  expect(screen.queryByText(answer.answer)).not.toBeInTheDocument();
  expect(request).toHaveBeenCalledTimes(3);
});

it("restores the current scope and citations, then clears them on a scope change", async () => {
  sessionStorage.setItem("vaani.session", sessionId);
  const request = renderChat(Response.json(details), Response.json(answer));
  expect(await screen.findByText(answer.answer)).toBeVisible();
  expect(request.mock.calls[1]![0]).toBe("/api/sessions/" + sessionId);
  expect(screen.getByLabelText("Search scope")).toHaveValue(scope.id);
  fireEvent.click(screen.getByRole("button", { name: "[fixture.txt, p.2]" }));
  expect(screen.getByText("Private excerpt")).toBeVisible();
  fireEvent.change(screen.getByLabelText("Search scope"), { target: { value: "" } });
  expect(screen.queryByText("Private excerpt")).not.toBeInTheDocument();
  expect(screen.queryByText(answer.answer)).not.toBeInTheDocument();
  send("Another question");
  await screen.findByText(answer.answer);
  expect(JSON.parse(request.mock.calls[2]![1].body)).toEqual({
    query: "Another question",
    document_id: null,
    session_id: null,
  });
});

it("opens saved chats and deletes only the current session on confirmation", async () => {
  const request = renderChat(
    Response.json({
      sessions: [
        {
          session_id: sessionId,
          document_id: documentId,
          updated_at: "2026-12-01T10:30:00Z",
          turn_count: 1,
        },
      ],
    }),
    Response.json(details),
    new Response(null, { status: 204 }),
  );
  await screen.findByRole("option", { name: scope.name });
  fireEvent.click(screen.getByRole("button", { name: "Saved chats" }));
  fireEvent.click(await screen.findByRole("button", { name: /1 turn/ }));
  expect(await screen.findByText(answer.answer)).toBeVisible();
  vi.stubGlobal("confirm", vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true));
  fireEvent.click(screen.getByRole("button", { name: "Clear chat" }));
  expect(request).toHaveBeenCalledTimes(3);
  fireEvent.click(screen.getByRole("button", { name: "Clear chat" }));
  await waitFor(() => expect(screen.queryByText(answer.answer)).not.toBeInTheDocument());
  expect(request).toHaveBeenLastCalledWith(
    "/api/sessions/" + sessionId,
    expect.objectContaining({ method: "DELETE" }),
  );
  expect(sessionStorage.length).toBe(0);
  expect(screen.getByLabelText("Search scope")).toHaveValue(scope.id);
});

it("forgets stale sessions after document removal without retrying the question", async () => {
  sessionStorage.setItem("vaani.session", sessionId);
  const request = renderChat(
    Response.json(details),
    Response.json({ detail: "Session unavailable." }, { status: 404 }),
    Response.json({ documents: [] }),
  );
  await screen.findByText(answer.answer);
  send("Follow-up");
  expect(await screen.findByRole("alert")).toHaveTextContent("Session unavailable.");
  expect(sessionStorage.length).toBe(0);
  expect(screen.queryByText(answer.answer)).not.toBeInTheDocument();
  expect(request).toHaveBeenCalledTimes(4);
});

it("forgets an expired tab session on refresh", async () => {
  sessionStorage.setItem("vaani.session", sessionId);
  renderChat(Response.json({ detail: "Session unavailable." }, { status: 404 }));
  await waitFor(() => expect(sessionStorage.length).toBe(0));
  expect(screen.getByLabelText("Search scope")).toHaveValue("");
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("names both comparison documents and follows up using only the session scope", async () => {
  const second = { ...scope, name: "second.txt", id: "f".repeat(32) };
  const comparison = {
    session_id: sessionId,
    document_id: null,
    comparison: [documentId, second.id],
  };
  const request = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ documents: [scope, second] }))
    .mockResolvedValueOnce(
      Response.json({
        sessions: [{ ...comparison, updated_at: "2026-12-01T10:30:00Z", turn_count: 1 }],
      }),
    )
    .mockResolvedValueOnce(Response.json({ ...comparison, turns: details.turns }))
    .mockResolvedValueOnce(Response.json({ ...answer, answer: "Comparison response" }));
  vi.stubGlobal("fetch", request);
  render(<Vaani />);
  await screen.findByRole("option", { name: second.name });
  fireEvent.click(screen.getByRole("button", { name: "Saved chats" }));
  const label = "Comparison · fixture.txt and second.txt";
  fireEvent.click(
    await screen.findByRole("button", { name: /Comparison · fixture.txt and second.txt/ }),
  );
  await screen.findByText(answer.answer);
  expect(screen.getByLabelText("Search scope")).toHaveDisplayValue(label);
  send("Compare again");
  await screen.findByText("Comparison response");
  expect(JSON.parse(request.mock.calls[3]![1].body)).toEqual({
    query: "Compare again",
    document_id: null,
    session_id: sessionId,
  });
  fireEvent.click(screen.getByRole("button", { name: "New chat" }));
  expect(screen.getByLabelText("Search scope")).toHaveDisplayValue("All documents");
  expect(screen.queryByText(label)).not.toBeInTheDocument();
  expect(sessionStorage.length).toBe(0);
});
