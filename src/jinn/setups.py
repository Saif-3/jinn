"""Arrangements of windows that he has given a name: “remember this as study”, later “bring my study windows”.

What is kept is only which windows stood where, as parts of the room, so that they come back on a screen of any size. What is not open
any more is opened again. Nothing of what stood in a window is kept.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from . import arrange, onscreen
from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP
from .words import _nfc

FILE = place.DATA / "window-setups.json"


def rows() -> dict[str, dict[str, Any]]:
    try:
        found = json.loads(FILE.read_text("utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def _keep(all_: dict[str, dict[str, Any]]) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    new = FILE.with_suffix(".new")
    new.write_text(json.dumps(all_, ensure_ascii=False, indent=1), "utf-8")
    new.replace(FILE)


def _clean(name: str) -> str:
    return re.sub(_nfc(r"^(?:আমার|my|the|নামে) | (?:নামে|এর|setup|layout|arrangement|windows?)$"), "", " ".join(_nfc(name).strip(" “”\"'.।").split()), flags=re.I)[:40]


def _find(name: str) -> str:
    want = _clean(name).casefold()
    all_ = rows()
    exact = next((n for n in all_ if n.casefold() == want), "")
    # “কাজের সাজানো” is the one called “কাজ”
    return exact or next((n for n in all_ if len(n) > 1 and (want.startswith(n.casefold()) or n.casefold().startswith(want) and len(want) > 1)), "")


async def _now() -> tuple[str, list[dict[str, Any]]]:
    inside = [s for s in arrange.inside_now() if not s.small]
    if inside and onscreen.STATE["open"]:
        by = {(o["name"] or o["kind"]): o for o in onscreen.STATE["open"]}
        items = []
        for s in inside:
            one = by.get(s.name) or next((o for o in onscreen.STATE["open"] if arrange.panes.KINDS.get(o["kind"], ("", "", ""))[2] == s.name), {})
            items.append({"name": s.name, "box": [round(x, 4) for x in s.box], "kind": one.get("kind", ""), "place": one.get("place", "")})
        return "inside", items
    there = [s for s in await arrange.stands() if not s.small and s.name != "Jinn" and s.hidden < 0.9]
    windows = await DESKTOP.windows()
    apps = dict(zip(arrange.named(windows), (w.app for w in windows)))
    return "desktop", [{"name": s.name, "box": [round(x, 4) for x in s.box], "app": apps.get(s.name, "")} for s in there]


async def _bring(files: Files, name: str, kept: dict[str, Any]) -> Result:
    items, boxes = kept["items"], [tuple(i["box"]) for i in kept["items"]]
    if kept["side"] == "inside":
        there = []
        for one in items:
            if one["kind"] == "folder":
                there.append({"folder": one["place"] or "home", "name": one["name"]})
            elif one["kind"] == "file" and one["place"]:
                from . import tools

                there.append({"file": tools.card(files, files.path(one["place"])), "name": one["name"]})
            else:
                there.append({"key": one["kind"], "name": one["name"]})
        names = [i["name"] for i in items]
        return Result(f"The windows of “{name}” stand as he left them: {arrange._order(names, boxes)}", title="Arranged", items=[f"{n}|{'|'.join(arrange.room_words(b))}" for n, b in zip(names, boxes)],
                      show={"layout": {"items": there, "boxes": [list(b) for b in boxes], "rest": "down", "side": ""}, "names": names})  # fmt: skip
    from .atwork import outside

    await outside()
    chosen, missing, laid = [], [], []
    for one, box in zip(items, boxes):
        free = [w for w in await DESKTOP.windows() if all(w.id != c.id for c in chosen) and w.app != "jinn"]
        found = arrange.choose(one["name"], free) or next((w for w in free if one.get("app") and w.app == one["app"]), None)
        if found is None:
            try:
                found = await arrange._open_one(files, one["name"] if arrange.folder_of(one["name"]) or not one.get("app") else one["app"])
            except (ToolError, OSError):
                found = None
        if found is None:
            missing.append(one["name"])
        else:
            chosen.append(found), laid.append(box)
    if not chosen:
        raise ToolError(f"None of the windows of “{name}” could be opened: {', '.join(missing)}")
    area = await DESKTOP.area()
    real, _ = await arrange._lay(chosen, laid, area)
    names = arrange.named(real)
    got = [((w.x - area[0]) / area[2], (w.y - area[1]) / area[3], w.w / area[2], w.h / area[3]) for w in real]
    more = f" Not there any more: {', '.join(missing)}." if missing else ""
    return Result(f"The windows of “{name}” stand again, measured: {arrange._order(names, got)}{more}", title="Arranged", items=[f"{n}|{'|'.join(arrange.room_words(g))}" for n, g in zip(names, got)])


async def window_setup(files: Files, do: str, name: str = "") -> Result:
    do, all_ = do.strip().lower(), rows()
    if do.startswith(("list", "show")):
        if not all_:
            return Result("He has kept no arrangement of windows yet. “Remember these windows as study” keeps one.", title="No arrangement kept", items=[])
        return Result("Kept arrangements: " + "; ".join(f"{n} ({', '.join(i['name'] for i in v['items'])})" for n, v in all_.items()), title="Kept arrangements", items=[f"{n}: {', '.join(i['name'] for i in v['items'])}" for n, v in all_.items()])
    if do.startswith(("save", "keep", "remember")):
        side, items = await _now()
        if not items:
            raise ToolError("No window is open that could be remembered")
        called = _clean(name) or f"{len(all_) + 1}"
        all_.pop(_find(called) if _find(called).casefold() == called.casefold() else "", None)
        all_[called] = {"side": side, "items": items[:9], "at": int(time.time())}
        _keep(dict(list(all_.items())[-30:]))
        return Result(f"Kept as “{called}”: {', '.join(i['name'] for i in items)}, each at its place.", title="Arrangement kept", items=[called, *(i["name"] for i in items)])
    if not (found := _find(name)) and len(all_) == 1 and not name.strip():
        found = next(iter(all_))
    if not found:
        raise ToolError(f"There is no arrangement called “{_clean(name)}”. Kept are: {', '.join(all_) or 'none'}")
    if do.startswith(("forget", "delete", "remove")):
        all_.pop(found)
        _keep(all_)
        return Result(f"The arrangement “{found}” is forgotten. The windows themselves stay.", title="Forgotten", items=[found])
    return await _bring(files, found, all_[found])


_SET = r"(?:সাজানো|সাজ|সেটআপ|বিন্যাস|লেআউট|setup|set-up|layout|arrangement|shajano)"
_THESE = r"(?:(?:এই|এখনকার|আমার|উইন্ডোর|উইন্ডোগুলোর|জানালার|ei|amar|this|these|my|the|current|window|windows?) )*"
_P = r"^(?:please |jinn |জিন |আচ্ছা )*"
_SAVE = [
    re.compile(_nfc(rf"{_P}{_THESE}(?:{_SET}|উইন্ডোগুলো|উইন্ডোগুলা|জানালাগুলো)(?:টা|টাকে|কে|ta)? (?P<n>.{{1,40}}?) (?:নামে|name|হিসেবে|বলে) (?:রাখো|রেখে দাও|মনে রাখো|সেভ করো|save koro|rakho|mone rakho)$"), re.I),
    re.compile(_nfc(rf"{_P}(?P<n>.{{1,40}}?) (?:নামে|name) (?:এই |ei )?{_THESE}(?:{_SET}|উইন্ডোগুলো)(?:টা|টাকে|ta)? (?:রাখো|রেখে দাও|মনে রাখো|সেভ করো|save koro|rakho|mone rakho)$"), re.I),
    re.compile(_nfc(rf"{_P}(?:save|remember|keep|store) {_THESE}(?:{_SET}|(?<=these )windows?|windows?|windows as they are)(?: of windows)? (?:as|under|for|called) (?P<n>.{{1,40}})$"), re.I),
]
_BRING = [
    re.compile(_nfc(rf"{_P}(?:আমার |amar )?(?P<n>.{{1,40}}?)(?:ের|র|এর|er)? {_SET}(?:টা|টাকে|গুলো|ta)? (?:আনো|আন|খোলো|দাও|করো|ফেরত আনো|লাগাও|ano|kholo|dao)$"), re.I),
    re.compile(_nfc(rf"{_P}(?:bring|open|restore|load|use|get|show|give me|switch to)(?: me| back)? (?:my |the )?(?P<n>.{{1,40}}?) (?:{_SET}|windows)(?: back| again)?$"), re.I),
]
_LIST = re.compile(_nfc(rf"{_P}(?:(?:আমার |সব )*(?:রাখা )?{_SET}(?:গুলো|গুলা|এর নাম)? (?:দেখাও|কী কী|কি কি|বলো)(?: আছে)?|(?:what|which|list|show)(?: me)?(?: are)?(?: all)?(?: my| the)?(?: kept| saved)? (?:layouts|arrangements|setups)(?: do i have)?)$"), re.I)
_DROP = re.compile(_nfc(rf"{_P}(?:(?:forget|delete|remove) (?:my |the )?(?P<a>.{{1,40}}?) {_SET}|(?P<b>.{{1,40}}?)(?:ের|র|এর)? {_SET}(?:টা)? (?:ভুলে যাও|মুছে দাও|মুছো|বাদ দাও))$"), re.I)
_NOT = re.compile(_nfc(r"(?i)^(?:open|all|both|other|two|three|four|new|this|that|these|those|the|last|kde|desktop|browser|সব|এই|ওই|দুটো|নতুন|আগের|before|previous|old|page|website|\d+)$"))


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    said = re.sub(r"[.!?।,“”\"']+", " ", _nfc(text))
    said = " ".join(said.split())
    if not said or len(said) > 110:
        return None
    if _LIST.match(said):
        return "window_setup", {"do": "list"}, ("", "")
    for look in _SAVE:
        if (m := look.match(said)) and _clean(m["n"]):
            return "window_setup", {"do": "save", "name": _clean(m["n"])}, ("", "")
    if (m := _DROP.match(said)) and _find(m["a"] or m["b"]):
        return "window_setup", {"do": "forget", "name": _find(m["a"] or m["b"])}, ("", "")
    for look in _BRING:  # only one that he has kept: “bring the open windows” means something else
        if (m := look.match(said)) and not _NOT.match(m["n"]) and (found := _find(m["n"])):
            return "window_setup", {"do": "bring", "name": found}, ("", "")
    return None


def say(result: Result, bengali: bool) -> str:
    if result.title == "Arrangement kept":
        return f"“{result.items[0]}” নামে রেখে দিলাম। “{result.items[0]} সাজানোটা আনো” বললেই এভাবে সাজিয়ে দেব।" if bengali else f"Kept as “{result.items[0]}”. Say “bring the {result.items[0]} layout” and they stand like this again."
    if result.title == "Forgotten":
        return f"“{result.items[0]}” সাজানোটা ভুলে গেলাম। উইন্ডোগুলো যেমন আছে তেমনই থাকল।" if bengali else f"The layout “{result.items[0]}” is forgotten. The windows stay as they are."
    if result.title == "No arrangement kept":
        return "এখনো কোনো সাজানো রাখা নেই। উইন্ডো সাজিয়ে বলুন “এই সাজানোটা কাজ নামে রাখো”।" if bengali else "No layout is kept yet. Arrange the windows and say “save this layout as work”."
    if result.title == "Kept arrangements":
        return ("রাখা আছে: " if bengali else "Kept are: ") + "; ".join(result.items) + ("।" if bengali else ".")
    return "যেমন রেখেছিলেন তেমন সাজিয়ে দিয়েছি।" if bengali else "They stand as you left them."


TOOLS["window_setup"] = Tool(
    "window_setup",
    "Arrangements of windows with a name of his: keep how the windows stand now, bring a kept one back (what is closed is opened again), list them, or forget one",
    {"do": "save, bring, list or forget", "name": "the name of the arrangement, such as study or work (optional for list)"},
    window_setup,
    "Arranging the windows",
)
