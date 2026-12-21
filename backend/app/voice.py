"""Local speech adapters and transient audio endpoints. No model downloads."""

from __future__ import annotations

import io
import wave
from functools import cache
from importlib.util import find_spec
from threading import Lock
from typing import Annotated, Literal, Protocol

import numpy as np
from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from app.voice_assets import ASSETS, EN, HI, PIPER_DIR, WHISPER_DIR

router = APIRouter(prefix="/api/voice")
MAX_BYTES = 8 * 1024 * 1024
MAX_SECONDS = 60
RATE = 16000
Language = Literal["en", "hi"]
model_lock = Lock()


class Transcript(BaseModel):
    text: str
    language: str


class SpeechRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    text: str = Field(min_length=1, max_length=4096)
    style: Literal["English", "Hindi", "Hinglish"]


class Recognizer(Protocol):
    def transcribe(self, samples: np.ndarray, language: Language | None) -> Transcript: ...


class Speaker(Protocol):
    def speak(self, text: str, language: Language) -> bytes: ...


def ready(key: str) -> bool:
    package = "faster_whisper" if key == "stt" else "piper_tts"
    return find_spec(package) is not None and all(
        a.path.is_file() and a.path.stat().st_size == a.size for a in ASSETS[key]
    )


def require_assets(key: str):
    if not ready(key) or not all(a.check(a.path) for a in ASSETS[key]):
        name = {"stt": "Whisper", "hi": "Hindi Piper", "en": "English Piper"}[key]
        raise HTTPException(503, f"Set up and verify the local {name} model first.")


@cache
def _whisper():
    require_assets("stt")
    _disable_telemetry()
    from faster_whisper import WhisperModel

    return WhisperModel(
        str(WHISPER_DIR), local_files_only=True, device="cpu", compute_type="int8", cpu_threads=4
    )


@cache
def _piper(language: Language):
    require_assets(language)
    _disable_telemetry()
    from piper_tts import PiperVoice

    path = PIPER_DIR / (HI if language == "hi" else EN)
    return PiperVoice.load(str(path), config_path=str(path) + ".json", use_cuda=False)


def _disable_telemetry():
    # Piper and Whisper's voice activity detector both use ONNX Runtime.
    import onnxruntime

    onnxruntime.disable_telemetry_events()


class FasterWhisper:
    def transcribe(self, samples, language):
        with model_lock:
            model = _whisper()
            if language is None:
                language, _, _ = model.detect_language(audio=samples)
            # The language token alone can yield Urdu or Roman script for Hindi.
            # Supply only a greeting as script context, never document or query text.
            segments, info = model.transcribe(
                samples,
                language=language,
                initial_prompt="नमस्ते।" if language == "hi" else None,
                temperature=0.0,
                # Prevent runaway decoding loops on short, ambiguous utterances.
                no_repeat_ngram_size=8,
                without_timestamps=True,
                task="transcribe",
                vad_filter=True,
                condition_on_previous_text=False,
                beam_size=5,
            )
            text = " ".join(s.text.strip() for s in segments).strip()
        return Transcript(text=text, language=info.language)


class Piper:
    def speak(self, text, language):
        data = io.BytesIO()
        with model_lock:
            voice = _piper(language)
            with wave.open(data, "wb") as wav:
                voice.synthesize_wav(text, wav)
        return data.getvalue()


def recognizer() -> Recognizer:
    return FasterWhisper()


def speaker() -> Speaker:
    return Piper()


def container_format(raw: bytes) -> str:
    # Select a demuxer explicitly. Never let an uploaded playlist open external inputs.
    if raw.startswith(b"RIFF") and raw[8:12] == b"WAVE":
        return "wav"
    if raw.startswith(b"\x1a\x45\xdf\xa3"):
        return "matroska"
    if raw.startswith(b"OggS"):
        return "ogg"
    if raw[4:8] == b"ftyp":
        return "mov"
    raise HTTPException(415, "Record a WebM, Ogg, MP4 or WAV audio clip.")


def decode(raw: bytes) -> np.ndarray:
    import av

    kind = container_format(raw)
    pcm = bytearray()
    resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)

    def append(frame):
        for output in resampler.resample(frame):
            if len(pcm) + 2 * output.samples > MAX_SECONDS * RATE * 2:
                raise HTTPException(413, "Record up to 60 seconds of audio.")
            pcm.extend(output.to_ndarray().tobytes())

    try:
        with av.open(io.BytesIO(raw), format=kind, options={"protocol_whitelist": "pipe"}) as media:
            if not media.streams.audio:
                raise HTTPException(422, "Recording has no audio track.")
            for frame in media.decode(audio=0):
                if not 8000 <= frame.sample_rate <= 192000 or len(frame.layout.channels) > 2:
                    raise HTTPException(422, "Record mono or stereo microphone audio.")
                append(frame)
            append(None)
    except (av.error.FFmpegError, ValueError, OverflowError, EOFError) as exc:
        raise HTTPException(422, "Cannot decode this recording. Try recording again.") from exc
    samples = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768
    if not samples.size or not samples.any():
        raise HTTPException(422, "No speech detected. Try recording again.")
    return samples


@router.get("")
def status():
    return dict(
        stt=ready("stt"),
        tts=dict(en=ready("en"), hi=ready("hi")),
        max_seconds=MAX_SECONDS,
        max_bytes=MAX_BYTES,
    )


@router.post("/transcribe")
def transcribe(
    file: UploadFile,
    response: Response,
    engine: Annotated[Recognizer, Depends(recognizer)],
    language: Annotated[Literal["auto", "hi", "en"], Form()] = "auto",
) -> Transcript:
    response.headers["Cache-Control"] = "no-store"
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "Recording exceeds 8 MiB.")
    if not raw:
        raise HTTPException(422, "No audio recorded.")
    samples = decode(raw)
    try:
        result = engine.transcribe(samples, None if language == "auto" else language)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Local transcription failed. Check the Whisper setup.") from exc
    if not result.text.strip():
        raise HTTPException(422, "No speech detected. Try recording again.")
    return result


@router.post("/speak")
def speak(request: SpeechRequest, engine: Annotated[Speaker, Depends(speaker)]):
    language = "hi" if request.style == "Hindi" else "en"
    try:
        audio = engine.speak(request.text, language)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Local speech failed. Check the Piper setup.") from exc
    return Response(content=audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})
