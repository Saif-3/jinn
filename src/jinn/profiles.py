"""Whose browser it is, and what is open in it already.

1 Jan 2027: “before you send a message, look into my profile first: which tab is there and which is not”. WhatsApp was open, and Jinn
opened it once more in a new tab; WhatsApp then asks in which of the two it shall live. And on the page on which Brave asks “who is
using it?” Jinn pressed the name of the profile, which is the field where the name is changed; the way in is the picture above it.

So a page that is open is brought to the front, and a profile is opened by the browser itself, without pressing anything. The browser
writes down its profiles and its tabs for itself; both are only read here.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import time
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .system import machine, place
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_PROGRAMS = {"brave": ("brave", "brave-browser"), "chrome": ("google-chrome-stable", "google-chrome"), "chromium": ("chromium",), "edge": ("microsoft-edge-stable", "microsoft-edge"), "vivaldi": ("vivaldi",)}
# Places that are one program in a tab: whichever of its pages is open, it is that one.
_ONE = re.compile(r"(?i)(?:^|\.)(?:whatsapp\.com|mail\.google\.com|messenger\.com|telegram\.org|calendar\.google\.com|discord\.com|slack\.com|claude\.ai|chatgpt\.com|gemini\.google\.com|meet\.google\.com|music\.youtube\.com|open\.spotify\.com)$")
CHOSEN: dict[str, Any] = {"dir": "", "at": 0.0}  # the profile he named last


def known(browser: str = "brave") -> dict[str, str]:
    """Folder and name of every profile, the one he used last first."""
    from .tabs import home_of

    home = home_of(browser)
    try:
        told = json.loads((home / "Local State").read_text("utf-8"))["profile"] if home else {}
    except (OSError, ValueError, KeyError):
        return {}
    names = {folder: str(one.get("name") or folder) for folder, one in (told.get("info_cache") or {}).items()}
    last = told.get("last_used")
    return dict(sorted(names.items(), key=lambda pair: pair[0] != last))


_WORD = _nfc(r"profiles?|profail|প্রোফাইল|প্রফাইল|প্রোফাইলে")
_SAID = {"personal": "পার্সোনাল|পারসোনাল|পার্সনাল|ব্যক্তিগত|parsonal|personel", "main": "মেইন|মেন", "claude": "ক্লড|ক্লোড", "work": "ওয়ার্ক"}
_EDIT = re.compile(_nfc(r"(?i)\b(?:renam|edit|delet|remov|creat|add|new|chang)\w*\b|নাম (?:বদল|পাল্ট|চেঞ্জ)|মুছ|ডিলিট|নতুন|বানাও"))


def named(said: str, browser: str = "brave") -> str:
    """The folder of the profile that is named in what he said, or nothing."""
    said = _nfc(said).casefold()
    if not (at := re.search(_WORD, said)) or _EDIT.search(said[max(0, at.start() - 26) : at.end() + 26]):
        return ""
    words = [w for w in re.split(r"[^\w\u0980-\u09ff]+", said) if w]
    for folder, name in known(browser).items():
        low = _nfc(name).casefold()
        if low in words or len(low) > 3 and low in said or (also := _SAID.get(low)) and re.search(_nfc(also), said):
            return folder
    return ""


def owner(window: Any) -> str:
    """The folder of the profile to which an open window belongs: the one in whose book its front page stands."""
    from . import tabs

    home = tabs.home_of(window.app)
    if not home:
        return ""
    want, best = tabs._plain(window.title), ("", 0.0)
    for file in home.glob("*/Sessions/Session_*"):
        try:
            if any(tabs._plain(t.title) == want for _, rows in tabs.read(file.read_bytes()) for t in rows) and (at := file.stat().st_mtime) > best[1]:
                best = (file.parent.parent.name, at)
        except (OSError, ValueError):
            continue
    return best[0]


def _same(tab: Any, url: str) -> bool:
    wanted, here = urlsplit(url), urlsplit(tab.url or "")
    host, there = (wanted.hostname or "").removeprefix("www."), (here.hostname or "").removeprefix("www.")
    if not there:  # the browser told only the title
        name = host.split(".")[-2] if host.count(".") else host
        return bool(_ONE.search(host)) and len(name) > 4 and bool(re.search(rf"(?i)\b{re.escape(name)}\b", tab.title))
    if host != there:
        return False
    if _ONE.search(host) or wanted.path in ("", "/") and not wanted.query:
        return True
    return wanted.path.rstrip("/") == here.path.rstrip("/") and wanted.query == here.query


async def find(url: str, program: str = "") -> tuple[Any, Any] | None:
    """The window and the tab in which this place is open already, in any window of any profile. The one in front first."""
    from . import tabs

    try:
        windows = [w for w in await DESKTOP.windows() if tabs.BROWSERS.search(w.app) and w.app != "jinn" and program[:5] in w.app.lower()]
    except ToolError:
        return None
    for window in sorted(windows, key=lambda w: (not w.front, w.small)):
        rows = await tabs.open_tabs(window)
        if hits := [t for t in rows if _same(t, url)]:
            return window, next((t for t in hits if t.front), hits[0])
    return None


async def after_start(url: str, seconds: float = 9) -> tuple[Any, Any] | None:
    """The tab, as soon as a browser that has just started has brought its old ones back. None when their number stands still without it."""
    from . import tabs

    end, last, still = time.monotonic() + seconds, -1, 0
    while time.monotonic() < end:
        if there := await find(url):
            return there
        count = sum([len(await tabs.open_tabs(w)) for w in await DESKTOP.windows() if tabs.BROWSERS.search(w.app) and w.app != "jinn"])
        still = still + 1 if count and count == last else 0
        if still >= 4:
            return None
        last = count
        await asyncio.sleep(0.7)
    return None


async def go_there(window: Any, tab: Any, url: str = "") -> str:
    """Brings an open tab to the front, and with an address opens that in it. Gives the title of the window then."""
    from . import reach, tabs

    await DESKTOP.do("front", window)
    await asyncio.sleep(0.4)
    if not tab.front and not await tabs.press_tab(window, tab.number):
        await tabs.go_to(window, await tabs.open_tabs(window), tab.number)
    title = window.title
    for _ in range(14):
        await asyncio.sleep(0.12)
        now = next((w for w in await DESKTOP.windows() if w.id == window.id), window)
        title = now.title
        if tabs._plain(title) == tabs._plain(tab.title) or tab.title.split()[-1:] == [title.split(" - ")[0].split()[-1:]]:
            break
    if url:
        await reach.press_in(window, keys="ctrl+l")
        await asyncio.sleep(0.15)
        await reach.press_in(window, text=url)
        await asyncio.sleep(0.1)
        await reach.press_in(window, keys="enter")
        await asyncio.sleep(1.2)
    return title


def start_with(program: str, running: bool, said: str = "") -> list[str]:
    """What a browser has to be started with, so that it does not ask first who he is."""
    browser = next((b for b, names in _PROGRAMS.items() if Path(program).name in names), "")
    if not browser:
        return []
    folder = named(said, browser) or (CHOSEN["dir"] if time.monotonic() - CHOSEN["at"] < 1800 else "")
    if not folder and not running:
        folder = next(iter(known(browser)), "")
    return [f"--profile-directory={folder}"] if folder else []


async def browser_profile(files: Files, profile: str, url: str = "", browser: str = "brave") -> Result:
    """Opens one of his profiles, or brings it to the front when it is open."""
    from . import controls
    from .atwork import outside
    from .reach import _check_url

    browser = next((b for b in _PROGRAMS if b in browser.lower()), "brave")
    everyone = known(browser)
    if not everyone:
        raise ToolError(f"{browser.capitalize()} has no profiles that can be read here")
    folder = named(f"{profile} profile", browser) or next((f for f, n in everyone.items() if _nfc(n).casefold() == _nfc(profile).strip().casefold()), "")
    if not folder:
        raise ToolError(f"There is no profile “{profile}”. There are: {', '.join(everyone.values())}")
    program = next((p for n in _PROGRAMS[browser] if (p := shutil.which(n) or place.program(n))), "")
    if not program:
        raise ToolError(f"{browser.capitalize()} is not installed")
    CHOSEN.update(dir=folder, at=time.monotonic())
    await outside()
    name = everyone[folder]
    windows = [w for w in await DESKTOP.windows() if browser in w.app.lower()]
    if not url:
        for window in windows:
            if await asyncio.to_thread(owner, window) == folder:
                await DESKTOP.do("front", window)
                return Result(f"The profile “{name}” of {window.program} was open already; it is in front now: “{window.title}”.", title="Profile", items=[f"{name}: {window.title[:80]}"])
    before = await DESKTOP.windows()
    machine.launch(program, *controls.flags(program), f"--profile-directory={folder}", *([_check_url(url)] if url else []))
    window = await DESKTOP.changed(before, re.compile(rf"(?i){browser}"))
    if window is None:
        return Result(f"I started {browser.capitalize()} with the profile “{name}”, but no new window came within eight seconds. Say that honestly.", title="Profile, not seen yet", items=[name], doubt=True)
    return Result(f"{browser.capitalize()} is open with the profile “{name}”: “{window.title}”. I looked.", title="Profile", items=[f"{name}: {window.title[:80]}"])


TOOLS["browser_profile"] = Tool(
    "browser_profile", "Go into one of his browser profiles (Personal, main, Claude …): brings it to the front when it is open, else opens it. Never press the name of a profile on the screen, that only edits the name",
    {"profile": "the name of the profile", "url": "a page to open in it (optional)", "browser": "brave, chrome or edge (optional)"}, browser_profile, "Opening the profile",
)  # fmt: skip

_GO = re.compile(_nfc(r"(?i)\b(?:open|go|enter|click|press|select|choose|use|switch|launch|start|dhuk\w*|kholo|khulo|khol|jao|jaw|chapo|chap)\b|ঢোক|ঢুক|খোল|খুল|যাও|ক্লিক|চাপ|সিলেক্ট|ব্যবহার"))
_MORE = re.compile(_nfc(r"(?i)\b(?:and|then|message|msg|send|whatsapp|mail|search|write|type|play|dhuke|tarpor)\b|তারপর|মেসেজ|পাঠাও|পাঠিয়ে|লেখো|সার্চ|ঢুকে|গিয়ে"))


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“go to personal profile”, “ব্রেভের পার্সোনাল প্রোফাইলে ক্লিক করো”: known at once, without a picture and without the mouse."""
    said = _nfc(text).strip()
    if len(said) > 90 or _MORE.search(said) or not _GO.search(said):
        return None
    browser = "chrome" if re.search(_nfc(r"(?i)\bchrome\b|ক্রোম"), said) else "edge" if re.search(r"(?i)\bedge\b", said) else "brave"
    if not (folder := named(said, browser)):
        return None
    name = known(browser)[folder]
    return "browser_profile", {"profile": name, "browser": browser}, (f"The profile “{name}” is in front.", f"“{name}” প্রোফাইল সামনে আছে।")
