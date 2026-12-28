"""English with Supertonic 3: a natural voice that runs on this laptop.

Model: Supertone/supertonic-3 (OpenRAIL-M licence), 99 million parameters, 44.1 kHz. On the
laptop's processor it needs about half of the time that it then speaks. What Jinn says again
and again ("Next one.") is therefore kept, so it comes at once.
"""

from __future__ import annotations

import functools
import hashlib
import os
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

import numpy as np

from ..system import hardware, place
from .ears import WANTED

MODEL = Path(os.environ.get("JINN_SUPERTONIC", place.DATA / "models/supertonic-3"))
VOICES = {"grace": "F1", "linda": "F3", "arthur": "M1", "henry": "M3"}
STEPS = 6  # on 28 Dec 2026 it went down to 3 on a hot laptop, and that sounded hollow, like an echo. Never fewer than this
READY = place.DATA / "voice-ready"
_kept: OrderedDict[tuple[str, str], np.ndarray] = OrderedDict()
_lock = threading.Lock()


class Unwanted(Exception):
    pass


def problem() -> str:
    """Why this voice cannot speak, or nothing. "Not installed" was said for every reason until 29 Dec 2026, and he fetched
    a voice again that had been there all the time."""
    if not (MODEL / "onnx/vector_estimator.onnx").is_file():
        return "it is not here yet"
    try:
        import supertonic  # noqa: F401
    except (ImportError, OSError) as exc:
        return f"its program does not start ({exc})"
    return ""


def installed() -> bool:
    return not problem()


@functools.lru_cache(maxsize=1)
def _load():
    from supertonic import TTS

    import onnxruntime

    first = onnxruntime.InferenceSession.__init__

    def quiet(self, path, sess_options=None, *rest, **more):  # threads that wait must not burn the processor meanwhile
        options = sess_options or onnxruntime.SessionOptions()
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        first(self, path, options, *rest, **more)
        run = self.run

        def step(*args, **kw):  # the voice is made in many small steps: after "stop" the rest of them would only keep the ears waiting
            if not WANTED.get()():
                raise Unwanted("nobody waits for this sentence any more")
            return run(*args, **kw)

        self.run = step

    onnxruntime.InferenceSession.__init__ = quiet
    try:
        return TTS(model_dir=str(MODEL), auto_download=False, intra_op_num_threads=hardware.threads("voice"))
    finally:
        onnxruntime.InferenceSession.__init__ = first


@functools.lru_cache(maxsize=None)
def _style(voice: str):
    return _load().get_voice_style(VOICES[voice])


def prepare(texts: list[str], voice: str, wait: Any) -> int:
    """What Jinn says again and again is made once, in a quiet moment, and then lies ready on the disk: on a busy laptop
    a short sentence took four seconds to make. wait: says whether somebody needs the computer now."""
    made = 0
    for text in texts:
        while wait():
            time.sleep(4)
        synthesize(text, voice, keep=True)
        made += 1
    return made


def synthesize(text: str, voice: str = "grace", keep: bool = False) -> dict:
    voice = voice if voice in VOICES else "grace"
    key = (voice, text)
    with _lock:
        audio = _kept.get(key)
        ready = READY / f"{hashlib.blake2b(f'{voice}|{STEPS}|{text}'.encode(), digest_size=12).hexdigest()}.npy"
        if audio is None and len(text) < 110 and ready.is_file():
            try:
                audio = np.load(ready).astype(np.float32) / 32767
                _kept[key] = audio
            except (OSError, ValueError):
                audio = None
        if audio is None:
            made, _ = _load().synthesize(text, voice_style=_style(voice), lang="en", total_steps=STEPS, speed=1.05)
            audio = np.asarray(made, np.float32).reshape(-1)
            audio = audio / max(0.01, float(np.abs(audio).max())) * 0.9
            if len(text) < 70:
                _kept[key] = audio
                while len(_kept) > 80:
                    _kept.popitem(last=False)
            if keep and len(text) < 110:
                READY.mkdir(parents=True, exist_ok=True)
                np.save(ready, (audio * 32767).astype(np.int16))
        else:
            _kept.move_to_end(key)
    return {"audio": audio, "sample_rate": int(getattr(_load(), "sample_rate", 44100)), "duration": 0.0, "backend": "supertonic", "voice": voice, "language": "en"}
