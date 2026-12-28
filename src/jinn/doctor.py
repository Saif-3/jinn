"""Looks whether every part of Jinn works on this computer, and says what to do where it does not.

    python -m jinn.doctor            everything that can be tried without disturbing anybody
    python -m jinn.doctor --window   also opens Jinn's window for a moment and keeps a picture of it

It presses no key, moves no mouse, opens no camera and no microphone, and changes no volume.
"""

from __future__ import annotations

import asyncio
import importlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

from .system import machine, place

NEEDED = {
    "aiohttp": "the server", "numpy": "everything", "PIL": "pictures", "psutil": "the state of the computer", "onnxruntime": "ears and voices", "sherpa_onnx": "ears",
    "faster_whisper": "ears", "supertonic": "the English voice", "kokoro_onnx.tokenizer": "the Bangla voice", "rapidocr": "reading the screen", "cv2": "camera and pictures", "pypdfium2": "PDF", "av": "sound and films",
}  # fmt: skip


def _try(what: Callable[[], Any]) -> tuple[bool, str]:
    try:
        said = what()
        return True, "" if said is None else str(said)
    except Exception as exc:  # noqa: BLE001 - whatever it is, it is to be told
        return False, f"{type(exc).__name__}: {str(exc)[:220]}"


def _of(name: str, code: str) -> str:
    """Tried in the Python of its own part."""
    done = subprocess.run([str(place.python_of(name)), "-c", code], capture_output=True, text=True, timeout=120, **machine.NO_WINDOW)
    if done.returncode:
        raise RuntimeError((done.stderr.strip().splitlines() or ["it ended"])[-1])
    return done.stdout.strip()


def _desktop() -> str:
    from .windows import DESKTOP

    found = asyncio.run(DESKTOP.windows())
    return f"{len(found)} windows: {', '.join(sorted({w.program for w in found}))[:140]}"


def _screen() -> str:
    from . import reach

    words = asyncio.run(reach.read_screen())
    return f"{len(words)} pieces of text read"


def _player() -> str:
    from . import media

    return f"{len(asyncio.run(media.players()))} programs play something"


def _eye() -> str:
    """Hand control from its start to the first word, on a film instead of the camera: it has to load everything while Jinn's line to it is open."""
    from .hands import MODEL, PYTHON

    if not MODEL.is_file():
        return "the model of the hands is not here yet"
    film = Path(tempfile.gettempdir()) / "jinn-doctor.avi"
    made = "import cv2,sys,numpy as n; w=cv2.VideoWriter(sys.argv[1],cv2.VideoWriter_fourcc(*'MJPG'),30,(640,480)); [w.write(n.full((480,640,3),90,n.uint8)) for _ in range(90)]; w.release()"
    subprocess.run([str(PYTHON), "-c", made, str(film)], capture_output=True, timeout=60, check=True, **machine.NO_WINDOW)
    child = subprocess.Popen([str(PYTHON), str(Path(__file__).with_name("hand_camera.py")), str(MODEL), str(film)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", **machine.NO_WINDOW)
    clock = threading.Timer(60, child.kill)
    clock.start()
    try:
        first = child.stdout.readline().strip()  # type: ignore[union-attr]
    finally:
        clock.cancel()
        child.kill()
        film.unlink(missing_ok=True)
    if "ready" not in first:
        raise RuntimeError(first or "it did not say a word in a minute")
    return "it sees"


def _server() -> str:
    port = "8795"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        env = os.environ | {"PYTHONPATH": str(Path(__file__).resolve().parents[1]), "PYTHONUTF8": "1", "JINN_PORT": port, "JINN_DATA": folder, "JINN_CONFIG": folder, "JINN_NOTIFY": "no"}
        child = subprocess.Popen([sys.executable, "-m", "jinn.server"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, **machine.NO_WINDOW)
        try:
            for _ in range(120):
                if child.poll() is not None:
                    raise RuntimeError((child.stderr.read().strip().splitlines() or ["it ended"])[-1])
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=3) as answer:
                        json.loads(answer.read())
                    break
                except OSError:
                    time.sleep(0.5)
            else:
                raise RuntimeError("it did not answer in a minute")
            out = []
            for path in ("/", "/ui/app.js", "/api/space", "/api/vitals", "/api/store", "/api/growth", "/api/settings", "/api/judge", "/api/words", "/api/gemini", "/api/claude", "/api/sounds"):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=30) as answer:
                        answer.read()
                except OSError as exc:
                    out.append(f"{path} {exc}")
            if out:
                raise RuntimeError("; ".join(out))
            if "--window" in sys.argv:
                return _window(env, port)
        finally:
            child.terminate()
            child.wait(15)
    return "it starts and answers"


def _window(env: dict, port: str) -> str:
    from .start import _window_python

    python = _window_python()
    if not python:
        raise RuntimeError("PySide6 is not installed, so there is no window. Jinn then opens in the browser")
    picture = Path(os.environ.get("JINN_WINDOW_CHECK") or Path(tempfile.gettempdir()) / "jinn-window.png").absolute()
    done = subprocess.run([python, "-m", "jinn.desktop", f"http://127.0.0.1:{port}/"], env=env | {"JINN_WINDOW_CHECK": str(picture)}, capture_output=True, text=True, timeout=90, **machine.NO_WINDOW)
    if not picture.is_file() or "|" not in done.stdout:
        raise RuntimeError(f"the window did not draw: {done.stderr.strip()[-300:]}")
    return f"it starts, answers and draws ({done.stdout.strip().splitlines()[-1]}), picture in {picture}"


def look() -> list[tuple[str, bool, str]]:
    out = [("System", True, f"{machine.system()}, Python {sys.version.split()[0]}, {machine.memory()['total'] / 2**30:.0f} GB memory")]
    for name, what in NEEDED.items():
        good, said = _try(lambda name=name: importlib.import_module(name) and None)
        out.append((f"{what[0].upper()}{what[1:]} ({name.split('.')[0]})", good, said))
    out.append(("Hands (mediapipe)", *_try(lambda: _of("hands", "from mediapipe.tasks.python import vision; import mediapipe as m; print(m.__version__)"))))
    out.append(("The camera program", *_try(_eye)))
    out.append(("Bangla sounds (eSpeak)", *_try(lambda: _of("voice", "from kokoro_onnx.tokenizer import Tokenizer; Tokenizer(); from phonemizer.backend import EspeakBackend as E; print(len(E('bn').phonemize(['\\u0986\\u09ae\\u09bf']))==1)"))))
    out.append(("Battery, load, heat", *_try(lambda: f"{machine.battery()}, {machine.load()}%, {machine.heat()}")))
    out.append(("Windows on the desktop", *_try(_desktop)))
    out.append(("Eyes", *_try(_screen)))
    out.append(("Music and films", *_try(_player)))
    out.append(("Ollama", bool(place.program("ollama")), "" if place.program("ollama") else "Not installed. It is needed for the brain on this computer: https://ollama.com/download"))
    out.append(("Jinn's server", *_try(_server)))
    return out


def main() -> int:
    bad = 0
    for name, good, said in look():
        bad += not good
        print(f"{'ok  ' if good else 'MISS'} {name}{': ' if said else ''}{said}", flush=True)
    print("Everything works." if not bad else f"{bad} of these need attention.")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
