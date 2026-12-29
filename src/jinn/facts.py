"""Say the time or the laptop's state directly, without a language model.

The small local model needs seconds for this and gets it wrong in Bengali. These
answers are only built from what the tool measured.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime

_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_BN_DAYS = "সোমবার মঙ্গলবার বুধবার বৃহস্পতিবার শুক্রবার শনিবার রবিবার".split()
_BN_MONTHS = "জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর".split()
_NEEDS_THOUGHT = re.compile(unicodedata.normalize("NFC", r"(?i)\b(why|how (?:do|can|to|long)|should|enough|can|could|if|better|improve|fix|slow|keno|kivabe)\b|কেন|কীভাবে|কিভাবে|উচিত|পারব|পারে|যদি|যথেষ্ট|স্লো"))
_ASPECTS = {
    "Battery": r"batter|charge|ব্যাটারি|চার্জ",
    "Memory": r"\bram\b|memory|মেমোরি|র‍্যাম|র‌্যাম",
    "Disk": r"disk|storage|ডিস্ক|স্টোরেজ",
    "Processor temperature": r"temperature|\bhot\b|তাপমাত্রা|গরম",
    "On for": r"uptime",
}
_BN_BATTERY = {"full": "পুরো চার্জ আছে", "charging": "চার্জ হচ্ছে", "discharging": "চার্জার লাগানো নেই", "not charging": "চার্জ হচ্ছে না"}


def _bn(text: object) -> str:
    return str(text).translate(_BN_DIGITS).replace("GB", "জিবি").replace("TB", "টিবি").replace("MB", "এমবি")


def _part_of_day(hour: int) -> str:
    for start, name in ((20, "রাত"), (18, "সন্ধ্যা"), (15, "বিকাল"), (12, "দুপুর"), (6, "সকাল"), (4, "ভোর")):
        if hour >= start:
            return name
    return "রাত"


def _time(text: str, bengali: bool, now: datetime) -> str:
    date_only = re.search(r"(?i)\bdate\b|তারিখ", text) and not re.search(r"(?i)\btime\b|বাজে|somoy|shomoy|সম", text)
    if not bengali:
        date = f"{now:%A}, {now.day} {now:%B %Y}"
        return f"Today is {date}." if date_only else f"It is {now.hour % 12 or 12}:{now:%M %p}, {date}."
    date = f"{_BN_DAYS[now.weekday()]}, {_bn(now.day)} {_BN_MONTHS[now.month - 1]} {_bn(now.year)}"
    if date_only:
        return f"আজ {date}।"
    minutes = f" {_bn(now.minute)} মিনিট" if now.minute else ""
    return f"এখন {_part_of_day(now.hour)} {_bn(now.hour % 12 or 12)}টা{minutes}। আজ {date}।"


def _status(text: str, bengali: bool, items: list[str]) -> str:
    facts = dict(item.split(": ", 1) for item in items)
    asked = [name for name, words in _ASPECTS.items() if re.search(words, text, re.I)]
    said = []
    for name in asked or ("Battery", "Memory", "Disk"):
        value = facts.get(name)
        if value is None:
            said.append(f"{'এই তথ্যটা পাওয়া যায়নি' if bengali else f'{name} could not be read'}")
        elif name == "Battery":
            level, state = re.fullmatch(r"(\d+)% \((.*)\)", value).groups()
            said.append(f"ব্যাটারি {_bn(level)} শতাংশ, {_BN_BATTERY.get(state, state)}" if bengali else f"Your battery is at {level} percent, {state}")
        elif name == "Memory":
            used, total = value.split(" used of ")
            said.append(f"মেমোরি {_bn(total)}র মধ্যে {_bn(used)} ব্যবহার হচ্ছে" if bengali else f"Memory: {used} of {total} is in use")
        elif name == "Disk":
            free, total = value.split(" free of ")
            said.append(f"ডিস্কে {_bn(total)}র মধ্যে {_bn(free)} খালি আছে" if bengali else f"Your disk has {free} free of {total}")
        elif name == "Processor temperature":
            degrees = value.split()[0]
            said.append(f"প্রসেসরের তাপমাত্রা {_bn(degrees)} ডিগ্রি" if bengali else f"The processor is at {degrees} degrees")
        else:
            said.append(f"ল্যাপটপ চালু আছে {_bn(value).replace('h', 'ঘণ্টা').replace('min', 'মিনিট')}" if bengali else f"The laptop has been on for {value}")
    return ("। ".join(said) + "।") if bengali else ". ".join(said) + "."


_STATUS = re.compile(
    unicodedata.normalize("NFC", r"(?i)\b(battery|charge|ram|storage|disk space|uptime)\b|\b(memory|disk|temperature|swap)\b.*\b(laptop|pc|computer|used?|free|left|full|status|usage)\b"
    r"|\b(laptop|pc|computer|system)(?:'s)? (?:status|condition|health)\b|\bstatus of (?:my|the) (?:laptop|pc|computer)\b|ব্যাটারি|চার্জ|র‍্যাম|র‌্যাম|মেমোরি|তাপমাত্রা|(?:ল্যাপটপ|পিসি|কম্পিউটার|laptop|pc|computer)\S* (?:অবস্থা|status|হাল)")
)
# Only when the clock itself is asked, with nothing after it: “What time is chemistry in my timetable?” got the time of day,
# and “What date is my exam?” got today's date (found by a long real trial on 29 Dec 2026).
_CLOCK = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)\W*(?:(?:hey|ok|okay|so|and|please|hi|hello|jinn|now|tell me|can you tell me|could you tell me|do you know|say|what is it|excuse me)\W+)*"
        r"(?:what(?:['’]?s| is)?(?: the)?(?: current| exact)? (?:time|date|day)(?: and (?:the )?(?:time|date|day))?(?: of (?:the )?(?:week|month|today))?(?: is it| it is| is today| today is)?|what(?:['’]?s| is)? today(?:['’]?s)?(?: date| day)?|(?:the )?(?:current )?(?:time|date)(?: is it)?|(?:the )?time and (?:the )?date|today['’]?s date)"
        r"(?: (?:now|today|right now|here|at the moment|in (?:bangladesh|dhaka|chandpur|here)|please|jinn))*\W*"
        r"|\W*(?:(?:জিন|এই|এখন|আজ|আজকে|আজকের|বাংলাদেশে|ঢাকায়|একটু|কি|কী|কত|কয়টা|কটা|কয়|বাজে|বাজছে|সময়|সময়টা|তারিখ|তারিখটা|টা|বার|দিন|বলো|বলেন|বলুন|বল|তো|হলো|হয়|হয়েছে|দেখো|ভাই|প্লিজ|এর|ইংরেজি|বাংলা|জানো|jinn|now|time|date)\W*)+"
        r"|\W*(?:(?:ekhon|akhon|aj|ajke|ajker|jinn|koyta|koita|kota|baje|somoy|shomoy|koto|tarikh|date|time|ki|bar|bolo|to|now|ta)\W*)+",
    )
)
_CLOCK_TOO = re.compile(  # the clock and something besides: a model answers, and has the time before it
    unicodedata.normalize("NFC", r"(?i)(?=.*(?:\bnow\b|\btoday|এখন|আজ))(?:.*(?:\bwhat(?:'s| is)?(?: the)? (?:time|date|day)\b|কয়টা বাজে|কটা বাজে|সময় কত|(?:আজ|আজকের|আজকে).{0,12}(?:তারিখ|কী বার|কি বার)|koyta baje|somoy koto))")
)
_NOW = re.compile(unicodedata.normalize("NFC", r"(?i)time|date|day|বাজে|বাজছে|সময়|তারিখ|বার|baje|somoy|shomoy|tarikh|\bbar\b"))
# Words that have a second life outside this laptop.
_OTHER = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)electron|proton|coulomb|electric|\bphone|mobile|i ?phone|\bbike|\bcar\b|\bwatch\b|earbud|headphone|\bprice|\bcosts?\b|\bbuy|(?:free of|in|no|extra|service|delivery|take) charge|charge (?:of|for|on) (?:a|an|the)\b(?! (?:laptop|battery|pc|computer))|\brtx|\bgtx|\btest\b|\bcheck (?:your|the) memory|your memory|remember|\btree\b|\bdefin|what is (?:a |an )?(?:ram|storage|uptime)\b|stand for|meaning"
        r"|ফোন|মোবাইল|ইলেকট্রন|প্রোটন|আধান|দাম|কিন|মনে|চেক|টেস্ট|পরীক্ষা|গাছ|ট্রি|ঘড়ি|বাইক|মানে|কাকে বলে|সার্ভিস|ডেলিভারি",
    )
)
_ALSO = re.compile(unicodedata.normalize("NFC", r"(?i)\b(?:and|then|also|show|run|open|write|create|command|microphone|earbuds?|everything|all)\b|তারপর|আর একটা|খোলো|চালাও|লেখো|বানাও|মনে"))


def clock_only(text: str) -> bool:
    text = unicodedata.normalize("NFC", text)
    return bool(_CLOCK.fullmatch(text) and _NOW.search(text))


def wanted(text: str) -> str | None:
    """The one tool that answers this by itself. Only when nothing else is asked."""
    text = unicodedata.normalize("NFC", text)
    if _ALSO.search(text):
        return None
    if clock_only(text) or _CLOCK_TOO.match(text):
        return "current_time"
    return "system_status" if _STATUS.search(text) and not _OTHER.search(text) else None


def simple(text: str) -> bool:
    """Whether the question only asks for the facts themselves."""
    return len(text.split()) <= 10 and not _NEEDS_THOUGHT.search(text)


def say(tool: str, text: str, items: list[str], bengali: bool, now: datetime | None = None) -> str | None:
    """A finished answer, or None when the question needs a model to think about it."""
    if not simple(text):
        return None
    if tool == "current_time" and not clock_only(text):
        return None
    if tool == "current_time":
        return _time(text, bengali, now or datetime.now())
    if tool == "system_status":
        return _status(text, bengali, items)
    return None
