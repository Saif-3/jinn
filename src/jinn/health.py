"""What he sends when something does not work: the state of every part in plain text. No words of his, no keys, no files."""

from __future__ import annotations

import importlib
import platform
import re
import sys
from pathlib import Path

from . import store
from .settings import SETTINGS
from .speech import english_voice, piper_bn
from .system import hardware, machine, place

_PARTS = ("onnxruntime", "sherpa_onnx", "faster_whisper", "supertonic", "soundfile", "kokoro_onnx", "phonemizer", "cv2", "av")


def _tail(name: str, lines: int = 30) -> list[str]:
    """The end of a log, without what somebody may have said and without his name in the paths."""
    try:
        text = (place.DATA / name).read_text("utf-8", errors="replace")
    except OSError:
        return ["(none)"]
    text = text.replace(str(Path.home()), "~")
    text = re.sub(r"(?i)(key=|bearer |token[=: ]+)\S+", r"\1…", text)
    return [re.sub(r"[\u0980-\u09ff].*", "…", line)[:260] for line in text.splitlines()[-lines:]] or ["(empty)"]


def _starts(name: str) -> str:
    try:
        module = importlib.import_module(name)
    except Exception as exc:  # any reason is worth knowing
        return f"{name}: FAILS, {type(exc).__name__}: {exc}"[:260]
    return f"{name}: {getattr(module, '__version__', 'ok')}"


def report(senses: dict) -> str:
    computer = hardware.shown()
    out = [
        f"Jinn report. {machine.system()}, Python {sys.version.split()[0]}, {platform.machine()}",
        f"Computer: {computer}",
        f"Microphone: {senses['microphone'] or 'allowed'} | Camera: {senses['camera'] or 'allowed'}",
        "Settings: " + ", ".join(f"{k}={v}" for k, v in SETTINGS.all().items()),
        "Parts: " + ", ".join(f"{p.id} {'ok' if store.there(p, set()) else 'MISSING'}" for p in store.PARTS if not p.ollama),
        f"English voice: {english_voice.problem() or 'ok'} | Bangla voice: {'ok' if piper_bn.installed() else 'MISSING'}",
        *map(_starts, _PARTS),
    ]
    for name in ("server.log", "window.log", "hands.log"):
        out += [f"--- {name}", *_tail(name)]
    return "\n".join(out)
