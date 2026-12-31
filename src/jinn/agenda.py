"""Alarms, timers, reminders and his list of things to do.

He asked for it on 29 Dec 2026: “why can it not do the simple things”. So they need no brain and no internet: the time is
read here out of his own sentence, in Bangla, English or both, and the answer always says the full day and hour, so that a
time that was understood wrongly is noticed at once and not when it is too late.

What he said is kept with it, and when he says “this” or “that”, also what he was speaking about and which window lay before
him: a reminder that only says “do it” helps nobody. What repeats comes again; what was due while the computer was off is
told at the next start. It can only ring while Jinn runs and the computer is awake.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import unicodedata
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from . import groups
from .system import door, machine, place
from .tools import TOOLS, Files, Result, Tool, ToolError

FILE = place.DATA / "agenda.json"
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

# ── Reading a time out of a sentence ──────────────────────────────────────

_NUMBERS = {_nfc(k): v for k, v in {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "twenty five": 25, "thirty": 30, "forty": 40, "forty five": 45, "fifty": 50,
    "এক": 1, "একটা": 1, "দুই": 2, "দুইটা": 2, "দুটো": 2, "দু": 2, "তিন": 3, "তিনটা": 3, "চার": 4, "চারটা": 4, "পাঁচ": 5, "পাঁচটা": 5, "ছয়": 6, "ছয়টা": 6, "সাত": 7, "সাতটা": 7, "আট": 8, "আটটা": 8, "নয়": 9, "নয়টা": 9, "দশ": 10, "দশটা": 10, "এগারো": 11, "এগারোটা": 11, "বারো": 12, "বারোটা": 12, "পনেরো": 15, "বিশ": 20, "কুড়ি": 20, "পঁচিশ": 25, "ত্রিশ": 30, "তিরিশ": 30, "চল্লিশ": 40, "পঁয়তাল্লিশ": 45, "পঞ্চাশ": 50,
    "ek": 1, "dui": 2, "tin": 3, "char": 4, "pach": 5, "choy": 6, "sat": 7, "shat": 7, "aat": 8, "noy": 9, "dosh": 10, "egaro": 11, "baro": 12, "ponero": 15, "bish": 20, "trish": 30,
}.items()}  # fmt: skip
_DAYS = [
    ("monday", "mon", "সোমবার", "shombar", "sombar"), ("tuesday", "tue", "মঙ্গলবার", "mongolbar"), ("wednesday", "wed", "বুধবার", "budhbar"), ("thursday", "thu", "বৃহস্পতিবার", "brihospotibar"),
    ("friday", "fri", "শুক্রবার", "shukrobar", "sukrobar"), ("saturday", "sat", "শনিবার", "shonibar", "sonibar"), ("sunday", "sun", "রবিবার", "robibar"),
]  # fmt: skip
_MONTHS = [
    ("january", "jan", "জানুয়ারি", "জানুয়ারী"), ("february", "feb", "ফেব্রুয়ারি", "ফেব্রুয়ারী"), ("march", "mar", "মার্চ"), ("april", "apr", "এপ্রিল"), ("may", "মে"), ("june", "jun", "জুন"), ("july", "jul", "জুলাই"),
    ("august", "aug", "আগস্ট"), ("september", "sep", "sept", "সেপ্টেম্বর"), ("october", "oct", "অক্টোবর"), ("november", "nov", "নভেম্বর"), ("december", "dec", "ডিসেম্বর"),
]  # fmt: skip
_B, _E = r"(?<![\w\u0980-\u09ff])", r"(?![\w\u0980-\u09ff])"
_N = r"(\d+(?:\.\d+)?|" + "|".join(sorted((re.escape(k) for k in _NUMBERS), key=len, reverse=True)) + r"|an?|half an?|half|আধা|আধ|দেড়|আড়াই|adha|der|arai)"
_UNIT = r"(seconds?|secs?|minutes?|mins?|minit|hours?|hrs?|days?|weeks?|সেকেন্ড|মিনিট|ঘণ্টা|ঘন্টা|দিন|সপ্তাহ|ghonta|ghanta|din|shoptah)"
_SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
_PART = {  # part of the day: words, and the hour that it means when none is said
    "dawn": (r"dawn|ভোর(?:ে|বেলা)?|bhor(?:e|bela)?", 5), "morning": (r"(?:in the |this )?morning|সকাল(?:ে|বেলা)?|(?:shokal|sokal)(?:e|bela)?", 8), "noon": (r"(?:at )?(?:noon|midday)|দুপুর(?:ে|বেলা)?|dupur(?:e|bela)?", 13),
    "afternoon": (r"(?:in the |this )?afternoon|বিকা?ল(?:ে|বেলা)?|বিকেল(?:ে|বেলা)?|bik[ae]l(?:e|bela)?", 16), "evening": (r"(?:in the |this )?evening|সন্ধ্যা(?:য়|বেলা)?|সন্ধে(?:য়|বেলা)?|(?:shondha|sondha)(?:y|i|bela)?", 19), "night": (r"(?:at |to)?night|রাত(?:ে|্রে)?|raat(?:e)?|rat(?:e)?", 21),
}  # fmt: skip


def _unit(word: str) -> str:
    word = word.casefold()
    if word.startswith(("sec", _nfc("সে"))):
        return "s"
    if word.startswith(("min", _nfc("মি"))):
        return "m"
    if word.startswith(("h", "gh", _nfc("ঘ"))):
        return "h"
    return "d" if word.startswith(("d", _nfc("দ"))) else "w"


def _number(word: str) -> float:
    word = _nfc(word.casefold().strip())
    fixed = {"a": 1, "an": 1, "half": 0.5, "half a": 0.5, "half an": 0.5, _nfc("আধা"): 0.5, _nfc("আধ"): 0.5, "adha": 0.5, _nfc("দেড়"): 1.5, "der": 1.5, _nfc("আড়াই"): 2.5, "arai": 2.5}
    return fixed[word] if word in fixed else _NUMBERS[word] if word in _NUMBERS else float(word)


class When:
    """What a sentence says about time, and what is left of it without that."""

    def __init__(self, at: datetime | None = None, repeat: str = "", rest: str = "", sure: bool = True, span: float = 0):
        self.at, self.repeat, self.rest, self.sure = at, repeat, rest, sure
        self.event: datetime | None = None  # when the thing itself is, and he wants to hear of it before
        self.span = span  # seconds, when he said how long and not at which hour


_AHEAD = re.compile(
    _nfc(
        rf"(?i)(?:(?P<day>(?:on |in )?the (?:day|evening|night) before|(?:এর |তার )?আগের (?:দিন|রাত)\S*(?: (?:সকাল|দুপুর|বিকা?ল|বিকেল|সন্ধ্যা|রাত)\S*)?|ager (?:din|rat)\w*(?: (?:sokal|shokal|bikal|bikel|sondha|rat)\w*)?)"
        rf"|{_B}{_N} ?{_UNIT}(?:ের|er)? (?:before(?:hand)?|earlier|ahead|in advance|আগে|age)(?: (?:it|that|থেকে))?)(?:ই)?{_E}"
    )
)


def when(text: str, now: datetime | None = None, alarm: bool = False) -> When:
    """Reads the time, also “my meeting is on Friday at 10, remind me the evening before”."""
    text = _nfc(text)
    m = _AHEAD.search(text.translate(_DIGITS))
    event = _read(text[: m.start()] + " " + text[m.end() :], now, alarm) if m else None
    if not m or not event or not event.at or event.span:
        return _read(text, now, alarm)
    if m["day"]:
        part = m["day"].casefold()
        hour = 21 if re.search(_nfc(r"রাত|night|\brat|\s?rat"), part) else 19 if re.search(_nfc(r"সন্ধ্যা|evening|sondha"), part) else 17 if re.search(_nfc(r"বিক|bik"), part) else 9
        at = (event.at - timedelta(days=1)).replace(hour=hour, minute=0)
    else:
        found = [g for g in m.groups() if g]
        at = event.at - timedelta(seconds=_number(found[0]) * _SECONDS[_unit(found[1])])
    out = When(at, "", event.rest)
    out.event = event.at
    return out


def _read(text: str, now: datetime | None = None, alarm: bool = False) -> When:
    now = now or datetime.now()
    said = _nfc(text).translate(_DIGITS)
    low = said.casefold()
    cut: list[tuple[int, int]] = []

    def find(look: str) -> re.Match | None:
        if m := re.search(_nfc(look), low):
            cut.append(m.span())
        return m

    # “in ten minutes”, “১০ মিনিট পরে”, “for 5 minutes”, “এক ঘণ্টা ২০ মিনিটের টাইমার”
    # A span of time, said in one or two parts, as something that is still to pass.
    span = rf"{_B}{_N} ?{_UNIT}(?:ের|er)?(?:,? (?:and |আর |ar )?{_N} ?{_UNIT}(?:ের|er)?)?"
    if m := re.search(_nfc(rf"{_B}(?:in|after|for) (?:the next )?{span[len(_B):]}|{span} (?:পরে?|বাদে?|pore?|por|bade?|later|from now|er moddhe|এর মধ্যে)|{span}(?:ে|এ|e)?(?= ?(?:timer|টাইমার))|{_B}timer (?:for |of )?{span[len(_B):]}"), low):
        found = [g for g in m.groups() if g]
        if len(found) >= 2 and not re.search(_nfc(r"প্রতি|every|proti"), low[max(0, m.start() - 8) : m.start()]):
            seconds = sum(_number(found[k]) * _SECONDS[_unit(found[k + 1])] for k in range(0, len(found) - 1, 2))
            cut.append(m.span())
            if 0 < seconds < 400 * 86400:
                return When(now + timedelta(seconds=seconds), "", _rest(said, cut), span=seconds)

    repeat, day = "", None
    names = {n: i for i, row in enumerate(_DAYS) for n in row}
    week = "|".join(sorted((re.escape(_nfc(n)) for n in names), key=len, reverse=True))
    every = rf"{_B}(?:every|each|প্রতি|proti) ?((?:(?:{week})(?:, ?| and | আর | ar )?)+){_E}|{_B}(?:on )?({week})s{_E}"
    if m := find(every):
        repeat = "weekly:" + ",".join(str(i) for i in sorted({names[n] for n in re.findall(_nfc(week), m[1] or m[2])}))
    elif find(rf"{_B}(?:every ?day|daily|each day|every (?:morning|evening|night)|প্রতিদিন|রোজ|প্রতি দিন|proti ?din|roj|protidin){_E}"):
        repeat = "daily"
        if m2 := re.search(r"every (morning|evening|night)", low):
            low = low.replace(m2[0], f"      {m2[1]}".ljust(len(m2[0]))[: len(m2[0])])
    elif find(rf"{_B}(?:(?:on |every )?(?:week ?days?|working days?)|কাজের দিন(?:ে|গুলোতে)?){_E}"):
        repeat = "weekly:0,1,2,3,6" if _bengal_week() else "weekly:0,1,2,3,4"

    if find(rf"{_B}(?:day after tomorrow|(?:আগামী ?)?পরশু(?:দিন)?|porshu){_E}"):
        day = now.date() + timedelta(days=2)
    elif find(rf"{_B}(?:tomorrow|tmrw?|(?:আগামী ?)?কাল(?:কে|কের|ের)?|agami ?kal|kal(?:ke|ker)?){_E}"):
        day = now.date() + timedelta(days=1)
    elif find(rf"{_B}(?:today|আজ(?:কে|কের)?|aj(?:ke|ker)?){_E}"):
        day = now.date()
    elif re.search(rf"{_B}tonight{_E}", low):
        day = now.date()
    elif not repeat and (m := find(rf"{_B}(?:(?:on|by|next|this|coming|আগামী|এই|agami|ei) )*({week})(?:ে|e)?{_E}")):
        ahead = (names[m[1]] - now.weekday()) % 7
        day = now.date() + timedelta(days=ahead or 7)
    else:
        months = {n: i for i, row in enumerate(_MONTHS, 1) for n in row}
        month = "|".join(sorted((re.escape(_nfc(n)) for n in months), key=len, reverse=True))
        if m := find(rf"{_B}(?:on )?(?:the )?(\d{{1,2}})(?:st|nd|rd|th|ই|শে|লা|রা|ঠা)? (?:of )?({month})(?:,? (\d{{4}}))?{_E}|{_B}(?:on )?({month}) (\d{{1,2}})(?:st|nd|rd|th)?(?:,? (\d{{4}}))?{_E}"):
            number, name, year = (m[1], m[2], m[3]) if m[1] else (m[5], m[4], m[6])
            try:
                day = now.date().replace(year=int(year or now.year), month=months[name], day=int(number))
            except ValueError:
                day = None
            if day and not year and day < now.date():
                day = day.replace(year=now.year + 1)
        elif m := find(rf"{_B}(?:on |by )?(?:the (\d{{1,2}})(?:st|nd|rd|th)|(\d{{1,2}}) ?(?:ই |শে )?(?:তারিখ(?:ে)?|tarikhe?)){_E}"):  # the next 5th
            for ahead in range(1 if int(m[1] or m[2]) == now.day else 0, 63):
                if (now.date() + timedelta(days=ahead)).day == int(m[1] or m[2]):
                    day = now.date() + timedelta(days=ahead)
                    break

    part = ""
    for name, (look, _) in _PART.items():
        if find(rf"{_B}(?:{look}){_E}"):
            part = name
            break
    if not part and re.search(rf"{_B}tonight{_E}", low):
        find(rf"{_B}tonight{_E}")
        part = "night"

    hour = minute = None
    half = ""
    clock = r"(?:o'?clock|টা(?:য়|র সময়|র দিকে|র)?|ta(?:y|i|r shomoy)?|তা(?:য়)?)"
    word = "|".join(sorted((re.escape(k) for k, v in _NUMBERS.items() if v <= 12), key=len, reverse=True))
    if m := find(rf"{_B}(?:at |by |around |@ ?)?(\d{{1,2}})[:.](\d{{2}}) ?(a\.?m\.?|p\.?m\.?)?(?: ?{clock})?{_E}"):
        hour, minute, half = int(m[1]), int(m[2]), (m[3] or "")[:1]
    elif m := find(rf"{_B}(সাড়ে|sare|share|half past|সোয়া|shoya|soya|quarter past|পৌনে|poune|quarter to) ?(\d{{1,2}}|{word}) ?(a\.?m\.?|p\.?m\.?)?(?: ?{clock})?{_E}"):
        hour, half = int(_number(m[2])), (m[3] or "")[:1]
        kind = m[1]
        minute = 30 if kind in (_nfc("সাড়ে"), "sare", "share", "half past") else 15 if kind in (_nfc("সোয়া"), "shoya", "soya", "quarter past") else 45
        hour = (hour - 1) % 24 if minute == 45 else hour
    elif m := find(rf"{_B}(?:at |by |around |@ ?)?(\d{{1,2}}|{word}) ?(a\.?m\.?|p\.?m\.?){_E}"):
        hour, minute, half = int(_number(m[1])), 0, m[2][:1]
    elif m := find(rf"{_B}(?:at |by |around )?(\d{{1,2}}|{word}) ?{clock}(?: (\d{{1,2}}|{'|'.join(re.escape(k) for k in _NUMBERS)}) ?(?:মিনিট(?:ে)?|minute?))?{_E}"):
        hour, minute = int(_number(m[1])), int(_number(m[2])) if m[2] else 0
        behind = low[m.end() :].strip()
        if not alarm and not part and not day and not repeat and re.search(_nfc(r"(?:টা|ta)$"), m[0]) and behind and not re.match(_nfc(r"[,।.!?]|বাজ|সময়|নাগাদ|দিকে|মনে|baj|mone|nagad"), behind):
            hour = minute = None  # “৫টা ডিম” are five eggs and not five o'clock
            cut.pop()
    elif m := find(rf"{_B}(?:at|by|around|@) ?(\d{{1,2}}|{word}){_E}(?! ?(?:%|percent|{_UNIT}))"):
        hour, minute = int(_number(m[1])), 0
    if hour is not None and (hour > 24 or minute > 59):
        hour = None
    if hour is None and part and (m := re.search(rf"{_B}(\d{{1,2}}){_E}", _blank(low, cut))) and int(m[1]) <= 12:  # “সকাল ৭ এ”, “rat 10”
        hour, minute = int(m[1]), 0
        cut.append(m.span())
    if hour is None and part == "noon" and "noon" in low:
        hour, minute, part, half = 12, 0, "", "p"
    if hour is None and find(rf"{_B}(?:at )?midnight|মাঝ ?রাতে?{_E}"):
        hour, minute, half = 12, 0, "a"

    rest = _rest(said, cut)
    if hour is None and not part and not day and not repeat:
        return When(None, "", rest)
    said_hour = hour is not None
    if hour is None:
        hour, minute = _PART[part][1] if part else (8 if alarm else 9), 0
        guess = True
    elif half == "p" and hour < 12:
        hour, guess = hour + 12, False
    elif half == "p":
        guess = False
    elif half == "a":
        hour, guess = hour % 12, False
    elif part and hour <= 12:
        hour, guess = _with_part(hour, part), False
    else:
        guess = hour <= 12 and not half and not part
    minute = minute or 0
    if hour == 24:
        hour = 0

    if repeat:
        if guess and said_hour and 1 <= hour <= 4 and not alarm:
            hour += 12
        first = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        return When(following(first - timedelta(days=1), repeat, now), repeat, rest, not guess)
    if day is None:  # only an hour: the next time that it comes
        at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        ways = [at] + ([at + timedelta(hours=12)] if guess and said_hour and hour < 12 else [])
        if guess and re.search(_nfc(r"\bwake\b|ডেকে|জাগি|তুলে|\b(?:deke|jagiye|tule)\b"), low):
            ways = [at]  # nobody is woken at half past six in the evening
        ways = [w + timedelta(days=1) if w <= now else w for w in ways]
        return When(min(ways), "", rest, not guess)
    if guess and said_hour and (1 <= hour <= (3 if alarm else 5) or day == now.date() and now.hour >= hour < 12):
        hour += 12
    if part == "night" and hour < 5 and said_hour:  # “tonight at 1” is after midnight
        day += timedelta(days=1)
    return When(datetime(day.year, day.month, day.day, hour, minute), "", rest, not guess)


def _with_part(hour: int, part: str) -> int:
    if part in ("dawn", "morning"):
        return hour % 12 if hour == 12 else hour
    if part == "noon":
        return hour + 12 if hour < 7 else hour  # 11 and 12 at noon are what they are
    if part in ("afternoon", "evening"):
        return hour + 12 if hour < 12 else hour
    return hour + 12 if 6 <= hour < 12 else 0 if hour == 12 else hour  # at night: 10 is 22, 12 is midnight, 2 is after midnight


def _bengal_week() -> bool:
    return time.strftime("%z") == "+0600"  # there Friday and Saturday are free


def _blank(text: str, cut: list[tuple[int, int]]) -> str:
    out = list(text)
    for a, b in cut:
        out[a:b] = " " * (b - a)
    return "".join(out)


def _rest(said: str, cut: list[tuple[int, int]]) -> str:
    return " ".join(_blank(said, cut).split())


def following(after: datetime, repeat: str, now: datetime) -> datetime:
    """The next time of something that repeats."""
    days = {int(d) for d in repeat.partition(":")[2].split(",") if d} or set(range(7))
    at = after
    for _ in range(800):
        at += timedelta(days=1)
        if at > now and at.weekday() in days:
            return at
    return at


# ── Saying a time ─────────────────────────────────────────────────────────


def spoken(at: datetime, bengali: bool, now: datetime | None = None) -> str:
    now = now or datetime.now()
    days = (at.date() - now.date()).days
    if bengali:
        part = "রাত" if at.hour < 4 else "ভোর" if at.hour < 6 else "সকাল" if at.hour < 12 else "দুপুর" if at.hour < 15 else "বিকাল" if at.hour < 18 else "সন্ধ্যা" if at.hour < 20 else "রাত"
        clock = f"{at.hour % 12 or 12}টা" if not at.minute else f"{at.hour % 12 or 12}টা {at.minute} মিনিট"
        names = ("সোমবার", "মঙ্গলবার", "বুধবার", "বৃহস্পতিবার", "শুক্রবার", "শনিবার", "রবিবার")
        day = "আজ" if days == 0 else "আগামীকাল" if days == 1 else "পরশু" if days == 2 else names[at.weekday()] if 2 < days < 7 else f"{at.day} {_MONTHS[at.month - 1][2] if len(_MONTHS[at.month - 1]) > 2 else _MONTHS[at.month - 1][-1]}"
        return _nfc(f"{day} {part} {clock}".translate(_BN_DIGITS))
    day = "today" if days == 0 else "tomorrow" if days == 1 else at.strftime("%A") if 1 < days < 7 else f"on {at.day} {at.strftime('%B')}"
    return f"{day} at {at.hour % 12 or 12}:{at.minute:02d} {'AM' if at.hour < 12 else 'PM'}"


def _repeats(repeat: str, bengali: bool) -> str:
    if repeat == "daily":
        return "প্রতিদিন" if bengali else "every day"
    if repeat.startswith("weekly:"):
        days = [int(d) for d in repeat[7:].split(",") if d]
        return ("প্রতি " + ", ".join(_nfc(_DAYS[d][2]) for d in days)) if bengali else "every " + ", ".join(_DAYS[d][0].capitalize() for d in days)
    return ""


def _in(seconds: float, bengali: bool) -> str:
    seconds = max(0, round(seconds))
    hours, minutes = seconds // 3600, seconds % 3600 // 60
    if seconds < 60:
        return f"{seconds} সেকেন্ড".translate(_BN_DIGITS) if bengali else f"{seconds} seconds"
    if bengali:
        return " ".join(x for x in (f"{hours} ঘণ্টা" if hours else "", f"{minutes} মিনিট" if minutes else "") if x).translate(_BN_DIGITS)
    return " ".join(x for x in (f"{hours} hour{'s' * (hours > 1)}" if hours else "", f"{minutes} minute{'s' * (minutes > 1)}" if minutes else "") if x)


# ── The list ──────────────────────────────────────────────────────────────


class Agenda:
    def __init__(self, file: Path | None = None):
        self._own = file
        self.front = ""  # the one that stands in front of him now
        self.rev = 0
        self.waiting: dict[str, Any] | None = None  # a reminder without a time: he was asked “when?”
        self.told: set[str] = set()

    @property
    def file(self) -> Path:
        return self._own or FILE

    def rows(self) -> list[dict[str, Any]]:
        try:
            rows = json.loads(self.file.read_text("utf-8"))
            return [r for r in rows if isinstance(r, dict) and r.get("id") and r.get("kind")] if isinstance(rows, list) else []
        except FileNotFoundError:
            return []
        except (OSError, ValueError):
            try:  # the version before the last change
                return json.loads(self.file.with_suffix(".old").read_text("utf-8"))
            except (OSError, ValueError):
                return []

    def save(self, rows: list[dict[str, Any]]) -> None:
        old = [r for r in rows if r["state"] not in ("waiting", "rings")]
        rows = [r for r in rows if r["state"] in ("waiting", "rings")] + old[-200:]
        self.file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self.file.with_suffix(".new")
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            json.dump(rows, out, ensure_ascii=False, indent=1)
            out.flush()
            os.fsync(out.fileno())
        if self.file.is_file():
            os.replace(self.file, self.file.with_suffix(".old"))
        draft.replace(self.file)
        self.rev += 1

    def add(self, kind: str, text: str, at: datetime | None, repeat: str = "", said: str = "", context: str = "") -> dict[str, Any]:
        text = " ".join(text.split())[:300]
        for one in self.open():  # said twice, or handed on twice: it is one thing
            if (one["kind"], one["text"].casefold(), one["repeat"]) == (kind, text.casefold(), repeat) and (one["at"] is None and at is None or one["at"] and at and abs(one["at"] - at.timestamp()) < 60) and (text or time.time() - one["made"] < 120):
                return one
        row = {"id": uuid.uuid4().hex[:8], "kind": kind, "text": " ".join(text.split())[:300], "at": at.timestamp() if at else None, "repeat": repeat, "made": time.time(), "said": said[:400], "context": context[:300], "state": "waiting"}
        self.save([*self.rows(), row])
        return row

    def change(self, which: str, **what: Any) -> dict[str, Any] | None:
        rows = self.rows()
        row = next((r for r in rows if r["id"] == which), None)
        if row:
            row.update(what)
            self.save(rows)
        return row

    def open(self) -> list[dict[str, Any]]:
        """What still lies ahead: first by time, then the things to do without one."""
        return sorted((r for r in self.rows() if r["state"] in ("waiting", "rings")), key=lambda r: (r["at"] is None, r["at"] or r["made"]))

    def end(self, which: str, how: str) -> dict[str, Any] | None:
        """Done, or taken away. What repeats goes on when it was only done for this time."""
        row = next((r for r in self.rows() if r["id"] == which), None)
        if row is None:
            return None
        self.told.discard(which)
        if how == "done" and row["repeat"]:
            at = following(datetime.fromtimestamp(row["at"]), row["repeat"], datetime.now())
            return self.change(which, state="waiting", at=at.timestamp(), last=time.time())
        return self.change(which, state=how, ended=time.time())

    def later(self, which: str, minutes: float) -> dict[str, Any] | None:
        self.told.discard(which)
        row = next((r for r in self.rows() if r["id"] == which), None)
        if row and row["repeat"]:  # the series stays as it is, and only this time comes again
            self.end(which, "done")
            return self.add(row["kind"], row["text"], datetime.now() + timedelta(minutes=minutes), "", row["said"], row["context"])
        return self.change(which, **{"state": "waiting", "at": time.time() + minutes * 60, "from": time.time()})

    def edit(self, which: str, text: str | None = None, when_: str | None = None, group: str = "") -> dict[str, Any] | None:
        """Another name, another time (in his words; “none” takes the time away), another place. ToolError when the time is not understood."""
        row = next((r for r in self.rows() if r["id"] == which), None)
        if row is None:
            return None
        new: dict[str, Any] = {}
        if text is not None and text.strip():
            new["text"] = " ".join(text.split())[:300]
        if when_ is not None and when_.strip():
            if re.fullmatch(_nfc(r"(?i)no(?:ne)?(?: time)?|সময় (?:নেই|ছাড়া)|ছাড়া"), when_.strip()):
                new["at"] = None
            else:
                found = when(when_, alarm=row["kind"] == "alarm")
                if not found.at or found.at <= datetime.now():
                    raise ToolError(f"“{when_}” is no time that lies ahead")
                new |= {"at": found.at.timestamp(), "from": time.time(), "state": "waiting"} | ({"repeat": found.repeat} if found.repeat else {})
        if group.strip():
            new["group"] = groups.put(row | new, group)
        return self.change(which, **new) if new else row

    def more(self, which: str, minutes: float) -> dict[str, Any] | None:
        """Longer than he first said: what has gone by stays gone."""
        row = next((r for r in self.rows() if r["id"] == which), None)
        return self.change(which, at=max(row["at"], time.time()) + minutes * 60, state="waiting") if row and row["at"] else row

    def beat(self) -> list[dict[str, Any]]:
        """Called again and again: what is due begins to ring. Gives those that began now."""
        now, rows, new = time.time(), self.rows(), []
        for r in rows:
            if r["state"] == "waiting" and r["at"] and r["at"] <= now:
                r["state"], r["late"] = "rings", now - r["at"] > 120
                new.append(r)
        if new:
            self.save(rows)
        return new

    async def keep(self) -> None:
        """While Jinn runs. The page rings; when no page answers for some seconds, or it is only a small bar, the desktop tells it."""
        while True:
            await asyncio.sleep(1)
            try:
                self.beat()
                for r in self.rows():
                    if r["state"] == "rings" and r["id"] not in self.told and time.time() - r["at"] > 6:
                        self.told.add(r["id"])
                        door.knock({"what": "front"})  # a hidden window hardly counts the seconds any more
                        machine.note({"alarm": "Alarm", "timer": "Timer", "reminder": "Reminder", "task": "To do"}[r["kind"]], r["text"] or "Now")
            except (OSError, ValueError, KeyError) as exc:
                print(f"Jinn's agenda: {type(exc).__name__}: {exc}", flush=True)
                await asyncio.sleep(20)


AGENDA = Agenda()
SAID: dict[str, tuple[str, str]] = {"": ("", "")}  # the exact sentences for the last deed, in Bangla and in English


def _tell(bn: str, en: str, title: str, show: dict | None = None, items: list[str] | None = None) -> Result:
    SAID[""] = (_nfc(bn), en)
    return Result(f"{en} (Say it to him with exactly this day and hour.)", title=title, items=items or [], show=show or {})


def shown(row: dict[str, Any]) -> dict[str, Any]:
    return {k: row.get(k) for k in ("id", "kind", "text", "at", "repeat", "said", "context", "state", "late", "made", "from", "part", "span", "run", "day")} | {"group": groups.of(row)}


# ── What he says ──────────────────────────────────────────────────────────

_ALARM = r"alarms?|অ্যালার্ম\S*|এলার্ম\S*|অ্যালাম\S*|wake me(?: up)?|(?:আমাকে )?(?:ডেকে|জাগিয়ে|তুলে|ঘুম থেকে (?:তুলে|ডেকে)) (?:দিও|দিবা|দিয়ো|দাও|দেবে)|(?:amake )?(?:deke|jagiye|tule) (?:dio|diba|dao)"
_ALARM += r"|(?:আমার |আমাকে )?ঘুম (?:ভাঙ|ভাঙ্গ|থেকে (?:তুল|ডেক|ডাক|জাগ|উঠা|উঠি))\S*(?: দি\S*| দাও)?|(?:amake |amar )?ghum (?:bhang|vang|theke (?:tul|dek|dak|utha))\w*(?: di\w*| dao)?"
_TIMER = r"timers?|টাইমার\S*"
_REMIND = r"remind(?:er)?s?(?: me)?|(?:আমাকে |আমারে )?মনে করি?য়ে? ?(?:দিও|দিবা|দিয়ো|দাও|দেবে|দিবে)|মনে করিয়ে দ\S*|রিমাইন্ডার\S*|(?:amake |amare )?mone (?:koriye|korie|kore) (?:dio|diba|dao|deo|dis)"
_REMIND += r"|do(?: not|n['’]?t) let me forget(?: (?:to|that|about))?"
# These mean a reminder only together with a time (and the last ones with something that has to be done).
_SOFT = r"(?:tell) me(?= (?:to|that|when|about|at|in|on|again)\b)|(?:ping|alert|notify|warn|buzz|nudge|call) me\b|(?:আমাকে |আমারে )?(?:একটু |একটা )?ডাক (?:দিও|দিবা|দিয়ো|দিস|দাও|দেবে)|(?:amake |amare )?(?:ektu |ekta )?dak (?:dio|diba|dis|dao)|(?:আমাকে )?(?:জানিয়ে|বলে|জানাইয়া) (?:দিও|দিবা|দিয়ো|দিস)|(?:amake )?(?:janiye|bole) (?:dio|diba|dis)"
_KEEP = r"(?:remember|keep in mind)(?: that)?|মনে রাখ\S*|মনে রেখ\S*|mone (?:rakh|rekh)\w*"
_DUTY = r"(?:have|has|need|got|gotta|must|should)\b|(?:তে|নো) হবে|দরকার|\w+te hobe|\bdorkar"
_TASK = r"(?:take (?:a )?note|note(?: down)?|write down)(?: that)? (?:i|we)(?: must| have to| need to| should|['’]ve got to| got to)|(?:আমার )?(?:একটা |এই )?(?:কাজ|টাস্ক)(?:টা)? (?:লিখে|নোট করে|টুকে) (?:রাখ|রেখ|নাও|নে)\S*|(?:amar )?(?:ekta |ei )?(?:kaj|task)(?:ta)? (?:likhe|note kore) (?:rakh|rekh|nao)\w*|(?:add|put|write|save|note)\b.{1,160}?\b(?:to|on|in) (?:my |the )?(?:to-?do(?: list)?|tasks?(?: list)?|list of (?:tasks|things to do)|task list|(?<=my )list)|(?:(?:add |create |make )?(?:a )?new |add (?:a )?|create (?:a )?)(?:task|to-?do)(?! list)\b|(?:কাজের|টু-?ডু|টাস্কের?) (?:তালিকা|লিস্ট)(?:য়|ে|তে)? .+?(?:যোগ|রাখ|লেখ|লিখ|বসা)\S*(?: করো| দাও)?|(?:নতুন )?টাস্ক (?:যোগ|রাখ|লেখ|লিখ|নাও)\S*(?: করো)?|\btask (?:add|jog) koro"
_TASK += r"|(?:আমার )?(?:কাজের |টু-?ডু |টাস্কের? )?(?:তালিকা|লিস্ট)(?:য়|ে|তে) (?:লেখো|লিখো|লিখে রাখো|রাখো|যোগ করো)(?= \S|[,:])|(?:এটাও?|সেটাও?|এইটাও?) (?:আমার )?(?:কাজের |টু-?ডু )?(?:তালিকা|লিস্ট)(?:য়|ে|তে) (?:লেখ|লিখ|রাখ|যোগ)\S*(?: রাখো| করো| দাও)?"
_LIST = r"(?:(?:আমার )?(?:কাজের |টু-?ডু )?(?:তালিকা|লিস্ট)(?:য়|ে|তে|টায়)? (?:এখন )?(?:কী কী|কি কি|কী|কি) (?:কাজ )?আছে|(?:what|which)(?:'s| is| things are)? on my list|(?:what(?:'s| is| are)?|show|tell|read|list|open)(?: me)?(?: is| are)? (?:on )?(?:all )?(?:my |the )?(?:alarms?|reminders?|timers?|to-?dos?(?: list)?|tasks?(?: list)?|agenda|things to do)(?: today| now)?|what do (?:i|we) have (?:to do |planned |on )?(?:for )?(?:today|tomorrow|tonight|this week|on \w+day)?|what do i have to do(?: today| tomorrow| on \w+day)?|what(?:'s| is) (?:on )?(?:for )?(?:my (?:plan|day|schedule) )?(?:for )?(?:today|tomorrow)|(?:আজ(?:কে|কের)?|কাল(?:কে|কের)?|আগামীকাল(?:ের)?)(?: জন্য)? (?:আমার )?(?:কী কী|কি কি|কী|কি) (?:কাজ |প্ল্যান |রিমাইন্ডার )?(?:আছে|করতে হবে|করা লাগবে)|(?:aj|ajke|kal|kalke) (?:amar )?(?:ki ki|ki) (?:kaj )?(?:ache|korte hobe)|(?:do i have|any|which) (?:any )?(?:alarms?|reminders?|tasks?)(?: do i have| set| today)?|(?:আমার )?(?:আজকের? )?(?:কী কী |কি কি |কী |কি |সব )?(?:অ্যালার্ম|এলার্ম|রিমাইন্ডার|টাস্ক|কাজের (?:তালিকা|লিস্ট)|টু-?ডু(?: লিস্ট)?)\S*(?: গুলো)? ?(?:কী কী |কি কি |কী |কি )?(?:আছে|দেখাও|বলো|দাও|খোলো)|আজ(?:কে)? (?:আমার )?(?:কী কী|কি কি|কী|কি) (?:কাজ|করতে হবে)\S*(?: আছে)?|amar (?:ki ki )?(?:kaj|task|alarm|reminder) (?:ache|dekhao))"
# “টাইমার কতক্ষণ বাকি” set a new timer, and “আমার কাজগুলো দেখাও” went to a brain (31 Dec 2026).
_THINGS = r"(?:কাজ|টাস্ক|টাইমার|অ্যালার্ম|এলার্ম|রিমাইন্ডার|timer|alarm|reminder|task|kaj)"
_LEFT = re.compile(_nfc(
    rf"(?:জিন |আচ্ছা |তো )*(?:আমার |amar )?(?:সব )?{_THINGS}(?:টা|টার|টায়|এর|ের|র|গুলো|গুলা|গুলি|গুলোর|gulo|ta|tar|s)? (?:আর |ar )?(?:(?:কতক্ষণ|কত সময়|কত মিনিট|কত|koto|kotokkhon|kotokhon)(?: সময়| মিনিট)? (?:বাকি|আছে|baki|ache)(?: আছে)?|(?:দেখাও|দেখি|বলো|শোনাও|কী কী|কি কি|dekhao|bolo|ki ki)(?: আছে| ache)?)"
    r"|(?:আমার |আজকে? |আজকের |কালকে? )*(?:আর )?(?:কী কী|কি কি|কোন কোন|কী|কি) (?:কাজ|টাস্ক|রিমাইন্ডার|অ্যালার্ম) (?:বাকি |করা বাকি )?(?:আছে|আছে আজকে?|বাকি|ache)(?: আজকে?| আমার)?"
    r"|how (?:long|much time|many minutes)(?: is| are| do i have)?(?: left| to go| remaining)?(?: (?:is )?(?:left )?(?:on|in|for|of|before|until|till) (?:my |the |this )?(?:active |last |next )?(?:timer|alarm|task|reminder)s?)(?: left)?|how (?:long|much time|many minutes)(?: is| are| do i have)?(?: left| to go| remaining)"
    # “check remaining time for the reminder” wanted to set a new one, twice (31 Dec 2026)
    r"|(?:(?:check|what(?:'s| is)|show|tell|see|say)(?: me)? )?(?:the )?(?:remaining|left|rest of the) time (?:for|of|on|in|left (?:for|of|on)) (?:my |the |this )?(?:active |last |next |current )?(?:timer|alarm|task|reminder)s?|when (?:does|will|is) (?:my |the )?(?:next )?(?:timer|alarm|reminder)(?: ring| go off| come| due)?"
    rf"|(?:(?:আর |ar )?(?:কতক্ষণ|কত সময়|কত মিনিট|koto ?(?:kh?[ou]n|somoy|minute?)) (?:বাকি|আছে|baki|baaki|ache)(?: আছে| ache)? )(?:amar |আমার )?{_THINGS}(?:টা|টার|এর|ের|র| er|er|ta|tar)?|{_THINGS}(?:টা|টার|এর|ের|র| er|er|ta|tar)? (?:আর |ar )?koto ?(?:kh?[ou]n|somoy|minute?) (?:baki|baaki|ache)(?: ache)?"
), re.I)  # fmt: skip
_AWAY = r"(?:stop|থামা|thama|cancel|remove|delete|clear|turn off|switch off|drop|take away|forget|লাগবে না|দরকার (?:নেই|নাই)|lagbe na|dorkar (?:nai|nei)|no longer need|do(?: not|n['’]?t) need|not needed|বাতিল|মুছ|সরাও|সরিয়ে|বাদ|বন্ধ|ক্যানসেল|batil|muche|shorao|sorao|bondho|cancel)"
_DONE = r"(?:done|finished|completed?|did|হয়ে গেছে|শেষ|করেছি|করে ফেলেছি|hoye geche|shesh|korechi)"
_KINDS = {"alarm": _ALARM, "timer": _TIMER, "reminder": _REMIND, "task": _TASK}
_FILL = re.compile(
    _nfc(
        r"(?i)^(?:(?:please|jinn|hey|bhai|bro|ভাই|ok(?:ay)?|can you|could you|will you|and|set|put|make|create|start|give me|add|new|a|an|the|to|that|for|of|about|my|me|i need|i want|জিন|আচ্ছা|একটা|একটু|আমাকে|আমারে|আমার|যে|je|করে|দাও|সেট|করো|দিও|ekta|amake|amar)(?=\s|$|[,:])[\s,:]*)+"
        r"|(?:[\s,:]+(?:please|set|করো|কর|করে|দাও|দিও|দিবা|সেট|জন্য|জন্যে|এর|টা|টায়|এ|তে|যোগ|is|koro|dao|dio|set koro|jonno|er|e|at|on|in|to|for))+$|^[\s,:.\-“”\"']+|[\s,:.।!?\-“”\"']+$"
    )
)
_THIS = re.compile(_nfc(r"(?i)\b(?:this|that|it|these|those)\b|(?:^| )(?:এটা|ওটা|এইটা|ওইটা|সেটা|এগুলো|ওগুলো|এই কাজ|ওই কাজ)\S*|\b(?:eta|ota|oita|eita|sheta)\b"))


_ON_LIST = re.compile(
    _nfc(
        r"(?i)(?:add|put|write|save|note)\b (?P<a>.{1,160}?) \b(?:to|on|in) (?:my |the )?(?:to-?do(?: list)?|tasks?(?: list)?|list of (?:tasks|things to do)|task list|(?<=my )list)"
        r"|(?:কাজের|টু-?ডু|টাস্কের?) (?:তালিকা|লিস্ট)(?:য়|ে|তে)? (?P<b>.+?) (?:যোগ|রাখ|লেখ|লিখ|বসা)\S*(?: করো| দাও)?$"
    )
)


# “Write on my list: X” and “X, that too on my list”, as it is said in Bangla.
_ON_LIST_FIRST = re.compile(_nfc(r"(?:আমার )?(?:কাজের |টু-?ডু |টাস্কের? )?(?:তালিকা|লিস্ট)(?:য়|ে|তে) (?:লেখো|লিখো|লিখে রাখো|রাখো|যোগ করো)[\s,:]+(?P<a>.+)$"))
_IT_TOO = re.compile(_nfc(r"^(?:(?:তারপর|আর|এরপর) )?(?P<a>.+?)[\s,।]+(?:এটাও?|সেটাও?|এইটাও?) (?:আমার )?(?:কাজের |টু-?ডু )?(?:তালিকা|লিস্ট)(?:য়|ে|তে) (?:লেখ|লিখ|রাখ|যোগ)"))


def _bare(text: str, *looks: str) -> str:
    """What is to be done, without the words for setting it."""
    if looks and (m := _ON_LIST_FIRST.search(text) or _IT_TOO.search(text)):
        text = m["a"]
    elif looks and (m := _ON_LIST.search(text)):
        return re.sub(r"(?i)^(?:the|a|an) ", "", (m["a"] or m["b"]).strip(" ,.:“”\"'"))
    for look in looks:
        text = re.sub(rf"(?i){_nfc(look)}", " ", text)
    text = re.sub(_nfc(r"(?i)(?:^|\s)(?:from now(?: on)?|এখন থেকে|ekhon theke)(?=\s*[.,!]?\s*$)|^\s*(?:from now)\b"), " ", text)  # “in 5 minutes: from now”
    before = None
    while before != text:
        before, text = text, _FILL.sub(" ", " ".join(text.split())).strip()
    return text


# “Remind me to turn off the stove” takes nothing away, though “turn off” stands in it.
_ORDERS = rf"remind me|let me forget|wake me|মনে করি?য়ে ?(?:দিও|দিবা|দিয়ো|দাও|দেবে|দিবে)|mone (?:koriye|korie|kore) d|{_SOFT}"


_SHOWS = r"(?:please |jinn |can you |could you )*(?:list|show|read(?: out)?|tell|check|see|give)(?: me| up)?(?: all| both)?(?: (?:my|the|of|open|current|set|upcoming|pending))* (?:alarms?|reminders?|timers?|tasks?|to-?dos?|agenda)\b(?!.*\b(?:add|put|new|app|page|to me at|remind me)\b)"

# “Five alarms from 9 pm, every 5 minutes”: several of one kind, with the same step between them.
_KINDWORD = r"(?:alarms?|reminders?|timers?|অ্যালার্ম\S*|এলার্ম\S*|রিমাইন্ডার\S*)"
_SERIES = [
    rf"(?P<n>{_N})(?:টা|টি|ta|ti)? (?:\w+ )?{_KINDWORD}.*?(?:spaced|every|each|apart|gap(?: of)?|interval(?: of)?|with) (?:by |of |out by |out )*(?P<m>{_N})[ -]?(?P<u>{_UNIT})(?: (?:apart|gap|interval|each|between(?: them)?))?",
    rf"(?P<n>{_N})(?:টা|টি|ta|ti)? (?:\w+ )?{_KINDWORD}.*?(?P<m>{_N}) ?(?P<u>{_UNIT})(?: (?:apart|gap|interval|between them)|\S* (?:পর ?পর|অন্তর|ব্যবধানে|por ?por))",
    rf"(?:every|each) (?P<m>{_N}) ?(?P<u>{_UNIT})\S*,? (?:set |for |make |give me )*(?P<n>{_N}) {_KINDWORD}",
    rf"(?P<m>{_N}) ?(?P<u>{_UNIT})\S* (?:পর ?পর|অন্তর|ব্যবধানে|por ?por|apart).*?(?P<n>{_N})(?:টা|টি| ta|ta|ti)? {_KINDWORD}",
]


def series(text: str) -> tuple[int, float, str] | None:
    """How many, the seconds between them, and what is left of the sentence."""
    said = _nfc(text).translate(_DIGITS)
    for rule in _SERIES:
        if (m := re.search(_nfc(rf"(?i)(?<![\w:.]){rule}"), said)) and 1 < (n := int(_number(m["n"].lower()) or 0)) <= 20 and (step := _number(m["m"].lower()) * _SECONDS[_unit(m["u"].lower())]):
            a, b = m.span("m")[0], m.span("u")[1]
            rest = said[:a] + " " + said[b:]
            n0, n1 = m.span("n")
            rest = rest[:n0] + " " + rest[n1:] if n0 < a else rest[: n0 - (b - a) + 1] + " " + rest[n1 - (b - a) + 1 :]
            return n, step, " ".join(re.sub(_nfc(r"(?i)\b(?:spaced|apart|gap|interval|intervals|between them|every|each|out by)\b|পর ?পর|অন্তর|ব্যবধানে|\bpor ?por\b|(?<= )টা(?= )|(?<!ঘুম )(?<!\S)থেকে(?: শুরু(?: করে)?)?(?!\S)|\b(?:from|starting(?: at| from)?)\b(?= \d)"), " ", rest).split())
    return None


def several(text: str) -> list[str]:
    """“Add these to my list: milk, eggs and bread”: three things, not one."""
    if m := re.search(r":\s*(.+)$", text, re.S):
        body = m[1]
    elif re.search(r"(?:^|\s)1[.)] .+\s2[.)] ", text):
        body = text[re.search(r"(?:^|\s)1[.)] ", text).start() :]
    else:
        return []
    parts = [p for p in re.split(r"(?:^|\s)\d{1,2}[.)] ", body) if p.strip()] if re.search(r"(?:^|\s)2[.)] ", body) else re.split(_nfc(r"\s*[,;\n]\s*(?:and |আর |এবং )?|(?<=\w) and (?=[^,]+$)| (?:আর|এবং) (?=[^,]+$)"), body) if re.search(r"[,;\n]", body) else []
    parts = [p.strip(" .,;:।-“”\"'") for p in parts]
    return [p for p in parts if p] if 1 < len(parts) <= 20 and all(len(p) < 90 for p in parts) else []


_THING = r"(?:alarm|timer|reminder|task|to-?do|lantern|lamp|অ্যালার্ম|এলার্ম|টাইমার|রিমাইন্ডার|টাস্ক|কাজ|বাতি|লণ্ঠন|লন্ঠন)"
_BEGIN = re.compile(_nfc(r"(?:ok(?:ay)? |আচ্ছা |ঠিক আছে )?(?:start(?: it| now| the work)?|begin(?: it)?|let(?:'s| us) (?:go|start|begin)|শুরু(?: করো| করি| করলাম| করছি)?|shuru(?: koro| kori)?)"))
_BEGIN_ONE = re.compile(_nfc(r"(?:start|begin) (?:the |my |on )?(?P<a>.{2,80}?)(?: task| work)?(?: now)?|(?:এখন )?(?P<b>.{2,80}?)(?:টা|র|ের|এর)?(?: কাজ| টাস্ক)?(?:টা)? (?:এখন )?শুরু (?:করো|করি|করছি|করলাম)"))
_TO_FRONT = re.compile(_nfc(r"^(?:please |jinn |জিন )?(?:(?:bring|get|put|show|move)(?: me)? (?:the |my |that )?(?P<a>.{2,70}?) (?:to|in|into)(?: the)? front|(?P<b>.{2,70}?)(?:টাকে|টারে|টা|কে|গুলো)? (?:সামনে|shamne|samne) (?:আনো|আন|নিয়ে আসো|নিয়ে আয়|আসো|দেখাও|দাও|ano|niye asho|dekhao))$"))
_TO_BACK = re.compile(_nfc(rf"^(?:please |jinn |জিন )?(?:(?:put|send|move)(?: the| my| that)? .{{0,60}}?{_THING}s?(?: away| back)+|.{{0,60}}?{_THING}\S* (?:পেছনে|পিছনে|জায়গায়|pechone|pichone) (?:নাও|পাঠাও|রাখো|দাও|সরাও|nao|pathao|rakho))$"))
_ASIDE = re.compile(_nfc(r"^(?:please |jinn |জিন )?(?:(?:move|put|take|bring)(?: the| my)? (?P<a>.{2,60}?) (?:to |on |in )?(?:the )?(?P<c>left|right|middle|centre|center)(?: side)?|(?P<b>.{2,60}?)(?:টাকে|টা|কে)? (?P<d>বামে|বাঁয়ে|বাম পাশে|বাম দিকে|ডানে|ডান পাশে|ডান দিকে|মাঝে|মাঝখানে|bame|dane|majhe) (?:নাও|নিয়ে যাও|রাখো|সরাও|আনো|দাও|nao|rakho|ano|shorao))$"))
_HOW_LONG = re.compile(_nfc(r"^(?:how (?:much time|long|many minutes)(?: is| are)?(?: there)?(?: left| remaining| to go)?(?: on| for| in| until| till)?(?: the| my)? ?(?P<a>.{0,60}?)(?: left| remaining| to go)?|(?P<b>.{0,60}?)(?:টার|টায়|র|ের|এর)? (?:আর )?(?:কত(?:ক্ষণ|টুকু)?(?: সময়| মিনিট)?|কতখন|koto(?:khon| somoy| minute)?) (?:বাকি|আছে|লাগবে|baki|ache)(?: আছে| ache)?)$"))
_SO_FAR = re.compile(_nfc(r"^(?P<a>.{2,90}?)(?:টা|টার|র|ের| is| কাজ)? (?:(?P<n>\d{1,3}) ?(?:%|percent|per cent|শতাংশ|ভাগ|পারসেন্ট|পার্সেন্ট)|(?P<h>half|অর্ধেক|আধা|ordhek))(?: of it)?(?: is)?(?: ?(?:done|complete|completed|finished|ready|through|হয়েছে|হয়ে গেছে|হইছে|শেষ|করেছি|কমপ্লিট|hoyeche|hoise|shesh))+$"))


_PUT = re.compile(_nfc(r"^(?:please |jinn |জিন )?(?:(?:put|move|file|sort) (?P<a>.{2,80}?) (?:in|into|to|under)(?: the| my)? (?P<b>[\w ]{2,26}?)(?P<c> group| place| list| class| raft)?)$"))
_PUT_BN = re.compile(_nfc(r"(?:র|ের|এর)? ?(?:ভাগে|দলে|গ্রুপে|ক্লাসে|জায়গায়|ভেলায়|তালিকায়)$|(?:ে|তে|য়|-এ)$"))
_NEW_TIME = re.compile(_nfc(r"^(?:please |jinn |জিন )?(?:(?:move|change|shift|push|reschedule) (?P<a>.{2,80}?) to (?P<b>.{2,50})|(?P<c>.{2,80}?)(?:টার|টাকে|টা|র|ের|কে)?(?: সময়)? (?P<d>(?:আজ|কাল|পরশু|সকাল|দুপুর|বিকাল|বিকেল|সন্ধ্যা|রাত|\d).{0,40}?)(?:তে|য়|এ)? (?:করো|সরাও|নাও|রাখো|বদলাও|করে দাও))$"))
_NEW_NAME = re.compile(_nfc(r"^(?:please |jinn |জিন )?(?:rename (?P<a>.{2,80}?) to (?P<b>.{2,90})|(?P<c>.{2,80}?)(?:টার|র|ের|এর) নাম (?P<d>.{2,90}?) (?:করো|রাখো|দাও|করে দাও))$"))
_OF_GROUP = re.compile(_nfc(r"^(?:please |jinn |জিন )?(?:(?:show|open|list)(?: me)?(?: my| the)? (?P<a>[\w ]{2,26}?) (?:tasks?|things|to-?dos?|plans?|list|raft)|(?:আমার )?(?P<b>[\w\u0980-\u09ff]{2,24}?)(?:র|ের|এর)? (?:কাজ|টাস্ক|জিনিস|তালিকা|ভেলা)(?:গুলো|গুলা|টা)? (?:দেখাও|দেখি|খোলো|আনো))$"))


def _said_one(said: str) -> dict[str, Any] | None:
    """The one that he names; “this” is the one that stands in front now."""
    if re.fullmatch(_nfc(r"(?i)(?:this|that|it|this one|এটা|ওটা|এইটা|সেটা|এটাকে|এই)(?: (?:task|reminder|কাজ|টাস্ক))?"), said.strip()):
        return next((r for r in AGENDA.open() if r["id"] == AGENDA.front), None)
    hit = _which(said, soft=False)
    return hit[0] if len(hit) == 1 else None


def _changes(low: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    if (m := _OF_GROUP.match(low)) and (g := groups.named(m["a"] or m["b"])):
        return "agenda", {"do": "open", "about": g}, ("", "")
    if re.fullmatch(_nfc(r"(?:জিন )?(?:আমার )?(?:সব )?(?:কাজ|টাস্ক|প্ল্যান|পরিকল্পনা)(?:গুলো|গুলা|গুলি|টা)? (?:দেখাও|দেখি|খোলো|আনো|দেখা)|(?:show|open)(?: me)? my plans?"), low):
        return "agenda", {"do": "open"}, ("", "")
    if (m := _NEW_NAME.match(low)) and (r := _said_one(m["a"] or m["c"])):
        return "agenda", {"do": "name", "about": r["id"], "when": m["b"] or m["d"]}, ("", "")
    if (m := _NEW_TIME.match(low)) and (r := _said_one(m["a"] or m["c"])) and (at := when(m["b"] or m["d"]).at) and at > datetime.now():
        return "agenda", {"do": "time", "about": r["id"], "when": m["b"] or m["d"]}, ("", "")
    if (m := _PUT.match(low)) and (r := _said_one(m["a"])) and (groups.named(m["b"]) or m["c"]):
        return "agenda", {"do": "sort", "about": r["id"], "when": m["b"].strip()}, ("", "")
    if m := re.match(_nfc(r"^(?:জিন )?(.+) (?:রাখো|রাখ|নাও|সরাও|ফেলো|দাও|rakho)$"), low):  # “… পড়াশোনায় রাখো”, “… ইউটিউব ভাগে রাখো”
        words = m[1].split()
        for n in (1, 2, 3):
            place_, cut = " ".join(words[-n:]), _PUT_BN.search(" ".join(words[-n:]))
            if len(words) > n and cut and (r := _said_one(re.sub(_nfc(r"(?:টাকে|টা|কে)$"), "", " ".join(words[:-n])))):
                name = place_[: cut.start()].strip()
                if name and (groups.named(name) or groups.named(place_) or _nfc("ভাগে দলে গ্রুপে ক্লাসে জায়গায় ভেলায় তালিকায়").find(cut[0].split()[-1]) >= 0 and len(cut[0].split()[-1]) > 3):
                    return "agenda", {"do": "sort", "about": r["id"], "when": name if groups.named(name) or not groups.named(place_) else place_}, ("", "")
    return None


# ── A piece of work with a length: “tomorrow I write the report for an hour” ──
_ENDS = r"(?:[\u0980-\u09ff]*(?:বো|ব|মু|তে হবে|তে চাই)|korbo|porbo|likhbo|banabo|dekhbo|jabo|korte hobe|korte chai)"
_LONG_BN = re.compile(_nfc(rf"{_B}{_N} ?{_UNIT}(?:র|ের)?(?: (?:ধরে|ধইরা|যাবত|মতো|মত|dhore|moto))?(?! ?(?:পরে?|বাদে?|আগে|এর মধ্যে|মধ্যে|pore?|por|bade?|age|later))(?=[ ,.।]|$)"))
_LONG_EN = re.compile(rf"\bfor (?:about |at least )?{_N} ?{_UNIT}\b|\bfor half an hour\b|\bfor an hour\b")
_WORKS = re.compile(_nfc(rf"(?i)\b(?:i(?:'ll| will| want to| have to| need to| must|'m going to| am going to| plan to| should)|my task|add a task|new task|task\b)|টাস্ক|কাজ|(?<!\w){_ENDS}(?:\s*[.।!]?\s*$)"))
_HALF = _nfc(r"আধা? ?ঘ(?:ণ্টা|ন্টা)|আধঘণ্টা|adha ghonta|half an hour")


def long(text: str) -> tuple[float, str] | None:
    """How long he wants to work on something, and the sentence without that: (3600, “tomorrow I write the report”)."""
    low = _nfc(text).translate(_DIGITS)
    if "?" in low or not _WORKS.search(low) or re.search(_nfc(rf"(?i)(?<![\w\u0980-\u09ff])(?:{_ALARM}|{_TIMER}|{_REMIND})|^(?:play|open|show|search|find|wait|sleep|mute)\b|^(?:what|how|when|why|who|can|could|do)\b|গান|চালাও|বাজাও"), low):
        return None
    if m := re.search(rf"(?i)(?:for )?(?:{_HALF})(?: {_nfc('ধরে')})?", low):
        return 1800.0, " ".join((low[: m.start()] + " " + low[m.end() :]).split())
    if m := _LONG_EN.search(low.lower()) or _LONG_BN.search(low.lower()):
        n = [g for g in m.groups() if g]
        seconds = 3600.0 if len(n) < 2 else _number(n[0]) * _SECONDS[_unit(n[1])]
        if 60 <= seconds <= 12 * 3600:
            return seconds, " ".join((low[: m.start()] + " " + low[m.end() :]).split())
    return None


def _piece(text: str) -> str:
    """The work itself: without “I will”, “my task for tomorrow”, “from”."""
    text = _bare(text)
    text = re.sub(_nfc(r"(?i)^(?:(?:add|new|my|a|the)? ?task(?: is)?(?: to)?[ :,]*|i(?:'ll| will| want to| have to| need to| must|'m going to| am going to| plan to| should) |to |from |আমার |আমি |টাস্ক |কাজ হলো |থেকে |ধরে |হলো |amar |ami )+"), "", text.strip(" ,.:।"))
    return re.sub(_nfc(r"(?i)[ ,]+(?:from|at|on|for|থেকে|আমি)$"), "", text).strip(" ,.:।")


def _begun(row: dict[str, Any]) -> dict[str, Any] | None:
    now = time.time()
    return AGENDA.change(row["id"], **{"run": True, "from": now, "at": now + row["span"], "state": "waiting", "late": False})


def _day_words(day: str) -> str:
    """2027-01-01 as a sentence understands it again."""
    d = datetime.fromisoformat(day)
    return "tomorrow" if d.date() == (datetime.now() + timedelta(days=1)).date() else d.strftime("%d %B")


def _of_one(low: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """One of them: to the front, back to its place, how much is left, and how far a thing is done."""
    if not (rows := AGENDA.open()):
        return None
    if one := _changes(low):
        return one
    if _TO_BACK.match(low):
        return "agenda", {"do": "back"}, ("", "")
    if (m := _ASIDE.match(low)) and (hit := _which(m["a"] or m["b"], soft=bool(re.search(_THING, m["a"] or m["b"])))):
        side = next(k for k, look in (("left", "left|বাম|বাঁ|bam"), ("right", "right|ডান|dan"), ("middle", "")) if re.search(_nfc(look), m["c"] or m["d"]))
        return "agenda", {"do": "front", "about": min(hit, key=lambda r: r["at"] or 9e12)["id"], "when": side}, ("", "")
    for look, do in ((_TO_FRONT, "front"), (_HOW_LONG, "left")):
        if m := look.match(low):
            about = re.sub(_nfc(r"^(?:আমার|amar|my|the)(?= ) ?"), "", (m["a"] or m["b"] or "").strip())
            if do == "left" and not about:
                about = "timer"
            if do == "left" and (thing := re.search(_nfc(_THING), low)) and not _which(about, soft=False):
                about = thing[0]  # “টাইমার” is a timer, not a “টাইমা”
            hit = _which(about, soft=bool(re.search(_THING, about)))
            if do == "left":  # the one that is still to come, not the one that has just rung
                hit.sort(key=lambda r: (not r["at"] or r["at"] <= time.time(), r["at"] or 0))
            if hit and not (do == "left" and not hit[0]["at"]):
                return "agenda", {"do": do, "about": hit[0]["id"] if len(hit) == 1 or do == "left" else about}, ("", "")
    if (m := _SO_FAR.match(low)) and len(hit := _which(m["a"], soft=False)) == 1 and hit[0]["kind"] == "task" and len(rows):
        return "agenda", {"do": "part", "about": hit[0]["id"], "when": "50" if m["h"] else str(min(100, int(m["n"])))}, ("", "")
    return None


_ONLY_ASKS = re.compile(_nfc(r"^(?:jinn,? )?(?:did|have|has|had|were|was|why did|when did|how did) (?:you|he|she|they|it|we|i)\b|^(?:please )?(?:tell me (?:more )?about|explain|describe|teach me|write (?:a |an |some )?(?:code|program|function|script)|what (?:is|are) (?:an? )?\w+ in) (?!my|the (?:next|last|first))|(?:পাঠিয়েছ|করেছ|দিয়েছ|লিখেছ|বলেছ|রেখেছ)(?:ো|িলে|েন)? ?(?:কি|নাকি)? ?\?|(?:সম্পর্কে|নিয়ে|ব্যাপারে) (?:আমাকে )?(?:বলো|বোঝাও|বুঝাও|জানাও)"))


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """Whatever is about alarms, reminders and tasks needs no model."""
    said = " ".join(_nfc(text).split())
    low = said.casefold().translate(_DIGITS)
    if not said or len(said) > 260:
        return None
    rings = [r for r in AGENDA.open() if r["state"] == "rings"]
    nothing = ("", "")
    if _ONLY_ASKS.search(low):  # “did you send the message to Rahim?” ticked off “send the file” (31 Dec 2026)
        return None
    bare = re.sub(r"[.!?।,]+", " ", low).strip()
    if one := _of_one(bare if "%" not in low else re.sub(r"[.!?।,]+", " ", low).strip()):
        return one
    if rings:
        if m := re.fullmatch(_nfc(rf"(?:snooze|later|again|not now|পরে|আবার|একটু পরে?|pore|abar)?(?: ?(?:in |for )?{_N} ?{_UNIT}(?: ?(?:later|more|পরে?|pore?))?(?: ?(?:again|আবার|abar|মনে করিয়ে দিও|bolo|বলো))?)?"), bare):
            if bare:
                n = _number(m[1]) * _SECONDS[_unit(m[2])] / 60 if m[1] else 5
                return "agenda", {"do": "later", "about": rings[0]["id"], "when": f"in {n:g} minutes"}, nothing
        if re.fullmatch(_nfc(rf"(?:ok(?:ay)?|yes|stop|quiet|got it|thanks?(?: you)?|i(?:'m| am) up|{_DONE}|ঠিক আছে|থামো|থামাও|চুপ|আচ্ছা|বুঝেছি|উঠেছি|উঠছি|thamo|accha|thik ache)(?: (?:it|that|the alarm|now|jinn|জিন|অ্যালার্ম))*"), bare):
            return "agenda", {"do": "done", "about": rings[0]["id"]}, nothing
    if AGENDA.waiting and AGENDA.waiting.get("span") and time.time() - AGENDA.waiting["asked"] < 120:
        w = AGENDA.waiting
        if re.fullmatch(_nfc(r"(?:any ?time|whenever|no(?: time)?|not sure|does ?n.?t matter|যেকোনো সময়?|যে কোনো সময়?|যখন ইচ্ছা|না|জানি না|সময় নেই|jekono somoy|na)"), bare):
            return "agenda", {"do": "work", "about": w["text"], "when": json.dumps({"span": w["span"], "day": w["day"]})}, nothing
        if re.fullmatch(_nfc(r"(?:(?:right )?now|start(?: it)?(?: now)?|yes|এখন(?:ই)?|এখনি|এখনই শুরু(?: করো)?|শুরু(?: করো)?|হ্যাঁ|ekhon|ekhoni|ha)"), bare):
            return "agenda", {"do": "work", "about": w["text"], "when": json.dumps({"span": w["span"], "now": True})}, nothing
        if not long(said) and (found := when(f"{w['said']} {said}")).at and found.sure and len(_bare(found.rest)) < 60 + len(w["text"]):
            return "agenda", {"do": "work", "about": w["text"], "when": json.dumps({"span": w["span"], "at": found.at.timestamp()})}, nothing
    if _BEGIN.fullmatch(bare) and (open_ := [r for r in AGENDA.open() if r.get("span") and not r.get("run")]) and (rings or AGENDA.front):
        one = next((r for r in open_ if r["state"] == "rings" or r["id"] == AGENDA.front), None)
        if one:
            return "agenda", {"do": "begin", "about": one["id"]}, nothing
    if (m := _BEGIN_ONE.fullmatch(bare)) and len(hit := _which(m["a"] or m["b"], soft=False)) == 1 and hit[0]["kind"] == "task" and not hit[0].get("run"):
        return "agenda", {"do": "begin", "about": hit[0]["id"]}, nothing
    if (work := long(said)) and _piece(when(work[1]).rest if when(work[1]).at else work[1]):
        found = when(work[1])
        return "agenda", {"do": "work", "about": _piece(found.rest if found.at else work[1]), "when": json.dumps({"span": work[0]} | ({"at": found.at.timestamp()} if found.at and found.sure else {"day": found.at.date().isoformat()} if found.at else {}) | {"said": said})}, nothing
    if AGENDA.waiting and not AGENDA.waiting.get("span") and time.time() - AGENDA.waiting["asked"] < 120:
        found = when(said, alarm=AGENDA.waiting["kind"] == "alarm")
        if AGENDA.waiting["kind"] == "timer" and not found.at:
            found = when(f"{said.rstrip(' .।!?')} টাইমার")  # only “দশ মিনিট”, as the answer to “how long?”
        length = AGENDA.waiting["kind"] != "timer" or re.search(_nfc(rf"{_N} ?{_UNIT}"), low)  # “আমার মন খারাপ আজকে” is no length of a timer
        if found.at and length and len(_bare(found.rest)) < 9:
            w = AGENDA.waiting
            return "set_reminder", {"kind": w["kind"], "text": w["text"], "when": said if when(said).at else f"{said.rstrip(' .।!?')} টাইমার"}, nothing
    if _LEFT.fullmatch(bare) or re.fullmatch(_nfc(rf"(?:please |jinn )?{_LIST}"), bare) or re.match(_SHOWS, bare) and len(bare) < 110:
        return "agenda", {"do": "list", "about": said}, nothing
    kind = next((k for k, look in _KINDS.items() if re.search(rf"(?i)(?<![\w\u0980-\u09ff])(?:{_nfc(look)})(?![\w])", low)), "")
    if not kind and "?" not in said and (re.search(_nfc(_SOFT), low) or re.search(_nfc(rf"(?<!\w)(?:{_KEEP})"), low) and re.search(_nfc(_DUTY), low)) and when(said).at:
        kind = "reminder"
    if (away := re.search(_nfc(rf"(?<![\w\u0980-\u09ff]){_AWAY}|(?:do(?: not|n['’]?t)|stop) (?:remind|wak)"), low)) and (away.start() < 12 and not re.match("forget", away[0]) or not re.search(_nfc(_ORDERS), low)) and (kind in ("alarm", "timer", "reminder") or re.search(_nfc(r"\btasks?\b|to-?do|টাস্ক|কাজের (?:তালিকা|লিস্ট)"), low)) and AGENDA.open():
        return "agenda", {"do": "remove", "about": said}, nothing
    if re.search(_nfc(rf"^(?:i(?:'ve| have)? )?{_DONE}\b|{_DONE}$|mark .+ (?:as )?done"), bare) and (hit := _which(said, soft=False)) and len(hit) == 1:
        return "agenda", {"do": "done", "about": hit[0]["id"]}, nothing
    if not kind or re.search(_nfc(r"(?i)^(?:how|why|what|when|who|did you|is|are|does|do you)\b|^(?:কীভাবে|কিভাবে|কেন)(?= )|(?:কীভাবে|কিভাবে) |^(?:can|do) you (?!remind|set|wake|add|start|put)|\b(?:alarm|timer|reminder|task|to-?do(?: list)?) (?:app|application|program|website|web ?page|page|clock|letter|e?-?mail|message|script|sound|song|file)s?\b|(?:অ্যালার্ম|টাইমার) (?:অ্যাপ|প্রোগ্রাম)|^(?:play|open|search|find)\b"), low):
        return None
    return "set_reminder", {"kind": kind, "text": "", "when": said}, nothing


def meant(text: str) -> dict[str, str] | None:
    """A model said that it has set something, and called nothing: what he asked for, if there is a time or a duty in it."""
    said = " ".join(_nfc(text).split())
    if "?" in said or not (found := when(said)).at and not re.search(_nfc(_DUTY), said.casefold()):
        return None
    if not _bare(found.rest):
        return None
    return {"kind": "reminder" if found.at else "task", "text": "", "when": said}


def _same(a: str, b: str) -> bool:
    """The same word, also with an ending. “Landing” and “landlord” are not."""
    a, b = sorted((a, b), key=len)
    return a == b or len(a) > 3 and len(b) - len(a) < 4 and b.startswith(a[: max(4, len(a) - 1)])


_SOUNDS = {c: latin for latin, group in {"k": "কখ", "g": "গঘঙ", "c": "চছ", "j": "জঝয", "t": "টঠতথৎ", "d": "ডঢদধ", "n": "ণনং", "p": "প", "f": "ফ", "b": "বভ", "m": "ম", "r": "র", "l": "ল", "s": "শষস", "h": "হ"}.items() for c in group}


def _bones(word: str) -> str:
    if re.search(r"[\u0980-\u09ff]", word):
        return re.sub(r"(.)\1+", r"\1", "".join(_SOUNDS.get(c, "") for c in re.sub("য\u09bc|\u09df", "", _nfc(word))))  # য় is only a glide
    word = word.replace("ph", "f").replace("sh", "s").replace("ch", "c").replace("kh", "k").replace("bh", "b").replace("th", "t").replace("dh", "d").replace("gh", "g").replace("z", "j").replace("v", "b")
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouwqx\W\d]", "", word))


def _which(about: str, soft: bool = True) -> list[dict[str, Any]]:
    """The ones that he means: by id, by their hour, by their words, or by their kind."""
    rows, low = AGENDA.open(), _nfc(about).casefold().translate(_DIGITS)
    if one := [r for r in rows if r["id"] == about.strip()]:
        return one
    if soft and re.search(_nfc(r"(?i)\ball\b|\beverything\b|সব|\bshob\b|\bsob\b"), low):
        kind = next((k for k, look in (("alarm", r"alarm|অ্যালার্ম|এলার্ম"), ("timer", r"timer|টাইমার"), ("reminder", r"remind|রিমাইন্ড|মনে করি"), ("task", r"task|to-?do|টাস্ক|কাজ")) if re.search(_nfc(look), low)), "")
        return [r for r in rows if not kind or r["kind"] == kind]
    words = lambda t: {w for w in re.findall(r"[\w\u0980-\u09ff]{2,}", _nfc(t).casefold()) if w not in _PLAIN}  # noqa: E731
    want = words(about)
    scored = [(sum(any(_same(w, h) for h in words(f"{r['text']} {r['context']}")) for w in want), r) for r in rows]
    best = max((s for s, _ in scored), default=0)
    if best:
        hit = [r for s, r in scored if s == best]
        return hit if soft else [r for r in hit if best * 2 >= len(words(r["text"]))]  # “I finished …” has to name most of it
    if not soft:
        return []
    # “রাফি” and “rafi” are the same man: compared by their consonants.
    bones = [(sum(any(abs(len(a) - len(b)) < 2 and min(len(a), len(b)) > 1 and (a.startswith(b) or b.startswith(a)) for b in map(_bones, words(r["text"]))) for a in map(_bones, want)), r) for r in rows]
    if best := max((s for s, _ in bones), default=0):
        return [r for s, r in bones if s == best]
    found = when(about)
    if found.at and (near := [r for r in rows if r["at"] and (t := datetime.fromtimestamp(r["at"])).minute == found.at.minute and t.hour % 12 == found.at.hour % 12]):
        return near
    for kind, look in (("alarm", r"alarm|অ্যালার্ম|এলার্ম"), ("timer", r"timer|টাইমার"), ("reminder", r"remind|রিমাইন্ড|মনে করি"), ("task", r"task|to-?do|টাস্ক|কাজ")):
        if re.search(_nfc(look), low):
            return [r for r in rows if r["kind"] == kind]
    return []


_PLAIN = {_nfc(w) for w in "cancel remove delete clear turn off switch the my for at in on to a an alarm alarms reminder reminders remind me timer task tasks todo list please done finished mark as is it that this and of done have did বাতিল মুছে মুছ ফেলো সরাও সরিয়ে দাও বাদ বন্ধ করো কর অ্যালার্ম অ্যালার্মটা এলার্ম রিমাইন্ডার রিমাইন্ডারটা টাইমার টাইমারটা টাস্ক টাস্কটা কাজ কাজটা আমার জন্য হয়ে গেছে শেষ করেছি টা batil koro alarm ta am pm".split()}


async def _context(files: Any) -> str:
    """What “this” means: what he spoke of just before, and the window before him."""
    parts = []
    before = [x for x in str(getattr(files, "said", "") or "").split("\n") if x.strip()]  # the last one is this very sentence
    if len(before) > 1:
        parts.append(f"you spoke of: {before[-2][:140]}")
    try:
        from .follow import _SECRET
        from .windows import DESKTOP

        front = next((w for w in await asyncio.wait_for(DESKTOP.windows(), 2) if w.front and w.app != "jinn"), None)
        if front and front.title and not _SECRET.search(f"{front.program} {front.title}"):
            parts.append(f"open then: {front.title[:110]}")
    except (ToolError, OSError, asyncio.TimeoutError):
        pass
    return "; ".join(parts)


async def set_reminder(files: Files, kind: str = "reminder", text: str = "", when: str = "", **_: Any) -> Result:
    kind = next((k for k in ("alarm", "timer", "task") if k in kind.lower()), "reminder")
    said = " ".join(when.split())
    if kind == "task" and (many := several(when) or several(text)):
        rows = [AGENDA.add(kind, one, None, "", "", "") for one in many]
        return _tell(f"কাজের তালিকায় {len(rows)}টা রাখলাম: {', '.join(many)}।".translate(_BN_DIGITS), f"{len(rows)} things are on your list: {', '.join(many)}.", "On the list", {"agenda": {"did": "set", "item": shown(rows[0])}}, many)
    row_of = series(said) if kind in ("alarm", "reminder") else None
    if row_of:
        said = row_of[2]
    found = _when(said, alarm=kind == "alarm")
    what = " ".join(text.split()) or _bare(found.rest, *(_KINDS.values()), _SOFT, *([] if kind == "task" else [_KEEP]))
    words = f"{text} {when}"
    if kind == "timer" and found.at is None:
        AGENDA.waiting = {"kind": kind, "text": what, "asked": time.time()}
        return _tell("কত মিনিটের টাইমার?", "A timer for how long?", "How long?")
    if kind in ("alarm", "reminder") and found.at is None:
        AGENDA.waiting = {"kind": kind, "text": what, "asked": time.time()}
        return _tell(f"{f'“{what}”: ' if what else ''}কখন?", f"{f'“{what}”: ' if what else ''}when?", "When?")
    if found.at and found.at <= datetime.now():
        raise ToolError(f"{spoken(found.at, False)} is over already. Ask him which time he means")
    if kind == "reminder" and not what:
        what = "মনে করিয়ে দিতে বলেছিলেন" if re.search(r"[\u0980-\u09ff]", said) else "You asked me to remind you"
    if found.event and what:  # what he hears says when the thing itself is
        what += f" ({spoken(found.event, bool(re.search(r'[\u0980-\u09ff]', said)))})"
    if kind == "task" and not what:
        raise ToolError("Which task? Ask him")
    context = await _context(files) if _THIS.search(_nfc(words)) else ""
    if context and re.fullmatch(_nfc(r"(?i)(?:about |of )?(?:this|that|it|এটা|ওটা|এইটা|ওইটা|সেটা|eta|ota|oita|eita)(?:র কথা| কথা|r kotha)?"), what):
        what = re.sub(r"^(?:you spoke of|open then): ", "", context.split("; open then")[0])[:160]  # the thing itself, not the word “this”
    AGENDA.waiting = None
    if row_of and found.at:
        times = [found.at + timedelta(seconds=row_of[1] * i) for i in range(row_of[0])]
        rows = [AGENDA.add(kind, what, at, found.repeat, when, context) for at in times]
        clock = [at.strftime("%I:%M").lstrip("0") for at in times]
        name = ("অ্যালার্ম", "alarms") if kind == "alarm" else ("রিমাইন্ডার", "reminders")
        return _tell(f"{len(rows)}টা {name[0]} সেট করেছি, প্রথমটা {spoken(times[0], True)}, তারপর {', '.join(clock[1:])}।".translate(_BN_DIGITS), f"{len(rows)} {name[1]} are set, the first {spoken(times[0], False)}, then {', '.join(clock[1:])}.", "Set", {"agenda": {"did": "set", "item": shown(rows[0])}}, [spoken(at, False) for at in times])
    row = AGENDA.add(kind, what, found.at, found.repeat, said if len(said) > len(what) else "", context)
    show = {"agenda": {"did": "set", "item": shown(row)}}
    bn_what, en_what = f": {what}" if what else "", f": {what}" if what else ""
    if kind == "timer":
        span_ = found.at.timestamp() - time.time()
        return _tell(f"{_in(span_, True)}ের টাইমার চলছে{bn_what}।", f"The timer runs for {_in(span_, False)}{en_what}.", "Timer set", show, [what or "Timer"])
    if found.at is None:
        return _tell(f"কাজের তালিকায় রাখলাম: {what}।", f"It is on your list: {what}.", "On the list", show, [what])
    bn_at, en_at = spoken(found.at, True), spoken(found.at, False)
    if found.span and found.span < 6 * 3600:  # he said how long, so he hears how long
        bn_at, en_at = f"{_in(found.span, True)} পরে, {bn_at.partition(' ')[2]}", f"in {_in(found.span, False)}, {en_at[en_at.index('at '):]}"
    again_bn, again_en = _repeats(found.repeat, True), _repeats(found.repeat, False)
    if again_bn:
        bn_at, en_at = f"{again_bn}, প্রথমবার {bn_at}", f"{again_en}, the first time {en_at}"
    name = {"alarm": ("অ্যালার্ম সেট করেছি", "The alarm is set"), "reminder": ("মনে করিয়ে দেব", "I will remind you"), "task": ("কাজটা রাখলাম", "It is on your list")}[kind]
    return _tell(f"{name[0]}, {bn_at}{bn_what}।", f"{name[1]}, {en_at}{en_what}.", "Set", show, [f"{en_at}{en_what}"])


_when = when


async def agenda(files: Files, do: str = "list", about: str = "", when: str = "") -> Result:
    do = do.strip().lower()
    if do.startswith(("list", "show")):
        rows = AGENDA.open()
        show = {"agenda": {"did": "list"}}
        if about and (day := _when(about).at) and not re.search(_nfc(r"(?i)\bweek\b|সপ্তাহ"), about):  # “what do I have to do tomorrow?”
            rows = [r for r in rows if (r["at"] is None or r["at"] <= time.time() if day.date() == datetime.now().date() else False) or r["at"] and datetime.fromtimestamp(r["at"]).date() == day.date()]
            if not rows and AGENDA.open():
                bn_day, en_day = ("আজ", "today") if day.date() == datetime.now().date() else (spoken(day, True).split()[0], re.sub(r" at .*", "", spoken(day, False)))
                return _tell(f"{bn_day} কিছু নেই। অন্য দিনের জন্য {len(AGENDA.open())}টা আছে।".translate(_BN_DIGITS), f"Nothing {en_day}. For other days there {'is' if len(AGENDA.open()) == 1 else 'are'} {len(AGENDA.open())}.", "Nothing then", show)
        if about and (on := [r for r in rows if r["state"] == "rings"]):  # it rings, and he asks how long it still takes
            at, what = datetime.fromtimestamp(on[0]["at"]), f": {on[0]['text']}" if on[0]["text"] else ""
            return _tell(f"সময় হয়ে গেছে, এখনই বাজছে, {spoken(at, True)}{what}।".translate(_BN_DIGITS), f"It is over and ringing now, {spoken(at, False)}{what}.", "Ringing", show)
        left = re.search(_nfc(r"(?i)\b(?:left|remaining|how (?:long|much time|many minutes))\b|when (?:does|will|is)|বাকি|কতক্ষণ|\bba?a?ki\b|kh?[ou]n\b"), _nfc(about))
        if left and (first := min((r for r in rows if r["at"] and r["at"] > time.time()), key=lambda r: r["at"], default=None)):  # he asked for the time that is left, and heard only the hour
            n = max(1, round((first["at"] - time.time()) / 60))
            long_bn, long_en = (f"{n // 60} ঘণ্টা " if n >= 60 else "") + (f"{n % 60} মিনিট" if n % 60 or n < 60 else ""), (f"{n // 60} hour{'s' * (n >= 120)} " if n >= 60 else "") + (f"{n % 60} minute{'s' * (n % 60 != 1)}" if n % 60 or n < 60 else "")
            at, what = datetime.fromtimestamp(first["at"]), f": {first['text']}" if first["text"] else ""
            return _tell(f"আর {long_bn.strip()} বাকি, {spoken(at, True)}{what}।".translate(_BN_DIGITS), f"{long_en.strip()} left, {spoken(at, False)}{what}.", "Time left", show)
        if not rows:
            return _tell("এখন কোনো অ্যালার্ম, রিমাইন্ডার বা কাজ নেই।", "There is no alarm, reminder or task now.", "Nothing set", show)
        line = lambda r, bn: (f"{spoken(datetime.fromtimestamp(r['at']), bn)}" if r["at"] else ("কাজ" if bn else "to do")) + (f": {r['text']}" if r["text"] else {"alarm": ": অ্যালার্ম" if bn else ": alarm", "timer": ": টাইমার" if bn else ": timer"}.get(r["kind"], "")) + (f" ({_repeats(r['repeat'], bn)})" if r["repeat"] else "")  # noqa: E731
        more = len(rows) - 5
        return _tell(f"{len(rows)}টা আছে। ".translate(_BN_DIGITS) + "। ".join(line(r, True) for r in rows[:5]) + (f"। আরও {more}টা সামনে আছে।".translate(_BN_DIGITS) if more > 0 else "।"), f"There {'is' if len(rows) == 1 else 'are'} {len(rows)}. " + ". ".join(line(r, False) for r in rows[:5]) + (f". And {more} more, in front of you." if more > 0 else "."), "What lies ahead", show, [line(r, False) for r in rows[:10]])
    if do.startswith("back"):
        AGENDA.front = ""
        return _tell("ঠিক আছে, জায়গায় রেখে দিলাম।", "It is back in its place.", "Back", {"agenda": {"did": "back"}})
    if do.startswith("work"):  # a piece of work with a length
        told = json.loads(when) if when.strip().startswith("{") else {}
        span, name = float(told.get("span") or 0), " ".join(about.split())
        if not span or not name:
            raise ToolError("What is it, and how long does he want to work on it?")
        AGENDA.waiting = None
        if told.get("at") and told["at"] <= time.time():
            raise ToolError("That hour is over already. Ask him which one he means")
        if not told.get("at") and not told.get("now") and told.get("said") is not None:  # he said no hour: he is asked once
            AGENDA.waiting = {"kind": "task", "text": name, "span": span, "day": told.get("day", ""), "said": {"": "", datetime.now().date().isoformat(): "today"}.get(told.get("day", ""), told.get("day", "") and _day_words(told["day"])), "asked": time.time()}
            day = _day_words(told["day"]) if told.get("day") else ""
            return _tell(f"“{name}”, {_in(span, True)}। {'কয়টায় শুরু করবেন?' if day else 'এখনই শুরু করব, নাকি কোনো সময়ে?'} “যেকোনো সময়” বললেও হবে।", f"“{name}”, {_in(span, False)}. {'At what time do you begin?' if day else 'Shall we begin now, or at some hour?'} “Any time” is fine as well.", "When?")
        row = AGENDA.add("task", name, datetime.fromtimestamp(told["at"]) if told.get("at") else None, "", str(told.get("said") or ""))
        row = AGENDA.change(row["id"], span=span, **({"day": told["day"]} if told.get("day") and not told.get("at") else {}))
        if told.get("now"):
            row = _begun(row)
            return _tell(f"শুরু হলো: {name}, {_in(span, True)}।", f"It has begun: {name}, {_in(span, False)}.", "Begun", {"agenda": {"did": "front", "item": shown(row)}}, [name])
        g = next(g for g in groups.names() if g["id"] == groups.of(row))
        bn_when = f"{spoken(datetime.fromtimestamp(row['at']), True)}, " if row["at"] else ""
        en_when = f"{spoken(datetime.fromtimestamp(row['at']), False)}, " if row["at"] else ""
        return _tell(f"“{name}” রাখলাম “{g['bn']}”-এ, {bn_when}{_in(span, True)}। {'সময় হলে ডাকব, তখন ঘড়ি চলবে।' if row['at'] else '“শুরু করো” বললেই ঘড়ি চলবে।'}", f"“{name}” is under “{g['en']}”, {en_when}{_in(span, False)}. {'I call you when it is time, and then the clock runs.' if row['at'] else 'Say “start” and the clock runs.'}", "Work kept", {"agenda": {"did": "set", "item": shown(row)}}, [name])
    if do.startswith("open"):
        one = next((g for g in groups.names() if g["id"] == groups.named(about)), None) if about else None
        rows = [r for r in AGENDA.open() if one is None or groups.of(r) == one["id"]]
        what_bn, what_en = (one["bn"], one["en"]) if one else ("পরিকল্পনা", "Your plans")
        return _tell(f"{what_bn}: {len(rows)}টা।".translate(_BN_DIGITS), f"{what_en}: {len(rows)}.", what_en, {"agenda": {"did": "list", "group": one["id"] if one else ""}}, [r["text"] or r["kind"] for r in rows[:10]])
    rows = _which(about) if about else [r for r in AGENDA.open() if r["state"] == "rings"] or AGENDA.open()
    if do.startswith(("sort", "time", "name")) and len(rows) == 1 and when.strip():
        row = AGENDA.edit(rows[0]["id"], text=when if do.startswith("name") else None, when_=when if do.startswith("time") else None, group=when if do.startswith("sort") else "")
        name, show = row["text"] or row["kind"], {"agenda": {"did": "front", "item": shown(row)}}
        if do.startswith("sort"):
            g = next(g for g in groups.names() if g["id"] == groups.of(row))
            return _tell(f"“{name}” এখন “{g['bn']}”-এ। মনে রাখলাম।", f"“{name}” is under “{g['en']}” now. I keep that in mind.", "Sorted", show, [name])
        if do.startswith("name"):
            return _tell(f"নাম বদলে দিয়েছি: {name}।", f"It is called “{name}” now.", "Renamed", show, [name])
        at = datetime.fromtimestamp(row["at"]) if row["at"] else None
        return _tell(f"{name}: {spoken(at, True) if at else 'সময় ছাড়া'}।", f"{name}: {spoken(at, False) if at else 'no time'}.", "Moved", show, [name])
    if do.startswith(("front", "left", "bring")) and rows:  # one lantern stands in front: the one that comes first
        r = min(rows, key=lambda r: r["at"] or 9e12)
        AGENDA.front = r["id"]
        name = r["text"] or {"alarm": "alarm", "timer": "timer"}.get(r["kind"], r["kind"])
        bn = r["text"] or {"alarm": "অ্যালার্ম", "timer": "টাইমার"}.get(r["kind"], "কাজ")
        show = {"agenda": {"did": "front", "item": shown(r), **({"to": when} if when in ("left", "right", "middle") else {})}}
        if when in ("left", "right", "middle"):
            return _tell("সরিয়ে দিলাম।", "Moved.", "Moved", show, [name])
        if r["kind"] == "task" and (r.get("part") or not r["at"]):
            part = r.get("part") or 0
            return _tell(f"{bn}: {part} শতাংশ হয়েছে।".translate(_BN_DIGITS), f"{name}: {part} percent done.", "In front", show, [name])
        rest = max(0, r["at"] - time.time())
        return _tell(f"{bn}: আর {_in(rest, True)} বাকি।", f"{name}: {_in(rest, False)} left.", "In front", show, [name])
    if not rows:
        names = "; ".join(r["text"] or r["kind"] for r in AGENDA.open()[:8])
        raise ToolError("Nothing of that kind is set." + (f" What there is: {names}" if names else ""))
    every = bool(re.search(_nfc(r"(?i)\ball\b|\beverything\b|সব|\bshob\b|\bsob\b"), about))
    if len(rows) > 1 and not every:
        names = ", ".join(f"{r['text'] or r['kind']}" + (f" ({spoken(datetime.fromtimestamp(r['at']), False)})" if r["at"] else "") for r in rows[:6])
        if do.startswith(("remove", "done", "later", "more")) and len({r["kind"] for r in rows}) == 1 and (ahead := next((r for r in rows if r["id"] == AGENDA.front), None) or next((r for r in sorted(rows, key=lambda r: -r.get("made", 0)) if do.startswith("remove") and r["kind"] == "timer" and time.time() - r.get("made", 0) < 150), None)):
            rows = [ahead]  # the one that he has just had in front of him, or has just set
        words_bn = {"alarm": "অ্যালার্ম", "timer": "টাইমার", "reminder": "রিমাইন্ডার", "task": "কাজ"}
        bn = ", ".join(f"{r['text'] or words_bn.get(r['kind'], 'কাজ')}" + (f" ({spoken(datetime.fromtimestamp(r['at']), True)})" if r["at"] else "") for r in rows[:6])
        if len(rows) > 1:
            return _tell(f"কোনটা? আছে: {bn}।", f"Which one? There are: {names}.", "Which one?", {"agenda": {"did": "list"}})
    if do.startswith(("begin", "start")):
        r = rows[0]
        found = long(f"task for {when}") if when else None
        if not r.get("span") and not found:
            raise ToolError(f"How long does he want to work on “{r['text']}”? Ask him, then call this again with when=“30 minutes”")
        if found:
            r = AGENDA.change(r["id"], span=found[0]) or r
        r = _begun(r)
        return _tell(f"শুরু হলো: {r['text']}, {_in(r['span'], True)}।", f"It has begun: {r['text']}, {_in(r['span'], False)}.", "Begun", {"agenda": {"did": "front", "item": shown(r)}}, [r["text"]])
    if do.startswith("part"):
        part = max(0, min(100, int(re.sub(r"\D", "", when.translate(_DIGITS)) or 0)))
        row = AGENDA.change(rows[0]["id"], part=part)
        if row is None or row["kind"] != "task":
            raise ToolError("Only a thing to do can be partly done")
        return _tell(f"{row['text']}: {part} শতাংশ হয়েছে, লিখে রাখলাম।".translate(_BN_DIGITS), f"{row['text']}: {part} percent done, noted.", "Partly done", {"agenda": {"did": "front", "item": shown(row)}}, [row["text"]])
    if do.startswith(("later", "snooze")):
        found = _when(when or "in 5 minutes")
        minutes = max(1 / 6, (found.at - datetime.now()).total_seconds() / 60) if found.at else 5
        row = AGENDA.later(rows[0]["id"], minutes)
        return _tell(f"ঠিক আছে, {_in(minutes * 60, True)} পরে আবার বলব।", f"All right, again in {_in(minutes * 60, False)}.", "Later", {"agenda": {"did": "set", "item": shown(row)}} if row else {})
    done = do.startswith(("done", "finish", "complete"))
    for r in rows:
        AGENDA.end(r["id"], "done" if done else "removed")
    names = ", ".join(r["text"] or {"alarm": "alarm", "timer": "timer"}.get(r["kind"], r["kind"]) for r in rows[:5])
    bn = ", ".join(r["text"] or {"alarm": "অ্যালার্ম", "timer": "টাইমার"}.get(r["kind"], "") for r in rows[:5])
    show = {"agenda": {"did": "done" if done else "removed", "ids": [r["id"] for r in rows], "item": shown(rows[0])}}
    if done:
        return _tell(f"দারুণ, হয়ে গেছে: {bn}।", f"Well done: {names}.", "Done", show, [names])
    return _tell(f"সরিয়ে দিয়েছি: {bn}।", f"Taken away: {names}.", "Taken away", show, [names])


for tool in (
    Tool("set_reminder", "Set an alarm, a timer, a reminder, or put something on his list of things to do. It reads the time out of words itself", {"kind": "alarm, timer, reminder or task", "text": "what it is about, in his language, without the time (optional for an alarm or timer)", "when": "the time in his own words, for example “tomorrow 7 am”, “in 20 minutes”, “প্রতিদিন রাত ১০টা” (leave out for a task without a time)"}, set_reminder, "Setting it"),
    Tool("agenda", "His alarms, reminders, timers and tasks: list them, mark one as done, take one away, let it ring later, bring one to the front (they float as lanterns on the water, and the light in them shows how much is left), send it back, or note how far a task is done", {"do": "work (something that he does for a certain length; when is JSON like {\"span\": 3600, \"at\": unix time} or {\"span\": 3600, \"now\": true}), begin (its clock runs now), list, open (one group), front, back, done, remove, later, part, sort (into a group), time (a new time) or name (a new name)", "about": "which one, in words, or all (optional)", "when": "for later: when, for example in 10 minutes; for part: the percentage that is done; for sort: the group (time, work, study, home, people, health, money, other, or a new name); for time and name: the new one (optional)"}, agenda, "Looking at your list"),
):  # fmt: skip
    TOOLS[tool.name] = tool
