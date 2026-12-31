"""Every button, field and tab by its true name: told by the programs themselves, not guessed from a picture.

30 Dec 2026, Saif: “it does not recognise the tabs in Brave … it has to know where to search, where to call, learn the icons, read
their names, and press freely everywhere.” Until then an icon was looked for in a picture by the online eyes: ten to thirty
seconds, and sometimes the wrong one. Programs tell what they consist of to screen readers for blind people. The same is
asked here (AT-SPI on Linux, UI Automation on Windows): each tab, each button with only an icon on it, each empty field,
with its name and place, in a tenth of a second.

- A word means the thing, not its spelling: “কল”, “call”, “phone icon” are the button “Voice call” (CONCEPTS).
- What was found once by its looks is kept with a small picture of the icon, and found again by it without the online eyes.
- What a site has to offer is kept per site, so that Jinn knows it the next time (his chats, names and numbers are not).
- Nothing in a field for a password is ever read or written.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import time
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import guard, words
from .system import place
from .tools import ToolError
from .windows import DESKTOP, Window

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
FILE = place.DATA / "controls.json"
SEES = {"button", "field", "tab", "link", "menu", "switch", "slider", "item"}
_CHROMES = re.compile(r"(?i)brave|chrom|edge|vivaldi|opera")
FLAG = "--force-renderer-accessibility"

# what is meant: how it is called on the thing itself (English and Bangla) ; how he says it ; how it looks
CONCEPTS: dict[str, tuple[str, str, str]] = {
    "search": ("search|find|search or start a new chat|search youtube|search google|search facebook|সার্চ|খুঁজুন|অনুসন্ধান", "search|search box|search bar|magnifier|সার্চ|সার্চ বার|সার্চ বক্স|খোঁজার ঘর|খোঁজার জায়গা", "a magnifying glass"),
    "address bar": ("address and search bar|location|enter url or search", "address bar|url|url bar|link bar|অ্যাড্রেস বার|ঠিকানার ঘর|লিংকের ঘর", ""),
    "voice call": ("voice call|audio call|start a voice call|call|start voice call|অডিও কল|ভয়েস কল|কল করুন", "call|voice call|audio call|phone|phone icon|কল|ফোন|অডিও কল|কল বাটন|ভয়েস কল", "a telephone receiver"),
    "video call": ("video call|start a video call|start video call|ভিডিও কল", "video call|ভিডিও কল", "a video camera"),
    "end call": ("end call|leave call|hang up|leave meeting|decline|কল কাটুন|কল শেষ করুন", "end call|end the call|hang up|cut the call|কল কাটো|কল কেটে দাও|ফোন রাখো|কল শেষ", "a red round button with a telephone receiver that lies down"),
    "answer call": ("accept|answer|answer call|join|গ্রহণ করুন", "answer|pick up|accept the call|receive|কল ধরো|রিসিভ|ফোন ধরো", "a green round button with a telephone receiver"),
    "microphone": ("microphone|mic|voice input|start voice input|voice mode|use voice mode|dictate|dictation|start dictation|search by voice|search with your voice|record|মাইক|মাইক্রোফোন", "mic|microphone|mike|মাইক|মাইক্রোফোন|মাইকটা", "a microphone"),
    "microphone off": ("mute|mute microphone|turn off microphone|unmute|turn on microphone|mic|মিউট", "mute|unmute|mic|microphone|মিউট|মাইক", "a microphone, or one with a stroke through it"),
    "camera": ("turn off camera|turn on camera|camera|stop video|start video|ক্যামেরা", "camera|camera off|camera on|ক্যামেরা", "a camera"),
    "send": ("send|send message|post|পাঠান", "send|send button|পাঠাও|সেন্ড", "a paper plane or an arrow"),
    "attach": ("attach|attach files|attach a file|add photos or videos|plus|সংযুক্ত করুন", "attach|attachment|paper clip|file attach|অ্যাটাচ|ফাইল দাও|ফাইল লাগাও", "a paper clip or a plus"),
    "emoji": ("emoji|emojis|choose an emoji|expressions|emojis, gifs, stickers|ইমোজি", "emoji|smiley|ইমোজি", "a smiling face"),
    "voice message": ("voice message|record a voice clip|record voice message|ভয়েস মেসেজ", "voice message|voice note|ভয়েস মেসেজ|ভয়েস নোট", "a microphone"),
    "message field": ("type a message|message|write a message|aa|মেসেজ লিখুন|একটি বার্তা লিখুন", "message box|message field|where to write|মেসেজের ঘর|মেসেজ লেখার জায়গা|লেখার ঘর", ""),
    "new chat": ("new chat|new message|নতুন চ্যাট", "new chat|new message|নতুন চ্যাট|নতুন মেসেজ", "a pencil or a speech bubble with a plus"),
    "settings": ("settings|preferences|options|সেটিংস", "settings|setting|gear|সেটিংস|সেটিং", "a gear wheel"),
    "menu": ("menu|more options|more|main menu|more actions|customize and control brave|options|মেনু|আরও", "menu|three dots|more|hamburger|three lines|মেনু|তিন ডট|থ্রি ডট|আরও", "three dots or three lines"),
    "profile": ("account|your profile|profile|you|account menu|google account|your account|প্রোফাইল", "profile|account|avatar|my picture|প্রোফাইল|অ্যাকাউন্ট", "a round picture of a person"),
    "notifications": ("notifications|alerts|bell|নোটিফিকেশন", "notifications|notification|bell|নোটিফিকেশন|ঘণ্টা", "a bell"),
    "home": ("home|home page|হোম", "home|হোম", "a house"), "back": ("back|go back|পেছনে|previous page", "back|পেছনে যাও|আগের পেজ|ব্যাক", "an arrow to the left"), "forward": ("forward|go forward", "forward|সামনের পেজ|ফরওয়ার্ড", "an arrow to the right"),
    "reload": ("reload|refresh|রিলোড", "reload|refresh|রিফ্রেশ|রিলোড", "a round arrow"), "new tab": ("new tab|নতুন ট্যাব", "new tab|plus tab|নতুন ট্যাব", "a plus beside the tabs"), "close": ("close|dismiss|বন্ধ করুন", "close|x|cross|বন্ধ|ক্রস|কেটে দাও", "a cross"),
    "play": ("play|play video|চালান", "play|প্লে|চালাও", "a triangle"), "pause": ("pause|pause video|বিরতি", "pause|থামাও|পজ", "two upright bars"), "next": ("next|next video|next track|পরবর্তী", "next|পরেরটা|নেক্সট", "an arrow to the right with a bar"), "previous": ("previous|previous video|previous track|আগের", "previous|আগেরটা", "an arrow to the left with a bar"),
    "skip ad": ("skip ad|skip ads|skip|বিজ্ঞাপন এড়িয়ে যান", "skip ad|skip|বিজ্ঞাপন বাদ|অ্যাড স্কিপ|স্কিপ", ""), "full screen": ("full screen|fullscreen|enter fullscreen|পূর্ণ স্ক্রিন", "full screen|fullscreen|ফুল স্ক্রিন", "four corners"), "captions": ("subtitles/closed captions|captions|subtitles|সাবটাইটেল", "captions|subtitles|cc|সাবটাইটেল", "the letters CC"),
    "like": ("like|like this video|লাইক|পছন্দ", "like|thumbs up|লাইক", "a thumb up or a heart"), "dislike": ("dislike|dislike this video", "dislike|thumbs down|ডিসলাইক", "a thumb down"), "share": ("share|শেয়ার", "share|শেয়ার", "an arrow, or three points joined by lines"), "comment": ("comment|leave a comment|add a comment|write a comment|কমেন্ট|মন্তব্য", "comment|কমেন্ট|মন্তব্য", "a speech bubble"),
    "subscribe": ("subscribe|সাবস্ক্রাইব", "subscribe|সাবস্ক্রাইব", ""), "save": ("save|save to|সংরক্ষণ|সেভ", "save|সেভ|সংরক্ষণ", "a bookmark or a floppy disk"), "download": ("download|ডাউনলোড", "download|ডাউনলোড|নামাও", "an arrow down to a line"), "upload": ("upload|upload files|choose file|browse|আপলোড", "upload|choose file|আপলোড", "an arrow up"),
    "compose": ("compose|new mail|create|নতুন লিখুন", "compose|new mail|write a mail|মেইল লেখো|নতুন মেইল|কম্পোজ", "a pencil"), "reply": ("reply|উত্তর দিন", "reply|রিপ্লাই|উত্তর", "an arrow that turns to the left"), "delete": ("delete|move to trash|remove|মুছুন", "delete|trash|bin|মুছো|ডিলিট|ট্র্যাশ", "a waste bin"),
    "edit": ("edit|সম্পাদনা", "edit|pencil|এডিট", "a pencil"), "copy": ("copy|copy link|কপি", "copy|কপি", "two sheets"), "add": ("add|create|new|plus|যোগ করুন", "add|plus|যোগ|প্লাস", "a plus"), "bookmark": ("bookmark this tab|bookmark|edit bookmark for this tab|বুকমার্ক", "bookmark|star|বুকমার্ক|তারা", "a star"),
    "minimise": ("minimize|minimise", "minimise|minimize|মিনিমাইজ", "a line"), "maximise": ("maximize|maximise|restore", "maximise|maximize|বড় করার বাটন", "a square"), "sign in": ("sign in|log in|login|সাইন ইন|লগ ইন", "sign in|log in|login|লগইন|সাইন ইন", ""), "cart": ("cart|basket|shopping cart|কার্ট", "cart|basket|কার্ট", "a shopping cart"), "filter": ("filter|filters|ফিল্টার", "filter|ফিল্টার", "a funnel"),
    "screen share": ("present now|share screen|share your screen", "share screen|present|স্ক্রিন শেয়ার", "a screen with an arrow"), "location": ("your location|my location|show your location", "my location|আমার লোকেশন", "a round target"), "directions": ("directions|দিকনির্দেশ", "directions|route|রাস্তা দেখাও", "an arrow that turns"),
}  # fmt: skip
_CONCEPTS = {name: ([_nfc(x) for x in on.split("|")], [_nfc(x) for x in said.split("|")], looks) for name, (on, said, looks) in CONCEPTS.items()}


@dataclass
class Control:
    name: str
    role: str
    x: float  # the box in pixels of the screen
    y: float
    w: float
    h: float
    way: list = field(default_factory=list)
    on: bool = False
    focus: bool = False
    off: bool = False
    url: str = ""
    page: bool = False  # inside the web page, not a part of the browser itself

    @property
    def middle(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y + self.h / 2

    @property
    def box(self) -> tuple[float, float, float, float]:
        return self.x, self.y, self.w, self.h


@dataclass
class Told:
    window: Window
    controls: list[Control]
    url: str = ""
    at: float = 0.0
    written: str = ""  # a print of the words that stand in the window; the words themselves are not kept

    @property
    def site(self) -> str:
        return re.sub(r"^www\.", "", urlsplit(self.url).hostname or "")

    @property
    def web(self) -> bool:
        """There is a page in it, so the field at the top of the browser is not the one he means."""
        return any(c.role == "page" and c.w * c.h > 40_000 for c in self.controls)

    @property
    def place(self) -> str:
        return self.site or self.window.app.lower()

    @property
    def writing(self) -> bool:
        """The cursor stands in a field, so a single letter would be written, not pressed."""
        return any(c.focus and c.role in ("field", "password") for c in self.controls)


_LAST: dict[str, Told] = {}
_SILENT: dict[str, float] = {}  # programs that tell nothing: not asked again at once


async def _ask(wish: dict[str, Any], seconds: float) -> dict[str, Any]:
    here = Path(__file__).parent / "system"
    if place.WINDOWS:
        command = ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(here / "ax_win.ps1")]
        more: dict[str, Any] = {"creationflags": 0x08000000}
    else:
        if not Path("/usr/bin/python3").exists():
            return {"error": "silent"}
        command, more = ["/usr/bin/python3", "-I", str(here / "ax_linux.py")], {}
    try:
        process = await asyncio.create_subprocess_exec(*command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, **more)
    except OSError:
        return {"error": "silent"}
    try:
        out, _ = await asyncio.wait_for(process.communicate(json.dumps(wish).encode()), seconds)
        return json.loads(out.decode("utf-8", "replace") or "{}") or {"error": "silent"}
    except (asyncio.TimeoutError, ValueError):
        if process.returncode is None:
            process.kill()
            await process.wait()
        return {"error": "slow"}


def _wish(window: Window, do: str, **more: Any) -> dict[str, Any]:
    return {"do": do, "pids": [pid] if (pid := getattr(window, "pid", 0)) else [], "title": window.title, "window": window.id if place.WINDOWS else "", **more}


def placed(found: dict[str, Any], window: Window, k: float) -> list[Control]:
    """The places inside a window as places on the screen. A window has a border that the program itself does not count."""
    fx, fy, fw, fh = found.get("frame") or (0, 0, 0, 0)
    if found.get("screen") or not fw:
        ratio, left, top = 1.0, 0.0, 0.0
    else:
        ratio = 1.0 if k != 1 and abs(fw / max(1, window.w) - k) < 0.04 else k  # some programs count in pixels already
        if bw := getattr(window, "bw", 0):
            ratio = 1.0 if k != 1 and abs(fw / bw - k) < 0.04 else k
        wide, tall = fw * ratio, fh * ratio
        left = window.x * k + (window.w * k - wide) / 2 - fx * ratio
        over = window.h * k - tall
        if bw and abs(bw * k - wide) < 3:  # KWin says exactly where its picture begins
            left, over = window.bx * k - fx * ratio, None
        top = window.by * k - fy * ratio if over is None else window.y * k + (over if over > 0 else over / 2) - fy * ratio  # a title bar above it, or a shadow all around
    out = [Control(str(r.get("name", "")), r["role"], left + r["x"] * ratio, top + r["y"] * ratio, r["w"] * ratio, r["h"] * ratio, r.get("way") or [], bool(r.get("on")), bool(r.get("focus")), bool(r.get("off")), r.get("url", "")) for r in found.get("rows", [])]
    pages = [c for c in out if c.role == "page" and c.w * c.h > 40_000]
    if pages:
        big = max(pages, key=lambda c: c.w * c.h)
        for c in out:
            x, y = c.middle
            c.page = c is not big and big.x <= x <= big.x + big.w and big.y <= y <= big.y + big.h
    return out


async def read(window: Window | None = None, fresh: bool = False) -> Told | None:
    """What this window consists of, or nothing when its program tells nothing."""
    from . import reach

    if window is None:
        front = [w for w in await DESKTOP.windows() if w.app != "jinn" and not w.small]
        if not front:
            return None
        window = front[-1]
    if os.environ.get("JINN_HANDS") == "no" and not getattr(_ask, "stands_in", False):
        return None  # the tests ask nothing of the real desktop
    now = time.monotonic()
    if not fresh and (last := _LAST.get(window.id)) and now - last.at < 0.7 and last.window.title == window.title:
        return last
    if now - _SILENT.get(window.id, -99) < 20 and not fresh:
        return None
    found = await _ask(_wish(window, "read"), 14 if place.WINDOWS else 6)
    if found.get("error") or not found.get("rows"):
        _SILENT[window.id] = now
        return None
    _SILENT.pop(window.id, None)
    controls = placed(found, window, await reach._scale())
    pages = [c for c in controls if c.role == "page" and c.url.startswith("http")]
    told = Told(window, controls, max(pages, key=lambda c: c.w * c.h).url if pages else "", time.monotonic(), str(found.get("written", "")))
    _LAST.clear()
    _LAST[window.id] = told
    BOOK.seen(told)
    return told


def print_of(told: Told) -> str:
    """How it looks now in names and states: whether a step changed something can be told from it without a picture."""
    import hashlib

    rows = [(c.name, c.role, c.on, c.focus, c.off, round(c.x / 8), round(c.y / 8)) for c in told.controls]
    return hashlib.blake2b(repr((told.url, told.written, sorted(rows))).encode(), digest_size=12).hexdigest()


async def act(told: Told, control: Control, do: str = "press", text: str = "") -> bool:
    """Without the mouse: for what lies under something else, or while he uses the mouse himself."""
    if control.role == "password":
        raise ToolError("That is a field for a password, and only he may write there")
    found = await _ask(_wish(told.window, do, way=control.way, name=control.name, role=control.role, text=text), 14 if place.WINDOWS else 6)
    _LAST.clear()
    return bool(found.get("done"))


async def press(told: Told, control: Control) -> dict[str, Any]:
    """The program itself presses it. No mouse moves, so nothing that lies over it and no hand of his can turn it aside.

    Learned from NVIDIA's NOCA (Apache-2.0, see LICENSES/noca.txt); the thoughts are theirs, the lines are not:
    a thing is pressed only when it is still the same one, a press whose end is not known is not made a second time, and
    what came of it is read from the program. “done”: it was taken. “unsure”: it may have happened. Neither: nothing was pressed."""
    found = await _ask(_wish(told.window, "press", way=control.way, name=control.name, role=control.role, text=""), 14 if place.WINDOWS else 6)
    _LAST.clear()
    return {**found, "unsure": True} if found.get("error") == "slow" else found


# ── Finding what he means ─────────────────────────────────────────────────

# Words that stand in the names of many things: “Translate options” is no menu, “Scroll down to learn more” neither (30 Dec 2026).
_VAGUE = {_nfc(w) for w in "more options option preferences new add plus create close dismiss back forward next previous you your account post message join accept answer save copy edit home share restore browse remove skip play pause আরও আগের".split()}
_NOUNS = {_nfc(w) for w in "the a an my this that button btn icon tab link field box option key on of in at to for it please click press বাটন বাটনে বাটনটা আইকন আইকনে ট্যাব লিংক ঘর ঘরে অপশন এ তে টা টি এর র".split()}
_ROLE = {"button": {"button", "switch"}, "icon": {"button", "switch", "link", "item"}, "tab": {"tab"}, "link": {"link"}, "field": {"field"}, "box": {"field"}, "bar": {"field"}, "menu": {"menu", "button"}, "বাটন": {"button"}, "ঘর": {"field"}, "ট্যাব": {"tab"}, "লিংক": {"link"}}


def plain(text: str) -> str:
    return " ".join(re.findall(r"[\w\u0980-\u09ff]+", _nfc(text).casefold()))


def _bare(text: str) -> str:
    return " ".join(w for w in plain(text).split() if w not in _NOUNS)


def concepts(what: str) -> list[str]:
    """Which things he can mean with it, the surest first."""
    want, bare = plain(what), _bare(what)
    out = []
    for name, (_, said, _) in _CONCEPTS.items():
        if any(want == plain(s) or bare and bare == (_bare(s) or plain(s)) for s in (*said, name)):
            out.append(name)
    return out


def looks(what: str) -> str:
    """How such an icon usually looks: help for the eyes when nothing tells its name."""
    return next((_CONCEPTS[c][2] for c in concepts(what) if _CONCEPTS[c][2]), "") or BOOK.look_of(what)


_ASIDE = re.compile(r"(more actions|more options|more|options|actions|menu|close|remove|delete|rename|unpin|pin|dismiss|hide|edit|mute|unfollow|report) (?:for |of |from |the )?\S")
# A calculator shows 7 and calls it “Seven”.
_SIGNS = {**{sign: (word,) for word, signs in zip("zero one two three four five six seven eight nine".split(), "0০ 1১ 2২ 3৩ 4৪ 5৫ 6৬ 7৭ 8৮ 9৯".split()) for sign in signs}, "+": ("add", "plus"), "-": ("subtract", "minus"), "−": ("subtract", "minus"), "*": ("multiply",), "×": ("multiply",), "/": ("divide",), "÷": ("divide",), "=": ("equals", "result"), "%": ("percentage", "percent"), ".": ("decimal point",)}


def rank(controls: list[Control], what: str) -> list[tuple[float, Control]]:
    want, bare, kinds = plain(what), _bare(what) or plain(what), set()
    sign = _SIGNS.get(what.strip()) or _SIGNS.get(want)
    for word, roles in _ROLE.items():
        if re.search(rf"(?:^| ){word}", want):
            kinds |= roles
    means = concepts(what)
    out = []
    for c in controls:
        if c.role not in SEES or not c.name:
            continue
        name = plain(re.sub(r"\([^)]*(?:ctrl|alt|shift|⌘|keyboard)[^)]*\)|\(.\)$", "", c.name, flags=re.I))
        if not name:
            continue
        score = 0.0
        if name in (want, bare) or _bare(name) == bare or sign and name in sign:
            score = 1.0
        elif bare and (name.startswith(f"{bare} ") or re.search(rf"(?:^| ){re.escape(bare)}(?: |$)", name)):
            score = 0.88 - min(0.25, (len(name) - len(bare)) / 260)
        elif len(bare) > 3 and bare in name:
            score = 0.74
        elif len(tokens := bare.split()) > 1 and all(t in name for t in tokens):
            score = 0.78
        elif len(bare) > 4 and SequenceMatcher(None, name[: len(bare) + 6], bare).ratio() > 0.84:
            score = 0.7
        elif sounds := words.alike(bare, name):  # “পার্সোনাল” stands there as “Personal”
            score = sounds
        for n, concept in enumerate(means):
            for m, called in enumerate(_CONCEPTS[concept][0]):
                have = plain(called)
                if name == have:
                    score = max(score, 0.97 - 0.004 * m - 0.02 * n)
                elif len(have) > 3 and have not in _VAGUE and (name.startswith(f"{have} ") or re.search(rf"(?:^| ){re.escape(have)}(?: |$)", name)) and len(name) < len(have) + 40:
                    score = max(score, 0.84 - 0.006 * m - 0.02 * n)
        if not score:
            continue
        if (aside := _ASIDE.match(name)) and not _ASIDE.match(want) and aside[1] not in want:
            score -= 0.3  # “More actions for Personal” is not Personal: that is the thing beside it
        score += 0.05 if c.role in kinds else 0
        if "address bar" not in means:
            score += 0.05 if c.page and c.role != "tab" else 0  # he looks at the page, not at the edge of the browser
        if means and means[0] in ("search", "message field") and c.role == "field":
            score += 0.12
        if means and means[0] == "search" and re.search(r"voice|by image|clear|tabs", name):
            score -= 0.2
        score -= 0.3 if c.off else 0
        score -= 0.06 if c.role == "item" and "item" not in kinds else 0
        out.append((score, c))
    return sorted(out, key=lambda x: (-round(x[0], 3), x[1].y, x[1].x))


def pick(told: Told, what: str) -> Control | None:
    """The one thing he means. Where a word can be two different things, the learned one, otherwise the surer one."""
    from .reach import _part

    named, high, side = _part(what)
    controls = told.controls
    if high or side:
        frame = [c for c in controls if c.role == "page"] or controls or [Control("", "page", 0, 0, 1, 1)]
        left, right, top, down = min(c.x for c in frame), max(c.x + c.w for c in frame), min(c.y for c in frame), max(c.y + c.h for c in frame)
        controls = [c for c in controls if (not high or (c.middle[1] < (top + down) / 2) == (high == "top")) and (not side or (c.middle[0] < (left + right) / 2) == (side == "left"))]
    known = BOOK.known(told.place, named)
    if known and (hit := next((c for c in controls if c.name == known["name"] and c.role == known.get("role")), None)):
        return hit
    ranked = rank(controls, named)
    return ranked[0][1] if ranked and ranked[0][0] >= 0.68 else None


def search_field(told: Told) -> Control | None:
    """Where one searches on this page: a field that says so, otherwise the button that opens one."""
    fields = [c for c in told.controls if c.role == "field" and (c.page or not told.web) and not c.off]
    word = re.compile(_nfc(r"(?i)search|find|look for|খুঁজ|খোঁজ|সার্চ|অনুসন্ধান"))
    named = [c for c in fields if word.search(_nfc(c.name))]
    if named:
        return max(named, key=lambda c: (c.focus, c.w * c.h))
    return next((c for s, c in rank([c for c in told.controls if c.page or not told.web], "search") if s > 0.7), None) or (fields[0] if len(fields) == 1 and not fields[0].name else None)


def listed(told: Told, most: int = 120) -> list[Control]:
    """What can be pressed or written into, the browser's tabs last: for a brain that chooses the next step."""
    first = [c for c in told.controls if c.role in SEES and c.role != "tab" and not c.off and (c.name or c.role == "field")]
    first.sort(key=lambda c: (not c.page, c.role not in ("field", "button", "switch"), c.y, c.x))
    return first[:most]


# ── What is kept of it ────────────────────────────────────────────────────

_KEEP = re.compile(r"\d|@|https?:|\.\w{2,4}\b")


class Book:
    """Per site or program: what is there to press, and where the thing lies that he calls so and so."""

    def __init__(self, file: Path = FILE):
        self.file, self._rows, self._saved = file, None, 0.0
        self.dirty = False

    @property
    def rows(self) -> dict[str, Any]:
        if self._rows is None:
            try:
                self._rows = json.loads(self.file.read_text("utf-8"))
            except (OSError, ValueError):
                self._rows = {}
            if not isinstance(self._rows, dict):
                self._rows = {}
        return self._rows

    def save(self, now: bool = False) -> None:
        from . import keep

        if not self.dirty or not now and time.monotonic() - self._saved < 30:
            return
        self._saved, self.dirty = time.monotonic(), False
        if len(self.rows) > 300:
            for old in sorted(self.rows, key=lambda p: self.rows[p].get("at", 0))[: len(self.rows) - 300]:
                del self.rows[old]
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            keep.save(self.file, json.dumps(self.rows, ensure_ascii=False), over=True, room=self.file.parent / "controls-old")
        except (OSError, ToolError) as exc:
            print(f"Jinn's controls: not saved ({exc})", flush=True)

    def _of(self, where: str) -> dict[str, Any]:
        return self.rows.setdefault(where, {"there": {}, "means": {}, "at": 0})

    def seen(self, told: Told) -> None:
        """The buttons and fields of a site, so that it can be told later what is possible there. No names of people, no numbers."""
        from .follow import _SECRET

        if not told.place or _SECRET.search(_nfc(f"{told.window.title} {told.url}")):
            return
        mine = self._of(told.place)
        for c in told.controls:
            if c.role in ("button", "field", "switch") and (c.page or not told.web) and 1 < len(c.name) <= 40 and not _KEEP.search(c.name) and guard.clean(c.name) == c.name:
                row = mine["there"].setdefault(c.name, [c.role, 0])
                row[1] += 1
        if len(mine["there"]) > 90:
            mine["there"] = dict(sorted(mine["there"].items(), key=lambda x: -x[1][1])[:70])
        mine["at"], self.dirty = int(time.time()), True
        self.save()

    def known(self, where: str, what: str) -> dict[str, Any] | None:
        row = (self.rows.get(where) or {}).get("means", {}).get(plain(what))
        return row if row and row.get("ok", 0) > row.get("bad", 0) else None

    def learn(self, where: str, what: str, good: bool, name: str = "", role: str = "", icon: Any = None) -> None:
        """What he called so was this, and pressing it did something, or not."""
        if not where or not plain(what):
            return
        rows = self._of(where)["means"]
        row = rows.setdefault(plain(what)[:80], {"ok": 0, "bad": 0})
        if name and (row.get("name"), row.get("role")) != (name, role):
            row |= {"name": name[:160], "role": role, "ok": 0, "bad": 0}
        if icon is not None and good:
            row["icon"] = icon
        row["ok" if good else "bad"] += 1
        row["at"] = int(time.time())
        if len(rows) > 80:
            for old in sorted(rows, key=lambda w: rows[w].get("at", 0))[: len(rows) - 80]:
                del rows[old]
        self.dirty = True
        self.save(True)

    def look_of(self, what: str) -> str:
        return (self.rows.get("_looks") or {}).get(plain(what), "")

    def keep_look(self, what: str, how: str) -> None:
        self.rows.setdefault("_looks", {"at": 0})[plain(what)] = how[:160]
        self.dirty = True
        self.save(True)


BOOK = Book()


def patch(image: Any, x: float, y: float, side: int = 44) -> str:
    """A small grey picture of an icon, to know it again."""
    import io

    half = side // 2
    cut = image.convert("L").crop((max(0, round(x) - half), max(0, round(y) - half), round(x) + half, round(y) + half))
    out = io.BytesIO()
    cut.save(out, "PNG")
    return base64.b64encode(out.getvalue()).decode()


def again(image: Any, icon: str) -> tuple[float, float] | None:
    """The same icon in the picture of now, wherever it has moved to. Nothing when it is not surely the same."""
    import io

    import cv2
    import numpy as np
    from PIL import Image

    small = np.asarray(Image.open(io.BytesIO(base64.b64decode(icon))).convert("L"))
    large = np.asarray(image.convert("L"))
    if small.std() < 6 or small.shape[0] > large.shape[0] or small.shape[1] > large.shape[1]:
        return None  # an empty piece fits everywhere
    fits = cv2.matchTemplate(large, small, cv2.TM_CCOEFF_NORMED)
    _, best, _, (x, y) = cv2.minMaxLoc(fits)
    if best < 0.9:
        return None
    fits[max(0, y - 14) : y + 15, max(0, x - 14) : x + 15] = -1
    if float(fits.max()) > best - 0.02:
        return None  # there are two of them
    return x + small.shape[1] / 2, y + small.shape[0] / 2


# ── Browsers that keep silent ─────────────────────────────────────────────


def tabs_of(told: Told) -> list[Control]:
    """The tabs of the browser itself, in order. The tabs inside a page (WhatsApp has some) are not among them."""
    rows = [c for c in told.controls if c.role == "tab" and not c.page]
    upright = len(rows) > 1 and len({round(c.x) for c in rows}) == 1
    return sorted(rows, key=lambda c: c.y if upright else c.x)


def tab_name(name: str) -> str:
    """Without what the browser adds: that it plays sound, how much memory it takes, in which group it is."""
    return re.sub(r"(?: - (?:Memory usage.*|High memory usage.*|Audio playing|Audio muted|Playing audio|Network error|Crashed|Inactive tab.*|Pinned|Part of .*|Microphone recording|Camera (?:and microphone )?recording|Tab content shared|(?:Unnamed )?group.*))+$", "", name).strip()


def flags(program: str) -> list[str]:
    """A browser that Jinn starts tells its names from the beginning. One that is open already takes no notice of it."""
    return [FLAG] if not place.WINDOWS and _CHROMES.search(Path(program).name) else []


def is_silent_browser(window: Window) -> bool:
    return bool(_CHROMES.search(window.app)) and window.id in _SILENT
