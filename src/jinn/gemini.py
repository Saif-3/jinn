"""Google's Gemini as one more brain online, with a free key of his own.

It speaks the same protocol as NVIDIA (https://ai.google.dev/api/compatibility), so nothing else
changes: it gets the same words and the same tools, and private things never go there either. With a
free key Google may use what is sent to make its products better, and people there may read it. That
stands beside the field for the key, and nothing is sent before he has put one in.
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import json
import os
import re
import time

import aiohttp

from .system import place

URL = os.environ.get("JINN_GEMINI", "https://generativelanguage.googleapis.com/v1beta/openai")
FILE = place.CONFIG / "gemini.env"
PAGE = "https://aistudio.google.com/apikey"
_USUAL = "gemini-flash-latest"
_LITES = ("gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")  # each has a free limit of its own
_LITE = "gemini-flash-lite-latest"  # smaller, and it has room when the other one is crowded (28 Dec 2026: no answer in 20 seconds)
STATE: dict = {"model": "", "state": "", "at": 0.0, "until": 0.0}  # until: today's or this minute's limit is reached, not asked before
SAYS = {
    "works": "Gemini answers. Jinn takes it when NVIDIA is full, or always, as you choose.", "full": "The key is fine, but its free limit is reached for now. It comes back by itself.",
    "refused": "Google does not accept this key. Was all of it copied?", "missing": "No key yet", "offline": "Google cannot be reached now.",
}


def key() -> str:
    if found := os.environ.get("GEMINI_API_KEY"):
        return found
    try:
        said = re.search(r"GEMINI_API_KEY=[\"']?([\w.-]+)", FILE.read_text("utf-8"))
    except OSError:
        return ""
    return said[1] if said else ""


def model() -> str:
    return os.environ.get("JINN_GEMINI_MODEL") or STATE["model"] or _USUAL


def newest(names: list[str]) -> str:
    """The latest finished Flash model: quick, sees pictures, and it is the one that free keys get."""
    found = [(tuple(int(n) for n in m[1].split(".")), name) for name in names if (m := re.fullmatch(r"(?:models/)?gemini-(\d+(?:\.\d+)?)-flash", name))]
    return max(found)[1].removeprefix("models/") if found else _USUAL


async def check(try_: str = "") -> str:
    """Asks for the list of models, which costs nothing, then for one word."""
    trying = try_ or key()
    if not trying:
        return "missing"
    head = {"Authorization": f"Bearer {trying}"}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20, sock_connect=8), headers=head) as http:
            async with http.get(f"{URL}/models") as reply:
                if reply.status in (400, 401, 403):
                    return _note("refused")
                if reply.status == 200:
                    STATE["model"] = newest([str(one.get("id")) for one in (await reply.json()).get("data", [])])
            for name in dict.fromkeys((model(), _LITE)):
                try:
                    async with http.post(f"{URL}/chat/completions", json={"model": name, "messages": [{"role": "user", "content": "Say yes."}], "max_tokens": 20}, timeout=aiohttp.ClientTimeout(total=9)) as reply:
                        status = reply.status
                except asyncio.TimeoutError:
                    status = 503
                if status == 200:
                    STATE["model"] = name
                    return _note("works")
                if status in (401, 403):
                    return _note("refused")
            return _note("full" if status in (429, 500, 503) else "offline")
    except (aiohttp.ClientError, asyncio.TimeoutError):
        return _note("offline")


# Google gives 500 free questions a day. They are his: what Jinn learns by itself in quiet hours takes at most this many.
IDLE: contextvars.ContextVar[bool] = contextvars.ContextVar("jinn_idle", default=False)
IDLE_MOST = 280  # raised on 30 Dec 2026: he wants it to learn more, and has never needed more than 200 himself


def _day() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() - 8 * 3600))  # their day begins at midnight in California


def used_today() -> int:
    try:
        told = json.loads((place.DATA / "gemini-used.json").read_text("utf-8"))
        return int(told["n"]) if told["day"] == _day() else 0
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def _count() -> None:
    with contextlib.suppress(OSError):
        place.DATA.mkdir(parents=True, exist_ok=True)
        (place.DATA / "gemini-used.json").write_text(json.dumps({"day": _day(), "n": used_today() + 1}), "utf-8")


_RESTS: dict[str, float] = {}  # a model whose limit is reached is left alone for a while


def order(eyes: bool = False) -> list[str]:
    """Which models to try, one after the other. For a picture the light ones first: they see well and answer in one to
    four seconds, and the large one had no room at all that evening (28 Dec 2026)."""
    names = [*_LITES, model()] if eyes else [model(), *_LITES]
    free = [n for n in dict.fromkeys(names) if time.monotonic() > _RESTS.get(n, 0)]
    return free or names[:1]


_IN_VAIN: dict[str, int] = {}


def full(name: str, seconds: float = 90) -> None:
    # Asked in vain again and again, it is left alone twice as long each time: every one of these questions was a second of his waiting.
    _IN_VAIN[name] = _IN_VAIN.get(name, 0) + 1
    if seconds >= 60:
        seconds = max(seconds, min(1800.0, seconds * 2 ** (_IN_VAIN[name] - 1)))
    _RESTS[name] = time.monotonic() + seconds
    if all(time.monotonic() < _RESTS.get(n, 0) for n in (model(), *_LITES)):
        STATE["until"] = min(_RESTS[n] for n in (model(), *_LITES))


async def _rest(reply: aiohttp.ClientResponse) -> float:
    """How long a model has no room. The limit of a day was asked again every ninety seconds, for hours (30 Dec 2026)."""
    try:
        told = await asyncio.wait_for(reply.text(), 3)
    except (aiohttp.ClientError, asyncio.TimeoutError, UnicodeDecodeError):
        return 90
    wait = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?(?:([\d.]+)s)?", told)
    seconds = sum(float(n or 0) * k for n, k in zip(wait.groups(), (3600, 60, 1))) if wait else 0
    return min(3600.0, max(90.0, seconds)) if "per day" in told.lower() or "PerDay" in told else 90


async def ask(http: aiohttp.ClientSession, payload: dict, eyes: bool = False) -> aiohttp.ClientResponse:
    """The first of his Gemini models that has room."""
    names = order(eyes)
    for name in names:
        _count()
        reply = await http.post(f"{URL}/chat/completions", json=fitted(payload, name), headers={"Authorization": f"Bearer {key()}"})
        if reply.status not in (404, 429, 500, 503) or name == names[-1]:
            break
        full(name, await _rest(reply) if reply.status == 429 else 6)  # 503 is only a crowd that passes
        reply.release()
    if reply.status in (429, 503):
        full(name, await _rest(reply) if reply.status == 429 else 6)
    if reply.status == 200:
        _IN_VAIN.pop(name, None)
    STATE["answered"] = name
    return reply


def _note(state: str) -> str:
    STATE.update(state=state, at=time.time())
    return state


async def renew(new: str) -> tuple[bool, str]:
    new = new.strip().strip("\"'").removeprefix("GEMINI_API_KEY=").strip("\"'")
    if not re.fullmatch(r"[\w.-]{30,200}", new):
        return False, "That does not look like a key from Google AI Studio."
    state = await check(new)
    if state not in ("works", "full"):
        return False, SAYS[state]
    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with os.fdopen(os.open(FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
        out.write(f"GEMINI_API_KEY={new}\n")
    return True, SAYS[state]


def forget() -> None:
    FILE.unlink(missing_ok=True)
    STATE.update(model="", state="missing")


def usable() -> bool:
    return bool(key()) and time.monotonic() > STATE["until"] and not (IDLE.get() and used_today() >= IDLE_MOST)


def fitted(payload: dict, name: str = "") -> dict:
    """The same question without the words that only NVIDIA's servers know."""
    body = {k: v for k, v in payload.items() if k != "chat_template_kwargs"} | {"model": name or model()}
    thinks = (payload.get("chat_template_kwargs") or {}).get("enable_thinking")
    return body | {"reasoning_effort": "high" if thinks else "none" if "lite" in body["model"] else "low"}


def shown() -> dict:
    return {"state": STATE["state"] or ("" if key() else "missing"), "has": bool(key()), "model": model(), "page": PAGE, "said": SAYS.get(STATE["state"], "")}
