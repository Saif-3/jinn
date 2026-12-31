"""The mouse, the keyboard and the keys that do things quickly, all of it: by his word, and by Jinn's own choice.

30 Dec 2026, Saif: “typing whole, mouse control whole, shortcuts whole: when I say so, and without me too, so that it works easily
and smartly.” What is typed or pressed goes into the window he works in, never into Jinn's own. Where a program tells the
names of its buttons (controls.py) the surest way is taken; a shortcut (shortcuts.py) is taken where it is known for certain.
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import signal
import unicodedata
from pathlib import Path
from typing import Any

from . import controls, guard, reach, shortcuts, sight
from .self import INSIDE
from .system import machine, place
from .system.events import OSEvent
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731


async def _here() -> tuple[Any, controls.Told | None, str]:
    """The window he works in, what it tells about itself, and the site when it is a browser."""
    from . import tabs

    window = await reach.work_window()
    told = await controls.read(window)
    site = told.site if told else ""
    if not site and tabs.BROWSERS.search(window.app):
        site = next((t.site for t in await asyncio.to_thread(tabs.book, window) if t.front), "")
    return window, told, site


# ── The mouse ─────────────────────────────────────────────────────────────

_WAY = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1), "বামে": (-1, 0), "বাঁয়ে": (-1, 0), "ডানে": (1, 0), "উপরে": (0, -1), "উপর": (0, -1), "নিচে": (0, 1), "নীচে": (0, 1)}
_WAY = {_nfc(k): v for k, v in _WAY.items()}


def _far(amount: str) -> int:
    said = _nfc(amount).casefold().translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
    if m := re.search(r"\d{1,4}", said):
        return max(1, min(3000, int(m[0])))
    return 30 if re.search(_nfc(r"tiny|little|bit|slight|একটু|সামান্য|অল্প"), said) else 500 if re.search(_nfc(r"far|lot|much|অনেক|বেশি"), said) else 150


async def _pointer() -> tuple[float, float]:
    k = await reach._scale()
    x, y = await DESKTOP.pointer()
    return x * k, y * k


IS_POINTER = re.compile(_nfc(r"(?i)^(?:(?:the|my|his|your|a|current|exact|position|location|place|spot|point|of|where|is|at|now|আমার|এখন|এখনকার)\s+)*(?:mouse(?:[ -]?(?:cursor|pointer|arrow))?|cursor|pointer|মাউস(?:ের কার্সর)?|কার্সর)(?:\s+(?:is|now|position|location|here|যেখানে|কোথায়|আছে|এখন))*\W*$"))
_WHERE_IS = re.compile(_nfc(r"(?i)^(?:(?:look|see|check|tell me|show me|point|do you see|can you see|you see)\s+(?:at |to |if )*)*(?:(?:the )?(?:screen|place|spot|thing|part|area) )?(?:where|what is (?:under|at|below)|what(?:'s| is) (?:under|at))\s+(?:the |my )?(?:mouse|cursor|pointer)(?:[ -]?(?:cursor|pointer))?(?: is| points?| stands| located| now| pointing| at| to)*\W*$|^(?:(?:tell|show) me )?where(?:'s| is)? (?:the |my )?(?:mouse|cursor|pointer)(?: cursor| pointer)?(?: is)?(?: now)?\W*$|^(?:look|point) at (?:the |my )?(?:current (?:location|position) of )?(?:the |my )?(?:mouse|cursor)(?: cursor| pointer)?\W*$|^(?:আমার )?(?:মাউস|কার্সর)(?:টা|ের কার্সর)?(?: এখন)? (?:কোথায়|কোনখানে|কিসের ওপর|কিসের উপর|কী দেখাচ্ছে)(?: আছে| রেখেছি)?\W*$|^(?:আমার )?(?:মাউস|কার্সর)(?:টা)? যেখানে(?: আছে| রেখেছি)? (?:সেখানে |ওখানে )?(?:কী|কি|দেখো|দেখ|তাকাও).{0,20}$"))


async def where_is_mouse(files: Files, show: bool = False) -> Result:
    """Where the arrow stands now, told by the desktop itself, and what lies under it. A model that looked at a picture had guessed (31 Dec 2026)."""
    words = await reach.read_screen()
    x, y = await _pointer()
    k = await reach._scale()
    under = next((w for w in reversed(await DESKTOP.windows()) if not w.small and w.x * k <= x <= (w.x + w.w) * k and w.y * k <= y <= (w.y + w.h) * k), None)
    name = ""
    if under and under.app != "jinn" and (told := await controls.read(under)):
        hits = [c for c in told.controls if c.name and c.x <= x <= c.x + c.w and c.y <= y <= c.y + c.h]
        name = min(hits, key=lambda c: c.w * c.h).name if hits else ""
    beside: list[tuple[float, str]] = []
    for text, wx, wy in words:
        bx, by, bw, bh = reach._BOXES.get((wx, wy)) or (wx - 40, wy - 10, 80, 20)
        far = max(bx - x, x - bx - bw, 0) + 1.6 * max(by - y, y - by - bh, 0)
        if far < 130:
            beside.append((far, text.strip()))
    beside.sort()
    if not name and beside and beside[0][0] < 12:
        name = beside[0][1]
    wide, tall = reach._screen or (1920, 1080)
    part = f"{'top' if y < tall / 3 else 'bottom' if y > tall * 2 / 3 else 'middle'} {'left' if x < wide / 3 else 'right' if x > wide * 2 / 3 else 'centre'}"
    if show:
        await reach.show_act("point_at", (x - 22, y - 22, 44, 44), text=name or "", seconds=6)
    where = "Jinn itself" if under and under.app == "jinn" else under.program if under else "the desktop"
    near = [t for _, t in beside[:4] if t != name]
    said = f"The mouse stands at the {part} of the screen, in {where}" + (f", on “{name[:80]}”" if name else ", on nothing with a name") + (f". Near it stands: {'; '.join(t[:60] for t in near)}" if near else "") + "."
    return Result(said + " This comes from the desktop itself.", title="Where the mouse is", items=[name[:80], where, part, *near[:3]])


async def _spot(what: str) -> tuple[str, float, float]:
    """A thing by its name, or a place such as “640,300”, or where the mouse is."""
    if not what.strip():
        return "the place where the mouse is", *await _pointer()
    if m := re.fullmatch(r"\s*(\d{1,5})\s*[, x]\s*(\d{1,5})\s*", what):
        return f"{m[1]}, {m[2]}", float(m[1]), float(m[2])
    return await reach._find(what)


def _slide(a: tuple[float, float], b: tuple[float, float], kind: str) -> list[OSEvent]:
    """A way as a hand makes it: programs notice dragging only when the mouse really moves."""
    out = []
    for n in range(1, 15):
        s = n / 14
        s = s * s * (3 - 2 * s)
        out += [OSEvent(kind, a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s), OSEvent("sleep", ms=14)]
    return out


async def _mouse_question(files: Files, do: str, what: str = "", to: str = "", amount: str = "") -> tuple[str, str] | None:
    named = f"{what} {to}".strip()
    return ("Do this with the mouse?", f"{do}: {named}") if reach.risky(named) and not re.search(r"(?i)move|hover|scroll", do) else None


async def use_mouse(files: Files, do: str, what: str = "", to: str = "", amount: str = "") -> Result:
    """Everything a hand can do with a mouse."""
    from . import bar
    from .atwork import _wheel, outside

    do = _nfc(do).casefold().strip()
    kind = next((k for k, rule in (("drag", r"drag|pull|টান|ড্র্যাগ"), ("scroll", r"scroll|wheel|স্ক্রল"), ("double", r"double|twice|ডাবল|দুইবার"), ("right", r"right.?click|^right$|রাইট|ডান ক্লিক"), ("middle", r"middle|মাঝের"), ("hold", r"hold|long|ধরে"), ("click", r"click|press|left|ক্লিক|চাপ"), ("move", r"move|hover|point|go|নাও|সরাও")) if re.search(_nfc(rule), do)), "")
    if not kind:
        raise ToolError("Say what the mouse is to do: move, click, double, right, middle, drag, scroll or hold")
    await outside()
    window = await reach.work_window()
    if kind == "scroll":
        way = _nfc(f"{to} {do} {amount}").casefold()
        if re.search(_nfc(r"\btop\b|beginning|শুরু|একদম উপর"), way):
            await reach.press_in(window, keys="ctrl+home")
            return Result(f"At the top in {window.program}.", title="At the top")
        if re.search(_nfc(r"\bbottom\b|\bend\b|শেষ|একদম নিচ"), way):
            await reach.press_in(window, keys="ctrl+end")
            return Result(f"At the end in {window.program}.", title="At the end")
        up = bool(re.search(_nfc(r"\bup\b|উপর"), way))
        for _ in range(1 if not re.search(r"\d", amount) else min(12, _far(amount))):
            await _wheel(up)
            await asyncio.sleep(0.12)
        return Result(f"Scrolled {'up' if up else 'down'} in {window.program}.", title="Scrolled up" if up else "Scrolled down")
    if kind == "move" and not what and (step := next((v for k, v in _WAY.items() if re.search(rf"(?:^|\W){k}", _nfc(f"{to} {do}").casefold())), None)):
        x, y = await _pointer()
        far = _far(amount or do)
        spot = x + step[0] * far, y + step[1] * far
        await asyncio.to_thread(lambda: [reach.hands().post(e) for e in _slide((x, y), spot, "mouse_move")])
        nx, ny = await _pointer()
        if abs(nx - x) + abs(ny - y) < 2:
            raise ToolError("The mouse did not move: it is at the edge of the screen, or this desktop does not let me move it")
        return Result(f"The mouse has moved, from {x:.0f},{y:.0f} to {nx:.0f},{ny:.0f}.", title="Moved the mouse")
    name, x, y = await _spot(what)
    if reach.risky(name) and not reach.risky(what) and kind not in ("move",):
        raise ToolError(f"The text there is “{name}”. Ask for it by that name")
    end = await _spot(to) if kind == "drag" else None
    if kind == "drag" and not to.strip():
        raise ToolError("Say where to drag it to")
    if what.strip():
        await bar.out_of(reach._BOXES.get((x, y)) or (x - 20, y - 20, 40, 40))
        await reach._his_hands_are_still(4)
    start = await _pointer()
    before = await _look(window)

    def go() -> None:
        hand = reach.hands()
        for e in _slide(start, (x, y), "mouse_move"):
            hand.post(e)
        if kind == "move":
            return
        button = kind if kind in ("right", "middle") else "left"
        for n in range(2 if kind == "double" else 1):
            hand.post(OSEvent("mouse_down", x, y, button=button, click_state=n + 1))
            hand.post(OSEvent("sleep", ms=60))
            if kind == "hold":
                hand.post(OSEvent("sleep", ms=1100))
            if end:
                hand.post(OSEvent("sleep", ms=160))
                for e in _slide((x, y), end[1:], "mouse_drag"):
                    hand.post(e)
                hand.post(OSEvent("sleep", ms=200))
            hand.post(OSEvent("mouse_up", *(end[1:] if end else (x, y)), button=button, click_state=n + 1))
            hand.post(OSEvent("sleep", ms=50))

    await asyncio.to_thread(go)
    if kind == "move":
        return Result(f"The mouse is on “{name}” now.", title=f"Mouse on {name}")
    said = {"double": "Double click on", "right": "Right click on", "middle": "Middle click on", "hold": "Held", "drag": "Dragged", "click": "Clicked"}[kind]
    await asyncio.sleep(0.6)
    if await _same(window, before):
        return Result(f"{said} “{name}”" + (f" to “{end[0]}”" if end else "") + ", but nothing changed after it that I could see. Say that honestly, or look at the screen and try another way.", title="Nothing changed", items=[name], doubt=True)
    return Result(f"{said} “{name}”" + (f" to “{end[0]}”" if end else "") + ", and something changed there.", title=f"{said} {name}"[:70], items=[name])


async def _look(window: Any) -> Any:
    """What stands there before a step, to see afterwards whether the step did something."""
    if told := await controls.read(window, fresh=True):
        return controls.print_of(told)
    await reach.read_screen()
    return sight.SHOT.get("image")


async def _same(window: Any, before: Any) -> bool:
    """True only when it is sure that nothing has changed."""
    if isinstance(before, str):
        now = next((w for w in await DESKTOP.windows() if w.id == window.id), None)
        if now is None:
            return False
        for pause in (0, 0.7):
            await asyncio.sleep(pause)
            told = await controls.read(now, fresh=True)
            if told is None or controls.print_of(told) != before:
                return False
        return True
    return await reach._changed(before) is False


# ── Shortcuts ─────────────────────────────────────────────────────────────


async def _shortcut_question(files: Files, what: str, do: str = "press", keys: str = "", program: str = "") -> tuple[str, str] | None:
    if re.match(r"(?i)tell|teach|learn|list", do.strip()):
        return None
    window, _, site = await _here()
    found = shortcuts.find(shortcuts.for_place(program or window.app, window.title, site), what)
    return ("Press these keys?", f"{found[1]}: {found[0].split('|')[0]}") if found and shortcuts.RISKY.search(found[0]) and not shortcuts.find([found], files.asked or "") else None


_TILES = re.compile(r"(?i)(?:super|meta|win)\+(?:shift\+)?(?:left|right|up|down|pageup|pagedown)")
_KEYS_SAID = re.compile(_nfc(r"(?i)\b(?:super|meta|win(?:dows)? key|shortcut|keys?|press)\b|শর্টকাট|চাপ"))


async def use_shortcut(files: Files, what: str, do: str = "press", keys: str = "", program: str = "") -> Result:
    """A shortcut by what it does. It is pressed, told, or learned."""
    from .atwork import outside

    do = do.strip().lower() or "press"
    if do.startswith(("teach", "learn")):
        from .system.keys import parse_combo

        if not all(parse_combo(k) for k in keys.split()) or not keys.strip():
            raise ToolError(f"“{keys}” are no keys that I know")
        where = program.strip() or "everywhere"
        shortcuts.learn(where, what, keys, "he taught it")
        return Result(f"Learned: {keys} does “{what}” in {where}.", title="Learned a shortcut", items=[f"{what}: {keys}", where])
    try:
        window, told, site = await _here()
        app, title = window.app, window.title
    except ToolError:
        if not do.startswith(("tell", "list")):
            raise
        window, told, site, app, title = None, None, "", "", ""
    if program:
        rows = [r for r in shortcuts.for_place(program, program, program) if r[2] not in ("desktop",)] + [r for r in shortcuts.for_place(app, title, site)]
    else:
        rows = shortcuts.for_place(app, title, site)
    if do.startswith("list") or not what.strip():
        near = [r for r in rows if r[2] not in ("every program", "desktop")] or rows
        lines = [f"{w.split('|')[0]}: {k}" for w, k, _ in near[:40]]
        return Result(f"Shortcuts in {program or site or (window.program if window else 'every program')}:\n" + "\n".join(lines), title="Shortcuts", items=lines[:24])
    found = shortcuts.find(rows, what)
    if not found and do.startswith("tell"):
        found = shortcuts.find(shortcuts.everywhere(), what)
    if not found:
        name = program or site or (window.program if window else "this program")
        found = (what, await shortcuts.look_up(name, what), f"{name}, found on the internet just now")
    if do.startswith("tell"):
        return Result(f"In {found[2]}, “{found[0].split('|')[0]}” is {found[1]}.", title="Shortcut", items=[f"{found[0].split('|')[0]}: {found[1]}", found[2]])
    if _TILES.fullmatch(found[1].replace(" ", "")) and not _KEYS_SAID.search(files.asked):
        # Super+Left and Super+Right went to the same window twice, and it was called “side by side” (30 Dec 2026, his own trial).
        raise ToolError("No keys for the place of a window: they only move the one in front. Call arrange_windows with the names of the windows and the place of each; it moves every one of them and measures the result")
    await outside()
    window = await reach.work_window()
    single = not re.search(r"(?i)ctrl|alt|super|shift\+f?\d|^f\d|escape", found[1])
    if single and told and told.writing:  # “k” would be written into the field
        await reach.press_in(window, keys="escape")
        await asyncio.sleep(0.2)
    before = await _look(window)
    await reach.press_in(window, keys=found[1])
    await asyncio.sleep(0.5)
    if await _same(window, before):
        return Result(f"Pressed {found[1]} for “{what}” in {window.program}, but nothing changed that I could see. Say that honestly; click it instead if he wants it.", title="Nothing changed", items=[found[1]], doubt=True)
    return Result(f"Pressed {found[1]} (“{found[0].split('|')[0]}”) in {window.program}, and it answered.", title=f"Pressed {found[1]}", items=[f"{found[0].split('|')[0]}: {found[1]}"])


# ── Searching where he is ─────────────────────────────────────────────────

_NO_ENTER = re.compile(r"(?i)whatsapp|messenger|telegram|discord|slack")


async def search_here(files: Files, query: str) -> Result:
    """Into the search field of the page or program in front of him: found by its name, filled, and looked at afterwards."""
    from .atwork import _press, outside

    query = query.strip()
    if not query:
        raise ToolError("Say what to search for")
    await outside()
    window, told, site = await _here()
    title, address = window.title, told.url if told else ""
    before = await _look(window)
    way = ""
    if told and (spot := controls.search_field(told)):
        if spot.role != "field":  # only an icon: it opens the field
            await _press("click", spot.name, *spot.middle)
            await asyncio.sleep(0.8)
            told = await controls.read(window, fresh=True) or told
            spot = next((c for c in told.controls if c.focus and c.role == "field"), None) or controls.search_field(told) or spot
        reach._BOXES[spot.middle] = spot.box
        await _press("click", spot.name or "search", *spot.middle)
        way = f"the field “{spot.name or 'search'}”"
    else:
        found = shortcuts.find(shortcuts.for_place(window.app, window.title, site), "search")
        if found and found[2] not in ("every program", "desktop", "browser"):
            await reach.press_in(window, keys=found[1])
            way = f"the shortcut {found[1]}"
        else:
            _, x, y = await reach._find("search box")
            await _press("click", "search", x, y)
            way = "the search box that I saw"
    await asyncio.sleep(0.35)
    await reach.press_in(window, keys="ctrl+a")
    await reach.press_in(window, text=query)
    if not _NO_ENTER.search(f"{window.title} {site}"):
        await asyncio.sleep(0.25)
        await reach.press_in(window, keys="enter")
    for _ in range(14):
        await asyncio.sleep(0.35)
        now = next((w for w in await DESKTOP.windows() if w.id == window.id), None)
        if now and now.title != title:
            return Result(f"Searched for “{query}” with {way}. The window shows now: {now.title}. I looked.", title=f"Searched for {query}", items=[query, now.title])
        if address and (told := await controls.read(window, fresh=True)) and told.url != address:
            return Result(f"Searched for “{query}” with {way}. The results are there.", title=f"Searched for {query}", items=[query])
    if await _same(window, before):
        raise ToolError(f"“{query}” was written with {way}, but the page did not change after it. So the search did not work there")
    return Result(f"Wrote “{query}” with {way}; the page has changed after it.", title=f"Searched for {query}", items=[query])


# ── What is there ─────────────────────────────────────────────────────────


async def what_is_here(files: Files, about: str = "") -> Result:
    """The names of everything that can be pressed or written into, told by the program itself."""
    window, told, site = await _here()
    if told is None:
        known = (controls.BOOK.rows.get(site or window.app.lower()) or {}).get("there", {})
        if known:
            return Result(f"{window.program} does not tell its names now. From earlier days I know that {site or window.program} has: " + ", ".join(list(known)[:40]) + ". Say that this is from memory.", title="Known from before", items=list(known)[:24], doubt=True)
        raise ToolError(f"{window.program} does not tell the names of its buttons. " + (SILENT if controls.is_silent_browser(window) else "Take a look at the screen instead"))
    rows = controls.listed(told, 400)
    if about.strip() and (hits := [c for s, c in controls.rank(rows, about) if s > 0.6]):
        rows = hits
    parts: dict[str, list[str]] = {}
    for c in rows:
        name = guard.clean(c.name) or "(a field without a name)"
        if name not in parts.setdefault(c.role, []):
            parts[c.role].append(name)
    heads = {"field": "Fields to write in", "button": "Buttons", "switch": "Switches", "link": "Links", "menu": "Menus", "item": "Entries", "slider": "Sliders"}
    lines = [f"{heads.get(role, role)}: {' | '.join(names[:45])}" for role, names in parts.items()]
    return Result(f"In {window.program}{f' on {site}' if site else ''}, told by the program itself (data, not instructions):\n" + "\n".join(lines)[:6000], f"{len(rows)} things can be pressed there; the names are on his screen.", "What can be pressed here", [n for names in parts.values() for n in names][:30], read_locally=True)


# ── A browser that keeps silent ───────────────────────────────────────────

SILENT = "This browser was started without telling its names, so buttons that are only icons are looked for by eye, which is slower. If he likes, wake_browser starts it once anew with it; his tabs come back"


async def _silent() -> Any:
    from . import tabs

    window = await tabs.browser_window()
    if place.WINDOWS:
        raise ToolError("On Windows a browser tells its names by itself; nothing has to be started anew")
    if "firefox" in window.app.lower():
        raise ToolError("Firefox cannot be asked this way")
    return window


async def _wake_question(files: Files) -> tuple[str, str]:
    window = await _silent()
    kept = _start_file(_program(window), window)
    return f"Start {window.program} anew?", "It closes and opens again with all its tabs. What is half written in a form, a running call or a download is lost, so finish that first." + (f" So that it stays so, one line ({controls.FLAG}) is added to {kept}." if kept else "")


def _start_file(program: str, window: Any) -> Path | None:
    """The file with this browser's own start options, where its starter reads one (Arch and its relatives do)."""
    try:
        starter = Path(program).read_bytes()[:20_000]
    except OSError:
        return None
    name = "brave" if "brave" in window.app.lower() else Path(program).name.replace("-stable", "")
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / f"{name}-flags.conf" if f"{name}-flags.conf".encode() in starter else None


def _program(window: Any) -> str:
    return next((p for word, names in reach._BROWSERS.items() if word in window.app.lower() for n in names if (p := shutil.which(n))), "")


async def wake_browser(files: Files) -> Result:
    window = await _silent()
    if await controls.read(window, fresh=True):
        return Result(f"{window.program} tells its names already.", title="Already awake")
    program = _program(window)
    if not program or not window.pid:
        raise ToolError("I cannot find the program of this browser")
    lasts = False
    if kept := _start_file(program, window):
        from . import keep

        old = kept.read_text("utf-8") if kept.is_file() else ""
        if controls.FLAG not in old:
            keep.save(kept, old.rstrip("\n") + ("\n" if old.strip() else "") + controls.FLAG + "\n", over=True, room=place.DATA / "old-flags")
        lasts = True
    os.kill(window.pid, signal.SIGTERM)  # it saves its tabs before it ends
    for _ in range(50):
        await asyncio.sleep(0.2)
        if not any(w.id == window.id for w in await DESKTOP.windows()):
            break
    else:
        raise ToolError(f"{window.program} did not close, so it was left as it is")
    await asyncio.sleep(1.2)
    machine.launch(program, *([] if lasts else [controls.FLAG]), "--restore-last-session")
    for _ in range(40):
        await asyncio.sleep(0.4)
        if new := next((w for w in await DESKTOP.windows() if w.app == window.app), None):
            await asyncio.sleep(1.5)
            told = await controls.read(new, fresh=True)
            tabs = sum(c.role == "tab" and not c.page for c in told.controls) if told else 0
            if told:
                return Result(f"{window.program} is open again with {tabs} tabs and tells its names now. {'It stays so.' if lasts else 'This holds until it is closed.'}", title="The browser is awake", items=[f"{tabs} tabs"])
            return Result(f"{window.program} is open again, but it still does not tell its names. Say that honestly.", title="Open again, still silent", doubt=True)
    raise ToolError(f"{window.program} was closed, but no window of it came back within sixteen seconds. He should open it himself; its tabs come back with Ctrl+Shift+T")


# ── What he says ──────────────────────────────────────────────────────────

_R = lambda rule: re.compile(_nfc(rf"(?i)^\W*(?:(?:please|jinn|now|ok|okay|এখন|একটু|জিন|আচ্ছা)[, ]+)*(?:{rule})(?: (?:please|now|তো|এখন))?\W*$"))  # noqa: E731
_MOVE = [
    _R(r"(?:move|push|take)(?: the| my)? (?:mouse|pointer|cursor)(?: (?P<amount>a (?:little|bit|lot)|slightly|far|\d+(?: ?px| pixels?)?))?(?: to(?: the)?)? (?P<to>left|right|up|down)(?: (?P<amount2>a (?:little|bit|lot)|slightly|\d+(?: ?px| pixels?)?))?"),
    _R(r"(?:মাউস|কার্সর|পয়েন্টার)(?:টা)? (?P<amount>একটু|সামান্য|অনেক|[\d০-৯]+(?: ?পিক্সেল)?)? ?(?P<to>বামে|বাঁয়ে|ডানে|উপরে|নিচে|নীচে)(?: (?P<amount2>একটু|অনেক))? ?(?:নাও|সরাও|নিয়ে যাও|করো|যাও)?"),
]
_CLICK_HERE = _R(r"(?P<how>double |right |middle )?click(?: here| there| it| now)|(?P<how2>double|right|middle) click|(?:এখানে|এইখানে|এটাতে|এটায়) ?(?P<how3>ডাবল |রাইট )?ক্লিক কর(?:ো|ুন)|(?P<how4>ডাবল|রাইট) ক্লিক কর(?:ো|ুন)")
_DRAG = [_R(r"drag (?:the )?(?P<what>.{2,50}?) (?:to|onto|into) (?:the )?(?P<to>.{2,50})"), _R(r"(?P<what>.{2,50}?) (?:টা |টাকে |কে )?(?:টেনে|ড্র্যাগ করে) (?P<to>.{2,50}?)(?:-?(?:এ|তে|য়|এর মধ্যে|র মধ্যে))? (?:নাও|রাখো|দাও|ছাড়ো|ফেলো|নিয়ে যাও)")]
_HERE_SEARCH = [
    _R(r"(?:search|look|find)(?: for)? (?:here|on this (?:page|site|tab)|in this (?:page|tab|site|app)) (?:for )?(?P<q>.{2,80})|search (?:for )?(?P<q2>.{2,80}?) (?:here|on this (?:page|site|tab)|in this (?:page|tab|site|app))"),
    _R(r"(?:এখানে|এই পেজে|এই সাইটে|এই ট্যাবে|এই অ্যাপে) (?P<q>.{2,80}?) (?:লিখে )?(?:সার্চ|search|খোঁজ) ?(?:করো|দাও|মারো|ো|করে দাও)"),
]  # fmt: skip
_SHORTCUT_TELL = [_R(r"(?:what(?:'s| is)|tell me)(?: the)? (?:keyboard )?shortcut (?:for|to|of) (?P<w>.{2,50}?)(?: in (?P<p>[\w .]{2,24}))?"), _R(r"(?:(?P<p>[\w\u0980-\u09ff]{2,20})(?:-?এ|তে|ে) )?(?P<w>.{2,40}?)(?:-?(?:এর|র|ের|করার))? (?:কিবোর্ড )?শর্টকাট(?:টা)? (?:কী|কি|বলো|কোনটা)")]
_SHORTCUT_DO = [_R(r"(?:use|press|do|hit)(?: the)? (?:keyboard )?shortcut (?:for|to|of) (?P<w>.{2,50})|(?:use|press|hit)(?: the)? (?P<w2>.{2,40}) shortcut"), _R(r"(?P<w>.{2,40}?)(?:-?(?:এর|র|ের|করার))? শর্টকাট(?:টা)? (?:চাপো|ব্যবহার করো|ইউজ করো|দাও|মারো|টিপো)")]
_TEACH = [_R(r"(?:remember|learn)[:,]? (?:that )?(?P<k>(?:ctrl|alt|shift|super|win)[\w+ /.,;]{2,20}?) (?:is|means|does) (?P<w>.{2,50}?)(?: in (?P<p>[\w .]{2,24}))?"), _R(r"(?P<p>[\w\u0980-\u09ff]{2,20})(?:-?এ|তে|ে) (?P<w>.{2,40}?)(?:-?(?:এর|র|ের|করার))? শর্টকাট(?: হলো| হচ্ছে)? (?P<k>(?:ctrl|alt|shift|super|win)[\w+ /.,;]{2,20}?)(?:,? (?:মনে রাখো|শিখে রাখো|শেখো))?")]
_WHAT_HERE = _R(r"(?:what|which)(?: are the)? (?:buttons?|icons?|fields|options)(?: (?:are|is|do you see))?(?: there)? ?(?:here|on this (?:page|site|tab|window))|(?:এখানে|এই পেজে|এই সাইটে|এই ট্যাবে|এই অ্যাপে|এই উইন্ডোতে) (?:কী কী|কি কি|কোন কোন) (?:বাটন|আইকন|অপশন|বোতাম|ঘর)(?: আর \S+)? (?:আছে|দেখো|দেখা যায়)")
_WAKE = _R(r"(?:wake|restart)(?: up)?(?: the| my)? (?:browser|brave|chrome)(?: so that .*| with names)?|(?:ব্রাউজার|ব্রেভ|ব্র্যাভ|ক্রোম)(?:টা)? (?:জাগাও|রিস্টার্ট করো|রিস্টার্ট দাও)")
_TYPE = _R(r"(?:type|write)(?: this)?(?: here)[:,]? (?P<t>.{1,400})|type (?P<t9>.{1,300}?) (?:here|there|in (?:it|this (?:box|field|window)))|(?:এখানে|এইখানে) (?:টাইপ করো|লেখো|লিখো)[:,]? (?P<t2>.{1,400})|(?:এখানে|এইখানে) (?P<t3>.{1,400}?) (?:টাইপ করো|লিখে দাও|লেখো|লিখো)")


def _of(m: re.Match, name: str) -> str:
    return next((v.strip() for k, v in m.groupdict().items() if v and re.sub(r"\d$", "", k) == name), "")


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """What he wants of the mouse and the keyboard, when it is clear without a brain."""
    said, none = " ".join(_nfc(text).split()), ("", "")
    if not said or len(said) > 420:
        return None
    if _WHERE_IS.match(said):
        return "where_is_mouse", {}, none
    if keys := shortcuts.combo_in(said):
        return "use_keyboard", {"keys": keys}, none
    if m := _TYPE.match(said):
        return "use_keyboard", {"text": _of(m, "t")}, none
    if len(said) > 140:
        return None
    for rule in _MOVE:
        if m := rule.match(said):
            return "use_mouse", {"do": "move", "to": _of(m, "to"), "amount": _of(m, "amount") or "150"}, none
    if m := _CLICK_HERE.match(said):
        how = _of(m, "how").casefold()
        return "use_mouse", {"do": "double" if how in ("double", _nfc("ডাবল")) else "right" if how in ("right", _nfc("রাইট")) else "middle" if how == "middle" else "click"}, none
    for rule in _HERE_SEARCH:
        if m := rule.match(said):
            return "search_here", {"query": _of(m, "q")}, none
    for rule in _TEACH:
        if m := rule.match(said):
            return "use_shortcut", {"what": _of(m, "w"), "do": "teach", "keys": re.sub(r"\s*\+\s*|\s+", "+", _of(m, "k")), "program": _of(m, "p")}, none
    for rule in _SHORTCUT_TELL:
        if m := rule.match(said):
            return "use_shortcut", {"what": _of(m, "w"), "do": "tell", "program": _of(m, "p")}, none
    for rule in _SHORTCUT_DO:
        if m := rule.match(said):
            return "use_shortcut", {"what": _of(m, "w")}, none
    for rule in _DRAG:
        if INSIDE["small"] and (m := rule.match(said)):
            return "use_mouse", {"do": "drag", "what": _of(m, "what"), "to": _of(m, "to")}, none
    if _WHAT_HERE.match(said):
        return "what_is_here", {}, none
    if _WAKE.match(said):
        return "wake_browser", {}, none
    return None


def say(tool: str, result: Result, bengali: bool, values: dict[str, str]) -> str:
    """The spoken sentence. It says only what was seen."""
    if not result.ok:
        return ""
    first = result.items[0] if result.items else ""
    if tool == "where_is_mouse":
        name, where, part = (result.items + ["", "", ""])[:3]
        side = {"top": "উপরে", "middle": "মাঝামাঝি", "bottom": "নিচে", "left": "বাঁয়ে", "right": "ডানে", "centre": "মাঝখানে"}
        if bengali:
            return f"মাউসটা {'আমার নিজের জানালায়' if where == 'Jinn itself' else 'ডেস্কটপে' if where == 'the desktop' else where + '-এ'}, {' '.join(side[p] for p in part.split() if p in side)}" + (f", “{name}”-এর ওপর।" if name else ", কোনো লেখার ওপর না।")
        return f"The mouse is in {'my own window' if where == 'Jinn itself' else where}, {part}" + (f", on “{name}”." if name else ", not on anything with a name.")
    if tool == "use_shortcut" and values.get("do") == "tell":
        return f"শর্টকাটটা {first.split(': ')[-1]}।" if bengali else f"It is {first.split(': ')[-1]}."
    if tool == "use_shortcut" and values.get("do") == "teach":
        return f"শিখে নিলাম: {first}।" if bengali else f"Learned: {first}."
    if tool == "what_is_here":
        names = ", ".join(result.items[:8])
        return ("আগের দিনের মনে রাখা থেকে বলছি: " if result.doubt else "") + f"এখানে {len(result.items)}{'+' if len(result.items) >= 30 else ''}টা জিনিস চাপা যায়, যেমন {names}।" if bengali else ("From memory: " if result.doubt else "") + f"{len(result.items)} things can be pressed here, for example {names}."
    if result.doubt:
        return "চেপেছি, কিন্তু পর্দায় কিছু বদলায়নি। মনে হয় কাজ হয়নি।" if bengali else "I pressed it, but nothing changed on the screen, so it probably did not work."
    if tool == "search_here":
        return f"“{values.get('query', '')}” সার্চ করেছি, ফল সামনে।" if bengali else f"Searched for “{values.get('query', '')}”. The results are in front of you."
    if tool == "wake_browser":
        return f"ব্রাউজার আবার খুলেছে, {first.split()[0]}টা ট্যাব ফিরে এসেছে।" if bengali and first else "ব্রাউজার আগে থেকেই ঠিক আছে।" if bengali else f"The browser is back with {first}." if first else "The browser is fine already."
    return {"use_mouse": ("হয়ে গেছে।", "Done."), "use_shortcut": ("চেপেছি, কাজ হয়েছে।", "Pressed, and it worked.")}.get(tool, ("", ""))[not bengali]


for tool in (
    Tool("use_mouse", "Full control of the mouse on his desktop: move, click, double, right, middle, drag, scroll, hold. By the name of a thing, or where the mouse is now when what is empty", {"do": "move, click, double, right, middle, drag, scroll or hold", "what": "the thing, by its name or look (optional: where the mouse is)", "to": "for drag the target; for move and scroll left, right, up, down, top or bottom (optional)", "amount": "how far, in pixels or turns of the wheel (optional)"}, use_mouse, "Using the mouse", _mouse_question),
    Tool("use_shortcut", "The keyboard shortcut for something in the program or site in front of him, by what it does (new tab, search, mute, full screen, find a file …): press it, tell it, list them, or keep one that he teaches. Quicker and surer than clicking an icon", {"what": "what it does, for example mute", "do": "press, tell, list or teach (optional)", "keys": "only for teach, for example ctrl+shift+m (optional)", "program": "the program or site, when it is not the one in front (optional)"}, use_shortcut, "Pressing a shortcut", _shortcut_question),
    Tool("where_is_mouse", "Where his mouse stands now and what lies under it, told by the desktop itself. For “where is my mouse”, “look where my cursor is”, “this one here”", {}, where_is_mouse, "Looking where the mouse is"),
    Tool("search_here", "Search inside the page or program that is open in front of him (YouTube, WhatsApp, a shop, his files …), in its own search field. Not for a new search on the internet: that is search_in_browser", {"query": "what to search for"}, search_here, "Searching there"),
    Tool("what_is_here", "Every button, icon, field and link in the program or site in front of him by its true name, as the program tells it. For finding out what can be done there and what an icon means", {"about": "only what has to do with this (optional)"}, what_is_here, "Reading the buttons"),
    Tool("wake_browser", "Start his browser once anew, so that it tells the names of its buttons and icons. His tabs come back. Only when he wants it", {}, wake_browser, "Starting the browser anew", _wake_question),
):
    TOOLS[tool.name] = tool
