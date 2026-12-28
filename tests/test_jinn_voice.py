"""Hearing, on every system: the recording has to be readable with the libraries that the installer brings."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
import pytest

import jinn
from jinn import server


def _wav(rate: int, channels: int = 1) -> bytes:
    t = np.arange(rate) / rate
    one = (np.sin(2 * np.pi * 220 * t) * 9000).astype("<i2")
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setparams((channels, 2, rate, 0, "NONE", ""))
        file.writeframes(np.repeat(one, channels).tobytes())
    return out.getvalue()


@pytest.mark.parametrize("rate, channels", [(16000, 1), (48000, 1), (44100, 2)])
def test_every_recording_becomes_the_same_kind_of_sound(rate, channels):
    audio = server.decoded(_wav(rate, channels))
    assert audio.dtype == np.float32 and abs(audio.size - 16000) < 400 and 0.2 < np.abs(audio).max() < 0.35


def test_nothing_uses_the_reader_that_breaks():
    from pathlib import Path

    for file in Path(server.__file__).parent.rglob("*.py"):
        text = file.read_text("utf-8")
        assert "import decode_audio" not in text and "faster_whisper.audio" not in text, file.name


def _page_function(*names: str) -> str:
    page = (Path(jinn.__file__).parent / "ui/app.js").read_text("utf-8")
    found = []
    for name in names:
        start = page.index(f"  function {name}(")
        found.append(page[start : page.index("\n  }\n", start) + 5])
    return "".join(found)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_its_own_voice_is_taken_out_of_what_he_said():
    cases = [
        ("it is 11 55 p m tell me a long story about a boy and his dog let me see", "it is 11 55 p m let me see", "tell me a long story about a boy and his dog"),
        ("let me see", "one moment let me see", ""),
        ("the main story today is about the election", "here is the news the main story today is about the election", ""),
        ("open my downloads folder", "here is the news the main story today", "open my downloads folder"),
        ("stop", "here is the news", "stop"),
        ("একটু আমি রাজি নাম", "একটু ভাবছি এক গ্রামে রাজু নামে এক ছেলে", ""),
        ("একটু ভাবছি ডাউনলোড ফোল্ডারটা খোলো", "একটু ভাবছি", "ডাউনলোড ফোল্ডারটা খোলো"),
    ]
    script = _page_function("like", "notOwn") + "console.log(JSON.stringify(JSON.parse(process.argv[1]).map(([a, b]) => { const w = a.split(' '), [x, y] = notOwn(w, b.split(' ')); return w.slice(x, y).join(' '); })))"
    out = subprocess.run(["node", "-e", script, json.dumps([c[:2] for c in cases])], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert json.loads(out) == [c[2] for c in cases]


def test_when_the_english_voice_cannot_start_another_one_speaks_and_the_reason_is_told(monkeypatch):
    monkeypatch.setattr(server.english_voice, "problem", lambda: "its program does not start (DLL load failed)")
    monkeypatch.setattr(server.piper_bn, "installed", lambda: True)
    monkeypatch.setattr(server.piper_bn, "synthesize", lambda text, voice: {"audio": np.ones(24000, np.float32) * 0.3, "sample_rate": 24000, "backend": "piper"})
    assert server._speech_wav(None, "It is four o'clock.", "nodi", "lily")[1] == "piper"
    monkeypatch.setattr(server.piper_bn, "installed", lambda: False)
    with pytest.raises(RuntimeError, match="DLL load failed"):
        server._speech_wav(None, "It is four o'clock.")


def test_the_report_holds_the_errors_and_not_his_words(monkeypatch, tmp_path):
    from jinn import health

    monkeypatch.setattr(health.place, "DATA", tmp_path)
    (tmp_path / "server.log").write_text("ImportError: DLL load failed\nheard: আমার গোপন কথা\nkey=abc123\n", "utf-8")
    told = health.report({"microphone": "", "camera": ""})
    assert "DLL load failed" in told and "গোপন" not in told and "abc123" not in told


def test_its_own_trained_brain_cannot_be_removed():
    import asyncio

    from jinn import store

    with pytest.raises(store.ToolError):
        asyncio.run(store.remove("jinn-qwen:2b"))
