"""Opt-in real voice → browser → document answer → playback on a temporary library."""

import os
import socket
import subprocess
import time
from pathlib import Path
from queue import Empty, Queue
from threading import Thread

import pytest
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.testclient import TestClient

from app import library, vaani


@pytest.mark.skipif(
    os.getenv("VAANI_VOICE_BROWSER") != "1",
    reason="requires built frontend, Chrome, speech models, BGE-M3 and local Ollama",
)
def test_browser_voice(tmp_path, monkeypatch):
    chrome = Path(
        os.getenv("VAANI_CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    )
    assert chrome.is_file(), "Set VAANI_CHROME to your Chrome or Edge executable"
    root = tmp_path / "library"
    monkeypatch.setattr(library, "ROOT", root)
    connect = socket.socket.connect

    def local_only(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            assert address[0] in ("127.0.0.1", "::1")
        return connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", local_only)
    guide = Path(__file__).resolve().parents[2] / "docs/vaani-phase-1.md"
    with TestClient(vaani.app) as client:
        index = client.get("/").raise_for_status().text
        setup = client.get("/api/documents").raise_for_status().json()["setup"]
        assert not setup, setup
        client.post(
            "/api/documents", files={"file": (guide.name, guide.read_bytes())}
        ).raise_for_status()

    # Keep the driver and result channel entirely outside the production app.
    test = FastAPI()
    events = Queue()
    driver = Path(__file__).with_name("voice_browser.js").read_text(encoding="utf8")

    @test.get("/smoke")
    def page():
        return HTMLResponse(index.replace("</body>", f"<script>{driver}</script></body>"))

    @test.post("/event")
    def event(report: dict):
        events.put(report)

    test.mount("/", vaani.app)
    server = uvicorn.Server(uvicorn.Config(test, log_level="warning"))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            deadline = time.monotonic() + 15
            while not server.started:
                assert worker.is_alive() and time.monotonic() < deadline
                time.sleep(0.05)
            command = [
                str(chrome),
                "--headless=new",
                "--mute-audio",
                "--disable-extensions",
                "--disable-gpu",
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
                "--renderer-process-limit=2",
                "--use-fake-device-for-media-stream",
                "--no-first-run",
                "--disable-background-networking",
                "--disable-sync",
                "--disable-component-update",
                "--no-proxy-server",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                "--autoplay-policy=no-user-gesture-required",
                f"--user-data-dir={tmp_path / 'browser'}",
                f"http://127.0.0.1:{port}/smoke",
            ]
            with subprocess.Popen(
                command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            ) as browser:
                try:
                    for style in ["English", "Hindi"]:
                        for stage in ["transcript", "answer", "stopped", "ended"]:
                            try:
                                report = events.get(timeout=390 if stage == "answer" else 90)
                            except Empty:
                                pytest.fail(
                                    f"No {style} {stage} event. Browser exit {browser.poll()}"
                                )
                            print(report, flush=True)
                            if "error" in report:
                                pytest.fail(report["error"])
                            assert report.get("stage") == stage and report["style"] == style, report
                finally:
                    browser.terminate()
        finally:
            server.should_exit = True
            worker.join(timeout=15)
    assert not worker.is_alive()
