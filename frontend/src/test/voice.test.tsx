import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Vaani } from "../main";

const doc = { id: "1".repeat(32), name: "local.txt", pages: 1 };
const model = {
  stt: true,
  tts: { en: true, hi: true },
  max_bytes: 8 * 1024 * 1024,
  max_seconds: 60,
};
const reply = {
  answer: "उत्तर",
  sources: [],
  style: "Hindi",
  refused: false,
  session_id: "2".repeat(32),
};

class Recorder {
  static isTypeSupported(type: string) {
    return type === "audio/webm;codecs=opus";
  }
  state = "inactive";
  mimeType = "audio/webm;codecs=opus";
  onstop?: () => void;
  ondataavailable?: (event: { data: Blob }) => void;
  start() {
    this.state = "recording";
  }
  stop() {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["fixture"]) });
    this.onstop?.();
  }
}

const button = (name: string) => screen.getByRole("button", { name });
const click = (name: string) => fireEvent.click(button(name));
const prompt = () => screen.getByLabelText("Question");
const type = (value: string) => fireEvent.change(prompt(), { target: { value } });

async function setup(
  config = model,
  transcribe = async () => Response.json({ text: "सवाल", language: "hi" }),
  speak = async () => new Response("wave", { headers: { "Content-Type": "audio/wav" } }),
) {
  const stop = vi.fn();
  const stream = { getTracks: () => [{ stop }] };
  const getUserMedia = vi.fn().mockResolvedValue(stream);
  vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });
  vi.stubGlobal("MediaRecorder", Recorder);
  const pause = vi.fn();
  const play = vi.fn().mockResolvedValue(undefined);
  const audio = { pause, play, removeAttribute: vi.fn(), onended: null as (() => void) | null };
  const create = vi.fn(() => "blob:fixture");
  const revoke = vi.fn();
  vi.stubGlobal(
    "Audio",
    class {
      constructor() {
        return audio;
      }
    },
  );
  vi.stubGlobal(
    "URL",
    class extends URL {
      static override createObjectURL = create;
      static override revokeObjectURL = revoke;
    },
  );
  const request = vi.fn(async (path: string, _options?: RequestInit) => {
    switch (path) {
      case "/api/documents":
        return Response.json({ documents: [doc] });
      case "/api/voice":
        return Response.json(config);
      case "/api/voice/transcribe":
        return transcribe();
      case "/api/voice/speak":
        return speak();
      case "/api/ask":
        return Response.json(reply);
      default:
        throw Error("Unexpected request " + path);
    }
  });
  vi.stubGlobal("fetch", request);
  const { unmount } = render(<Vaani />);
  await screen.findByRole("option", { name: doc.name });
  await waitFor(() => expect(button("Record")).toBeEnabled());
  const sent = (path: string) =>
    request.mock.calls.filter(([url]) => path === url).map(([, init]) => init);
  return { getUserMedia, stream, stop, audio, create, revoke, unmount, sent };
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  sessionStorage.clear();
});

it("records only on request and lets the user edit the Hindi transcript before asking", async () => {
  const { getUserMedia, sent, stop } = await setup();
  expect(getUserMedia).not.toHaveBeenCalled();
  type("Draft");
  fireEvent.change(screen.getByLabelText("Recording language"), { target: { value: "hi" } });
  click("Record");
  fireEvent.click(await screen.findByRole("button", { name: "Stop recording" }));
  await screen.findByDisplayValue("Draft सवाल");
  expect(stop).toHaveBeenCalledTimes(1);
  const upload = sent("/api/voice/transcribe")[0]!.body as FormData;
  expect(upload.get("language")).toBe("hi");
  expect(upload.get("file")).toMatchObject({ name: "question.webm", size: 7 });
  expect(sent("/api/ask")).toHaveLength(0);
  type("Edited question");
  click("Ask");
  await screen.findByText(reply.answer);
  expect(JSON.parse(String(sent("/api/ask")[0]!.body))).toEqual({
    query: "Edited question",
    document_id: null,
    session_id: null,
  });
});

it("discards a cancelled capture and keeps the original draft", async () => {
  const { stop, sent } = await setup();
  type("Draft");
  click("Record");
  await screen.findByRole("button", { name: "Stop recording" });
  click("Cancel");
  expect(stop).toHaveBeenCalledTimes(1);
  expect(sent("/api/voice/transcribe")).toHaveLength(0);
  expect(prompt()).toHaveValue("Draft");
});

it("retains a long transcript and requires editing before Ask", async () => {
  const text = "word ".repeat(120).trim();
  const { sent } = await setup(model, async () => Response.json({ text }));
  click("Record");
  fireEvent.click(await screen.findByRole("button", { name: "Stop recording" }));
  expect(await screen.findByDisplayValue(text)).toBeVisible();
  expect(button("Ask")).toBeDisabled();
  type("Shorter draft");
  expect(button("Ask")).toBeEnabled();
  expect(sent("/api/ask")).toHaveLength(0);
});

it("releases a late permission grant after unmount", async () => {
  const { getUserMedia, stream, stop, unmount, sent } = await setup();
  let grant!: (value: typeof stream) => void;
  getUserMedia.mockReturnValueOnce(
    new Promise((resolve) => {
      grant = resolve;
    }),
  );
  click("Record");
  await waitFor(() => expect(getUserMedia).toHaveBeenCalled());
  unmount();
  grant(stream);
  await waitFor(() => expect(stop).toHaveBeenCalledTimes(1));
  expect(sent("/api/voice/transcribe")).toHaveLength(0);
});

it("ignores a late transcript when scope changes and aborts the request", async () => {
  let done!: (value: Response) => void;
  const { sent } = await setup(
    model,
    () =>
      new Promise((resolve) => {
        done = resolve;
      }),
  );
  click("Record");
  fireEvent.click(await screen.findByRole("button", { name: "Stop recording" }));
  const signal = sent("/api/voice/transcribe")[0]!.signal;
  fireEvent.change(screen.getByLabelText("Search scope"), { target: { value: doc.id } });
  expect(signal?.aborted).toBe(true);
  await act(async () => done(Response.json({ text: "Wrong scope" })));
  expect(prompt()).toHaveValue("");
});

it("handles permission denial without submitting audio", async () => {
  const { getUserMedia, sent } = await setup();
  getUserMedia.mockRejectedValueOnce(new DOMException("Denied", "NotAllowedError"));
  click("Record");
  expect(await screen.findByRole("alert")).toHaveTextContent(/Allow microphone/);
  expect(sent("/api/voice/transcribe")).toHaveLength(0);
  expect(prompt()).toBeEnabled();
});

it("stops capture at the time limit and transcribes with automatic detection", async () => {
  const { stop, sent } = await setup();
  vi.useFakeTimers();
  await act(async () => {
    click("Record");
  });
  expect(button("Stop recording")).toBeEnabled();
  await act(async () => {
    await vi.advanceTimersByTimeAsync(60000);
  });
  expect(stop).toHaveBeenCalledTimes(1);
  expect(prompt()).toHaveValue("सवाल");
  expect((sent("/api/voice/transcribe")[0]!.body as FormData).get("language")).toBe("auto");
});

it("discards an oversized recording before upload", async () => {
  const { sent, stop } = await setup({ ...model, max_bytes: 3 });
  click("Record");
  fireEvent.click(await screen.findByRole("button", { name: "Stop recording" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Recording too large");
  expect(stop).toHaveBeenCalledTimes(1);
  expect(sent("/api/voice/transcribe")).toHaveLength(0);
});

it("keeps voice setup errors separate from working text chat", async () => {
  const { getUserMedia, sent } = await setup({
    ...model,
    stt: false,
    tts: { en: true, hi: false },
  });
  click("Record");
  expect(await screen.findByRole("alert")).toHaveTextContent("Whisper");
  expect(getUserMedia).not.toHaveBeenCalled();
  type("Question");
  click("Ask");
  fireEvent.click(await screen.findByRole("button", { name: "Listen" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Hindi Piper");
  expect(sent("/api/voice/speak")).toHaveLength(0);
});

it("surfaces local transcription errors and permits retry", async () => {
  const { sent } = await setup(model, async () =>
    Response.json({ detail: "No speech" }, { status: 422 }),
  );
  click("Record");
  fireEvent.click(await screen.findByRole("button", { name: "Stop recording" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("No speech");
  expect(button("Record")).toBeEnabled();
  expect(sent("/api/ask")).toHaveLength(0);
});

it("reads only the answer aloud and cleans up on stop, completion and unmount", async () => {
  const { audio, create, revoke, sent, unmount } = await setup();
  type("Question");
  click("Ask");
  fireEvent.click(await screen.findByRole("button", { name: "Listen" }));
  fireEvent.click(await screen.findByRole("button", { name: "Stop playback" }));
  expect(JSON.parse(String(sent("/api/voice/speak")[0]!.body))).toEqual({
    text: reply.answer,
    style: "Hindi",
  });
  expect(audio.pause).toHaveBeenCalledTimes(1);
  expect(revoke).toHaveBeenCalledWith("blob:fixture");
  click("Listen");
  await screen.findByRole("button", { name: "Stop playback" });
  act(() => audio.onended?.());
  expect(button("Listen")).toBeEnabled();
  click("Listen");
  await screen.findByRole("button", { name: "Stop playback" });
  unmount();
  expect(create).toHaveBeenCalledTimes(3);
  expect(revoke).toHaveBeenCalledTimes(3);
});

it("cancels pending synthesis when the user switches chats", async () => {
  let done!: (value: Response) => void;
  const { sent, create } = await setup(
    model,
    undefined,
    () =>
      new Promise((resolve) => {
        done = resolve;
      }),
  );
  type("Question");
  click("Ask");
  fireEvent.click(await screen.findByRole("button", { name: "Listen" }));
  await waitFor(() => expect(sent("/api/voice/speak")).toHaveLength(1));
  click("New chat");
  expect(sent("/api/voice/speak")[0]!.signal?.aborted).toBe(true);
  await act(async () => done(new Response("wave")));
  expect(create).not.toHaveBeenCalled();
});
