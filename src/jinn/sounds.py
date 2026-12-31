"""What is it that sounds now? Out of what is known for certain: Jinn's own bell, the players, and what the computer sends to the loudspeaker.

31 Dec 2026, 21:52: the reminder of five minutes rang, on time. Saif asked whether the five minutes were over, and Live said “not yet”. He asked
what made the sound, and Jinn said that nothing was playing. So he had Jinn restarted to be rid of a sound that was Jinn's own bell.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import time
import unicodedata
from datetime import datetime

from . import media
from .agenda import AGENDA, spoken
from .tools import TOOLS, Files, Result, Tool

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_S = r"(?:sound|noise|music|audio|awaj|awaaj|shobdo|sobdo|শব্দ|আওয়াজ|সাউন্ড|বাজনা)"
_ASKS = re.compile(_nfc(
    rf"(?i)^(?=.{{6,150}}$).*(?:\b(?:what|where|which|who|check|find)\b.{{0,50}}\b(?:making|producing|playing|causing|is|coming|comes|source)\b.{{0,40}}\b{_S}\b|\bwhere\b.{{0,30}}\b{_S}\b.{{0,20}}\b(?:from|coming)\b"
    rf"|{_S}\S*.{{0,24}}(?:কোথা|কোথায়|কোত্থেকে|কিসের|কে |কেন|kothaw?|kotha|kothay|kiser|keno|kise)|(?:কোথা|কোথায়|কিসের|কোন|kotha\w*|kiser|kon)\S*.{{0,24}}{_S})"
))  # fmt: skip
# “has it been five minutes?”, “is the reminder over?”: said to Live, which has no clock and answered out of nothing.
_TIME = re.compile(_nfc(
    r"(?i)(?:মিনিট|ঘণ্টা|সময়|টাইম|minit|minute|ghonta|somoy|time).{0,22}(?:হয়ে গে|হয়ে গি|হয়েছে|হইছে|শেষ|বাকি|hoye g[ei]|hoyeche|hoise|shesh|baki)|(?:কতক্ষণ|কত মিনিট|koto ?kh?[ou]n).{0,14}(?:বাকি|আছে|baki|ache)"
    r"|(?:রিমাইন্ডার|টাইমার|অ্যালার্ম|reminder|timer|alarm)\S*.{0,40}(?:\?|কখন|কত|বাকি|বাজ|হয়েছে|শেষ|left|over|when|remaining|ring|kokhon|koto|baki|baje|bajlo)|\b(?:has it been|are the|is the) .{0,24}\b(?:minutes?|time)\b.{0,16}(?:\?|over|up|passed)"
))  # fmt: skip


def rings() -> list[dict]:
    return [r for r in AGENDA.open() if r["state"] == "rings"]


def clock(text: str) -> str:
    """The truth about his alarms for one who has no clock. Empty when he did not ask, or nothing is set and nothing rang lately."""
    if not _TIME.search(_nfc(text)):
        return ""
    now = time.time()
    if on := rings():
        return f"his {on[0]['kind']} “{on[0]['text'] or 'without a name'}” was due at {spoken(datetime.fromtimestamp(on[0]['at']), False)}; that time is over and it is RINGING NOW: the bell he hears is yours"
    if first := min((r for r in AGENDA.open() if r["at"] and r["at"] > now), key=lambda r: r["at"], default=None):
        left = round(first["at"] - now)
        return f"his {first['kind']} “{first['text'] or 'without a name'}” is not over yet: {left // 60} minutes and {left % 60} seconds are left, until {spoken(datetime.fromtimestamp(first['at']), False)}"
    if gone := max((r for r in AGENDA.rows() if r["at"] and 0 <= now - r["at"] < 3600 and r["state"] == "done"), key=lambda r: r["at"], default=None):
        return f"his {gone['kind']} “{gone['text'] or 'without a name'}” was due at {spoken(datetime.fromtimestamp(gone['at']), False)} and is over"
    return ""


async def _streams() -> list[str]:
    """Programs that send sound to the loudspeaker right now, also those without a player's buttons."""
    if not shutil.which("pactl"):
        return []
    try:
        process = await asyncio.create_subprocess_exec("pactl", "-f", "json", "list", "sink-inputs", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        out, _ = await asyncio.wait_for(process.communicate(), 4)
        rows = json.loads(out.decode("utf-8", "replace") or "[]")
    except (OSError, ValueError, asyncio.TimeoutError):
        return []
    found = []
    for r in rows if isinstance(rows, list) else []:
        about = r.get("properties") or {}
        if not r.get("corked") and not r.get("mute"):
            name, what = str(about.get("application.name") or about.get("application.process.binary") or "a program"), str(about.get("media.name") or "")
            found.append(f"{name}: {what}" if what and what.casefold() not in ("playback", "audio stream", "audiostream", name.casefold()) else name)
    return list(dict.fromkeys(found))[:6]


async def what_sounds(files: Files) -> Result:
    on, playing, streams = rings(), [p for p in await media.players() if p["status"] == "Playing"], await _streams()
    items = [f"bell|{r['kind']}|{r['text']}" for r in on] + [f"player|{p.get('title') or p['name']}" for p in playing] + [f"stream|{s}" for s in streams]
    lines = [f"Your own bell: his {r['kind']} “{r['text'] or 'without a name'}” of {spoken(datetime.fromtimestamp(r['at']), False)} is ringing" for r in on] + [f"Playing: {p.get('title')} ({p['name'].rsplit('.', 1)[-1]})" for p in playing] + [f"Sends sound to the loudspeaker: {s}" for s in streams]
    if not lines:
        return Result("Right now no program sends sound to the loudspeaker, no player plays, and none of your bells rings. What he heard has stopped, or it comes from another device. Say exactly that and guess nothing.", title="Nothing sounds", items=[])
    return Result("What sounds now:\n" + "\n".join(lines) + "\nName it, and offer to stop it.", title="What sounds now", items=items)


def say(result: Result, bengali: bool) -> str:
    if not result.items:
        return "এই মুহূর্তে কোনো প্রোগ্রাম শব্দ করছে না, আমার কোনো ঘণ্টাও বাজছে না।" if bengali else "Right now no program makes a sound, and none of my bells rings."
    first = result.items[0].split("|")
    if first[0] == "bell":
        kind = {"reminder": "রিমাইন্ডার", "timer": "টাইমার", "alarm": "অ্যালার্ম", "task": "কাজের সময়"}.get(first[1], first[1]) if bengali else first[1]
        name = f" “{first[2]}”" if first[2] else ""
        return f"এটা আমারই ঘণ্টা: আপনার {kind}{name} বাজছে। “থামো” বললে থামাব।" if bengali else f"That is my own bell: your {kind}{name} is ringing. Say “stop” and I stop it."
    names = "; ".join(dict.fromkeys(i.split("|", 1)[1] for i in result.items if i.startswith("player") or not any(x.startswith("player") for x in result.items)))
    return f"শব্দটা আসছে এখান থেকে: {names}। থামাব?" if bengali else f"The sound comes from: {names}. Shall I stop it?"


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    said = _nfc(text).strip()
    return ("what_sounds", {}, ("", "")) if _ASKS.match(said) and not re.search(_nfc(r"(?i)\b(?:play|make|set|turn|volume|download|song named|wake)\b|চালাও|বানাও|কমাও|বাড়াও|ছিল|hoccilo|chilo|peyechi|হয়েছিল|হচ্ছিল"), said) else None


TOOLS["what_sounds"] = Tool("what_sounds", "What makes the sound that he hears now: your own ringing alarm or reminder, a player, or any program at the loudspeaker. For “where does this sound come from”, “what is playing in the background”", {}, what_sounds, "Listening for what sounds")
