"""The memory looks after itself, in the quiet minutes.

On 29 Dec 2026 he said: the memory has to be the best part of the brain, and it may use trees and patterns to order itself as
it thinks best. That day 711 talks lay on his computer, and only seven facts had come out of them, because a fact was kept
only when he said “remember”. So now, when he is away:

1. gather   what he told about himself in his talks is lifted out of them. Each fact needs his own words as proof, word for
            word; without them it is thrown away. A second look asks whether it is really about him and lasts.
2. branch   every fact gets its place in the tree, and other words by which he may ask for it, in Bangla and in English.
3. tidy     what was only true for one day goes into the archive, and what stands there twice becomes one.
4. pieces   each day is cut into pieces by what they were about, and each gets a title, a line and its thread (daybook.py).
   days     and the day itself two lines about what was talked and done, so that “what did we do yesterday?” has an answer.
5. try      every fact is looked for by its other words. If less can be found than before, everything is put back.

Nothing is deleted: the archive and a copy of every day keep it. In Settings, Memory, he sees each fact with where it is from.
When “Online brains may see” is off, or he had typed something for this computer only, the brain on this computer does it.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

from . import guard
from .learning import DEFAULT_FOLDER
from .memory import _PASSING, Memory, _core, _words, clash
from .settings import SETTINGS

BRANCHES = {
    "People": "his family, friends, teachers", "Study and exams": "school, exams, results, courses", "Work and projects": "his jobs, his company, his channels, what he builds", "Plans and dates": "what is going to happen, with its day",
    "Things and computers": "what he owns and uses", "Places": "where he lives and goes", "What he likes": "taste, food, music, habits", "How Jinn should be": "rules for Jinn, language, manner", "Other things": "the rest",
}  # fmt: skip
CHUNK = 45  # talks that are read together
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_COMMAND = re.compile(_nfc(r"(?i)^\W*(?:(?:please|jinn|hey|ok|can you|could you|now|জিন|আচ্ছা|একটু)[, ]+)*(?:open|close|play|stop|pause|show|go|find|search|click|scroll|make|create|write|delete|turn|set|take|type|read|look|what|which|who|when|where|how|why|is|are|do|does|খোলো|বন্ধ|দেখাও|চালাও|থামো|কী|কি)\b"))
_ABOUT_HIM = re.compile(_nfc(r"(?i)\b(?:i|i'?m|i'?ve|my|mine|me|we|our)\b|আমি|আমার|আমাকে|আমাদের|আমরা|\b(?:ami|amar|amake|amader|amra)\b"))
# What his words have to look like before they count as something he tells: about himself, whole, and no question or order.
_ASKS = re.compile(_nfc(r"(?i)\?|^\W*(?:(?:please|okay?|now|jinn|hey|so|and|আচ্ছা|জিন)[, ]+)*(?:tell me|show me|give me|can you|could you|would you|will you|do you|did you|are you|what|which|who|whose|when|where|how|why|is|are|does|am i|আমাকে (?:বলো|দেখাও|দাও)|বলো|বলতে পার)\b|\b(?:tell|show|give) me\b|\bwhat(?:['’ ]?s| is| can| should)\b|(?:^| )(?:কী|কি|কোন|কোনটা|কবে|কখন|কোথায়|কত|কেন|কীভাবে|কিভাবে|কে)(?= |$|।)"))
_READ = """You read what Saif said to his assistant Jinn, line by line, and lift out lasting facts about HIM and his life: people in it, studies, work, plans with their date, what he owns, where he lives, what he likes, how he wants Jinn to behave from now on.
Not wanted: orders for this moment, questions, tests, complaints, praise, what he wants to see or play now, feelings of the moment, anything about computers in general, anything Jinn said.
From “what is inside my numbers folder” nothing follows about him; from “great, I like it” neither, because nobody knows later what “it” was.
Only what he states himself. Never conclude, never complete, never guess. If a line is a question, it states nothing.
Answer with JSON: {"facts": [{"line": 12, "quote": "his exact words, copied letter by letter from that line", "fact": "one short English sentence that begins with Saif or His", "branch": "one of: %s", "also": ["8 to 12 single words by which he may ask for it later: other words for the same thing and the general words for its kind (brother: sibling, family; bike: motorcycle, vehicle), half of them Bangla in Bangla script, half English"]}]}. With nothing to keep: {"facts": []}""" % ", ".join(BRANCHES)
_AGAIN = """These facts were lifted out of what Saif said to his assistant. For each decide whether it may be kept for years: the quote really says it, it is about himself, his life, or how Jinn should treat him from now on (not about the assistant's errors, not an order for the moment, not a test sentence, not something he only asked about), somebody who reads the fact alone understands it, and it will still matter in a month. A folder, a file or a page that he mentions while giving an order is no fact about him.
Answer with JSON: {"keep": [numbers of those that pass]}. When in doubt, leave it out."""
_ALSO = """For each numbered fact about Saif give the branch it belongs to (one of: %s) and 8 to 12 single words by which he may ask for it later: other words for the same thing, and the general words for its kind (brother: sibling, family; bike: motorcycle, vehicle; workers: employees, staff; birthday: born), half of them Bangla in Bangla script, half English. Answer with JSON: {"1": {"branch": "…", "also": ["…"]}, "2": …}""" % ", ".join(BRANCHES)
_DAY = """You get what Saif and his assistant Jinn said and did on one day. Write what a diary would keep: at most two short English sentences about what he worked on, asked for and decided, and what was left open. Only what stands there. Answer with JSON: {"diary": "the one or two sentences", "words": ["8 to 12 single words for finding it again, half Bangla in Bangla script, half English"]}"""


async def _online(system: str, text: str, length: int) -> dict:
    from .branches import _ask

    return await _ask(system, text, length)


async def _here(system: str, text: str, length: int) -> dict:
    from .branches import _json
    from .study import think

    try:
        return _json(await think(text, length, as_json=True, system=system)) or {}
    except Exception as exc:  # noqa: BLE001  (Ollama is away: later again)
        print(f"Jinn, looking after the memory: {type(exc).__name__}", flush=True)
        return {}


def _flat(text: str) -> str:
    return " ".join(re.findall(r"[\w\u0980-\u09ff]+", _nfc(text).casefold()))


_ALWAYS = re.compile(_nfc(r"(?i)\b(?:from now on|always|never|every ?time|in future)\b|এখন থেকে|সবসময়|সব সময়|কখনো|প্রতিবার|\b(?:ekhon theke|shobshomoy|sobsomoy)\b"))
_TO_JINN = re.compile(_nfc(r"(?i)\b(?:you|your|yours|jinn|tumi|tomar|tomake)\b|(?:^| )(?:তুমি|তোমার|তোমাকে|তুই|আপনি|আপনার|আপনাকে)(?= |$|[।,?!])"))
_NOW = re.compile(_nfc(r"(?i)\b(?:i )?(?:can|could|can'?t|cannot|do ?n'?t|now) (?:see|hear|find)\b|\bi (?:see|am seeing|got|am looking|was asking|said|told|asked|mean|meant|think|guess)\b|\b(?:screen|display)\b|দেখতে পা|শুনতে পা|দেখছি|বলেছি|বলছি|বললাম|পেয়েছি"))
_VAGUE = re.compile(r"(?i)\b(?:something|someone|somebody|things?|stuff|it|this|that)\b")
_WISH = re.compile(_nfc(r"(?i)\b(?:want|wanna|need|would like|like) to\b|\blet(?:'?s| me| us)\b|(?:চাই|চাচ্ছি|দরকার|লাগবে)(?= |$|।)|\b(?:chai|cai|lagbe|dorkar)\b"))
_LATER = re.compile(_nfc(r"(?i)\b(?:year|month|some ?day|future|dream|goal|become|career|after my|before my|plan(?:ning)? to)\b|বছর|মাস|ভবিষ্যৎ|স্বপ্ন|লক্ষ্য|হতে চাই|\b(?:bochor|mash|hote chai)\b"))
_ORDER = re.compile(
    _nfc(
        r"(?i)^\W*(?:(?:please|okay?|ok|now|then|jinn|hey|so|and|just|yes|no|well|great|good|আচ্ছা|জিন|এখন|তাহলে|হ্যাঁ)[, ]+)*(?:open|close|play|stop|pause|show|go|find|search|click|scroll|make|create|write|delete|turn|set|take|type|read|look|talk|speak|teach|help|give|tell|start|let|put|try|use|send|call|say|do|don'?t|keep|bring|move|download|remind|translate|suppose|imagine|pretend|check|change|add|remove|learn|remember)\b"
        r"|(?:করো|কর|দাও|দেখাও|খোলো|বলো|লেখো|শেখাও|শোনাও|চালাও|থামাও|বানাও|নাও|যাও|রাখো)\W*$|\b(?:koro|dao|dekhao|kholo|bolo|chalao|banao)\W*$"
    )
)


def tells(quote: str) -> bool:
    """Does he tell something that lasts, or does he only want something now? Out of his real talks of 27 December came
    “his language is English” (“talk to me in English”) and “he likes the song X” (“play me the song X”)."""
    quote = _nfc(quote)
    if _ALWAYS.search(quote):
        return True  # a rule for all later days
    if _ORDER.search(quote) or _TO_JINN.search(quote) or _NOW.search(quote):
        return False
    return not _WISH.search(quote) or bool(_LATER.search(quote))


def proved(fact: dict, line: str) -> bool:
    """His own words carry it: the quote stands there, and every number of the fact stands in the quote or its line."""
    quote = _flat(str(fact.get("quote", "")))
    if len(quote.split()) < 3 or quote not in _flat(line):
        return False
    if _VAGUE.search(str(fact.get("fact", ""))) or len(_core(str(fact.get("fact", ""))) - {"has", "have"}) < 2:
        return False  # “Saif got something” helps nobody
    if not tells(str(fact["quote"])):
        return False
    start = _flat(line).find(quote)  # an order that began before the words that it quotes is still an order
    before = re.split(r"[.!?।\n]", _nfc(line)[: max(0, _nfc(line).casefold().find(_nfc(str(fact["quote"])).casefold()[:12]))])[-1] if start > 0 else ""
    if before.strip() and _ORDER.search(before) and not _ALWAYS.search(before):
        return False
    if _ASKS.search(_nfc(str(fact["quote"]))) or not _ABOUT_HIM.search(_nfc(str(fact["quote"]))) or not _ABOUT_HIM.search(_nfc(line)):
        return False
    if re.fullmatch(_nfc(r"(?i)\W*(?:\w+\W+){0,2}(?:i|we) (?:really )?(?:do ?n.?t )?(?:like|love|hate|want|need|see|know) (?:it|this|that|them)\W*"), str(fact["quote"])):
        return False
    digits = lambda t: set(re.findall(r"\d+", t.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))))  # noqa: E731
    return digits(str(fact.get("fact", ""))) <= digits(line)


class Keeper:
    def __init__(self, memory: Memory | None = None, talks: Path | None = None):
        from .memory import MEMORY

        self.memory = memory or MEMORY
        self.talks = talks or DEFAULT_FOLDER / "turns.jsonl"
        self.weighed = 0.0

    @property
    def _file(self) -> Path:
        return self.memory.folder / "tending.json"

    @property
    def book(self):  # noqa: ANN201
        from .daybook import Daybook

        if getattr(self, "_book", None) is None:
            self._book = Daybook(self.memory.folder, self.talks)
        return self._book

    def state(self) -> dict[str, Any]:
        try:
            found = json.loads(self._file.read_text("utf-8"))
            return found if isinstance(found, dict) else {}
        except (OSError, ValueError):
            return {}

    def _keep(self, **what: Any) -> None:
        self._write(self._file, self.state() | what)

    def _write(self, path: Path, what: Any) -> None:
        self.memory.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = path.with_suffix(".new")
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            json.dump(what, out, ensure_ascii=False, indent=1)
        draft.replace(path)

    def said(self, after: float = 0, until: float = 9e12) -> list[dict]:
        rows = []
        try:
            for line in self.talks.read_text("utf-8", "replace").splitlines():
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if after < row.get("time", 0) <= until and row.get("question"):
                    rows.append(row)
        except OSError:
            pass
        return rows

    def due(self) -> str:
        """What there is to do, in the order in which it is worth doing, or nothing."""
        now, state = time.time(), self.state()
        fresh = self.said(state.get("read", 0), now - 600)  # the talk has rested for ten minutes
        if len(fresh) >= 12 or fresh and now - fresh[0]["time"] > 6 * 3600 or len(fresh) and state.get("read", 0) == 0:
            return "gather"
        if any(not f.get("also") or f.get("branch") not in BRANCHES for f in self.memory.facts()) and now - state.get("branched", 0) > 1800:
            return "branch"
        if now - self.weighed > 1800 and self.memory.unweighed():
            self.weighed = now  # the small model may not be there; then half an hour later again
            return "meaning"
        if now - state.get("read_days", 0) > 45 and self.book.untold():
            return "pieces"
        if self._day_without_line():
            return "days"
        if now - state.get("tidied", 0) > 20 * 3600 and self.memory.facts():
            return "tidy"
        return ""

    async def step(self, online: bool) -> str:
        """One piece of work, half a minute at most. Says what came of it."""
        what = self.due()
        ask = _online if online and SETTINGS["share"] else _here
        if what == "gather":
            return await self.gather(ask, online)
        if what == "branch":
            return await self.branch(ask)
        if what == "meaning":
            return f"{await self.memory.weigh()} facts can be found by their meaning"
        if what == "pieces":
            self._keep(read_days=int(time.time()))
            return await self.book.read(ask, ask is _online)
        if what == "days":
            return await self.day(ask, online)
        if what == "tidy":
            return await asyncio.to_thread(self.tidy)
        return ""

    # ── 1. Out of his talks ───────────────────────────────────────────────

    async def gather(self, ask: Any, online: bool = False) -> str:
        state = self.state()
        rows = self.said(state.get("read", 0), time.time() - 600)[:CHUNK]
        if not rows:
            return ""
        last = rows[-1]["time"]
        mine = [r for r in rows if _ABOUT_HIM.search(_nfc(r["question"])) and not (r.get("here") and ask is _online) and len(r["question"]) < 1500]
        mine = [r for r in mine if not (_COMMAND.search(_nfc(r["question"])) and len(r["question"]) < 70)]
        if not mine:
            self._keep(read=last)
            return f"read {len(rows)} talks, nothing about him in them"
        text = "\n".join(f"{i}. [{time.strftime('%A, %d %B %Y', time.localtime(r['time']))}] {' '.join(r['question'].split())[:700]}" for i, r in enumerate(mine, 1))
        found = await ask(_READ, text, 1800)
        if "facts" not in found:
            tries = state.get("tries", 0) + 1
            self._keep(tries=0 if tries >= 4 else tries, **({"read": last} if tries >= 4 else {}))  # one that cannot be read does not stop all others
            return "no brain could read the talks now"
        good = []
        for f in found["facts"] if isinstance(found["facts"], list) else []:
            try:
                row = mine[int(f["line"]) - 1]
            except (KeyError, ValueError, IndexError, TypeError):
                continue
            words = str(f.get("fact", "")).strip()
            if not 8 < len(words) < 240 or not proved(f, row["question"]) or _PASSING.search(words) or guard.clean(words) != words or row["question"].rstrip().endswith("?"):
                continue
            good.append((f, row))
        if good:
            checked = await ask(_AGAIN, "\n".join(f"{i}. {f['fact']} | his words: “{f['quote']}” | the whole line: “{' '.join(r['question'].split())[:300]}”" for i, (f, r) in enumerate(good, 1)), 200)
            passed = {int(n) for n in checked.get("keep", []) if str(n).isdigit()} if isinstance(checked.get("keep"), list) else set()
            good = [g for i, g in enumerate(good, 1) if i in passed]
        kept = [f["fact"] for f, row in good if self._add(f, row)]
        self._keep(read=last, tries=0, gathered=state.get("gathered", 0) + len(kept))
        if kept:
            from .journal import JOURNAL

            JOURNAL.add("rule", what="Out of his talks into the memory: " + "; ".join(kept)[:400])
        return f"read {len(rows)} talks, kept {len(kept)}" + (f": {'; '.join(kept)}" if kept else "")

    def _add(self, f: dict, row: dict) -> bool:
        """Into the memory, but never over something newer or something that he had told it to remember later than this."""
        fact, when = " ".join(str(f["fact"]).split()), row["time"]
        for old in self.memory.facts():
            both = _core(fact) & _core(old["fact"])
            same = len(both) / max(1, min(len(_core(fact)), len(_core(old["fact"])))) >= 0.8
            if (same or clash(fact, old["fact"])) and (old["time"] >= when or same and not clash(fact, old["fact"])):
                return False
        gone = {" ".join(r["fact"].split()).casefold() for r in self.memory.archive() if r.get("why") in ("he said forget it", "he took it out in Settings")}
        if any(len(_core(fact) & _core(g)) / max(1, len(_core(g))) >= 0.7 for g in gone):
            return False  # he wanted this forgotten
        self.memory.add(fact, source="from a talk", when=when, proof=str(f["quote"])[:200], branch=f.get("branch") if f.get("branch") in BRANCHES else "", also=_only_words(f.get("also")))
        return True

    # ── 2. Its place in the tree, and other words for it ──────────────────

    async def branch(self, ask: Any) -> str:
        rows = [f for f in self.memory.facts() if not f.get("also") or f.get("branch") not in BRANCHES][:14]
        self._keep(branched=int(time.time()))
        if not rows:
            return ""
        found = await ask(_ALSO, "\n".join(f"{i}. {f['fact']}" for i, f in enumerate(rows, 1)), 1500)
        about = {}
        for i, f in enumerate(rows, 1):
            one = found.get(str(i))
            if isinstance(one, dict) and (also := _only_words(one.get("also"))):
                about[f["fact"]] = {"also": also, "branch": one.get("branch") if one.get("branch") in BRANCHES else "Other things"}
        if about:
            self.memory.mark(about)
            self._keep(branched=0)  # the next ones may follow at once
        return f"{len(about)} facts got their place and other words"

    # ── 3. Tidy ───────────────────────────────────────────────────────────

    def tidy(self) -> str:
        """Twice becomes once, and what was only for a day goes into the archive. Afterwards it is tried whether as much is found as before."""
        self.memory.copy()
        before = self.memory.facts()
        found_before = self.found(before)
        now, stay, aside = time.time(), [], []
        for f in before:
            if _PASSING.search(f["fact"]) and now - f["time"] > 14 * 86400 and f.get("said", 1) < 3:
                aside.append((f, "it was only for that time"))
                continue
            twin = next((s for s in stay if _core(f["fact"]) and _twice(f["fact"], s["fact"])), None)
            if twin is None:
                stay.append(dict(f))
                continue
            short, long = sorted((twin, f), key=lambda x: len(_core(x["fact"])))
            whole = dict(long) | {"since": min(x.get("since", x["time"]) for x in (twin, f)), "time": max(twin["time"], f["time"]), "said": twin.get("said", 1) + f.get("said", 1)}
            whole["also"] = list(dict.fromkeys([*long.get("also", []), *short.get("also", [])]))[:16]
            whole["versions"] = [*twin.get("versions", []), *f.get("versions", [])][-20:]
            whole["only_here"] = bool(twin.get("only_here")) or bool(f.get("only_here"))
            if long.get("source") != "he said it" and short.get("source", "he said it") == "he said it":
                whole["source"] = "he said it"
            stay[stay.index(twin)] = whole
            aside.append((short, f"it stands in “{long['fact'][:80]}”"))
        if aside:
            self.memory._save(stay)
            after = self.found(self.memory.facts())
            if after < found_before - 0.02:  # it got worse: everything back as it was
                self.memory._save(before)
                self._keep(tidied=int(now), found=round(found_before, 3))
                return "tidying made finding worse, so all was put back"
            for f, why in aside:
                self.memory._lay_aside([f], why)
        score = self.found(self.memory.facts())
        self._keep(tidied=int(now), found=round(score, 3))
        return f"{len(aside)} laid aside, {len(stay)} facts, found by other words: {score:.0%}"

    def found(self, rows: list[dict]) -> float:
        """Every fact is asked for with its own other words, two at a time. How often is it among the first three?"""
        tried = hit = 0
        for f in rows:
            words = f.get("also") or sorted(_core(f["fact"]))
            for k in range(0, min(len(words) - 1, 6), 2):
                tried += 1
                hit += f["fact"] in [g["fact"] for _, g in self.memory._ranked(rows, f"{words[k]} {words[k + 1]}")[:3]]
        return hit / tried if tried else 1.0

    # ── 4. The days ───────────────────────────────────────────────────────

    def _day_without_line(self) -> str:
        have, today = self.memory.days(), time.strftime("%Y-%m-%d")
        count: dict[str, int] = {}
        for r in self.said(time.time() - 40 * 86400):
            day = time.strftime("%Y-%m-%d", time.localtime(r["time"]))
            count[day] = count.get(day, 0) + 1
        return next((d for d in sorted(count, reverse=True) if d != today and count[d] >= 3 and d not in have), "")

    async def day(self, ask: Any, online: bool = False) -> str:
        day = self._day_without_line()
        if not day:
            return ""
        start = time.mktime(time.strptime(day, "%Y-%m-%d"))
        rows = [r for r in self.said(start - 1, start + 86400) if not (r.get("here") and ask is _online)]
        step = max(1, len(rows) // 70)
        lines = [f"{time.strftime('%H:%M', time.localtime(r['time']))} he: {' '.join(r['question'].split())[:150]} | did: {', '.join(r.get('tools', [])[:3]) or 'answered'}" for r in rows[::step]]
        told = await ask(_DAY, "\n".join(lines) or "nothing", 500)
        line = "" if len(str(told.get("diary", ""))) < 20 else " ".join(str(told.get("diary", "")).split())[:400]
        if not line and self.state().get("day_tries", {}).get(day, 0) < 2:
            tries = self.state().get("day_tries", {})
            self._keep(day_tries=tries | {day: tries.get(day, 0) + 1})
            return "no brain could sum up the day now"
        self.memory.keep_day(day, {"line": line, "words": _only_words(told.get("words")), "talks": len(rows)})
        return f"{day}: {line}"


def _twice(one: str, two: str) -> bool:
    """The same thing said twice: one holds all that the other says, with the same numbers and the same yes or no."""
    a, b = _core(one), _core(two)
    if min(len(a), len(b)) < 2 or clash(one, two):
        return False
    numbers = lambda w: {x for x in w if x.isdigit()}  # noqa: E731
    return numbers(a) == numbers(b) and (a <= b or b <= a) and bool({"not", "never", "না", "নেই"} & _words(one)) == bool({"not", "never", "না", "নেই"} & _words(two))


def _only_words(given: Any) -> list[str]:
    if not isinstance(given, list):
        return []
    words = [_nfc(str(w)).casefold().strip() for w in given]
    return list(dict.fromkeys(w for w in words if 1 < len(w) < 30 and not guard.clean(w) != w))[:12]


KEEPER = Keeper()
