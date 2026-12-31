"""Jinn's own log: what was done, which files it touched, what went wrong and why, what he taught and what is still open.

He asked for it on 29 Dec 2026: "what it learns, what it learns wrongly, where it fails and why, all of it in one place,
kept up by itself while we talk, so that I need not say the same thing twice". The program writes it, not the model: a
model that is asked to sum up its day invents half of it. That evening it had even written into his file that it
"does not retain memory from one session to the next".

Three things come of it:
- events.jsonl and files.json, for the program: the brain gets what fits with every question, and find_files looks here first;
- a page for every day and one backlog of open faults in Documents/Jinn/Log, for him to read;
- the tools my_log and where_is.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import unicodedata
import uuid
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from . import guard
from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError, card, sounds

FOLDER = Path(os.environ.get("JINN_JOURNAL") or place.DATA / "journal")
MOST_FILES, MOST_EVENTS = 600, 6000
_DID = {
    "write_file": "made", "create_folder": "made", "make_page": "made", "write_program": "made", "edit_file": "changed", "change_page": "changed", "change_program": "changed", "download_file": "downloaded", "download_picture": "downloaded",
    "save_picture_on_page": "downloaded", "move_file": "moved", "rename_file": "renamed", "trash_file": "put in the trash", "unpack": "unpacked", "open_file": "opened", "read_file": "read", "open_folder": "opened", "take_screenshot": "made", "show_page": "opened", "copy_file": "copied", "old_version": "changed", "research": "made", "code_control": "changed",
}  # fmt: skip
_QUIET = {"current_time", "calculate", "system_status", "what_is_on_screen", "visit", "press_button", "close_view", "recall", "my_log", "where_is", "set_volume", "media_control", "eyes_control", "hand_control", "look_at_screen", "find_files", "list_folder"}
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+|[\u0980-\u09ff]+", _nfc(text).casefold()) if len(w) > 1}


class Journal:
    def __init__(self, folder: Path | None = None) -> None:
        self.folder = folder or FOLDER
        self.files: list[dict[str, Any]] = self._load("files.json")
        self.dirty = 0.0
        self.task: asyncio.Task | None = None
        self.home = Path(os.environ.get("JINN_HOME") or Path.home())

    def _load(self, name: str) -> list:
        try:
            return json.loads((self.folder / name).read_text("utf-8"))
        except (OSError, ValueError):
            return []

    def _write(self, name: str, data: str) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        new = self.folder / f"{name}.{uuid.uuid4().hex[:6]}.new"
        new.write_text(data, "utf-8")
        new.replace(self.folder / name)

    def add(self, kind: str, **more: Any) -> None:
        """One event, on disk at once: nothing is lost when the power goes."""
        event = {"time": int(time.time()), "kind": kind, **{k: guard.clean(v)[:600] if isinstance(v, str) else v for k, v in more.items()}}
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(self.folder / "events.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as out:
            out.write(json.dumps(event, ensure_ascii=False) + "\n")
        self.dirty = self.dirty or time.monotonic()

    def events(self, hours: float = 24 * 14) -> list[dict]:
        try:
            lines = (self.folder / "events.jsonl").read_text("utf-8").splitlines()[-MOST_EVENTS:]
        except OSError:
            return []
        rows = []
        for line in lines:
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue  # a line that was cut off when the power went
        return [r for r in rows if time.time() - r["time"] < hours * 3600]

    # ── Files ─────────────────────────────────────────────────────────────

    def file(self, path: Path, did: str, asked: str = "") -> None:
        """Remember where a file is. The newest thing done to it counts, his words for it are kept together."""
        old = next((f for f in self.files if f["path"] == str(path)), None)
        said = " | ".join(dict.fromkeys([*(old["said"].split(" | ") if old and old["said"] else []), " ".join(asked.split())[:160]]))[-500:]
        made = did in ("made", "downloaded", "changed", "unpacked", "copied")
        self.files = [f for f in self.files if f["path"] != str(path)]
        self.files.append({"path": str(path), "did": did if made or not old else old["did"], "time": int(time.time()), "done": int(time.time()) if made or not old else old.get("done", old["time"]), "said": said.strip(" |"), "folder": path.is_dir()})
        self.files = self.files[-MOST_FILES:]
        self._write("files.json", json.dumps(self.files, ensure_ascii=False, indent=0))

    def look_back(self, turns: Path) -> int:
        """Once, when the log begins: the files that stand in the talks before it, if they are still there."""
        if self.files or not turns.is_file():
            return 0
        found: dict[Path, tuple[int, str]] = {}
        for line in turns.read_text("utf-8", "replace").splitlines():
            try:
                turn = json.loads(line)
            except ValueError:
                continue
            made = {"write_file", "edit_file", "make_page", "write_program", "create_folder", "download_file", "download_picture", "move_file", "rename_file"} & {t.split(" ")[0] for t in turn.get("tools", [])}
            for said in re.findall(r"~/[\w\u0980-\u09ff./-]+[\w\u0980-\u09ff]", turn.get("answer", "")) if made else []:
                found[self.home / said[2:]] = (turn["time"], turn["question"])
        for path, (when, said) in sorted(found.items(), key=lambda f: f[1][0]):
            if path.exists() and path != self.home:
                self.files.append({"path": str(path), "did": "made", "time": when, "said": said[:160], "folder": path.is_dir()})
        if self.files:
            self._write("files.json", json.dumps(self.files[-MOST_FILES:], ensure_ascii=False, indent=0))
        return len(self.files)

    def moved(self, old: Path, new: Path, asked: str = "") -> None:
        for one in self.files:
            if one["path"] == str(old) or one["path"].startswith(str(old) + os.sep):
                one["path"] = str(new) + one["path"][len(str(old)) :]
        self.file(new, "moved", asked)

    def known(self, said: str, most: int = 6, floor: float = 0.55) -> list[dict]:
        """The files he may mean, from what Jinn did itself: by name, by how the name sounds, by his words at that time."""
        wanted = _words(said) - {"file", "files", "folder", "named", "name", "called", "find", "the", "my", "in", "txt", "ফাইল", "ফাইলটা", "নামে"}
        sound = sounds("".join(re.findall(r"[a-z0-9\u0980-\u09ff]+", _nfc(said).casefold().rsplit(".", 1)[0] if re.search(r"\.\w{1,5}$", said.strip()) else _nfc(said).casefold())))
        found = []
        for i, one in enumerate(self.files):
            path = Path(one["path"])
            name, stem = _words(path.name), sounds(path.stem)
            score = 0.0
            if wanted:
                score = len(wanted & name) / len(wanted) + 0.35 * len(wanted & _words(one["said"])) / len(wanted)
            if stem and sound:
                near = SequenceMatcher(None, stem, sound).ratio()
                score = max(score, near if near > 0.62 else 0)
            if score >= floor and path.exists():
                found.append((score + i / len(self.files) * 0.12, one))
        return [one for _, one in sorted(found, key=lambda f: -f[0])[:most]]

    # ── While he talks ────────────────────────────────────────────────────

    def step(self, name: str, values: dict, result: Result, files: Files) -> None:
        """What one tool has done, or why it could not."""
        asked = files.asked
        if not result.ok:
            if result.title != "Not allowed":
                self.add("fail", tool=name, asked=asked[:300], why=re.sub(r"^Failed[:.]\s*", "", result.text)[:400])
            else:
                self.add("refused", tool=name, asked=asked[:300])
            return
        if result.doubt:
            self.add("fail", tool=name, asked=asked[:300], why=result.text[:400])
        elif name not in _QUIET:
            self.add("did", tool=name, what=(result.title + (f": {result.items[0]}" if result.items else ""))[:240])
        if did := _DID.get(name):
            paths = [m.group(0) for m in re.finditer(r"~/[^\n“”\"\[\]]+?(?=(?: \(|\s*(?:”|\"|\]|\)|,|\.? (?:is|was|It|He|The)\b|\n|$|\. )))", result.text)]
            for reference in [m.group(0) for m in re.finditer(r"\b(?:file|folder) \d+\b", result.text)][:3] + paths[:3] + [str(values.get(k)) for k in ("file", "folder") if values.get(k)]:
                try:
                    path = files.path(reference.rstrip("."))
                except (ToolError, OSError):
                    continue
                if path != files.home:
                    self.file(path, did, asked)
                    break

    def turn(self, question: str, answer: str, ran: list[str], seconds: float) -> None:
        self.add("said", he=question[:300], jinn=answer[:300], seconds=round(seconds, 1), tools=ran[:8])
        if seconds > 20:
            self.add("slow", asked=question[:200], seconds=round(seconds, 1))

    # ── For the brain ─────────────────────────────────────────────────────

    def told(self, text: str) -> str:
        """What the brain should have before it when it answers this: true, short, and from every day, not only this talk."""
        said = []
        fits = {f["path"]: f for f in self.known(text, 4, 0.7)}
        lately = [f for f in reversed(self.files) if Path(f["path"]).exists()][:7]
        rows = [*fits.values(), *(f for f in lately if f["path"] not in fits)][:9]
        if rows:
            said.append("Files you two worked with, and where they are (the first fit best): " + "; ".join(f"{self.show(f['path'])} ({f['did']} {self._when(f['time'])})" for f in rows))
        if faults := self.faults(3):
            said.append("What went wrong lately, so do it another way: " + "; ".join(f"“{f['asked'][:70]}”: {f['why'][:130]}" for f in faults))
        return "\n".join(said)

    _KINDS = (
        (r"terminal|command|console|konsole|টার্মিনাল|কমান্ড|কনসোল", r"^(?:run_|work_in_terminal)"), (r"code|program|edith|python|script|কোড|প্রোগ্রাম|এডিথ|ইডিথ|পাইথন", r"code|program|craft|python|scribe"), (r"files?|made|wrote|ফাইল|বানি|লিখ", r"file|write|made|move|rename|download"),
        (r"windows?|folders?|jana?la|উইন্ডো|জানালা|ফোল্ডার|সাজ|পাশাপাশি", r"window|folder|arrange|shortcut|open_app"), (r"search|look up|web|সার্চ|খুঁজ", r"search|visit|browser|web"), (r"mail|message|whatsapp|মেইল|মেসেজ", r"mail|send|whats"), (r"remember|rule|taught|মনে|নিয়ম|শিখ", r"remember|rule"),
    )  # fmt: skip

    _HOURS = ((r"morning|সকাল|sokal|shokal", 4, 12), (r"noon|দুপুর|dupur", 11, 16), (r"afternoon|বিকেল|বিকাল|bikel|bikal", 14, 19), (r"evening|সন্ধ্যা|সন্ধ্যে|shondha|sondha", 16, 22), (r"\bnight|রাত|\brat(?:e|er)?\b", 19, 29))

    def _then(self, text: str) -> tuple[list[dict], list[dict]]:
        """All events of the time he asks about, and among them those that fit what he names."""
        from .daybook import day_of, days_in

        said, now = _nfc(text).casefold(), time.time()
        named = days_in(text)
        days = named or {day_of(now)} if named or re.search(_nfc(r"today|this (?:morning|evening|afternoon)|আজ|\baj(?:ke)?\b"), said) else {day_of(now), day_of(now - 86400)}
        rows = [e for e in self.events(24 * 45) if e.get("kind") in ("did", "fail", "rule", "said") and day_of(e["time"]) in days]
        if span := next(((a, b) for words, a, b in self._HOURS if re.search(_nfc(words), said)), None):
            hour = lambda e: time.localtime(e["time"]).tm_hour  # noqa: E731
            rows = [e for e in rows if span[0] <= hour(e) < span[1] or hour(e) + 24 < span[1]] or rows
        kinds = [tools for words, tools in self._KINDS if re.search(_nfc(words), said)]
        return rows, [e for e in rows if e["kind"] != "said" and any(re.search(k, e.get("tool", "") or e["kind"]) for k in kinds)]

    def told_was(self, text: str, bengali: bool) -> str:
        """“What did you run?” without any brain: the lines of the log themselves, the same ones counted together."""
        rows, near = self._then(text)
        near = near or [e for e in rows if e["kind"] in ("did", "fail")]
        groups: list[list[dict]] = []
        head = lambda e: (e.get("tool", ""), " ".join(str(e.get("what") or e.get("why") or "").split()[:2]))  # noqa: E731
        for e in near:
            groups[-1].append(e) if groups and head(groups[-1][-1]) == head(e) else groups.append([e])
        if not groups:
            return "লগে তখনকার কোনো কাজ লেখা নেই।" if bengali else "The log holds nothing done at that time."
        lines = []
        for g in groups[-9:]:
            what = " ".join(str(g[-1].get("what") or g[-1].get("why") or "").split())[:110]
            many = f" ({len(g)} বার)" if bengali and len(g) > 1 else f" ({len(g)} times)" if len(g) > 1 else ""
            lines.append(f"- {time.strftime('%H:%M', time.localtime(g[0]['time']))} {what}{many}" + ((", হয়নি" if bengali else ", failed") if g[-1]["kind"] == "fail" else ""))
        return ("আমার লগে যা লেখা আছে:\n" if bengali else "This stands in my log:\n") + "\n".join(lines)

    def was(self, text: str, most: int = 3600) -> str:
        """The log for a question about what was: of the days he names, else of today and yesterday; what fits his words first."""
        rows, near = self._then(text)
        near = near[-28:]
        rest = [e for e in rows if e not in near and e["kind"] != "said"][-(14 if near else 34):]
        talks = [e for e in rows if e["kind"] == "said" and e.get("he") and _words(e["he"]) & _words(text)][-10:]
        out, size = [], 0
        for e in sorted([*near, *rest, *talks], key=lambda e: (e in rest, -e["time"])):
            line = f"{self._when(e['time'])} " + (f"he said: “{' '.join(e['he'].split())[:170]}”" if e["kind"] == "said" else f"{e.get('tool', e['kind'])}{' FAILED' if e['kind'] == 'fail' else ''}: {' '.join(str(e.get('what') or e.get('why') or '').split())[:170]}")
            if size + len(line) > most:
                break
            out.append((e["time"], line)), (size := size + len(line))
        return "\n".join(line for _, line in sorted(out))

    def show(self, path: str) -> str:
        try:
            return "~/" + Path(path).relative_to(self.home).as_posix()
        except ValueError:
            return path

    @staticmethod
    def _when(at: float) -> str:
        then, now = time.localtime(at), time.localtime()
        day = "today" if then[:3] == now[:3] else "yesterday" if 0 < time.mktime((*now[:3], 0, 0, 0, 0, 0, -1)) - at < 86400 else time.strftime("%d %b", then)
        return f"{day} {time.strftime('%H:%M', then)}"

    def faults(self, most: int = 40, hours: float = 24 * 7) -> list[dict]:
        """Open faults: what failed and has not worked since, each once, the most frequent and newest first."""
        open_: dict[str, dict] = {}
        for e in self.events(hours):
            if e["kind"] == "fail":
                key = f"{e.get('tool')}|{re.sub(r'[“”].*?[“”]|[0-9]+', '', e.get('why', ''))[:70]}"
                seen = open_.setdefault(key, {**e, "times": 0})
                seen.update(time=e["time"], asked=e.get("asked", ""), why=e.get("why", ""), times=seen["times"] + 1)
            elif e["kind"] == "did":  # the same tool worked later: that fault is over
                for key in [k for k, f in open_.items() if f.get("tool") == e.get("tool") and e["time"] - f["time"] > 60]:
                    open_.pop(key)
            elif e["kind"] == "complaint":
                open_[f"said|{e.get('asked', '')[:60]}"] = {**e, "tool": "answer", "why": f"he said: {e.get('why', '')}", "times": 1}
            elif e["kind"] == "solved":
                open_.pop(e.get("key", ""), None)
        return sorted(open_.values(), key=lambda f: (-min(f["times"], 4), -f["time"]))[:most]

    # ── The pages he can read ─────────────────────────────────────────────

    @property
    def shelf(self) -> Path:
        return self.home / "Documents" / "Jinn" / "Log"

    def day(self, when: float | None = None) -> str:
        """The page of one day, made anew from the events each time, so it can never drift from what happened."""
        date = time.localtime(when or time.time())
        rows = [e for e in self.events(24 * 60) if time.localtime(e["time"])[:3] == date[:3]]
        by = lambda kind: [e for e in rows if e["kind"] == kind]  # noqa: E731
        at = lambda e: time.strftime("%H:%M", time.localtime(e["time"]))  # noqa: E731
        said, did, fails = by("said"), by("did"), by("fail")
        out = [f"# Jinn's log, {time.strftime('%A %d %B %Y', date)}", "", f"Kept by the program itself, last at {time.strftime('%H:%M')}. {len(said)} things said, {len(did)} things done, {len(fails)} that failed.", ""]
        out += ["## What he taught, and rules", *[f"- {at(e)} {e['what']}" for e in by("rule")], ""] if by("rule") else []
        out += ["## What was right, in his words", *[f"- {at(e)} “{e.get('asked', '')[:120]}”: {e['why'][:160]}" for e in by("praise")], ""] if by("praise") else []
        if wrong := by("complaint"):
            out += ["## What was wrong, in his words", *[f"- {at(e)} He asked “{e.get('asked', '')[:140]}”. Jinn: “{e.get('answer', '')[:140]}”. He: “{e['why'][:200]}”" for e in wrong], ""]
        if fails:
            out += ["## What failed, and why", *[f"- {at(e)} “{e.get('asked', '')[:140]}” ({e.get('tool')}): {e['why'][:260]}" for e in fails], ""]
        if solved := by("solved"):
            out += ["## Solved", *[f"- {at(e)} {e.get('what', '')}" for e in solved], ""]
        touched = [f for f in self.files if time.localtime(f["time"])[:3] == date[:3]]
        if touched:
            out += ["## Files, and where they are", *[f"- {time.strftime('%H:%M', time.localtime(f['time']))} {f['did']}: {f['path']}" for f in touched], ""]
        if did:
            out += ["## What was done", *[f"- {at(e)} {e['what']}" for e in did], ""]
        if slow := by("slow"):
            out += ["## What took too long", *[f"- {at(e)} {e['seconds']} s: “{e['asked'][:120]}”" for e in slow], ""]
        out += ["## The talk", *[f"- {at(e)} **He:** {' '.join(e['he'].split())} **Jinn:** {' '.join(e['jinn'].split())}" + (f" ({', '.join(e['tools'])}, {e['seconds']} s)" if e.get("tools") else f" ({e['seconds']} s)") for e in said], ""]
        return "\n".join(out)

    def backlog(self) -> str:
        rows = self.faults()
        count = Counter(e.get("tool") for e in self.events(24 * 7) if e["kind"] == "fail")
        out = ["# Jinn's backlog: what is still wrong", "", f"Kept by the program itself, last at {time.strftime('%d %B, %H:%M')}. A fault leaves this page by itself when the same thing works again.", ""]
        out += [f"## {i}. {f.get('asked', '')[:110] or f.get('tool')}\n- What happened: {f['why'][:320]}\n- Where: {f.get('tool')}, {f['times']} time(s), last {self._when(f['time'])}\n" for i, f in enumerate(rows, 1)] or ["Nothing is open.\n"]
        if count:
            out += ["## Failures of the last seven days by part", *[f"- {name}: {n}" for name, n in count.most_common(12)], ""]
        return "\n".join(out)

    def write(self) -> list[Path]:
        self.dirty = 0.0
        self.shelf.mkdir(parents=True, exist_ok=True)
        from .deeds import DEEDS

        pages = {self.shelf / f"{time.strftime('%Y-%m-%d')}.md": self.day(), self.shelf / "Backlog.md": self.backlog()} | {self.shelf / name: text for name, text in DEEDS.pages().items()}
        for path, text in pages.items():
            new = path.with_suffix(".new")
            new.write_text(text, "utf-8")
            new.replace(path)
        return list(pages)

    async def keep(self) -> None:
        """Runs as long as Jinn does: a moment after something happened the pages are written again."""
        from .learning import DEFAULT_FOLDER

        copied = ""
        await asyncio.to_thread(self.look_back, DEFAULT_FOLDER / "turns.jsonl")
        from .deeds import DEEDS

        await asyncio.to_thread(DEEDS.from_journal, self.events(24 * 60))
        await asyncio.to_thread(DEEDS.look_again, self.events(24 * 14))
        while True:
            await asyncio.sleep(5)
            if copied != (today := time.strftime("%Y-%m-%d")):
                from .memory import MEMORY

                copied = today
                try:
                    await asyncio.to_thread(MEMORY.copy)
                except OSError as exc:
                    print(f"Jinn: no copy of the memory could be made: {exc}", flush=True)
            if self.dirty and time.monotonic() - self.dirty > 12:
                try:
                    await asyncio.to_thread(self.write)
                except OSError as exc:
                    print(f"Jinn: the log could not be written: {exc}", flush=True)


JOURNAL = Journal()


# ── Tools ─────────────────────────────────────────────────────────────────


def my_log(files: Files, what: str = "today") -> Result:
    """Opens the page, and gives the brain what stands on it."""
    today, backlog, *_ = JOURNAL.write()
    wanted = _nfc(what).casefold()
    if re.search(r"back ?log|open|fault|problem|wrong|mistake|fail|ভুল|সমস্যা|ব্যাকলগ", wanted):
        path = backlog
    elif found := re.search(r"\d{4}-\d\d-\d\d", wanted):
        path = JOURNAL.shelf / f"{found[0]}.md"
    elif re.search(r"yesterday|গতকাল|কালকে", wanted):
        path = JOURNAL.shelf / f"{time.strftime('%Y-%m-%d', time.localtime(time.time() - 86400))}.md"
    else:
        path = today
    if not path.exists():
        raise ToolError(f"There is no log for that day. Those there: {', '.join(p.stem for p in sorted(JOURNAL.shelf.glob('*.md'))[-8:])}")
    text = path.read_text("utf-8")
    files.mine.add(path)
    return Result(f"Your log {JOURNAL.show(str(path))}, kept by the program and true. It is open in front of him. Speak only from it:\n{text[:7000]}", title="Opened the log", items=[JOURNAL.show(str(path))], show={"look": card(files, path)})


def where_is(files: Files, what: str = "", copy: str = "yes") -> Result:
    """The whole path of what lies open in front of him, or of a file he names, ready in the clipboard."""
    from .onscreen import STATE
    from .self import INSIDE

    said = what.strip()
    path: Path | None = None
    if not said or re.fullmatch(_nfc(r"(?i)(?:it|this|that|here|the |file|folder|picture|page|one|open|current|window|\s|এটা|এই|ফোল্ডার|ফাইল|ছবি|টা|টার|এখানকার)+"), _nfc(said)):
        lies = next((o for o in STATE["open"] if o["kind"] in ("file", "folder", "pictures") and (o["place"] or o["kind"] == "folder")), None) if INSIDE["small"] is False else None
        if lies:
            path = files.home / lies["place"]
        elif JOURNAL.files:
            path = Path(JOURNAL.files[-1]["path"])
    elif re.search(_nfc(r"(?i)\b(?:you|we|jinn)\b.{0,12}\b(?:made|created|wrote|saved|downloaded|put)\b|\b(?:last|latest|newest)\b|(?:বানাল|বানিয়ে|তৈরি কর|লিখল|লিখে)"), _nfc(said)):
        folder = bool(re.search(_nfc(r"(?i)folder|ফোল্ডার"), _nfc(said)))
        path = next((p for f in reversed(JOURNAL.files) if f["did"] in ("made", "downloaded", "changed", "unpacked", "copied", "moved", "renamed") and bool(f["folder"]) == folder and (p := Path(f["path"])).exists()), None)
    else:
        try:
            path = files.path(said)
        except ToolError:
            found = JOURNAL.known(said, 1) or []
            path = Path(found[0]["path"]) if found else None
    if path is None or not path.exists():
        raise ToolError(f"I do not know where “{said or 'that'}” is. Call find_files with its name")
    files.handle(path)
    return Result(f"The whole path: {path}" + (". It is in his clipboard too." if copy != "no" else ""), title="The whole path", items=[str(path)], show={"copy": str(path)} if copy != "no" else {})


_WRONG = re.compile(_nfc(r"(?i)(?:jinn,? |জিন,? )?(?:what (?:went|did go) wrong(?: today| lately)?|what (?:mistakes?|faults?) (?:did|have) you (?:make|made)(?: today)?|what (?:failed|did not work)(?: today)?|(?:আজকে |আজ |তুমি )*(?:কী কী|কি কি|কী|কি|কোথায়) (?:ভুল|সমস্যা) (?:হয়েছে|করেছ(?:ো|েন)?|হলো|হয়েছিল|করলে)|(?:ajke |aj |tumi )*(?:ki ki|ki) (?:bhul|vul) (?:hoyeche|korecho|korso))"))
_DONE = re.compile(_nfc(r"(?i)(?:jinn,? |জিন,? )?(?:what (?:all )?(?:did|have) you (?:do|done|did)(?: for me)? (?:today|yesterday)|(?:tell|show) me what you (?:did|have done) (?:today|yesterday)|(?:তুমি )?(?:আজকে|আজ|গতকাল)(?: তুমি)? (?:কী কী|কি কি|কী|কি) (?:কাজ )?কর(?:েছ|েছো|ছ|ছো|লে|লা|েছেন)|(?:tumi )?(?:ajke|aj|gotokal)(?: tumi)? (?:ki ki|ki) (?:kaj )?kor(?:echo|la|le|so|cho))"))
_LOG = re.compile(_nfc(r"(?i)(?:(?:please|jinn|now|can you) )*(?:show|open|read|give|bring|see|check|update|write)(?: me| up)?(?: your| the| our| my| jinn'?s?)*(?: own| conversation| daily| today'?s?| learning| error| memory)*(?: (back ?log|mistakes?(?: log)?|faults?(?: log)?|problems?)| (?:log|journal|diary)(?: file| book)?s?)(?: file)?(?: of (today|yesterday))?|(?:তোমার |আজকের |জিনের |গতকালের )*(?:(ব্যাকলগ|ভুলের (?:লিস্ট|তালিকা|লগ))|লগ|ডায়েরি)(?: ?ফাইল)?(?:টা)? ?(?:দেখাও|খোলো|খুলো|আপডেট করো|লেখো|পড়ো)"))
_PATH = re.compile(_nfc(r"(?i)(?:(?:please|jinn|now|can you) )*(?:(?:show|tell|give|copy|say|get|read)(?: me)?(?: the| its| this| full| whole| exact| complete)* (?:path|address|location)(?: of)?(?: (?P<of>.+?))?|what(?:'s| is)(?: the| its| full| whole| exact)* (?:path|location)(?: of)?(?: (?P<of2>.+?))?|where (?:exactly )?is (?:this|it)(?: (?:file|folder|picture|page))?(?: saved| kept| stored)?|(?P<of3>.*?)(?:র|এর)? ?(?:পুরো |ফুল |full )?(?:পাথ|path|ঠিকানা)(?:টা)? ?(?:দেখাও|বলো|দাও|কপি করো|কী|কি|copy koro|bolo|dao)|এটা (?:ঠিক )?কোথায় (?:আছে|রাখা))"))


def made_files(files: Files, about: str = "") -> Result:
    """Every file that Jinn made, changed or fetched, the newest first, and whether each of them is still there."""
    words_ = _words(about) - _words("file files folder you made make created wrote saved show list all the ফাইল বানিয়েছ বানালে")
    rows = [f for f in reversed(JOURNAL.files) if f["did"] in ("made", "downloaded", "changed", "unpacked", "copied")]
    if words_:
        rows = [f for f in rows if words_ & _words(f"{Path(f['path']).name} {f['said']}")]
    if not rows:
        raise ToolError(f"I have made no file{' about ' + about if words_ else ''} that I know of")
    told, items = [], []
    for f in rows[:20]:
        path = Path(f["path"])
        there = path.exists()
        size = f", {path.stat().st_size:,} bytes" if there and path.is_file() else ""
        told.append(f"{files.show(path)} [{files.handle(path)}] {f['did']} {time.strftime('%d %b %H:%M', time.localtime(f['time']))}{size}" if there else f"{path.name}: no longer at {path.parent}, somebody moved or removed it")
        items.append(f"{path.name} · {path.parent}{size}" if there else f"{path.name}: no longer there")
    gone = sum(not Path(f["path"]).exists() for f in rows[:20])
    return Result(f"{len(rows)} files, the newest first" + (f"; {gone} of these are gone from their place" if gone else "") + ":\n" + "\n".join(told), title=f"Files I made: {len(rows)}", items=items)


_MADE = re.compile(_nfc(r"(?i)(?:(?:please|jinn|now|can you) )*(?:show|list|open|give|tell)(?: me)?(?: all| the| every| of| which| what)* files?(?: that| which)? (?:you(?:'ve| have)?|jinn(?: has)?) (?:made|created|written|wrote|saved)(?: today| so far)?|(?:what|which) files? (?:did you|have you) (?:make|made|create|created|save|saved|write|written)(?: today| so far)?"
                         r"|(?:জিন |আচ্ছা )?(?:তুমি )?(?:আজ |আজকে |এ পর্যন্ত )?(?:কী কী|কি কি|কোন কোন|যত|যে) ফাইল(?:গুলো)? (?:বানিয়েছ|বানিয়েছো|বানাইছ|বানাইছো|তৈরি করেছ|তৈরি করেছো|সেভ করেছ|সেভ করেছো|বানালে|লিখেছ|লিখেছো)(?: দেখাও| বলো)?|তোমার বানানো (?:সব )?ফাইল(?:গুলো)?(?: দেখাও| কোথায়)?"
                         r"|(?:tumi )?(?:ki ki|kon kon|joto|je) file(?: ?gulo| ?gula)? (?:baniyecho|banaiso|banaicho|banaichila|create korecho|create korso|save korecho|save korso|toiri korecho)(?: dekhao| bolo)?|tomar banano (?:sob )?files?(?: ?gulo| ?gula)?(?: dekhao| kothay)?"))  # fmt: skip
_WHERE_NOW = re.compile(_nfc(r"(?i)where (?:did|have) you (?:save|saved|put|keep|kept|write|wrote|make|made)(?: it| that| the file| this)?|(?:ফাইলটা |ওটা |এটা )?কোথায় (?:সেভ করলে|সেভ করেছ|সেভ করেছো|রাখলে|রেখেছ|রেখেছো|বানালে)|(?:file ?ta |ota |eta )?kothay (?:save korla|save korle|save korso|save korecho|rakhla|rakhle|rekhecho|rakhso)"))


def match(said: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“Open your log”, “show me the path”: at once, without a model."""
    plain = re.sub(r"[.!?।]+$", "", _nfc(said).strip())
    if found := _LOG.fullmatch(plain):
        kind = "backlog" if found[1] or found[3] else "yesterday" if found[2] == "yesterday" or _nfc("গতকাল") in plain else "today"
        return "my_log", {"what": kind}, ("ব্যাকলগটা সামনে। এখানে যা এখনো ঠিক হয়নি।", "The backlog: what is still wrong.") if kind == "backlog" else ("এই যে আমার লগ। নিজে নিজেই আপডেট হয়।", "Here is my log. It keeps itself up to date.")
    if _WRONG.fullmatch(plain):
        return "my_log", {"what": "backlog"}, ("", "")
    if _DONE.fullmatch(plain):
        return "my_log", {"what": "yesterday" if re.search(_nfc(r"(?i)yesterday|গতকাল|kalke"), plain) else "today"}, ("", "")
    if _MADE.fullmatch(plain):
        return "made_files", {"about": ""}, ("এই যে, নতুনটা আগে। কোনটা খুলব বলুন।", "Here they are, the newest first. Say which one I shall open.")
    if _WHERE_NOW.fullmatch(plain):
        return "where_is", {"what": "the file you made last"}, ("", "")
    if found := _PATH.fullmatch(plain):
        return "where_is", {"what": (found["of"] or found["of2"] or found["of3"] or "").strip()}, ("", "")
    return None


for tool in (
    Tool("my_log", "Open and read your own log: what was done today, which files, what he taught, what failed and why, or the backlog of open faults. It is written by itself all the time, so never write such a log with write_file or edit_file", {"what": "today, yesterday, a date like 2026-12-29, or backlog"}, my_log, "Opening the log"),
    Tool("made_files", "Every file that you made, changed or downloaded for him, with its whole path, and whether it is still there. Use it when he looks for something that you made", {"about": "words of its name or of what it was for, or leave out for all of them (optional)"}, made_files, "Looking for the files I made"),
    Tool("where_is", "The whole path of a file or folder, or of what lies open in front of him, and put it in his clipboard", {"what": "its name, or leave out for what is open now (optional)", "copy": "no to only say it (optional)"}, where_is, "Finding the place"),
):  # fmt: skip
    TOOLS[tool.name] = tool
