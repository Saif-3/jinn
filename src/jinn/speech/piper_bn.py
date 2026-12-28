"""Bengali with Piper: Bangladeshi and Indian Bengali speakers from Google's open recordings.

Voice: rhasspy/piper-voices bn_BD google medium. Speech data: OpenSLR 37 (CC BY-SA 4.0) and
CMU Indic. It was trained on top of an English voice, so English words inside a Bengali
sentence keep their sounds.
"""

from __future__ import annotations

import functools
import json
import os
import unicodedata
from pathlib import Path

import numpy as np

from ..system import hardware, place

MODEL = Path(os.environ.get("JINN_PIPER_BN", place.DATA / "models/piper-bn/bn_BD-google-medium.onnx"))
SPEAKERS = {"nodi": 12, "akash": 14, "rafi": 5, "tara": 15}  # chosen by how clearly two listening models understood them


def installed() -> bool:
    return MODEL.is_file()


@functools.lru_cache(maxsize=1)
def _load():
    import onnxruntime
    from kokoro_onnx.tokenizer import Tokenizer  # points phonemizer at the bundled eSpeak

    Tokenizer()
    from phonemizer.backend import EspeakBackend

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = hardware.threads("ears")
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    session = onnxruntime.InferenceSession(str(MODEL), options, providers=["CPUExecutionProvider"])
    config = json.loads(Path(f"{MODEL}.json").read_text(encoding="utf-8"))
    return session, config, EspeakBackend("bn", preserve_punctuation=True, with_stress=True, language_switch="remove-flags")


def synthesize(text: str, voice: str = "nodi") -> dict:
    session, config, espeak = _load()
    phonemes = unicodedata.normalize("NFD", espeak.phonemize([text.replace("।", ".")], strip=True)[0])
    known = config["phoneme_id_map"]
    ids = [*known["^"], *known["_"]]
    for phoneme in phonemes:
        if phoneme in known:
            ids += [*known[phoneme], *known["_"]]
    ids += known["$"]
    audio = session.run(
        None,
        {
            "input": np.array([ids], dtype=np.int64),
            "input_lengths": np.array([len(ids)], dtype=np.int64),
            "scales": np.array([0.45, 1.02, 0.4], dtype=np.float32),
            "sid": np.array([SPEAKERS.get(voice, SPEAKERS["nodi"])], dtype=np.int64),
        },
    )[0].reshape(-1)
    audio = audio / max(0.01, float(np.abs(audio).max())) * 0.9
    return {"audio": audio.astype(np.float32), "sample_rate": config["audio"]["sample_rate"], "duration": 0.0, "backend": f"piper-bn-{voice}"}
