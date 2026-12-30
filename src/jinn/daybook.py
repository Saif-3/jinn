"""Every day as a map: what was talked and done from when to when, about what, with which files, and what was left open.

30 Dec 2026, Saif: "jinn goto diner ba tar ager din memory mone rakhche to? ami chai o sob kichu mone rakhbe perfectly, mapping
kore kore hok r jevabe hok". Looked at on his computer that day: every one of 1,201 talks was kept, and 116 of 120 were found by
two of their words. But asked “what did we do yesterday?” Jinn had one line and seven talks picked at even distances out of 216.
The 27th, with 243 talks, was “created a test text file and restarted the laptop”.

So the talks of a day are cut into pieces by a program, not by a model: a pause, or another subject, begins a new one. Every talk
is in exactly one piece, so nothing can be missing. Each piece knows its hours, his own words, the tools, the files, what failed.
In quiet minutes a brain gives each piece a title, a line, its subject and other words for it, in Bangla and English. The subjects
tie the days together: what was begun on the 28th and went on on the 29th is one thread. When no brain is there, the pieces are
told in his own words. Nothing of this replaces the talks themselves; it is the way to them.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from . import guard, words
from .learning import DEFAULT_FOLDER
from .settings import SETTINGS

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
PAUSE, MOST = 14 * 60, 34  # so long a silence ends a piece; more talks than this are cut where the subject changes most
_WEAK = set(
    "jinn please okay yes no the and for you your with this that what how can show open close make tell give now again just from have has was are not all want need see look here there them then done good right wrong like know say said "
    "করো কর দাও আমার তোমার তুমি আমি এটা ওটা কি কী এই সেই একটা একটু এখন আবার আছে নেই হবে হয় হলো করে না হ্যাঁ জিন আচ্ছা দেখাও খোলো বন্ধ বলো থেকে মধ্যে করতে পারো কেন কিভাবে কীভাবে ঠিক আর জন্য সাথে "
    "koro kor dao amar tomar tumi ami eta ota ki ei sei ekta ektu ekhon abar ache nai hobe hoy kore na".split()
)
_WORK = {  # what a tool stands for in plain words, for a piece that no brain has read yet
    r"music|play_video|media|volume": ("গান ও ভিডিও", "music and videos"), r"browser|website|web_search|search_in|page|tab|scroll": ("ওয়েব", "the web"), r"folder|file|trash|rename|move|sort|unpack": ("ফাইল ও ফোল্ডার", "files and folders"),
    r"code|program|run_|terminal|python|command": ("কোড ও কমান্ড", "code and commands"), r"screen|click|keyboard|window|app": ("স্ক্রিন ও অ্যাপ", "the screen and programs"), r"picture|photo|image|take_apart|bench|sculpt": ("ছবি ও থ্রিডি", "pictures and 3D things"),
    r"remind|agenda|alarm": ("অ্যালার্ম ও কাজের তালিকা", "alarms and things to do"), r"research|read_page|book|study": ("পড়াশোনা ও রিসার্চ", "reading and research"), r"setting|visit|voice|live": ("জিনের নিজের সেটিং", "Jinn's own settings"), r"send_message|mail|whatsapp": ("মেসেজ", "messages"),
    r"remember|recall|memory|forget": ("মনে রাখা", "remembering"), r"weather": ("আবহাওয়া", "the weather"),
}  # fmt: skip


def core(text: str) -> set[str]:
    """The words that carry a subject, in one script: “downloads folder ta” and “ডাউনলোড ফোল্ডারটা” come near each other."""
    text = _nfc(text).casefold()
    text += " " + words.banglish(text[:400])
    found = {re.sub(_nfc(r"(?:গুলোকে|গুলো|টাকে|টার|টা|টি|য়ের|ের|কে|তে|ে|র)$"), "", w) if len(w) > 4 and re.match(r"[\u0980-\u09ff]", w) else w[:-1] if len(w) > 4 and w.endswith("s") and w.isascii() else w for w in re.findall(r"[\w\u0980-\u09ff]{3,}", text)}
    return {w for w in found if len(w) > 2 and w not in _WEAK and not w.isdigit()}


def day_of(at: float) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(at))


class Daybook:
    def __init__(self, folder: Path, talks: Path | None = None) -> None:
        self.folder, self.talks = folder, talks or DEFAULT_FOLDER / "turns.jsonl"
        self._kept: tuple[tuple, list[dict]] | None = None

    @property
    def file(self) -> Path:
        return self.folder / "daybook.json"

    def rows(self) -> list[dict]:
        """Every talk that was ever kept, in order. Read again only when something was added."""
        try:
            stat = self.talks.stat()
        except OSError:
            return []
        stamp = (stat.st_size, stat.st_mtime_ns)
        if self._kept and self._kept[0] == stamp:
            return self._kept[1]
        rows = []
        for line in self.talks.read_text("utf-8", "replace").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("question") and isinstance(row.get("time"), (int, float)):
                rows.append(row)
        rows.sort(key=lambda r: r["time"])
        self._kept = (stamp, rows)
        return rows

    # ── The pieces, made by a program ─────────────────────────────────────

    def pieces(self, day: str) -> list[dict[str, Any]]:
        """The day in pieces. Every talk of it is in exactly one."""
        rows = [r for r in self.rows() if day_of(r["time"]) == day]
        parts: list[list[dict]] = []
        for r in rows:
            if parts and r["time"] - parts[-1][-1]["time"] <= PAUSE:
                parts[-1].append(r)
            else:
                parts.append([r])
        cut: list[list[dict]] = []
        while parts:
            one = parts.pop(0)
            if len(one) <= MOST:
                cut.append(one)
                continue
            seen = [core(r["question"]) | {f"#{t}" for t in r.get("tools") or []} for r in one]
            best = max(range(8, len(one) - 7), key=lambda i: (one[i]["time"] - one[i - 1]["time"]) / 60 - 14 * _near(seen[max(0, i - 8) : i], seen[i : i + 8]) - abs(i - len(one) / 2) / len(one) * 3)
            parts[:0] = [one[:best], one[best:]]
        said = self.told().get(day, {})
        return [self._piece(p) | said.get(str(int(p[0]["time"])), {}) for p in cut]

    def _piece(self, rows: list[dict]) -> dict[str, Any]:
        from .journal import JOURNAL

        a, b = rows[0]["time"], rows[-1]["time"]
        tools = Counter(t for r in rows for t in r.get("tools") or [])
        files = [f for f in JOURNAL.files if a - 60 <= f["time"] <= b + 240 and f["did"] not in ("opened", "read")]
        kinds = Counter()
        for tool, n in tools.items():
            if hit := next((k for k in _WORK if re.search(k, tool)), None):
                kinds[hit] += n
        return {
            "from": a, "to": b, "talks": len(rows), "rows": rows, "tools": [t for t, _ in tools.most_common(6)], "files": [f["path"] for f in files], "here": all(r.get("here") for r in rows),
            "work": [_WORK[k] for k, _ in kinds.most_common(2)], "failed": sum(bool(re.search(_nfc(r"(?i)could not|failed|did not work|cannot|পারিনি|পারছি না|হয়নি|পেলাম না"), r.get("answer", "")[:300])) for r in rows),
        }  # fmt: skip

    # ── What a brain has said about them ──────────────────────────────────

    def told(self) -> dict[str, dict[str, dict]]:
        try:
            found = json.loads(self.file.read_text("utf-8"))
            return found if isinstance(found, dict) else {}
        except (OSError, ValueError):
            return {}

    def tell(self, day: str, about: dict[str, dict]) -> None:
        rows = self.told()
        rows[day] = rows.get(day, {}) | about
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self.folder / "daybook.new"
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            json.dump(dict(sorted(rows.items())), out, ensure_ascii=False, indent=0)
        draft.replace(self.file)

    def days(self) -> dict[str, int]:
        return dict(Counter(day_of(r["time"]) for r in self.rows()))

    def untold(self, online: bool = True) -> tuple[str, list[dict]] | None:
        """The next pieces that no brain has read: yesterday first, then today as far as it is over, then further back."""
        today, said = day_of(time.time()), self.told()
        for day in sorted(self.days(), key=lambda d: (d == today, -int(d.replace("-", "")))):
            want = [p for p in self.pieces(day) if "title" not in p and p["talks"] > 1 and time.time() - p["to"] > PAUSE and not (online and p["here"])]
            want = [p for p in want if said.get(day, {}).get(str(int(p["from"])), {}).get("tries", 0) < 3]
            if want:
                return day, want[:3]
        return None

    def subjects(self) -> dict[str, list[str]]:
        """The threads: a subject and the days on which it came up."""
        found: dict[str, set[str]] = defaultdict(set)
        for day, about in self.told().items():
            for p in about.values():
                if p.get("subject"):
                    found[p["subject"]].add(day)
        return {s: sorted(d) for s, d in sorted(found.items(), key=lambda x: -len(x[1]))}

    async def read(self, ask: Any, online: bool = True) -> str:
        """Three pieces of a day, read by a brain: a title, a line, the thread, and other words for finding it."""
        if not (todo := self.untold(online)):
            return ""
        day, some = todo
        text = []
        for i, p in enumerate(some, 1):
            rows = [r for r in p["rows"] if not (online and r.get("here"))]
            step = max(1, len(rows) // 26)
            text.append(f"PIECE {i}, {_hours(p, False)}\n" + "\n".join(f"he: {' '.join(r['question'].split())[:210]} | Jinn: {' '.join(str(r.get('answer', '')).split())[:110]} | did: {', '.join((r.get('tools') or [])[:3]) or '-'}" for r in rows[::step]))
        threads = list(self.subjects())[:40]
        found = await ask(_READ.replace("{threads}", "; ".join(threads) or "none yet"), guard.clean("\n\n".join(text)), 1800)
        about = {}
        for i, p in enumerate(some, 1):
            one, key = found.get(str(i)), str(int(p["from"]))
            tries = self.told().get(day, {}).get(key, {}).get("tries", 0)
            clean = _checked(one, p) if isinstance(one, dict) else None
            about[key] = clean if clean else {"tries": tries + 1}
        self.tell(day, about)
        good = [a["title"] for a in about.values() if "title" in a]
        return f"{day}: {'; '.join(good) or 'nothing that could be used'}"

    # ── Asked for ─────────────────────────────────────────────────────────

    def whole(self, day: str, bengali: bool = False, most: int = 5200, online: bool = True) -> str:
        """The whole day from the first hour to the last, nothing left out: small pieces in one line each."""
        parts = [p for p in self.pieces(day) if not (online and p["here"] and not SETTINGS["share"])]
        if not parts:
            return ""
        date = time.strftime("%A, %d %B %Y", time.strptime(day, "%Y-%m-%d"))
        talks = sum(p["talks"] for p in parts)
        room = max(120, (most - 200) // len(parts))
        lines = [f"{date}: {talks} talks in {len(parts)} pieces, from {_clock(parts[0]['from'])} to {_clock(parts[-1]['to'])}. This is all of it, in order."]
        for p in parts:
            lines.append(f"- {_hours(p)}, {p['talks']} talks: {self.line(p, bengali)}"[:room] + (f" Files: {', '.join(Path(f).name for f in p['files'][:4])}." if p["files"] else ""))
        ahead = [p["open"] for p in parts if p.get("open")]
        if ahead:
            lines.append("Left open that day: " + "; ".join(ahead[:8]))
        return "\n".join(lines)

    @staticmethod
    def line(p: dict, bengali: bool = False) -> str:
        if "title" in p:
            return f"{p['title_bn' if bengali and p.get('title_bn') else 'title']}. {p.get('line', '')}"
        own = sorted((r["question"] for r in p["rows"]), key=lambda q: -len(core(q)))[:3]
        return (f"{', '.join(w[0 if bengali else 1] for w in p['work'])}. " if p["work"] else "") + "He said: " + " / ".join(f"“{' '.join(q.split())[:90]}”" for q in own)

    def lately(self, most: int = 1100) -> str:
        """What stands before the brain in every talk: today so far, yesterday, and the days before, so that he never has to begin anew."""
        said, now = [], time.time()
        for back, name in ((0, "Earlier today"), (1, "Yesterday"), (2, "The day before yesterday")):
            parts = [p for p in self.pieces(day_of(now - back * 86400)) if p["talks"] > 1 and not (p["here"] and not SETTINGS["share"])]
            if not back:
                parts = [p for p in parts if now - p["to"] > 600]
            if parts:
                big = sorted(sorted(parts, key=lambda p: -p["talks"])[: 8 if back < 2 else 5], key=lambda p: p["from"])
                said.append(f"{name}: " + "; ".join(f"{_clock(p['from'])} {p.get('title') or (p['work'][0][1] if p['work'] else ' '.join(p['rows'][0]['question'].split())[:50])}" for p in big))
        return "\n".join(said)[:most]

    def near(self, about: str, days: set[str] | None = None, most: int = 5) -> list[tuple[float, str, dict]]:
        """The pieces that fit some words best, in all days or in these: by their title, thread and other words, and by what he said in them."""
        want = core(about)
        if not want:
            return []
        every = [(d, p) for d in (days or self.days()) for p in self.pieces(d)]
        seen = [(core(" ".join([p.get("title", ""), p.get("title_bn", ""), p.get("line", ""), p.get("subject", ""), " ".join(p.get("words", []))])), core(" ".join(r["question"] for r in p["rows"]))) for _, p in every]
        import math

        many = {w: sum(_in(w, a) or _in(w, b) for a, b in seen) for w in want}
        rare = {w: math.log(1 + len(every) / (1 + n)) * (1 if n else 0.4) for w, n in many.items()}  # a word that stands nowhere tells little against a piece
        found = [(sum(rare[w] * (1.0 if _in(w, a) else 0.7 if _in(w, b) else 0) for w in want) / max(0.01, sum(rare.values())), d, p) for (d, p), (a, b) in zip(every, seen)]
        return sorted((f for f in found if f[0] > 0.3), key=lambda f: -f[0])[:most]

    def check(self) -> dict[str, Any]:
        """Counted, not believed: is every talk in a piece, and how many pieces has a brain read?"""
        days = self.days()
        inside = {d: self.pieces(d) for d in days}
        return {"days": len(days), "talks": sum(days.values()), "in_pieces": sum(p["talks"] for ps in inside.values() for p in ps), "pieces": sum(map(len, inside.values())), "read": sum("title" in p for ps in inside.values() for p in ps), "threads": len(self.subjects())}


_READ = """You keep the diary of Saif and his assistant Jinn. You get pieces of their talks. For each piece say what it was REALLY about, so that he finds it again in a year. Only what stands there; never conclude, never praise. His words were written down by a machine and can be misheard: do not repeat nonsense, say what he was after.
Threads that exist already (use one of them again when a piece belongs to it, word for word): {threads}
Answer with JSON, one entry for each piece, by its number:
{"1": {"title": "4 to 9 English words, concrete: names, files, sites, subjects", "title_bn": "the same in natural Bangla", "line": "one or two English sentences: what he asked for, what came of it, what he decided or disliked", "open": "what was left undone or failed at the end, in a few words, or empty", "subject": "the thread, 1 to 3 English words", "words": ["8 to 14 single words for finding it again, half in Bangla script, half English"]}}"""


def _checked(one: dict, p: dict) -> dict[str, Any] | None:
    text = lambda k, most: " ".join(str(one.get(k) or "").split())[:most]  # noqa: E731
    title, line = text("title", 110), text("line", 420)
    if len(title) < 6 or len(line) < 12:
        return None
    there = " ".join(f"{r['question']} {r.get('answer', '')}" for r in p["rows"]) + _hours(p, False)
    digits = lambda t: set(re.findall(r"\d{2,}", t.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))))  # noqa: E731
    if digits(title + line) - digits(there):
        return None  # a number that nobody said
    extra = [w for w in (_nfc(str(x)).casefold().strip() for x in one.get("words") or [] if isinstance(x, (str, int))) if 2 < len(w) < 30][:16] if isinstance(one.get("words"), list) else []
    return {"title": title, "title_bn": text("title_bn", 130), "line": line, "open": "" if re.fullmatch(r"(?i)\W*(?:none|nothing|empty|n/?a|no)?\W*", text("open", 160)) else text("open", 160), "subject": text("subject", 40).lower(), "words": extra}


def _in(w: str, there: set[str]) -> bool:
    return w in there or len(w) > 3 and any(len(x) > 3 and (x.startswith(w) or w.startswith(x)) for x in there)


def _near(a: list[set[str]], b: list[set[str]]) -> float:
    """How much two runs of talks have in common, 0 to 1."""
    x, y = set().union(*a), set().union(*b)
    return len(x & y) / max(1, min(len(x), len(y)))


def _clock(at: float) -> str:
    return time.strftime("%H:%M", time.localtime(at))


def _hours(p: dict, day: bool = True) -> str:
    return f"{_clock(p['from'])}" + (f"-{_clock(p['to'])}" if p["to"] - p["from"] > 90 else "")


# ── Which days he means ───────────────────────────────────────────────────

_WEEK = [("monday|mon", "সোমবার|সোম"), ("tuesday|tue", "মঙ্গলবার"), ("wednesday|wed", "বুধবার"), ("thursday|thu", "বৃহস্পতিবার|বিষ্যুদবার"), ("friday|fri", "শুক্রবার"), ("saturday|sat", "শনিবার"), ("sunday|sun", "রবিবার|রোববার")]
_WEEK_LATIN = ["shombar|sombar", "mongolbar", "budhbar", "brihospotibar|brishpotibar", "shukrobar|sukrobar", "shonibar|sonibar", "robibar"]
_PAST = re.compile(_nfc(r"(?i)\b(?:did|was|were|said|told|asked|talked|made|worked|had|happened|last|ago|remember)\b|ছিল|ছিলাম|ছিলে|ছি(?= |$|\?)|লাম(?= |$|\?)|বলেছ|করেছ|হয়েছে|হইছে|মনে আছে|গেছে|করলাম|\w+(?:chilam|silam|chila|sila|lam|chi|si|eche|echi)\b|\bmone ache\b"))
_THEN = re.compile(_nfc(r"(?i)\b(?:what|which|everything|all|tell|remember|did|show|list|summary|recap)\b|কী|কি(?= |$|\?)|সব|বলো|মনে|\b(?:ki|sob|shob|bolo|mone)\b"))


def days_in(text: str, now: float | None = None) -> set[str]:
    """“the day before yesterday”, “গত সপ্তাহে”, “শনিবার”, “3 din age”: more ways to name a day than memory._day_in knows."""
    from .memory import _day_in

    now = now or time.time()
    said, back = _nfc(text).casefold().translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")), lambda n: day_of(now - n * 86400)
    found = set(_day_in(text))
    said = re.sub(_nfc(r"day before yesterday|গত ?পরশু"), "porshu", said)
    if re.search(_nfc(r"\b(?:goto )?(?:porshu|porsu|parshu)\b|\bday before(?: yesterday)?\b|তার আগের দিন|\btar ager din\b"), said):
        found |= {back(2)} if re.search(r"porshu|porsu|parshu|day before", said) or not re.search(_nfc(r"গতকাল|goto ?kal|yesterday"), said) else {back(1), back(2)}
    if re.search(_nfc(r"\b(?:goto ?kal(?:ke)?|gatokal|yesterday)\b|গতকাল|গত ?রাত|\blast night\b|\bgoto ?rat(?:e)?\b"), said):
        found.add(back(1))
    if re.search(_nfc(r"কালকে?(?= |$)|\bkal(?:ke)?\b"), said):  # tomorrow or yesterday: the verb tells
        found = found | {back(1)} if _PAST.search(said) else found - {back(1)}
    if re.search(_nfc(r"আগের দিন|\bager din\b|previous day"), said) and not found:
        found.add(back(1))
    if m := re.search(_nfc(r"(\d{1,2}|এক|দুই|তিন|চার|পাঁচ|ek|dui|tin|char|pach|two|three|four|five) ?(?:din|days?|দিন) (?:age|ago|আগে)"), said):
        n = {"এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ek": 1, "dui": 2, "tin": 3, "char": 4, "pach": 5, "two": 2, "three": 3, "four": 4, "five": 5}.get(m[1]) or int(m[1])
        found.add(back(n))
    if m := re.search(_nfc(r"(?:last|past|previous|গত|শেষ|goto|ses|shesh) ?(\d{1,2}|two|three|few|দুই|তিন|কয়েক|koyek|dui|tin)? ?(?:days|দিনে?|dine?)(?= |$|\?|র)"), said):
        n = {"two": 2, "three": 3, "few": 4, "দুই": 2, "তিন": 3, "কয়েক": 4, "koyek": 4, "dui": 2, "tin": 3, None: 1}.get(m[1]) or int(m[1])
        found |= {back(i) for i in range(1, min(n, 14) + 1)}
    if re.search(_nfc(r"\b(?:last|past|this) week\b|(?:গত|এই) সপ্তাহ|\b(?:goto|ei) (?:soptah|shoptah|week)"), said):
        found |= {back(i) for i in range(0 if re.search(_nfc(r"this week|এই সপ্তাহ|\bei "), said) else 1, 8)}
    today = time.localtime(now).tm_wday
    for i, ((en, bn), latin) in enumerate(zip(_WEEK, _WEEK_LATIN)):
        if re.search(_nfc(rf"\b(?:{en}|{latin})\b|(?:{bn})"), said) and _PAST.search(said):
            found.add(back((today - i) % 7 or 7))
    return {d for d in found if d <= back(0)}


def asks_day(text: str) -> set[str]:
    """He wants to know what was on a day (or several), and not to do something with today's news."""
    said = _nfc(text)
    if len(said) > 240 or not _PAST.search(said) or not _THEN.search(said):
        return set()
    return days_in(text)


def look_up(book: Daybook, text: str, bengali: bool = False, most: int = 6500, online: bool = True, any_words: bool = False) -> str:
    """What the brain gets before it answers a question about a day: the whole of it, and the talks that fit his other words best."""
    days = sorted(days_in(text) if any_words else asks_day(text))
    if not days:
        return ""
    have = [d for d in days if d in book.days()]
    none = [d for d in days if d not in have]
    parts = [book.whole(d, bengali, max(900, most // max(1, len(have))), online) for d in have]
    rest = re.sub(_nfc(r"(?i)\b(?:yesterday|day|before|last|week|night|what|did|we|do|did|tell|me|about|everything|all|goto ?kal(?:ke)?|porshu|korlam|korsilam|korechilam|ki|sob|kichu|amra)\b|গতকাল|গত|পরশু|কালকে|আমরা|আমি|কী|কি|করেছিলাম|করলাম|হয়েছিল|সব|কিছু"), " ", _nfc(text))
    for score, day, p in book.near(rest, set(have), 3) if have and core(rest) else []:
        rows = [r for r in p["rows"] if not (online and r.get("here") and not SETTINGS["share"])]
        fits = sorted(rows, key=lambda r: -len(core(rest) & core(f"{r['question']} {r.get('answer', '')}")))[:5]
        parts.append(f"Closest to his words, {day} {_hours(p)}: " + " | ".join(f"{_clock(r['time'])} he: “{' '.join(r['question'].split())[:200]}” Jinn: “{' '.join(str(r.get('answer', '')).split())[:200]}”" for r in sorted(fits, key=lambda r: r["time"])))
    if none:
        parts.append(f"On {', '.join(none)} nothing was talked; say so.")
    return "\n\n".join(parts)
