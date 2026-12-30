"""What Jinn knows about itself and this moment, so it never has to guess or say "I don't know".

Only plain facts that may go online: names of devices and programs, never titles of windows,
names of files or anything he wrote.
"""

from __future__ import annotations

import asyncio
import functools
import os
import re
import time

from .system import machine, place
from . import media
from .browser import BROWSER
from .tools import ToolError, _applications
from .windows import DESKTOP

_now: dict = {"time": 0.0, "devices": {}, "programs": [], "front": "", "playing": False}


@functools.lru_cache(maxsize=1)
def _laptop() -> str:
    cpu, memory, system = machine.processor(), machine.memory()["total"] / 2**30, machine.system()
    apps = sorted({name for name in _applications() if len(name) < 28}, key=str.lower)
    cpu = re.sub(r"\(.\)|\(TM\)|CPU|with.*", "", cpu).strip()
    return f"The laptop: {cpu}, {memory:.0f} GB memory, {system}{"" if place.WINDOWS else ", " + (os.environ.get("XDG_CURRENT_DESKTOP") or "desktop unknown")}. Programs installed: {', '.join(apps[:90])}."


def about_jinn(online: bool) -> str:
    devices = _now["devices"]
    heard = f"You hear him through the microphone “{devices['microphone']}”" if devices.get("microphone") else "You hear him through the laptop's standard microphone"
    spoken = f" and speak through “{devices['speaker']}”." if devices.get("speaker") else "."
    if not online:
        return f"Your brain now is Gemma 4 E2B, running on this laptop; Nemotron 120B at NVIDIA answers when there is internet. {heard}{spoken}"
    return (
        "Your brain for this answer is Nemotron 3.5 Super 120B, running at NVIDIA. When the internet is away a second one on the laptop answers, Gemma 4 E2B. "
        "Your ears (Indic-Transcribe-Flex, Parakeet and a Bengali Zipformer) and your voices (English: Grace, Linda, Arthur, Henry; Bangla: Nodi, Swara, Tara, Akash, Rafi; he picks one in Settings, Voice, or by saying so) also run on the laptop. "
        "When he turns hand control on, the camera sees his hands and gestures move the pointer, click, scroll and zoom; when he asks how, name the gestures from Settings, Screen and hands. "
        f"{heard}{spoken} You can work with his files, programs, windows, music, volume, the mouse and keyboard, a terminal, your own Brave window, downloads, WhatsApp and Gmail (once he has signed in there), and n8n. "
        "You learn from public sources in quiet hours and keep notes. You cannot make phone calls. You see his whole screen, every window on it, and you may click and type anywhere he sends you. Nothing on it is closed to you. "
        + _laptop()
    )


_KINDS = {"file": "one of his files, large", "pictures": "his pictures, one by one", "web": "a web page", "folder": "a folder", "report": "your report or manual", "terminal": "your terminal", "settings": "your settings", "talk": "your conversation", "space": "the map of his folders", "mind": "your mind", "bench": "the workbench", "lesson": "the training of his hands, with the picture of the camera", "code": "Edith, the coding agent, at work on a project", "scribe": "the small window in which he sees a program being written", "lu": "LU, the local agent", "tree": "a tree of ideas"}
INSIDE: dict = {"small": None, "open": []}


def told_where(what: object) -> None:
    """The page says whether Jinn fills the screen or is the small bar, and which kinds of things lie open in it. Never their names."""
    given = what if isinstance(what, dict) else {}
    INSIDE.update(small=given["small"] if isinstance(given.get("small"), bool) else None, open=[k for k in given.get("open", []) if isinstance(k, str) and k in _KINDS][:8] if isinstance(given.get("open"), list) else [])


def lying() -> str:
    """What lies open inside Jinn, the uppermost first, with its name when nothing private stands in it."""
    from . import onscreen

    said = []
    for one in [t for t in onscreen.STATE["open"] if t["kind"] in INSIDE["open"]] or [{"kind": k, "name": "", "place": ""} for k in INSIDE["open"]]:
        name = onscreen._title(one) or one["name"]
        said.append(_KINDS.get(one["kind"], one["kind"]) + (f" “{name}”" if name and one["kind"] not in ("talk", "terminal", "settings", "space", "mind", "bench") else ""))
    return ", ".join(said)


def where_he_is() -> str:
    """In the large window he works in Jinn, beside the small bar he works on his desktop. He asked for exactly this on 28 Dec 2026."""
    if INSIDE["small"] is None:
        return ""
    if INSIDE["small"]:
        return (
            "\n\nYou are OUTSIDE now: only a small bar, and he works on his own desktop. “The window”, “this page”, “the screen”, minimize, close, scroll, type and click mean his desktop and its programs. "
            "To do something there with more than one step (write a mail in Gmail, go through a website, fill in a form, change a setting) call work_on_screen once with the whole goal: it looks, clicks, types and checks by itself. visit home brings you back inside."
        )
    from . import onscreen

    from . import arrange

    lies = lying() or "nothing special, only you"
    if inside := arrange.inside_now():
        lies += f". Where they stand, measured: {arrange.tell(inside, False).rstrip('.')}"
    names = onscreen.STATE["buttons"]
    return (
        f"\n\nYou are INSIDE now: your own window fills his screen, and he works in it. Open in it: {lies}. What he says about a window, folder, page or button means those, not other programs. "
        "Folders, pictures, web pages and your rooms open inside you (open_folder, show_pictures, open_website, show_page for a website you made, visit), and close_view closes them. When he names another program, his browser or his desktop, or says “go outside”, that is outside of you: visit outside makes you the small bar, and window_control, click_on_screen, use_keyboard and work_on_screen work there."
        + (f" Buttons that he sees in your window now, for press_button: {', '.join(names)}." if names else "")
    )


def right_now() -> str:
    parts = [time.strftime("it is %I:%M %p")]
    if _now["programs"]:
        parts.append("open programs: " + ", ".join(_now["programs"]) + (f" ({_now['front']} is in front)" if _now["front"] else ""))
    if _now.get("places"):
        parts.append(f"where the windows of his desktop stand, measured: {_now['places'].rstrip('.')}")
    if BROWSER._tab and BROWSER.page.url:
        parts.append(f"your browser window shows “{BROWSER.page.title[:90]}” ({BROWSER.page.site})")
    if _now["playing"]:
        parts.append("music or a video is playing")
    return "; ".join(parts) + "."


async def look_around(oldest: float = 4) -> None:
    """Refresh what is known about this moment. Never slows an answer down by more than a second."""
    if time.monotonic() - _now["time"] < oldest or os.environ.get("JINN_BLIND"):
        return
    _now["time"] = time.monotonic()

    async def open_windows() -> None:
        windows = await DESKTOP.windows()
        _now["programs"] = sorted({w.program for w in windows})
        _now["front"] = next((w.program for w in windows if w.front), "")
        from . import arrange

        _now["places"] = arrange.tell(await arrange.stands(), False) if windows else ""

    async def sounds() -> None:
        _now["devices"] = await media.devices()
        _now["playing"] = (await media.state())["playing"]

    for done in await asyncio.gather(*(asyncio.wait_for(step(), 1.2) for step in (open_windows, sounds)), return_exceptions=True):
        if isinstance(done, BaseException) and not isinstance(done, (ToolError, asyncio.TimeoutError, OSError)):
            raise done
