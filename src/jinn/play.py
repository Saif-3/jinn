"""Songs and long videos: found on YouTube by Jinn, played in Firefox.

Brave 1.100 stops YouTube videos after about a minute with "Something went wrong"
(brave/brave-browser issue 62544). It happens without any automation too, so it cannot be
solved from here. Firefox plays the same videos to the end, in a profile of Jinn's own, so
his Firefox stays as it is. Pausing and going on works through the desktop's media keys.
"""

from __future__ import annotations

import asyncio
import os
import re
import time
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote_plus, urlsplit

from .system import machine, place
from . import media
from .browser import BROWSER
from .settings import SETTINGS
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

PROFILE = Path(os.environ.get("JINN_FIREFOX", place.DATA / "firefox"))
_PREFS = """user_pref("media.autoplay.default", 0);
user_pref("browser.aboutwelcome.enabled", false);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("browser.sessionstore.resume_from_crash", false);
user_pref("browser.tabs.warnOnClose", false);
"""
_FIND = """[...document.querySelectorAll('ytd-video-renderer')].map(r=>({title:r.querySelector('#video-title')?.textContent.trim()||'',
 url:r.querySelector('a#thumbnail')?.href||'',by:r.querySelector('ytd-channel-name a')?.textContent.trim()||'',long:r.querySelector('.ytBadgeShapeText,.badge-shape-wiz__text,#text.ytd-thumbnail-overlay-time-status-renderer')?.textContent.trim()||''})).filter(v=>v.title&&/\\/watch\\?v=/.test(v.url)).slice(0,12)"""

QUEUE: dict[str, Any] = {"songs": [], "at": -1}
NEWS: list[dict[str, str]] = []  # something he should hear: a video that stopped by itself
_watching: asyncio.Task | None = None


def video_id(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.").removeprefix("m.").removeprefix("music.")
    if host == "youtu.be":
        return parts.path.strip("/")
    return parse_qs(parts.query).get("v", [""])[0] if host == "youtube.com" and parts.path == "/watch" else ""


def in_firefox() -> bool:
    return SETTINGS["youtube"] == "firefox" and place.program("firefox") is not None


async def show(url: str) -> None:
    """Open one video where it can play to its end."""
    where = SETTINGS["youtube"]
    if where == "his":
        return machine.open_with_default(url)
    else:
        PROFILE.mkdir(parents=True, exist_ok=True, mode=0o700)
        (PROFILE / "user.js").write_text(_PREFS + os.environ.get("JINN_FIREFOX_PREFS", ""), "utf-8")  # the tests turn the sound off
        # The same profile twice is one window: a second call opens the new video in it.
        command = [place.program("firefox") or "firefox", "--profile", str(PROFILE), url]
    await asyncio.create_subprocess_exec(*command, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL, **machine.OWN_GROUP)


def _bare(title: str) -> str:
    return re.sub(r"\W+", "", title.casefold().removesuffix(" - youtube"))


async def _playing(title: str, before: dict[str, str], seconds: float) -> dict | None:
    """The player that really plays it, once its clock moves."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for player in await media.players():
            same = SequenceMatcher(None, _bare(title), _bare(player["title"])).ratio() > 0.86 if title else player["name"] not in before or player["title"] != before[player["name"]]
            if player["status"] == "Playing" and player["position"] > 0.3 and same:
                return player
        await asyncio.sleep(0.5)
    return None


async def _watch(name: str, title: str) -> None:
    """If it stops long before its end without anybody asking, say so instead of leaving him with an error."""
    before = 0.0
    try:
        for _ in range(60):
            await asyncio.sleep(3)
            now = next((p for p in await media.players() if p["name"] == name), None)
            if now is None or now["title"] != title or now["status"] == "Paused":
                return  # he closed it, went on or paused it
            if now["status"] == "Stopped" and 5 < before < (now["length"] or 1e9) - 8:
                NEWS.append({
                    "bn": f"“{title[:60]}” {before:.0f} সেকেন্ডে নিজে থেকে থেমে গেছে। “আবার চালাও” বললে আমি আবার খুলব।",
                    "en": f"“{title[:60]}” stopped by itself after {before:.0f} seconds. Say “play it again” and I open it once more.",
                })
                return
            before = now["position"] or before
    except (ToolError, OSError):
        return


async def play(url: str, title: str) -> Result:
    global _watching
    playing = await media.players()
    before = {player["name"]: player["title"] for player in playing}
    for player in playing:  # one song at a time
        if player["status"] == "Playing":
            await media.tell(player["name"], "Pause")
    old = [w.id for w in await _windows()]
    first = not PROFILE.is_dir()  # Firefox sets itself up the first time, which takes a while
    await show(url)
    now = await _playing(title, before, 50 if first else 25)
    for window in reversed(await _windows()):
        if "firefox" in window.app and (window.id not in old or (title and title[:20] in window.title)):
            await DESKTOP.do("front", window)
            break
    if not now:
        return Result(f"“{title}” is open in the video window, but nothing reports yet that it plays. Tell him in one short sentence that it is open but you cannot confirm that it plays.", title="Opened, not yet playing", items=[title], ok=False)
    if _watching:
        _watching.cancel()
    _watching = asyncio.create_task(_watch(now["name"], now["title"]))
    return Result(f"“{now['title']}” is playing now. Say at most three words, he is listening.", title="Playing", items=[now["title"]])


async def _windows() -> list:
    try:
        return await DESKTOP.windows()
    except ToolError:
        return []


async def play_video(files: Files, what: str) -> Result:
    if video_id(what):
        return await play(what, "")
    page = await BROWSER.open(f"https://www.youtube.com/results?search_query={quote_plus(what)}", front=False)
    if page.check:
        raise ToolError("YouTube asks for proof that a human is there. He has to answer that himself in Jinn's browser window")
    found = await BROWSER.wait_for(f"(()=>{{const v={_FIND};return v.length?v:null}})()", 12) or []
    if not found:
        raise ToolError(f"YouTube shows nothing for {what}")
    QUEUE.update(songs=found, at=0)
    result = await play(found[0]["url"], found[0]["title"])
    others = "; ".join(f"{n}. {v['title']} ({v['by']})" for n, v in enumerate(found[1:6], 2))
    result.text += f" It was the first result for “{what}”. If that is not what he meant, the others were: {others}"
    return result


async def step(by: int) -> Result:
    """The next or the previous one of what was found."""
    at = QUEUE["at"] + by
    if not 0 <= at < len(QUEUE["songs"]):
        raise ToolError("There is no other song in the list. Say what to play")
    QUEUE["at"] = at
    song = QUEUE["songs"][at]
    return await play(song["url"], song["title"])


async def again() -> Result:
    if QUEUE["at"] < 0:
        raise ToolError("Nothing was played yet")
    song = QUEUE["songs"][QUEUE["at"]]
    return await play(song["url"], song["title"])


TOOLS["play_video"] = Tool(
    "play_video", "Find a song or a long video on YouTube and play it at once, in the window that plays to the end. Give the name, the singer and any other word he said, or an address. Not for shorts",
    {"what": "the song or video, for example “Hoor Hindi Medium”"}, play_video, "Finding the song",
)  # fmt: skip
