"""The tabs of his browser as they really are: their number, name and address, in order.

On the night of 30 Dec 2026 Jinn read the tab bar from a picture, where a tab is five letters wide, and numbered the scraps.
It was wrong each time. Brave, Chrome and Edge write down for themselves which tabs are open, so that they can bring them
back after a crash; that book is read here (only read). A second or two may pass before a new tab stands in it, so after
every step the title of the window is looked at as well.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import struct
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from . import reach
from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_HOMES = {
    "brave": ("BraveSoftware/Brave-Browser", "BraveSoftware/Brave-Browser/User Data"), "chrome": ("google-chrome", "Google/Chrome/User Data"),
    "chromium": ("chromium", "Chromium/User Data"), "edge": ("microsoft-edge", "Microsoft/Edge/User Data"), "vivaldi": ("vivaldi", "Vivaldi/User Data"),
}  # fmt: skip
BROWSERS = re.compile(r"(?i)brave|chrom|edge|vivaldi|firefox")


@dataclass
class Tab:
    number: int
    title: str
    url: str
    front: bool

    @property
    def site(self) -> str:
        return re.sub(r"^(?:https?://)?(?:www\.)?([^/]*).*$", r"\1", self.url)


def home_of(app: str) -> Path | None:
    name = next((n for n in _HOMES if n in app.lower()), "")
    if not name:
        return None
    linux, windows = _HOMES[name]
    return Path(os.environ.get("LOCALAPPDATA", "")) / windows if place.WINDOWS else Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / linux


def _text(data: bytes, at: int, wide: bool) -> tuple[str, int]:
    (n,) = struct.unpack_from("<i", data, at)
    size = n * 2 if wide else n
    if n < 0 or at + 4 + size > len(data):
        raise ValueError
    return data[at + 4 : at + 4 + size].decode("utf-16-le" if wide else "utf-8", "replace"), at + 4 + (size + 3) // 4 * 4


def read(data: bytes) -> list[tuple[int, list[Tab]]]:
    """Every window of one of these books, the one that was used last at the end."""
    if data[:4] != b"SNSS":
        raise ValueError("not such a book")
    of_window: dict[int, int] = {}
    place_: dict[int, int] = {}
    pages: dict[int, dict[int, tuple[str, str]]] = {}
    shown: dict[int, int] = {}
    chosen: dict[int, int] = {}
    last, at = 0, 8
    while at + 2 < len(data):
        (size,) = struct.unpack_from("<H", data, at)
        if not size or at + 2 + size > len(data):
            break  # it is being written at this moment
        kind, body = data[at + 2], data[at + 3 : at + 2 + size]
        at += 2 + size
        try:
            if kind == 6:
                tab, index = struct.unpack_from("<ii", body, 4)
                url, next_ = _text(body, 12, False)
                pages.setdefault(tab, {})[index] = (_text(body, next_, True)[0], url)
            elif kind in (0, 2, 7, 8) and len(body) >= 8:
                a, b = struct.unpack_from("<ii", body)
                if kind == 0:
                    of_window[b] = a
                elif kind == 2:
                    place_[a] = b
                elif kind == 7:
                    shown[a] = b
                else:
                    chosen[a] = b
            elif kind == 16:
                of_window.pop(struct.unpack_from("<i", body)[0], None)
            elif kind == 17:
                gone = struct.unpack_from("<i", body)[0]
                of_window = {t: w for t, w in of_window.items() if w != gone}
            elif kind == 20:
                (last,) = struct.unpack_from("<i", body)
        except (struct.error, ValueError):
            continue
    out = []
    for window in sorted(set(of_window.values()), key=lambda w: w == last):
        ids = sorted((t for t, w in of_window.items() if w == window and t in pages), key=lambda t: place_.get(t, 999))
        tabs = []
        for i, tab in enumerate(ids):
            page = pages[tab].get(shown.get(tab, -1)) or pages[tab][max(pages[tab])]
            tabs.append(Tab(i + 1, " ".join(page[0].split()) or page[1], page[1], place_.get(tab, i) == chosen.get(window, -1)))
        if tabs:
            out.append((window, tabs))
    return out


def _firefox() -> list[tuple[int, list[Tab]]]:
    base = Path(os.environ.get("APPDATA", "")) / "Mozilla/Firefox" if place.WINDOWS else next((p for p in (Path.home() / ".mozilla/firefox", Path.home() / ".config/mozilla/firefox") if p.is_dir()), Path("/nowhere"))
    books = sorted(base.glob("**/sessionstore-backups/recovery.jsonlz4"), key=lambda p: p.stat().st_mtime)
    if not books:
        return []
    told = json.loads(_lz4(books[-1].read_bytes()[8:]))
    out = []
    for n, window in enumerate(told.get("windows", [])):
        tabs = []
        for i, tab in enumerate(window.get("tabs", [])):
            if entries := tab.get("entries"):
                page = entries[min(len(entries), max(1, tab.get("index", 1))) - 1]
                tabs.append(Tab(i + 1, page.get("title") or page.get("url", ""), page.get("url", ""), i + 1 == window.get("selected")))
        out.append((n, tabs))
    return out


def _lz4(data: bytes) -> bytes:
    """Firefox packs its book with LZ4. That is little enough to unpack here without a library."""
    (size,) = struct.unpack_from("<I", data)
    out, at = bytearray(), 4
    while at < len(data):
        token = data[at]
        at += 1
        n = token >> 4
        if n == 15:
            while True:
                n += data[at]
                at += 1
                if data[at - 1] != 255:
                    break
        out += data[at : at + n]
        at += n
        if at >= len(data):
            break
        back = data[at] | data[at + 1] << 8
        at += 2
        n = token & 15
        if n == 15:
            while True:
                n += data[at]
                at += 1
                if data[at - 1] != 255:
                    break
        for _ in range(n + 4):
            out.append(out[-back])
    return bytes(out[:size])


def _plain(title: str) -> str:
    return re.sub(r"[^\w\u0980-\u09ff]+", " ", re.sub(r"^\(\d+\) |\s*[-–—]\s*(?:Brave|Google Chrome|Chromium|Microsoft\W*Edge|Mozilla Firefox|Vivaldi|Personal|Profile \d+)$", "", title).casefold()).strip()


async def browser_window():
    windows = await DESKTOP.windows()
    mine = [w for w in windows if BROWSERS.search(w.app) and w.app != "jinn"]
    if not mine:
        raise ToolError("No browser is open")
    return next((w for w in mine if w.front), None) or next((w for w in reversed(mine) if not w.small), mine[-1])


def book(window) -> list[Tab]:
    """The tabs of this window. An empty list: this browser keeps no book that can be read."""
    try:
        if "firefox" in window.app.lower():
            found = _firefox()
        else:
            home = home_of(window.app)
            books = sorted(home.glob("*/Sessions/Session_*"), key=lambda p: p.stat().st_mtime) if home else []
            found = []
            for file in books[-3:]:  # the last one that was written comes last
                try:
                    found += read(file.read_bytes())
                except (OSError, ValueError):
                    continue
    except (OSError, ValueError, KeyError, IndexError):
        return []
    want = _plain(window.title)
    fits = [tabs for _, tabs in found if any(t.front and _plain(t.title) == want for t in tabs)] or [tabs for _, tabs in found if any(_plain(t.title) == want for t in tabs)]
    tabs = (fits or [tabs for _, tabs in found] or [[]])[-1]
    if sum(_plain(t.title) == want for t in tabs) == 1:  # the title of the window is newer than the book
        for t in tabs:
            t.front = _plain(t.title) == want
    return tabs


async def open_tabs(window) -> list[Tab]:
    """The tabs as the browser itself tells them now; its book is a second or two behind, but it knows the addresses."""
    from . import controls

    written = await asyncio.to_thread(book, window)
    told = await controls.read(window)
    rows = controls.tabs_of(told) if told else []
    if not rows:
        return written
    left, out = list(written), []
    for n, c in enumerate(rows, 1):
        name = controls.tab_name(c.name)
        same = next((t for t in left if _plain(t.title) == _plain(name)), None) or (left[0] if len(left) == len(rows) - n + 1 and not out else None)
        if same:
            left.remove(same)
        front = c.on or not any(r.on for r in rows) and _plain(window.title) == _plain(name)
        out.append(Tab(n, name, told.url if front and told.url else same.url if same and _plain(same.title) == _plain(name) else "", front))
    return out


async def press_tab(window, tab: int) -> bool:
    """The tab itself is pressed, by its name, without the mouse and without counting."""
    from . import controls

    told = await controls.read(window, fresh=True)
    rows = controls.tabs_of(told) if told else []
    return await controls.act(told, rows[tab - 1]) if 0 < tab <= len(rows) else False


_ORDER = {
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "প্রথম": 1, "দ্বিতীয়": 2, "তৃতীয়": 3, "চতুর্থ": 4, "পঞ্চম": 5, "ষষ্ঠ": 6, "সপ্তম": 7, "অষ্টম": 8, "নবম": 9, "দশম": 10, "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10, "এগারো": 11, "এগার": 11, "বারো": 12,
}  # fmt: skip
_ORDER = {_nfc(k): v for k, v in _ORDER.items()}
_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def number_in(said: str) -> int:
    said = _nfc(said).casefold().translate(_DIGITS)
    if m := re.search(r"(?<!\d)(\d{1,3})(?!\d)", said):
        return int(m[1])
    return next((_ORDER[w] for w in re.findall(r"[a-z]+|[\u0980-\u09ff]+", said) if w in _ORDER), 0)


def _line(t: Tab) -> str:
    return f"{t.number}. {t.title[:80]}" + (f" ({t.site})" if t.site and t.site not in t.title.lower() else "") + (" ← in front" if t.front else "")


def look_for(tabs: list[Tab], what: str) -> list[Tab]:
    words = [w for w in re.findall(r"[\w\u0980-\u09ff]+", _nfc(what).casefold()) if w not in _SMALL]
    if not words:
        return []
    from .agenda import _bones  # “ফেসবুক” is facebook
    from .say import _LATIN

    names = {bn: en for en, bn in _LATIN.items()}
    words = [next((en for bn, en in names.items() if len(bn) > 3 and w.startswith(bn)), w) for w in words]
    joined = "".join(words)

    sounds = [_bones(w) for w in words if re.search(r"[\u0980-\u09ff]", w)]
    hits = [t for t in tabs if all(w in f"{t.title} {t.url}".casefold() for w in words)]
    hits = hits or [t for t in tabs if joined in re.sub(r"[^\w]+", "", f"{t.title} {t.url}".casefold())]
    return hits or ([t for t in tabs if all(len(s) > 1 and any(s == _bones(x) for x in re.findall(r"[a-z]{3,}", f"{t.title} {t.site}".casefold())) for s in sounds)] if len(sounds) == len(words) else [])


_SMALL = {_nfc(w) for w in "the a an tab tabs number no named called in of my browser brave chrome edge firefox open opened that this is on to where with page go switch click ট্যাব ট্যাবে ট্যাবটা নাম্বার নম্বর নাম্বারে নম্বরে ব্র্যাভ ব্র্যাভের ব্রাউজার ব্রাউজারের যেখানে খোলা আছে এ তে টা".split()}


async def go_to(window, tabs: list[Tab], tab: int) -> None:
    """Ctrl and the number for the first eight; further on the last one, and back from there."""
    many = len(tabs)
    if tab <= 8:
        keys = [f"ctrl+{tab}"]
    elif many and many - tab < tab - 8:
        keys = ["ctrl+9", *["ctrl+shift+tab"] * (many - tab)]
    else:
        keys = ["ctrl+8", *["ctrl+tab"] * (tab - 8)]
    for combo in keys:
        await reach.press_in(window, keys=combo)
        await asyncio.sleep(0.09)


async def browser_tab(files: Files, which: str = "", do: str = "") -> Result:
    """Another tab, the list of all, where one is, or one closed. What it says was looked at afterwards."""
    from .atwork import outside

    said, do = _nfc(which).strip(), do.strip().lower()
    window = await browser_window()
    tabs = await open_tabs(window)
    if do in ("list", "find", "where", "current") or not said and not do:
        if not tabs:
            raise ToolError(f"{window.program} does not tell which tabs are open. Take a look at the screen instead")
        if do == "current":
            now = next((t for t in tabs if t.front), None)
            return Result(f"In front in {window.program} is {'tab ' + _line(now) if now else window.title}.", title="The tab in front", items=[_line(now) if now else window.title])
        hits = look_for(tabs, said) if said and do != "list" or do == "list" and look_for(tabs, said) else []
        if said and do != "list" and not hits:
            raise ToolError(f"No tab of {window.program} is about “{said}”. Open are:\n" + "\n".join(map(_line, tabs)))
        rows = hits or tabs
        return Result(f"{window.program} has {len(tabs)} tabs open" + (f"; {len(hits)} of them fit “{said}”" if hits else "") + ". Their exact numbers from the left:\n" + "\n".join(map(_line, rows)), title="Tabs", items=[_line(t) for t in rows])
    await outside()
    if not window.front:
        await DESKTOP.do("front", window)
        await asyncio.sleep(0.4)
    low, before = said.casefold(), window.title
    number = number_in(said)
    if re.search(_nfc(r"\blast\b|শেষ|\blast er\b"), low):
        number = len(tabs) or 9
    rest = " ".join(w for w in re.findall(r"[\w\u0980-\u09ff]+", low) if w not in _ORDER and not re.fullmatch(r"\d+(?:st|nd|rd|th)?|last|next|previous", w))
    hits = look_for(tabs, rest) if rest else []
    if number and hits:  # “the first YouTube tab”
        hits = hits[number - 1 : number] or hits[-1:]
        number = 0
    elif number and rest and tabs and not hits and re.search(r"[a-z]{4,}", rest) and not re.search(r"\btab|number\b", rest):
        raise ToolError(f"No tab is about “{rest}”. Open are:\n" + "\n".join(map(_line, tabs)))
    here = next((t.number for t in tabs if t.front), 0)
    if not number and re.search(_nfc(r"\bnext\b|পরের"), low):
        number, keys = here % len(tabs) + 1 if here and tabs else 0, "ctrl+tab"
    elif not number and re.search(_nfc(r"\bprevious\b|\bbefore\b|আগের"), low):
        number, keys = (here - 2) % len(tabs) + 1 if here and tabs else 0, "ctrl+shift+tab"
    else:
        keys = ""
    if hits and not number and not keys:
        number = next((t.number for t in hits if not t.front), hits[0].number) if len(hits) > 1 and re.search(r"other|another", low) else hits[0].number
    closing = do.startswith("close")
    if tabs and number > len(tabs):
        raise ToolError(f"There are only {len(tabs)} tabs:\n" + "\n".join(map(_line, tabs)))
    if not number and not keys and not closing:
        raise ToolError(f"No tab is about “{said}”." + (" Open are:\n" + "\n".join(map(_line, tabs)) if tabs else ""))
    if keys:
        await reach.press_in(window, keys=keys)
    elif number and number != here:
        if number <= 8 or not await press_tab(window, number):
            await go_to(window, tabs, number)
    want = next((t for t in tabs if t.number == number), None)
    for _ in range(12):  # until the window says so itself
        await asyncio.sleep(0.12)
        now = next((w for w in await DESKTOP.windows() if w.id == window.id), None)
        if now is None or not want or _plain(now.title) == _plain(want.title):
            break
    title = now.title if now else ""
    if closing:
        if want and now and _plain(title) != _plain(want.title):
            raise ToolError(f"Tab {number} did not come to the front, so nothing was closed. In front is “{title}”")
        await reach.press_in(window, keys="ctrl+w")
        await asyncio.sleep(0.6)
        after = next((w for w in await DESKTOP.windows() if w.id == window.id), None)
        if after and after.title == title and len(tabs) != 1 and sum(t.title == (want.title if want else "") for t in tabs) < 2:
            raise ToolError(f"“{title}” is still open")
        return Result(f"Closed the tab “{re.sub(r' - [^-]+$', '', title)}”. " + (f"In front now: “{after.title}”." if after else "It was the last one, the browser is closed."), title="Closed the tab", items=[title])
    if want and _plain(title) != _plain(want.title):
        return Result(f"I pressed the keys for tab {number} (“{want.title}”), but the window shows “{title}”.", title="Another tab came", items=[title], doubt=True)
    if keys and title == before:
        return Result(f"The tab stayed the same: {title}. There may be only one.", title="Same tab", items=[title], doubt=True)
    return Result(f"In front now is tab {number or ''} “{title}”. I looked: the window shows it.", title=f"Tab {number}" if number else "Changed the tab", items=[title])


TOOLS["browser_tab"] = Tool(
    "browser_tab", "The tabs of the browser he works in, with their true numbers, names and addresses: go to one, list them, find which one something is in, tell the one in front, or close one",
    {"which": "a number, next, previous, last, or words of its name such as WhatsApp (optional for list and current)", "do": "go, list, find, current or close (optional)"}, browser_tab, "Looking at the tabs",
)  # fmt: skip
