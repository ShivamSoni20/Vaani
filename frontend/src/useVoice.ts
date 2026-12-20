import { useEffect, useRef, useState } from "react";

type VoiceStatus = {
  stt: boolean;
  tts: { en: boolean; hi: boolean };
  max_seconds: number;
  max_bytes: number;
};
type Phase = "idle" | "requesting" | "recording" | "transcribing";
type Speech = { index: number; loading: boolean };
const formats = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];

async function request(signal: AbortSignal, path = "", options?: RequestInit) {
  const response = await fetch("/api/voice" + path, {
    ...options,
    signal,
    cache: "no-store",
    redirect: "error",
  }).catch(() => {
    throw Error("Cannot reach local voice services. Check the Vaani backend.");
  });
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw Error(typeof detail === "string" ? detail : "Local voice request failed.");
  }
  return response;
}

async function status(signal: AbortSignal): Promise<VoiceStatus> {
  const response = await request(signal);
  return response.json();
}

function release(stream: MediaStream) {
  stream.getTracks().forEach((track) => track.stop());
}

function microphoneError(error: unknown) {
  if (error instanceof DOMException) {
    if (error.name === "NotAllowedError") return "Allow microphone access or type your question.";
    if (error.name === "NotFoundError")
      return "No microphone found. Connect one or type your question.";
    return "Could not record audio. Check that the microphone is available.";
  }
  return error instanceof Error ? error.message : "Could not transcribe the recording.";
}

// One audio operation at a time. Its signal also owns the browser resources
// that fetch alone cannot cancel, including a pending microphone permission.
export function useVoice() {
  const active = useRef<AbortController | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const [phase, setPhase] = useState<Phase>("idle");
  const [seconds, setSeconds] = useState(0);
  const [speech, setSpeech] = useState<Speech>();
  const [problem, setProblem] = useState("");

  function cancel() {
    active.current?.abort();
    active.current = null;
    recorder.current = null;
    setPhase("idle");
    setSpeech(undefined);
    setSeconds(0);
    setProblem("");
  }

  useEffect(() => {
    window.addEventListener("pagehide", cancel);
    return () => {
      window.removeEventListener("pagehide", cancel);
      active.current?.abort();
    };
  }, []);

  function begin() {
    cancel();
    active.current = new AbortController();
    return active.current.signal;
  }

  function fail(signal: AbortSignal, message: string) {
    if (signal.aborted) return;
    cancel();
    setProblem(message);
  }

  function stopRecording() {
    if (recorder.current?.state === "recording") recorder.current.stop();
  }

  async function record(language: string, onText: (text: string) => void) {
    const signal = begin();
    setPhase("requesting");
    try {
      if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
        throw Error("Microphone recording is unavailable in this browser. You can still type.");
      }
      const config = await status(signal);
      if (signal.aborted) return;
      if (!config.stt) throw Error("Set up the local Whisper model to record questions.");
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (signal.aborted) return release(stream);
      const releaseMic = () => release(stream);
      signal.addEventListener("abort", releaseMic, { once: true });
      const mimeType = formats.find((type) => MediaRecorder.isTypeSupported(type));
      const mic = new MediaRecorder(stream, mimeType ? { mimeType } : {});
      recorder.current = mic;
      const chunks: Blob[] = [];
      let bytes = 0;
      mic.ondataavailable = ({ data }) => {
        if (signal.aborted || !data.size) return;
        bytes += data.size;
        if (bytes > Math.min(config.max_bytes, 8 * 1024 * 1024)) {
          fail(signal, "Recording too large. Try a shorter question.");
          return;
        }
        chunks.push(data);
      };
      mic.onerror = () => fail(signal, "Recording failed. Check your microphone and try again.");
      mic.onstop = async () => {
        if (signal.aborted) return;
        clearTimers();
        signal.removeEventListener("abort", releaseMic);
        releaseMic();
        if (!bytes) return fail(signal, "No audio recorded. Try speaking again.");
        setPhase("transcribing");
        try {
          const type = mic.mimeType || chunks[0]!.type;
          const extension = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
          const body = new FormData();
          body.append("file", new Blob(chunks, { type }), "question." + extension);
          body.append("language", language);
          const response = await request(signal, "/transcribe", { method: "POST", body });
          const { text } = await response.json();
          if (signal.aborted) return;
          if (typeof text !== "string" || !text.trim())
            throw Error("No speech detected. Try again.");
          cancel();
          onText(text.trim());
        } catch (error) {
          fail(signal, microphoneError(error));
        }
      };
      mic.start(500);
      setPhase("recording");
      const clock = window.setInterval(() => setSeconds((value) => value + 1), 1000);
      // Leave room for codec padding at the server's duration limit.
      const limit = window.setTimeout(stopRecording, Math.min(config.max_seconds, 60) * 1000 - 500);
      function clearTimers() {
        window.clearInterval(clock);
        window.clearTimeout(limit);
      }
      signal.addEventListener(
        "abort",
        () => {
          clearTimers();
          if (mic.state !== "inactive") mic.stop();
        },
        { once: true },
      );
    } catch (error) {
      fail(signal, microphoneError(error));
    }
  }

  async function speak(index: number, text: string, style: string) {
    const signal = begin();
    setSpeech({ index, loading: true });
    try {
      const config = await status(signal);
      if (signal.aborted) return;
      const hindi = style === "Hindi";
      if (!config.tts[hindi ? "hi" : "en"]) {
        throw Error(
          "Set up the local " + (hindi ? "Hindi" : "English") + " Piper voice to play this answer.",
        );
      }
      const response = await request(signal, "/speak", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, style }),
      });
      const wav = await response.blob();
      if (signal.aborted) return;
      const audio = new Audio();
      const url = URL.createObjectURL(wav);
      signal.addEventListener(
        "abort",
        () => {
          audio.onended = null;
          audio.onerror = null;
          audio.pause();
          audio.removeAttribute("src");
          URL.revokeObjectURL(url);
        },
        { once: true },
      );
      audio.onended = cancel;
      audio.onerror = () => fail(signal, "Audio playback failed. Try playing the answer again.");
      audio.src = url;
      await audio.play();
      if (!signal.aborted) setSpeech({ index, loading: false });
    } catch (error) {
      fail(signal, error instanceof Error ? error.message : "Audio playback failed.");
    }
  }

  return { phase, seconds, problem, speech, speak, record, stopRecording, cancel };
}
