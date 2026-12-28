"""English with Supertonic 3: a natural voice that runs on this laptop.

Model: Supertone/supertonic-3 (OpenRAIL-M licence), 99 million parameters, 44.1 kHz. On the
laptop's processor it needs about half of the time that it then speaks. What Jinn says again
and again ("Next one.") is therefore kept, so it comes at once.
"""

from __future__ import annotations

import functools
import os
import threading
from collections import OrderedDict
from pathlib import Path

import numpy as np

from ..system import hardware, place

MODEL = Path(os.environ.get("JINN_SUPERTONIC", place.DATA / "models/supertonic-3"))
VOICES = {"grace": "F1", "linda": "F3", "arthur": "M1", "henry": "M3"}
STEPS = 6  # on 28 Dec 2026 it went down to 3 on a hot laptop, and that sounded hollow, like an echo. Never fewer than this
_kept: OrderedDict[tuple[str, str], np.ndarray] = OrderedDict()
_lock = threading.Lock()


def installed() -> bool:
    if not (MODEL / "onnx/vector_estimator.onnx").is_file():
        return False
    try:
        import supertonic  # noqa: F401
    except ImportError:
        return False
    return True


@functools.lru_cache(maxsize=1)
def _load():
    from supertonic import TTS

    import onnxruntime

    first = onnxruntime.InferenceSession.__init__

    def quiet(self, path, sess_options=None, *rest, **more):  # threads that wait must not burn the processor meanwhile
        options = sess_options or onnxruntime.SessionOptions()
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        first(self, path, options, *rest, **more)

    onnxruntime.InferenceSession.__init__ = quiet
    try:
        return TTS(model_dir=str(MODEL), auto_download=False, intra_op_num_threads=hardware.threads("voice"))
    finally:
        onnxruntime.InferenceSession.__init__ = first


@functools.lru_cache(maxsize=None)
def _style(voice: str):
    return _load().get_voice_style(VOICES[voice])


def synthesize(text: str, voice: str = "grace") -> dict:
    voice = voice if voice in VOICES else "grace"
    key = (voice, text)
    with _lock:
        audio = _kept.get(key)
        if audio is None:
            made, _ = _load().synthesize(text, voice_style=_style(voice), lang="en", total_steps=STEPS, speed=1.05)
            audio = np.asarray(made, np.float32).reshape(-1)
            audio = audio / max(0.01, float(np.abs(audio).max())) * 0.9
            if len(text) < 70:
                _kept[key] = audio
                while len(_kept) > 80:
                    _kept.popitem(last=False)
        else:
            _kept.move_to_end(key)
    return {"audio": audio, "sample_rate": int(getattr(_load(), "sample_rate", 44100)), "duration": 0.0, "backend": "supertonic", "voice": voice, "language": "en"}
