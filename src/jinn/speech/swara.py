"""Bengali text-to-speech using the tiny-swara ONNX model.

Provides two voices:
  - BF: Female speaker
  - BM: Male speaker

Model: tiny-swara-int8.onnx with Bengali frontend (espeak-ng patched tiny-voca)
Execution: CPU-only via ONNX Runtime
Output: 24 kHz mono float32 audio

License: MIT (see LICENSE in model directory)
Attribution: Xeven7/tiny-swara (HuggingFace)
"""

from __future__ import annotations

import os
import sys
import time
import numpy as np
import soundfile as sf
from pathlib import Path
from typing import Optional

# Add model path to sys.path so we can import the inference module
_MODEL_DIR = Path(os.environ.get(
    "TINY_SWARA_MODEL_DIR",
    str(Path.home() / ".local/share/jinn/models/tiny-swara")
))

sys.path.insert(0, str(_MODEL_DIR))

# Set required environment variables BEFORE importing tiny_voca
os.environ["TINY_VOCA_INVENTORY"] = str(_MODEL_DIR / "inventory.json")
os.environ["TINY_VOCA_LEXICON"] = str(_MODEL_DIR / "lexicon.json")
os.environ.setdefault("TINY_VOCA_FRONTEND", "espeak")

from tiny_voca import text as frontend  # noqa: E402


# ─── Model constants ──────────────────────────────────────────────────────

SPEAKERS = ["BF", "BM"]
SAMPLE_RATE = 24000  # from config.json

# Model path candidates
_MODEL_CANDIDATES = [
    _MODEL_DIR / "onnx" / "tiny-swara-int8.onnx",
    _MODEL_DIR / "tiny-swara-int8.onnx",
]


def _find_model_path() -> Path:
    """Find the ONNX model file."""
    for p in _MODEL_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError(
        f"tiny-swara model not found. Searched: {_MODEL_CANDIDATES}"
    )


# ─── TinySwara class (adapted from official inference.py) ────────────────

class TinySwara:
    """Adapter for the tiny-swara Bengali TTS model."""

    def __init__(
        self,
        model_path: str | Path | None = None,
        voice: str = "BF",
        speed: float = 1.0,
        pitch_shift: float = 0.0,
        pitch_range: float = 1.0,
    ):
        if voice not in SPEAKERS:
            raise ValueError(f"Unknown voice {voice!r}. Available voices: {', '.join(SPEAKERS)}")

        self.voice = voice
        self.voice_id = SPEAKERS.index(voice)
        self.speed = float(speed)
        self.pitch_shift = float(pitch_shift)
        self.pitch_range = float(pitch_range)
        self.model_path = _find_model_path() if model_path is None else Path(model_path)

        import onnxruntime as ort

        self.session = ort.InferenceSession(
            str(self.model_path),
            providers=["CPUExecutionProvider"],
        )

        # Verify required inputs exist
        required_inputs = {"tokens", "stress", "voice", "speed", "pitch_shift", "pitch_range"}
        actual_inputs = {item.name for item in self.session.get_inputs()}
        missing = required_inputs - actual_inputs
        if missing:
            raise RuntimeError(
                f"ONNX model is missing expected inputs: {sorted(missing)}. "
                f"Found: {sorted(actual_inputs)}"
            )

    # ── Phonemization ──────────────────────────────────────────────────

    def _phonemize(self, text: str):
        """Convert Bengali text to phonemes using the patched tiny-voca frontend."""
        phones = frontend.phonemize(text)

        # One odd sound is left out; it must not silence the whole sentence.
        if phones.unknown and not len(phones.ids):
            raise ValueError(
                f"Unmapped phonemes in {text!r}: {phones.unknown}. "
                "Check inventory.json and lexicon.json."
            )

        return phones

    # ── Synthesis ──────────────────────────────────────────────────────

    def synthesize_chunk(self, text: str) -> np.ndarray:
        """Generate one sentence/utterance and return mono float32 audio."""
        phones = self._phonemize(text)

        inputs = {
            "tokens": np.asarray([phones.ids], dtype=np.int64),
            "stress": np.asarray([phones.stress], dtype=np.int64),
            "voice": np.asarray([self.voice_id], dtype=np.int64),
            "speed": np.asarray([self.speed], dtype=np.float32),
            "pitch_shift": np.asarray([self.pitch_shift], dtype=np.float32),
            "pitch_range": np.asarray([self.pitch_range], dtype=np.float32),
        }

        audio, _durations = self.session.run(["audio", "durations"], inputs)
        wave = np.asarray(audio[0], dtype=np.float32).reshape(-1)

        if wave.size == 0 or not np.isfinite(wave).all():
            raise RuntimeError("ONNX model returned empty or non-finite audio.")

        peak = float(np.max(np.abs(wave)))
        if peak > 0:
            wave = wave * (0.9 / peak)

        return wave

    def synthesize(self, text: str) -> np.ndarray:
        """Generate a complete utterance by joining sentence audio chunks."""
        # Split at sentence boundaries
        import re

        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            raise ValueError("Text is empty.")

        # Add sentence endings if missing
        if not re.search(r"[.!?।…]\s*$", text):
            text += "।"

        # Split and synthesize each sentence
        parts = re.split(r"(?<=[.!?।…])\s+", text)
        chunks = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if not re.search(r"[.!?।…][\"'’”)\]㈱]*$", part):
                part += "।"
            chunks.append(self.synthesize_chunk(part))

        if len(chunks) == 1:
            return chunks[0]
        return np.concatenate(chunks)

    def save(self, text: str, output_path: str | Path) -> Path:
        """Save synthesized audio to a WAV file."""
        output_path = Path(output_path)
        if not output_path.is_absolute():
            output_path = Path.cwd() / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        audio = self.synthesize(text)
        pcm = np.clip(audio * 32767.0, -32768, 32767).astype("<i2")
        with wave.open(str(output_path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(SAMPLE_RATE)
            f.writeframes(pcm.tobytes())
        return output_path


# ─── High-level API ─────────────────────────────────────────────────────

def synthesize(
    text: str,
    voice: str = "BF",
    speed: float = 1.0,
    pitch_shift: float = 0.0,
    pitch_range: float = 1.0,
) -> dict:
    """Synthesize Bengali text and return audio data.

    Returns dict with keys:
      - 'audio': numpy float32 array (mono)
      - 'sample_rate': 24000
      - 'duration': seconds
      - 'voice': 'BF' or 'BM'
    """
    start = time.time()
    tts = TinySwara(voice=voice, speed=speed, pitch_shift=pitch_shift, pitch_range=pitch_range)
    audio = tts.synthesize(text)
    duration = time.time() - start

    return {
        "audio": audio,
        "sample_rate": SAMPLE_RATE,
        "duration": duration,
        "voice": voice,
        "text": text,
    }


def save_wav(
    text: str,
    output_path: str | Path,
    voice: str = "BF",
    speed: float = 1.0,
    pitch_shift: float = 0.0,
    pitch_range: float = 1.0,
) -> Path:
    """Synthesize Bengali text and save to WAV file."""
    tts = TinySwara(voice=voice, speed=speed, pitch_shift=pitch_shift, pitch_range=pitch_range)
    return tts.save(text, output_path)


# ─── Voice selection ────────────────────────────────────────────────────

def list_voices() -> list[str]:
    """Return available voices: ['BF', 'BM']"""
    return SPEAKERS.copy()


# ─── Batch synthesis ───────────────────────────────────────────────────

def synthesize_batch(texts: list[str], voice: str = "BF", speed: float = 1.0) -> list[dict]:
    """Synthesize multiple texts and return results."""
    results = []
    for text in texts:
        result = synthesize(text, voice=voice, speed=speed)
        results.append(result)
    return results