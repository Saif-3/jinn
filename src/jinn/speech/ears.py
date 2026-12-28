"""Jinn's ears: speech to text for Bengali, English and the mix of both, on this laptop.

Built with Indic-Transcribe-Flex from Bodhan AI / AI4Bharat (Indic Open Model License),
on NVIDIA's Canary-1B-v2 (CC-BY-4.0). It writes English words in English letters inside
a Bengali sentence, which is how Saif talks. Whether he has finished his turn is judged
by Pipecat's Smart Turn (BSD-2-Clause) from the melody of his voice, not only a pause.

Two more ears help. English goes to NVIDIA's Parakeet Unified 0.6B. Measured
on 28 Dec 2026 against the Parakeet v2 before it: 3.3 instead of 4.4 wrong words in 100 on English
with an Indian accent, 21 instead of 22 on short commands in noisy rooms, in half the time. A list
of likely words given to the model (hotwords) made it five times slower and no better, so names
and commands are put right afterwards (jinn/heard.py). For Bengali a small Zipformer
by Sayed Shaun (CC-BY-SA-4.0) gives a second opinion in a few hundredths of a second, so the
brain can compare two versions of a word that was heard badly.
"""

from __future__ import annotations

import contextvars
import functools
import json
import os
import re
import unicodedata
from pathlib import Path

import numpy as np

from ..system import hardware, place

FOLDER = Path(os.environ.get("JINN_EARS", place.DATA / "models/indic-flex-kv"))
RATE = 16000
THREADS = 4
_START, _CONTEXT, _EMOTION, _PUNCTUATION, _NUMBERS, _NO_ROMAN, _NO_TIMES, _NO_SPEAKERS = 4, 7, 18, 5, 8, 11, 13, 15
_LANGUAGE = {"bn": 42, "en": 66}
_END = {1, 2, 3}  # no speech, padding, end


ENGLISH = next((f for f in (FOLDER.parent / "parakeet-unified-en", FOLDER.parent / "parakeet-en") if (f / "tokens.txt").is_file()), FOLDER.parent / "parakeet-en")
SECOND = FOLDER.parent / "bangla-zipformer"


def installed() -> bool:
    return all((FOLDER / name).is_file() for name in ("encoder.int8.onnx", "decoder.int8.onnx", "tokenizer.json"))


def _session(path: Path):
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = hardware.threads("ears")  # the fast cores; more only waits for the slow ones
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    ready = PACKED / path.name
    if ready.is_file() and _made_for() == onnxruntime.__version__:
        path = ready
    return onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


# The first ear is large: 1.5 GB of memory of its own, and when memory runs out Linux ends Jinn
# before anything else. Written down once in the arrangement this processor wants, it can be read
# straight from the disk's cache: 0.1 GB of its own, the same words, the same speed. It is only
# valid for one version of onnxruntime; for another one the original is used until pack() ran again.
PACKED = FOLDER.with_name(FOLDER.name + "-packed")


def _made_for() -> str:
    try:
        return (PACKED / "made-for.txt").read_text("utf-8").strip()
    except OSError:
        return ""


def pack() -> None:
    """python -c "from jinn.speech.ears import pack; pack()" needs 3 GB of disk and half a minute."""
    import onnxruntime

    PACKED.mkdir(exist_ok=True)
    (PACKED / "made-for.txt").unlink(missing_ok=True)
    for name in ("encoder.int8.onnx", "decoder.int8.onnx"):
        options = onnxruntime.SessionOptions()
        options.optimized_model_filepath = str(PACKED / name)
        for key, value in (
            ("session.optimized_model_external_initializers_file_name", f"{name}.data"),
            ("session.optimized_model_external_initializers_min_size_in_bytes", "1024"),
            ("session.save_external_prepacked_constant_initializers", "1"),
        ):
            options.add_session_config_entry(key, value)
        onnxruntime.InferenceSession(str(FOLDER / name), options, providers=["CPUExecutionProvider"])
    (PACKED / "made-for.txt").write_text(onnxruntime.__version__, "utf-8")


WANTED: contextvars.ContextVar = contextvars.ContextVar("wanted", default=lambda: True)  # does anybody still wait for these words?


@functools.lru_cache(maxsize=1)
def _model():
    pieces = json.loads((FOLDER / "tokenizer.json").read_text("utf-8"))["pieces"]
    return _session(FOLDER / "encoder.int8.onnx"), _session(FOLDER / "decoder.int8.onnx"), pieces


@functools.lru_cache(maxsize=1)
def _allowed() -> np.ndarray:
    """Only Bengali, English, numbers and signs may be written: no other script can slip in."""
    _, _, pieces = _model()
    other = [i for i, piece in enumerate(pieces) if any(ord(c) > 0x24F and not 0x964 <= ord(c) <= 0x9FF and not 0x2000 <= ord(c) <= 0x25FF for c in piece)]
    mask = np.zeros(len(pieces), np.float32)
    mask[other] = -1e9
    return mask


@functools.lru_cache(maxsize=2)
def _sherpa(folder: Path):
    if not (folder / "tokens.txt").is_file():
        return None
    try:
        import sherpa_onnx
    except ImportError:
        return None
    ending = ".int8.onnx" if folder == ENGLISH else ".onnx"
    more = {"model_type": "nemo_transducer", "decoding_method": "greedy_search"} if folder == ENGLISH else {"decoding_method": "modified_beam_search", "max_active_paths": 4}
    files = {name: str(folder / f"{name}{ending}") for name in ("encoder", "decoder", "joiner")}
    return sherpa_onnx.OfflineRecognizer.from_transducer(**files, tokens=str(folder / "tokens.txt"), num_threads=hardware.threads("ears"), sample_rate=RATE, feature_dim=80, **more)


def _ask(folder: Path, audio: np.ndarray) -> str:
    listener = _sherpa(folder)
    if listener is None:
        return ""
    stream = listener.create_stream()
    stream.accept_waveform(RATE, audio.astype(np.float32))
    listener.decode_stream(stream)
    return " ".join(stream.result.text.split())


def surely_english(audio: np.ndarray, voiced: float, before: str = "") -> str:
    """The words, when the English ear is sure of every one of them. Then the large first ear, which
    needs three times as long, is not asked at all.

    Measured on 287 recordings of him (28 Dec 2026): two of three English sentences pass, and of 41
    Bengali or mixed ones only those that were English but for one small word. The ear is also sure
    of the two English words in "Download folder-এ যাও তারপর একটা", so there must be enough words
    for the time in which somebody spoke."""
    listener = _sherpa(ENGLISH)
    if listener is None:
        return ""
    stream = listener.create_stream()
    stream.accept_waveform(RATE, audio.astype(np.float32))
    listener.decode_stream(stream)
    text, sure = " ".join(stream.result.text.split()), list(stream.result.ys_log_probs or [])
    if not text or not sure or not re.search(r"[A-Za-z]{2}", text):
        return ""
    least = {"en": -0.17, "bn": -0.05}.get(before, -0.15)
    return text if float(np.mean(sure)) > least and len(re.sub(r"\W", "", text)) >= 7.5 * voiced else ""


def only_words(audio: np.ndarray) -> str:
    """What the English ear alone makes of it."""
    return _ask(ENGLISH, audio)


# Breath, a chair or a fan often become one of these. People say them too, but then longer.
_SMALL = re.compile(unicodedata.normalize("NFC", r"^(?:\W*(?:হ্যাঁ|হ্যা|হুম+|হু|উম+|আ+|আহ|আমি|এ|ও|ya|yeah|uh+|um+|hm+|mm+|mhm|oh|ah|i|you|okay)\W*)+$"), re.I)


def phantom(text: str, audio: np.ndarray, voiced: float) -> bool:
    """Words that nobody said. In 149 of his recordings six were noise that had become a lone "হ্যাঁ",
    "আমি" or "ya ya". The English ear hears nothing, or only a hum, in those."""
    if text.strip(" .") == "REDACTED":  # learned from its lessons, never said by anybody
        return True
    if not _SMALL.match(unicodedata.normalize("NFC", text)):
        return False
    if voiced < 0.3:
        return True
    other = _ask(ENGLISH, audio)
    return bool(_sherpa(ENGLISH)) and (not other or bool(re.fullmatch(r"(?i)\W*(?:u+h+|u+m+|h+m+|m+-?h?m+|a+h+|o+h+|\W)+", other)))


def english_first(text: str, audio: np.ndarray, before: str = "", ask=None) -> str:
    """He mostly speaks English. The first ear often writes a short English word in Bengali letters
    ("দিস" for "this", "দেন swipe up"), because it takes his accent for Bengali. So one or two
    Bengali words only count when he was speaking Bengali before; ask(audio) decides when nothing
    was said before. A real Bengali sentence has more of them and stays as it is."""
    bengali, latin = re.findall(r"[\u0980-\u09ff]+", text), re.findall(r"[A-Za-z]+", text)
    if not bengali or before == "bn" and len(bengali) >= len(latin):
        return text
    # "Download folder-এ যাও" (28 Dec 2026) was heard rightly and then turned into "Downloads folder a jaw":
    # a Bengali ending on an English word, with a Bengali verb behind it, is how he mixes both, never his accent.
    if _MIXED.search(unicodedata.normalize("NFC", text)):
        return text
    if len(bengali) >= 3 and len(bengali) * 2 >= len(latin) or _SURE.search(unicodedata.normalize("NFC", text)) and len(latin) < 2:
        return text
    if not before and len(bengali) >= len(latin) and ask is not None and ask(audio) == "bn":
        return text
    if len(latin) >= 8 and len(bengali) < 3:  # hearing fifteen seconds twice takes too long for one stray word
        return " ".join(re.sub(r"[\u0980-\u09ff]+", "", text).split())
    # A long sentence with a stray "তো": the same ear got the rest right, so it writes it again in
    # English. One or two words: the English ear is better at those.
    for ear in (lambda: hear(audio, "en-mixed")[0], lambda: _ask(ENGLISH, audio))[:: 1 if len(latin) > 3 else -1]:
        if (heard := ear()) and not re.search(r"[\u0980-\u09ff]", heard):
            return heard
    return text


# Short and surely Bengali, also in the middle of an English talk.
_SURE = re.compile(unicodedata.normalize("NFC", r"ঠিক আছে|ধন্যবাদ|কেমন আছ|থামো|চুপ|বন্ধ কর|শোনো|করো|খোলো|বলো|দাও|চালাও|দেখাও"))


_MIXED = re.compile(unicodedata.normalize("NFC", r"[A-Za-z]-?(?:এ|তে|টা|টাতে|টায়|টাকে|র|এর|কে|গুলো|গুলা|ে)\s+(?:[A-Za-z\u0980-\u09ff-]+\s+){0,2}(?:যাও|চলো|আসো|আসেন|যান|খোলো|খুলো|খুলে|দেখাও|দাও|দেও|করো|কর|করেন|বানাও|সাজাও|চালাও|নাও|নামাও|সরাও|মুছো|লেখো|রাখো|পাঠাও|বলো|খোঁজো|বন্ধ)"))

# ── Coughs, sneezes and a cleared throat ─────────────────────────────────
# A voice detector takes them for speech, and the ears then find words in them ("হ্যাঁ", "Put it
# down"). A small model that knows 527 everyday sounds (CED-tiny, Apache-2.0) tells them apart.
# Of 52 recorded coughs and sneezes 14 had become words before; now none does, and of 252
# recordings of his own voice at most one with a word in it ("Hello") is lost.

TAGGER = FOLDER.parent / "sherpa-onnx-ced-tiny-audio-tagging-2024-04-19"
_BODY = {"Cough", "Throat clearing", "Sneeze", "Sniff", "Burping, eructation", "Hiccup", "Gasp", "Wheeze", "Snoring", "Snort", "Pant", "Groan", "Grunt", "Sigh"}
_TALK = {"Speech", "Male speech, man speaking", "Female speech, woman speaking", "Child speech, kid speaking", "Conversation", "Narration, monologue", "Speech synthesizer", "Whispering", "Shout"}


@functools.lru_cache(maxsize=1)
def _tagger():
    if not (TAGGER / "model.onnx").is_file():
        return None
    try:
        import sherpa_onnx as s
    except ImportError:
        return None
    model = s.AudioTaggingModelConfig(ced=str(TAGGER / "model.onnx"), num_threads=1)
    return s.AudioTagging(s.AudioTaggingConfig(model=model, labels=str(TAGGER / "class_labels_indices.csv"), top_k=40))


def kind_of_sound(audio: np.ndarray) -> tuple[float, float]:
    """How surely this is somebody talking, and how surely a cough or the like."""
    tagger = _tagger()
    if tagger is None:
        return 1.0, 0.0
    audio = audio * min(20.0, 0.5 / (float(np.abs(audio).max()) + 1e-6))
    stream = tagger.create_stream()
    stream.accept_waveform(RATE, np.pad(audio, (0, max(0, RATE - audio.size))).astype(np.float32))
    found = {event.name: event.prob for event in tagger.compute(stream)}
    return max((p for name, p in found.items() if name in _TALK), default=0.0), max((p for name, p in found.items() if name in _BODY), default=0.0)


def without_coughs(audio: np.ndarray, parts: list[dict]) -> tuple[np.ndarray, str]:
    """The recording with its coughs silenced, and what is left: "talk", "doubt" or "nothing".
    parts: where a voice was found."""
    joined: list[dict] = []
    for part in parts:  # words of one phrase together, so a short word is judged with its neighbours
        if joined and part["start"] - joined[-1]["end"] < RATE * 0.35:
            joined[-1]["end"] = part["end"]
        else:
            joined.append(dict(part))
    left, clean = "nothing", audio
    for part in joined:
        talk, cough = 1.0, 0.0
        if part["end"] - part["start"] < RATE * 1.3:  # a longer one is a sentence and not even asked about
            talk, cough = kind_of_sound(audio[max(0, part["start"] - RATE) : part["end"] + RATE])
        if cough > 0.3 and cough > talk:
            clean = clean.copy() if clean is audio else clean
            clean[max(0, part["start"] - 2400) : part["end"] + 4000] = 0  # the end of a cough is breath
        elif talk >= 0.2:
            left = "talk"
        elif left == "nothing":
            left = "doubt"
    return clean, left


def second_opinion(audio: np.ndarray) -> str:
    """The same Bengali heard by another model, written in Bengali letters only."""
    return _ask(SECOND, audio)


class _Writer:
    """The part that writes the words, one piece at a time, remembering what it wrote."""

    def __init__(self, audio: np.ndarray):
        encoder, self.decoder, self.pieces = _model()
        self.cross = encoder.run(None, {"audio": audio[None].astype(np.float32)})
        self.k = self.v = np.zeros((0, 24, 8, 128), np.float32)

    def next(self, tokens: list[int]) -> np.ndarray:
        given = {"input_ids": np.array([tokens], np.int64), "past_k": self.k, "past_v": self.v, "cross_k": self.cross[0], "cross_v": self.cross[1]}
        logits, k, v = self.decoder.run(None, given)
        self.k, self.v = np.concatenate([self.k, k]), np.concatenate([self.v, v])
        return logits[0]


def hear(audio: np.ndarray, language: str = "auto") -> tuple[str, str, float]:
    """The words in a recording of up to about 30 seconds, their language, and how sure it is of that."""
    if audio.size < RATE:  # it expects at least a second
        gap = RATE - audio.size
        audio = np.pad(audio, (gap // 2, gap - gap // 2))
    writer = _Writer(audio)
    guess = writer.next([_CONTEXT, _START, _EMOTION])
    scores = np.array([guess[_LANGUAGE["en"]], guess[_LANGUAGE["bn"]]])
    english = float(1 / (1 + np.exp(np.clip(scores[1] - scores[0], -50, 50))))
    alone = language == "en-mixed"  # wanted: this ear's own words, not the English ear's
    if language not in _LANGUAGE:
        language = "en" if alone or english > 0.5 else "bn"
    # English spoken by itself. A mix with Bengali stays with the ear that knows both.
    if not alone and language == "en" and english > 0.8 and (text := _ask(ENGLISH, audio)):
        return text, language, english
    unsure = "" if alone or language != "en" else _ask(ENGLISH, audio)  # his accent sounds a little like Bengali to the first ear
    code = _LANGUAGE[language]
    allowed = _allowed()
    token = int((writer.next([code, code, _PUNCTUATION, _NUMBERS, _NO_ROMAN, _NO_TIMES, _NO_SPEAKERS])[: allowed.size] + allowed).argmax())
    written: list[int] = []
    limit = 12 + int(audio.size / RATE * 9)
    while token not in _END and len(written) < limit and WANTED.get()():
        written.append(token)
        if written[-8:] == [token] * 8:  # stuck
            break
        token = int((writer.next([token])[: allowed.size] + allowed).argmax())
    text = "".join(writer.pieces[t] for t in written if t >= 1152).replace("▁", " ")
    if unsure and not re.search(r"[\u0980-\u09ff]", text):
        return unsure, language, english  # no Bengali word in it, so the English ear knows better
    return " ".join(text.split()), language, english
