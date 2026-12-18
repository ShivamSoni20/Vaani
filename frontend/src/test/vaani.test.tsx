import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Vaani } from "../main";
import type { Trace } from "../RunTrace";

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

afterEach(() => vi.unstubAllGlobals());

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
  const table = within(screen.getByRole("table"));
  for (const value of ["fixture:1:0", "0.0000", "0.2300", "0.0164", "—", "No"]) {
    expect(table.getByText(value)).toBeVisible();
  }
  fireEvent.click(screen.getByLabelText("Developer mode"));
  expect(screen.queryByText(trace.run_id)).not.toBeInTheDocument();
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
