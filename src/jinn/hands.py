"""Working the laptop with a hand in front of the camera.

What is a gesture and what is not was put together from Saif's own measuring tool (the poses and
their steadiness), handctl by vaibhavssulakhe-26 (MIT: One Euro filter, the root of the index
finger as the pointer, two limits for a pinch, holding a pinch to drag) and the ideas in
diyor-ai/gesture-control-system (a margin round the picture, two hands to zoom).

    open hand, half a second   wakes it; while awake an open hand rests and moves nothing
    index finger               moves the pointer
    thumb and index together   click; twice: double click; held: drag
    thumb and middle finger    right click
    two fingers up or down     scroll
    three fingers up or down   larger or smaller (Ctrl and the wheel)
    both hands pinched         apart: larger, together: smaller; in Jinn's room also moved
                               together: it turns, twisted like a steering wheel: it rolls
    one holds, one pinches     the thing in the first hand grows, shrinks and turns
    one points, one pinches    a click that does not shake, because the pointing hand keeps still
    both open, thrown apart    on the workbench: everything comes apart; together: it is put together
    open hand thrown sideways  the window before; cards in Jinn's room are swept away
    open hand thrown up, down  the next page or short, the one before
    thumb and little finger    held like a telephone: calls Jinn
    fist for a second          sleeps again; so it does three seconds after the last hand

It is off until he asks for it, and the camera with it. The pictures never leave hand_camera.py.
A gesture never answers one of Jinn's own questions: see clicked().
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any, NamedTuple

from .system import door, hardware, place, senses
from .system.events import OSEvent
from .tools import TOOLS, Files, Result, Tool, ToolError
from .workbench import HANDS_HERE

_HOME = place.DATA
PYTHON = Path(os.environ.get("JINN_HANDS_PYTHON") or place.python_of("hands"))
MODEL = _HOME / "models/hands/hand_landmarker.task"
CAMERA = os.environ.get("JINN_CAMERA", "0")


def _log() -> Any:
    """What the camera program complains about is written down, only of the last time."""
    try:
        place.DATA.mkdir(parents=True, exist_ok=True)
        return open(place.DATA / "hands.log", "w", encoding="utf-8", errors="replace")  # noqa: SIM115
    except OSError:
        return subprocess.DEVNULL


ALONE = 300  # seconds without a hand, then the camera goes off by itself

Point = tuple[float, float]

# How he makes the signs, learned in the hand training (ui/coach.js): how near his two tips come when he pinches, how
# straight his fingers get, how far he throws. Every hand is a little different; the lesson and the work use the same.
FILE = _HOME / "hands.json"
USUAL = {"pinch": 0.25, "straight": 1.13, "throw": 0.24}
_LIMITS = {"pinch": (0.2, 0.42), "straight": (1.03, 1.24), "throw": (0.13, 0.28)}
MINE = dict(USUAL)


def learn(new: dict | None) -> dict[str, float]:
    """Keeps his own measures, inside sensible limits. None: back to the usual ones."""
    if new is None:
        MINE.update(USUAL)
    for name, value in (new or {}).items():
        if name in _LIMITS and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
            low, high = _LIMITS[name]
            MINE[name] = round(min(high, max(low, float(value))), 3)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(MINE), "utf-8")
    return dict(MINE)


def remember() -> None:
    try:
        saved = json.loads(FILE.read_text("utf-8"))
        MINE.update({k: min(_LIMITS[k][1], max(_LIMITS[k][0], float(saved[k]))) for k in USUAL if k in saved})
    except (OSError, ValueError, TypeError):
        pass


class Act(NamedTuple):
    kind: str  # move, down, up, click, right, scroll, zoom, swipe, flick, call, spread
    x: float = 0
    y: float = 0
    by: int = 0


class _Steady:
    """One Euro filter (Casiez and others, 2012): calm when the hand is still, quick when it moves."""

    def __init__(self, calm: float = 1.1, quick: float = 9.0):
        self.calm, self.quick = calm, quick
        self.value: float | None = None
        self.speed = 0.0

    def __call__(self, value: float, dt: float) -> float:
        if self.value is None:
            self.value = value
            return value

        def part(cut: float) -> float:
            return 1 / (1 + 1 / (2 * math.pi * cut * dt))

        self.speed += ((value - self.value) / dt - self.speed) * part(1.0)
        self.value += (value - self.value) * part(self.calm + self.quick * abs(self.speed))
        return self.value


def _far(a: Point, b: Point, tall: float) -> float:
    return math.hypot(a[0] - b[0], (a[1] - b[1]) * tall)


def pose(p: list[Point], tall: float, pinching: str = "") -> str:
    """What this hand shows: point, two, three, open, fist, pinch, pinch2 or nothing known."""
    palm = max(1e-4, _far(p[0], p[9], tall), 1.25 * _far(p[5], p[17], tall))  # a hand seen from the side is still as large
    index, middle, ring, little = (_far(p[tip], p[0], tall) > MINE["straight"] * _far(p[tip - 2], p[0], tall) for tip in (8, 12, 16, 20))
    for name, tip, folded in (("pinch", 8, 1.02), ("pinch2", 12, 1.02)):
        close = _far(p[4], p[tip], tall) / palm
        # In a fist the thumb lies on the fingers as well, but the fingertip is then close to the wrist.
        if close < (max(0.42, MINE["pinch"] + 0.12) if pinching == name else MINE["pinch"]) and _far(p[tip], p[0], tall) / palm > folded:
            other = _far(p[4], p[20 - tip], tall) / palm
            if pinching == name or close <= other:
                return name
    if index and middle and ring and little:
        return "open"
    if index and middle and ring:
        return "three"
    if index and middle:
        return "two"
    if index:
        return "point"
    if little and not middle and not ring and _far(p[4], p[5], tall) / palm > 0.55:
        return "call"
    return "" if middle or ring or little else "fist"


class Gestures:
    """Turns the joints of one or two hands into acts. Knows nothing of cameras and screens."""

    HOLD = 0.32  # seconds until a pinch is a drag
    STILL = 3  # pictures a new pose has to last

    def __init__(self) -> None:
        self.awake = False
        self.shows = ""
        self._next, self._times = "", 0
        self._place: Point | None = None  # of the hand that points, to know it again
        self.side, self._led, self._wants = "", 0.0, 0.0
        self._last = self._seen = 0.0
        self._opened = self._closed = self._called = 0.0
        self._went = ("", 0)  # and where to
        self._thrown = 0.0  # when the hand was last thrown, so that its way back is no second throw
        self._throw: deque[tuple[float, float, float]] = deque(maxlen=9)
        self._pinch: dict | None = None
        self._wide = 0.0
        self._level: float | None = None
        self.room = False  # Jinn's own room is in front: two hands then move what stands there, not the mouse wheel
        # What two hands do together, as sums that only grow on: the page takes the difference since it last looked.
        self.both: dict[str, Any] = {"id": 0, "kind": "", "x": 0.0, "y": 0.0, "spin": 0.0, "grow": 0.0}
        self.other = ""  # what the second hand shows
        self._others, self._soft = ["", 0], []
        self._was: list[float] = []
        self._zoomed = 0.0
        self._tap: dict | None = None
        self._spread: deque[tuple[float, float]] = deque(maxlen=20)
        self._rest()

    def _rest(self) -> None:
        self._x, self._y = _Steady(), _Steady()
        self._way: deque[tuple[float, float, float]] = deque(maxlen=12)

    @staticmethod
    def _spot(p: list[Point]) -> Point:
        """The root of the index finger: it hardly moves while the finger bends to pinch."""
        x, y = p[5]
        return min(1.0, max(0.0, (x - 0.2) / 0.6)), min(1.0, max(0.0, (y - 0.28) / 0.5))

    LOST = 0.45  # so long the pointer waits for its own hand before another one may take it

    def _leading(self, hands: list[list[Point]], sides: list[str], now: float, tall: float) -> list[Point] | None:
        """The hand that leads. It stays the same hand while both are there, and also when the finder loses it for a
        moment: until 28 Dec 2026 the pointer then sprang over to the other hand."""
        size = lambda p: _far(p[0], p[9], tall) or 0.01  # noqa: E731
        side = lambda n: sides[n] if n < len(sides) else ""  # noqa: E731
        if self._place is None:
            n = max(range(len(hands)), key=lambda k: size(hands[k]))
        else:
            way = lambda k: _far(hands[k][9], self._place, tall) + (0.12 if side(k) and self.side and side(k) != self.side else 0)  # noqa: E731
            n = min(range(len(hands)), key=way)
            away = _far(hands[n][9], self._place, tall)
            jump = away > max(0.16, size(hands[n]) * 1.3) or (away > 0.1 and side(n) and self.side and side(n) != self.side)
            if jump and now - self._led < self.LOST:
                return None
            if jump:  # another hand, or the same one after a while: it begins afresh, without a glide across the screen
                self._rest()
                self.side = side(n)
        if not self.side or now - self._led > self.LOST:
            self.side = side(n)
        self._led = now
        return hands[n]

    def _over_to(self, second: list[Point], side: str, now: float) -> bool:
        """He rests the leading hand and points with the other one: then that one leads."""
        if self.other != "point" or self.shows in ("point", "pinch", "pinch2", "two", "three", "fist"):
            self._wants = 0.0
            return False
        self._wants = self._wants or now
        if now - self._wants < 0.3:
            return False
        self._place, self.side, self._led, self._wants = second[9], side, now, 0.0
        self.shows, self.other, self._next, self._times = "point", "", "", 0
        self._rest()
        return True

    def see(self, hands: list[list[Point]], now: float, tall: float = 0.75, sides: list[str] | None = None) -> list[Act]:
        sides = list(sides or [])
        if len(hands) > 1 and _far(hands[0][9], hands[1][9], tall) < 0.5 * max(_far(hands[0][0], hands[0][9], tall), 0.02):
            hands, sides = hands[:1], sides[:1]  # one hand, found twice
        dt = min(0.2, max(0.005, now - self._last))
        self._last = now
        if not hands:
            acts = self._let_go()
            if now - self._seen > 3:
                self.awake = False
            if now - self._seen > 0.4:
                self.shows, self._next, self._times, self._place, self.side = "", "", 0, None, ""
                self.other = self.both["kind"] = ""
                self._rest()
            return acts
        if now - self._seen > 0.6:
            self._opened = 0.0
        self._seen = now
        hand = self._leading(hands, sides, now, tall)
        if hand is None:
            return []  # only the other hand is seen for a moment: the pointer stands still
        self._place = hand[9]

        shown = pose(hand, tall, self.shows)
        if shown != self.shows:
            self._times = self._times + 1 if shown == self._next else 1
            self._next = shown
            if self._times >= (2 if "pinch" in shown or "pinch" in self.shows else self.STILL):
                self.shows, self._level = shown, None
        else:
            self._next, self._times = shown, 0

        self._opened = (self._opened or now) if self.shows == "open" else 0.0
        self._closed = (self._closed or now) if self.shows == "fist" else 0.0
        if not self.awake:
            if self._opened and now - self._opened > 0.5:
                self.awake = True
                self._rest()
            return []
        if self._closed and now - self._closed > 1:
            self.awake = False
            return self._let_go()
        self._called = (self._called or now) if self.shows == "call" else 0.0
        if self._called and now - self._called > 0.45:
            self._called = now + 60  # once, however long he holds it
            return [*self._let_go(), Act("call")]
        if thrown := self._throws(hand, now) if self.shows == shown == "open" and len(hands) == 1 else None:
            return [*self._let_go(), thrown]
        if shown != "open":  # the hand closes or changes: what the joints do then is no throw
            self._throw.clear()

        if len(hands) > 1:
            n = next(k for k, p in enumerate(hands) if p is not hand)
            acts = self._together(hand, hands[n], now, dt, tall)
            if self._over_to(hands[n], sides[n] if n < len(sides) else "", now):
                return self._let_go()
            if acts is not None:
                return acts
        else:
            self.other = self.both["kind"] = ""
            self._spread.clear()
        if self._wide:  # the end of a zoom is no click
            if self.shows == "pinch":
                return []
            self._wide = 0.0

        if self.shows in ("two", "three"):
            level = hand[9][1]
            acts = self._let_go()
            self._level = level if self._level is None else self._level
            step = 0.022 if self.shows == "two" else 0.045
            steps = int((self._level - level) / step)
            if steps:
                self._level -= steps * step
                acts.append(Act("scroll" if self.shows == "two" else "zoom", by=steps))
            return acts

        if self.shows not in ("point", "pinch", "pinch2"):
            return self._let_go()
        x, y = self._spot(hand)
        x, y = self._x(x, dt), self._y(y, dt)
        self._way.append((now, x, y))
        if self.shows == "point":
            return [*self._let_go(), Act("move", x, y), *self._tapped(x, y, now)]
        if self._pinch is None:
            # The hand moves a little while it closes: what counts is where it was before.
            before = next((w for w in self._way if now - w[0] < 0.14), self._way[-1])
            self._pinch = {"since": now, "x": before[1], "y": before[2], "held": False, "kind": self.shows}
            return []
        pinch = self._pinch
        if pinch["kind"] == "pinch":
            if not pinch["held"] and (now - pinch["since"] > self.HOLD or math.hypot(x - pinch["x"], y - pinch["y"]) > 0.05):
                pinch["held"] = True
                return [Act("move", pinch["x"], pinch["y"]), Act("down", pinch["x"], pinch["y"]), Act("move", x, y)]
            if pinch["held"]:
                return [Act("move", x, y)]
        return []

    def _together(self, hand: list[Point], second: list[Point], now: float, dt: float, tall: float) -> list[Act] | None:
        """Two hands at once. None: the first hand goes on by itself."""
        shown = pose(second, tall, self.other)
        if shown == self.other:
            self._others = ["", 0]
        else:
            self._others = [shown, self._others[1] + 1 if self._others[0] == shown else 1]
            if self._others[1] >= 2:
                self.other = shown

        both = self.both
        if self.shows == "pinch" and self.other == "pinch":
            a, b = hand[9], second[9]
            now_ = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.atan2((b[1] - a[1]) * tall, b[0] - a[0]), math.log(max(0.02, _far(a, b, tall)))]
            if not both["kind"]:
                held = bool(self._pinch and self._pinch["held"])
                both.update(id=both["id"] + 1, kind="part" if held else "whole", x=0.0, y=0.0, spin=0.0, grow=0.0)
                self._soft, self._was, self._zoomed = [_Steady(1.4, 7.0) for _ in now_], now_, 0.0
                [soft(v, dt) for soft, v in zip(self._soft, now_)]
                if held:
                    return None
                return self._let_go(click=False)
            turned = (now_[2] - self._was[2] + math.pi) % math.tau - math.pi  # not once round at the edge
            now_[2] = self._was[2] + turned
            now_ = [soft(v, dt) for soft, v in zip(self._soft, now_)]
            for name, new, old in zip(("x", "y", "spin", "grow"), now_, self._was):
                both[name] += new - old
            self._was = now_
            if both["kind"] == "part":
                return None  # the first hand still holds it and may move it
            self._wide = 1.0
            steps = 0 if self.room else int((both["grow"] - self._zoomed) / 0.09)
            self._zoomed += 0.09 * steps
            return [Act("zoom", by=steps)] if steps else []
        both["kind"] = ""

        if self.shows == "open" and self.other == "open":
            wide = _far(hand[9], second[9], tall)
            self._spread.append((now, wide))
            first = next((w for w in self._spread if now - w[0] < 0.6), None)
            if first and now - first[0] > 0.12 and now - self._thrown > 0.9:
                by = 1 if wide > 1.75 * first[1] and wide - first[1] > 0.2 else -1 if wide < 0.55 * first[1] and first[1] - wide > 0.2 else 0
                if by:
                    self._thrown = now
                    self._spread.clear()
                    return [*self._let_go(), Act("spread", by=by)]
        else:
            self._spread.clear()
        return None

    def _tapped(self, x: float, y: float, now: float) -> list[Act]:
        """One hand points and stays still, the other one pinches: click, or hold to drag."""
        if self.other == "pinch":
            if self._tap is None:
                self._tap = {"since": now, "x": x, "y": y, "held": False}
            elif not self._tap["held"] and now - self._tap["since"] > self.HOLD:
                self._tap["held"] = True
                return [Act("down", x, y)]
            return []
        tap, self._tap = self._tap, None
        if tap is None:
            return []
        return [Act("up")] if tap["held"] else [Act("click", tap["x"], tap["y"])]

    def _throws(self, hand: list[Point], now: float) -> Act | None:
        """An open hand that is thrown to one side: far, quick and straight. Slow moving is only resting."""
        self._throw.append((now, *hand[9]))
        if now - self._thrown < 0.6:
            self._throw.clear()
            return None
        first = next((w for w in self._throw if now - w[0] < 0.26), None)
        if first is None or now - first[0] < 0.09:
            return None
        dx, dy = hand[9][0] - first[1], hand[9][1] - first[2]
        if abs(dx) > MINE["throw"] and abs(dy) < 0.45 * abs(dx):
            kind, by = "swipe", 1 if dx > 0 else -1
        elif abs(dy) > MINE["throw"] * 1.12 and abs(dx) < 0.45 * abs(dy):
            kind, by = "flick", 1 if dy < 0 else -1  # upwards: the next one comes from below
        else:
            return None
        if now - self._thrown < 1.3 and (kind, by) != self._went:
            return None  # only the hand that comes back for the next throw
        self._thrown, self._went = now, (kind, by)
        self._throw.clear()
        return Act(kind, by=by)

    def _let_go(self, click: bool = True) -> list[Act]:
        if self._tap and self.shows != "point":  # the pointing hand is gone: nothing stays pressed
            tap, self._tap = self._tap, None
            if tap["held"]:
                return [Act("up")]
        pinch, self._pinch = self._pinch, None
        if pinch is None:
            return []
        if pinch["held"]:
            return [Act("up")]
        if not click or self._last - pinch["since"] > 1.2:
            return []
        return [Act("right" if pinch["kind"] == "pinch2" else "click", pinch["x"], pinch["y"])]


class _Glide:
    """The camera sees thirty pictures a second, the screen shows sixty and more. Between two pictures the
    pointer goes on, a little ahead of the hand, so that it flows instead of jumping."""

    EVERY = 1 / 125
    SOFT = 0.02  # seconds
    AHEAD = 0.018

    def __init__(self, move: Any) -> None:
        self.move = move
        self.at = self.to = self.speed = (0.0, 0.0)
        self.seen = 0.0
        self.running = False
        self._moved = threading.Event()

    def aim(self, x: float, y: float, now: float) -> None:
        dt = now - self.seen
        if dt > 0.25:  # it begins anew: no flight across the whole screen
            self.at, self.speed = (x, y), (0.0, 0.0)
        else:
            dt = max(0.008, dt)
            self.speed = tuple(0.5 * v + 0.5 * (n - o) / dt for v, n, o in zip(self.speed, (x, y), self.to))
        self.to, self.seen = (x, y), now
        self._moved.set()

    def jump(self, x: float, y: float) -> None:
        self.at = self.to = (x, y)
        self.speed = (0.0, 0.0)

    def step(self, now: float, dt: float) -> tuple[float, float]:
        ahead = self.AHEAD if now - self.seen < 0.06 else 0.0
        part = 1 - math.exp(-dt / self.SOFT)
        self.at = tuple(a + (t + v * ahead - a) * part for a, t, v in zip(self.at, self.to, self.speed))
        return self.at

    def run(self) -> None:
        self.running = True
        last, shown = time.monotonic(), None
        while self.running:
            now = time.monotonic()
            if now - self.seen > 0.3:  # the hand rests: nothing to do until it moves
                self._moved.clear()
                self._moved.wait(0.5)
                last = time.monotonic()
                continue
            place = self.step(now, min(0.05, now - last))
            last = now
            if shown is None or math.hypot(place[0] - shown[0], place[1] - shown[1]) > 0.35:
                self.move(*place)
                shown = place
            time.sleep(self.EVERY)


class Hands:
    """The camera program, and the mouse that does what the hands say."""

    def __init__(self) -> None:
        self.camera: subprocess.Popen | None = None
        self.view: dict = {}
        self.error = ""
        self._clicked = 0.0
        self._lock = threading.Lock()
        self._mouse = threading.Lock()
        self._glide: _Glide | None = None
        self.page = False  # Jinn's own room is in front and has something to throw: then a throw is for it alone
        self.event = [0, ""]  # the last throw or call, for the page
        self.faces: Any = lambda faces: None  # who sits there: see face.py

    @property
    def on(self) -> bool:
        return self.camera is not None and self.camera.poll() is None

    def clicked(self) -> bool:
        """A gesture has just pressed something, so a yes that comes now is not taken from him."""
        return time.monotonic() - self._clicked < 0.8

    def start(self) -> None:
        with self._lock:
            if self.on:
                return
            if not PYTHON.exists() or not MODEL.is_file():
                raise ToolError("The part that sees hands is not installed")
            if CAMERA.isdigit() and (shut := senses.why("webcam")):
                raise ToolError(shut)
            self.error, self.view = "", {}
            remember()
            self.camera = subprocess.Popen(
                [str(PYTHON), str(Path(__file__).with_name("hand_camera.py")), str(MODEL), CAMERA],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=_log(), text=True, encoding="utf-8",
                env=os.environ | {"JINN_HANDS_GPU": "yes" if hardware.hands_on_graphics() else "no"},
                **({"creationflags": 0x08000000} if place.WINDOWS else {"preexec_fn": lambda: os.nice(4)}),
            )  # fmt: skip
            self._glide = _Glide(lambda x, y: self._post(OSEvent("mouse_move", x, y)))
            threading.Thread(target=self._glide.run, daemon=True).start()
            threading.Thread(target=self._follow, args=(self.camera,), daemon=True).start()

    def tell(self, line: str) -> bool:
        """A word to the camera program, such as "look 3": then it looks at faces for three seconds as well."""
        camera = self.camera
        if not self.on or camera is None or camera.stdin is None:
            return False
        try:
            camera.stdin.write(line + "\n")
            camera.stdin.flush()
        except (OSError, ValueError):
            return False
        return True

    def stop(self) -> None:
        with self._lock:
            camera, self.camera, self.view = self.camera, None, {}
            if self._glide:
                self._glide.running = False
        if camera and camera.poll() is None:
            camera.terminate()

    def _follow(self, camera: subprocess.Popen) -> None:
        gestures, last = Gestures(), time.monotonic()
        held, shot, shots, began = False, "", 0, False
        try:
            for line in camera.stdout or ():
                told = json.loads(line)
                if camera is not self.camera:
                    break
                if "error" in told:
                    self.error = told["error"]
                    break
                if "hands" not in told:
                    continue
                began = True
                now = time.monotonic() - min(0.5, told.get("age", 0))  # when it was seen, not when it was read
                last = now if told["hands"] else last
                if now - last > ALONE:
                    self.error = "The camera went off: no hand for five minutes"
                    break
                if told.get("faces") is not None:
                    self.faces(told["faces"])
                gestures.room = self.page
                acts = gestures.see(told["hands"], now, told["tall"], told.get("sides"))
                if "shot" in told:
                    shots += 1
                    shot = told["shot"]
                self.view = {"mine": MINE, "hands": told["hands"], "sides": told.get("sides", []), "shot": shot, "shots": shots, "awake": gestures.awake, "shows": gestures.shows, "ms": told["ms"], "dark": told.get("dark", False), "did": acts[-1].kind if acts else "", "event": self.event, "other": gestures.other, "both": {k: v if isinstance(v, (int, str)) else round(v, 4) for k, v in gestures.both.items()}}
                for act in acts:
                    held = {"down": True, "up": False}.get(act.kind, held)
                    self._do(act)
        except (ValueError, OSError) as exc:
            self.error = f"The hands stopped: {exc}"
        except ToolError as exc:
            self.error = str(exc)
        finally:
            if held:
                try:
                    self._do(Act("up"))
                except (ToolError, OSError):
                    pass
            if camera.poll() is None:
                camera.terminate()
            if camera is self.camera:
                self.view = {}
                if self._glide:
                    self._glide.running = False
                if not began and not self.error and hardware.hands_on_graphics():
                    hardware.hands_on_processor()  # these graphics cannot do it: from now on the processor does
                    self.start()
                elif not began and not self.error:
                    self.error = "The camera program ended before it saw a picture. The reason is in hands.log"

    def _post(self, event: OSEvent) -> None:
        from . import reach

        with self._mouse:
            reach.hands().post(event)

    def _keys(self, *keys: str) -> None:
        for key in keys:
            self._post(OSEvent("key_down", key=key))
        for key in reversed(keys):
            self._post(OSEvent("key_up", key=key))

    def _do(self, act: Act) -> None:
        from . import reach

        if act.kind == "spread":  # only the workbench knows what to do with it
            self.event = [self.event[0] + 1, "spread", act.by]
            return
        if act.kind in ("swipe", "flick", "call"):
            self.event = [self.event[0] + 1, act.kind, act.by]
            if act.kind == "call":
                return call_jinn()
            if not self.page:
                self._keys("option", "tab") if act.kind == "swipe" else self._keys("pagedown" if act.by > 0 else "pageup")
            return
        width, height = reach.hands().size
        x, y = act.x * (width - 1), act.y * (height - 1)
        if act.kind in ("click", "right", "down"):
            self._clicked = time.monotonic()
        if act.kind == "move":
            self._glide.aim(x, y, time.monotonic()) if self._glide else self._post(OSEvent("mouse_move", x, y))
            return
        if self._glide and act.kind in ("click", "right", "down"):
            self._glide.jump(x, y)
        if act.kind == "down":
            self._post(OSEvent("mouse_down", x, y))
        elif act.kind == "up":
            self._post(OSEvent("mouse_up"))
        elif act.kind in ("click", "right"):
            button = "right" if act.kind == "right" else "left"
            for kind in ("mouse_move", "mouse_down", "mouse_up"):
                self._post(OSEvent(kind, x, y, button=button))
        elif act.kind == "scroll":
            self._post(OSEvent("scroll", dy=act.by))
        elif act.kind == "zoom":
            self._post(OSEvent("key_down", key="control"))
            try:
                for _ in range(min(4, abs(act.by))):
                    self._post(OSEvent("scroll", dy=1 if act.by > 0 else -1))
            finally:
                self._post(OSEvent("key_up", key="control"))


HANDS = Hands()


def call_jinn() -> None:
    """The telephone sign: Jinn's window comes forward, as with his key."""
    door.knock({"what": "come"})  # nothing happens where Jinn runs in an ordinary browser


async def hand_control(files: Files, state: str = "on") -> Result:
    if state.strip().lower() in ("off", "stop", "no"):
        HANDS.stop()
        return Result("Hand control and the camera are off.", title="Hand control is off")
    HANDS.start()
    return Result(
        "The camera is on and only looks for hands; no picture is kept or sent. He holds up an open hand for half a second to wake it. "
        "Index finger moves the pointer, thumb and index together click, held they drag, thumb and middle finger right-click, two fingers up or down scroll, three fingers make things larger or smaller, an open hand thrown sideways goes to the window before, thrown up or down to the next or previous page, thumb and little finger like a telephone call Jinn, a fist stops it. "
        "With two hands: one points while the other pinches is a steady click; both pinched and pulled apart make things larger. " + HANDS_HERE + " Shaking his head means no or stop.",
        title="Hand control is on",
    )


TOOLS["hand_control"] = Tool(
    "hand_control", "Turn control by hand gestures in front of the camera on or off. Only when he asks for it", {"state": "on or off"}, hand_control, "Hand control"
)
