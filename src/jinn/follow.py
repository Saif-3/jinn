"""Learning from what he does himself: which window, which page, which button, and what comes after it.

He asked for it on 29 Dec 2026: “look at my mouse clicks, work out what I am trying to do on my screen, and get smarter by
yourself”. It is off until he turns it on, because it is a record of his day. What it keeps, and what not:

- kept: the time, the program, the title of the window without numbers, and the words on a button or link that he pressed;
- never kept: what he types, pictures of the screen, and anything in windows for passwords, banks, signing in or private
  browsing. Everything lies in one file on this computer, for thirty days, and “forget what I did” erases it.

What it is good for: an answer to “what am I trying to do?”, help when he is stuck (the same press again and again, back
and forth between two windows), and knowing what usually comes next. The next step is counted from his own days, never
guessed, and it is only said when it was right most of the time.

Windows tells every program where the mouse is and whether its button is down. Wayland on Linux does not, for good reasons,
so there only the windows are followed, unless this computer lets him read the mouse (/dev/input), and then only the mouse.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import struct
import threading
import time
import unicodedata
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any

from . import guard
from .learning import DEFAULT_FOLDER
from .settings import SETTINGS
from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

EVERY = 1.5 if place.WINDOWS else 2.5  # seconds between looks at the window in front
DAYS = 30
MOST = 40_000
PAUSE = 25 * 60  # after so long without a step a new piece of work begins
REST = 15 * 60  # seconds between two offers of help
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_SECRET = re.compile(
    _nfc(r"(?i)password|passkey|sign[ -]?in|log[ -]?in|sign[ -]?up|two-factor|verification code|\botp\b|\bpin\b|incognito|inprivate|private (?:browsing|window)|\btor browser|bank|bkash|nagad|rocket\b|wallet|checkout|payment|paypal|পাসওয়ার্ড|লগ ?ইন|ব্যাংক|বিকাশ|নগদ|পেমেন্ট")
)
_MANY = re.compile(_nfc(r"(?i)\b(?:next|previous|prev|back|forward|undo|redo|zoom|up|down|left|right|skip|more|add|plus|minus|volume|like)\b|^\W*$|পরের|আগের|আরও"))
_BROWSER = re.compile(r"(?i)brave|chrom|firefox|edge|opera|vivaldi|browser")


def title(app: str, said: str) -> str:
    """A window's title as something that comes again: without counters, numbers and the program's own name."""
    said = _nfc(guard.clean(said))
    said = re.sub(r"\(\d+\+?\)|\[\d+\]|[●•*]\s*|\d{1,2}:\d\d(?::\d\d)?|\d+%", " ", said)
    parts = [p.strip() for p in re.split(r"\s+[-–—|·]\s+", said) if p.strip()]
    name = app.casefold()
    parts = [p for p in parts if not (name and (p.casefold() in name or name.split(" ")[0] in p.casefold()) and len(parts) > 1)] or parts
    return " ".join(" - ".join(parts[:3]).split())[:90]


def place_of(app: str, words: str) -> str:
    """Where he is, roughly: the program, and in a browser the site, which most pages have at the end of their title."""
    if _BROWSER.search(app) and words:
        return words.split(" - ")[-1][:40]
    return app


def step_name(s: dict) -> str:
    return f"{s['place']}: “{s['on']}”" if s.get("on") else s["place"]


class Follower:
    def __init__(self, folder: Path | None = None):
        self.folder = folder or DEFAULT_FOLDER.parent / "follow"
        self.task: asyncio.Task | None = None
        self.mouse: Mouse | None = None
        self.steps: list[dict] = []
        self.loaded = False
        self.clicks: deque[tuple[float, float, float]] = deque(maxlen=40)
        self.offers: list[dict] = []
        self.offered: dict[str, float] = {}
        self._wrote = 0

    # ── On and off ────────────────────────────────────────────────────────

    @property
    def on(self) -> bool:
        return self.task is not None and not self.task.done()

    def follow(self) -> None:
        """As he chose in the settings."""
        if SETTINGS["follow"] and os.environ.get("JINN_FOLLOW") != "no":
            if not self.on:
                self.load()
                self.task = asyncio.create_task(self._look())
        else:
            self.stop()

    def stop(self) -> None:
        if self.task:
            self.task.cancel()
            self.task = None
        if self.mouse:
            self.mouse.stop()
            self.mouse = None

    def erase(self) -> int:
        self.load()
        count, self.steps = len(self.steps), []
        self._file.unlink(missing_ok=True)
        self.clicks.clear()
        return count

    # ── The file ──────────────────────────────────────────────────────────

    @property
    def _file(self) -> Path:
        return self.folder / "steps.jsonl"

    def load(self) -> None:
        if self.loaded:
            return
        self.loaded, old, rows, total = True, time.time() - DAYS * 86400, [], 0
        try:
            for line in self._file.read_text("utf-8", "replace").splitlines():
                total += 1
                try:
                    s = json.loads(line)
                    if s["t"] > old and isinstance(s["place"], str):
                        rows.append(s)
                except (ValueError, KeyError, TypeError):
                    continue
        except OSError:
            pass
        self.steps = rows[-MOST:]
        if total > len(self.steps):  # what is older than a month goes
            self._all()

    def _all(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self._file.with_suffix(".new")
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            out.writelines(json.dumps(s, ensure_ascii=False) + "\n" for s in self.steps)
        draft.replace(self._file)

    def add(self, app: str, said: str, on: str = "", now: float = 0) -> dict | None:
        """One step. Nothing out of a window that is nobody's business."""
        if _SECRET.search(_nfc(f"{app} {said} {on}")) or guard.PLACE.search(_nfc(f"{app} {said}")):
            return None
        words = title(app, said)
        on = "" if guard.clean(on) != on else " ".join(re.sub(r"\d{3,}", " ", _nfc(on)).split())[:50]
        s = {"t": int(now or time.time()), "app": app[:40], "place": place_of(app, words), "title": words, **({"on": on} if on else {})}
        if self.steps and not on and (s["app"], s["title"]) == (self.steps[-1]["app"], self.steps[-1]["title"]):
            return None
        self.steps.append(s)
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(self._file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as out:
            out.write(json.dumps(s, ensure_ascii=False) + "\n")
        self._wrote += 1
        if self._wrote % 2000 == 0:
            self.steps = [x for x in self.steps if x["t"] > time.time() - DAYS * 86400][-MOST:]
            self._all()
        return s

    # ── Looking ───────────────────────────────────────────────────────────

    async def _look(self) -> None:
        self.mouse = Mouse()
        self.mouse.start()
        while True:
            await asyncio.sleep(EVERY)
            try:
                front = next((w for w in await DESKTOP.windows() if w.front), None)
                if front is None or front.app == "jinn" or front.title.startswith("Jinn"):
                    self.mouse.taken()
                    continue
                self.add(front.program, front.title)
                presses = self.mouse.taken()
                here = await DESKTOP.pointer() if presses and not place.WINDOWS else (0.0, 0.0)  # there the mouse tells that it was pressed, and the desktop where it is
                for when, x, y, on in presses:
                    x, y = (x, y) if place.WINDOWS else here
                    self.clicks.append((when, x, y))
                    on = on or self._near(front, x, y)
                    if on:
                        self.add(front.program, front.title, on, when)
                self._offer()
            except (ToolError, OSError, asyncio.TimeoutError):
                await asyncio.sleep(15)

    @staticmethod
    def _near(front: Any, x: float, y: float) -> str:
        """The words under the mouse, when Jinn's eyes have read this window a moment ago."""
        from .eyes import EYES

        words = EYES.now(front.id, front.title) or []
        near = sorted((abs(w[1] - x) / 6 + abs(w[2] - y), w[0]) for w in words if abs(w[2] - y) < 16 and abs(w[1] - x) < 110)
        return near[0][1] if near and len(near[0][1]) <= 40 else ""

    # ── What it means ─────────────────────────────────────────────────────

    @staticmethod
    def works(steps: list[dict]) -> list[list[dict]]:
        """Pieces of work: between two of them he was away."""
        rows: list[list[dict]] = []
        for s in steps:
            if not rows or s["t"] - rows[-1][-1]["t"] > PAUSE:
                rows.append([])
            if not rows[-1] or step_name(rows[-1][-1]) != step_name(s):
                rows[-1].append(s)
        return rows

    def next(self, steps: list[dict] | None = None, longest: int = 3) -> tuple[str, float, int]:
        """What usually comes now: the step, how often it did (0 to 1), and out of how many times. The longest past that came often enough decides."""
        rows = [[step_name(s) for s in w] for w in self.works(self.steps if steps is None else steps)]
        if not rows or not rows[-1]:
            return "", 0.0, 0
        now, table = rows[-1], defaultdict(Counter)
        for w in rows:
            for i in range(1, len(w)):
                for n in range(1, min(longest, i) + 1):
                    table[tuple(w[i - n : i])][w[i]] += 1
        for n in range(min(longest, len(now)), 0, -1):
            count = table.get(tuple(now[-n:]))
            if count and (total := sum(count.values())) >= 3:
                step, times = count.most_common(1)[0]
                return step, times / total, total
        return "", 0.0, 0

    def routines(self) -> list[tuple[int, list[str]]]:
        """Chains of places that come again on several days."""
        from .patterns import frequent

        days: dict[str, list[str]] = {}
        for s in self.steps:
            row = days.setdefault(time.strftime("%Y-%m-%d", time.localtime(s["t"])), [])
            if not row or row[-1] != s["place"]:
                row.append(s["place"])
        rows = [r[:120] for r in days.values()]
        return [(n, c) for n, c in frequent(rows, max(3, len(rows) // 2), 4) if len(set(c)) == len(c)][:5] if len(rows) >= 3 else []

    def stuck(self, now: float = 0) -> tuple[str, str]:
        """(why, what it is about) when it looks as if he does not get on, or two empty strings."""
        now = now or time.time()
        near = [c for c in self.clicks if now - c[0] < 14]
        if len(near) >= 6 and all(abs(c[1] - near[-1][1]) < 14 and abs(c[2] - near[-1][2]) < 14 for c in near[-6:]):
            on = next((s["on"] for s in reversed(self.steps[-3:]) if s.get("on")), "")
            if _MANY.search(on):  # “next” is meant to be pressed many times
                return "", ""
            return "press", on or (self.steps[-1]["place"] if self.steps else "")
        lately = [s for s in self.steps if now - s["t"] < 100 and not s.get("on")][-8:]
        names = [s["title"] or s["place"] for s in lately]
        if len(names) >= 7 and len(set(names[-7:])) == 2 and all(a != b for a, b in zip(names[-7:], names[-6:])):
            return "between", " / ".join(dict.fromkeys(names[-2:]))
        return "", ""

    def _offer(self) -> None:
        """One short offer of help, not more often than every quarter of an hour, and for the same thing once a day."""
        now = time.time()
        if now - max(self.offered.values(), default=0) < REST:
            return
        why, what = self.stuck(now)
        if not why or now - self.offered.get(f"{why} {what}", 0) < 86400:
            return
        self.offered[f"{why} {what}"] = now
        if why == "press":
            bn, en = f"মনে হচ্ছে {f'“{what}”-এ' if what else 'এখানে'} চাপ দিয়ে কাজ হচ্ছে না। সাহায্য করব?", f"It looks as if pressing {f'“{what}”' if what else 'here'} does nothing. Shall I help?"
        else:
            bn, en = "দুইটা জানালার মাঝে বারবার যাচ্ছেন। কিছু মেলাচ্ছেন বা কপি করছেন? বললে আমি করে দিই।", "You go back and forth between two windows. Are you comparing or copying something? Tell me and I do it."
        self.offers.append({"id": time.time_ns(), "bn": bn, "en": en})
        del self.offers[:-3]

    def lately(self, count: int = 14) -> list[str]:
        rows = self.works(self.steps)
        if not rows or time.time() - rows[-1][-1]["t"] > PAUSE:
            return []
        return [f"{time.strftime('%H:%M', time.localtime(s['t']))} {s['app']}: {s['title'][:70]}" + (f", pressed “{s['on']}”" if s.get("on") else "") for s in rows[-1][-count:]]

    def told(self) -> str:
        """Two lines for every answer, so that “how do I do this?” is understood."""
        if not self.on or not (rows := self.lately(4)):
            return ""
        return "\n\nWhat he did himself just now (he allowed you to follow it; do not mention it unless it helps): " + "; ".join(rows)


# ── The mouse ─────────────────────────────────────────────────────────────


class Mouse(threading.Thread):
    """Presses of the left button: when, where, and on Windows what lies there. The keyboard is never read."""

    def __init__(self) -> None:
        super().__init__(daemon=True, name="jinn-mouse")
        self.rows: deque[tuple[float, float, float, str]] = deque(maxlen=60)
        self.going = True

    def taken(self) -> list[tuple[float, float, float, str]]:
        rows = []
        while self.rows:
            rows.append(self.rows.popleft())
        return rows

    def stop(self) -> None:
        self.going = False

    def run(self) -> None:
        try:
            self._windows() if place.WINDOWS else self._linux()
        except Exception as exc:  # noqa: BLE001  (following the windows goes on without it)
            print(f"Jinn: the mouse cannot be followed here: {type(exc).__name__}: {exc}", flush=True)

    def _windows(self) -> None:
        from .system import win_look

        with win_look.Pointer() as pointer:
            was = False
            while self.going:
                down = pointer.down()
                if down and not was:
                    x, y = pointer.where()
                    self.rows.append((time.time(), x, y, pointer.under(x, y)))
                was = down
                time.sleep(0.025)

    def _linux(self) -> None:
        import selectors

        size, read = struct.calcsize("llHHi"), selectors.DefaultSelector()
        mice = []
        for one in Path("/sys/class/input").glob("event*"):
            try:  # only what has a left button and moves; a keyboard is not opened
                keys = int((one / "device/capabilities/key").read_text().split()[-5], 16) if len((one / "device/capabilities/key").read_text().split()) >= 5 else 0
                moves = int((one / "device/capabilities/rel").read_text().split()[-1], 16)
            except (OSError, ValueError, IndexError):
                continue
            if keys >> 16 & 1 and moves & 3 == 3:
                try:
                    mice.append(open(f"/dev/input/{one.name}", "rb", buffering=0))  # noqa: SIM115
                except OSError:
                    continue
        for m in mice:
            read.register(m, selectors.EVENT_READ)
        while self.going and mice:
            for key, _ in read.select(0.5):
                data = key.fileobj.read(size * 16) or b""  # type: ignore[union-attr]
                for at in range(0, len(data) - size + 1, size):
                    self.event(data[at : at + size])
        for m in mice:
            m.close()

    def event(self, data: bytes) -> None:
        _, _, kind, code, value = struct.unpack("llHHi", data)
        if (kind, code, value) == (1, 0x110, 1):  # the left button went down
            self.rows.append((time.time(), 0.0, 0.0, ""))


FOLLOWER = Follower()


# ── Tools ─────────────────────────────────────────────────────────────────

# On, off and erase are never left to a model: on 29 Dec 2026 one answered “I have stopped” while it went on.
_WORK = r"(?:(?:what i(?: a|')?m? ?(?:do|did|doing)|my (?:own )?(?:work|clicks?|mouse|screen work|steps))(?: and (?:clicks?|work|mouse))?)"
_KAJ = r"(?:আমার |আমি |amar |ami )?(?:কী করি |কি করি |ki kori )?(?:মাউসের? ?|mouse(?:er)? ?)?(?:কাজ|ক্লিক|মাউস|kaj|click|mouse)\S*(?: ?গুলো| ক্লিক| click)?(?: (?:দেখে|থেকে|dekhe|theke))?"
_SAY = {
    "forget": rf"(?:forget|erase|delete|clear)(?: all| everything)?(?: that)? (?:{_WORK}|you (?:saw|learned) (?:of|from) {_WORK}|the record of {_WORK})|{_KAJ} (?:যা দেখেছ|যা শিখেছ|হিসাব|রেকর্ড|hisab|record)\S* (?:সব )?(?:মুছে|ভুলে|muche|bhule) (?:দাও|ফেলো|যাও|dao|felo|jao)|আমি কী করেছি (?:সব )?(?:মুছে দাও|ভুলে যাও)",
    "off": rf"(?:stop|quit|end)(?: learning| following| watching| looking)?(?: from| at)? {_WORK}|(?:do not|don'?t) (?:learn from|follow|watch) {_WORK}(?: any ?more)?|{_KAJ} (?:শেখা|দেখা|শিখা|shekha|dekha)\S* (?:বন্ধ|থামাও|bondho|thamao)(?: করো| করে দাও| koro| kore dao)?|{_KAJ} (?:আর )?(?:শিখো|শিখবা|দেখো|দেখবা) না",
    "on": rf"(?:start |begin )?(?:learn(?:ing)?|study(?:ing)?) from {_WORK}|(?:follow|watch) {_WORK}(?: and learn)?|{_KAJ} (?:শেখো|শিখো|শেখা শুরু করো|শিখতে থাকো|shekho|sikho|shikho)",
}
_DID = {
    "forget": ("মুছে দিয়েছি। আপনার নিজের কাজের যে হিসাব ছিল তার কিছুই আর নেই।", "Erased. Nothing of what you did yourself is kept any more."),
    "off": ("বন্ধ করেছি, আপনার কাজ আর দেখছি না। আগেরটা মুছতে চাইলে বলুন: আমার কাজের হিসাব মুছে দাও।", "Stopped. I no longer follow what you do. To erase what was kept, say: forget what I did."),
    "on": (
        "ঠিক আছে। এখন থেকে কোন প্রোগ্রাম, কোন পাতা আর কোন বোতাম, এটুকু দেখে শিখব। কী লেখেন তা রাখব না, পাসওয়ার্ড বা ব্যাংকের জানালাও না। সব এই কম্পিউটারেই থাকে। থামাতে বলুন: আমার কাজ দেখা বন্ধ করো।",
        "All right. I follow which program, page and button you use, and learn from it. Never what you type, never passwords or banks, and all of it stays on this computer. To end it, say: stop learning from my work.",
    ),
}


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    said = re.sub(r"[.!?।,]+", " ", _nfc(text).casefold())
    said = re.sub(_nfc(r"^(?:(?:please|jinn|hey|ok(?:ay)?|now|from now on|জিন|আচ্ছা|এখন থেকে|এখন|প্লিজ) )+| (?:please|now|প্লিজ)$"), "", " ".join(said.split()))
    return next((("follow_work", {"state": state}, _DID[state]) for state, look in _SAY.items() if re.fullmatch(_nfc(look), said)), None)


async def follow_work(files: Files, state: str = "on") -> Result:  # async, so that it runs where the task can begin
    state = state.strip().lower()
    if re.search(r"forget|erase|delete|clear|মুছ|ভুল", state):
        n = FOLLOWER.erase()
        return Result(f"All {n} steps of his own work that were kept are erased. Following is {'still on' if FOLLOWER.on else 'off'}.", title="Erased", items=[f"{n} steps erased"])
    on = not re.search(r"off|stop|no|বন্ধ|থাম", state)
    SETTINGS.set("follow", on)
    FOLLOWER.follow()
    if not on:
        return Result("You no longer follow his work. What was kept stays until he says: forget what I did.", title="Stopped following")
    mouse = "" if place.WINDOWS else " On this Linux only the windows and pages can be followed, not the single clicks: the desktop does not tell them to programs."
    return Result(f"From now on you follow what he does himself: programs, titles of windows and the words on the buttons that he presses. Never what he types, never windows for passwords, banks or signing in. It stays on this computer for {DAYS} days.{mouse} Tell him this in two short sentences, and that “stop learning from my work” ends it.", title="Learning from what you do", items=["Kept: program, title, button", "Never: typing, passwords, banks"])


async def what_am_i_doing(files: Files) -> Result:
    """The steps, the screen as it is, and what came next on other days. The brain puts it into words, and says that it is a guess."""
    FOLLOWER.load()
    rows = FOLLOWER.lately()
    if not rows and not FOLLOWER.on:
        raise ToolError("You do not follow his work yet, so you cannot know. He can turn it on: “learn from what I do”. For what is on the screen now use look_at_screen")
    step, share, times = FOLLOWER.next()
    said = ["His steps, oldest first:", *rows] if rows else ["He has done nothing in the last while that was followed."]
    if step and share >= 0.5:
        said.append(f"After this he went to {step} in {share:.0%} of {times} times before.")
    try:
        from .reach import read_screen

        front = next((w for w in await DESKTOP.windows() if w.front and w.app != "jinn"), None)
        if front and not _SECRET.search(_nfc(f"{front.program} {front.title}")):
            words = " ".join(w[0] for w in await read_screen(only_front=True))[:900]
            said.append(f"In front of him now: {front.program}, “{front.title[:90]}”. Words there: {words}")
    except (ToolError, OSError):
        pass
    full = "\n".join(said) + "\nSay in one or two sentences what he is most likely trying to do, say that it is your guess, and offer one thing that you can do for it with your tools. If the steps do not show it, say that you cannot tell and ask him."
    return Result(full, guard.clean(full), title="What you are doing", items=rows[-6:] + ([f"Next, usually: {step} ({share:.0%})"] if step and share >= 0.5 else []))


for tool in (
    Tool("follow_work", "Start or stop learning from what he does himself on his computer (programs, windows, clicks), or erase what was kept. Only when he asks for it", {"state": "on, off, or forget"}, follow_work, "Learning from your work"),
    Tool("what_am_i_doing", "He asks what he is trying to do, what he was doing, or what he should do next in his own work: his last steps and his screen", {}, what_am_i_doing, "Looking at your steps"),
):  # fmt: skip
    TOOLS[tool.name] = tool
