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
STATE: dict[str, Any] = {"at": 0.0, "open": [], "kept": [], "hidden": False, "buttons": [], "pressed": {}, "words": ""}
# He means what lies outside Jinn's window: his own desktop and the programs on it.
OUTSIDE = re.compile(_nfc(r"(?i)\b(?:desktop|task ?bar|touch ?bar|outside|behind (?:you|jinn)|other (?:windows?|programs?)|my (?:browser|brave|chrome|firefox|edge)|brave|chrome|firefox|whatsapp|gmail|whole (?:screen|display))\b|ডেস্কটপ|টাস্ক ?বার|বাইরে|পেছনে|পিছনে|পুরো স্ক্রি?ন"))
_SAID = {"file": ("ফাইল", "the file"), "pictures": ("ছবিগুলো", "your pictures"), "web": ("ওয়েব পেজ", "the web page"), "folder": ("ফোল্ডার", "the folder"), "report": ("রিপোর্ট", "the report"), "terminal": ("টার্মিনাল", "the terminal"), "settings": ("সেটিংস", "the settings"),
         "talk": ("কথাবার্তার প্যানেল", "the conversation"), "space": ("স্পেস", "the space"), "mind": ("মাইন্ড", "my mind"), "lesson": ("হাতের পাঠ", "the hand training with the camera"), "bench": ("ওয়ার্কবেঞ্চ", "the workbench")}  # fmt: skip


def told(what: object) -> None:
    """What the page of Jinn's window reports whenever something in it opens or closes."""
    given = what if isinstance(what, dict) else {}
    text = lambda one, key, most=160: one[key][:most] if isinstance(one.get(key), str) else ""  # noqa: E731
    things = [{"kind": text(o, "kind", 20), "name": text(o, "name"), "place": text(o, "place", 400), "url": text(o, "url", 400)} for o in ({"kind": o} if isinstance(o, str) else o for o in given.get("open", [])[:12]) if isinstance(o, dict)] if isinstance(given.get("open"), list) else []
    STATE.update(at=time.monotonic(), open=[t for t in things if t["kind"]], kept=[k[:80] for k in given.get("kept", []) if isinstance(k, str)][:6] if isinstance(given.get("kept"), list) else [], hidden=given.get("hidden") is True)
    if isinstance(given.get("buttons"), list):
        STATE["buttons"] = [b[:32] for b in given["buttons"] if isinstance(b, str)][:46]
    if isinstance(given.get("words"), str):
        STATE["words"] = given["words"][:6000]
    STATE["pressed"] = given["pressed"] if isinstance(given.get("pressed"), dict) else {}
    told_where({"small": given.get("small"), "open": [t["kind"] for t in STATE["open"]]})


def _tells() -> bool:
    return INSIDE["small"] is not None and STATE["at"] > 0


# ── Seen before it is said ────────────────────────────────────────────────

_VISITS = {"space": "space", "mind": "mind", "bench": "bench", "talk": "talk", "terminal": "terminal", "report": "report", "manual": "report", "settings": "settings", "models": "settings", "voice": "settings", "words": "settings", "web": "web", "hands": "lesson"}


def _wanted(show: dict) -> tuple[str, str, bool] | None:
    """What the page was asked to do, as (kind, place, open or closed). None: nothing that it could report."""
    if isinstance(look := show.get("look"), dict):
        return "file", "/".join(x for x in (look.get("folder", ""), look.get("name", "")) if x), True
    if "folder" in show and isinstance(show["folder"], str):
        return "folder", "", True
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
    return any(o["kind"] == kind and (not place or o["place"] == place) for o in STATE["open"]) if kind else bool([o for o in STATE["open"] if o["kind"] != "talk"])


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


async def seen(show: dict, longest: float = 3.2) -> str:
    """Waits until the page says that it is so. Gives nothing when it is, otherwise what is wrong, in a sentence."""
    if not _tells():
        return ""
    if name := show.get("press"):
        for _ in range(25):
            if STATE["pressed"].get("name") == name and STATE["pressed"].get("at", 0) > time.time() * 1000 - 6000:
                return "" if STATE["pressed"].get("ok") else f"There is no button “{name}” in your window now that you may press. Those there: {', '.join(STATE['buttons'][:30])}"
            await asyncio.sleep(0.08)
        return f"The button “{name}” did not answer"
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
    text = "Checked this moment. " + "\n".join(lines)
    return Result(text, None, "Looked at what is open", [say(what, False)], show={})


async def truth() -> str:
    """The same in one line, for whoever looks at the picture: the names of programs are known and need not be guessed."""
    what = await now()
    return " ".join([say(what, False), *(["Other open windows: " + "; ".join(what["others"]) + "."] if what["others"] else [])])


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
    return Result(f"Closed {_name(one)}.", title="Closed", items=[_title(one) or one["name"]], show={"shut": one["kind"]})


def press_button(files: Files, name: str) -> Result:
    """A button of Jinn's own window, by the words on it. What deletes, allows or downloads needs his own hand."""
    if INSIDE["small"] is not False:
        raise ToolError("Your window is only the small bar now. Open it first with visit")
    names, want = STATE["buttons"], _nfc(name).casefold().strip()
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


def match(text: str, files: Files) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """What he wants to know or see of the screen, when it needs no model."""
    plain = re.sub(r"[.!?।]+$", "", _nfc(text).strip())
    if len(plain) < 130 and _WHICH.match(plain) and not _NOT_WHICH.search(plain):
        return "what_is_on_screen", {}, ("", "")
    if wants_old(plain, files):
        return "show_page", {"which": plain}, ("", "")
    if len(plain) < 90 and INSIDE["small"] is False and STATE["open"] and re.fullmatch(_nfc(rf"(?i)(?:please |now |ok |jinn )*(?:close|remove|hide|clear|take away|get rid of|shut)\b(?: (?:the|that|this|it|my|currently|current|open|opened|made))*(?: [\w'’-]+){{0,5}}? ?{_THING}(?: (?:from|off|on) (?:the |my )?(?:screen|front))?|.{{0,30}}(?:ওয়েব ?সাইট|ওয়েব ?পেজ|পেজ)(?:টা|টি)? (?:বন্ধ|সরাও|সরিয়ে|ক্লোজ).{{0,14}}"), plain):
        return "close_view", {"what": plain}, ("", "")
    return None


def after(tool: str, result: Result, bengali: bool, what: dict[str, Any] | None = None) -> str:
    name = result.items[0] if result.items else ""
    if tool == "show_page":
        if "browser" in result.title:
            return f"“{name}” আপনার ব্রাউজারে খুলেছি।" if bengali else f"“{name}” is open in your browser."
        return f"“{name}” এখন আপনার সামনে। আগেরটাই, নতুন করে বানাইনি।" if bengali else f"“{name}” is in front of you now. It is the one I made before."
    if tool == "close_view":
        return f"“{name}” বন্ধ করেছি।" if bengali else f"“{name}” is closed."
    return ""


for tool in (
    Tool("what_is_on_screen", "Say truly what is open and visible on his screen this moment: inside your own window and on his desktop. Use it whenever he asks what, which page or which window is open, or says that something is not visible", {}, what_is_on_screen, "Checking the screen"),
    Tool("show_page", "Open a website that you made earlier, by its name or “newest”. Use it for find, bring, open, show and refresh. It never makes a new one", {"which": "words of its name, for example Freya blog, or newest"}, show_page, "Bringing the page"),
    Tool("press_button", "Press a button or switch of your own window by the words on it, for anything that visit cannot do. The names that are there now stand in what you know about your window", {"name": "the words on it, for example Newest, Lines, Take apart"}, press_button, "Pressing it"),
    Tool("close_view", "Close something that is open inside your own window: a page, file, folder, picture or view", {"what": "its name or kind, or leave out for the one in front (optional)"}, close_view, "Closing it"),
):  # fmt: skip
    TOOLS[tool.name] = tool
