"""More brains through OmniRoute, a free open gateway (MIT) that runs on this computer and speaks for many providers.

https://github.com/diegosouzapw/OmniRoute . It is only a door: which models answer, and how often for nothing, is decided by
the providers that Saif connects in its own page. “Unlimited” does not exist; when one is full it takes the next.
Jinn asks it after NVIDIA and Gemini, and lets its models take part when the brains ask each other questions.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any

import aiohttp

from . import guard

URL = os.environ.get("JINN_OMNI", "http://127.0.0.1:20128")
FILE = Path(os.environ.get("JINN_CONFIG") or Path.home() / ".config/jinn") / "omniroute.env"
STATE: dict[str, Any] = {"until": 0.0, "seen": 0.0, "models": [], "state": ""}


def key() -> str:
    if found := os.environ.get("OMNIROUTE_API_KEY"):
        return found
    try:
        return next((line.split("=", 1)[1].strip().strip("\"'") for line in FILE.read_text("utf-8").splitlines() if line.startswith("OMNIROUTE_API_KEY=")), "")
    except OSError:
        return ""


def usable() -> bool:
    return bool(key()) and time.monotonic() > STATE["until"]


async def look() -> dict:
    """Is it there, does it take the key, and which models does it offer?"""
    if time.monotonic() - STATE["seen"] < 120:
        return STATE
    STATE["seen"] = time.monotonic()
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6)) as http:
            async with http.get(f"{URL}/v1/models", headers={"Authorization": f"Bearer {key()}"} if key() else {}) as reply:
                if reply.status == 200:
                    told = await reply.json(content_type=None)
                    STATE.update(state="works" if key() else "no key", models=[str(m.get("id")) for m in told.get("data", []) if m.get("id")][:400])
                else:
                    STATE.update(state="refused" if reply.status in (401, 403) else f"error {reply.status}", models=[])
    except (aiohttp.ClientError, TimeoutError, ValueError, OSError):
        STATE.update(state="not running", models=[])
    return STATE


async def ask(http: aiohttp.ClientSession, payload: dict, name: str = "") -> aiohttp.ClientResponse:
    body = {k: v for k, v in payload.items() if k != "chat_template_kwargs"} | {"model": name or "auto"}
    reply = await http.post(f"{URL}/v1/chat/completions", json=body, headers={"Authorization": f"Bearer {key()}"})
    if reply.status != 200:
        STATE["until"] = time.monotonic() + (60 if reply.status == 429 else 20)
    return reply


async def words(prompt: str, name: str = "", length: int = 600) -> tuple[str, str]:
    """One plain answer, and the model that gave it. Only for public questions, never for anything of his."""
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as http:
        async with await ask(http, {"messages": [{"role": "user", "content": guard.clean(prompt)}], "max_tokens": length, "temperature": 0.3}, name) as reply:
            if reply.status != 200:
                return "", ""
            told = await reply.json(content_type=None)
            text = (told.get("choices") or [{}])[0].get("message", {}).get("content") or ""
            return re.sub(r"(?s)<think>.*?</think>", "", text).strip(), str(told.get("model") or name or "auto")
