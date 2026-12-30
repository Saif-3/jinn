"""The small Jinn: a bar, or only a dot of light, that is never in the way.

30 Dec 2026, Saif: "jinn er small window te flexibility thaka chai, screen e ki ache seta dekhar somoy jono o badha na hoye
thake". Until then the bar stood at the top in the middle, over the tabs of his browser, also in the pictures that Jinn took to
look at his screen. Now
- it goes to any edge or corner by a word or by hand, and grows from there into the screen, never out of it;
- it can become a dot, and opens by itself when it has to ask something;
- it fades while nobody needs it, and is not in the picture when Jinn looks at the screen;
- when Jinn clicks or points at something that lies under it, it steps aside first and comes back afterwards.
Where it lies is known to the window itself (desktop.py); this file says where it shall go.
"""

from __future__ import annotations

import asyncio
import re
import unicodedata

from .self import INSIDE
from .system import door
from .tools import TOOLS, Files, Result, Tool, ToolError

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
SPOTS = {
    "top": ("উপরে মাঝখানে", "at the top"), "top left": ("উপরের বাঁ কোণায়", "in the top left corner"), "top right": ("উপরের ডান কোণায়", "in the top right corner"), "left": ("বাঁ পাশে", "at the left edge"), "right": ("ডান পাশে", "at the right edge"),
    "bottom": ("নিচে মাঝখানে", "at the bottom"), "bottom left": ("নিচের বাঁ কোণায়", "in the bottom left corner"), "bottom right": ("নিচের ডান কোণায়", "in the bottom right corner"),
}  # fmt: skip
OTHER = {"dot": ("শুধু আলোর বিন্দু হয়ে আছি। চাপলে আবার বার হব।", "I am only a dot now. Press it and I am the bar again."), "bar": ("আবার বার হয়েছি।", "I am the bar again."), "aside": ("সরে গেছি।", "I am out of your way.")}

_UP, _DOWN = r"(?:top|upper|up|উপরে?র?|ওপরে?র?|upore?r?|opore?r?)", r"(?:bottom|lower|down|নিচে?র?|নীচে?র?|niche?r?)"
_LEFT, _RIGHT = r"(?:left|বাম|বামে|বাঁ|বাঁয়ে|বামের|bame?r?|baye)", r"(?:right|ডান|ডানে|ডানের|dane?r?|daan)"
_WHO = r"(?:(?:jinn|জিন|please|ok|now|তুমি|tumi|এখন|ekhon|একটু|ektu|you|yourself|নিজে|নিজেকে)(?:কে|ke)?[, ]+)*"
_GO = r"(?:go|move|stay|stand|sit|come|be|jump|put yourself|get)?(?: ?(?:over|down|up))?(?: ?(?:to|at|in|on|into))?(?: the| my)?"
_EDGE = r"(?: ?(?:corner|side|edge|part|middle|center|centre|of the screen|of my screen|কোণায়|কোণে|কোনায়|পাশে|দিকে|সাইডে|মাঝখানে|kona(?:y|te|i)?|kone|pashe|dike|side ?e))*"
_END = r"(?: ?(?:যাও|থাকো|থাক|সরো|সরে যাও|সরে থাকো|সরাও|চলে যাও|বসো|jao|thako|thak|soro|sore jao|chole jao|please|now))*"
_SPOT = re.compile(_nfc(rf"(?i)\W*{_WHO}(?P<go>{_GO}) ?(?:(?P<v>{_UP}|{_DOWN})(?:[ -]?(?P<h>{_LEFT}|{_RIGHT}))?|(?P<h2>{_LEFT}|{_RIGHT})(?:[ -]?(?P<v2>{_UP}|{_DOWN}))?){_EDGE}(?P<end>{_END})\W*"))
_DOT = re.compile(_nfc(rf"(?i)\W*{_WHO}(?:(?:be|become|turn into|go|get)(?: only| just)? (?:a |the )?(?:dot|ball|orb|tiny|smallest)|even smaller|tiny|(?:ডট|বিন্দু|বল|গোল)(?: হয়ে)?(?: ?(?:যাও|থাকো|হও))+|(?:একদম|আরও?|আরো) ছোট(?: হয়ে)? ?(?:হও|যাও|থাকো)|(?:dot|bindu)(?: hoye)? ?(?:jao|thako|hou|hoo?)|(?:ekdom|aro|arro) (?:choto|small)(?: hoye)? ?(?:jao|hou|hoo?|thako))\W*"))
_BAR = re.compile(_nfc(rf"(?i)\W*{_WHO}(?:(?:be|become|show)(?: the| a)? bar(?: again)?|বার (?:হও|হয়ে যাও)|(?:abar )?bar (?:hou|hoye jao))\W*"))
_ASIDE = re.compile(_nfc(
    rf"(?i)\W*{_WHO}(?:(?:get|go|step|move) (?:out of (?:the|my) way|aside|away)|you(?:'re| are) in (?:the|my) way|do ?n[o']?t (?:cover|block)(?: the| my| it)*(?: screen| view)?|(?:সামনে থেকে |সামনে |এখান থেকে |স্ক্রিন থেকে )?(?:সরো|সরে যাও|সরে দাঁড়াও|সরে বসো|সরে থাকো)|(?:স্ক্রিন|সামনেটা) (?:ঢেকে|আটকে) (?:রেখেছ|রেখেছো|আছো|রাখছো)|(?:samne theke |samne |ekhan theke |screen theke )?(?:soro|sore jao|sore darao|sore thako))\W*"
))  # fmt: skip


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“নিচের ডান কোণায় যাও”, “get out of my way”, “ডট হও”: only while Jinn is the small bar."""
    said = " ".join(_nfc(text).split())
    if not INSIDE["small"] or len(said) > 70:
        return None
    for rule, where in ((_DOT, "dot"), (_BAR, "bar"), (_ASIDE, "aside")):
        if rule.fullmatch(said):
            return "small_window", {"where": where}, ("", "")
    if (m := _SPOT.fullmatch(said)) and ((m["go"] or "").strip() or (m["end"] or "").strip() or re.search(_nfc(r"corner|কোণ|কোন|kon"), said)):
        high, side = m["v"] or m["v2"] or "", m["h"] or m["h2"] or ""
        if re.fullmatch(_nfc(r"(?i)\W*(?:jinn[, ]+)?(?:go |move )?(?:up|down|নিচে যাও|উপরে যাও|niche jao|upore jao)\W*"), said):
            return None  # that means the page he reads
        parts = [w for w, rule in (("top", _UP), ("bottom", _DOWN), ("left", _LEFT), ("right", _RIGHT)) if (high and re.fullmatch(_nfc(rf"(?i){rule}"), high)) or (side and re.fullmatch(_nfc(rf"(?i){rule}"), side))]
        return "small_window", {"where": " ".join(parts)}, ("", "")
    return None


async def small_window(files: Files, where: str) -> Result:
    """Sends the small Jinn to an edge or a corner, makes it a dot or the bar, or lets it step aside."""
    if not INSIDE["small"]:
        raise ToolError("Jinn fills the screen now. It becomes the small bar with visit small")
    want = " ".join(re.sub(r"[^a-z ]+", " ", where.lower()).split())
    want = {"left top": "top left", "right top": "top right", "left bottom": "bottom left", "right bottom": "bottom right", "out of the way": "aside", "away": "aside", "tiny": "dot", "orb": "dot", "up": "top", "down": "bottom"}.get(want, want)
    if want not in SPOTS and want not in OTHER:
        raise ToolError(f"Say one of: {', '.join([*SPOTS, *OTHER])}")
    if not await asyncio.to_thread(door.knock, {"what": "park", "to": want}):
        raise ToolError("Jinn runs in an ordinary browser window now, and that one cannot be moved from here")
    return Result(f"The small Jinn is {'a dot' if want == 'dot' else 'the bar' if want == 'bar' else 'out of his way' if want == 'aside' else SPOTS[want][1]} now.", title="The small Jinn", items=[want])


def say(result: Result, bengali: bool) -> str:
    where = result.items[0]
    if where in OTHER:
        return OTHER[where][0 if bengali else 1]
    return f"{SPOTS[where][0]} চলে এসেছি।" if bengali else f"I am {SPOTS[where][1]} now."


async def out_of(box: tuple[float, float, float, float]) -> None:
    """Something under this place of the screen (in its own pixels) is to be clicked or shown: the bar steps aside if it lies there."""
    if INSIDE["small"] and await asyncio.to_thread(door.knock, {"what": "clear", "box": list(box)}):
        await asyncio.sleep(0.25)


def nearest(x: float, y: float, wide: float, tall: float) -> str:
    """The place nearest to where he let go of it: x and y are the middle of the bar, in parts of the screen."""
    across, high = x / max(1.0, wide), y / max(1.0, tall)
    side = "left" if across < 0.3 else "right" if across > 0.7 else ""
    edge = "top" if high < 0.36 else "bottom" if high > 0.64 else ""
    return f"{edge} {side}".strip() or ("top" if high < 0.5 else "bottom")


async def settle(region: list[float], screen: list[float], longest: float = 25) -> str:
    """After he has dragged it by hand: when it lies still, it goes to the edge or corner that is nearest.
    region: where the bar lies in its window; screen: how large the screen is. Both are told by the page."""
    from .windows import DESKTOP

    last, still, mine = None, 0, None
    for _ in range(int(longest / 0.35)):
        await asyncio.sleep(0.35)
        mine = next((w for w in await DESKTOP.windows() if w.app == "jinn" and w.title.startswith("Jinn bar")), None)
        if mine is None:
            return ""
        still, last = (still + 1, last) if (mine.x, mine.y) == last else (0, (mine.x, mine.y))
        if still >= 2:
            break
    spot = nearest(mine.x + region[0] + region[2] / 2, mine.y + region[1] + region[3] / 2, *screen)
    await asyncio.to_thread(door.knock, {"what": "park", "to": spot})
    return spot


class Unseen:
    """While a picture of the screen is taken the bar is not in it: what lies under it can be read."""

    async def __aenter__(self) -> None:
        self.on = bool(INSIDE["small"]) and await asyncio.to_thread(door.knock, {"what": "veil", "on": True})
        if self.on:
            await asyncio.sleep(0.13)

    async def __aexit__(self, *_: object) -> None:
        if self.on:
            await asyncio.to_thread(door.knock, {"what": "veil", "on": False})


TOOLS["small_window"] = Tool(
    "small_window",
    "Move your own small bar on his desktop, so that it does not cover what he looks at: to an edge or corner, into a dot, back to the bar, or simply aside. Only while you are the small bar",
    {"where": f"one of {', '.join([*SPOTS, *OTHER])}"}, small_window, "Making room",
)  # fmt: skip
