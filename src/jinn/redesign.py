"""Jinn changes its own design when Saif asks for it: colours, folders, animations, words on the page.

It knows how it is made from two places: the page of craft in skills/8-own-design.md, and an index
that is read out of the real files every time, so it never grows old. The brain first picks the
pieces of code it needs, then writes exact replacements. They are tried on a copy, the old files are
kept, and if the new page does not report that it is alive, the old one comes back by itself.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError

UI = Path(__file__).parent / "ui"
KEPT = Path(os.environ.get("JINN_LOOKS", place.DATA / "looks"))
GUIDE = Path(__file__).parent / "skills" / "8-own-design.md"
_CLOSED = {"three.js", "temml.js", "alive.js"}
# What a change of the look never needs: other addresses, code out of text, and the question he answers with yes or no.
_NEVER = re.compile(r"https?://|\beval\(|new Function|\bimport\(|innerHTML|insertAdjacentHTML|document\.write|/api/(?:confirm|command|terminal|key)|WebSocket|sendBeacon")
_PLACE = re.compile(r"^ {0,4}(?:(?:async )?function (\w+)|const (\w+) = (?:\(|\{|async|\[|h\()|(\w+)\((?:m, files|m|\w+)?\) \{ //|// ── (.+?) ─|(\w+): \[\"#|/\* ── (.+?) ─|([#.][\w-]+)[^{]*\{)")
_alive: dict[str, Any] = {"at": 0.0, "error": ""}


def _files() -> list[Path]:
    return sorted(p for p in UI.iterdir() if p.suffix in (".js", ".css") and p.name not in _CLOSED)


def index() -> str:
    """Every piece of the page with its lines: what the brain looks at first."""
    told = []
    for path in _files():
        lines = path.read_text("utf-8").splitlines()
        head = " ".join(x.strip(" /*") for x in lines[:9] if not x.startswith(("(()", '  "use')))[:420]
        told.append(f"\n{path.name} ({len(lines)} lines): {head if path.suffix == '.js' else 'the styles'}")
        for n, line in enumerate(lines, 1):
            if found := _PLACE.match(line):
                note = line.split("//", 1)[1].strip()[:80] if "//" in line and not found[4] else ""
                told.append(f"  {n} {next(g for g in found.groups() if g)}{': ' + note if note else ''}")
    return "\n".join(told)


def _json(said: str) -> Any:
    try:
        return json.loads(said[said.index("{") : said.rindex("}") + 1], strict=False)
    except ValueError:
        raise ToolError("The brain did not answer in the form that is needed") from None


def blocks(said: str) -> tuple[str, list[dict[str, str]]]:
    """The changes as plain text: code inside JSON goes wrong too often."""
    found = re.findall(r"<<<FILE ([\w.-]+)[ \t]*\n<<<OLD[ \t]*\n(.*?)\n<<<NEW[ \t]*\n(.*?)\n?<<<END", said, re.S)
    if not found:
        raise ToolError("no block in the form <<<FILE, <<<OLD, <<<NEW, <<<END was found")
    about = re.search(r"ABOUT:\s*(.+)", said)
    return (about[1].strip()[:200] if about else "It looks different now."), [{"file": f, "old": old, "new": new} for f, old, new in found]


def pieces(chosen: Any) -> list[tuple[str, int, int]]:
    names, found, total = {p.name for p in _files()}, [], 0
    for one in (chosen.get("pieces") or [])[:8] if isinstance(chosen, dict) else []:
        name, first, last = str(one.get("file")), int(one.get("from", 0)), int(one.get("to", 0))
        if name in names and 0 < first <= last:
            last = min(last, first + 260)
            total += last - first
            if total <= 700:
                found.append((name, first, last))
    if not found:
        raise ToolError("It was not clear which part of the page is meant")
    return found


def tried(changes: Any) -> dict[str, str]:
    """The new files, if every replacement fits exactly and the code can be read. Nothing is written yet."""
    names, new = {p.name for p in _files()}, {}
    if not isinstance(changes, list) or not 0 < len(changes) <= 24:
        raise ToolError("no changes were given")
    for one in changes:
        name, old, text = str(one.get("file")), str(one.get("old", "")), str(one.get("new", ""))
        if name not in names or not old.strip():
            raise ToolError(f"{name}: there is no such file, or the old text is empty")
        now = new.get(name) or (UI / name).read_text("utf-8")
        if now.count(old) != 1:
            raise ToolError(f"{name}: this old text is there {now.count(old)} times, it must be exactly once: {old[:120]!r}")
        if _NEVER.search(text) or "/api/confirm" in old:
            raise ToolError(f"{name}: the change touches something that a design never touches")
        new[name] = now.replace(old, text)
    if len(json.dumps(changes)) > 60_000:
        raise ToolError("the change is too large")
    for name, text in new.items():
        if name.endswith(".css"):
            if text.count("{") != text.count("}"):
                raise ToolError(f"{name}: a bracket is missing")
        elif shutil.which("node"):
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as copy:
                copy.write(text)
                copy.flush()
                done = subprocess.run(["node", "--check", copy.name], capture_output=True, text=True, timeout=20)
            if done.returncode:
                raise ToolError(f"{name}: {' '.join(done.stderr.split())[:400]}")
    return new


def write(new: dict[str, str], wish: str) -> Path:
    keep = KEPT / time.strftime("%Y%m%d-%H%M%S")
    keep.mkdir(parents=True, exist_ok=True, mode=0o700)
    for name in new:
        shutil.copy2(UI / name, keep / name)
    (keep / "wish.json").write_text(json.dumps({"wish": wish, "files": sorted(new)}, ensure_ascii=False), "utf-8")
    for name, text in new.items():
        half = UI / f".{name}.new"
        half.write_text(text, "utf-8")
        half.replace(UI / name)
    return keep


def back(keep: Path | None = None) -> str:
    """The newest change is taken back, or the one that is named."""
    kept = [keep] if keep else sorted((p for p in KEPT.glob("2*") if (p / "wish.json").is_file()), reverse=True)[:1]
    if not kept:
        raise ToolError("There is no change of mine to take back")
    told = json.loads((kept[0] / "wish.json").read_text("utf-8"))
    for name in told["files"]:
        shutil.copy2(kept[0] / name, UI / name)
    (kept[0] / "wish.json").rename(kept[0] / "taken-back.json")
    return str(told["wish"])


def alive(error: str = "") -> None:
    _alive.update(at=time.monotonic(), error=error[:300])


async def _watch(keep: Path, since: float) -> None:
    """The new page has to say that it runs. If it reports a mistake or stays silent, the old one returns."""
    for _ in range(80):
        await asyncio.sleep(0.5)
        if _alive["at"] > since:
            if not _alive["error"]:
                return
            break
    if (keep / "wish.json").is_file():
        back(keep)


_waiting: set[asyncio.Task] = set()


async def change_own_design(files: Files, wish: str) -> Result:
    from . import brain, school

    wish = re.sub(r"\s+", " ", wish).strip()[:600]
    if len(wish) < 4:
        raise ToolError("Say what should look different")
    if not brain.nvidia_key():
        raise ToolError("For this the online brain is needed, and its key is not set")
    from . import book

    guide = GUIDE.read_text("utf-8").split("---", 2)[-1]
    if recipe := book.page(wish, 1, 0):
        guide += f"\n\n{recipe}"
    try:
        for again in range(3):
            first = await school.ask_teacher(f"{guide}\n\nThe pieces of the page, with the line where each begins:\n{index()}\n\nSaif wishes: {wish}\n\nWhich pieces must be read to do exactly this, and no more? Answer only with JSON: {{\"pieces\": [{{\"file\": \"city.js\", \"from\": 10, \"to\": 60}}]}}. At most 6 pieces, together at most 600 lines.", 4000, think=True)
            try:
                parts = pieces(_json(first))
                break
            except (ToolError, ValueError, TypeError):
                if again == 2:
                    raise ToolError("It was not clear which part of the page is meant. Say it with the name of the thing, for example the floor or the Music folder") from None
        shown = "\n\n".join(f"=== {name} lines {a}-{b} ===\n" + "\n".join((UI / name).read_text("utf-8").splitlines()[a - 1 : b]) for name, a, b in parts)
        ask = f"{guide}\n\n{shown}\n\nSaif wishes: {wish}\n\nDo exactly this and nothing else, in the same style of code. Answer in exactly this form, without JSON and without code fences, one block for every place that changes:\n\nABOUT: one short sentence on what is different now\n<<<FILE city.js\n<<<OLD\ntext copied exactly from above, unique in the file\n<<<NEW\nwhat stands there instead\n<<<END\n\nKeep every old text short but unique."
        wrong = ""
        for _ in range(3):
            said = await school.ask_teacher(ask + (f"\n\nYour last answer could not be used: {wrong}. Give the whole answer again, corrected." if wrong else ""), 14000, think=True)
            try:
                about, changes = blocks(said)
                new = await asyncio.to_thread(tried, changes)
                # A second reading: a change that only sounds right is not one.
                seen = "\n\n".join(f"{c['file']}\nOLD:\n{c['old']}\nNEW:\n{c['new']}" for c in changes)
                judged = await school.ask_teacher(f"{guide}\n\nThe code as it was:\n{shown}\n\nThe wish: {wish}\n\nThe changes:\n{seen}\n\nCheck like a strict reviewer. Would these changes really be seen on the screen as the wish says, all of it, and nothing else? Does every new option, property or name really get used by the code? Answer with the single word YES, or with NO and one sentence on what is wrong.", 4000, think=True)
                if not judged.strip().upper().startswith("YES"):
                    raise ToolError(f"on a second reading it does not do what he wished: {' '.join(judged.split())[:300]}")
                break
            except ToolError as exc:
                wrong = str(exc)
        else:
            raise ToolError(f"I tried three times and it was not right, so nothing was changed ({wrong[:160]})")
    except brain.BrainError as exc:
        raise ToolError(f"The online brain did not answer: {exc}") from None
    keep = await asyncio.to_thread(write, new, wish)
    task = asyncio.create_task(_watch(keep, time.monotonic()))
    _waiting.add(task)
    task.add_done_callback(_waiting.discard)
    return Result(f"{about} The page loads again now. The old look is kept: he can say “take the design change back”. Say in one sentence what is different.", title="My design is changed", items=[about, *sorted(new)], show={"reload": True})


async def undo_own_design(files: Files) -> Result:
    wish = await asyncio.to_thread(back)
    return Result(f"Taken back: {wish}. The page loads again now.", title="The old design is back", items=[wish], show={"reload": True})


TOOLS["change_own_design"] = Tool(
    "change_own_design", "Change Jinn's own look: its colours, folders on the map, file bodies, animations, floor, orb, cards or words on its page. Not for his websites", {"wish": "exactly what should be different, in English, with every detail he gave"},
    change_own_design, "Changing my own design", lambda files, wish: ("Change my own design?", f"{wish}\n\nThe old one is kept, and comes back by itself if the new one does not run."),
)  # fmt: skip
TOOLS["undo_own_design"] = Tool("undo_own_design", "Take back the last change of Jinn's own look", {}, undo_own_design, "Taking the change back")
