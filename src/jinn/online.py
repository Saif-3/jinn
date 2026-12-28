"""The key to the online brain: does it still work, and how a new one gets in.

On 28 Dec 2026 the large model was full for minutes, every question went to the slow model on the
laptop, and nothing told Saif why. He thought that his key had run out and searched for the way
to a new one by himself. So Jinn now knows the difference (full, refused, no internet), says it,
shows the way to a new key step by step, tries it, and only then keeps it. A key is never shown,
logged or spoken, and it goes to NVIDIA alone.
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import time
from pathlib import Path

import aiohttp

from . import brain
from .tools import TOOLS, Files, Result, Tool

PAGE = "https://build.nvidia.com/nvidia/nemotron-3.5-super-vl-120b-a12b"  # its “Get API Key” makes one
EVERY = 6 * 3600
STATE: dict = {"state": "", "at": 0.0}
SAYS = {
    "works": ("The online brain works.", "অনলাইন ব্রেইন ঠিকঠাক কাজ করছে।"),
    "full": ("Your key is fine. NVIDIA's servers are full at the moment, so answers can be slower. It passes by itself.", "আপনার কী ঠিক আছে। NVIDIA-র সার্ভারে এখন ভিড়, তাই উত্তর একটু ধীর হতে পারে। এটা নিজে থেকেই ঠিক হয়।"),
    "refused": ("NVIDIA no longer accepts the key. You need a new one, it is free. I have put the steps on the screen.", "NVIDIA আর এই কী নিচ্ছে না। নতুন একটা লাগবে, ওটা ফ্রি। ধাপগুলো স্ক্রিনে দিয়েছি।"),
    "missing": ("There is no key for the online brain yet. I have put the steps on the screen.", "অনলাইন ব্রেইনের কোনো কী নেই। ধাপগুলো স্ক্রিনে দিয়েছি।"),
    "offline": ("I cannot reach NVIDIA. The internet seems to be away; the key is not the problem.", "NVIDIA-তে পৌঁছাতে পারছি না। মনে হয় ইন্টারনেট নেই, কী-র সমস্যা না।"),
}


def usable(key: str) -> bool:
    return bool(re.fullmatch(r"nvapi-[\w-]{20,200}", key))


def note(state: str) -> str:
    STATE.update(state=state, at=time.time())
    return state


async def check(key: str = "") -> str:
    """One tiny question to the online brain. A key that is only being tried does not change what is known."""
    trying, key = bool(key), key or brain.nvidia_key() or ""
    if not key:
        return note("missing")
    state = "offline"
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12, sock_connect=6)) as http:
            for model in (brain.ONLINE_MODEL, brain.ONLINE_RESERVE):
                body = {"model": model, "messages": [{"role": "user", "content": "Say yes."}], "max_tokens": 1}
                async with http.post(f"{brain.NVIDIA}/chat/completions", json=body, headers={"Authorization": f"Bearer {key}"}) as resp:
                    if resp.status == 200:
                        state = "works"
                        break
                    if resp.status in (401, 403):
                        state = "refused"
                        break
                    state = "full"
    except (aiohttp.ClientError, asyncio.TimeoutError):
        state = "full" if state == "full" else "offline"
    return state if trying else note(state)


def keep(key: str) -> None:
    """Into the same file as before, readable for him alone. The key before it stays beside it."""
    file: Path = brain.KEY_FILE
    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    old = file.read_text("utf-8") if file.exists() else ""
    line = f"NVIDIA_API_KEY={key}"
    new, found = re.subn(r"(?m)^\s*(?:export\s+)?NVIDIA_API_KEY=.*$", line, old)
    for path, text in ((file.with_name(file.name + ".save"), old), (file, new if found else f"{old.rstrip()}\n{line}\n".lstrip())):
        if not text:
            continue
        draft = path.with_name(path.name + ".new")
        with open(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            out.write(text)
        draft.replace(path)


async def renew(key: str) -> tuple[bool, str]:
    key = key.strip().strip("\"'").removeprefix("NVIDIA_API_KEY=").strip("\"'")
    if not usable(key):
        return False, "That is not a key. It begins with nvapi- and is about 70 letters long."
    state = await check(key)
    if state == "refused":
        return False, "NVIDIA does not accept this key either. Was all of it copied?"
    if state == "offline":
        return False, "NVIDIA cannot be reached now, so the key could not be tried. Is the internet there?"
    await asyncio.to_thread(keep, key)
    note(state)
    return True, "The new key works, and Jinn uses it from now on." if state == "works" else "The key is accepted. NVIDIA is full at the moment, that passes by itself."


def shown() -> dict:
    return {"state": STATE["state"], "at": STATE["at"], "page": PAGE, "has": brain.nvidia_key() is not None}


async def _tell(title: str, text: str) -> None:
    if os.environ.get("JINN_NOTIFY") == "no" or not shutil.which("notify-send"):
        return
    call = await asyncio.create_subprocess_exec("notify-send", "-a", "Jinn", "-i", "jinn", title, text, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
    await call.wait()


async def watch() -> None:
    """Now and then, so that he hears of a dead key before he needs it."""
    told = ""
    while True:
        state = await check()
        if state in ("refused", "missing") and told != state:
            told = state
            await _tell("Jinn's online brain needs a new key", "Open Jinn: the steps are on its screen. Until then the brain on this laptop answers, more slowly.")
        elif state == "works":
            told = ""
        await asyncio.sleep(EVERY if state in ("works", "refused", "missing") else 900)


async def check_online_brain(files: Files) -> Result:
    state = await check()
    text = SAYS[state][0]
    return Result(text, text, title=text.split(". ")[0].rstrip("."), items=[state], show={"key": state} if state in ("refused", "missing") else {})


TOOLS["check_online_brain"] = Tool(
    "check_online_brain", "Check whether your own online brain works: the NVIDIA API, its key, whether it has expired. Never use a terminal command for that", {}, check_online_brain, "Asking the online brain"
)
