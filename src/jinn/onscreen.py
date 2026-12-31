"""One truth about what stands on his screen.

On 29 Dec 2026 Saif asked eight times for a website that existed. Each time Jinn drew a new one, said "it is open in
front of you" and, asked what was open, read a different window. So now there is one place that knows: the page of
Jinn's own window says what really lies open in it, the desktop says which window is in front, and nothing is called
open, shown or closed before it was seen here.
"""

from __future__ import annotations

import asyncio
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

from .browser import BROWSER
from .self import INSIDE, told_where
from .tools import TOOLS, Files, Result, Tool, ToolError, card
from .windows import DESKTOP

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
STATE: dict[str, Any] = {"away": False, "at": 0.0, "open": [], "kept": [], "docked": [], "harbour": False, "windows": [], "over": False, "hidden": False, "buttons": [], "pressed": {}, "words": ""}
# He means what lies outside Jinn's window: his own desktop and the programs on it.
OUTSIDE = re.compile(_nfc(r"(?i)\b(?:desktop|task ?bar|touch ?bar|outside|behind (?:you|jinn)|other (?:windows?|programs?)|my (?:browser|brave|chrome|firefox|edge)|brave|chrome|firefox|whatsapp|gmail|whole (?:screen|display))\b|ডেস্কটপ|টাস্ক ?বার|বাইরে|পেছনে|পিছনে|পুরো স্ক্রি?ন"))
_SAID = {"file": ("ফাইল", "the file"), "pictures": ("ছবিগুলো", "your pictures"), "web": ("ওয়েব পেজ", "the web page"), "folder": ("ফোল্ডার", "the folder"), "report": ("রিপোর্ট", "the report"), "terminal": ("টার্মিনাল", "the terminal"), "settings": ("সেটিংস", "the settings"),
         "talk": ("কথাবার্তার প্যানেল", "the conversation"), "space": ("স্পেস", "the space"), "mind": ("মাইন্ড", "my mind"), "plans": ("পরিকল্পনা", "your plans"), "lesson": ("হাতের পাঠ", "the hand training with the camera"), "bench": ("ওয়ার্কবেঞ্চ", "the workbench"),
         "code": ("Edith-এর কাজের ঘর", "Edith, the coding agent"), "scribe": ("কোড লেখার জানালা", "the code window"), "lu": ("LU", "LU"), "tree": ("ট্রি", "the tree")}  # fmt: skip


def told(what: object) -> None:
    """What the page of Jinn's window reports whenever something in it opens or closes."""
    given = what if isinstance(what, dict) else {}
    text = lambda one, key, most=160: one[key][:most] if isinstance(one.get(key), str) else ""  # noqa: E731
    things = [{"kind": text(o, "kind", 20), "key": text(o, "key", 20) or text(o, "kind", 20), "name": text(o, "name"), "place": text(o, "place", 400), "url": text(o, "url", 400)} for o in ({"kind": o} if isinstance(o, str) else o for o in given.get("open", [])[:12]) if isinstance(o, dict)] if isinstance(given.get("open"), list) else []
    docked = [{"kind": text(k, "kind", 20), "key": text(k, "key", 20) or text(k, "kind", 20), "id": text(k, "id", 24), "place": text(k, "place", 400), "name": text(k, "name", 80)} for k in ({"name": k} if isinstance(k, str) else k for k in given["kept"][:12]) if isinstance(k, dict)] if isinstance(given.get("kept"), list) else []
    STATE.update(at=time.monotonic(), open=[t for t in things if t["kind"]], kept=[d["name"] for d in docked], docked=docked, hidden=given.get("hidden") is True, away=given.get("away") is True, over=given.get("over") is True, harbour=given.get("harbour") is True,
                 windows=[{"kind": text(w, "kind", 20), "key": text(w, "key", 20) or text(w, "kind", 20), **{k: float(w[k]) if isinstance(w.get(k), (int, float)) else 0.0 for k in "xywh"}} for w in (given["windows"] if isinstance(given.get("windows"), list) else [])[:12] if isinstance(w, dict)])  # fmt: skip
    if isinstance(given.get("buttons"), list):
        STATE["buttons"] = [b[:32] for b in given["buttons"] if isinstance(b, str)][:46]
    if isinstance(given.get("words"), str):
        STATE["words"] = given["words"][:6000]
    STATE["pressed"] = given["pressed"] if isinstance(given.get("pressed"), dict) else {}
    told_where({"small": given.get("small"), "open": [t["kind"] for t in STATE["open"]]})


def _tells() -> bool:
    return INSIDE["small"] is not None and STATE["at"] > 0


# ── Seen before it is said ────────────────────────────────────────────────

_VISITS = {"space": "space", "plans": "plans", "mind": "mind", "bench": "bench", "talk": "talk", "terminal": "terminal", "report": "report", "manual": "report", "settings": "settings", "models": "settings", "voice": "settings", "words": "settings", "web": "web", "hands": "lesson"}


def _wanted(show: dict) -> tuple[str, str, bool] | None:
    """What the page was asked to do, as (kind, place, open or closed). None: nothing that it could report."""
    if isinstance(look := show.get("look"), dict):
        return "file", "/".join(x for x in (look.get("folder", ""), look.get("name", "")) if x), True
    if "folder" in show and isinstance(show["folder"], str):
        return "folder", show["folder"], True
    if show.get("gallery"):
        return "pictures", "", True
    if show.get("shut"):
        return show["shut"], "", False
    if show.get("visit") in _VISITS:
        return _VISITS[show["visit"]], "", not show.get("close")
    if show.get("visit") == "home":
        return "", "", False
    return None


def lies_open(kind: str, place: str = "") -> bool:
    return any(kind in (o["kind"], o.get("key")) and (not place or o["place"] == place) for o in STATE["open"]) if kind else bool([o for o in STATE["open"] if o["kind"] != "talk"])


async def _jinn_in_front() -> bool:
    """What is open inside Jinn is seen only when no other window lies over it. Then Jinn comes forward."""
    if os.environ.get("JINN_BLIND"):
        return True
    try:
        windows = await DESKTOP.windows()
        mine = next((w for w in reversed(windows) if w.app == "jinn" and not w.small), None)
        if mine is None or mine.front:
            return True  # not told apart on this desktop, or it is there
        await DESKTOP.do("front", mine)
        for _ in range(12):
            await asyncio.sleep(0.12)
            if any(w.id == mine.id and w.front for w in await DESKTOP.windows()):
                return True
        return False
    except ToolError:
        return True


async def seen(show: dict, longest: float = 5) -> str:
    """Waits until the page says that it is so. Gives nothing when it is, otherwise what is wrong, in a sentence."""
    if not _tells():
        return ""
    if name := show.get("press"):
        for _ in range(25):
            if STATE["pressed"].get("name") == name and STATE["pressed"].get("at", 0) > time.time() * 1000 - 6000:
                return "" if STATE["pressed"].get("ok") else f"There is no button “{name}” in your window now that you may press. Those there: {', '.join(STATE['buttons'][:30])}"
            await asyncio.sleep(0.08)
        return f"The button “{name}” did not answer"
    if acts := show.get("windows"):
        from . import panes

        began, first = time.monotonic(), STATE["at"]
        while time.monotonic() - began < longest:
            if (STATE["at"] > first or time.monotonic() - began > 1.2) and panes.stand(acts):
                return "" if await _jinn_in_front() else "It is done inside your window, but another window of his desktop lies over yours"
            await asyncio.sleep(0.08)
        return "It was asked for, but the windows do not stand like that"
    if layout := show.get("layout"):
        from . import arrange

        began, first = time.monotonic(), STATE["at"]
        while time.monotonic() - began < 6.5:  # some of them are only being opened
            if STATE["at"] > first and arrange.stand(layout):
                return "" if await _jinn_in_front() else "They stand like that inside your window, but another window of his desktop lies over yours"
            await asyncio.sleep(0.08)
        return "It was asked for, but measured inside your window they do not stand like that. They stand now: " + arrange.tell(arrange.inside_now(), False)
    if (want := _wanted(show)) is None:
        return ""
    kind, place, open_ = want
    began, first = time.monotonic(), STATE["at"]
    while time.monotonic() - began < longest:
        if STATE["at"] > first and lies_open(kind, place) == open_ or time.monotonic() - began > 1.4 and lies_open(kind, place) == open_:
            break
        await asyncio.sleep(0.08)
    else:
        return "It was opened, but it does not stand on his screen" if open_ else "It was closed, but it still stands on his screen"
    if open_ and INSIDE["small"] is False and not await _jinn_in_front():
        return "It is open inside your window, but another window lies over yours and would not make room"
    return ""


# ── What stands there now ─────────────────────────────────────────────────


def _name(thing: dict, bengali: bool = False) -> str:
    kind = _SAID.get(thing["kind"], ("", ""))[0 if bengali else 1]
    shown = _title(thing) or thing["name"]
    return kind if thing["kind"] in ("talk", "terminal", "settings", "space", "mind", "bench", "pictures") or not shown else f"{'ওয়েবসাইট' if bengali and _made(thing) else 'the website' if _made(thing) else kind} “{shown}”"


def _made(thing: dict) -> bool:
    return thing["kind"] == "file" and thing["place"].lower().endswith((".html", ".htm"))


def _title(thing: dict) -> str:
    """The name of a page as it calls itself: every page that Jinn makes is a file called index.html."""
    return title_of(Path(os.environ.get("JINN_HOME") or Path.home()) / thing["place"]) if _made(thing) else ""


def title_of(path: Path) -> str:
    try:
        found = re.search(r"(?is)<title[^>]*>(.*?)</title>", path.read_text("utf-8", "replace")[:60000])
    except OSError:
        return ""
    return re.sub(r"\s+", " ", re.sub(r"&\w+;", " ", found[1])).strip()[:80] if found else ""


async def _desktop() -> tuple[str, str, list[str], bool]:
    """The window in front, its title, the others that are open, and whether Jinn is the one in front."""
    if os.environ.get("JINN_BLIND"):
        return "", "", [], True
    try:
        windows = await asyncio.wait_for(DESKTOP.windows(), 1.5)
    except (ToolError, asyncio.TimeoutError):
        return "", "", [], True
    front = next((w for w in windows if w.front and not (w.app == "jinn" and w.small)), None)
    others = [f"{w.program}: {w.title[:70]}" for w in reversed(windows) if w.app != "jinn" and w is not front and not w.small]
    if front is None or front.app == "jinn":
        return "", "", others, front is not None or INSIDE["small"] is False
    return front.program, front.title[:90], others, False


async def now() -> dict[str, Any]:
    front, title, others, mine = await _desktop()
    page = BROWSER.page if BROWSER._tab and BROWSER.page.url else None
    return {
        "front": front, "title": title, "others": others[:6], "jinn": mine and INSIDE["small"] is False, "open": STATE["open"] if INSIDE["small"] is False else [], "kept": STATE["kept"],
        "browser": (page.title or page.site)[:90] if page else "", "browser_seen": bool(page) and (lies_open("web") if BROWSER.inside else bool(front and page.title and page.title[:30] in title)),
    }  # fmt: skip


def say(what: dict[str, Any], bengali: bool) -> str:
    """The answer in his language, made of what was seen and nothing else."""
    first = [t for t in what["open"] if t["kind"] != "talk"]
    if what["jinn"]:
        if first:
            rest = [_name(t, bengali) for t in first[1:3]]
            text = f"এখন সামনে আছে {_name(first[0], True)}, আমার ভেতরে খোলা।" if bengali else f"In front now is {_name(first[0])}, open inside me."
            if rest:
                text += f" তার পেছনে {' আর '.join(rest)}।" if bengali else f" Behind it: {' and '.join(rest)}."
        else:
            text = "এখন সামনে শুধু আমি, আমার ভেতরে আর কিছু খোলা নেই।" if bengali else "Only I am in front now. Nothing else is open inside me."
    elif what["front"]:
        text = f"এখন সামনে আছে {what['front']}, “{what['title']}”।" if bengali else f"In front now is {what['front']}, “{what['title']}”."
        if first and INSIDE["small"] is False:
            text += f" {_name(first[0], True)} আমার ভেতরে খোলা, তবে সেটা ঢাকা পড়ে আছে।" if bengali else f" {_name(first[0])[:1].upper()}{_name(first[0])[1:]} is open inside me, but covered."
    else:
        text = "এখন কোনো উইন্ডো সামনে নেই।" if bengali else "No window is in front now."
    if what["browser"] and not what["browser_seen"]:
        text += f" ব্রাউজারে “{what['browser']}” খোলা আছে, কিন্তু এখন সেটা দেখা যাচ্ছে না।" if bengali else f" My browser holds “{what['browser']}”, but it cannot be seen now."
    if what["others"] and not what["jinn"]:
        text += f" আরও খোলা: {', '.join(o.split(':')[0] for o in what['others'][:4])}।" if bengali else f" Also open: {', '.join(o.split(':')[0] for o in what['others'][:4])}."
    return text


async def what_is_on_screen(files: Files) -> Result:
    what = await now()
    lines = [say(what, False)]
    if what["kept"]:
        lines.append(f"Put down at the bottom left: {', '.join(what['kept'])}.")
    if what["others"]:
        lines.append("Other windows that are open, not in front: " + "; ".join(what["others"]) + ".")
    if places := await _places():
        lines.append(places)
    text = "Checked this moment. " + "\n".join(lines) + "\nIf what he looks for is not among these, it is NOT open: say so, open it once more, and claim it only when the answer of that tool says that it was checked on the screen."
    return Result(text, None, "Looked at what is open", [say(what, False)], show={})


async def _places() -> str:
    """Where each window stands, measured."""
    from . import arrange

    if os.environ.get("JINN_BLIND"):
        return ""
    try:
        inside = arrange.inside_now() if INSIDE["small"] is False else []
        return "Where they stand, measured: " + (arrange.tell(inside, False) if inside else arrange.tell(await asyncio.wait_for(arrange.stands(), 2.5), False))
    except (ToolError, asyncio.TimeoutError):
        return ""


async def truth() -> str:
    """The same in one line, for whoever looks at the picture: names and places are known and need not be guessed."""
    what = await now()
    return " ".join([say(what, False), *(["Other open windows: " + "; ".join(what["others"]) + "."] if what["others"] else []), *([places] if (places := await _places()) else [])])


# What stands on Jinn's own window, so that it never again takes its own numbers for a program of his (29 Dec 2026:
# “1000 notes and 330 new today” was called a “KDE Notes widget”, which does not exist).
_OWN = """What things on your own window are: “N notes, M new today” counts what YOU have learnt from your own study (it opens your mind); \
“Learning now” is what you read in quiet hours; Processor, Memory, Storage, Battery and Network on the rings round the Orb are this computer; \
the row at the bottom is the tray with your views, the field “Ask Jinn”, the eye (whether you read the screen), the hand (gestures) and the clock."""


def own_screen(words: list[tuple[str, float, float]]) -> Result:
    """He looks at Jinn's own large window. It tells itself what stands on it, and the reader of pictures adds what is drawn."""
    from . import reach
    from .self import lying

    drawn = reach._seen("", words).text.split("\n", 1)[-1]
    text = (
        f"He looks at YOUR OWN window now, nothing else is in front. Open in it: {lying() or 'nothing special, only you with the Orb'}.\n{_OWN}\n"
        f"Words on it, told by the window itself and exact:\n{STATE['words'][:4200] or '-'}\n\nRead from the picture, with small mistakes:\n{drawn[:2600]}"
    )
    return Result(text, "He looks at your own window.", "Looked at my own window", [lying() or "Only Jinn"], read_locally=True)


# ── A website that exists already is opened, never drawn again ────────────

_THING = r"(?:web ?sites?|web ?pages?|pages?|sites?|landing pages?|portfolio|blog|vlog)"
_LOOKS = re.compile(
    _nfc(
        rf"(?i)^(?:(?:please|now|just|jinn|hey|ok(?:ay)?|can you|could you|i told you to|i said|i want you to|refresh and|find (?:it )?and|search and|go and|then)[, ]+)*"
        rf"(?:find|bring|open|show|display|pull up|get|put|view|see|let me see|go to|take me to|where(?: is|'s)|refresh|reload|look for|re-?open)\b(?P<rest>.{{0,150}}?\b{_THING}\b.*)$"
        r"|^(?P<bn>.{0,90}?(?:ওয়েব ?সাইট|ওয়েব ?পেজ|পেজ|website|web ?page)(?:টা|টি|টাকে|গুলো)?.{0,40}?(?:দেখাও|দেখান|আনো|আনেন|খোলো|খুলো|খোলেন|সামনে|রিফ্রেশ|ওপেন|dekhao|ano|kholo|open).{0,30})$"
    )
)
_ALSO = re.compile(_nfc(r"(?i)\b(?:and|then|to) (?:add|change|fix|make|build|create|write|edit|remove|check|verify|inspect|tell|read|scroll|copy|send|compare)\b|\bhow to\b|(?:বদল|ঠিক কর|যোগ কর|বানাও|বানিয়ে দাও|পড়ো)"))
_OF_OURS = re.compile(_nfc(r"(?i)\b(?:made|created|built|designed|generated|new|newest|newly|latest|last|recent|just|updated|freya|friya|freia|your|you|previous)\b|বানানো|বানিয়েছ|বানাইছ|বানাল|তৈরি করা|তৈরি করেছ|নতুন|শেষ|ফ্রেয়া|ফ্রেইয়া|তোমার"))
_EMPTY = set(_nfc("the a an of by for from to in on at and it its is that this with using my me your our you i one front screen so visible jinn see can side window website websites web page pages site sites landing find bring open show display pull up get put view go take where refresh reload look new newest newly latest last recent just updated made created built designed generated make please now again back which was were browser tab inside full here them there trends trend design designs modern task ওয়েবসাইট ওয়েব সাইট পেজ পেজটা ওয়েবসাইটটা টা যে যেটা আমার তোমার সামনে আনো দেখাও খোলো খুলো নতুন স্ক্রিনে").split())  # fmt: skip


def pages(home: Path) -> list[Path]:
    """Every website that Jinn made, the newest first."""
    found = [p for p in (home / "Documents" / "Jinn").glob("*/index.html") if p.is_file()]
    return sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+|[\u0980-\u09ff]+", re.sub(r"['’]s\b", "", _nfc(text).casefold())) if w not in _EMPTY and len(w) > 1]


def which_page(text: str, files: Files) -> Path | None:
    """The website he means: the one with the most of his words in its name, and of equal ones the newest."""
    made = pages(files.home)
    if not made:
        return None
    wanted, ours = _words(text), bool(_OF_OURS.search(text))
    fits = lambda p: len({w for w in wanted if any(w == n or len(w) > 3 and n.startswith(w) for n in _words(f"{p.parent.name.replace('-', ' ')} {title_of(p)}"))})  # noqa: E731
    best = max(made, key=lambda p: (fits(p), p.stat().st_mtime))
    if fits(best) and (ours or fits(best) >= 0.6 * len(set(wanted))):
        return best
    if ours or not wanted and files.page in made:
        return files.page if not ours and files.page in made else made[0]
    return None


def wants_old(text: str, files: Files) -> Path | None:
    text = _nfc(text).strip()
    if len(text) > 200 or not _LOOKS.match(text) or _ALSO.search(text) or re.search(r"\w\.(?:com|org|net|io|bd|dev|gov|edu)\b", text):
        return None
    return which_page(text, files)


async def show_page(files: Files, which: str = "newest") -> Result:
    """Opens a website that Jinn made before. It never makes one."""
    from . import desk

    path = which_page(which, files) or which_page(f"{which} made", files)
    if path is None:
        raise ToolError("Jinn has made no website yet, so there is none to show")
    outside = bool(re.search(_nfc(r"(?i)\b(?:in|into|with) (?:a |the |my |his |own )*(?:new tab|(?:web )?browser|brave|chrome|firefox|edge)\b|ব্রাউজারে|নতুন ট্যাবে"), which))
    files.page = path
    files.mine.add(path)
    title = title_of(path) or path.parent.name
    if outside:
        done = await desk.open_file(files, str(path), "his browser")
        return Result(f"The website “{title}” that you made before. {done.text}", title="Opened in your browser", items=[title])
    return Result(f"The website “{title}” that you made before ({files.show(path)}) is open inside your window. No new one was made.", title="Opened", items=[title], show={"look": card(files, path)})


# ── Closing what is open inside ───────────────────────────────────────────


async def close_view(files: Files, what: str = "") -> Result:
    """Closes what lies open inside Jinn, by its name or kind. Other programs are closed by window_control."""
    if INSIDE["small"] is not False:
        raise ToolError("Jinn is only the small bar now, so nothing is open inside it. For another program use window_control")
    said, things = _nfc(what).casefold().strip(), [t for t in STATE["open"] if t["kind"]]
    if not things:
        raise ToolError("Nothing is open inside your window")
    page = re.search(_nfc(rf"\b{_THING}\b|ওয়েব|পেজ"), said)
    one = next((t for t in things if said and (said in f"{t['name']} {_title(t)}".casefold() or t["kind"] in said)), None) or (next((t for t in things if _made(t) or t["kind"] == "web"), None) if page else None if said and not re.fullmatch(_nfc(r"(?:the |this |that |it|current(?:ly)?|open|window|thing|one|top|front|\s|এটা|ওটা)*"), said) else things[0])
    if one is None:
        raise ToolError(f"“{what}” is not open inside your window. Open now: {', '.join(_name(t) for t in things)}")
    return Result(f"Closed {_name(one)}.", title="Closed", items=[_title(one) or one["name"]], show={"shut": one.get("key") or one["kind"]})


def mine(name: str) -> str:
    """The button or view of Jinn's own window that he means with this, when that window is the one before him. Else nothing."""
    from . import rooms

    if INSIDE["small"] is not False or STATE["hidden"] or STATE.get("away") or re.search(r"(?i)\b(?:claude|chrome|brave|firefox|youtube|whatsapp|gmail|desktop|task ?bar|other)\b|ক্লড|ব্রাউজার", name):
        return ""
    want = _nfc(re.sub(r"(?i)\b(?:the|button|icon|text|option|word|on the screen|in (?:the )?(?:bottom|lower|top).*|(?:বাটন|বোতাম|লেখা)(?:টা)?)\b", " ", name)).casefold().strip()
    want = " ".join(want.split())
    exact = next((b for b in STATE["buttons"] if want == b.casefold()), "")
    return exact or ((room := rooms.place_of(want)) and {"tray": "Views"}.get(room, room.capitalize())) or ""


def press_button(files: Files, name: str) -> Result:
    """A button of Jinn's own window, by the words on it. What deletes, allows or downloads needs his own hand."""
    if INSIDE["small"] is not False:
        raise ToolError("Your window is only the small bar now. Open it first with visit")
    from . import rooms

    names, want = STATE["buttons"], _nfc(name).casefold().strip()
    if (room := rooms.place_of(want)) and not (names and want in [b.casefold() for b in names]):  # its views are opened by name, whether the menu with their signs is open or not
        done = rooms.visit(files, room)
        return Result(done.text, title=done.title, items=done.items, show=done.show)
    if names and len(names) < 46:  # the page has told all of them, so what is not there is said, and nothing else is pressed
        fits = [b for b in names if want == b.casefold()] or [b for b in names if len(want) > 3 and re.search(rf"\b{re.escape(want)}\b", b.casefold())]
        if not fits:
            raise ToolError(f"There is no button “{name.strip()}” in your window. There are: {', '.join(names)}. To put something down or away use close_view or visit")
        name = fits[0]
    return Result(f"Pressed “{name.strip()}” in your own window.", title="Pressed", items=[name.strip()], show={"press": name.strip()})


_WHICH = re.compile(
    _nfc(
        r"(?i)^(?:(?:please|now|jinn|check|tell me|see|verify|find out|look|can you|do you know|and)[, ]+)*(?:which|what|whats|what's)\b.{0,60}\b(?:open|opened|in front)\b.{0,50}$|^(?:check |tell me |see )?(?:which|what) (?:window|page|web ?page|app|application|program|tab)s?\b.{0,60}\b(?:displayed|showing|shown|visible|active)\b.{0,40}$"
        r"|^.{0,30}(?:কোন|কী|কি) ?(?:কী|কি)? ?(?:উইন্ডো|পেজ|ওয়েবসাইট|ওয়েব ?পেজ|অ্যাপ|প্রোগ্রাম|জিনিস|window|page|app)?(?:টা|গুলো)? ?(?:এখন )?(?:স্ক্রি?নে |সামনে )?(?:এখন )?(?:খোলা|ওপেন|open|দেখা যাচ্ছে|দেখা যায়).{0,24}$"
    )
)
_NOT_WHICH = re.compile(r"(?i)\b(?:tabs|models?|ai|best|better|free|code|task ?bar|file|folder|door|shop|open source|openai|how|why|when|say|says|mean|written)\b")


# “Is KCalc open?”: looked up in the desktop's own list and answered from it. A model that looked at the picture had said
# “no, it is not open”, because another window lay over it (29 Dec 2026, on a test desktop with real windows).
_IS_IT = re.compile(
    _nfc(
        r"(?i)\W*(?:(?:jinn|ok|please|check(?: (?:the|my) screen)?(?: and tell me)?|tell me|see|look|and|now|if|whether|has|is|are|did|does)[, ]+)*(?P<en>[\w .+’'-]{2,40}?)\s+(?:really |actually |still |now )*(?:open(?:ed)?|running|there|on (?:the|my) screen)(?: now| or not| on (?:the|my) screen)?\W*(?:check(?: (?:the|my) screen)?)?\W*"
        r"|\W*(?:(?:জিন|দেখো(?: তো)?|চেক করো|এখন)[, ]+)*(?P<bn>[\w\u0980-\u09ff .+-]{2,40}?)(?:টা|টি)?\s+(?:কি\s+)?(?:এখনো?\s+)?(?:খোলা|খুলেছে|খুলছে|চালু|ওপেন)(?:\s+(?:আছে|হয়েছে|হইছে))?\s*(?:কি না|কিনা|কি|নাকি)?\W*(?:(?:আমি তো )?দেখছি না|দেখো(?: তো)?|চেক করো)?\W*"
    )
)
_NOTHING = {"it", "that", "this", "the file", "everything", "anything", "the door", "the shop", "it is", "এটা", "ওটা", "সেটা", "দোকান", "দরজা", "কিছু", "সব"}


_BONES = dict(zip("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহড়ঢ়য়ৎংঁঃ", "k k g g n c c j j n t t d d n t t d d n p f b v m j r l s s s h r r i t n - -".split()))
_ALSO_CALLED = {_nfc("ক্যালকুলেটর"): ("calc",), "calculator": ("calc",), _nfc("ব্রাউজার"): ("brave", "firefox", "chrom", "edge"), "browser": ("brave", "firefox", "chrom", "edge"), _nfc("টার্মিনাল"): ("konsole", "terminal"), "terminal": ("konsole", "terminal"), _nfc("ফাইল ম্যানেজার"): ("dolphin", "explorer"), "file manager": ("dolphin", "explorer"), "notepad": ("notepad", "kwrite", "kate")}


def _bones(name: str) -> str:
    """The consonants alone, in one alphabet: ব্রেভ and Brave are both b-r-v."""
    text = "".join(_BONES.get(c, c) for c in unicodedata.normalize("NFC", name).casefold())
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[^b-df-hj-np-tv-z]", "", re.sub("ph", "f", re.sub("ck|c(?![eihy])|q", "k", text))))


async def is_open(files: Files, name: str) -> Result:
    """Whether a program, file or page is open, and whether he can see it. From the list of windows, never from memory."""
    want = _nfc(name).casefold().strip()
    inside = [t for t in (STATE["open"] if INSIDE["small"] is False else []) if want in f"{t['name']} {_title(t)} {t['kind']}".casefold()]
    try:
        windows = await DESKTOP.windows()
    except ToolError:
        windows = None
    if inside:
        return Result(f"Yes: {_name(inside[0])} is open inside your own window.", title="It is open", items=[name, "front", ""])
    if windows is None:
        return Result("The desktop did not answer, so it cannot be said.", title="Could not look", items=[name, "unknown", ""], doubt=True)
    squeeze = lambda t: re.sub(r"[\W_]+", "", _nfc(t).casefold())  # noqa: E731
    hits = [w for w in windows if w.app != "jinn" and len(squeeze(want)) > 1 and squeeze(want) in squeeze(f"{w.program} {w.app} {w.title}")]
    if not hits:  # said in Bangla letters, or heard a little wrong
        from difflib import SequenceMatcher

        from .tools import sounds

        like = lambda w: max((SequenceMatcher(None, sounds(want), sounds(part)).ratio() for part in (w.program, *w.title.split()) if len(part) > 2), default=0)  # noqa: E731
        called, bones = _ALSO_CALLED.get(want, ()), _bones(want)
        hits = [w for w in windows if w.app != "jinn" and len(want) > 2 and (like(w) >= 0.8 or any(c in f"{w.program} {w.app}".casefold() for c in called) or len(bones) > 2 and bones in (_bones(w.program), _bones(w.title.split(" ")[0])))]
    if not hits:
        others = ", ".join(dict.fromkeys(w.program for w in windows if w.app != "jinn"))
        return Result(f"No: no window of “{name}” is open. Open are: {others or 'none'}. Offer to open it.", title="Not open", items=[name, "none", others])
    best = next((w for w in hits if w.front), None) or next((w for w in reversed(hits) if not w.small), hits[-1])
    front = next((w.program for w in windows if w.front), "")
    where = "front" if best.front else "small" if best.small else "behind"
    told = {"front": "it stands in front", "small": "but it lies in the taskbar, not on the screen", "behind": f"but {front or 'another window'} lies over it"}[where]
    return Result(f"Yes: “{best.title[:80]}” ({best.program}) is open, {told}. {best.w:.0f} × {best.h:.0f}.", title="It is open", items=[best.program, where, front if where == "behind" else f"{best.w:.0f} × {best.h:.0f}"])


def say_open(result: Result, bengali: bool) -> str:
    name, where, more = result.items
    size = more.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) if bengali else more
    if bengali:
        return {"front": f"হ্যাঁ, {name} খোলা আছে, একদম সামনে{f', মাপ {size}' if size else ''}।", "behind": f"হ্যাঁ, {name} খোলা আছে, কিন্তু {more or 'আরেকটা উইন্ডো'}-এর পেছনে ঢাকা পড়ে আছে, তাই দেখছেন না। সামনে আনতে বলুন: “{name} সামনে আনো”।", "small": f"{name} খোলা আছে, কিন্তু টাস্কবারে নামানো, তাই পর্দায় দেখা যাচ্ছে না। “{name} সামনে আনো” বললে আনব।", "none": f"না, {name} খোলা নেই। পর্দায় এর কোনো উইন্ডো পাইনি। খুলব?"}.get(where, "ডেস্কটপ উত্তর দিল না, তাই নিশ্চিত বলতে পারছি না।")
    return {"front": f"Yes, {name} is open, right in front{f', {size}' if size else ''}.", "behind": f"Yes, {name} is open, but {more or 'another window'} lies over it, so you do not see it. Say “bring {name} to the front”.", "small": f"{name} is open, but it is down in the taskbar, so it is not on your screen. Say “bring {name} to the front”.", "none": f"No, {name} is not open. There is no window of it on your screen. Shall I open it?"}.get(where, "The desktop did not answer, so I cannot say for sure.")


# Two wishes: “check what is on the screen and close all windows” got only the first (31 Dec 2026).
_AND_MORE = re.compile(r"(?i)\b(?:and|then) (?:then |also )?(?:close|minimi[sz]e|open|hide|move|click|delete|send|write|type)\b")


def match(text: str, files: Files) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """What he wants to know or see of the screen, when it needs no model."""
    plain = re.sub(r"[.!?।]+$", "", _nfc(text).strip())
    if len(plain) < 80 and (asked := _IS_IT.fullmatch(plain)) and re.match(_nfc(r"(?i)\W*(?:(?:jinn|ok|please|now|and)[, ]+)*(?:is|are|has|did|check|tell me|see|look)\b|.*(?:কি|কিনা|কি না|নাকি|দেখছি না|চেক|দেখো)"), plain):
        name = re.sub(_nfc(r"(?i)^(?:the|my|is|are|has|if|whether)\s+|\s+(?:app|program|window|is|are|has|did|কি)$"), "", (asked["en"] or asked["bn"] or "").strip()).strip()
        if name and name.casefold() not in _NOTHING and not re.search(r"(?i)\b(?:tabs?|door|shop|store|source|school|office|bank|market|who|what|which|why|how|when|where|internet|wifi|bluetooth|light|you|your|anything|something|there)\b|দোকান|স্কুল|অফিস|ব্যাংক|কলেজ|বাজার|লাইট|কে |কী |কোন", name):
            return "is_open", {"name": name}, ("", "")
    if len(plain) < 130 and _WHICH.match(plain) and not _NOT_WHICH.search(plain) and not _AND_MORE.search(plain):
        return "what_is_on_screen", {}, ("", "")
    if wants_old(plain, files):
        return "show_page", {"which": plain}, ("", "")
    if len(plain) < 90 and INSIDE["small"] is False and STATE["open"] and re.fullmatch(_nfc(rf"(?i)(?:please |now |ok |jinn )*(?:close|remove|hide|clear|take away|get rid of|shut)\b(?: (?:the|that|this|it|my|currently|current|open|opened|made))*(?: [\w'’-]+){{0,5}}? ?{_THING}(?: (?:from|off|on) (?:the |my )?(?:screen|front))?|.{{0,30}}(?:ওয়েব ?সাইট|ওয়েব ?পেজ|পেজ)(?:টা|টি)? (?:বন্ধ|সরাও|সরিয়ে|ক্লোজ).{{0,14}}"), plain):
        return "close_view", {"what": plain}, ("", "")
    return None


def not_seen(tool: str, result: Result, bengali: bool) -> str:
    """It was started, but the look at the screen did not find it."""
    name = result.items[0] if result.items else ""
    if tool in ("open_app", "open_file", "open_folder", "open_website", "search_in_browser", "open_helper"):
        lies = re.search(r"but (.{2,40}?) lies in front of it", result.text)
        if lies:
            return f"{name} খুলেছে, কিন্তু সামনে আসছে না, তার উপরে {lies[1]} আছে।" if bengali else f"{name} is open, but {lies[1]} lies over it and it does not come forward."
        return f"{name} চালু করেছি, কিন্তু পর্দায় তাকিয়ে এখনো দেখছি না। কয়েক সেকেন্ড পরে “খুলেছে কি?” বললে আবার দেখব।" if bengali else f"I started {name}, but looking at the screen I do not see it yet. Ask “is it open?” in a few seconds and I look again."
    return "ক্লিক করেছি, কিন্তু স্ক্রিনে কিছু বদলাতে দেখলাম না। ঠিক জায়গাটা আরেকটু বলে দেবেন?" if bengali else "I clicked it, but nothing on the screen changed. Can you tell me the place a little more exactly?"


def after(tool: str, result: Result, bengali: bool, what: dict[str, Any] | None = None) -> str:
    name = result.items[0] if result.items else ""
    if tool == "open_app" and "Checked on the screen" in result.text:
        return f"{name} খুলেছে, পর্দায় দেখে নিয়েছি, সামনে আছে।" if bengali else f"{name} is open. I looked: it is in front of you."
    if tool == "show_page":
        if "browser" in result.title:
            return f"“{name}” আপনার ব্রাউজারে খুলেছি।" if bengali else f"“{name}” is open in your browser."
        return f"“{name}” এখন আপনার সামনে। আগেরটাই, নতুন করে বানাইনি।" if bengali else f"“{name}” is in front of you now. It is the one I made before."
    if tool == "close_view":
        return f"“{name}” বন্ধ করেছি।" if bengali else f"“{name}” is closed."
    return ""


for tool in (
    Tool("what_is_on_screen", "Say truly what is open and visible on his screen this moment: inside your own window and on his desktop. Use it whenever he asks what, which page or which window is open, or says that something is not visible", {}, what_is_on_screen, "Checking the screen"),
    Tool("is_open", "Whether a program, file or page is open now and whether he can see it. Always use it before saying that something is or is not open", {"name": "its name, for example KCalc or report.pdf"}, is_open, "Looking whether it is open"),
    Tool("show_page", "Open a website that you made earlier, by its name or “newest”. Use it for find, bring, open, show and refresh. It never makes a new one", {"which": "words of its name, for example Freya blog, or newest"}, show_page, "Bringing the page"),
    Tool("press_button", "Press a button or switch of your own window by the words on it, for anything that visit cannot do. The names that are there now stand in what you know about your window", {"name": "the words on it, for example Newest, Lines, Take apart"}, press_button, "Pressing it"),
    Tool("close_view", "Close something that is open inside your own window: a page, file, folder, picture or view", {"what": "its name or kind, or leave out for the one in front (optional)"}, close_view, "Closing it"),
):  # fmt: skip
    TOOLS[tool.name] = tool
