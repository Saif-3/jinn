"""The keys that do things quickly, for the program and the site he works in: used when he says so, and by Jinn itself.

30 Dec 2026, Saif: "keyboard type to pura puri diba, mouse controll o, r keyboard short cut o use korte parbe, ami bole use korate
parbo tachara o nije janbe jate easily smartly kaj korte pare". A shortcut is quicker and surer than a click: it needs no look at
the screen. What stands here is what the makers of these programs write in their own help. What is missing is looked up on the
internet once, and kept when it is found on two pages; he can teach his own (“ctrl+shift+m means mute in Discord”).
"""

from __future__ import annotations

import asyncio
import json
import re
import unicodedata
from typing import Any

from .system import place
from .tools import ToolError

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
FILE = place.DATA / "shortcuts.json"

# program or site: (how it is known, {what it does, with other words for it: keys})
BOOK: dict[str, tuple[str, dict[str, str]]] = {
    "every program": (r".*", {
        "copy|কপি": "ctrl+c", "paste|পেস্ট": "ctrl+v", "cut|কাট": "ctrl+x", "undo|আনডু|আগের অবস্থা": "ctrl+z", "redo|রিডু": "ctrl+shift+z" if not place.WINDOWS else "ctrl+y", "select all|সব সিলেক্ট|সব নির্বাচন": "ctrl+a", "save|সেভ": "ctrl+s", "find in page|find|search in page|এখানে খোঁজো": "ctrl+f",
        "print|প্রিন্ট": "ctrl+p", "new|নতুন": "ctrl+n", "open a file": "ctrl+o", "close window|উইন্ডো বন্ধ": "alt+f4", "next field": "tab", "field before": "shift+tab", "escape|cancel|বাতিল": "escape", "delete word": "ctrl+backspace", "start of text": "ctrl+home", "end of text": "ctrl+end", "bold": "ctrl+b", "italic": "ctrl+i",
    }),
    "desktop": (r"^$", {
        "switch window|next window|অন্য উইন্ডো": "alt+tab", "show desktop|ডেস্কটপ দেখাও": "super+d", "file manager|ফাইল ম্যানেজার": "super+e", "settings": "super+i", "lock|লক": "super+l", "window left|বামে অর্ধেক": "super+left", "window right|ডানে অর্ধেক": "super+right", "maximise|maximize|বড় করো": "super+up" if place.WINDOWS else "super+pageup",
        "screenshot|স্ক্রিনশট": "super+shift+s" if place.WINDOWS else "print", "clipboard history|ক্লিপবোর্ড": "super+v", "task manager": "ctrl+shift+escape" if place.WINDOWS else "super+escape", "search|start menu|launcher": "super+s" if place.WINDOWS else "alt+space", "emoji": "super+.", "task view|all windows|সব উইন্ডো": "super+tab" if place.WINDOWS else "super+w",
    }),
    "browser": (r"(?i)brave|chrom|edge|vivaldi|firefox|opera", {
        "new tab|নতুন ট্যাব": "ctrl+t", "close tab|ট্যাব বন্ধ": "ctrl+w", "reopen tab|closed tab back|বন্ধ ট্যাব ফেরত": "ctrl+shift+t", "next tab|পরের ট্যাব": "ctrl+tab", "previous tab|আগের ট্যাব": "ctrl+shift+tab", "last tab": "ctrl+9", "address bar|url|ঠিকানার ঘর|অ্যাড্রেস বার": "ctrl+l", "search tabs|tab search": "ctrl+shift+a",
        "reload|refresh|রিফ্রেশ|রিলোড": "f5", "reload without cache|hard refresh": "ctrl+shift+r", "back|পেছনে|আগের পেজ": "alt+left", "forward|সামনের পেজ": "alt+right", "bookmark|বুকমার্ক": "ctrl+d", "bookmarks bar": "ctrl+shift+b", "history|হিস্টোরি": "ctrl+h", "downloads|ডাউনলোডস": "ctrl+j", "private window|incognito|প্রাইভেট": "ctrl+shift+n",
        "zoom in|বড় করে দেখাও": "ctrl+plus", "zoom out|ছোট করে দেখাও": "ctrl+minus", "normal zoom|zoom 100": "ctrl+0", "full screen|ফুল স্ক্রিন": "f11", "developer tools|inspect": "ctrl+shift+i", "page source": "ctrl+u", "top of page": "home", "bottom of page": "end", "new window|নতুন উইন্ডো": "ctrl+n", "mute tab": "ctrl+m", "clear browsing data": "ctrl+shift+delete",
    }),
    "youtube.com": (r"(?i)youtube", {
        "search|সার্চ|খোঁজো": "/", "play|pause|প্লে|থামাও|চালাও": "k", "mute|মিউট": "m", "full screen|ফুল স্ক্রিন": "f", "theatre|theater|wide": "t", "small player|miniplayer": "i", "captions|subtitles|সাবটাইটেল": "c", "10 seconds forward|skip forward|সামনে টানো": "l", "10 seconds back|rewind|পেছনে টানো": "j", "next video|পরের ভিডিও": "shift+n", "previous video|আগের ভিডিও": "shift+p",
        "faster|speed up|স্পিড বাড়াও": "shift+.", "slower|speed down|স্পিড কমাও": "shift+,", "beginning|শুরু থেকে": "0", "louder": "up", "quieter": "down",
    }),
    "web.whatsapp.com": (r"(?i)whatsapp", {
        "search|find a chat|search chats|সার্চ|চ্যাট খোঁজো": "ctrl+alt+/", "search in chat|এই চ্যাটে খোঁজো": "ctrl+alt+shift+f", "new chat|নতুন চ্যাট": "ctrl+alt+n", "new group|নতুন গ্রুপ": "ctrl+alt+shift+n", "next chat|পরের চ্যাট": "ctrl+alt+tab", "previous chat|আগের চ্যাট": "ctrl+alt+shift+tab", "archive|আর্কাইভ": "ctrl+alt+shift+e", "mute chat|মিউট": "ctrl+alt+shift+m", "mark unread": "ctrl+alt+shift+u",
        "delete chat": "ctrl+alt+backspace", "pin|পিন": "ctrl+alt+shift+p", "emoji|ইমোজি": "ctrl+alt+e", "settings|সেটিংস": "ctrl+alt+,", "profile|প্রোফাইল": "ctrl+alt+p", "close chat|চ্যাট বন্ধ": "escape",
    }),
    "mail.google.com": (r"(?i)gmail|mail\.google", {
        "compose|new mail|নতুন মেইল|মেইল লেখো": "c", "send|পাঠাও": "ctrl+enter", "search|সার্চ": "/", "reply|রিপ্লাই|উত্তর": "r", "reply all": "a", "forward|ফরওয়ার্ড": "f", "archive": "e", "delete|মুছো": "shift+3", "mark read": "shift+i", "mark unread": "shift+u", "older|next mail": "j", "newer|previous mail": "k", "back to list": "u", "undo": "z", "add cc": "ctrl+shift+c", "add bcc": "ctrl+shift+b", "attach link": "ctrl+k",
    }),
    "docs.google.com": (r"(?i)google docs|docs\.google", {"comment|কমেন্ট": "ctrl+alt+m", "heading 1": "ctrl+alt+1", "heading 2": "ctrl+alt+2", "normal text": "ctrl+alt+0", "word count": "ctrl+shift+c", "link": "ctrl+k", "bullet list": "ctrl+shift+8", "number list": "ctrl+shift+7", "centre|center": "ctrl+shift+e", "search the menus": "alt+/", "clear formatting": "ctrl+\\"}),
    "facebook.com": (r"(?i)facebook", {"search|সার্চ": "/", "new post|পোস্ট লেখো": "p", "like|লাইক": "l", "comment|কমেন্ট": "c", "share|শেয়ার": "s", "next post|পরের পোস্ট": "j", "previous post": "k"}),
    "x.com": (r"(?i)\bx\b|twitter", {"new post": "n", "search": "/", "like": "l", "reply": "r", "repost": "t", "next post": "j", "previous post": "k", "messages": "g m"}),
    "github.com": (r"(?i)github", {"search|সার্চ": "/", "find a file": "t", "command palette": "ctrl+k", "open in the editor": "."}),
    "chat.openai.com": (r"(?i)chatgpt|claude", {"new chat": "ctrl+shift+o"}),
    "code editor": (r"(?i)\bcode\b|vscod|cursor", {
        "command palette|কমান্ড": "ctrl+shift+p", "find a file|quick open|ফাইল খোঁজো": "ctrl+p", "search in all files|সব ফাইলে খোঁজো": "ctrl+shift+f", "terminal|টার্মিনাল": "ctrl+`", "side bar": "ctrl+b", "comment line|কমেন্ট": "ctrl+/", "format": "shift+alt+f", "go to definition": "f12", "rename": "f2", "run|debug|রান": "f5", "run without debugging": "ctrl+f5", "split": "ctrl+\\", "close tab": "ctrl+w", "go to line": "ctrl+g", "move line up": "alt+up", "move line down": "alt+down", "next match": "ctrl+d", "settings": "ctrl+,", "extensions": "ctrl+shift+x", "save all": "ctrl+k s",
    }),
    "file manager": (r"(?i)dolphin|explorer|nautilus|thunar|files$", {
        "new folder|নতুন ফোল্ডার": "f10" if not place.WINDOWS else "ctrl+shift+n", "rename|নাম বদল": "f2", "up|উপরের ফোল্ডার": "alt+up", "back": "alt+left", "address|location|ঠিকানা": "ctrl+l", "search|সার্চ": "ctrl+f", "hidden files|লুকানো ফাইল": "ctrl+h" if not place.WINDOWS else "", "properties": "alt+enter", "new tab": "ctrl+t", "trash|ট্র্যাশ": "delete", "select all": "ctrl+a", "split view": "f3" if not place.WINDOWS else "",
    }),
    "terminal": (r"(?i)konsole|terminal|kitty|alacritty|powershell", {"copy|কপি": "ctrl+shift+c", "paste|পেস্ট": "ctrl+shift+v", "stop|cancel|থামাও": "ctrl+c", "clear|পরিষ্কার": "ctrl+l", "new tab": "ctrl+shift+t", "search in history": "ctrl+r", "find": "ctrl+shift+f"}),
    "office": (r"(?i)writer|calc|impress|libreoffice|soffice|winword|excel|powerpnt", {"bold|বোল্ড": "ctrl+b", "italic": "ctrl+i", "underline|আন্ডারলাইন": "ctrl+u", "find and replace": "ctrl+h", "centre|center|মাঝখানে": "ctrl+e", "link": "ctrl+k", "start the show|slide show|স্লাইড শো": "f5", "today's date": "ctrl+;", "sum|যোগফল": "alt+=", "next sheet": "ctrl+pagedown", "previous sheet": "ctrl+pageup", "save as": "ctrl+shift+s" if not place.WINDOWS else "f12"}),
    "video player": (r"(?i)vlc|mpv|haruna", {"play|pause": "space", "full screen": "f", "mute": "m", "louder": "ctrl+up", "quieter": "ctrl+down", "subtitles": "v", "faster": "]", "slower": "["}),
    "meet.google.com": (r"(?i)google meet|meet\.google", {"mute|microphone|মাইক": "ctrl+d", "camera|ক্যামেরা": "ctrl+e", "raise hand|হাত তোলো": "ctrl+alt+h", "chat": "ctrl+alt+c"}),
    "zoom": (r"(?i)\bzoom\b", {"mute|microphone|মাইক": "alt+a", "camera|ক্যামেরা": "alt+v", "share screen": "alt+s", "raise hand": "alt+y", "leave": "alt+q"}),
    "discord": (r"(?i)discord", {"mute|মাইক": "ctrl+shift+m", "deafen": "ctrl+shift+d", "search|find": "ctrl+k", "emoji": "ctrl+e", "upload": "ctrl+shift+u"}),
}  # fmt: skip
_OUT_OF_THE_BROWSER = {"browser", "every program", "desktop"}
# What closes, sends, leaves or deletes is asked, unless he has named it himself.
RISKY = re.compile(r"(?i)delete|trash|close|leave|send|clear browsing|lock")


def own() -> dict[str, dict[str, dict[str, Any]]]:
    """What he taught and what was looked up: {program: {what: {keys, from}}}."""
    try:
        found = json.loads(FILE.read_text("utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def learn(program: str, what: str, keys: str, source: str) -> None:
    from . import keep

    rows = own()
    rows.setdefault(program.casefold().strip(), {})[" ".join(what.casefold().split())[:60]] = {"keys": keys.lower().replace(" + ", "+").strip(), "from": source}
    FILE.parent.mkdir(parents=True, exist_ok=True)
    keep.save(FILE, json.dumps(rows, ensure_ascii=False, indent=1), over=True, room=place.DATA / "shortcuts-old")


def for_place(app: str, title: str = "", site: str = "") -> list[tuple[str, str, str]]:
    """(what, keys, where it holds) for the program and the site in front, the nearest first."""
    out, web = [], bool(re.search(BOOK["browser"][0], app))
    for name, rows in own().items():
        if name in f"{app} {title} {site}".casefold() or name == "everywhere":
            out += [(what, r["keys"], name) for what, r in rows.items() if isinstance(r, dict) and r.get("keys")]
    inside = f"{site} {title}" if web else ""
    for name, (known, rows) in BOOK.items():
        if name in _OUT_OF_THE_BROWSER:
            continue
        if re.search(known, inside if "." in name else inside if web else f"{app} {title.rsplit(' - ', 1)[-1]}" if "." not in name else "") or not web and "." not in name and re.search(known, app):
            out += [(what, keys, name) for what, keys in rows.items() if keys]
    for name in (["browser"] if web else []) + ["every program", "desktop"]:
        out += [(what, keys, name) for what, keys in BOOK[name][1].items() if keys]
    return out


def everywhere() -> list[tuple[str, str, str]]:
    """The whole book, when he asks for a key and no program for it stands in front."""
    order = ["browser", *(n for n in BOOK if n not in ("browser", "every program", "desktop")), "desktop", "every program"]
    return [(what, keys, name) for name in order for what, keys in BOOK[name][1].items() if keys]


_NOISE = _nfc("shortcut shortcuts keyboard key keys with the a an my this that use using press please for of in on to do it now go open button bar box jinn শর্টকাট কিবোর্ড কী দিয়ে করো করে দাও এটা একটু চাপো টিপো প্রেস ইউজ diye koro kore dao eta ektu chapo press").split()


def _plain(text: str) -> str:
    return " ".join(w for w in re.findall(r"[\w\u0980-\u09ff/]+", _nfc(text).casefold()) if w not in _NOISE)


def find(rows: list[tuple[str, str, str]], what: str) -> tuple[str, str, str] | None:
    """The one that he means, or nothing: a shortcut is never guessed."""
    want = _plain(what)
    if not want:
        return None
    best, most = None, 0.0
    for n, row in enumerate(rows):
        for name in row[0].split("|"):
            have = _plain(name)
            if not have:
                continue
            a, b = set(want.split()), set(have.split())
            score = 1.0 if want == have else 0.9 if len(b) > 1 and b <= a and len(a) <= len(b) + 2 else 0.8 if a and a <= b and len(b) <= len(a) + 1 else 0
            if score and score - n * 0.0005 > most:
                best, most = row, score - n * 0.0005
    return best


_KEY = r"(?:ctrl|control|কন্ট্রোল|কন্ট্রল|alt|অল্ট|অলট|shift|শিফট|super|win(?:dows)?|meta|cmd|উইন্ডোজ|enter|return|এন্টার|tab|ট্যাব|esc(?:ape)?|এস্কেপ|space(?:bar)?|স্পেস(?:বার)?|backspace|ব্যাকস্পেস|del(?:ete)?|ডিলিট|home|end|page ?up|page ?down|up|down|left|right|insert|print(?: ?screen)?|f(?:[1-9]|1[0-2])|[a-z0-9]|[/,.;'\[\]\\`=#-]|plus|minus)"
_COMBO = re.compile(_nfc(rf"(?i)^\W*(?:(?:please|jinn|now|এখন|একটু|জিন)[, ]+)*(?:(?:press|hit|push|tap|use|do)(?: the)?(?: keys?| shortcut)? )?(?P<k>{_KEY}(?:(?: ?(?:\+|plus|and|আর|প্লাস) ?| ?- ?| ){_KEY}){{0,3}})(?: ?(?:key|keys|বাটন|টা|ta))?(?: ?(?:চাপো|চাপ দাও|প্রেস করো|টিপো|দাও|মারো|press koro|chapo|chap dao|dao|tipo|maro))?\W*$"))
_SAME = {"control": "ctrl", "কন্ট্রোল": "ctrl", "কন্ট্রল": "ctrl", "অল্ট": "alt", "অলট": "alt", "শিফট": "shift", "win": "super", "windows": "super", "meta": "super", "cmd": "super", "উইন্ডোজ": "super", "return": "enter", "এন্টার": "enter", "ট্যাব": "tab", "esc": "escape", "এস্কেপ": "escape", "spacebar": "space", "স্পেস": "space", "স্পেসবার": "space", "ব্যাকস্পেস": "backspace", "del": "delete", "ডিলিট": "delete", "pageup": "pageup", "pagedown": "pagedown", "printscreen": "print"}
_MODS = {"ctrl", "alt", "shift", "super"}


def combo_in(said: str) -> str:
    """“কন্ট্রোল শিফট টি চাপো”, “press ctrl+t”, “enter চাপো”: the keys, or nothing when he said something else."""
    said = " ".join(_nfc(said).split())
    if len(said) > 60 or not (m := _COMBO.match(said)):
        return ""
    keys = [_SAME.get(k, k) for k in (re.sub(r" ", "", x) for x in re.findall(_nfc(rf"(?i){_KEY}(?![a-z])"), re.sub(_nfc(r"(?i)\bplus\b(?= ?\w)|(?<=\w) ?\+ ?|\band\b|আর|প্লাস"), " ", m["k"].lower())))]
    asks = bool(re.search(_nfc(r"(?i)\b(?:press|hit|push|tap)\b|চাপ|প্রেস|টিপো|মারো|chap|tipo|maro"), said))
    if not keys or not asks and not (len(keys) > 1 and keys[0] in _MODS) or any(k in _MODS for k in keys) and all(k in _MODS for k in keys):
        return ""
    if len(keys) > 1 and not all(k in _MODS for k in keys[:-1]):
        return ""
    return "+".join(keys)


def told(rows: list[tuple[str, str, str]], most: int = 34) -> str:
    """For a brain that works on the screen: what it can do here with keys alone."""
    return "; ".join(f"{what.split('|')[0]}: {keys}" for what, keys, _ in rows[:most])


async def look_up(program: str, what: str) -> str:
    """Asked for once on the internet, and believed only when two different pages give the same keys."""
    from collections import Counter

    import aiohttp

    from . import research

    async with aiohttp.ClientSession(headers=research.AGENT if hasattr(research, "AGENT") else {}) as http:
        found_there = [r for r in await research.search(http, f"{program} keyboard shortcut {what}") if r.get("url")][:4]
        read = await asyncio.gather(*(asyncio.wait_for(research.read(http, r["url"]), 16) for r in found_there), return_exceptions=True)
    pages = [r[0] for r in read if isinstance(r, tuple) and r[0]]
    seen: Counter = Counter()
    want = {w for w in _plain(what).split() if len(w) > 2}
    for text in pages:
        found = set()
        for line in re.split(r"[\n|•]", text):
            if want and all(w[:5] in line.casefold() for w in want) and len(line) < 260:
                found |= {re.sub(r"\s*\+\s*", "+", k).lower() for k in re.findall(r"(?i)\b(?:(?:ctrl|alt|shift|cmd|win)\s*\+\s*)+(?:[a-z0-9/,.]|f\d+|enter|tab|space|esc|delete)\b", line)}
        seen.update({k for k in found if "cmd" not in k})
    keys = next((k for k, n in seen.most_common(1) if n >= 2), "")
    if not keys:
        raise ToolError(f"I know no shortcut for “{what}” in {program}, and I found none that two pages agree on. Click it instead")
    learn(program, what, keys, "two pages on the internet")
    return keys
