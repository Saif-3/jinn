"""Windows laid out as he says, on his desktop and inside Jinn: two, three, four side by side, measured by itself.

30 Dec 2026, Saif: “jinn er moddhe window icche moto sajai rakha jacche na, pasha pashi 2 ta ba 3 ta ba 4 ta window rakhte
bolle rakhte parche na. Auto measure hoye jawa uchit. Jinn k nijer ui bujhte parar puro khomota diba, sathe amader os er o.”
What had happened: the brain pressed Super+Left and then Super+Right, both on the one window in front, and said that two of
them stood side by side. Nobody had looked.

So here nothing is pressed. Every window that he names is found (or opened), the free part of the screen is measured, each
one gets its box, and then the real places are read again from the desktop itself. A window that cannot be as narrow as its
share gets more, and the others give way. Only what was read afterwards is told.
"""

from __future__ import annotations

import asyncio
import math
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from . import onscreen, panes, tools
from .self import INSIDE
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP, Window

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
Box = tuple[float, float, float, float]  # x, y, width, height, in parts of the free room
SLIM = 520  # narrower than this a program is hard to use: then they stand in two rows
MANAGER = re.compile(r"(?i)dolphin|nautilus|nemo|thunar|pcmanfm|explorer|finder")
_LIST = ("web", "folder", "file", "pictures", "code", "scribe", "lu", "tree", "report", "terminal")  # the windows inside Jinn that can be laid out


# ── How the room is shared ────────────────────────────────────────────────


def even(n: int, wide: float = 1920, how: str = "") -> tuple[list[Box], str]:
    """The boxes for n windows, and in which way they stand. Side by side as long as each stays wide enough to be used."""
    if n < 1:
        return [], ""
    if how in ("columns", "") and (n < 3 or wide / n >= SLIM):
        return [(i / n, 0, 1 / n, 1) for i in range(n)], "columns"
    if how == "rows":
        return [(0, i / n, 1, 1 / n) for i in range(n)], "rows"
    if how == "main" or how == "" and n == 3:
        rest = n - 1
        return [(0, 0, 1 if not rest else 0.5 if n == 3 and not how else 0.6, 1)] + [(w0 := 0.5 if n == 3 and not how else 0.6, i / rest, 1 - w0, 1 / rest) for i in range(rest)], "main"
    across = math.ceil(math.sqrt(n))
    down, boxes = math.ceil(n / across), []
    for row in range(down):
        here = min(across, n - row * across)
        boxes += [(i / here, row / down, 1 / here, 1 / down) for i in range(here)]
    return boxes, "grid"


_SPOTS: dict[str, Box] = {
    "left": (0, 0, 0.5, 1), "right": (0.5, 0, 0.5, 1), "top": (0, 0, 1, 0.5), "bottom": (0, 0.5, 1, 0.5), "top left": (0, 0, 0.5, 0.5), "top right": (0.5, 0, 0.5, 0.5),
    "bottom left": (0, 0.5, 0.5, 0.5), "bottom right": (0.5, 0.5, 0.5, 0.5), "middle": (0.25, 0, 0.5, 1), "whole": (0, 0, 1, 1),
}  # fmt: skip


def _over(a: Box, b: Box, slack: float = 0.01) -> bool:
    return a[0] + a[2] > b[0] + slack and b[0] + b[2] > a[0] + slack and a[1] + a[3] > b[1] + slack and b[1] + b[3] > a[1] + slack


def placed(spots: list[str]) -> list[Box]:
    """Boxes for the places that he named; the windows without one share what is left. None of them lies over another."""
    said = [s if s in _SPOTS else "" for s in spots]
    boxes: list[Box | None] = [_SPOTS.get(s) for s in said]
    named = set(filter(None, said))
    if "middle" in named and named & {"left", "right"}:  # three beside each other
        third = {"left": (0, 0, 1 / 3, 1), "middle": (1 / 3, 0, 1 / 3, 1), "right": (2 / 3, 0, 1 / 3, 1)}
        boxes = [third.get(s, b) for s, b in zip(said, boxes)]
    elif named & {"left", "right"} and (flat := named & {"top", "bottom"}):  # “one at the bottom, two above it”
        y, h = (0, 0.5) if flat == {"bottom"} else (0.5, 0.5) if flat == {"top"} else (1 / 3, 1 / 3)
        boxes = [(b[0], y, b[2], h) if b and s in ("left", "right") else (0, 0 if s == "top" else 2 / 3, 1, 1 / 3) if b and len(flat) == 2 and s in flat else b for s, b in zip(said, boxes)]
    elif "left" in named and "right" not in named and named & {"top right", "bottom right"} or "right" in named and "left" not in named and named & {"top left", "bottom left"}:
        pass  # one large at the side, the others stacked beside it: that fits as it is
    for spot in named:  # two for the same place share it
        same = [i for i, s in enumerate(said) if s == spot]
        if len(same) > 1:
            x, y, w, h = boxes[same[0]]  # type: ignore[misc]
            for n, i in enumerate(same):
                boxes[i] = (x, y + h * n / len(same), w, h / len(same)) if h >= w else (x + w * n / len(same), y, w / len(same), h)
    free = [i for i, b in enumerate(boxes) if b is None]
    if free:
        taken = [b for b in boxes if b]
        x0, x1, y0, y1 = 0.0, 1.0, 0.0, 1.0
        for x, y, w, h in taken:
            if h > 0.9:
                x0, x1 = (max(x0, x + w), x1) if x + w / 2 < 0.5 else (x0, min(x1, x))
            elif w > 0.9:
                y0, y1 = (max(y0, y + h), y1) if y + h / 2 < 0.5 else (y0, min(y1, y))
        if x1 - x0 > 0.15 and y1 - y0 > 0.15 and not any(_over((x0, y0, x1 - x0, y1 - y0), b) for b in taken):
            for i, (n, _) in zip(free, enumerate(free)):
                boxes[i] = (x0, y0 + (y1 - y0) * n / len(free), x1 - x0, (y1 - y0) / len(free))
        else:
            return even(len(spots))[0]
    done = [b for b in boxes if b]
    return even(len(spots))[0] if any(_over(a, b) for i, a in enumerate(done) for b in done[i + 1 :]) else done


def room_words(box: Box) -> tuple[str, str]:
    """Where a window stands, in words: “the left half”."""
    x, y, w, h = box
    near = lambda a, b, by=0.045: abs(a - b) <= by  # noqa: E731
    if w > 0.93 and h > 0.9:
        return "পুরো জায়গা জুড়ে", "over the whole room"
    if h > 0.9:
        if near(w, 0.5) and (near(x, 0) or near(x, 0.5)):
            return ("বাঁ দিকের অর্ধেকে", "in the left half") if x < 0.25 else ("ডান দিকের অর্ধেকে", "in the right half")
        if near(w, 1 / 3) and (near(x, 0) or near(x, 1 / 3) or near(x, 2 / 3)):
            return [("বাঁয়ের তিন ভাগের এক ভাগে", "in the left third"), ("মাঝের তিন ভাগের এক ভাগে", "in the middle third"), ("ডানের তিন ভাগের এক ভাগে", "in the right third")][round(x * 3)]
        side = ("বাঁ পাশে", "at the left") if near(x, 0) else ("ডান পাশে", "at the right") if near(x + w, 1) else ("মাঝখানে", "in the middle")
        return f"{side[0]}, {round(w * 100)}% চওড়া", f"{side[1]}, {round(w * 100)}% wide"
    up = ("উপরে", "top") if y + h / 2 < 0.45 else ("নিচে", "bottom") if y + h / 2 > 0.55 else ("মাঝে", "middle")
    if w > 0.93:
        return f"{'উপরের' if up[1] == 'top' else 'নিচের' if up[1] == 'bottom' else 'মাঝের'} অংশে, পুরো চওড়া", f"in the {up[1]} part, over the whole width"
    side = ("বাঁ দিকে", "left") if x + w / 2 < 0.42 else ("ডান দিকে", "right") if x + w / 2 > 0.58 else ("মাঝখানে", "middle")
    if up[1] == "middle" and side[1] == "middle":
        return "মাঝখানে", "in the middle"
    return f"{side[0]} {up[0]}", f"at the {up[1]} {side[1]}"


# ── The windows and their names ───────────────────────────────────────────

_FOLDERS = {
    "Downloads": r"downloads?|ডাউনলোডস?|daunlods?|dawnloads?", "Documents": r"documents?|docs|ডকুমেন্টস?|ডকুমেন্টগুলো", "Pictures": r"pictures?|photos?|পিকচারস?|ছবির|ছবি", "Music": r"music|songs|মিউজিক|গানের",
    "Videos": r"videos?|ভিডিওস?|ভিডিওর", "Desktop": r"desktop(?= folder)|ডেস্কটপ(?= ফোল্ডার)", "home": r"home(?: folder)?|হোম(?: ফোল্ডার)?",
}  # fmt: skip
_PROGRAMS = {
    "brave": r"brave(?: browser)?|ব্রেভ(?: ব্রাউজার)?", "browser": r"browser|ব্রাউজার", "chrome": r"(?:google )?chrome|ক্রোম", "firefox": r"firefox|ফায়ারফক্স", "edge": r"(?:microsoft )?edge", "konsole": r"konsole|কনসোল", "terminal": r"terminal|টার্মিনাল",
    "whatsapp": r"whats ?app|হোয়াটসঅ্যাপ|হোয়াটসঅ্যাপ", "dolphin": r"dolphin|ডলফিন", "kwrite": r"kwrite", "kate": r"kate", "notepad": r"notepad", "code": r"vs ?code|visual studio code", "vlc": r"vlc", "calculator": r"calculator|ক্যালকুলেটর", "telegram": r"telegram|টেলিগ্রাম",
    "discord": r"discord", "spotify": r"spotify", "gimp": r"gimp", "libreoffice": r"libre ?office", "settings": r"system settings", "jinn": r"jinn|জিন(?:কে)?|tomake|তোমাকে|yourself",
    "web": r"web(?: ?page| ?site)?|ওয়েব(?: ?পেজ| ?সাইট)?", "edith": r"edith|এডিথ|ইডিথ", "lu": r"\blu\b|এলইউ", "tree": r"tree|ট্রি", "report": r"report|manual|রিপোর্ট|ম্যানুয়াল",
}  # fmt: skip


def label(window: Window) -> str:
    """Downloads for “Downloads — Dolphin”, otherwise the program."""
    if window.app == "jinn":
        return "Jinn"
    first = re.split(r"\s+[—–-]\s+", window.title)[0].strip()
    return first[:40] if MANAGER.search(window.app) and first else window.program


def named(windows: list[Window]) -> list[str]:
    """A name for each, so that two of the same program can be told apart."""
    names = [label(w) for w in windows]
    return [n if names.count(n) == 1 or not (t := re.split(r"\s+[—–-]\s+", w.title)[0].strip()) else f"{n} “{t[:36]}”" for n, w in zip(names, windows)]


def folder_of(name: str) -> str:
    said = re.sub(_nfc(r"(?i)\s*(?:folder|ফোল্ডার)(?:টা|টি)?$"), "", _nfc(name).strip())
    return next((f for f, rule in _FOLDERS.items() if re.fullmatch(_nfc(rf"(?i)(?:{rule})"), said) or said.casefold() == f.casefold()), "")


def choose(name: str, windows: list[Window]) -> Window | None:
    """The window that he means among those that are not taken yet. A folder is one of the file manager, not a page with that word."""
    from .onscreen import _ALSO_CALLED

    said = re.sub(_nfc(r"(?i)^(?:the|my)\s+|\s+(?:window|windows|program|app|page|উইন্ডো|জানালা)(?:টা)?$"), "", _nfc(name).strip())
    folder = folder_of(said)
    want = re.sub(_nfc(r"(?i)\s*(?:folder|ফোল্ডার)(?:টা|টি)?$"), "", folder or said).casefold().split("/")[-1]
    if not want:
        return None
    managers = [w for w in windows if MANAGER.search(w.app)]
    if hits := [w for w in managers if label(w).casefold() == want or folder == "home" and label(w).casefold() in ("home", "~")]:
        return max(hits, key=lambda w: (w.front, not w.small))
    if folder or re.search(_nfc(r"(?i)folder|ফোল্ডার"), said):
        return None
    if want == "jinn":
        return next((w for w in reversed(windows) if w.app == "jinn"), None)
    others = [w for w in windows if w.app != "jinn"]
    also = {"browser": ("brave", "firefox", "chrom", "edge", "opera"), "terminal": ("konsole", "terminal"), "file manager": ("dolphin", "explorer", "nautilus")}.get(want) or _ALSO_CALLED.get(want, (want,))
    squeeze = lambda t: re.sub(r"[\W_]+", "", _nfc(t).casefold())  # noqa: E731
    for test in (lambda w: any(squeeze(a) in squeeze(f"{w.program} {w.app}") for a in also), lambda w: len(squeeze(want)) > 2 and squeeze(want) in squeeze(w.title)):
        if hits := [w for w in others if test(w)]:
            return next((w for w in hits if w.front), None) or next((w for w in reversed(hits) if not w.small), hits[-1])
    return None


# ── What stands where ─────────────────────────────────────────────────────


@dataclass
class Seen:
    name: str
    box: Box
    front: bool = False
    small: bool = False
    hidden: float = 0.0  # how much of it others cover, 0 to 1
    by: str = ""


def _covered(box: Box, above: list[tuple[str, Box]]) -> tuple[float, str]:
    """How much of a box lies under others: counted on a grid of points."""
    hits, who = 0, {}
    for i in range(24):
        for j in range(16):
            x, y = box[0] + box[2] * (i + 0.5) / 24, box[1] + box[3] * (j + 0.5) / 16
            if one := next((n for n, b in above if b[0] <= x < b[0] + b[2] and b[1] <= y < b[1] + b[3]), None):
                hits, who[one] = hits + 1, who.get(one, 0) + 1
    return hits / 384, max(who, key=who.get) if who else ""  # type: ignore[arg-type]


async def stands() -> list[Seen]:
    """Every window of his desktop with its real place, the one in front first."""
    windows = [w for w in await DESKTOP.windows() if not (w.app == "jinn" and w.title.startswith(("Jinn bar", "Jinn mark", "Card of Jinn")))]
    ax, ay, aw, ah = await DESKTOP.area()
    names, out, above = named(windows), [], []
    for w, name in sorted(zip(windows, names), key=lambda p: (p[0].small, -windows.index(p[0]))):
        box = ((w.x - ax) / aw, (w.y - ay) / ah, w.w / aw, w.h / ah)
        hidden, by = (0.0, "") if w.small else _covered(box, above)
        out.append(Seen(name, box, w.front, w.small, hidden, by))
        if not w.small:
            above.append((name, box))
    return out


def inside_now() -> list[Seen]:
    """The windows inside Jinn, as the page itself has just told them."""
    names = {o.get("key") or o["kind"]: o["name"] or panes.KINDS.get(o["kind"], ("", "", o["kind"]))[2] for o in onscreen.STATE["open"]}
    return [Seen(names.get(w.get("key") or w["kind"], w["kind"]), (w["x"] / 100, w["y"] / 100, w["w"] / 100, w["h"] / 100), n == 0) for n, w in enumerate(onscreen.STATE["windows"])]


def tell(seen: list[Seen], bengali: bool, all_there: bool = False) -> str:
    """The places, read and not guessed."""
    if not seen:
        return "কোনো উইন্ডো খোলা নেই।" if bengali else "No window is open."
    parts = []
    for one in seen[:7]:
        if one.small:
            parts.append(f"{one.name} টাস্কবারে নামানো আছে" if bengali else f"{one.name} is down in the taskbar")
            continue
        bn, en = room_words(one.box)
        more = ""
        if one.hidden > 0.92:
            more = f", কিন্তু {one.by}-এর পেছনে ঢাকা" if bengali else f", but it cannot be seen, {one.by} lies over it"
        elif one.hidden > 0.08:
            more = f", তার {round(one.hidden * 100)}% {one.by} ঢেকে রেখেছে" if bengali else f", {one.by} covers {round(one.hidden * 100)}% of it"
        parts.append(f"{one.name} {bn}{more}" if bengali else f"{one.name} is {en}{more}")
    shown = [s for s in seen if not s.small]
    clear = len(shown) > 1 and all(s.hidden < 0.03 for s in shown)
    end = ("। কেউ কাউকে ঢাকছে না।" if bengali else ". None of them covers another.") if clear else "।" if bengali else "."
    text = (", " if bengali else ", ").join(parts) + end
    return text.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) if bengali else text[:1].upper() + text[1:]


async def where_windows(files: Files, windows: str = "") -> Result:
    """Where the windows stand: measured, never guessed from a picture."""
    names = _names(windows)
    if len(names) == 1 and re.fullmatch(_nfc(r"(?i)(?:all|both|every\w*|these|them|open|all (?:the )?(?:open )?windows|সব(?:গুলো)?|দুটো|দুইটা)"), names[0]):
        names = []
    here = inside_now() if INSIDE["small"] is False else []
    desk = await stands() if INSIDE["small"] is not False or not here or names and any(_find_seen(n, here) is None for n in names) else []
    seen = [*here, *[s for s in desk if not (here and s.name == "Jinn")]]
    missing: list[str] = []
    if names:
        found = [(n, _find_seen(n, seen)) for n in names]
        missing, seen = [n for n, s in found if s is None], [s for _, s in found if s]
    lines = tell(seen, False) if seen or not missing else ""
    from . import rooms

    views = {o["kind"] for o in onscreen.STATE["open"]} if INSIDE["small"] is False else set()
    for n in [n for n in missing if rooms.place_of(n) in rooms.ROOMS]:  # Space, Mind and the others are no windows: they fill Jinn's own
        missing.remove(n)
        lines += f" {rooms.place_of(n).capitalize()} is a view of Jinn's own window, and it is {'open there now, over its whole width' if rooms.place_of(n) in views else 'not open now'}."
    if missing:
        lines += f" Not open anywhere: {', '.join(missing)}."
    return Result(f"Measured this moment{' inside Jinn' if here and not desk else ''}: {lines.strip()} These places are real; say nothing else about where they are.", title="Where they stand", items=[tell(seen, True) if seen or not missing else "", tell(seen, False) if seen or not missing else "", "; ".join(missing)])


def _find_seen(name: str, seen: list[Seen]) -> Seen | None:
    want = (folder_of(name) or re.sub(_nfc(r"(?i)^(?:the|my)\s+|\s+(?:window|folder|উইন্ডো|ফোল্ডার)(?:টা)?$"), "", _nfc(name).strip())).casefold()
    return next((s for s in seen if s.name.casefold() == want), None) or next((s for s in seen if len(want) > 2 and (want in s.name.casefold() or s.name.casefold() in want)), None)


# ── Laying them out ───────────────────────────────────────────────────────

_BEFORE: dict[str, Any] = {"desktop": [], "at": 0}


def _names(said: str) -> list[str]:
    return [n.strip(" .'\"“”") for n in re.split(r"\s*[;,|\n]\s*", said) if n.strip(" .'\"“”")]


def _spot(said: str) -> str:
    """“on the left half” → left."""
    s = _nfc(said).casefold()
    up = "top" if re.search(_nfc(r"top|upper|above|up\b|উপর|ওপর"), s) else "bottom" if re.search(_nfc(r"bottom|lower|below|down|নিচ|নীচ"), s) else ""
    side = "left" if re.search(_nfc(r"left|বাম|বাঁ|বায়ে"), s) else "right" if re.search(_nfc(r"right|ডান"), s) else ""
    return f"{up} {side}".strip() or ("middle" if re.search(_nfc(r"middle|cent(?:er|re)|মাঝ"), s) else "whole" if re.search(_nfc(r"whole|full|max|large|পুরো"), s) else "")


_HOW = {
    "rows": r"rows?|stack|one above|above (?:each|one)|vertical|top (?:and|to) bottom|উপর ?নিচ|একটার (?:উপর|নিচ)", "grid": r"grid|2 ?[x×] ?2|quarters?|corners?|tiles?|গ্রিড|চার ?কোণ|কোনায়|কোণায়",
    "main": r"main|one (?:large|big)|large and|big and|master|একটা বড়", "swap": r"swap|exchange|change places|জায়গা বদল|অদল", "columns": r"columns?|side by side|next to|beside|পাশাপাশি|horizontal", "before": r"before|undo|back|as it was|আগের",
}  # fmt: skip


def _way(layout: str) -> str:
    s = _nfc(layout).casefold()
    return next((k for k, rule in _HOW.items() if re.search(_nfc(rule), s)), "")


def _inside_key(name: str, taken: list[str]) -> dict[str, str] | None:
    """The window inside Jinn that he means, open or in the dock."""
    want, folder = _nfc(name).casefold().strip(), folder_of(name)
    there = [w for w in panes._here() if w["kind"] in _LIST and (w.get("id") or w.get("key") or w["kind"]) not in taken]
    bare = re.sub(_nfc(r"(?i)^(?:the|my)\s+|\s+(?:window|folder|file|page|উইন্ডো|ফোল্ডার|ফাইল)(?:টা)?$"), "", folder or want).casefold()
    for one in there:
        title, place = _nfc(one["name"]).casefold(), one.get("place", "").casefold()
        if bare and (bare == title or bare == place or len(bare) > 3 and one["kind"] == "file" and bare in title or bare == title.rsplit(".", 1)[0]):
            return one
    if folder:
        return None
    kind = panes._named(_nfc(name))[0]
    return next((w for w in there if kind and w["kind"] == panes.root(kind) and w["kind"] not in ("folder", "file") or w["kind"] == want), None) or (next((w for w in there if w["kind"] in ("folder", "file") and want in (w["kind"], f"the {w['kind']}", _nfc("ফোল্ডার"), _nfc("ফাইল"))), None))


_OUT = re.compile(_nfc(r"(?i)desktop|outside|dolphin|file manager|kde|laptop|computer|ডেস্কটপ|বাইরে|ডলফিন|ল্যাপটপ"))
_IN = re.compile(_nfc(r"(?i)\bin(?:side)?\b|jinn|ভেতর|ভিতর|bhetor|vetor|moddhe"))


async def _side(files: Files, names: list[str], where: str, count: int) -> str:
    """“inside” or “desktop”: where the windows are that he speaks of."""
    if INSIDE["small"] is not False:
        return "inside" if _IN.search(where) and not _OUT.search(where) else "desktop"
    if _OUT.search(where):
        return "desktop"
    if _IN.search(where):
        return "inside"
    here = [w for w in panes._here() if w["kind"] in _LIST]
    if not names:
        return "inside" if len(here) >= min(2, count or 2) else "desktop"
    if any(re.fullmatch(_nfc(r"(?i)jinn|brave|chrome|firefox|konsole|whatsapp|dolphin|edge|kwrite|kate|vlc|notepad"), n.strip()) for n in names):
        return "desktop"
    taken: list[str] = []
    known = [_inside_key(n, taken) for n in names]
    own = lambda n: panes.root(panes._named(_nfc(n))[0]) in ("web", "terminal", "code", "lu", "tree", "report", "pictures", "scribe") and not folder_of(n)  # noqa: E731  (a room of Jinn itself)
    if all(k or _path(files, n) or own(n) for k, n in zip(known, names)):  # all of them are here, or can be opened here
        if any(known) or any(own(n) for n in names):
            return "inside"
        try:
            there = await DESKTOP.windows()
        except ToolError:
            return "inside"
        return "desktop" if all(choose(n, there) for n in names) else "inside"
    return "desktop"


def _path(files: Files, name: str) -> Any:
    try:
        return files.path(folder_of(name) or re.sub(_nfc(r"(?i)\s+(?:folder|file|window|ফোল্ডার|ফাইল)(?:টা)?$"), "", name.strip()))
    except (ToolError, OSError, ValueError):
        return None


async def arrange_windows(files: Files, windows: str = "", places: str = "", layout: str = "", where: str = "", how_many: str = "") -> Result:
    """Two or more windows, each in its own part of the room. They are opened when they are not open, laid, and measured."""
    names, wanted = _names(windows), _names(places)
    if any(n.casefold() in p.casefold() for n in names for p in wanted):  # “গিম্প বাঁ দিকে” as a place: it says itself whose it is
        by = {n: next((p for p in wanted if n.casefold() in p.casefold()), "") for n in names}
        rest = [p for p in wanted if p not in by.values()]
        wanted = [by[n] or (rest.pop(0) if rest else "") for n in names]
    spots = [_spot(p) for p in wanted]
    digits = re.search(r"\d+", how_many.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")))
    count = int(digits[0]) if digits else 0
    way = _way(layout)
    if len(names) == 1 and re.fullmatch(_nfc(r"(?i)(?:all|both|every\w*|these|them|those|open|all (?:the )?(?:open )?windows|সব(?:গুলো)?|দুটো|দুইটা)"), names[0]):
        count, names = count or (2 if re.fullmatch(_nfc(r"(?i)both|দুটো|দুইটা"), names[0]) else 0), []
    if len(names) > 9 or count > 9:
        raise ToolError("At most nine windows can be laid out at once")
    if way == "before":
        return await _as_before()
    side = await _side(files, names, where or "", count)
    if way == "swap":
        return await _swap(files, names, side)
    return await (_inside if side == "inside" else _outside)(files, names, spots, way, count)


async def _swap(files: Files, names: list[str], side: str) -> Result:
    """Two windows change their places."""
    seen = [s for s in (inside_now() if side == "inside" else await stands()) if not s.small and s.name != "Jinn"]
    two = [s for s in (_find_seen(n, seen) for n in names) if s] if names else seen[:2]
    if len(two) != 2 or two[0] is two[1]:
        raise ToolError(f"Two windows are needed to change places. There are: {', '.join(s.name for s in seen) or 'none'}")
    a, b = two
    if side == "inside":
        items = [next(i for i in onscreen.STATE["open"] if (i["name"] or i["kind"]) == s.name) for s in (a, b)]
        layout = {"items": [{"key": i.get("key") or i["kind"], "name": i["name"]} for i in items], "boxes": [list(b.box), list(a.box)], "rest": "swap"}
        return Result(f"Inside Jinn's window they have changed places: {_order([a.name, b.name], [b.box, a.box])}", title="Arranged", items=[f"{s.name}|{'|'.join(room_words(o.box))}" for s, o in ((a, b), (b, a))], show={"layout": layout})
    windows = await DESKTOP.windows()
    chosen = [next(w for w, n in zip(windows, named(windows)) if n == s.name) for s in (a, b)]
    _BEFORE["desktop"] = chosen
    area = await DESKTOP.area()
    real, _ = await _lay(chosen, [b.box, a.box], area)
    got = [((w.x - area[0]) / area[2], (w.y - area[1]) / area[3], w.w / area[2], w.h / area[3]) for w in real]
    if abs(got[0][0] - b.box[0]) + abs(got[0][1] - b.box[1]) > 0.2:
        raise ToolError(f"They did not change places. Measured: {_order([a.name, b.name], got)}")
    return Result(f"Changed places, measured: {_order([a.name, b.name], got)}", title="Arranged", items=[f"{s.name}|{'|'.join(room_words(g))}" for s, g in zip((a, b), got)])


async def _inside(files: Files, names: list[str], spots: list[str], way: str, count: int) -> Result:
    items: list[dict[str, Any]] = []
    called: list[str] = []
    taken: list[str] = []
    if not names:
        here = [w for w in panes._here() if w["kind"] in _LIST]
        here.sort(key=lambda w: w["down"])
        here = here[: count or 6] if count else ([w for w in here if not w["down"]] if sum(not w["down"] for w in here) > 1 else here[:6])
        if len(here) < max(2, count):
            raise ToolError(f"Only {len(here)} windows are open inside Jinn ({', '.join(w['name'] for w in here) or 'none'}), so {max(2, count)} cannot stand side by side. Ask him in one sentence which folder, file or page is to stand beside it, and then call this again with the names")
        names = [w["name"] or w["kind"] for w in here]
        items, called = [{"key": w.get("key") or w["kind"], "name": w["name"], **({"id": w["id"]} if w["down"] and w.get("id") else {})} for w in here], names
    else:
        for name in names:
            if one := _inside_key(name, taken):
                taken.append(one.get("id") or one.get("key") or one["kind"])
                items.append({"key": one.get("key") or one["kind"], "name": one["name"], **({"id": one["id"]} if one["down"] and one.get("id") else {})})
                called.append(one["name"] or name)
            elif path := _path(files, name):
                if path.is_dir():
                    inside = "home" if path == files.home else path.relative_to(files.home).as_posix()
                    items.append({"folder": inside, "name": "Home" if inside == "home" else path.name})
                else:
                    items.append({"file": tools.card(files, path), "name": path.name})
                called.append(items[-1]["name"])
            elif (kind := panes.root(panes._named(_nfc(name))[0])) in ("web", "terminal", "code", "lu"):
                items.append({"key": kind, "name": ""})
                called.append(panes.KINDS[kind][2])
            else:
                raise ToolError(f"“{name}” is neither open nor a folder or file of his. Ask for the exact name")
    many = [sum(1 for i in items if (i.get("folder") or i.get("key", "").startswith("folder"))), sum(1 for i in items if (i.get("file") or i.get("key", "").startswith("file")))]
    if max(many) > 4:
        raise ToolError("Inside Jinn at most four folders and four files can stand side by side")
    boxes, stands_ = (placed(spots + [""] * (len(items) - len(spots))), "places") if any(spots) and len(items) > 1 else even(len(items), 1500, way)
    if len(items) == 1:
        boxes = [_SPOTS.get(spots[0] if spots else "", _SPOTS["whole"])]
    show = {"layout": {"items": items, "boxes": [list(b) for b in boxes], "rest": "down" if len(items) > 1 else "stay", "side": (spots[0] if spots else "") if len(items) == 1 else ""}, "names": called}
    return Result(f"Inside Jinn's window stand now, side by side and measured: {', '.join(called)}. {_order(called, boxes)}", title="Arranged", items=[f"{n}|{'|'.join(room_words(b))}" for n, b in zip(called, boxes)], show=show)


def _order(names: list[str], boxes: list[Box]) -> str:
    return "; ".join(f"{n} {room_words(b)[1]}" for n, b in zip(names, boxes)) + "."


async def _open_one(files: Files, name: str) -> Window | None:
    """What is not open yet is opened on his desktop."""
    from . import desk

    before = {w.id for w in await DESKTOP.windows()}
    path = _path(files, name) if folder_of(name) or re.search(_nfc(r"(?i)folder|ফোল্ডার|[./]"), name) else None
    if path is not None and path.is_dir():
        await desk.open_folder(files, files.show(path), "file manager")
    elif path is not None:
        await desk.open_file(files, files.show(path), "its program")
    else:
        await desk.open_app(files, name)
    new = [w for w in await DESKTOP.windows() if w.id not in before and w.app != "jinn"]
    return new[-1] if new else None


async def _outside(files: Files, names: list[str], spots: list[str], way: str, count: int) -> Result:
    from .atwork import outside

    if not any(folder_of(n) == "" and n.casefold().strip() == "jinn" for n in names):
        await outside()  # his desktop must be seen: Jinn becomes the small bar
    now = await DESKTOP.windows()
    chosen: list[Window] = []
    if names:
        for name in names:
            one = choose(name, [w for w in now if all(w.id != c.id for c in chosen)])
            if one is None:
                one = await _open_one(files, name)
                now = await DESKTOP.windows()
                one = one or choose(name, [w for w in now if all(w.id != c.id for c in chosen)])
            if one is None:
                raise ToolError(f"“{name}” is not open, and opening it brought no window. Tell him which one is missing")
            chosen.append(one)
    else:
        there = [w for w in reversed(now) if w.app != "jinn"]
        up = [w for w in there if not w.small]
        chosen = (up + [w for w in there if w.small])[:count] if count else up[:9]
        if len(chosen) < max(2, count):
            raise ToolError(f"Only {len(chosen)} windows are open on his desktop ({', '.join(named(chosen)) or 'none'}), so {max(2, count)} cannot stand side by side. Ask him in one sentence what else is to stand there, and then call this again with the names")
    _BEFORE["desktop"] = [w for w in now if any(w.id == c.id for c in chosen)]
    area = await DESKTOP.area()
    if any(spots):
        boxes = placed(spots + [""] * (len(chosen) - len(spots))) if len(chosen) > 1 else [_SPOTS.get(spots[0], _SPOTS["whole"])]
        asked = "places"
    else:
        boxes, asked = even(len(chosen), area[2], way)
    real, boxes = await _lay(chosen, boxes, area)
    chosen_names = named([r for r in real])
    got = [((w.x - area[0]) / area[2], (w.y - area[1]) / area[3], w.w / area[2], w.h / area[3]) for w in real]
    wrong = [f"{n}: asked for {room_words(b)[1]}, but it stands {room_words(g)[1]}" for n, b, g in zip(chosen_names, boxes, got) if max(abs(b[0] - g[0]), abs(b[1] - g[1])) > 0.03 or max(abs(b[2] - g[2]), abs(b[3] - g[3])) > 0.05]
    lap = [f"{chosen_names[i]} and {chosen_names[j]}" for i in range(len(got)) for j in range(i + 1, len(got)) if _over(got[i], got[j], 0.02)]
    down = [n for n, w in zip(chosen_names, real) if w.small]
    if wrong or lap or down:
        raise ToolError("The windows were moved, but measured afterwards it is not right: " + "; ".join([*wrong, *(f"{l} lie over each other" for l in lap), *(f"{d} stayed in the taskbar" for d in down)]) + ". Tell him exactly this")
    more = " They stand in two rows, because beside each other every one would have been too narrow." if asked == "grid" and way in ("", "columns") and len(chosen) > 3 else ""
    return Result(f"Done and measured on the desktop: {_order(chosen_names, got)} None covers another.{more}" if len(chosen) > 1 else f"Done and measured: {_order(chosen_names, got)}", title="Arranged", items=[f"{n}|{'|'.join(room_words(g))}" for n, g in zip(chosen_names, got)])


async def _lay(chosen: list[Window], boxes: list[Box], area: Box) -> tuple[list[Window], list[Box]]:
    """To their places, and measured: how they stand, and what was wanted in the end. A window that cannot be so narrow gets what it needs; its neighbours share the rest."""
    ax, ay, aw, ah = area
    want = [(ax + x * aw, ay + y * ah, w * aw, h * ah) for x, y, w, h in boxes]
    real: list[Window] = chosen
    for round_ in range(3):
        await DESKTOP.lay([(w.id, *b) for w, b in zip(chosen, want)])
        real = await _settled(chosen, want)
        wide = [i for i, (w, b) in enumerate(zip(real, want)) if w.w > b[2] + 6]
        if not wide:
            break
        new = _give(want, {i: real[i].w for i in wide}, ax, aw)
        if new is None or new == want:
            break
        want = new
    return real, [((x - ax) / aw, (y - ay) / ah, w / aw, h / ah) for x, y, w, h in want]


def _give(want: list[Box], least: dict[int, float], ax: float, aw: float) -> list[Box] | None:
    """The same rows, with more room for those that need it."""
    out = list(want)
    rows: dict[tuple[int, int], list[int]] = {}
    for i, (_, y, _, h) in enumerate(want):
        rows.setdefault((round(y), round(h)), []).append(i)
    for row in rows.values():
        if not any(i in least for i in row):
            continue
        row.sort(key=lambda i: want[i][0])
        x0, x1 = want[row[0]][0], want[row[-1]][0] + want[row[-1]][2]
        fixed = {i: least[i] for i in row if i in least}
        rest = [i for i in row if i not in fixed]
        free = x1 - x0 - sum(fixed.values())
        if free < 0 or rest and free / len(rest) < 200:
            return None
        x = x0
        for i in row:
            w = fixed.get(i, free / len(rest) if rest else 0)
            out[i] = (x, want[i][1], w, want[i][3])
            x += w
    return out


async def _settled(chosen: list[Window], want: list[Box]) -> list[Window]:
    """Read until nothing moves any more: a program draws itself anew before it has its size."""
    last: list[tuple[float, ...]] = []
    real = chosen
    for turn in range(14):
        await asyncio.sleep(0.14)
        by = {w.id: w for w in await DESKTOP.windows()}
        if any(c.id not in by for c in chosen):
            raise ToolError("One of the windows was closed meanwhile")
        real = [by[c.id] for c in chosen]
        now = [(w.x, w.y, w.w, w.h) for w in real]
        if all(abs(a - b) < 3 for r, w in zip(now, want) for a, b in zip(r, w)) or turn > 3 and now == last:
            break
        last = now
    return real


async def _as_before() -> Result:
    if not (old := _BEFORE["desktop"]):
        raise ToolError("I have not moved any windows on the desktop, so there is nothing to put back")
    there = {w.id for w in await DESKTOP.windows()}
    back = [w for w in old if w.id in there]
    await DESKTOP.lay([(w.id, w.x, w.y, w.w, w.h) for w in back if not w.small])
    for w in back:
        if w.small:
            await DESKTOP.do("minimise", w)
    _BEFORE["desktop"] = []
    return Result(f"As before: {', '.join(named(back))}.", title="As before", items=["before"])


async def one_side(files: Files, window: Window, spot: str) -> Result:
    """A single window to one part of the screen, measured afterwards. The others stay where they are."""
    _BEFORE["desktop"] = [window]
    area = await DESKTOP.area()
    real, _ = await _lay([window], [_SPOTS[spot]], area)
    w = real[0]
    got = ((w.x - area[0]) / area[2], (w.y - area[1]) / area[3], w.w / area[2], w.h / area[3])
    bn, en = room_words(got)
    if abs(got[0] - _SPOTS[spot][0]) > 0.12 and not (spot == "right" and abs(got[0] + got[2] - 1) < 0.02) or w.small:
        raise ToolError(f"{label(w)} was moved, but measured it stands {en}. Tell him exactly this")
    return Result(f"Measured: {label(w)} stands {en}.", title="Arranged", items=[f"{label(w)}|{bn}|{en}"])


def stand(layout: dict) -> bool:
    """Whether the page tells that all of them stand there, none over another, and each on its side."""
    if onscreen.STATE["over"]:
        return False
    at = {}
    for w in onscreen.STATE["windows"]:
        one = next((o for o in onscreen.STATE["open"] if (o.get("key") or o["kind"]) == (w.get("key") or w["kind"])), None)
        if one:
            at[w.get("key") or w["kind"]] = (one, w)
    used: set[str] = set()
    found = []
    for item in layout["items"]:
        hit = next((k for k, (one, _) in at.items() if k not in used and (one["place"] == item["folder"] if item.get("folder") else one["name"] in (item["file"]["name"], item["file"].get("title")) if item.get("file") else k == item.get("key") and (not item.get("name") or one["name"] == item["name"] or one["kind"] in ("web", "scribe")) or item.get("id") and one["name"] == item["name"])), None)
        if hit is None:
            return False
        used.add(hit)
        found.append(at[hit][1])
    if len(found) > 1:
        wish = layout["boxes"]
        for i in range(len(found)):
            for j in range(i + 1, len(found)):
                if wish[i][0] + wish[i][2] <= wish[j][0] + 0.01 and wish[i][1] == wish[j][1] and wish[i][3] == wish[j][3] and found[i]["x"] >= found[j]["x"] and found[i]["y"] >= found[j]["y"]:
                    return False
        return layout.get("rest") != "down" or len(onscreen.STATE["windows"]) == len(found)
    return bool(found)


def say(result: Result, bengali: bool) -> str:
    """What stands where now, in one sentence."""
    if result.title == "As before":
        return "আগের মতো করে দিয়েছি।" if bengali else "They stand as before."
    rows = [i.split("|") for i in result.items if i.count("|") == 2]
    if not rows:
        return ""
    if bengali:
        text = ", ".join(f"{n} {bn}" for n, bn, _ in rows) + (" রেখেছি। মেপে দেখেছি, কেউ কাউকে ঢাকছে না।" if len(rows) > 1 else " রেখেছি, মেপে দেখেছি।")
        return text.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))
    text = ", ".join(f"{n} is {en}" for n, _, en in rows)
    return text[:1].upper() + text[1:] + (". I measured it: none of them covers another." if len(rows) > 1 else ". I measured it.")


def say_where(result: Result, bengali: bool) -> str:
    bn, en, missing = result.items
    lost = (f" {missing.replace('; ', ', ')} খোলা নেই। খুলে দেব?" if bengali else f" {missing.replace('; ', ', ')} is not open. Shall I open it?") if missing else ""
    return ((bn if bengali else en) + lost).strip()


# ── His words ─────────────────────────────────────────────────────────────

_E = _nfc(r"(?![\w\u0980-\u09ff])")
_B = _nfc(r"(?<![\w\u0980-\u09ff])")
_TAIL = _nfc(r"(?: এর|টা(?:কে|র|ই)?|টি(?:কে)?|গুলো(?:কে)?|গুলা(?:কে)?|কে|র|ের|তে|এ| ?(?:ta|take|ke|er|gulo|gula|r))?")
_THINGS = [(f, re.compile(_nfc(rf"(?i){_B}(?:the |my |your )?(?:{rule}){_TAIL}(?: ?(?:folder|window|directory|ফোল্ডার|উইন্ডো|জানালা)s?{_TAIL})*{_E}"))) for f, rule in (*_FOLDERS.items(), *_PROGRAMS.items())]
_SIDE_WORDS = [
    (spot, re.compile(_nfc(rf"(?i){_B}(?:{rule}){_E}")))
    for spot, rule in (
        ("top left", r"(?:on |in |at |to )?(?:the )?(?:top|upper)[ -]left(?: corner| side| quarter)?|উপরে(?:র)? (?:বামে|বাঁয়ে|বাম (?:দিকে|পাশে|কোণায়|কোনায়))|(?:বামে|বাম (?:দিকে|পাশে)(?:র)?|বাঁয়ে) উপরে"),
        ("top right", r"(?:on |in |at |to )?(?:the )?(?:top|upper)[ -]right(?: corner| side| quarter)?|উপরে(?:র)? (?:ডানে|ডান (?:দিকে|পাশে|কোণায়|কোনায়))|(?:ডানে|ডান (?:দিকে|পাশে)(?:র)?) উপরে"),
        ("bottom left", r"(?:on |in |at |to )?(?:the )?(?:bottom|lower)[ -]left(?: corner| side| quarter)?|নিচে(?:র)? (?:বামে|বাঁয়ে|বাম (?:দিকে|পাশে|কোণায়|কোনায়))|(?:বামে|বাম (?:দিকে|পাশে)(?:র)?|বাঁয়ে) নিচে"),
        ("bottom right", r"(?:on |in |at |to )?(?:the )?(?:bottom|lower)[ -]right(?: corner| side| quarter)?|নিচে(?:র)? (?:ডানে|ডান (?:দিকে|পাশে|কোণায়|কোনায়))|(?:ডানে|ডান (?:দিকে|পাশে)(?:র)?) নিচে"),
        ("left", r"(?:on |in |at |to )?(?:the |his |my )?left(?:[ -]?(?:hand )?(?:side|half))?|(?:বাম|বাঁ|বা) ?(?:দিকে|পাশে|সাইডে|পাশ)|বামে|বাঁয়ে|বায়ে|(?:bam|baam|ba) ?(?:dike|pashe|pase|side ?e?)|bame|baame|baye|left ?(?:e|এ|side ?e)"),
        ("right", r"(?:on |in |at |to )?(?:the |his |my )?right(?:[ -]?(?:hand )?(?:side|half))?|ডান ?(?:দিকে|পাশে|সাইডে|পাশ)|ডানে|(?:dan|daan) ?(?:dike|pashe|pase|side ?e?)|dane|daane|right ?(?:e|এ|side ?e)"),
        ("middle", r"(?:in |at |to )?(?:the )?(?:middle|cent(?:er|re))|মাঝখানে|মাঝে|majhe|majhkhane|maje"),
        ("top", r"(?:on |at |to )?(?:the )?top(?: half)?|উপরে|ওপরে|upore|opore"),
        ("bottom", r"(?:on |at |to )?(?:the )?bottom(?: half)?|নিচে|নীচে|niche"),
    )
]  # fmt: skip
_BESIDE = re.compile(_nfc(rf"(?i){_B}(?:side[ -]by[ -]side|next to (?:each other|one another)|beside (?:each other|one another)|in columns?|পাশাপাশি|পাশা ?পাশি|একসাথে পাশাপাশি|pasha ?pashi|pasa ?pasi|pash?a ?pash?i|সাইড বাই সাইড|saidbaisaid){_E}"))
_STACK = re.compile(_nfc(rf"(?i){_B}(?:one above the other|above each other|one below the other|on top of each other|in rows?|stacked|উপর ?নিচে?(?: করে)?|একটার (?:উপর|নিচে) (?:একটা|আরেকটা)|upor ?niche?(?: kore)?){_E}"))
_GRID = re.compile(_nfc(rf"(?i){_B}(?:(?:in |as |into )?(?:a )?(?:2 ?(?:x|by|×) ?2 )?grid|2 ?(?:x|by|×) ?2|(?:in |into )?(?:the )?(?:four|4) (?:corners|quarters)|গ্রিড(?:ে|এ)?|চার কো(?:ণে|নে|ণায়|নায়)|grid ?e|char kon(?:e|ay)){_E}"))
_VERB = re.compile(_nfc(rf"(?i){_B}(?:arrange|tile|line up|lay out|organi[sz]e|split|সাজাও|সাজিয়ে|সাজায়ে|সাজাইয়া|গুছিয়ে|গোছাও|shajao|sajao|shajiye|sajiye|sajaye|sajai|shajai|guchiye){_E}"))
_NUM = {"two": 2, "both": 2, "2": 2, "দুই": 2, "দুটো": 2, "দু": 2, "২": 2, "dui": 2, "duita": 2, "duto": 2, "three": 3, "3": 3, "তিন": 3, "৩": 3, "tin": 3, "four": 4, "4": 4, "চার": 4, "৪": 4, "char": 4, "five": 5, "5": 5, "পাঁচ": 5, "৫": 5, "six": 6, "6": 6, "ছয়": 6, "৬": 6}
_NUM = {_nfc(k): v for k, v in _NUM.items()}
_COUNT = re.compile(_nfc(rf"(?i){_B}(?:(?:all |the |these |those |my |last |open |এই |ওই |শেষ |ei |oi )*(?P<n>{'|'.join(sorted(_NUM, key=len, reverse=True))})(?: ?(?:টার|টোর|টা|টি|টো|খানা|tar|ta|ti|to|te))?(?:ই|কে|i|ke)?(?: (?:open |last |of (?:them|the|these) ?)?(?:windows?|folders?|উইন্ডো|জানালা|ফোল্ডার)?(?:টা|গুলো|ta|gulo)?(?:কে|ke)?)?){_E}"))
_EVERY = re.compile(_nfc(rf"(?i){_B}(?:(?:all|every)(?: of)?(?: the| my| these| those)?(?: open(?:ed)?)?(?: windows?| ?thing| folders?| programs?)?|সব(?:গুলো|গুলি|গুলা|কয়টা|টা)?(?:ই|কে)?(?: (?:উইন্ডো|জানালা|ফোল্ডার)(?:গুলো)?(?:কে)?)?|(?:shob|sob) ?(?:gulo|gula|koyta|koita|kichu)?(?:i|ke)?(?: ?windows?)?|(?:the |these |those |my |open )*windows?|উইন্ডো(?:গুলো|গুলি|গুলা)?(?:কে)?|জানালা(?:গুলো|গুলি|গুলা)?(?:কে)?|window ?(?:gulo|gula)(?:ke)?){_E}"))
_SWAP = re.compile(_nfc(rf"(?i){_B}(?:swap|exchange|change)(?: (?:the|their)(?= (?:place|position|side)))?(?: (?:places?|positions?|sides?))?(?: of)?{_E}|জায়গা(?:টা)? (?:অদল ?)?বদল(?:াও|িয়ে| করো| করে)?|অদল ?বদল(?: করো| করে)?|(?:jayga|jaiga) ?(?:ta )?(?:odol ?)?bodol(?:ao|aw|iye)?(?: koro)?|odol ?bodol(?: koro)?{_E}"))
_OPENS = re.compile(_nfc(rf"(?i){_B}(?:open|show|খোলো|খুলো|খুলে|ওপেন|দেখাও|kholo|khulo|khule|dekhao){_E}"))
_BACK_AGAIN = re.compile(_nfc(r"(?i)(?:put|bring|arrange|set|lay) (?:them|it|the windows|all windows|everything)(?: back)? (?:as|like|to where|where) (?:they were|it was)(?: before)?|(?:জানালা|উইন্ডো)(?:গুলো|গুলা|টা)?(?:কে)? (?:আবার )?আগের (?:মতো|জায়গায়|মত)(?: (?:করে|রাখো|রেখে|নিয়ে|দাও|সাজাও|যাও))*|window ?(?:gulo|gula|ta)? ager (?:moto|jaygay)(?: \w+){0,2}"))
_FILLER = re.compile(
    _nfc(
        rf"(?i){_B}(?:hey|ok|okay|jinn|jin|please|pls|now|just|then|can|could|would|you|will|i|want|need|to|the|a|an|my|your|this|that|these|those|it|its|them|they|one|ones|other|window|windows|windo|folder|folders|file|files|manager|program|programs|app|apps|page|screen|display|desktop|"
        r"inside|interface|jinn's|jinns|in|on|at|of|from|into|here|there|open|opened|restore|minimi[sz]ed|bring|move|put|place|drag|snap|shift|take|keep|send|get|make|set|show|let|see|with|and|both|each|so|that|using|kde|tiling|shortcuts?|without|overlapping|overlap|side|half|"
        r"front|back|again|up|while|also|located|next|beside|as|or|be|is|are|stand|visible|same|time|together|equal(?:ly)?|size|properly|nicely|for|me|"
        r"জিন|জিনের|তোমার|আমার|আমাকে|তুমি|আমি|আচ্ছা|ওকে|এখন|প্লিজ|একটু|তো|আর|এবং|ও|সাথে|এই|ওই|এটা|ওটা|এগুলো|ওগুলো|এগুলোকে|ওগুলোকে|উইন্ডো|জানালা|ফোল্ডার|ফোল্ডারটা|ফোল্ডারদুটো|ফাইল|স্ক্রিনে|স্ক্রিনের|ডেস্কটপে|ভেতরে|ভিতরে|মধ্যে|খুলে|খোলো|খুলো|ওপেন|"
        r"রাখো|রাখ|রেখে|রাখবে|রাখতে|রাখবা|করো|কর|করে|দাও|দে|দেও|দেন|দিয়ে|দিন|দিবা|নিয়ে|নাও|আনো|এনে|যাও|বসাও|বসিয়ে|সরাও|সরিয়ে|থাকবে|থাকুক|থাকে|যেন|হবে|চাই|সুন্দর|ঠিকমতো|সমান|ভাবে|মাপে|সামনে|এক|একসাথে|একটা|অন্যটা|"
        r"tomar|amar|amake|tumi|ami|accha|acha|ekhon|akhon|ektu|to|ar|r|ebong|o|sathe|shathe|ei|oi|eta|ota|egulo|egula|ogulo|ogula|screen ?e|screener|desktop ?e|bhetore|vetore|vitore|moddhe|khule|kholo|khulo|open|"
        r"rakho|rakh|rekhe|rakhbe|rakhte|rakhba|koro|kor|kore|dao|daw|de|deo|den|diye|diba|niye|nao|ano|ane|ene|jao|boshao|bosao|shorao|sorao|soriye|thakbe|thakuk|jeno|hobe|chai|sundor|shundor|soman|shoman|bhabe|vabe|samne|shamne|ek ?sathe|ta|ke|gulo|gula"
        rf"){_E}"
    )
)  # fmt: skip
_QUESTION = re.compile(_nfc(r"(?i)^(?:(?:please|now|ok|jinn|can you|could you)[, ]+)*(?:check|look|tell me|see|verify|confirm|find out|are|is|do|does|did|where|which|what|how|why)\b|\?\s*$|(?:^|\s)(?:কি|কী|কোথায়|কোনটা|নাকি|কেন|আছে|নাই|নেই)(?:\s|$)|\b(?:kothay|keno|ache|nai|naki)\b"))
_WHERE_THEY = re.compile(_nfc(r"(?i)\b(?:positions?|where|side by side|visible|overlap\w*|in the background|on the (?:left|right)|placed|arranged|standing)\b|কোথায়|পাশাপাশি|কোন (?:পাশে|দিকে)|(?:বামে|ডানে|বাম|ডান)|ঢাক|kothay|pasha ?pashi|kon (?:pashe|dike)"))
_ABOUT = re.compile(_nfc(r"(?i)\bwindows?\b|\bfolders?\b|\bprograms?\b|উইন্ডো|জানালা|ফোল্ডার|window"))


def _mentions(said: str) -> tuple[list[tuple[int, str, str]], str]:
    """Every window and every place that is named, in their order, and the sentence without them."""
    found: list[tuple[int, str, str]] = []
    rest = said

    def take(rule: re.Pattern, kind: str, name: str) -> None:
        nonlocal rest
        while m := rule.search(rest):
            found.append((m.start(), kind, name))
            rest = rest[: m.start()] + "\x00" * (m.end() - m.start()) + rest[m.end() :]

    for spot, rule in _SIDE_WORDS:
        take(rule, "at", spot)
    for name, rule in _THINGS:
        take(rule, "is", name)
    for m in list(re.finditer(r"(?i)[\w-]+(?: [\w-]+)?\.(?:pdf|txt|md|csv|png|jpe?g|webp|docx?|odt|xlsx?|html?|py|json|mp4|mp3)\b", rest)):
        found.append((m.start(), "is", m[0]))
        rest = rest[: m.start()] + "\x00" * len(m[0]) + rest[m.end() :]
    return sorted(found), rest


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“ডাউনলোডস বামে আর পিকচারস ডানে রাখো”, “arrange these three side by side”: understood here, without a brain."""
    said = " ".join(re.sub(r"[“”\"]+", " ", _nfc(text)).split())
    said = re.sub(_nfc(r"(?i)পাশে পাশে|\bpashe pashe\b|\bshare the screen\b(?! with)|\bnext to each other\b"), "side by side", said)
    if len(said) > 220 or not said:
        return None
    plain = re.sub(r"[.!।:,;]+(?=\s|$)", " ", said)
    if _BACK_AGAIN.fullmatch(plain.strip(" .!।")):
        return "arrange_windows", {"layout": "before"}, ("", "")
    if _QUESTION.search(plain):
        return _where_match(plain)
    beside, stack, grid, verb = _BESIDE.search(plain), _STACK.search(plain), _GRID.search(plain), _VERB.search(plain)
    swap = _SWAP.search(plain)
    where = "desktop" if re.search(_nfc(r"(?i)on (?:the|my) desktop\b|ডেস্কটপে|desktop ?e\b|dolphin|ডলফিন|file manager"), plain) else "inside" if re.search(_nfc(r"(?i)\binside\b|jinn'?s? (?:interface|window|screen)|(?:তোমার|জিনের) (?:ভেতরে|ভিতরে|মধ্যে)|(?:tomar|jinn ?er) (?:bhetore|vetore|vitore|moddhe)"), plain) else ""
    bare = plain
    for rule in (_BESIDE, _STACK, _GRID, _VERB, _SWAP) if swap else (_BESIDE, _STACK, _GRID, _VERB):
        bare = rule.sub(" ", bare)
    bare = re.sub(_nfc(r"(?i)\bon (?:the|my) desktop\b|ডেস্কটপে|\bdesktop ?e\b|(?:on|of|in) (?:the|my) (?:whole )?screen\b|file manager|inside (?:jinn(?:'s)?(?: interface| window)?|you)|(?:in|inside) jinn(?:'s)? (?:interface|window)|(?:তোমার|জিনের) (?:ভেতরে|ভিতরে|মধ্যে)|(?:tomar|jinn ?er) (?:bhetore|vetore|vitore|moddhe)"), " ", bare)
    bare = " ".join(bare.split())
    bare = re.sub(_nfc(r"(?i)^(?:(?:hey|ok|okay|ওকে|আচ্ছা) )?(?:jinn|জিন) "), "", bare)
    found, rest = _mentions(bare)
    names = list(dict.fromkeys(n for _, k, n in found if k == "is"))
    spots = [n for _, k, n in found if k == "at"]
    count = 0
    if not names:
        m = _COUNT.search(rest)
        if m and not (beside or stack or grid or swap):
            m = m if verb and re.search(_nfc(r"(?i)window|উইন্ডো|জানালা|folder|ফোল্ডার"), rest) else None
        if m:
            count = _NUM[m["n"].casefold()]
            rest = rest.replace(m[0], " ", 1)
        elif not (_EVERY.search(rest) and (beside or stack or grid or swap or verb and re.search(_nfc(r"(?i)window|উইন্ডো|জানালা"), rest))) and not ((beside or swap) and re.search(_nfc(r"(?i)\b(?:them|these|those|egulo|egula|ogulo)\b|এগুলো|ওগুলো"), rest)):
            return None
        rest = _EVERY.sub(" ", rest)
    else:
        rest = _COUNT.sub(" ", rest)
    left = re.sub(r"[\x00\s.,;:!?'’&+/-]+", " ", _FILLER.sub(" ", rest)).strip()
    if left:
        return None  # a word that is not understood: the brain has the same tool
    if spots and not names:
        return None
    if swap:
        return ("arrange_windows", {k: v for k, v in {"windows": "; ".join(names), "layout": "swap", "where": where}.items() if v}, ("", "")) if len(names) in (0, 2) and not spots else None
    if len(names) == 1:  # one window alone to one side; when it stands inside Jinn already, panes.py knows it
        if len(spots) != 1 or beside or stack or grid or names[0] == "jinn" or panes.match(text):
            return None
        return "arrange_windows", {"windows": names[0], "places": spots[0]} | ({"where": where} if where else {}), ("", "")
    given: dict[str, str] = {}
    if names:
        given["windows"] = "; ".join(names)
        if spots:
            at = _pair(found, names)
            if at is None:
                return None
            given["places"] = "; ".join(at.get(n, "rest") for n in names)
        elif not (beside or stack or grid or verb or _OPENS.search(bare) and all(n in _FOLDERS for n in names)):
            return None
    elif count:
        given["how_many"] = str(count)
    if stack or grid:
        given["layout"] = "rows" if stack else "grid"
    elif not spots:
        given["layout"] = "columns" if beside else ""
    if where:
        given["where"] = where
    return "arrange_windows", {k: v for k, v in given.items() if v}, ("", "")


def _pair(found: list[tuple[int, str, str]], names: list[str]) -> dict[str, str] | None:
    """Which place belongs to which window. “Downloads on the left” and “বামে ডাউনলোডস” are both said."""
    row = [(k, n) for _, k, n in found]
    at: dict[str, str] = {}
    before = row[0][0] == "at" and row[-1][0] == "is"  # the place comes first in this sentence
    for i, (kind, spot) in enumerate(row):
        if kind != "at":
            continue
        ahead = [n for k, n in row[i + 1 :] if k == "is"]
        behind = [n for k, n in reversed(row[:i]) if k == "is"]
        order = [*ahead, *behind] if before or i == 0 else [*behind, *ahead]
        one = next((n for n in order if n not in at), None)
        if one is None:
            return None
        at[one] = spot
    return at if len(set(at.values())) == len(at) or len(at) > 2 else None


def _where_match(plain: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“Check the position of the Pictures window”, “দুইটা কি পাশাপাশি আছে?”: measured, not looked at in a picture."""
    if len(plain) > 170 or not _WHERE_THEY.search(plain):
        return None
    found, _ = _mentions(plain)
    names = list(dict.fromkeys(n for _, k, n in found if k == "is" and n != "jinn"))
    if not names and not (_ABOUT.search(plain) or re.search(_nfc(r"(?i)(?:দুইটা|দুটো|এগুলো|ওগুলো|duita|duto|egulo|they|both|them).{0,14}(?:পাশাপাশি|pasha ?pashi|side by side)"), plain)):
        return None
    if names and not re.search(_nfc(r"(?i)\bwindows?\b|\bfolders\b|উইন্ডো|জানালা|window|side by side|পাশাপাশি|screen|স্ক্রিন"), plain):
        return None  # “where is my Downloads”: he may ask for the folder itself
    if re.search(_nfc(r"(?i)\b(?:mouse|cursor|button|icon|text|written|error|cd|path)\b|বাটন|আইকন|লেখা|মাউস|পাথ"), plain):
        return None
    return "where_windows", {"windows": "; ".join(names)} if names else {}, ("", "")


for _tool in (
    Tool(
        "arrange_windows",
        "Lay out two or more windows exactly: side by side, three or four at once, above each other, in a grid, or each at its own place. For folders, files and programs, on his desktop AND inside your own window. It opens what is not open, measures the room by itself and measures the result. Always use this for “side by side”, “pashapashi”, “left and right”, “arrange the windows”; never keys such as super+left",
        {
            "windows": "the names in the order from left to right, separated by “;”, for example Downloads; Pictures. Leave out for the ones that are open now (optional)",
            "places": "one place for each name, separated by “;”: left, right, middle, top, bottom, top left, top right, bottom left, bottom right (optional)",
            "layout": "columns (side by side), rows, grid, main (one large, the others beside it), swap (two change places), or before (puts them back) (optional)",
            "where": "desktop or inside, only when he said so (optional)",
            "how_many": "a number, when he only says how many windows (optional)",
        },
        arrange_windows,
        "Arranging the windows",
    ),
    Tool("where_windows", "Where windows stand now: left, right, behind another one, how much is covered. Measured from the desktop and from your own window. Always use it before you say anything about the place of a window; a picture of the screen does not tell it", {"windows": "names separated by “;”, or leave out for all (optional)"}, where_windows, "Measuring the windows"),
):  # fmt: skip
    TOOLS[_tool.name] = _tool
del _tool
_ = field
