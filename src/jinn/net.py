"""Is the internet there? Known at once, said once, and never guessed.

31 Dec 2026, Saif: “now and then the network fails. When it really fails, arrange that it is said.” Until then an answer was only
slower or came from the small brain, Live fell silent for a while, and nobody told him why. Now a tiny knock at two well-known
addresses every few seconds tells what is the matter: no Wi-Fi at all, Wi-Fi without internet, only the names cannot be looked
up, or a line that is very slow. The page shows it as long as it lasts and says it once; Live hands over to the ears of this
computer and takes the talk back when the line returns. Nothing about him is sent: a line is opened and closed again.
"""

from __future__ import annotations

import asyncio
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

from .journal import JOURNAL
from .system import place
from .tools import TOOLS, Files, Result, Tool

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
DOORS = (("1.1.1.1", 443), ("8.8.8.8", 443), ("9.9.9.9", 443))  # by number, so that a broken look-up of names is told apart
NAME = "integrate.api.nvidia.com"
SLOW = 2.0  # seconds until a line is open; usually it is a twentieth of one
STATE: dict[str, Any] = {"now": "up", "seq": 0, "since": time.time(), "lasted": 0.0}
_turn: asyncio.Event | None = None
_look: asyncio.Event | None = None

SAYS = {  # what is the matter, and what still works
    "no_link": ("ওয়াইফাই বা নেটওয়ার্ক সংযোগ নেই। নেট ফেরা পর্যন্ত আমি ল্যাপটপের ব্রেইন দিয়ে চলছি।", "There is no Wi-Fi or network. Until it is back I go on with the brain on this laptop."),
    "no_internet": ("ওয়াইফাই আছে, কিন্তু ইন্টারনেট কাজ করছে না। নেট ফেরা পর্যন্ত আমি ল্যাপটপের ব্রেইন দিয়ে চলছি।", "The Wi-Fi is there, but the internet has failed. Until it is back I go on with the brain on this laptop."),
    "no_names": ("ইন্টারনেটের একটা অংশ কাজ করছে না: ওয়েবসাইটের ঠিকানা খুঁজে পাওয়া যাচ্ছে না (DNS)। আপাতত ল্যাপটপের ব্রেইন দিয়ে চলছি।", "Part of the internet has failed: the addresses of websites cannot be looked up (DNS). For now I go on with the brain on this laptop."),
    "slow": ("ইন্টারনেট এখন খুব ধীর, তাই উত্তর আসতে দেরি হতে পারে।", "The internet is very slow now, so answers may take longer."),
    "up": ("নেটওয়ার্ক ফিরেছে।", "The network is back."),
}
SHORT = {"no_link": ("নেটওয়ার্ক নেই", "No network"), "no_internet": ("ইন্টারনেট নেই", "No internet"), "no_names": ("ইন্টারনেটে সমস্যা (DNS)", "Internet trouble (DNS)"), "slow": ("ইন্টারনেট খুব ধীর", "Very slow internet"), "up": ("নেটওয়ার্ক ফিরেছে", "The network is back")}


def down() -> bool:
    return STATE["now"] in ("no_link", "no_internet", "no_names")


def _has_link() -> bool:
    """Is there a way out of this computer at all? Read from the system, nothing is sent."""
    if place.WINDOWS:
        return True  # there the knock itself tells it
    for file, none in (("/proc/net/route", "00000000"), ("/proc/net/ipv6_route", "0" * 32)):
        try:
            rows = [line.split() for line in Path(file).read_text("utf-8").splitlines()]
        except OSError:
            return True
        if file.endswith("/route") and any(len(r) > 1 and r[1] == none for r in rows[1:]):
            return True
        if file.endswith("ipv6_route") and any(len(r) > 9 and r[0] == none and r[1] == "00" and r[9] != "lo" for r in rows):
            return True
    return False


async def _knock(host: str, port: int) -> float:
    began = time.monotonic()
    _, line = await asyncio.wait_for(asyncio.open_connection(host, port), 4)
    line.close()
    return time.monotonic() - began


async def look() -> str:
    """What is the matter with the line at this moment."""
    if not await asyncio.to_thread(_has_link):
        return "no_link"
    knocks = [asyncio.ensure_future(_knock(*door)) for door in DOORS]
    took = None
    try:
        for one in asyncio.as_completed(knocks):
            try:
                took = await one
                break
            except (OSError, asyncio.TimeoutError):
                continue
    finally:
        for one in knocks:
            one.cancel()
        await asyncio.gather(*knocks, return_exceptions=True)
    if took is None:
        return "no_internet"
    try:
        await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(NAME, 443), 4)
    except (OSError, asyncio.TimeoutError):
        return "no_names"
    return "slow" if took > SLOW else "up"


def turned(state: str) -> bool:
    """Notes a change, and wakes whoever waits for one."""
    if state == STATE["now"]:
        return False
    now = time.time()
    STATE.update(before=STATE["now"], lasted=now - STATE["since"], now=state, since=now, seq=STATE["seq"] + 1)
    JOURNAL.add("net", what=state, before=STATE["before"], lasted=round(STATE["lasted"]))
    if _turn:
        _turn.set()
        _turn.clear()
    return True


def nudge() -> None:
    """Something online has just failed: look now, not in ten seconds."""
    if _look:
        _look.set()


async def watch() -> None:
    global _turn, _look
    _turn, _look = asyncio.Event(), asyncio.Event()
    while True:
        try:
            state = await look()
            if state != STATE["now"]:  # one lost knock is no failure: it is looked at twice, and a slow line three times
                for _ in range(2 if state == "slow" else 1):
                    await asyncio.sleep(1.2)
                    if (again := await look()) != state:
                        state = again if again == "up" else STATE["now"]
                        break
                turned(state)
        except Exception as exc:  # looking after the line must never end  # noqa: BLE001
            print(f"Jinn: the network could not be looked at: {type(exc).__name__}", flush=True)
        try:
            await asyncio.wait_for(_look.wait(), 10 if STATE["now"] == "up" else 4)
        except asyncio.TimeoutError:
            pass
        _look.clear()


async def told(seen: int, longest: float = 25) -> dict[str, Any]:
    """For the page: answers as soon as something has changed since it was told last."""
    if seen == STATE["seq"] and _turn:
        try:
            await asyncio.wait_for(_turn.wait(), longest)
        except asyncio.TimeoutError:
            pass
    now = STATE["now"]
    return {"now": now, "seq": STATE["seq"], "down": down(), "since": STATE["since"], "lasted": round(STATE["lasted"]), "short": SHORT[now], "say": SAYS[now]}


_OUTSIDE = {"web_search", "read_page", "weather", "research", "download_file", "download_picture", "play_video", "news", "open_website", "search_in_browser", "send_message", "ask_master", "run_workflow", "stock_price", "translate_page"}


def because(work: list, reply: str, bengali: bool) -> str:
    """A step that needs the internet failed while the internet was away: then that is the reason, and he hears it."""
    if not down() or re.search(_nfc(r"(?i)ইন্টারনেট|নেটওয়ার্ক|ওয়াইফাই|\bnet\b|নেট নেই|internet|network|wi-?fi"), reply):
        return ""
    if not any(call.name in _OUTSIDE and not result.ok for _, _, results in work for call, result in results):
        return ""
    return "\n\nকারণ: এখন ইন্টারনেট নেই। নেট ফিরলে আমি বলব, তখন আবার বলবেন।" if bengali else "\n\nThe reason: the internet is away now. I tell you when it is back; then ask me again."


async def network_status(files: Files) -> Result:
    """Is the internet there now, and how often was it away today."""
    turned(await look())
    today = [e for e in JOURNAL.events(24) if e.get("kind") == "net"]
    fails = [e for e in today if e.get("what") in ("no_link", "no_internet", "no_names")]
    away = sum(int(e.get("lasted") or 0) for e in today if e.get("before") in ("no_link", "no_internet", "no_names"))
    now = STATE["now"]
    return Result(f"Looked at this moment: {'the internet works' if now == 'up' else SAYS[now][1]} In the last 24 hours it failed {len(fails)} times, {round(away / 60)} minutes together.", title="Network", items=[now, str(len(fails)), str(round(away / 60))], ok=True)


_ASKS = re.compile(
    _nfc(
        r"(?i)^\W*(?:(?:jinn|জিন|এখন|please|check|দেখো(?: তো)?|is|does|do we have|do i have|what is|how is|tell me)[, ]+)*(?:the |my |আমার )?(?:internet|network|net|wi-?fi|connection|ইন্টারনেট|নেটওয়ার্ক|নেট|ওয়াইফাই)(?: ?এর|টা|ের)?(?: ?(?:connection|status|কানেকশন|সংযোগ|অবস্থা))?(?:টা)?"
        r"(?: (?:is|working|work|there|up|down|ok|okay|fine|good|now|status|problem|failed|or not|কি|কী|এখন|ঠিক|আছে|নেই|কাজ করছে|করছে|চলছে|গেছে|ফেল করেছে|কেমন|সমস্যা|না|নাকি|কিনা|বলো|চেক করো|দেখো))*\W*$"
    )
)


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    said = " ".join(_nfc(text).split())
    if len(said) > 80 or not _ASKS.match(said) or re.fullmatch(_nfc(r"(?i)\W*(?:the |my )?(?:internet|network|net|wi-?fi|ইন্টারনেট|নেটওয়ার্ক|নেট|ওয়াইফাই)\W*"), said):
        return None
    return "network_status", {}, ("", "")


def say(result: Result, bengali: bool) -> str:
    now, fails, minutes = (result.items + ["up", "0", "0"])[:3]
    first = ("ইন্টারনেট ঠিক আছে।" if bengali else "The internet works.") if now == "up" else SAYS[now][0 if bengali else 1]
    if int(fails):
        first += f" গত ২৪ ঘণ্টায় {fails} বার গেছে, মোট {minutes} মিনিট।".translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) if bengali else f" It failed {fails} times in the last 24 hours, {minutes} minutes together."
    return first


TOOLS["network_status"] = Tool("network_status", "Whether the internet and the Wi-Fi work at this moment, what exactly is wrong, and how often they failed today. For “is the net there”, “why is it slow”, “did the network fail”", {}, network_status, "Looking at the network")
