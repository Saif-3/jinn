"""What Jinn knows about itself and this moment, so it never has to guess or say "I don't know".

Only plain facts that may go online: names of devices and programs, never titles of windows,
names of files or anything he wrote.
"""

from __future__ import annotations

import asyncio
import functools
import os
import platform
import re
import time
from pathlib import Path

from . import media
from .browser import BROWSER
from .tools import ToolError, _applications
from .windows import DESKTOP

_now: dict = {"time": 0.0, "devices": {}, "programs": [], "front": "", "playing": False}


@functools.lru_cache(maxsize=1)
def _laptop() -> str:
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")), "")
    memory = int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1048576
    try:
        system = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
    except OSError:
        system = "Linux"
    apps = sorted({name for name in _applications() if len(name) < 28}, key=str.lower)
    cpu = re.sub(r"\(.\)|\(TM\)|CPU|with.*", "", cpu).strip()
    return f"The laptop: {cpu}, {memory:.0f} GB memory, no separate graphics card, {system}, KDE Plasma. Programs installed: {', '.join(apps[:90])}."


def about_jinn(online: bool) -> str:
    devices = _now["devices"]
    heard = f"You hear him through the microphone “{devices['microphone']}”" if devices.get("microphone") else "You hear him through the laptop's standard microphone"
    spoken = f" and speak through “{devices['speaker']}”." if devices.get("speaker") else "."
    if not online:
        return f"Your brain now is Gemma 4 E2B, running on this laptop; Nemotron 120B at NVIDIA answers when nothing private is needed. {heard}{spoken}"
    return (
        "Your brain for this answer is Nemotron 3.5 Super 120B, running at NVIDIA. For everything private you have a second one on the laptop, Gemma 4 E2B. "
        "Your ears (Indic-Transcribe-Flex, Parakeet and a Bengali Zipformer) and your voices (English: Grace, Linda, Arthur, Henry, Lily; Bangla: Nodi, Swara, Tara, Akash, Rafi; he picks one in Settings, Voice, or by saying so) also run on the laptop. "
        "When he turns hand control on, the camera sees his hands and gestures move the pointer, click, scroll and zoom; when he asks how, name the gestures from Settings, Screen and hands. "
        f"{heard}{spoken} You can work with his files, programs, windows, music, volume, the mouse and keyboard, a terminal, your own Brave window, downloads, WhatsApp and Gmail (once he has signed in there), and n8n. "
        "You learn from public sources in quiet hours and keep notes. You cannot make phone calls. You see the screen only through your laptop brain. "
        + _laptop()
    )


def right_now() -> str:
    parts = [time.strftime("it is %I:%M %p")]
    if _now["programs"]:
        parts.append("open programs: " + ", ".join(_now["programs"]) + (f" ({_now['front']} is in front)" if _now["front"] else ""))
    if BROWSER._tab and BROWSER.page.url and not BROWSER.page.private:
        parts.append(f"your browser window shows “{BROWSER.page.title[:90]}” ({BROWSER.page.site})")
    elif BROWSER._tab and BROWSER.page.url:
        parts.append(f"your browser window shows {BROWSER.page.site}")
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

    async def sounds() -> None:
        _now["devices"] = await media.devices()
        _now["playing"] = (await media.state())["playing"]

    for done in await asyncio.gather(*(asyncio.wait_for(step(), 1.2) for step in (open_windows, sounds)), return_exceptions=True):
        if isinstance(done, BaseException) and not isinstance(done, (ToolError, asyncio.TimeoutError, OSError)):
            raise done
