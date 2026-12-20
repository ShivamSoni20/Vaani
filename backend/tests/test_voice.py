"""No weights or network required. Decode real containers with fake speech engines."""

import io
import wave
from types import SimpleNamespace

import av
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import library, vaani, voice


def recording(seconds=1, *, silent=False, rate=16000):
    data = io.BytesIO()
    with wave.open(data, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        t = np.arange(int(rate * seconds)) / rate
        samples = np.sin(2 * np.pi * 440 * t) * (0 if silent else 16000)
        wav.writeframes(samples.astype(np.int16).tobytes())
    return data.getvalue()


def compressed(kind, codec):
    out = io.BytesIO()
    with av.open(out, "w", format=kind) as container:
        stream = container.add_stream(codec, rate=48000)
        stream.cctx.layout = "mono"
        with av.open(io.BytesIO(recording(rate=48000))) as audio:
            for frame in audio.decode(audio=0):
                for packet in stream.encode(frame):
                    container.mux(packet)
            for packet in stream.encode(None):
                container.mux(packet)
    return out.getvalue()


class FakeVoice:
    def __init__(self):
        self.calls = []

    def transcribe(self, samples, language):
        self.calls.append((samples, language))
        return voice.Transcript(text="फ़ाइल की सीमा कितनी है?", language="hi")

    def speak(self, text, language):
        self.calls.append((text, language))
        return recording()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "ROOT", tmp_path)
    fake = FakeVoice()
    overrides = {voice.recognizer: lambda: fake, voice.speaker: lambda: fake}
    monkeypatch.setattr(vaani.app, "dependency_overrides", overrides)
    with TestClient(vaani.app) as api:
        api.fake = fake
        yield api
    assert not list(tmp_path.iterdir())


def upload(client, audio, language="auto"):
    return client.post(
        "/api/voice/transcribe", files={"file": ("clip", audio)}, data={"language": language}
    )


@pytest.mark.parametrize("language", ["hi", "en", "auto"])
def test_microphone_to_editable_text(client, language):
    result = upload(client, recording(rate=44100), language).raise_for_status()
    assert result.json() == {"text": "फ़ाइल की सीमा कितनी है?", "language": "hi"}
    samples, hint = client.fake.calls[0]
    assert hint == (None if language == "auto" else language)
    assert samples.shape == (16000,) and samples.dtype == np.float32
    assert 0.45 < np.max(samples) < 0.51


@pytest.mark.parametrize("kind,codec", [("webm", "libopus"), ("ogg", "libopus"), ("mp4", "aac")])
def test_browser_container(client, kind, codec):
    response = upload(client, compressed(kind, codec))
    assert response.status_code == 200, response.text
    assert 15000 < len(client.fake.calls[0][0]) < 17000


@pytest.mark.parametrize("style,expected", [("English", "en"), ("Hindi", "hi"), ("Hinglish", "en")])
def test_wav_playback(client, style, expected):
    r = client.post("/api/voice/speak", json={"style": style, "text": "hello"})
    assert client.fake.calls == [("hello", expected)]
    assert r.headers["content-type"] == "audio/wav"
    assert r.headers["cache-control"] == "no-store"
    with wave.open(io.BytesIO(r.content)) as wav:
        assert wav.getnframes() == 16000


def test_invalid_audio_and_limits(client):
    assert upload(client, b"").status_code == 422
    assert upload(client, b"not audio").status_code == 415
    assert upload(client, b"RIFFjunkWAVE").status_code == 422
    assert upload(client, recording(silent=True)).status_code == 422
    assert upload(client, recording(61)).status_code == 413
    assert upload(client, b"x" * (voice.MAX_BYTES + 1)).status_code == 413
    assert upload(client, recording(), "fr").status_code == 422
    assert not client.fake.calls


def test_missing_weights(monkeypatch):
    monkeypatch.setattr(voice, "ready", lambda key: False)
    voice._piper.cache_clear()
    voice._whisper.cache_clear()
    with TestClient(vaani.app) as api:
        status = api.get("/api/voice").json()
        assert not status["stt"] and status["tts"] == {"en": False, "hi": False}
        assert upload(api, recording()).status_code == 503
        result = api.post("/api/voice/speak", json={"style": "Hindi", "text": "नमस्ते"})
        assert result.status_code == 503 and "Hindi Piper" in result.text


def test_reject_empty_speech_and_wrong_style(client):
    for data in [
        dict(text=" ", style="English"),
        dict(text="hello", style="unknown"),
        dict(text="a" * 4097, style="Hindi"),
    ]:
        assert client.post("/api/voice/speak", json=data).status_code == 422
    assert not client.fake.calls


def test_provider_errors_are_redacted(client, monkeypatch):
    def broken(*args):
        raise ValueError("private text")

    monkeypatch.setattr(client.fake, "speak", broken)
    r = client.post("/api/voice/speak", json={"style": "English", "text": "answer"})
    assert r.status_code == 503 and "private text" not in r.text
    monkeypatch.setattr(client.fake, "transcribe", broken)
    r = upload(client, recording())
    assert r.status_code == 503 and "private text" not in r.text


def test_local_speech_adapters_use_pinned_paths(monkeypatch):
    import faster_whisper
    import piper_tts

    loaded = []

    class Whisper:
        def __init__(self, path, **options):
            assert path == str(voice.WHISPER_DIR) and options["local_files_only"] is True
            assert options["compute_type"] == "int8" and options["device"] == "cpu"
            loaded.append("stt")

        def transcribe(self, samples, **options):
            assert options["language"] == "hi" and options["task"] == "transcribe"
            assert options["vad_filter"] and samples.size > 0
            return iter([SimpleNamespace(text=" नमस्ते ")]), SimpleNamespace(language="hi")

    class LocalVoice:
        @classmethod
        def load(cls, path, config_path, use_cuda):
            assert path == str(voice.PIPER_DIR / voice.HI)
            assert config_path == path + ".json" and not use_cuda
            loaded.append("hi")
            return cls()

        def synthesize_wav(self, text, wav):
            assert text == "नमस्ते"
            wav.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
            wav.writeframes(b"\x01\x00" * 100)

    monkeypatch.setattr(faster_whisper, "WhisperModel", Whisper)
    monkeypatch.setattr(piper_tts, "PiperVoice", LocalVoice)
    monkeypatch.setattr(voice, "require_assets", lambda key: None)
    voice._piper.cache_clear()
    voice._whisper.cache_clear()
    try:
        for _ in range(2):
            transcript = voice.FasterWhisper().transcribe(voice.decode(recording()), "hi")
            assert transcript.text == "नमस्ते"
            wav = voice.Piper().speak(transcript.text, "hi")
            assert wav.startswith(b"RIFF")
        assert loaded == ["stt", "hi"]
    finally:
        voice._piper.cache_clear()
        voice._whisper.cache_clear()


def test_local_integrity_check(tmp_path):
    from app.voice_assets import Asset

    path = tmp_path / "fixture"
    path.write_bytes(b"hello\n")
    asset = Asset(path, "fixture", 6, "ce013625030ba8dba906f756967f9e9ca394464a")
    assert asset.check(path)
    path.write_bytes(b"jello\n")
    assert not asset.check(path)


@pytest.mark.parametrize("selected", [None, "en", "hi"])
@pytest.mark.parametrize("detected", ["en", "hi"])
def test_script_context_follows_selected_or_detected_language(monkeypatch, selected, detected):
    language = selected or detected
    samples = np.ones(16000, dtype=np.float32)

    class Model:
        def detect_language(self, audio):
            assert selected is None and audio is samples
            return detected, 0.98, []

        def transcribe(self, audio, **options):
            assert audio is samples and options["language"] == language
            assert options["initial_prompt"] == ("नमस्ते।" if language == "hi" else None)
            assert options["temperature"] == 0.0
            assert options["without_timestamps"] and options["no_repeat_ngram_size"] > 0
            return iter([SimpleNamespace(text="speech")]), SimpleNamespace(language=language)

    monkeypatch.setattr(voice, "_whisper", Model)
    result = voice.FasterWhisper().transcribe(samples, selected)
    assert result.language == language and result.text == "speech"
