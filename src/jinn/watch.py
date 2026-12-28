"""Looking along while Saif works, when he asks for it. Everything happens on this laptop.

Every few seconds the window in front is read. Only when its words have really changed does
the laptop's own model judge them, and Jinn speaks only if it sees a mistake or a way out of
a problem. "চুপ" or "stop watching" ends it, and the page shows a mark as long as it is on.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
from difflib import SequenceMatcher

import aiohttp

from .reach import read_screen
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

EVERY = 8  # seconds between looks
REST = 40  # seconds between remarks
_TROUBLE = re.compile(r"(?i)\b(error|failed|failure|exception|traceback|denied|not found|cannot|can't|undefined|invalid|unexpected|fatal|segfault|no such file|refused|warning)\b")
_JUDGE = """You look over the shoulder of Saif while he works. You get the words of the window in front, read by a machine that makes small spelling mistakes. Decide whether something is clearly wrong or whether one short tip would really help now: an error message and its likely cause, a mistake in code or a command, a wrong button. Never comment on ordinary reading, chatting or videos. If there is nothing important, answer only NOTHING. Otherwise answer with one or two short spoken sentences in {language}, without signs or markdown."""


class Watcher:
    def __init__(self) -> None:
        self.task: asyncio.Task | None = None
        self.language = "bn"
        self.tips: list[dict] = []
        self.model = ""

    @property
    def on(self) -> bool:
        return self.task is not None and not self.task.done()

    def start(self, language: str, model: str) -> None:
        self.language, self.model = language, model
        if not self.on:
            self.task = asyncio.create_task(self._look_along())

    def stop(self) -> None:
        if self.task:
            self.task.cancel()
            self.task = None

    async def _look_along(self) -> None:
        before, spoke = "", 0.0
        while True:
            await asyncio.sleep(EVERY)
            try:
                front = next((w for w in await DESKTOP.windows() if w.front), None)
                if front is None or front.app == "jinn":
                    continue
                words = " ".join(w[0] for w in await read_screen(only_front=True))[:4000]
            except (ToolError, OSError):
                continue
            changed = 1 - SequenceMatcher(None, before[:2500], words[:2500], autojunk=False).quick_ratio()
            trouble = set(_TROUBLE.findall(words)) - set(_TROUBLE.findall(before))
            if time.monotonic() - spoke < REST or not (trouble or changed > 0.25):
                continue
            before = words
            said = await self._judge(front.program, words)
            if said and not re.match(r"\W*NOTHING", said, re.I):
                spoke = time.monotonic()
                self.tips.append({"id": time.time_ns(), "text": said.strip()[:400]})
                del self.tips[:-5]

    async def _judge(self, program: str, words: str) -> str:
        from . import brain

        language = "everyday Bengali in Bengali script, calling him আপনি" if self.language == "bn" else "English"
        payload = {
            "model": await brain.fitting(self.model or brain.MODEL), "stream": False, "think": False, "keep_alive": "10m", "options": brain.how(brain.MODEL) | {"num_predict": 90, "temperature": 0.1},
            "messages": [{"role": "system", "content": _JUDGE.format(language=language)}, {"role": "user", "content": f"Program: {program}\nWords:\n{words}"}],
        }  # fmt: skip
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90)) as http:
                async with http.post(f"{os.environ.get('JINN_OLLAMA', brain.OLLAMA)}/api/chat", json=payload) as reply:
                    return json.loads(await reply.text()).get("message", {}).get("content", "")
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            return ""


WATCHER = Watcher()


async def watch_screen(files: Files, state: str = "on", language: str = "bn") -> Result:
    if state.strip().lower() in ("off", "stop", "no", "quiet"):
        WATCHER.stop()
        return Result("You no longer look along.", title="Stopped looking along")
    WATCHER.start("en" if language.lower().startswith("en") else "bn", "")
    return Result("You look along now, on the laptop only, and speak only when something is wrong. Tell him that he can stop it any time by saying so.", title="Looking along, on this laptop only")


TOOLS["watch_screen"] = Tool(
    "watch_screen", "Start or stop looking along while he works, to warn him of mistakes. Only when he asks for it, or asks you to be quiet about it", {"state": "on or off", "language": "bn or en (optional)"}, watch_screen, "Looking along"
)
