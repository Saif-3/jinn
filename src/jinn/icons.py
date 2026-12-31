"""Finding a button that is only a sign, with the eyes of this computer.

31 Dec 2026: “press the microphone button in the Claude app”. That program tells nobody the names of its buttons, no word stands on
them, and the online eyes were closed. Jinn saw the screen and could not press. The usual signs look alike everywhere, so they are
compared here: small dark or light forms are cut out of the picture, brought to one size, and laid over the drawings in icons.json
(scripts/make_icons.js). Nothing leaves this computer, and it takes a fraction of a second. When two places fit nearly as well as
each other, that is said instead of guessed.
"""

from __future__ import annotations

import functools
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SIDE = 32
SURE, APART = 0.70, 0.045  # so well a sign must fit, and so much better than any other place
# What is meant (controls.CONCEPTS, or his own word) → the drawings that show it, the likeliest first.
MEANS = {
    "microphone off": ["microphone"], "voice message": ["microphone"], "microphone": ["microphone"], "mic": ["microphone"], "dictate": ["microphone"], "dictation": ["microphone"], "voice mode": ["voice"], "voice call": ["phone"], "end call": ["phone"],
    "video call": ["video"], "camera": ["camera", "video"], "send": ["send"], "attach": ["clip", "plus"], "add": ["plus"], "new tab": ["plus"], "new chat": ["compose", "plus"], "compose": ["compose", "pencil"], "edit": ["pencil", "compose"],
    "search": ["search"], "settings": ["gear", "sliders"], "menu": ["more", "menu"], "profile": ["person"], "notifications": ["bell"], "home": ["home"], "back": ["back"], "forward": ["forward"], "next": ["forward"], "reload": ["reload"], "close": ["close"],
    "play": ["play"], "pause": ["pause"], "stop": ["stop"], "speaker": ["speaker"], "volume": ["speaker"], "like": ["like", "heart"], "dislike": ["dislike"], "share": ["share", "upload"], "download": ["download"], "upload": ["upload"], "delete": ["trash"],
    "copy": ["copy"], "bookmark": ["bookmark", "star"], "save": ["bookmark"], "emoji": ["smile"], "full screen": ["full screen"], "picture": ["picture"], "photo": ["picture", "camera"], "side panel": ["side panel"], "sidebar": ["side panel"], "star": ["star"], "heart": ["heart"], "plus": ["plus"], "gear": ["gear"],
}  # fmt: skip


@dataclass
class Sign:
    name: str
    fit: float
    x: float  # its box on the picture
    y: float
    w: float
    h: float

    @property
    def middle(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y + self.h / 2


def _far(ink: Any) -> Any:
    """For every point how far the next ink is."""
    import cv2
    import numpy as np

    return cv2.distanceTransform((~ink).astype(np.uint8), cv2.DIST_L2, 5)


def _edge(ink: Any) -> Any:
    """Only the outline. A thin line and a filled form of the same sign are then nearly the same thing."""
    import cv2
    import numpy as np

    return ink & ~cv2.erode(ink.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=0).astype(bool)


@functools.cache
def _drawings() -> dict[str, list[tuple[Any, Any, Any]]]:
    import numpy as np

    out = {}
    for name, forms in json.loads((Path(__file__).parent / "icons.json").read_text("utf-8")).items():
        rows = []
        for form in forms:
            ink = np.array([int(bit) for letter in form for bit in f"{int(letter, 16):04b}"], bool).reshape(SIDE, SIDE)
            across = np.argwhere(ink)
            rows.append((ink, _far(ink), np.ptp(across[:, 1]) / max(1, np.ptp(across[:, 0]))))
        out[name] = rows
    return out


def _one_size(piece: Any) -> Any:
    """A form brought to 32 points, in the middle, without changing its proportions."""
    import cv2
    import numpy as np

    h, w = piece.shape
    k = SIDE / max(w, h)
    small = cv2.resize(piece.astype(np.float32), (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
    out = np.zeros((SIDE, SIDE), np.float32)
    top, left = (SIDE - small.shape[0]) // 2, (SIDE - small.shape[1]) // 2
    out[top : top + small.shape[0], left : left + small.shape[1]] = small
    return out


def _alike(ink: Any, far: Any, wide: float, name: str) -> float:
    """How well a form is this sign: every point of the one has to lie near the other, both ways."""
    best = 0.0
    for nth, (drawn, drawn_far, drawn_wide) in enumerate(_drawings()[name]):
        ratio = max(wide, drawn_wide) / max(0.02, min(wide, drawn_wide))
        if ratio > 1.75:
            continue
        a, b = drawn_far[ink], far[drawn]
        miss = (a.mean() + b.mean()) / 2 + 0.25 * ((a > 3).mean() + (b > 3).mean()) * 6
        best = max(best, max(0.0, 1 - miss / 4.6) * (1 - 0.12 * (ratio - 1)) * (1 - 0.025 * nth))  # the usual form first: an arrow to the right can mean “send”, one upwards beside a field does
    return best


def letters(words: list[tuple[str, float, float]], boxes: dict) -> list[tuple[float, float, float, float]]:
    """Where words stand, out of what the reader of words found. It takes a microphone for a “Q” and a plus for a “+”, so what has fewer
    than three letters is no word here (seen in the Claude app, 31 Dec 2026)."""
    return [boxes[x, y] for text, x, y in words if (x, y) in boxes and sum(c.isalnum() for c in text) > 2]


def forms(image: Any, words: list[tuple[float, float, float, float]] = ()) -> list[tuple[int, int, int, int, Any]]:
    """Every small form on the picture that could be a sign: its box and its ink. Letters are left out; a sign at the end of a line is not."""
    import cv2
    import numpy as np

    grey = np.asarray(image.convert("L"))
    out, taken = [], set()
    for wide in (31, 61):  # what lies round it: the ground of a small button, and that of a large one
        ground = cv2.medianBlur(grey, wide)
        off = cv2.absdiff(grey, ground)
        ink = (off > 26).astype(np.uint8)
        found = []
        for n in (1, 2, 3):  # the bow under a microphone belongs to it, the dot beside a word does not: nearer and farther parts are joined
            count, _, boxes, _ = cv2.connectedComponentsWithStats(cv2.dilate(ink, np.ones((3, 3), np.uint8), iterations=n), connectivity=8)
            found += [(x + n, y + n, w - 2 * n, h - 2 * n) for x, y, w, h, _ in boxes[1:count]]
        for x, y, w, h in found:
            if not (9 <= max(w, h) <= 46 and min(w, h) >= 2) or x < 0 or y < 0:
                continue
            piece = off[y : y + h, x : x + w].astype(np.float32)
            top = float(np.percentile(piece, 97))
            key = (x // 4, y // 4, w // 4, h // 4)
            if top < 34 or key in taken:
                continue
            if any(wx + min(wh, ww / 3) < x + w / 2 < wx + ww - min(wh, ww / 3) and wy - 3 < y + h / 2 < wy + wh + 3 for wx, wy, ww, wh in words):
                continue
            taken.add(key)
            out.append((int(x), int(y), int(w), int(h), np.clip(piece / top, 0, 1)))
    return out


def wanted(what: str) -> list[str]:
    """The drawings that show what he said. Nothing when it is no usual sign."""
    from . import controls

    said = re.sub(r"\s+", " ", re.sub(r"(?i)\b(?:the|a|an|button|btn|icon|sign|key|app(?:lication)?'?s?|in|on|of|from|at|bottom|top|right|left|corner|side|claude|window|screen|please|এর|বাটন(?:টা|ে)?|বোতাম(?:টা|ে)?|আইকন(?:টা|ে)?)\b", " ", what)).strip().lower()
    for one in (said, *controls.concepts(what), *controls.concepts(said)):
        if one in MEANS:
            return MEANS[one]
        if one in _drawings():
            return [one]
    return next((names for word, names in MEANS.items() if re.search(rf"\b{re.escape(word)}\b", said)), [])


def find(image: Any, what: str, words: list[tuple[float, float, float, float]] = (), inside: tuple[float, float, float, float] | None = None) -> list[Sign]:
    """The places that fit, the best first; empty when none does. inside: only this part of the picture (x, y, w, h)."""
    names = wanted(what)
    if not names:
        return []
    left, top = (max(0, int(inside[0])), max(0, int(inside[1]))) if inside else (0, 0)
    if inside:
        image = image.crop((left, top, min(image.width, int(inside[0] + inside[2])), min(image.height, int(inside[1] + inside[3]))))
        words = [(x - left, y - top, w, h) for x, y, w, h in words]
    rows = []
    every = [n for n in _drawings() if n not in names]
    for x, y, w, h, piece in forms(image, words):
        ink = _one_size(piece) > 0.42
        if ink.sum() < 24:
            continue
        far, wide = _far(ink), w / max(1, h)
        fit, name = max((_alike(ink, far, wide, n) * (1 - 0.06 * i), n) for i, n in enumerate(names))
        beside = any(wx - 3 < x + w / 2 < wx + ww + 3 and wy - 3 < y + h / 2 < wy + wh + 3 for wx, wy, ww, wh in words)
        fit -= 0.08 * (max(w, h) < 12) + 0.06 * beside  # a tiny one, or one that may be a letter, has to be clearer
        if fit < 0.55:
            continue
        other = max(_alike(ink, far, wide, n) for n in every)
        if other > fit + 0.02:  # it is a better picture of something else
            continue
        rows.append(Sign(name, fit, x + left, y + top, w, h))
    rows.sort(key=lambda s: -s.fit)
    out: list[Sign] = []
    for s in rows:
        if all(abs(s.middle[0] - o.middle[0]) > 12 or abs(s.middle[1] - o.middle[1]) > 12 for o in out):
            out.append(s)
    return [s for s in out if s.fit >= SURE][:9]


def sure(found: list[Sign]) -> Sign | None:
    """The one that is meant, when there is no doubt about it."""
    return found[0] if found and (len(found) == 1 or found[0].fit - found[1].fit >= APART) else None
