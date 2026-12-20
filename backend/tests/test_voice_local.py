"""Opt-in offline engine smoke tests, using synthetic speech instead of a microphone."""

import io
import os
import re
import socket
import time
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import library, vaani

pytestmark = pytest.mark.skipif(
    os.getenv("VAANI_VOICE_REAL") != "1", reason="requires installed Piper and Whisper models"
)


@pytest.mark.parametrize(
    "style,language,question,keyword",
    [
        ("English", "en", "What is the file upload size limit?", r"upload|limit"),
        ("Hindi", "hi", "फ़ाइल अपलोड करने की सीमा कितनी है?", r"अपलोड|सीमा|फाइल|फ़ाइल"),
    ],
)
def test_offline_round_trip(monkeypatch, tmp_path, style, language, question, keyword):
    monkeypatch.setattr(library, "ROOT", tmp_path)
    connect = socket.socket.connect

    def loopback_only(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            assert address[0] in {"127.0.0.1", "::1"}
        return connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", loopback_only)
    with TestClient(vaani.app) as client:
        setup = client.get("/api/voice").json()
        assert setup["stt"] and setup["tts"][language], setup
        started = time.perf_counter()
        result = client.post("/api/voice/speak", json={"text": question, "style": style})
        audio = result.raise_for_status().content
        spoken = time.perf_counter()
        with wave.open(io.BytesIO(audio)) as wav:
            duration = wav.getnframes() / wav.getframerate()
            assert duration > 0.2 and wav.getsampwidth() == 2 and wav.getnchannels() == 1
            assert np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16).any()
        response = client.post(
            "/api/voice/transcribe",
            files={"file": ("clip.wav", audio, "audio/wav")},
            data={"language": language},
        )
        transcript = response.raise_for_status().json()
        print(
            style,
            "WAV seconds",
            round(duration, 2),
            "TTS seconds",
            round(spoken - started, 2),
            "STT seconds",
            round(time.perf_counter() - spoken, 2),
            transcript,
            flush=True,
        )
        assert transcript["language"] == language
        assert re.search(keyword, transcript["text"], re.I)
    assert not list(tmp_path.iterdir())
