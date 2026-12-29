"""More brains through OmniRoute, a free open gateway (MIT) that runs on this computer and speaks for many providers.

https://github.com/diegosouzapw/OmniRoute . It is only a door: which models answer, and how often for nothing, is decided by
the providers that Saif connects in its own page. “Unlimited” does not exist; when one is full it takes the next.
Jinn asks it after NVIDIA and Gemini, and lets its models take part when the brains ask each other questions.
"""

from __future__ import annotations

import asyncio
import os
import re
import secrets
import shutil
import time
from pathlib import Path
from typing import Any

import aiohttp

from . import guard
from .tools import TOOLS, Files, Result, Tool, ToolError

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
    """It answered lately and knows models. On this computer it takes questions without a key, unless he asked for one there."""
    return STATE["state"] == "works" and bool(STATE["models"]) and time.monotonic() > STATE["until"]


def glance() -> None:
    """Looks beside the work, now and then; nobody waits for it."""
    if time.monotonic() - STATE["seen"] > 240 and (FILE.is_file() or key()):
        task = asyncio.get_running_loop().create_task(look())
        _glances.add(task)
        task.add_done_callback(_glances.discard)


_glances: set = set()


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
                    STATE.update(state="works", models=[str(m.get("id")) for m in told.get("data", []) if m.get("id")][:400])
                elif reply.status in (401, 403) and not key():  # the list wants a key, but questions from this computer may go without one
                    if STATE["state"] != "works":
                        async with http.post(f"{URL}/v1/chat/completions", json={"model": "auto", "messages": [{"role": "user", "content": "ok"}], "max_tokens": 1}) as asked:
                            STATE.update(state="works" if asked.status == 200 else "empty" if asked.status == 404 else "refused", models=["auto"] if asked.status == 200 else [])
                else:
                    STATE.update(state="refused" if reply.status in (401, 403) else f"error {reply.status}", models=[])
    except (aiohttp.ClientError, TimeoutError, ValueError, OSError):
        STATE.update(state="not running", models=[])
    return STATE


async def ask(http: aiohttp.ClientSession, payload: dict, name: str = "") -> aiohttp.ClientResponse:
    body = {k: v for k, v in payload.items() if k != "chat_template_kwargs"} | {"model": name or "auto"}
    reply = await http.post(f"{URL}/v1/chat/completions", json=body, headers={"Authorization": f"Bearer {key()}"} if key() else {})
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


# ── Setting it up ─────────────────────────────────────────────────────────

IMAGE = "cheaperinference/omniroute:latest"


async def set_up() -> str:
    """Its container, only reachable from this computer, with secrets of its own that nobody has seen."""
    from . import n8n

    if (await look())["state"] in ("works", "refused", "empty"):
        return "It runs already."
    if not shutil.which("docker"):
        raise ToolError("OmniRoute needs Docker, and there is none on this computer")
    if not FILE.is_file():
        FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as out:
            out.write(f"INITIAL_PASSWORD={secrets.token_urlsafe(14)}\nJWT_SECRET={secrets.token_urlsafe(48)}\nAPI_KEY_SECRET={secrets.token_hex(32)}\nSTORAGE_ENCRYPTION_KEY={secrets.token_hex(32)}\nREQUIRE_API_KEY=false\nOMNIROUTE_MEMORY_MB=700\nNEXT_TELEMETRY_DISABLED=1\n")
    code, out = await n8n._run("docker", "start", "omniroute", seconds=40)
    if code:
        code, out = await n8n._run("docker", "pull", IMAGE, seconds=1500)
        if code:
            raise ToolError(f"Docker could not fetch it: {out[-200:]}")
        code, out = await n8n._run("docker", "run", "-d", "--name", "omniroute", "--restart", "unless-stopped", "--memory", "1300m", "-p", "127.0.0.1:20128:20128", "-v", "omniroute-data:/app/data", "--env-file", str(FILE), IMAGE, seconds=90)
        if code:
            raise ToolError(f"Docker did not start it: {out[-250:]}")
    for _ in range(80):
        await asyncio.sleep(1.5)
        STATE["seen"] = 0.0
        if (await look())["state"] in ("works", "refused", "empty"):
            return "It runs."
    raise ToolError("It was started, but it does not answer yet")


async def more_brains(files: Files, do: str = "state") -> Result:
    do = do.strip().lower()
    if do in ("set up", "install", "start"):
        await set_up()
    STATE["seen"] = 0.0
    now = await look()
    says = {"works": f"OmniRoute runs at {URL} and offers {len(now['models'])} models", "empty": f"OmniRoute runs at {URL}, but no provider is connected yet, so no model answers", "not running": "OmniRoute does not run here", "refused": f"OmniRoute runs at {URL}, but wants a key: he makes one in its page under API Keys and puts it into {FILE} as OMNIROUTE_API_KEY=…"}.get(now["state"], f"OmniRoute: {now['state']}")
    return Result(says + f". He connects providers himself in its page {URL} (the password for it stands in {FILE}). What each gives for nothing, and how much, is up to the provider; nothing there is unlimited.", title="More brains", items=[says, URL])


async def _question(files: Files, do: str = "state") -> tuple[str, str] | None:
    return ("Set up OmniRoute?", f"Docker fetches about 540 MB ({IMAGE}). It runs only on this computer, at {URL}") if do.strip().lower() in ("set up", "install", "start") and STATE["state"] not in ("works", "refused", "empty") else None


TOOLS["more_brains"] = Tool("more_brains", "OmniRoute, the free gateway on this computer that lets you use further AI models: is it running, which models, set it up", {"do": "state, set up or start"}, more_brains, "Looking for more brains", confirm=_question)
