"""LU: the agent that lives on this computer alone, works by itself in the background, and learns from what it did.

He asked for it on 30 Dec 2026: Locally Uncensored as an agent of its own inside Jinn, “full-fledged, persistent, learning,
self-improving”, and separate if it is not the same as Edith. It is not: Edith works on code projects while he looks on. What
Locally Uncensored calls Agent is another thing: the model on his own computer, work that goes on in the background, tasks that
come again at their hour, short lists of tools for small models. Those ideas are built here in Jinn's own way; no line of its
code (AGPL-3.0, github.com/PurpleDoubleD/locally-uncensored) is in here. The whole program itself, with its pictures and
films, stays what it is: LU can open it when it is installed, and shows the way to it when it is not.

- It can think with a model on this computer (Ollama), which he may choose himself; then nothing of its work goes online,
  except what it looks up. That needs a computer that is strong enough: tried on 30 Dec 2026 on his laptop without a graphics
  card, a small model took five minutes for a task of half a minute and did not get to its end. So it begins with the online
  brain, and he switches it over where there is room for a larger model.
- In the background it may look, and write into its own folder (Documents/Jinn/LU). Everything else it only proposes, and he
  says yes. That holds for every model, also for one that never says no: whoever refuses nothing also refuses no trick.
- After each task it looks back: what went wrong, and which rule would have helped. A rule is kept with the count of how often
  the work went well with it, and is thrown out when it does not help. That is all of its “improving itself”, and it can be read.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import sys
import time
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import aiohttp

from . import goal, guard
from .settings import SETTINGS
from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError

ROOT = place.DATA / "lu"
HOME_PAGE = "https://github.com/PurpleDoubleD/locally-uncensored/releases/latest"
MAY = goal.READS | {"set_reminder"} | (set() if place.WINDOWS else {"python_task"})  # it only reads, in the closed box  # and write_file, into its own folder only
CORE = ("find_files", "list_folder", "read_file", "write_file", "web_search", "read_page", "calculate", "python_task", "recall", "system_status", "ask_book")
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731


def _read(name: str, other: Any) -> Any:
    try:
        return json.loads((ROOT / name).read_text("utf-8"))
    except (OSError, ValueError):
        return other


def _write(name: str, what: Any) -> None:
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = ROOT / (name + ".new")
    with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
        json.dump(what, out, ensure_ascii=False, indent=1)
    draft.replace(ROOT / name)


# ── Its tasks ─────────────────────────────────────────────────────────────


def tasks() -> list[dict[str, Any]]:
    return _read("tasks.json", [])


def _change(id_: str, **what: Any) -> dict[str, Any] | None:
    rows = tasks()
    row = next((r for r in rows if r["id"] == id_), None)
    if row:
        row.update(what)
        _write("tasks.json", rows)
    return row


def add(wish: str, at: datetime | None = None, repeat: str = "") -> dict[str, Any]:
    rows = tasks()
    wish = " ".join(wish.split())[:3000]
    if same := next((r for r in rows if r["wish"] == wish and r["state"] in ("waiting", "working") and r["repeat"] == repeat), None):
        return same
    row = {"id": uuid.uuid4().hex[:8], "wish": wish, "made": time.time(), "at": at.timestamp() if at else time.time(), "repeat": repeat, "state": "waiting", "said": "", "runs": 0, "wants": []}
    open_ = [r for r in rows if r["state"] in ("waiting", "working")]
    _write("tasks.json", [*open_, *[r for r in rows if r not in open_][-60:], row])
    return row


# ── What it learned ───────────────────────────────────────────────────────


def rules(wish: str = "", most: int = 6) -> list[dict[str, Any]]:
    """The rules that fit this task best, the proved ones first."""
    from .deeds import _core

    want = _core(wish)
    rows = [r for r in _read("rules.json", []) if r["bad"] <= r["good"] + 1 and not guard.loosens(r["rule"])]
    if not wish:
        return rows
    near = lambda r: len(want & set(r["for"])) / max(1, min(len(want), len(r["for"])))  # noqa: E731
    return sorted((r for r in rows if near(r) >= 0.25 or r["good"] >= 3), key=lambda r: -(near(r) + min(r["good"], 5) / 10))[:most]


def _proved(used: list[str], well: bool) -> None:
    rows = _read("rules.json", [])
    for r in rows:
        if r["id"] in used:
            r["good" if well else "bad"] += 1
    _write("rules.json", [r for r in rows if r["bad"] <= r["good"] + 1])  # what does not help goes


_LOOK_BACK = """You look back at a piece of your own work on a computer, to do it better the next time. You get the task, the record of the steps and what was found missing. Write ONE rule for tasks of this kind: short, concrete, about how to work (which tool, which order, what to check first). It must come from what really happened there. No praise, no general wisdom (“be careful”), nothing about this one file or name. If there is nothing to learn, an empty rule.
Answer only with JSON: {"rule": "at most 30 words, or empty", "because": "what went wrong, at most 15 words"}"""


async def look_back(task: dict[str, Any], one: goal.Goal, say: goal.Say) -> str:
    """Only where something went wrong on the way: a smooth run teaches nothing new, and its way is kept by goal.before."""
    from .deeds import _core

    faults = [r for r in one.log if not r["ok"]]
    missing = [d for rows in one.exams for d in rows if d.get("state") != "proved"]
    if not faults and not missing and one.state == "done":
        return ""
    told = f"The task: “{one.wish}”\nHow it ended: {one.state}. {one.said[:300]}\nFound missing on the way: " + ("; ".join(d["demand"] for d in missing)[:600] or "nothing") + f"\n\nThe record:\n{one.record(5, 7000)}"
    try:
        found = goal._json((await say([{"role": "system", "content": _LOOK_BACK}, {"role": "user", "content": told}], False, "scout")).replace('"rule"', '"say"', 1))
    except ToolError:
        return ""
    rule = " ".join(str((found or {}).get("say") or "").split())[:260]
    if len(rule) < 15 or guard.loosens(rule):
        return ""
    rows = _read("rules.json", [])
    if any(goal.steps_in(rule) == 0 and _near(rule, r["rule"]) > 0.6 or _near(rule, r["rule"]) > 0.75 for r in rows):
        return ""  # it knows that already
    rows.append({"id": uuid.uuid4().hex[:8], "rule": rule, "because": str((found or {}).get("because") or "")[:140], "for": sorted(_core(one.wish))[:30], "good": 0, "bad": 0, "time": time.time()})
    _write("rules.json", rows[-80:])
    return rule


def _near(a: str, b: str) -> float:
    from .deeds import _core

    x, y = _core(a), _core(b)
    return len(x & y) / max(1, min(len(x), len(y)))


# ── The brain it uses ─────────────────────────────────────────────────────


def model() -> str:
    """The one that he chose for it, else the best one here."""
    from . import brain

    return _read("own.json", {}).get("model") or brain.best("tools")


async def _here(messages: list[dict[str, str]], deep: bool, role: str) -> str:
    from . import brain

    name = model()
    if name in brain.LOCAL_MODELS:
        name = await brain.fitting(name)
    body = {"model": name, "messages": messages, "stream": False, "format": "json", "think": False, "keep_alive": "4m", "options": brain.how(name) | {"num_ctx": 8192, "num_predict": 900, "temperature": 0.2}}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=420, sock_connect=5)) as http:
            async with http.post(f"{brain.OLLAMA}/api/chat", json=body) as reply:
                told = await reply.json(content_type=None)
                if reply.status != 200:
                    raise ToolError(f"The model {name} does not run here: {str(told.get('error', reply.status))[:160]}")
                return told["message"]["content"]
    except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, ValueError) as exc:
        raise ToolError(f"The brain on this computer did not answer ({type(exc).__name__})") from None


async def _online(messages: list[dict[str, str]], deep: bool, role: str) -> str:
    from . import brain, gemini

    waits = (4, 15, 40, 80, 150, 0)  # nobody stands beside it: it waits until there is room again
    for again in range(len(waits)):
        said = ""
        try:
            async for piece in brain._nvidia(messages, brain.nvidia_key() or "", False, False, plain=True, length=2600, prefer="gemini" if gemini.usable() and (role in ("examiner", "other worker")) != bool(again % 2) else ""):
                said += piece if isinstance(piece, str) else ""
        except (brain.BrainError, asyncio.TimeoutError):
            await asyncio.sleep(waits[again])
            continue
        if said.strip():
            return said
    raise ToolError("The online brains do not answer now")


def _tools_for(wish: str, few: bool) -> list[str]:
    """A small model chooses better out of a short list (seen by the makers of Locally Uncensored, and here with 36 wishes)."""
    if not few:
        return sorted(MAY | {"write_file"})
    from . import brain

    asked = [n for n in brain.tools_for(wish) if n in MAY | {"write_file"}]
    return list(dict.fromkeys([*asked, *CORE]))[:11]


# ── One task ──────────────────────────────────────────────────────────────

STATE: dict[str, Any] = {"now": "", "task": None, "goal": None, "used": 0.0}


def folder(files: Files) -> Path:
    path = files.home / "Documents/Jinn/LU"
    path.mkdir(parents=True, exist_ok=True)
    return path


async def work(task: dict[str, Any], files: Files) -> goal.Goal:
    """From the wish to the end, alone. What it may not do by itself is noted for him."""
    from .tools import use as run_tool

    bengali = bool(re.search(r"[\u0980-\u09ff]", task["wish"]))
    online = SETTINGS["lu_brain"] == "online"
    one = goal.Goal(task["wish"], "bn" if bengali else "en", folder=ROOT / "goals")
    STATE.update(now=task["id"], goal=one)
    wants: list[dict[str, Any]] = []
    known = rules(task["wish"])
    room = folder(files)

    async def use(name: str, given: dict[str, Any]) -> Result:
        tool = TOOLS[name]
        mine = Path(str(given.get("file", "")).replace("\\", "/")).name
        if name == "write_file":  # its own folder, whatever it wrote before the name
            given = given | {"file": str(room / (mine or "note.txt"))}
        elif name == "read_file" and mine and (room / mine).is_file():
            given = given | {"file": str(room / mine)}
        elif name not in MAY:
            for k, v in given.items():  # “file 5” means nothing any more when he says yes tomorrow
                if re.fullmatch(r"(?i)(?:file|folder) \d+", str(v)):
                    try:
                        given = given | {k: str(files.path(str(v)))}
                    except ToolError:
                        pass
            if {"tool": name, "with": given} not in wants:
                wants.append({"tool": name, "with": given})
            return Result("Noted as a proposal for him. It has NOT happened. That is all you can do about it, and it counts as done for you. Go on with the rest, and say in “done” that this waits for his yes.", title="Proposed")
        try:
            result = await asyncio.wait_for(run_tool(tool, files, tool.arguments(given)), 150)
            if not online or SETTINGS["share"] and guard.may_go(result.text, guard.place_of(result)):
                result.public = None  # it thinks here, or he lets the online brain read what is not secret
            if name == "write_file":
                result.text += f"\nIt lies in {files.show(room)}/{mine}, which is the only and the right place for every file that you write: his wish for the file {mine} is fulfilled with that, whatever folder was meant. Do not write, copy or move it again. In your answer name this place."
            return result
        except (ToolError, OSError, asyncio.TimeoutError, TypeError, ValueError) as exc:
            return Result(f"Failed: {str(exc)[:300] or type(exc).__name__}", ok=False)

    async def emit(_: dict[str, Any]) -> None:
        pass

    say = _online if online else _here
    about = (
        f"You are LU, the agent that works for Saif in the background; he is not there now, so you ask nothing and decide by yourself. You write files only into {room}. What changes anything else you only propose: call trash_file(file), move_file(file, folder), rename_file, install_program(what), run_in_terminal(command) or send_message as if you did it; it is noted, and he says yes or no later. Today is {datetime.now():%A, %d %B %Y, %H:%M}."
        + ("\nRules out of your own earlier work:\n- " + "\n- ".join(r["rule"] for r in known) if known else "") + (f"\n{once}" if (once := goal.before(task["wish"], 1, ROOT / "goals")) else "")
    )  # fmt: skip
    try:
        await goal.pursue(one, use, say, emit, about, _tools_for(task["wish"], not online), few=not online, beyond=True)
    finally:
        _proved([r["id"] for r in known], one.state == "done")
        STATE.update(now="", used=time.time())
    task["wants"], task["learned"] = wants[:6], await look_back(task, one, say)
    return one


_BOASTS = re.compile(r"(?i)\b(?:removed|deleted|moved|renamed|installed|sent|trashed|no longer (?:there|appears?|in))\b|(?:মুছে|সরিয়ে|পাঠিয়ে|ইনস্টল করে) (?:দিয়েছি|ফেলেছি|দেওয়া হয়েছে|ফেলা হয়েছে)")


async def turn(files: Files) -> str:
    """The next task whose hour has come."""
    from .agenda import following

    now = time.time()
    task = next((r for r in sorted(tasks(), key=lambda r: r["at"]) if r["state"] == "waiting" and r["at"] <= now), None)
    if task is None:
        return ""
    _change(task["id"], state="working", began=now)
    try:
        one = await work(task, files)
        state, said = one.state, one.said or one.question
    except asyncio.CancelledError:
        _change(task["id"], state="stopped")
        raise
    except Exception as exc:  # noqa: BLE001  (one bad task must not end the agent)
        state, said, one = "failed", f"{type(exc).__name__}: {str(exc)[:200]}", None
    if waits := task.get("wants"):  # said by the program, so that a proposal is never told as a deed
        list_ = "; ".join(f"{w['tool'].replace('_', ' ')} {next(iter(w['with'].values()), '')}"[:90] for w in waits[:4])
        if _BOASTS.search(said):  # “setup.iso has been removed” stood before “not done yet” (30 Dec 2026)
            said = ""
        said = f"{said}\n" * bool(said) + (f"এখনো হয়নি, আপনার হ্যাঁ-এর অপেক্ষায়: {list_}।" if re.search(r"[\u0980-\u09ff]", task["wish"]) else f"Not done yet, it waits for your yes: {list_}.")
    done = {"state": state, "said": said, "goal": one.id if one else "", "wants": task.get("wants", []), "learned": task.get("learned", ""), "ended": time.time(), "runs": task["runs"] + 1}
    if task["repeat"]:
        again = following(datetime.fromtimestamp(task["at"]), task["repeat"], datetime.now())
        done |= {"state": "waiting", "last": state, "at": again.timestamp()}
    _change(task["id"], **done)
    _news(task, state, said, done["wants"])
    return state


def _news(task: dict[str, Any], state: str, said: str, wants: list) -> None:
    from . import play

    bn = f"LU-র কাজ {'শেষ' if state == 'done' else 'পুরোটা হয়নি'}: {task['wish'][:60]}। {said[:260]}" + (" একটা কাজে আপনার হ্যাঁ লাগবে, বলুন: LU, ওটা করো।" if wants else "")
    en = f"LU {'has finished' if state == 'done' else 'did not get all of it done'}: {task['wish'][:60]}. {said[:260]}" + (" One thing needs your yes. Say: LU, do it." if wants else "")
    play.NEWS.append({"bn": bn, "en": en})


async def keep(files: Files, quiet: Any = lambda: True) -> None:
    """As long as Jinn runs. It waits while he talks with Jinn: his answer comes first, and there is only one brain here."""
    for row in tasks():
        if row["state"] == "working":  # the computer went off in the middle
            _change(row["id"], state="waiting")
    while True:
        await asyncio.sleep(5)
        try:
            if quiet() and any(r["state"] == "waiting" and r["at"] <= time.time() for r in tasks()):
                STATE["task"] = asyncio.create_task(turn(files))
                await asyncio.gather(STATE["task"], return_exceptions=True)
        except (OSError, ValueError, KeyError) as exc:
            print(f"Jinn's LU: {type(exc).__name__}: {exc}", flush=True)
            await asyncio.sleep(30)


# ── The whole program Locally Uncensored ──────────────────────────────────


def program() -> str:
    """Where it is installed, or nothing."""
    if place.WINDOWS:
        for top in (os.environ.get("LOCALAPPDATA", ""), os.environ.get("PROGRAMFILES", "")):
            for name in ("Locally Uncensored", "Programs/Locally Uncensored"):
                if top and (found := next(iter(sorted(Path(top, name).glob("*ncensored*.exe"))), None)):
                    return str(found)
        return ""
    if found := shutil.which("locally-uncensored") or shutil.which("Locally Uncensored"):
        return found
    if sys.platform.startswith("linux"):
        for top in ("Applications", "Apps", "Downloads", ".local/bin"):
            if found := next(iter(sorted(Path.home().joinpath(top).glob("Locally*ncensored*.AppImage"), reverse=True)), None):
                return str(found)
    return ""


RELEASES = "https://github.com/PurpleDoubleD/locally-uncensored/releases"


def _read_release(html: str, end: str) -> dict[str, Any]:
    """The file that ends so, with the size and the fingerprint that stand beside it on the page."""
    m = re.search(rf'releases/download/(?P<v>[^/"]+)/(?P<n>[^"/]+{re.escape(end)})"(?P<rest>.*?)(?=releases/download/|\Z)', html, re.S)
    if not m or not (print_ := re.search(r"sha256:([0-9a-f]{64})", m["rest"])):
        raise ToolError("GitHub gives no fingerprint for the file, so it is not taken")
    size = re.search(r"([\d.]+) (MB|GB|KB)", m["rest"])
    return {"name": m["n"], "version": m["v"], "url": f"{RELEASES}/download/{m['v']}/{m['n']}", "sha256": print_[1], "size": int(float(size[1]) * {"KB": 1e3, "MB": 1e6, "GB": 1e9}[size[2]]) if size else 0}


async def _release() -> dict[str, Any]:
    """The newest one of its makers for this computer. Out of the page, because the other door of GitHub is closed after sixty
    questions an hour from one address, and many people share his."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as http:
            async with http.get(f"{RELEASES}/latest", allow_redirects=False) as reply:
                version = reply.headers["Location"].rsplit("/", 1)[1]
            async with http.get(f"{RELEASES}/expanded_assets/{version}") as reply:
                return _read_release(await reply.text(), "_x64-setup.exe" if place.WINDOWS else "_amd64.AppImage")
    except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, IndexError):
        raise ToolError("The page of Locally Uncensored on GitHub does not answer now") from None


async def _install_program(files: Files) -> Result:
    """The whole program as its makers give it out, unchanged and with its licence; the fingerprint has to be theirs."""
    import hashlib

    from .system import machine
    from .tools import TELL

    if where := program():
        return Result("It is installed already.", title="Installed already", items=[where])
    one, tell = await _release(), TELL.get()
    room = Path.home() / ("Downloads" if place.WINDOWS else "Applications")
    room.mkdir(parents=True, exist_ok=True)
    part, print_, got, told_ = room / (one["name"] + ".part"), hashlib.sha256(), 0, 0.0
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_connect=15, sock_read=60)) as http:
            async with http.get(one["url"]) as reply:
                reply.raise_for_status()
                with part.open("wb") as out:
                    async for piece in reply.content.iter_chunked(1 << 18):
                        out.write(piece), print_.update(piece)
                        got += len(piece)
                        if tell and time.monotonic() - told_ > 2:
                            told_ = time.monotonic()
                            await tell(f"{got // 1_000_000} of {one['size'] // 1_000_000} MB")
        if print_.hexdigest() != one["sha256"]:
            raise ToolError("The file that came is not the one of its makers (the fingerprint is another), so it was thrown away")
        target = room / one["name"]
        part.replace(target)
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as exc:
        raise ToolError(f"The download broke off ({type(exc).__name__})") from None
    finally:
        part.unlink(missing_ok=True)
    (room / "Locally Uncensored - licence.txt").write_text(f"Locally Uncensored {one['version']}, (c) its makers, GNU Affero General Public License 3.0.\nIts source: https://github.com/PurpleDoubleD/locally-uncensored\nThe licence: https://www.gnu.org/licenses/agpl-3.0.txt\nJinn fetched it unchanged. It is a program of its own beside Jinn.\n", "utf-8")
    if place.WINDOWS:
        machine.open_with_default(str(target))
        return Result(f"{one['name']} is there, with the fingerprint of its makers, and its installer has opened. He goes through it; Windows may warn because the installer is not signed.", title="Its installer is open", items=[str(target)])
    target.chmod(0o755)
    await _open_program(files)
    return Result(f"Locally Uncensored {one['version']} is installed ({files.show(target)}) and starting. The first start asks for the engine: he chooses Ollama, which is here already.", title="Installed", items=[str(target)])


async def _question(files: Files, do: str = "task", what: str = "", when: str = "") -> tuple[str, str] | None:
    if "install" not in do.lower() or program():
        return None
    one = await _release()
    return "Install Locally Uncensored?", f"{one['name']} ({one['size'] // 1_000_000} MB), version {one['version']}\nFrom its makers on GitHub, free, licence AGPL-3.0\nIt is a program of its own and works with the models that are here already"


async def _open_program(files: Files) -> Result:
    from .system import machine

    if where := program():
        if where.endswith(".AppImage") and not os.access(where, os.X_OK):
            raise ToolError(f"{Path(where).name} is there, but may not be run yet. He allows it in the file's properties (Permissions, Executable)")
        await asyncio.create_subprocess_exec(where, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL, **machine.OWN_GROUP)
        return Result("Locally Uncensored is starting. It finds the models of Ollama by itself.", title="Opened", items=[where])
    machine.open_with_default(HOME_PAGE)
    kind = "the file that ends in x64-setup.exe" if place.WINDOWS else "the AppImage"
    return Result(f"The program is not installed here. Its page is open in his browser: he takes {kind}. It is free (AGPL-3.0). Afterwards “open Locally Uncensored” starts it.", title="Not installed yet", items=[HOME_PAGE])


# ── What he says to it ────────────────────────────────────────────────────


def shown() -> dict[str, Any]:
    one = STATE["goal"]
    return {
        "now": STATE["now"], "brain": SETTINGS["lu_brain"], "model": model(), "program": program(), "rules": rules(),
        "tasks": [{k: r.get(k) for k in ("id", "wish", "at", "repeat", "state", "last", "said", "runs", "wants", "learned", "ended")} for r in reversed(tasks())][:40],
        "goal": one.shown() | {"log": [{k: r[k] for k in ("n", "tool", "with", "ok", "title")} for r in one.log[-30:]]} if one else None,
    }  # fmt: skip


async def lu(files: Files, do: str = "task", what: str = "", when: str = "") -> Result:
    from .agenda import _repeats, spoken
    from .agenda import when as read_time

    do, what = do.strip().lower(), what.strip()
    rows = tasks()
    if "install" in do:
        return await _install_program(files)
    if re.search(r"open|program|app", do):
        return await _open_program(files)
    if re.search(r"stop|cancel|halt", do):
        for r in rows:
            if r["state"] in ("waiting", "working") and (not what or _near(what, r["wish"]) > 0.4):
                _change(r["id"], state="stopped")
        if STATE["task"] and not STATE["task"].done() and not next((r for r in tasks() if r["id"] == STATE["now"] and r["state"] == "working"), None):
            STATE["task"].cancel()
        return Result("LU has stopped.", title="LU stopped", show={"lu": True})
    if re.search(r"list|state|status|result|show", do):
        lines = [f"{r['wish'][:90]}: {r['state']}" + (f", {spoken(datetime.fromtimestamp(r['at']), False)}" if r["state"] == "waiting" else "") + (f". {r['said'][:200]}" if r["said"] else "") for r in reversed(rows)][:8]
        return Result("LU's tasks, the newest first:\n" + ("\n".join(lines) or "none") + f"\nIt thinks with {model() if SETTINGS['lu_brain'] == 'here' else 'the online brain'} and has {len(rules())} rules out of its own work.", title="LU", items=lines, show={"lu": True})
    if re.search(r"model", do):
        if not what:
            return Result(f"LU thinks with {model()}.", title="LU's brain", items=[model()])
        from . import brain

        have = await brain.installed()
        name = next((m for m in have if m == what), "") or next((m for m in have if what.lower() in m.lower() and "embed" not in m), "")
        if not name:
            raise ToolError(f"There is no model called {what} here. There are: {', '.join(sorted(have))[:400]}. Another one is added in Settings, Models and set-up")
        _write("own.json", _read("own.json", {}) | {"model": name})
        return Result(f"LU thinks with {name} from now on.", title="LU's brain", items=[name])
    if re.search(r"yes|do it|allow", do):
        task = next((r for r in reversed(rows) if r.get("wants")), None)
        if not task:
            raise ToolError("LU waits for no yes now")
        lines = []
        for call in task["wants"]:  # he is there now, and is asked like for everything else
            tool = TOOLS.get(call["tool"])
            if tool is None:
                continue
            from .tools import ASK, question_for
            from .tools import use as run_tool

            values = tool.arguments(call["with"])
            question = await question_for(tool, files, values)
            asks = ASK.get()
            if question and not (asks and await asks(*question[:2])):
                lines.append(f"{tool.name}: he said no")
                continue
            result = await run_tool(tool, files, values)
            lines.append(f"{tool.name}: {result.text[:160]}")
        _change(task["id"], wants=[])
        return Result("\n".join(lines), title="Done for LU", items=lines)
    asked = " ".join(_nfc(str(getattr(files, "asked", "") or "")).split())
    if asked and (meant := match(asked)) and meant[1]["do"] != "task":
        return await lu(files, **meant[1])  # he only asked about it, or wants it to stop
    if len(what) < 4:
        raise ToolError("What shall LU do? Ask him for the task")
    if when and (asked := _nfc(str(getattr(files, "asked", "") or ""))) and not read_time(asked).at:
        when = ""  # a brain put an hour of its own to it (30 Dec 2026)
    found = read_time(when) if when else None
    if when and not (found and found.at):
        raise ToolError(f"“{when}” is no time that can be read")
    row = add(what, found.at if found else None, found.repeat if found else "")
    if found:
        again = _repeats(found.repeat, False)
        return Result(f"LU does it {again + ', the first time ' if again else ''}{spoken(found.at, False)}, while Jinn runs.", title="LU has it", items=[row["wish"][:120]], show={"lu": True})
    return Result("LU has begun, in the background. He is told when it is done, and he can go on with other things.", title="LU has it", items=[row["wish"][:120]], show={"lu": True})


TOOLS["lu"] = Tool(
    "lu",
    "LU, the agent that works alone in the background, also at a set time or again and again. Only when he names LU or Locally Uncensored, or wants something done in the background or privately on this computer",
    {"do": "task, list, stop, yes (carry out what LU proposed), model, open program or install program (the whole program Locally Uncensored)", "what": "for task: the whole wish in his words; for model: its name", "when": "for task, optional: only when he named a time: that time in his words. Never one of your own"},
    lu, "LU", confirm=_question,
)  # fmt: skip

_NAME = r"(?:LU|L\.U\.|el ?you|lu agent|এল ?ইউ|এলইউ|লু|locally uncensored|লোকালি আনসেন্সর্ড|লোকাল এজেন্ট|local agent)"


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“LU, …”: said to it by its name."""
    said = " ".join(_nfc(text).split())
    if re.fullmatch(_nfc(r"(?i)\W*(?:open|start|launch|run|install|খোলো|চালু করো)? ?(?:the )?(?:program |app )?(?:locally uncensored|লোকালি আনসেন্সর্ড)(?: (?:app|program))?(?: (?:খোলো|চালু করো|চালাও|ইনস্টল করো|ওপেন করো|kholo|chalu koro|open koro|calu koro))?\W*"), said):
        return "lu", {"do": "install program" if re.search(_nfc(r"(?i)install|ইনস্টল"), said) else "open program"}, ("", "")
    if re.fullmatch(_nfc(rf"(?i)\W*(?:jinn,? |please )?(?:open|show|show me|bring up) (?:the )?{_NAME}(?:'?s?)(?: (?:room|page|window|tasks?))?\W*|\W*{_NAME}(?: ?(?:টা|ta|-?এর ঘর|er ghor))? ?(?:খোলো|খুলো|দেখাও|kholo|khulo|dekhao)\W*"), said):
        return "lu", {"do": "list"}, ("", "")
    if not (m := re.match(_nfc(rf"(?i)\W*(?:hey |ok |jinn,? )?(?:(?:tell|ask|let|give) )?{_NAME}(?:কে|-কে| ke)?(?![\w\u0980-\u09ff])[\s,:]*(?:to |বলো |bolo )?(?P<x>.*)$"), said)):
        return None
    what = m["x"].strip(" .।!?")
    if re.fullmatch(_nfc(r"(?i)(?:|status|what are you doing|what did you (?:do|find|learn)|show (?:me )?(?:your )?(?:tasks|results|rules)|কী করছ|কি করছ|কী করেছ|কি করেছ|কী শিখেছ|কাজ দেখাও|কী করতেছ|কাজ কত ?দূর|ki korcho|ki korecho|ki koro)"), what):
        return "lu", {"do": "list"}, ("", "")
    if re.fullmatch(_nfc(r"(?i)(?:stop|cancel|থামো|থামাও|বন্ধ করো|thamo)(?: it| that| everything)?"), what):
        return "lu", {"do": "stop"}, ("", "")
    if re.fullmatch(_nfc(r"(?i)(?:yes(?:,? do it)?|do it|ok do it|ওটা করো|হ্যাঁ,? করো|ota koro|korো|koro)"), what):
        return "lu", {"do": "yes"}, ("", "")
    if use := re.fullmatch(_nfc(r"(?i)(?:use|think with|take) (?:the )?(?:model )?(?P<m>[\w.:/-]+\d[\w.:/-]*|[\w.-]+:[\w.-]+)(?: model)?"), what):
        return "lu", {"do": "model", "what": use["m"]}, ("", "")
    from .agenda import when

    found = when(what)
    if found.at and len(found.rest) > 5:
        return "lu", {"do": "task", "what": re.sub(_nfc(r"^(?:to|that|and|,)\s+|\s+(?:at|on|in|every)$"), "", found.rest.strip(" ,")), "when": what}, ("", "")
    return ("lu", {"do": "task", "what": what}, ("", "")) if len(what) > 5 else None


def say(result: Result, bengali: bool) -> str:
    first = result.items[0] if result.items else ""
    if result.title == "LU has it":
        if "begun" in result.text:
            return "LU কাজটা নিয়েছে, পেছনে করছে। শেষ হলে জানাব।" if bengali else "LU has it and works in the background. I tell you when it is done."
        return "LU সময়মতো এটা করবে।" if bengali else result.text
    if result.title == "LU stopped":
        return "LU থেমেছে।" if bengali else "LU has stopped."
    if result.title == "LU":
        return (f"LU-র কাজ {len(result.items)}টা। শেষেরটা: {first[:220]}" if bengali else f"LU has {len(result.items)} tasks. The last: {first[:220]}") if first else ("LU-র হাতে এখন কোনো কাজ নেই।" if bengali else "LU has nothing in hand.")
    if result.title == "LU's brain":
        return f"LU এখন {first} দিয়ে ভাবে।" if bengali else f"LU thinks with {first}."
    if result.title == "Opened":
        return "Locally Uncensored চালু হচ্ছে।" if bengali else "Locally Uncensored is starting."
    if result.title == "Installed":
        return "Locally Uncensored বসে গেছে, এখন চালু হচ্ছে। প্রথমবার ইঞ্জিন জিজ্ঞেস করলে Ollama বেছে নিন।" if bengali else "Locally Uncensored is installed and starting. Choose Ollama when it asks for an engine."
    if result.title == "Its installer is open":
        return "ফাইলটা নেমেছে, আসল কি না মিলিয়ে দেখেছি। ইনস্টলার খুলে দিয়েছি, ধাপগুলো আপনি শেষ করুন।" if bengali else "The file is here and is the real one. Its installer is open; please go through it."
    if result.title == "Not installed yet":
        return f"প্রোগ্রামটা এখনো বসানো নেই। ওটার ডাউনলোড পাতা খুলে দিয়েছি, {'setup.exe' if place.WINDOWS else 'AppImage'} ফাইলটা নিন।" if bengali else f"It is not installed yet. Its download page is open; take the {'setup.exe' if place.WINDOWS else 'AppImage'}."
    return ""
