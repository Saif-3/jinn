"""What Jinn remembers for good. Everything stays in files on this computer.

Every brain that answers him gets it, or the one online would say that it remembers nothing. Only when he has closed
the door in Settings (“share”) does what was said without the internet stay with the local model.

On 29 Dec 2026 he said that lasting memory is a must, so nothing is lost by accident here:
- a fact that changes keeps its older versions, with the days on which each was true;
- what is taken out goes into the archive and can be brought back; only “forget it completely” erases it;
- two facts about the same thing that say different things are noticed when the second comes;
- every day a copy of memory, lessons and the log is laid aside, and a broken file is mended from the newest good copy;
- memory_check looks through all of it, and tries by itself whether what is stored can be found again.
"""

from __future__ import annotations

import io
import json
import math
import os
import random
import re
import time
import unicodedata
import zipfile
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from .learning import DEFAULT_FOLDER
from .settings import SETTINGS

MAX_FACTS = 3000
KEEP_COPIES = 21
OLD = 200 * 86400
FAR, BY_MEANING = 0.2, 1.6  # a fact this near means nothing yet; and how much meaning counts beside the words
ONLY_HERE: ContextVar[bool] = ContextVar("jinn_only_here", default=True)  # is the local model answering?
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_EMPTY = set("the a an is are was were be my your his her saif saif's he she it that this to of in on at for and or with me you i s সাইফ সাইফের আমার আমি তুমি তোমার আপনার আপনি তার সে এটা ওটা হলো হচ্ছে হয় আছে করে করি যে আর ও".split())
_RULES = re.compile(_nfc(r"(?i)\b(?:always|never|from now on|every time|do not|don't|must|should|prefers?|wants?|likes?|hates?|instead of|call him|answer in|rule)\b|সবসময়|সব সময়|কখনো|এখন থেকে|প্রতিবার|পছন্দ|চান|চায়|করবে না|করবা না|দরকার নেই|ডাকবে"))
_NOT = re.compile(_nfc(r"(?i)\b(?:not|never|no longer|don't|doesn't|isn't|stopped|dislikes?|hates?)\b|(?:^| )না(?: |$|।)|নেই|নাই|না$|কখনো"))
_IS = re.compile(_nfc(r"(?i)^(.{2,70}?)\s+(?:is|are|was|=|:|হলো|হচ্ছে|হল)\s+(.+)$"))
_MONTHS = set("january february march april may june july august september october november december জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর".split())
_MOVES = set("moved changed shifted postponed rescheduled now new no longer instead has been have will from পিছিয়ে এগিয়ে বদলে গেছে এখন নতুন হয়েছে হবে তারিখ".split())
_PASSING = re.compile(_nfc(r"(?i)\b(?:today|tomorrow|tonight|now|this week|next week|currently|yesterday)\b|আজ|আগামীকাল|এখন|এই সপ্তাহ|কালকে"))


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[\w\u0980-\u09ff]+", _nfc(text).casefold()) if len(w) > 1}


def _core(text: str) -> set[str]:
    return _words(text) - _EMPTY


def _about(fact: str) -> tuple[frozenset[str], str]:
    """“My bike's number is 12” is about the bike's number."""
    if found := _IS.match(_nfc(fact).strip()):
        subject = frozenset(_core(found[1]))
        if subject:
            return subject, found[2]
    return frozenset(), ""


def clash(new: str, old: str) -> bool:
    """Whether both speak of the same thing and cannot both be true now."""
    (a, x), (b, y) = _about(new), _about(old)
    if a and a == b:
        return _core(x) != _core(y)
    one, two = _core(new), _core(old)
    if len(one) < 2 or len(two) < 2:
        return False
    # “My exam is on 12 February”, then “my exam was moved to 20 February”: the same thing with another number.
    figures = lambda w: {x for x in w if x.isdigit() or x in _MONTHS}  # noqa: E731
    left, right = (w - figures(w) - _MOVES for w in (one, two))
    if figures(one) and figures(two) and figures(one) != figures(two) and len(left) >= 2 and len(right) >= 2 and (left <= right or right <= left):
        return True
    if left and left == right and figures(one) and figures(two) and figures(one) != figures(two) and (figures(one) | figures(two)) & set(_MONTHS):
        return True  # “exam on 12 January”, then “exam on 20 January”: one word and a day
    opposite = bool(_NOT.search(new)) != bool(_NOT.search(old)) or bool(re.search(r"(?i)\balways\b", new)) != bool(re.search(r"(?i)\balways\b", old)) and bool(re.search(r"(?i)\bnever\b", new + old))
    plain = lambda w: w - {"not", "never", "always", "don", "doesn", "না", "নেই", "কখনো", "সবসময়"}  # noqa: E731
    one, two = plain(one), plain(two)
    return opposite and bool(one) and len(one & two) / max(1, len(one | two)) >= 0.7


class Memory:
    def __init__(self, folder: Path | None = None):
        self.folder = folder or DEFAULT_FOLDER.parent / "memory"
        self.mended = ""
        self._near: tuple[str, dict[str, float]] = ("", {})  # what the question means, and how near each fact is to it
        self._points: tuple[float, dict[str, list[int]]] = (-1.0, {})

    @property
    def _file(self) -> Path:
        return self.folder / "facts.json"

    # ── On the disk ───────────────────────────────────────────────────────

    def facts(self) -> list[dict]:
        try:
            rows = json.loads(self._file.read_text("utf-8"))
            if isinstance(rows, list) and all(isinstance(r, dict) and isinstance(r.get("fact"), str) for r in rows):
                return rows
        except FileNotFoundError:
            return []
        except (ValueError, OSError):
            pass
        return self._mend()

    def _mend(self) -> list[dict]:
        """The file is broken, as after a lost power supply: the newest copy that can be read takes its place. The broken one is kept."""
        for copy in sorted(self.copies(), reverse=True):
            try:
                with zipfile.ZipFile(copy) as packed:
                    rows = json.loads(packed.read("memory/facts.json"))
            except (OSError, KeyError, ValueError, zipfile.BadZipFile):
                continue
            os.replace(self._file, self._file.with_name(f"broken-{int(time.time())}.json"))
            self._save(rows)
            self.mended = f"The memory file was broken and was mended from the copy of {copy.stem.removeprefix('memory-')}"
            print(f"Jinn: {self.mended}", flush=True)
            return rows
        return []

    def _save(self, facts: list[dict]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self._file.with_suffix(".new")
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as handle:
            json.dump(facts, handle, ensure_ascii=False, indent=1)
            handle.flush()
            os.fsync(handle.fileno())  # else an empty file may be all that is left when the power goes
        draft.replace(self._file)

    def _lay_aside(self, rows: list[dict], why: str) -> None:
        with os.fdopen(os.open(self.folder / "archive.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as out:
            for row in rows:
                out.write(json.dumps({**row, "gone": int(time.time()), "why": why}, ensure_ascii=False) + "\n")

    def archive(self) -> list[dict]:
        try:
            lines = (self.folder / "archive.jsonl").read_text("utf-8").splitlines()
        except OSError:
            return []
        rows = []
        for line in lines:
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
        return rows

    # ── Remembering ───────────────────────────────────────────────────────

    def add(self, fact: str, source: str = "he said it", when: float = 0, **about: Any) -> str:
        """Keep it. Returns what it replaces, or an empty string. when: the day on which he said it, if that was not now."""
        fact, now = " ".join(fact.split())[:600], int(when or time.time())
        new, old, rest = _words(fact), None, []
        for f in self.facts():
            near = len(new & _words(f["fact"])) / max(1, len(new | _words(f["fact"])))
            if old is None and new and (near >= 0.75 or clash(fact, f["fact"])):
                old = f
            else:
                rest.append(f)
        row: dict[str, Any] = {"fact": fact, "time": now, "only_here": ONLY_HERE.get() and source == "he said it", "source": source, **{k: v for k, v in about.items() if v}}
        replaced = ""
        if old:
            row["since"] = old.get("since", old["time"])
            row["versions"] = old.get("versions", [])
            if _core(old["fact"]) != _core(fact):
                row["versions"] = [*row["versions"], {"fact": old["fact"], "time": old["time"], "until": now}][-20:]
                replaced = old["fact"]
            row["said"] = old.get("said", 1) + 1
            row = {**{k: old[k] for k in ("branch",) if old.get(k)}, **row}
            if _core(old["fact"]) == _core(fact) and old.get("also"):
                row.setdefault("also", old["also"])
        from .journal import JOURNAL

        JOURNAL.add("rule", what=fact + (f" (before: {replaced})" if replaced else ""))
        rows = [*rest, row]
        if len(rows) > MAX_FACTS:
            self._lay_aside(rows[:-MAX_FACTS], "there was no more room")
        self._save(rows[-MAX_FACTS:])
        return replaced

    def mark(self, about: dict[str, dict]) -> None:
        """What tending.py found out about facts: their branch, and other words for them."""
        self._save([{**f, **about.get(f["fact"], {})} for f in self.facts()])

    # ── The days ──────────────────────────────────────────────────────────

    def days(self) -> dict[str, dict]:
        try:
            found = json.loads((self.folder / "days.json").read_text("utf-8"))
            return found if isinstance(found, dict) else {}
        except (OSError, ValueError):
            return {}

    def keep_day(self, day: str, what: dict) -> None:
        rows = self.days() | {day: what}
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self.folder / "days.new"
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            json.dump(dict(sorted(rows.items())), out, ensure_ascii=False, indent=1)
        draft.replace(self.folder / "days.json")

    @property
    def book(self):  # noqa: ANN201
        """The days as a map (daybook.py): made of the talks themselves, so nothing of a day is missing in it."""
        from .daybook import Daybook

        talks = DEFAULT_FOLDER / "turns.jsonl"
        if getattr(self, "_book", None) is None or self._book.talks != talks or self._book.folder != self.folder:
            self._book = Daybook(self.folder, talks)
        return self._book

    def _meant(self, about: str) -> list[dict]:
        words, facts = _words(about), self.facts()
        return [f for f in facts if words and words <= _words(f["fact"])] or [f for f in facts if len(words & _words(f["fact"])) >= max(2, len(words) * 0.6)]

    def remove(self, about: str, forever: bool = False) -> list[str]:
        """Out of the memory. It lies in the archive and can come back, except when he wants it gone completely."""
        gone = self._meant(about)
        if gone:
            self._save([f for f in self.facts() if f not in gone])
            if not forever:
                self._lay_aside(gone, "he said forget it")
        if forever:
            words, old, here = _words(about), self.archive(), {g["fact"] for g in gone}
            kept = [r for r in old if not (words and words <= _words(r["fact"])) and r["fact"] not in here]
            if len(kept) != len(old):
                gone += [{"fact": r["fact"]} for r in old if r not in kept and r["fact"] not in here]
                (self.folder / "archive.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), "utf-8")
        return [f["fact"] for f in gone]

    def bring_back(self, about: str) -> list[str]:
        words, back = _words(about), []
        rows = self.archive()
        for row in rows:
            if words and len(words & _words(row["fact"])) >= max(1, len(words) * 0.6) and row["fact"] not in back:
                back.append(row["fact"])
        if back:
            here = {f["fact"] for f in self.facts()}
            again = [{k: v for k, v in r.items() if k not in ("gone", "why")} for r in {r["fact"]: r for r in rows}.values() if r["fact"] in back and r["fact"] not in here]
            self._save([*self.facts(), *again])
            (self.folder / "archive.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows if r["fact"] not in back), "utf-8")
        return back

    def drop(self, fact: str) -> None:
        """Take out exactly this one."""
        gone = [f for f in self.facts() if f["fact"] == fact]
        if gone:
            self._save([f for f in self.facts() if f["fact"] != fact])
            self._lay_aside(gone, "he took it out in Settings")

    # ── Finding ───────────────────────────────────────────────────────────

    def _open(self, online: bool) -> list[dict]:
        return [f for f in self.facts() if not (online and f.get("only_here") and not SETTINGS["share"])]

    @staticmethod
    def _worth(f: dict) -> float:
        """How far it can be trusted now: said by himself, said again, and not long ago."""
        age = max(0.0, time.time() - f["time"]) / 86400
        worth = (1.0 if f.get("source", "he said it") == "he said it" else 0.7) + min(0.3, 0.1 * (f.get("said", 1) - 1))
        if _PASSING.search(f["fact"]) and age > 3:
            worth *= 0.4  # “today I am in Chattogram”, said last week
        return worth * (0.75 + 0.25 * math.exp(-age / 180))

    def known(self, online: bool, limit: int, about: str = "") -> list[str]:
        """What stands before every answer: his rules, what fits this question, and then the newest."""
        rows = self._open(online)
        if not about:
            return [f["fact"] for f in rows][-limit:]
        ranked = [f for _, f in self._ranked(rows, about)[: max(4, limit // 3)]]
        rules = sorted((f for f in rows if _RULES.search(f["fact"])), key=lambda f: -self._worth(f))[: limit // 2]
        chosen: list[dict] = []
        for f in (*ranked, *rules, *reversed(rows)):
            if f not in chosen and len(chosen) < limit:
                chosen.append(f)
        return [f["fact"] + (f" (until {time.strftime('%d %b %Y', time.localtime(v['until']))}: {v['fact']})" if (v := (f.get("versions") or [None])[-1]) and f in ranked else "") for f in sorted(chosen, key=lambda f: f["time"])]

    # By meaning, not only by words: “what do I ride” is near “he owns a red Yamaha”. The small model for it runs here.

    def points(self) -> dict[str, list[int]]:
        path = self.folder / "meaning.json"
        try:
            changed = path.stat().st_mtime
            if changed != self._points[0]:
                self._points = (changed, json.loads(path.read_text("utf-8")))
        except (OSError, ValueError):
            self._points = (-1.0, {})
        return self._points[1]

    def unweighed(self) -> list[str]:
        have = self.points()
        return [f["fact"] for f in self.facts() if f["fact"] not in have]

    async def weigh(self) -> int:
        """Give every fact its place among the meanings. Those that are gone lose theirs."""
        from .knowledge import embed

        new, here = self.unweighed()[:60], {f["fact"] for f in self.facts()}
        at = await embed(new) if new else None
        if at is None and new:
            return 0
        rows = {k: v for k, v in self.points().items() if k in here} | ({f: [round(float(x) * 127) for x in p] for f, p in zip(new, at)} if at is not None else {})
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self.folder / "meaning.new"
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            json.dump(rows, out, ensure_ascii=False)
        draft.replace(self.folder / "meaning.json")
        return len(rows)

    async def think_of(self, about: str) -> None:
        """Before a search: how near is each fact to this question? Takes a few hundredths of a second, and never more than one."""
        import asyncio

        import numpy as np

        from .knowledge import embed

        points = self.points()
        if not points or len(about) < 4 or self._near[0] == about:
            return
        try:
            at = await asyncio.wait_for(embed([about], question=True), 1.0)
        except (asyncio.TimeoutError, OSError):
            return
        if at is not None:
            close = np.asarray(list(points.values()), np.float32) / 127 @ at[0]
            self._near = (about, dict(zip(points, (float(c) for c in close))))

    def _ranked(self, rows: list[dict], about: str) -> list[tuple[float, dict]]:
        words = _core(about) or _words(about)
        if not words:
            return []
        seen = [_words(" ".join([f["fact"], *(v["fact"] for v in f.get("versions", [])), *f.get("also", [])])) for f in rows]
        rare = {w: math.log(1 + (len(rows) + 1) / (1 + sum(_has(s, w) for s in seen))) for w in words}
        near = self._near[1] if self._near[0] == about else {}
        close = lambda f: max(0.0, near.get(f["fact"], 0.0) - FAR) * BY_MEANING  # noqa: E731
        found = [((sum(rare[w] for w in words if _has(s, w)) / max(0.01, sum(rare.values())) + close(f)) * self._worth(f), f) for f, s in zip(rows, seen)]
        return sorted((x for x in found if x[0] > 0.12), key=lambda x: -x[0])

    def search(self, about: str) -> tuple[str, str, list[str]]:
        """Matching facts, older versions, the archive and old answers: all of it, what an online model may see, and lines for the screen."""
        day = lambda t: time.strftime("%d %b %Y", time.localtime(t))  # noqa: E731
        found: list[tuple[float, str, bool]] = []
        from . import daybook

        asked = daybook.days_in(about)
        there_, hidden = set(self.book.days()), not SETTINGS["share"]
        if whole := daybook.look_up(self.book, about, any_words=True, online=False):  # that day itself, from its first hour to its last
            found.append((9.0, whole, hidden))
        asked -= there_
        for score, date, p in self.book.near(about, most=3):
            when = time.strftime("%A, %d %b %Y", time.strptime(date, "%Y-%m-%d"))
            found.append((score * 0.95, f"{when}, {daybook._hours(p)}, {p['talks']} talks about: {self.book.line(p)}" + (f" Left open: {p['open']}." if p.get("open") else ""), hidden or p["here"] and hidden))
        for date, d in self.days().items():
            near = len([w for w in _core(about) if _has({*d.get("words", []), *_words(d.get("line", ""))}, w)])
            if d.get("line") and date not in there_ and (date in asked or near >= 2):
                found.append((3.0 if date in asked else 0.3 + 0.1 * near, f"{time.strftime('%A, %d %b %Y', time.strptime(date, '%Y-%m-%d'))}, the whole day ({d.get('talks', 0)} talks): {d['line']}", not SETTINGS["share"]))
        for score, f in self._ranked(self.facts(), about)[:8]:
            before = "".join(f" [before {day(v['until'])}: {v['fact']}]" for v in f.get("versions", [])[-3:])
            found.append((score * 1.6, f"Remembered since {day(f.get('since', f['time']))}: {f['fact']}{before}", bool(f.get("only_here")) and not SETTINGS["share"]))
        for score, f in self._ranked([{**r, "time": r["gone"]} for r in self.archive()], about)[:2]:
            found.append((score * 0.7, f"In the archive, taken out on {day(f['gone'])} because {f['why']}: {f['fact']}", bool(f.get("only_here")) and not SETTINGS["share"]))
        try:
            lines = (DEFAULT_FOLDER / "turns.jsonl").read_text("utf-8").splitlines()[-8000:]
        except FileNotFoundError:
            lines = []
        turns = []
        for line in lines:
            try:
                turn = json.loads(line)
            except ValueError:
                continue
            turns.append({"fact": f"{turn['question']} {turn['answer']}", "time": turn["time"], "turn": turn, "source": "he said it"})
        if asked:  # a day of which only the talks are left
            there = [t for t in turns if time.strftime("%Y-%m-%d", time.localtime(t["time"])) in asked]
            step = max(1, len(there) // 7)
            found += [(2.0, f"{time.strftime('%d %b %Y, %H:%M', time.localtime(t['time']))}, Saif: {t['turn']['question'][:200]} / Jinn: {t['turn']['answer'][:160]}", bool(t["turn"].get("here")) or not SETTINGS["share"] and t["turn"]["brain"] != "nvidia") for t in there[::step][:7]]
        for score, f in self._ranked(turns, about)[:8]:
            turn = f["turn"]
            found.append((score, f"{time.strftime('%d %b %Y, %H:%M', time.localtime(turn['time']))}, Saif: {turn['question'][:260]} / Jinn: {turn['answer'][:420]}", bool(turn.get("here")) or not SETTINGS["share"] and turn["brain"] != "nvidia"))
        best = sorted(found, key=lambda f: -f[0])[:9]
        return "\n".join(b[1] for b in best), "\n".join(b[1] for b in best if not b[2]), [b[1][:140] for b in best]

    # ── Copies, and looking after it ──────────────────────────────────────

    @property
    def _shelf(self) -> Path:
        return self.folder / "copies"

    def copies(self) -> list[Path]:
        return list(self._shelf.glob("memory-*.zip"))

    def copy(self) -> Path | None:
        """One copy a day of all that cannot be got back otherwise. The newest three weeks stay, and one of every month."""
        path = self._shelf / f"memory-{time.strftime('%Y-%m-%d')}.zip"
        root = self.folder.parent
        wanted = [*self.folder.glob("*.json*"), *(root / "learning").glob("*.jsonl"), *(root / "journal").glob("*.json*"), *(root / "research").glob("*.json"), root / "words.json"]
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, "w", zipfile.ZIP_DEFLATED) as out:
            count = 0
            for one in wanted:
                if one.is_file() and not one.name.endswith(".new") and one.stat().st_size < 60_000_000:
                    out.write(one, one.relative_to(root).as_posix())
                    count += 1
        if not count:
            return None
        self._shelf.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = path.with_suffix(".new")
        draft.write_bytes(packed.getvalue())
        os.chmod(draft, 0o600)
        draft.replace(path)
        old = sorted(self.copies())
        months = {p.stem[7:14]: p for p in reversed(old)}
        for one in old[:-KEEP_COPIES]:
            if one not in months.values():
                one.unlink(missing_ok=True)
        return path

    def check(self) -> dict[str, Any]:
        """Everything about the memory that can be measured, and what is wrong with it. Nothing is changed."""
        rows, wrong, notes = self.facts(), [], []
        if self.mended:
            wrong.append(self.mended)
        same = [(a["fact"], b["fact"]) for i, a in enumerate(rows[-600:]) for b in rows[-600:][i + 1 :] if clash(a["fact"], b["fact"])]
        wrong += [f"These two cannot both be true: “{a[:120]}” and “{b[:120]}”" for a, b in same[:6]]
        old = [f for f in rows if _PASSING.search(f["fact"]) and time.time() - f["time"] > 14 * 86400]
        notes += [f"May be out of date: “{f['fact'][:120]}” ({time.strftime('%d %b %Y', time.localtime(f['time']))})" for f in old[:6]]
        broken = 0
        try:
            for line in (DEFAULT_FOLDER / "turns.jsonl").read_text("utf-8").splitlines():
                try:
                    json.loads(line)
                except ValueError:
                    broken += 1
        except OSError:
            pass
        if broken:
            wrong.append(f"{broken} lines of the old conversations cannot be read")
        # Tried, not believed: a part of each fact is asked for, and it has to come back among the first five.
        tried = random.sample(rows, min(40, len(rows)))
        hit, missed = 0, []
        for f in tried:
            core = sorted(_core(f["fact"]))
            asked = " ".join(random.sample(core, max(1, min(3, len(core))))) if core else f["fact"]
            if f in [g for _, g in self._ranked(rows, asked)[:5]]:
                hit += 1
            else:
                missed.append(f["fact"][:80])
        copies, good = sorted(self.copies()), ""
        if copies:
            try:
                with zipfile.ZipFile(copies[-1]) as packed:
                    good = "yes" if packed.testzip() is None and ("memory/facts.json" not in packed.namelist() or isinstance(json.loads(packed.read("memory/facts.json")), list)) else "no"
            except (OSError, ValueError, zipfile.BadZipFile):
                good = "no"
            if good == "no":
                wrong.append("The newest copy cannot be read")
        elif rows:
            wrong.append("There is no copy yet")
        from .journal import JOURNAL

        lost = [f["path"] for f in JOURNAL.files if not Path(f["path"]).exists()]
        return {
            "facts": len(rows), "versions": sum(len(f.get("versions", [])) for f in rows), "archive": len(self.archive()), "files": len(JOURNAL.files), "files_gone": len(lost),
            "book": self.book.check(), "tried": len(tried), "found": hit, "missed": missed[:5], "copies": len(copies), "newest_copy": copies[-1].stem.removeprefix("memory-") if copies else "", "copy_good": good, "wrong": wrong, "notes": notes,
        }  # fmt: skip


def _day_in(text: str) -> set[str]:
    """“yesterday”, “গত পরশু”, “on 27 December”: the days that he means."""
    text, now, found = _nfc(text).casefold().translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")), time.time(), set()
    back = lambda n: time.strftime("%Y-%m-%d", time.localtime(now - n * 86400))  # noqa: E731
    if re.search(_nfc(r"day before yesterday|গত ?পরশু|পরশু"), text):
        found.add(back(2))
    elif re.search(_nfc(r"yesterday|গতকাল|গত কাল|কালকে|\bgotokal\b"), text):
        found.add(back(1))
    if re.search(_nfc(r"\btoday\b|আজকে|আজ(?![\u0980-\u09ff])|\bajke\b"), text):
        found.add(back(0))
    if m := re.search(_nfc(r"(\d{1,2}) days? ago|(\d{1,2}) দিন আগে"), text):
        found.add(back(int(m[1] or m[2])))
    names = "january february march april may june july august september october november december".split(), _nfc("জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর").split()
    for m in re.finditer(r"(\d{1,2})(?:st|nd|rd|th|\S{0,3})? ([a-z]{3,9}|[\u0980-\u09ff]+)|([a-z]{3,9}) (\d{1,2})\b", text):
        day, month = (m[1], m[2]) if m[1] else (m[4], m[3])
        at = next((i for row in names for i, n in enumerate(row, 1) if n.startswith(month) or month.startswith(n)), 0) if len(month) >= 2 else 0
        if at and 0 < int(day) < 32:
            year = time.localtime(now).tm_year
            date = f"{year}-{at:02d}-{int(day):02d}"
            found.add(date if date <= back(0) else f"{year - 1}{date[4:]}")
    return found


def _has(words: set[str], wanted: str) -> bool:
    """Bangla and English words change their ends: “বাইকের” is “বাইক”, “files” is “file”."""
    return wanted in words or len(wanted) > 3 and any(len(w) > 3 and (w.startswith(wanted) or wanted.startswith(w)) for w in words)


MEMORY = Memory()
