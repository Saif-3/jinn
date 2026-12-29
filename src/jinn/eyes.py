"""Jinn's eyes: the window Saif works in is always read, so "what is this?" is answered at once.

Looking stays on this laptop: the picture and its words live in memory until the next look and are never written to disk.
When he asks about his screen an online brain with eyes may see it, with passwords and numbers of cards painted over
(guard.py, sight.py). No window is left out: he decided so on 29 Dec 2026. A small eye in the bar shows that it is on, and
one press there turns it off.
"""

from __future__ import annotations

import asyncio
import os
import re
import time
import unicodedata

from . import reach
from .settings import SETTINGS
from .system import place
from .tools import ToolError
from .windows import DESKTOP

EVERY = 2.5  # seconds between glances at which window is in front; asking costs almost nothing
AGAIN = 60 if place.WINDOWS else 12  # seconds until the same window is read again. On Windows a picture of the screen may make it blink
_THIS = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)\bwhat(?:'s| is| does| do) (?:this|that|it)(?: (?:say|mean|here|on (?:my|the) screen))?\W*$|\b(?:this|that|the) (?:error|warning|message|page|window|dialog|website|code) (?:here|mean|say|on (?:my|the) screen)|\bwhat (?:does|is) (?:this|that) (?:error|warning|message|page|window|dialog|website|code|button)\b"
        r"|\b(?:explain|read|summari[sz]e|translate) (?:this|what (?:i am|i'm|is) (?:seeing|on (?:my|the) screen)|(?:this|the) (?:page|window|error|message))\W*$|\bwhat (?:am i|do you|can you) (?:looking at|see|seeing)\b.{0,24}$|\bwhat(?:'s| is) (?:there )?(?:on|in) (?:my|the|this) (?:whole |full |entire |current )?(?:screen|display|desktop|taskbar)\b"
        r"|^(?:(?:please|now|jinn|hey|ok|just|can you|could you)[, ]+)*(?:look at|see|read|check|watch|scan|tell me)(?: at)? (?:what(?:'s| is)? (?:visible |there |shown |open )?(?:on|in) )?(?:my|the|this) (?:whole |full |entire |current )?(?:screen|display|desktop|taskbar)\b.{0,60}$"
        r"|^(?:এটা|এইটা|এখানে|এই (?:এরর|পেজ|উইন্ডো|লেখা|মেসেজ|কোড)(?:টা)?)[^।?]{0,20}(?:কী|কি|মানে|লেখা)|(?:স্ক্রি?নে|ডিসপ্লেতে|ডেস্কটপে|টাস্ক ?বারে|এখানে) (?:এখন )?(?:কী|কি)(?: কী| কি)? (?:আছে|লেখা|দেখ)|^(?:আমার )?(?:পুরো )?(?:স্ক্রি?ন|ডিসপ্লে)(?:টা)? (?:দেখো|দেখ|পড়ো|দেখে বলো).{0,30}$|(?:এটা|এইটা) (?:পড়ো|বুঝাও|বুঝিয়ে)",
    )
)


def about_this(text: str) -> bool:
    """He points at something in front of him without naming it."""
    return len(text) < 120 and bool(_THIS.search(unicodedata.normalize("NFC", text)))


class Eyes:
    def __init__(self) -> None:
        self.task: asyncio.Task | None = None
        self.seen: dict = {}  # window, title, program, words, at
        self.whole = False  # Jinn is the small bar: the whole screen is read, not one window

    @property
    def on(self) -> bool:
        return self.task is not None and not self.task.done()

    def start(self) -> None:
        if not self.on:
            self.task = asyncio.create_task(self._look())

    def stop(self) -> None:
        if self.task:
            self.task.cancel()
        self.task, self.seen = None, {}

    def follow(self) -> None:
        """As he chose in the settings."""
        self.start() if SETTINGS["eyes"] and os.environ.get("JINN_EYES") != "no" else self.stop()

    def now(self, window: str, title: str) -> list | None:
        """The words of this window if they were read a moment ago and it still has the same title."""
        seen = self.seen
        return seen["words"] if seen and seen["window"] == window and seen["title"] == title and time.monotonic() - seen["at"] < 6 else None

    async def _look(self) -> None:
        while True:
            await asyncio.sleep(EVERY)
            try:
                windows = await DESKTOP.windows()
                front = next((w for w in windows if w.front), None)
                if self.whole and (front is None or front.app == "jinn"):  # he looks at what lies under the bar
                    front = next((w for w in reversed(windows) if w.app != "jinn" and not w.small), None)
                if front is None or front.app == "jinn":
                    continue
                known = self.seen.get("window") == front.id and self.seen.get("title") == front.title
                if known and time.monotonic() - self.seen["at"] < AGAIN:
                    continue
                words = await reach.read_screen(only_front=not self.whole)
                if self.whole:
                    words = await reach.of_window(front, words)
                self.seen = {"window": front.id, "title": front.title, "program": front.program, "words": words, "at": time.monotonic()}
            except (ToolError, OSError):
                await asyncio.sleep(10)


EYES = Eyes()
