"""What the first page of the desk shows, and the small things a writing box needs: his day, what runs in the background, the weather,
what was made for him, and his files by the first letters of their name (ui/room.js draws it)."""

from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import guard

_SKY: dict[str, Any] = {"at": 0.0, "is": None, "asks": False}


async def sky() -> None:
    """The weather of his town, asked at most every half hour, and never waited for."""
    if _SKY["asks"] or time.monotonic() - _SKY["at"] < 1800 and _SKY["is"]:
        return
    from .settings import SETTINGS
    from .tools import Files, ToolError
    from .weather import weather

    if not SETTINGS["share"]:
        return
    _SKY["asks"] = True
    try:
        bn, en = (await weather(Files())).items[:2]
        warm = re.search(r"is (-?\d+) degrees now and (?:the )?([^.]+)", en)
        _SKY.update(at=time.monotonic(), **{"is": {"warm": int(warm[1]), "town": en.split("In ", 1)[1].split(" it is")[0], "en": warm[2].strip(), "town_bn": bn.split(":")[0], "bn": bn.split("ডিগ্রি,")[1].split("।")[0].strip() if "ডিগ্রি," in bn else ""}} if warm else {})
    except (ToolError, ValueError, IndexError, KeyError, TypeError):
        pass
    finally:
        _SKY["asks"] = False


def today(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What is open today, with its hour first; then what has none."""
    end = (datetime.now().replace(hour=0, minute=0, second=0) + timedelta(days=1, hours=12)).timestamp()
    due = sorted((r for r in rows if r.get("at") and r["at"] < end), key=lambda r: r["at"])
    return [{k: r.get(k) for k in ("id", "kind", "text", "at", "repeat")} for r in [*due, *(r for r in rows if not r.get("at"))]][:8]


def jobs() -> list[dict[str, Any]]:
    from . import coder, lu

    out = []
    if (work := coder.STATE.get("work")) and work.state in ("working", "asks", "done", "ready", "failed"):
        plan = work.plan or []
        done = sum(1 for p in plan if isinstance(p, dict) and p.get("state") == "done")
        out.append({"who": "code", "text": f"{work.root.name}: {work.task}"[:140], "state": "ready" if work.state in ("done", "ready") else work.state, "part": round(done / len(plan), 2) if plan and work.state == "working" else None})
    told = lu.shown()
    goal = told["goal"]
    for t in told["tasks"]:
        if t["state"] in ("working", "waiting", "asks") or t["state"] in ("done", "partly", "failed") and (t.get("ended") or 0) > time.time() - 86400:
            plan = (goal or {}).get("plan") or [] if t["id"] == told["now"] else []
            out.append({"who": "lu", "text": str(t["wish"])[:140], "state": t["state"], "part": round(sum(p["state"] in ("done", "ok") for p in plan) / len(plan), 2) if plan else None})
    order = {"asks": 0, "working": 1, "ready": 2, "done": 3, "partly": 3, "failed": 3, "waiting": 4}
    return sorted(out, key=lambda j: order.get(j["state"], 5))[:8]


def made(most: int = 60) -> list[dict[str, Any]]:
    """What Jinn has made, changed or fetched for him, the newest first; only what is still there."""
    from .journal import JOURNAL

    home, out = Path.home(), []
    for f in reversed(JOURNAL.files):
        p = Path(f["path"])
        if p.exists() and not guard.PLACE.search(str(p)):
            out.append({"path": str(p), "name": p.name, "folder": str(p.parent).replace(str(home), "~"), "did": f.get("did", ""), "time": f["time"], "dir": bool(f.get("folder"))})
        if len(out) >= most:
            break
    return out


_PROGRAMS: dict[str, Any] = {"at": -1e9, "rows": []}
_MARKS = ("package.json", "pyproject.toml", "Cargo.toml", "go.mod", "requirements.txt", "setup.py", "index.html", "pom.xml", "build.gradle", "CMakeLists.txt", "Makefile", "composer.json", "pubspec.yaml")


def programs(most: int = 24) -> list[dict[str, Any]]:
    """Folders of his in which a program is made, the one he touched last first."""
    if time.monotonic() - _PROGRAMS["at"] < 120:
        return _PROGRAMS["rows"]
    home, found, end = Path.home(), [], time.monotonic() + 1.5
    level = [home]
    for _ in range(4):
        below = []
        for folder in level:
            if time.monotonic() > end:
                break
            try:
                inside = [p for p in folder.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith((".", "_")) and p.name not in ("node_modules", "venv", "Library", "snap", "AppData", "Pictures", "Music", "Videos")]
            except OSError:
                continue
            for p in inside:
                if (p / ".git").exists() or any((p / m).is_file() for m in _MARKS):
                    try:
                        last = max((q.stat().st_mtime for q in [p, *list(p.iterdir())[:80]]), default=0)
                    except OSError:
                        last = 0
                    found.append({"name": p.name, "path": str(p), "folder": str(p.parent).replace(str(home), "~"), "time": int(last)})
                else:
                    below.append(p)
        level = below[:400]
    _PROGRAMS.update(at=time.monotonic(), rows=sorted(found, key=lambda f: -f["time"])[:most])
    return _PROGRAMS["rows"]


def by_name(text: str, most: int = 7) -> list[dict[str, str]]:
    from .tools import Files, ToolError, find_files

    files = Files()
    if len(text.strip()) < 2:
        return [{"name": m["name"], "path": m["path"].replace(str(Path.home()), "~"), "folder": m["folder"]} for m in made(most)]
    try:
        cards = find_files(files, text[:80]).cards
    except ToolError:
        return []
    out = []
    for n in range(1, min(len(cards), most) + 1):
        try:
            p = files.path(f"file {n}")
        except ToolError:
            continue
        out.append({"name": p.name, "path": str(p).replace(str(Path.home()), "~"), "folder": str(p.parent).replace(str(Path.home()), "~")})
    return out


async def shown(find: str | None = None) -> dict[str, Any]:
    from .agenda import AGENDA

    if find is not None:
        return {"files": await asyncio.to_thread(by_name, find)}
    asking = asyncio.create_task(sky())
    asking.add_done_callback(lambda t: t.exception() if not t.cancelled() else None)
    if not _SKY["is"]:
        await asyncio.wait({asking}, timeout=1.2)
    return {"today": today(AGENDA.open()), "jobs": await asyncio.to_thread(jobs), "weather": _SKY["is"], "made": await asyncio.to_thread(made, 24)}
