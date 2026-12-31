"""He shows it once with the mouse, and Jinn can do it.

31 Dec 2026, Saif: “a mode in which I show with my mouse clicks and Jinn learns from it … it should look at the screen, put a box
round everything, know where to click, and click the right place by my voice, as you do … and go on learning by itself.”

1. Showing. “Watch me, I show you how to send a photo”. From then on every button, tab, field and line that he uses is written
   down by its true name (controls.py), never by its place on the screen: so it still works when the window stands elsewhere or
   looks different. What he types is never kept, only that something is written there. Windows for passwords, banks and signing in
   are left out altogether. “That's it” ends it, and Jinn says back what it understood, step by step.
2. Doing. “Send a photo”: the steps one after the other. Each thing is looked for by its name, gets a box on the screen so that he
   sees where, is pressed, and then Jinn looks whether anything changed. At the first step that cannot be found or does nothing it
   stops and says which one, instead of clicking on. What sends, deletes or pays is asked first, as always.
3. Growing. A lesson counts as learned when it went right without him; what went wrong is counted as well, and after two
   failures in a row he is asked to show it again. When a name of the sentence stands in a step (“open Rahim's chat” → “Rahim”),
   the step takes the new name from the next sentence.
4. Boxes. “Show me what you can press” puts a numbered box round everything in the window in front; “press five” presses it.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
import unicodedata
import uuid
from pathlib import Path
from typing import Any

from . import controls, guard
from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
FILE = place.DATA / "shown.json"
MOST, LONGEST = 40, 15 * 60  # steps in one lesson; and nobody shows something for a quarter of an hour
_NAME = _nfc(r"[^.!?।]{3,90}?")


def _load() -> list[dict[str, Any]]:
    try:
        rows = json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict) and r.get("name") and r.get("steps")]


def _save(rows: list[dict[str, Any]]) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    new = FILE.with_suffix(".new")
    new.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")
    new.replace(FILE)


# ── Watching ──────────────────────────────────────────────────────────────


def _secret(text: str) -> bool:
    from .follow import _SECRET

    return bool(_SECRET.search(_nfc(text)) or guard.PLACE.search(_nfc(text)))


def clean(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The steps that count: without what is only passed on the way, without Jinn's own window, and nothing out of a secret place."""
    out: list[dict[str, Any]] = []
    window, told = 0.0, []
    for r in sorted(rows, key=lambda r: float(r.get("t", 0))):
        if r.get("do") == "window":
            window = float(r.get("t", 0))
            continue
        r = {**r, "itself": 0 <= float(r.get("t", 0)) - window < 0.35 and r.get("do") == "press" and r.get("by") == "focused"}  # a window that opens puts the light on one of its things by itself
        if told and r.get("role") == told[-1].get("role") == "tab" and r.get("by") and r["t"] - told[-1]["t"] < 0.25:
            continue  # the one that was left tells of itself as well
        while r.get("role") == "tab" and r.get("by") and told and told[-1].get("by") == "focused" and r["t"] - told[-1]["t"] < 0.25:
            told.pop()  # a tab was pressed, and its page put the light on something: that was not him
        if told and told[-1].get("role") == "tab" and r.get("by") == "focused" and r.get("role") != "tab" and r["t"] - told[-1]["t"] < 0.25:
            continue
        told.append(r)
    rows = [r for i, r in enumerate(told) if not (r["itself"] and i + 1 < len(told) and told[i + 1].get("app") == r.get("app"))]
    for r in rows:
        app = str(r.get("app", ""))
        if r.get("do") not in ("press", "write") or re.search(r"(?i)^jinn|qtwebengine|plasmashell", app) or str(r.get("title", "")).startswith("Jinn"):
            continue
        name = " ".join(_nfc(str(r.get("name", ""))).split())
        if _secret(f"{app} {r.get('title', '')} {name}") or guard.clean(name) != name:
            continue
        step = {"do": r["do"], "name": name[:120], "role": r.get("role", ""), "app": app, "title": controls.tab_name(str(r.get("title", "")))[:120]}
        was = out[-1] if out else None
        if was and (was["name"], was["role"], was["app"]) == (step["name"], step["role"], step["app"]):
            if step["do"] == "write":
                was["do"] = "write"  # he went into the field and wrote there: that is one step
            continue
        if was and was["do"] == "press" and was["role"] == "field" and step["do"] == "press" and not was["name"]:
            out.pop()  # only passed through
        out.append(step)
    return out[:MOST]


class Watch:
    """One lesson that is being shown."""

    def __init__(self) -> None:
        self.on, self.name, self.rows, self.began, self.error = False, "", [], 0.0, ""
        self.nameless = 0.0  # when he was asked what it should be called
        self._process: asyncio.subprocess.Process | None = None
        self._task: asyncio.Task | None = None

    async def start(self, name: str = "") -> None:
        await self.stop()
        self.on, self.name, self.rows, self.began, self.error = True, name, [], time.time(), ""
        self._task = asyncio.create_task(self._windows() if place.WINDOWS else self._linux())
        await asyncio.sleep(0.5)
        if self._task.done():
            self.on = False
            raise ToolError(self.error or "The programs here do not tell what is pressed in them, so I cannot watch")

    async def stop(self) -> list[dict[str, Any]]:
        self.on = False
        if self._process and self._process.returncode is None:
            self._process.kill()
            await self._process.wait()
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
        self._process = self._task = None
        return clean(self.rows)

    async def _linux(self) -> None:
        if not Path("/usr/bin/python3").exists():
            self.error = "The system's Python is not here, and it is needed to hear what the programs tell"
            return
        self._process = await asyncio.create_subprocess_exec("/usr/bin/python3", "-I", str(Path(__file__).parent / "system" / "ax_watch.py"), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        assert self._process.stdout
        while self.on and time.time() - self.began < LONGEST and (line := await self._process.stdout.readline()):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("do") != "ready":
                self.rows.append(row)
        if not self.rows and self._process.returncode:
            self.error = "The programs here do not tell what is pressed in them (python-gobject and at-spi2 are needed)"

    async def _windows(self) -> None:
        """Windows says where the mouse is and what lies under it; the names of the window are read a moment before he presses."""
        from .follow import Mouse

        mouse = Mouse()
        mouse.start()
        told, looked = None, 0.0
        try:
            while self.on and time.time() - self.began < LONGEST:
                await asyncio.sleep(0.12)
                for when, x, y, on in mouse.taken():
                    under = [c for c in (told.controls if told else []) if c.role in controls.SEES and c.x <= x <= c.x + c.w and c.y <= y <= c.y + c.h]
                    one = min(under, key=lambda c: c.w * c.h) if under else None
                    if name := on or (one.name if one else ""):
                        self.rows.append({"do": "press", "name": name, "role": one.role if one else "button", "app": told.window.app if told else "", "title": told.window.title if told else "", "t": when})
                    looked = 0.0  # what stands there has changed
                if time.time() - looked > 1.4:
                    looked = time.time()
                    try:
                        told = await controls.read() or told
                    except (ToolError, OSError):
                        continue
                    if told and (field := next((c for c in told.controls if c.focus and c.role == "field"), None)) and self.rows and self.rows[-1].get("role") == "field":
                        self.rows.append({"do": "press", "name": field.name, "role": "field", "app": told.window.app, "title": told.window.title, "t": time.time()})
        finally:
            mouse.stop()


WATCH = Watch()


# ── Words ─────────────────────────────────────────────────────────────────


def said(steps: list[dict[str, Any]], bengali: bool) -> list[str]:
    roles = {"button": "বোতাম", "tab": "ট্যাব", "field": "ঘর", "link": "লিংক", "menu": "মেনু", "switch": "সুইচ", "item": "লাইন"}
    out, app = [], ""
    for s in steps:
        where = "" if s["app"] == app else f"{s['app']}: "
        app, name = s["app"], s["name"] or ("লেখার ঘর" if bengali else "the field")
        if bengali:
            out.append(f"{where}“{name}” " + ("ঘরে লেখা" if s["do"] == "write" else f"{roles.get(s['role'], 'জিনিস')} চাপা"))
        else:
            out.append(f"{where}{'write into' if s['do'] == 'write' else 'press'} “{name}”" + (f" ({s['role']})" if s["role"] and s["do"] != "write" else ""))
    return out


def _words(text: str) -> set[str]:
    from .reflex import core

    return set(core(text))


def fits(lesson: dict[str, Any], text: str) -> tuple[float, dict[str, str]]:
    """How well a sentence means this lesson, and which names in it are new. “open Rahim's chat”, shown once, also means “open Karim's
    chat” when “Rahim” was the name of something that he pressed."""
    from .reflex import alike

    plain = lambda t: " ".join(re.sub(r"[.!?।,“”\"]+", " ", _nfc(t).casefold().replace("’", "'")).split())  # noqa: E731
    want, have = plain(lesson["name"]), plain(text)
    if want == have or _words(want) and _words(want) == _words(have):
        return 1.0, {}
    for name in sorted({s["name"] for s in lesson["steps"] if len(s["name"]) > 2}, key=len, reverse=True):
        for part in {name.casefold(), name.casefold().split()[0]}:
            if len(part) > 2 and re.search(rf"(?<!\w){re.escape(part)}", want):
                frame = re.escape(want).replace(re.escape(part), r"(.{2,40}?)", 1)
                if m := re.fullmatch(frame, have):
                    return 0.95, {name: m[1].strip()}
    return alike(want, have), {}


def find(text: str, least: float = 0.86) -> tuple[dict[str, Any], dict[str, str]] | None:
    best = max(((*fits(r, text), r) for r in _load()), key=lambda f: f[0], default=None)
    return (best[2], best[1]) if best and best[0] >= least else None


_BEGIN = re.compile(
    _nfc(
        rf"(?i)^(?:(?:jinn|hey|ok(?:ay)?|now|please|জিন|আচ্ছা|এখন|শোনো|ঠিক আছে)[, ]+)*(?:(?:watch|look at|see|follow) (?:me|what i do|my (?:mouse|clicks?|hands?|screen))(?: and learn)?(?:[, ]+(?:i(?:'ll| will|'m going to| am going to)? show you )?(?:how (?:to|i|you) )?(?P<a>{_NAME}))?"
        rf"|(?:let me|i(?:'ll| will| want to)?) (?:show|teach) you(?: something| with (?:my|the) mouse)?(?: (?:how (?:to|i|you) )?(?P<b>{_NAME}))?|(?:start |open |turn on )?(?:the )?(?:teach(?:ing)?|show(?:ing)?|learn(?:ing)?) mode(?: on)?"
        rf"|(?:(?P<c>{_NAME}) (?:কীভাবে|কিভাবে|kivabe|kibhabe) (?:করে|করতে হয়|করি|করবে|kore|korte hoy)[, ]*)?(?:আমি )?(?:দেখাচ্ছি|দেখাই|দেখিয়ে দিচ্ছি|দেখিয়ে দিই|শেখাচ্ছি|শিখিয়ে দিচ্ছি|dekhacchi|shikhacchi)(?:[, ]*(?:দেখো|দেখে শেখো|শেখো|খেয়াল করো|dekho|shekho))*"
        rf"|(?:আমি )?(?:দেখাচ্ছি|শেখাচ্ছি)[, ]*(?:কীভাবে|কিভাবে) (?P<d>{_NAME})(?: (?:করতে হয়|করে|করি))?|(?:আমাকে |আমারটা |মাউস |আমার মাউস )?(?:দেখে শেখো|দেখে শিখো|dekhe shekho)|(?:শেখার|শেখানোর|টিচ(?:িং)?|লার্নিং) (?:মোড|মুড)(?: (?:চালু|অন)(?: করো)?)?)\s*$"
    )
)
_END = re.compile(_nfc(r"(?i)^(?:(?:ok(?:ay)?|jinn|আচ্ছা|জিন|ঠিক আছে)[, ]+)*(?:that(?:'s| is) (?:it|all|how)(?: (?:it is|you do it|it goes|done))?|(?:i(?:'m| am) )?(?:done|finished) ?(?:showing|teaching)?|(?:stop|end)(?: the)? (?:watching|lesson|teach(?:ing)?(?: mode)?)|(?:দেখানো|শেখানো|শেখার মোড|দেখা) (?:শেষ|হয়ে গেছে|বন্ধ(?: করো)?)|(?:এভাবেই|এইভাবেই)(?: করে| করতে হয়| করবে)?|(?:এই পর্যন্তই|শেষ|হয়ে গেছে|dekhano shesh|shesh|hoye geche))[ .!।]*$"))
_DROP = re.compile(_nfc(r"(?i)^(?:cancel|forget|drop)(?: the| this)? lesson$|^(?:শেখাটা|এই পাঠটা|পাঠটা|এটা শেখা) (?:বাদ(?: দাও)?|বাতিল(?: করো)?)$"))
_LIST = re.compile(_nfc(r"(?i)^(?:what (?:have i|did i) (?:shown?|taught) you|(?:show|list)(?: me)? (?:what|the lessons) i (?:showed|taught)(?: you)?|(?:আমি )?(?:তোমাকে )?(?:কী কী|কি কি|যা যা) (?:শিখিয়েছি|দেখিয়েছি)(?: (?:দেখাও|বলো))?)[ ?.।]*$"))
_MARK = re.compile(
    _nfc(
        r"(?i)^(?:(?:please|now|জিন|এখন|একটু) )*(?:(?:show|tell)(?: me)? what (?:i|you) can (?:press|click)(?: (?:here|there|on (?:the|this|my) screen))?|(?:mark|number|box|label)(?: up)? (?:everything|all(?: the)? (?:buttons|things)|(?:the|my) (?:screen|buttons))|(?:put|draw)(?: a)? box(?:es)? (?:around|round|on) (?:everything|(?:all )?(?:the )?buttons?|all of (?:it|them))"
        r"|(?:স্ক্রিনের |সামনের |এখানকার )?(?:সব(?:কিছু|গুলো)?|সব (?:বাটন|বোতাম)|(?:বাটন|বোতাম)গুলো)(?:তে|র)? ?(?:বক্স|মার্ক|দাগ|নাম্বার)(?: করে| করে করে| দিয়ে| এঁকে)? ?(?:দেখাও|দাও|করো|দেখা)|(?:কোথায় কোথায়|কী কী|কি কি|কোনগুলো) (?:চাপা|ক্লিক করা|টেপা) (?:যায়|যাবে)(?: (?:দেখাও|এখানে))?|(?:বক্স|মার্ক|দাগ) (?:করে|দিয়ে|এঁকে) (?:দেখাও|দেখা))[ ?.।]*$"
    )
)
_DIGIT = {**{str(n): n for n in range(1, 100)}, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10}
_DIGIT = {_nfc(k): v for k, v in _DIGIT.items()}
_NUMBER = re.compile(_nfc(r"(?i)^(?:(?:click|press|tap|open|choose)(?: on)?(?: the)?(?: number| box)? (?P<a>\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)|(?:number|box|নাম্বার|নম্বর)? ?(?P<b>[\d০-৯]{1,2}|এক|দুই|তিন|চার|পাঁচ|ছয়|সাত|আট|নয়|দশ) ?(?:নাম্বার|নম্বর|নং|number)?(?:টা|টায়|টাতে|এ|ে|ta|tay)? ?(?:চাপো|চাপ দাও|টেপো|ক্লিক করো|ক্লিক|press|click)(?: koro| করো)?)[ .।]*$"))
_LAST: dict[str, Any] = {"at": 0.0, "marks": []}


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    line, none = " ".join(_nfc(text).strip(" .!?।").split()), ("", "")
    if WATCH.on:
        if _DROP.match(line):
            return "watch_me", {"state": "drop"}, none
        if _END.match(line):
            return "watch_me", {"state": "done"}, none
        return None
    if WATCH.nameless and time.time() - WATCH.nameless < 90 and 2 < len(line) < 90 and "?" not in text:
        if _DROP.match(line) or re.fullmatch(_nfc(r"(?i)no|never ?mind|না|বাদ(?: দাও)?|লাগবে না"), line):
            return "watch_me", {"state": "drop"}, none
        plain = re.sub(_nfc(r"(?i)^(?:call it|name it|its name is|নাম (?:দাও|রাখো|হবে|দে)|এটার নাম)[ :,]+|[ ,]+(?:নাম (?:দাও|রাখো)|এই নামে রাখো)$"), "", line).strip(" “”\"'")
        return "watch_me", {"state": "done", "name": plain}, none
    if _LIST.match(line):
        return "watch_me", {"state": "list"}, none
    if m := _BEGIN.match(line):
        name = next((m[k] for k in "abcd" if m[k]), "") or ""
        return "watch_me", {"state": "start", "name": name.strip(" ,")}, none
    if _MARK.match(line):
        return "mark_screen", {}, none
    if _LAST["marks"] and time.monotonic() - _LAST["at"] < 45 and (m := _NUMBER.match(line)):
        word = (m["a"] or m["b"]).casefold().translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
        if number := _DIGIT.get(word):
            return "mark_screen", {"press": str(number)}, none
    if len(line) < 140 and (found := find(line)):
        lesson, names = found
        return "do_shown", {"name": lesson["name"], **({"names": json.dumps(names, ensure_ascii=False)} if names else {})}, none
    return None


# ── Showing ───────────────────────────────────────────────────────────────


async def watch_me(files: Files, state: str = "start", name: str = "") -> Result:
    state, name = state.strip().lower(), " ".join(_nfc(name).split())[:90]
    if state.startswith("list"):
        rows = _load()
        if not rows:
            return Result("He has not shown you anything yet. He can: “watch me, I show you how to …”, then does it with the mouse, then “that's it”.", title="Shown", items=[])
        return Result("What he has shown you with the mouse: " + "; ".join(f"“{r['name']}” ({len(r['steps'])} steps, went right {r.get('ok', 0)} times, wrong {r.get('bad', 0)})" for r in rows), title="Shown", items=[f"{r['name']}|{len(r['steps'])}|{r.get('ok', 0)}|{r.get('bad', 0)}" for r in rows])
    if state.startswith(("drop", "cancel")):
        await WATCH.stop()
        WATCH.rows, WATCH.nameless = [], 0.0
        return Result("The lesson is dropped. Nothing of it was kept.", title="Lesson dropped", items=[])
    if state.startswith(("done", "end", "stop")):
        if not WATCH.on and not WATCH.rows:
            raise ToolError("He is not showing you anything now")
        steps = await WATCH.stop()
        name = name or WATCH.name
        if not steps:
            WATCH.rows = []
            raise ToolError("I saw no button or field being used, so there is nothing to keep. The program may not tell its names; a browser has to be started by me once for that")
        if not name:
            WATCH.nameless = time.time()
            return Result(f"I saw {len(steps)} steps: " + "; ".join(said(steps, False)) + ". Ask him what this should be called; then call watch_me with state=done and the name.", title="How shall it be called?", items=said(steps, False))
        rows = [r for r in _load() if _nfc(r["name"]).casefold() != name.casefold()]
        WATCH.nameless = 0.0
        rows.append({"id": uuid.uuid4().hex[:10], "name": name, "steps": steps, "made": int(time.time()), "ok": 0, "bad": 0, "row": 0})
        _save(rows[-200:])
        WATCH.rows = []
        return Result(f"Kept as “{name}”, {len(steps)} steps: " + "; ".join(said(steps, False)) + ". Say it back to him shortly. When he says it, do_shown does it.", title=f"Learned: {name}", items=said(steps, False))
    await WATCH.start(name)
    from .reach import show_act

    if front := next((w for w in await DESKTOP.windows() if w.front and w.app != "jinn"), None):
        await show_act("follow_work", window=front, text="Showing" if name else "", seconds=2)
    return Result("You are watching now" + (f" how to “{name}”" if name else "") + ". Every button, tab and field that he uses is noted by its name; what he types is not. He says “that's it” when he is through.", title="Watching", items=[name])


# ── Doing ─────────────────────────────────────────────────────────────────


async def _window_of(step: dict[str, Any]) -> Any:
    """The window in which the step belongs, brought to the front; the program is started when it is not open."""
    want = step["app"].casefold()
    for turn in range(14):
        there = [w for w in await DESKTOP.windows() if w.app != "jinn" and (want in w.app.casefold() or w.app.casefold() in want or want in w.program.casefold())]
        if there:
            same = [w for w in there if step["title"] and controls.tab_name(w.title)[:24] == step["title"][:24]] or there
            if not same[-1].front:
                await DESKTOP.do("front", same[-1])
                await asyncio.sleep(0.35)
            return same[-1]
        if turn == 0:
            result = await TOOLS["open_app"].run(None, step["app"])
            if not result.ok:
                raise ToolError(f"{step['app']} is not open and could not be started")
        await asyncio.sleep(0.5)
    raise ToolError(f"{step['app']} did not open")


async def _there(step: dict[str, Any], name: str, longest: float = 6) -> tuple[Any, Any]:
    """The thing itself, by its name: the same kind of thing first. It is waited for, because pages take a moment."""
    began, told = time.monotonic(), None
    while time.monotonic() - began < longest:
        told = await controls.read(await _window_of(step), fresh=True)
        if told:
            plain = name.casefold()
            rows = [c for c in told.controls if c.role in controls.SEES and not c.off]
            for rule in (lambda c: c.name.casefold() == plain and c.role == step["role"], lambda c: c.name.casefold() == plain, lambda c: bool(plain) and c.name.casefold().startswith(plain) and c.role == step["role"], lambda c: len(plain) > 3 and plain in c.name.casefold() and c.role == step["role"]):
                if name and (found := [c for c in rows if rule(c)]):
                    return told, found[0]
            if not name and step["role"] == "field" and (fields := [c for c in rows if c.role == "field"]):
                return told, next((c for c in fields if c.focus), fields[0])
        await asyncio.sleep(0.45)
    if told and name and (one := controls.pick(told, name)):
        return told, one
    if told is None:
        raise ToolError(f"{step['app']} does not tell the names of its buttons now, so I cannot find “{name}” for sure")
    raise ToolError(f"“{name}” is not there in {step['app']}")


async def _press(told: Any, one: Any, words: str, last: bool) -> bool:
    """A box round it, the press, and whether anything answered."""
    from . import bar
    from .reach import show_act

    before = controls.print_of(told)
    await bar.out_of(one.box)
    if await show_act("click_on_screen", one.box, text=words, seconds=1.0):
        await asyncio.sleep(0.45)
    if not await controls.act(told, one):
        from .reach import hands
        from .system.events import OSEvent

        x, y = one.middle

        def click() -> None:
            for event in (OSEvent("mouse_move", x, y), OSEvent("sleep", ms=45), OSEvent("mouse_down", x, y, button="left", click_state=1), OSEvent("sleep", ms=45), OSEvent("mouse_up", x, y, button="left", click_state=1)):
                hands().post(event)

        await asyncio.to_thread(click)
    for _ in range(6 if last else 4):
        await asyncio.sleep(0.3)
        now = await controls.read(fresh=True)
        if now is None or now.window.id != told.window.id or controls.print_of(now) != before:
            return True
    return False


async def do_shown(files: Files, name: str, text: str = "", names: str = "") -> Result:
    """Do what he has shown with the mouse."""
    found = next(((r, {}) for r in _load() if _nfc(r["name"]).casefold() == _nfc(name).casefold().strip()), None) or find(name, 0.72)
    if not found:
        known = ", ".join(f"“{r['name']}”" for r in _load()[-12:])
        raise ToolError(f"He has not shown you that. Shown: {known or 'nothing yet'}")
    lesson, other = found
    try:
        other = {**other, **(json.loads(names) if names else {})}
    except ValueError:
        pass
    writes = [s for s in lesson["steps"] if s["do"] == "write"]
    if writes and not text.strip():
        raise ToolError(f"Something is written into “{writes[0]['name'] or 'a field'}” in this. Ask him what to write there, then call do_shown with text")
    done, doubt = [], ""
    texts = [t.strip() for t in text.split("|")] if text else []
    for n, step in enumerate(lesson["steps"], 1):
        want = other.get(step["name"], step["name"])
        words = f"{n}/{len(lesson['steps'])}"
        try:
            told, one = await _there(step, want)
            if _secret(f"{told.window.title} {one.name}"):
                raise ToolError("That is a place for a password or a bank, and there only he may press")
            if step["do"] == "write":
                if not await controls.act(told, one, "write", texts.pop(0) if len(texts) > 1 else texts[0]):
                    raise ToolError(f"Nothing could be written into “{want}”")
            elif not await _press(told, one, words, n == len(lesson["steps"])):
                doubt = f"“{want}” was pressed, but nothing in the window changed after it"
        except (ToolError, OSError, asyncio.TimeoutError) as exc:
            _count(lesson["id"], False)
            again = " It went wrong twice in a row now: ask him to show it once more." if lesson.get("row", 0) <= -1 else ""
            raise ToolError(f"Stopped at step {n} of {len(lesson['steps'])}: {exc}. Done before it: {', '.join(done) or 'nothing'}.{again}") from None
        done.append(want or "the field")
    if not doubt:  # what cannot be seen is counted neither as right nor as wrong
        _count(lesson["id"], True)
    return Result(f"“{lesson['name']}” is done, all {len(done)} steps: {', '.join(done)}." + (f" Not certain: {doubt}. Say that." if doubt else ""), title=f"Done as shown: {lesson['name']}", items=done, doubt=bool(doubt))


def _count(id_: str, well: bool) -> None:
    rows = _load()
    for r in rows:
        if r.get("id") == id_:
            r["ok" if well else "bad"] = r.get("ok" if well else "bad", 0) + 1
            r["row"] = max(1, r.get("row", 0) + 1) if well else min(-1, r.get("row", 0) - 1)
            r["last"] = int(time.time())
    _save(rows)


def _asks(files: Files, name: str = "", text: str = "", names: str = "") -> tuple[str, str] | None:
    from .reach import risky

    lesson = next((r for r in _load() if _nfc(r["name"]).casefold() == _nfc(name).casefold().strip()), None) or (find(name, 0.72) or (None,))[0]
    heavy = [s["name"] for s in (lesson or {}).get("steps", []) if risky(s["name"])]
    return ("Do it as you showed me?", f"{lesson['name']}: " + " → ".join(said(lesson["steps"], False))) if lesson and heavy else None


# ── Boxes round everything ────────────────────────────────────────────────


async def mark_screen(files: Files, press: str = "", what: str = "", signs: Any = None) -> Result:
    """A numbered box round everything that can be pressed in the window in front; press: the number."""
    from . import bar
    from . import icons, reach, sight
    from .reach import read_screen, risky, show_act

    if press:
        marks = _LAST["marks"]
        n = int(re.sub(r"\D", "", press) or 0)
        if not 1 <= n <= len(marks) or time.monotonic() - _LAST["at"] > 120:
            raise ToolError(f"There is no box {press} now. Put the boxes again with mark_screen")
        name, role, box = marks[n - 1]
        if risky(name):
            raise ToolError(f"Box {n} is “{name}”. That sends, deletes or pays, so he has to say its name: click_on_screen with “{name}” asks him")
        if role == "sign":  # a button without words. What he meant with it is kept with its picture, so it is found alone the next time
            await reach.work_window()
            meant, (x, y) = _LAST.get("what") or name, (box[0] + box[2] / 2, box[1] + box[3] / 2)
            await read_screen()
            window = await reach.work_window()
            reach._BOXES[x, y] = box
            reach._HOW.clear()
            reach._HOW.update(what=meant, where=window.app.lower(), window=window, by="icon", told=None, icon=await asyncio.to_thread(controls.patch, sight.SHOT["image"], x, y))
            _LAST["marks"] = []
            return await reach._press_at(meant, meant, x, y)
        told = await controls.read(fresh=True)
        one = next((c for c in (told.controls if told else []) if c.name == name and c.role == role and abs(c.x - box[0]) < 60 and abs(c.y - box[1]) < 60), None)
        if one is None:
            result = await TOOLS["click_on_screen"].run(files, name)
            return Result(result.text, title=result.title, items=result.items, ok=result.ok, doubt=result.doubt)
        well = await _press(told, one, str(n), True)
        _LAST["marks"] = []
        return Result(f"Pressed box {n}, “{name}”." + ("" if well else " Nothing in the window changed after it. Say that."), title=f"Pressed {name}", items=[name], doubt=not well)
    from .reach import work_window

    window = await work_window()
    told = await controls.read(window, fresh=True)
    rows: list[tuple[str, str, tuple[float, float, float, float]]] = []
    if told:
        rows = [(c.name, c.role, c.box) for c in controls.listed(told, 60) if c.name and c.w > 6 and c.h > 6 and not c.off]
    if signs:
        rows = [("", "sign", (s.x - 5, s.y - 5, s.w + 10, s.h + 10)) for s in signs]
    elif not rows and what:  # he looks for a button that is only a sign: everything of that size, and no words between it
        await read_screen()
        k = await reach._scale()
        found = await asyncio.to_thread(icons.forms, sight.SHOT["image"], icons.letters(sight.SHOT["words"], reach._BOXES)) if sight.SHOT.get("image") is not None else []
        apart: list[tuple[float, float, float, float]] = []
        for x, y, w, h, _ in sorted(found, key=lambda f: -f[2] * f[3]):
            if min(w, h) >= 6 and max(w, h) >= 12 and window.x * k <= x <= (window.x + window.w) * k and window.y * k <= y <= (window.y + window.h) * k and all(abs(x + w / 2 - a - c / 2) > 20 or abs(y + h / 2 - b - d / 2) > 20 for a, b, c, d in apart):
                apart.append((float(x), float(y), float(w), float(h)))
        rows = [("", "sign", (x - 5, y - 5, w + 10, h + 10)) for x, y, w, h in sorted(apart, key=lambda b: (round(b[1] / 40), b[0]))[:40]]
    if not rows:  # the program tells nothing: then the words that stand there, read by Jinn's own eyes
        rows = [(w[0], "word", (w[1] - max(14, len(w[0]) * 4), w[2] - 11, max(28, len(w[0]) * 8), 22)) for w in await read_screen(only_front=True) if len(w[0].strip()) > 1][:60]
    if what and not any(r[1] == "sign" for r in rows):
        rows = [r for r in rows if what.casefold() in r[0].casefold()] or rows
    if not rows:
        raise ToolError(f"{window.program} shows nothing that I can put a box round")
    _LAST.update(at=time.monotonic(), marks=rows, what=what if any(r[1] == "sign" for r in rows) else "")
    await bar.out_of((window.x, window.y, window.w, window.h))
    marks = [{"box": list(box), "n": i, "risky": risky(name)} for i, (name, _, box) in enumerate(rows, 1)]
    if not await show_act("mark_screen", (window.x, window.y, window.w, window.h), marks=marks, seconds=18):
        raise ToolError("Boxes can only be drawn from Jinn's own window")
    named = [f"{i}. {name} ({role})" for i, (name, role, _) in enumerate(rows, 1)]
    return Result(f"{len(rows)} things in {window.program} have a numbered box on his screen for 18 seconds: " + "; ".join(named) + ". He can say “press 5”.", title=f"{len(rows)} boxes", items=named)


def say(result: Result, bengali: bool, tool: str) -> str:
    """What he hears, without a brain."""
    n = len(result.items)
    if tool == "mark_screen":
        if result.title.startswith("Pressed"):
            return (f"“{result.items[0]}” চেপেছি।" if bengali else f"Pressed “{result.items[0]}”.") + ((" কিন্তু তাতে কিছু বদলায়নি।" if bengali else " But nothing changed after it.") if result.doubt else "")
        return f"{n}টা জিনিসে নম্বর দিয়ে বক্স এঁকেছি। যেটা চান তার নম্বর বলুন।" if bengali else f"{n} things have a box with a number. Say the number of the one you want."
    if tool == "do_shown":
        return ("আপনি যেভাবে দেখিয়েছিলেন, সেভাবেই করেছি।" if bengali else "Done, the way you showed me.") + ((" তবে শেষ ধাপটায় কিছু বদলাতে দেখিনি।" if bengali else " But I did not see anything change after one step.") if result.doubt else "")
    if result.title == "Watching":
        return "দেখছি। আপনি করে দেখান, শেষ হলে বলুন “দেখানো শেষ”। কী টাইপ করছেন সেটা দেখি না।" if bengali else "I am watching. Show me, and say “that's it” when you are through. What you type I do not look at."
    if result.title.startswith("Learned: "):
        name = result.title[9:]
        return f"শিখেছি: “{name}”, {n} ধাপে। " + ", ".join(result.items[:6]) + (" ..." if n > 6 else "") + "। এখন থেকে বললেই করব।" if bengali else f"Learned: “{name}”, in {n} steps. " + ", ".join(result.items[:6]) + ("…" if n > 6 else "") + ". Say it, and I do it."
    if result.title == "How shall it be called?":
        return f"{n}টা ধাপ দেখেছি। এটার নাম কী দেব?" if bengali else f"I saw {n} steps. What shall I call it?"
    if result.title == "Lesson dropped":
        return "ঠিক আছে, এটা রাখিনি।" if bengali else "All right, I did not keep it."
    if result.title == "Shown":
        if not n:
            return "এখনো কিছু দেখাননি। বলুন “আমি দেখাচ্ছি”, তারপর মাউসে করে দেখান।" if bengali else "Nothing yet. Say “watch me”, then show it with the mouse."
        return ("মাউসে যা শিখিয়েছেন: " if bengali else "What you have shown me: ") + "; ".join(i.split("|")[0] for i in result.items) + ("।" if bengali else ".")
    return ""


for tool in (
    Tool("watch_me", "He shows you with his own mouse how something is done, and you learn it. state=start when he says he will show it, state=done when he is through, drop to throw it away, list for what he has shown", {"state": "start, done, drop or list", "name": "(optional) what it is, in his words: “send a photo to Rahim”"}, watch_me, "Watching you"),
    Tool("do_shown", "Do something that he has shown you with the mouse before, step by step, with a look after each step", {"name": "what he called it", "text": "(optional) what is to be written, if something is written in it; two texts are parted by |", "names": "(optional) a name that is another one now, as JSON: {\"Rahim\": \"Karim\"}"}, do_shown, "Doing it as you showed me", confirm=_asks),
    Tool("mark_screen", "Put a numbered box round everything that can be pressed in the window in front of him, or press the box with a number. Use it when a thing cannot be found by its name", {"press": "(optional) the number of a box", "what": "(optional) only things with this word"}, mark_screen, "Putting boxes on the screen"),
):  # fmt: skip
    TOOLS[tool.name] = tool
