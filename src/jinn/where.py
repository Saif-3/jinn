"""Where a page or a video opens: there where he says. When he does not say it, he is asked and gets the choices; nothing is guessed.

1 Jan 2027, Saif: “where I tell it to open, there it opens; and when it does not understand, it gives me options”. Until then a setting
decided for him, first Firefox, then his own browser, and both times it was not what he wanted.
"""

from __future__ import annotations

import re
import time
import unicodedata
from typing import Any

from .settings import SETTINGS
from .system import place
from .tools import Result

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
STAYS, ANSWER = 1800, 150  # seconds: how long his own choice holds for the next song; how long a question waits
_NAMES = {
    "firefox": r"firefox|fire ?fox|mozilla|ফায়ার ?ফক্স|মজিলা", "brave": r"brave|ব্রেভ|ব্রেইভ|ব্র্যাভ", "chrome": r"(?:google )?chrome|chromium|(?:গুগল )?ক্রোম(?:িয়াম)?",
    "jinn": r"jinn|জিন",
    "his": r"(?:my|amar|আমার)(?: own| nijer| নিজের)? (?:browser|ব্রাউজার)|(?:browser|ব্রাউজার)",
}  # fmt: skip
_NAMES = {k: _nfc(v) for k, v in _NAMES.items()}
SHOWN = {"brave": ("Brave-এ", "In Brave"), "his": ("আমার ব্রাউজারে", "In my browser"), "jinn": ("জিনের ভেতরে", "Inside Jinn"), "firefox": ("Firefox-এ", "In Firefox"), "chrome": ("Chrome-এ", "In Chrome")}
_IN_BN = r"(?:-?(?:ের|এর|র|er|r)? ?(?:মধ্যে|ভেতরে?|ভিতরে?|উইন্ডোতে|moddhe|vitore|bhitore)|-?(?:য়ে|তে|এ|ে|য়|te|e|y)|(?: ?(?:দিয়ে|diye|theke|থেকে)))"
# Only with its little word is it a place: “play the Brave trailer” speaks of a film.
_PLACE = {k: re.compile(_nfc(rf"(?i)(?<![\w\u0980-\u09ff])(?:(?:in|on|with|using|inside|into|via)(?: of)?(?: the| my)? (?:{rule})(?: browser| window)?|(?:{rule}) ?(?:browser ?|ব্রাউজার ?)?{_IN_BN})(?![\w\u0980-\u09ff])")) for k, rule in _NAMES.items()}
_INSIDE = r"(?:in ?side (?:of )?(?:you(?:rself)?|jinn)|in your(?: own)? (?:window|browser)|(?:tomar|tor|তোমার|তোর)(?: নিজের| nijer)? ?(?:moddhe|vitore|bhitore|মধ্যে|ভেতরে?|ভিতরে?|উইন্ডোতে|ব্রাউজারে|window ?te|browser ?e))"
_PLACE["jinn"] = re.compile(_nfc(rf"{_PLACE['jinn'].pattern}|(?<![\w\u0980-\u09ff]){_INSIDE}(?![\w\u0980-\u09ff])"))
_ALONE = {k: re.compile(_nfc(rf"(?i)\W*(?:(?:ok|yes|please|no|na|na na|ha|accha|then|হ্যাঁ|আচ্ছা|না|ওকে|তাহলে|taile|tahole)[, ]+)*(?:in |on |with |inside |use )?(?:the |my )?(?:{rule}) ?(?:browser ?|ব্রাউজার ?)?{_IN_BN}?(?:টা|ta)?(?: ?(?:open|play|kholo|khulo|chalao|chalaw|dao|daw|koro|খোলো|খুলো|চালাও|দাও|করো|ওপেন করো))?(?: please)?\W*")) for k, rule in _NAMES.items()}
_HERE = re.compile(_nfc(rf"(?i)\W*(?:{_INSIDE}|in ?side|(?:right )?here|ekhanei?|এখানেই?)(?: (?:kholo|chalao|খোলো|চালাও|please))?\W*"))
_NUMBER = re.compile(_nfc(r"(?i)\W*(?:(?:number|no|নম্বর|option|অপশন) )?(?P<n>[1-5১-৫]|first|second|third|fourth|one|two|three|four|প্রথম|দ্বিতীয়|তৃতীয়|এক|দুই|তিন|prothom|ditiyo|tritiyo|ek|dui|tin)(?:টা|টায়|ta|tay| one| number| নম্বর(?:টা)?)?\W*"))
_COUNT = {w: n for n, ws in enumerate(("1 ১ first one প্রথম এক prothom ek", "2 ২ second two দ্বিতীয় দুই ditiyo dui", "3 ৩ third three তৃতীয় তিন tritiyo tin", "4 ৪ fourth four", "5 ৫")) for w in map(_nfc, ws.split())}

WAIT: dict[str, Any] = {}  # the wish that waits for his answer
LAST: dict[str, Any] = {"at": "", "time": -1e9}


def said(text: str) -> str:
    """The place that he names in a sentence, or nothing."""
    text = _nfc(text or "")
    return next((k for k, rule in _PLACE.items() if rule.search(text)), "")


def without(text: str) -> str:
    """The sentence without its place: “hoor in brave” is the song Hoor."""
    text = _nfc(text)
    for rule in _PLACE.values():
        text = rule.sub(" ", text)
    return " ".join(text.split())


def there(name: str) -> bool:
    return name in ("jinn", "his") or any(place.program(p) for p in {"brave": ("brave", "brave-browser"), "firefox": ("firefox",), "chrome": ("google-chrome-stable", "google-chrome", "chromium", "chrome")}[name])


def choices() -> list[str]:
    """What can be offered: what is on this computer, without what he has forbidden."""
    from .never import forbidden

    own = [k for k in ("brave", "chrome", "firefox") if there(k) and not forbidden(k)]
    return [*(own[:1] or ["his"]), "jinn", *own[1:]]


def chosen(at: str) -> str:
    LAST.update(at=at, time=time.monotonic())
    WAIT.clear()
    return at


def for_video(asked: str, given: str = "") -> str:
    """Where a video goes: what he says now, else what he chose himself a moment ago, else the setting. Nothing: he has to be asked."""
    from .never import forbidden

    at = said(asked) or (given if given in SHOWN else "")
    if at and there(at) and not (at != "jinn" and forbidden(at, asked if said(asked) else at)):
        return chosen(at)
    if at:
        return ""
    if LAST["at"] and time.monotonic() - LAST["time"] < STAYS:
        LAST["time"] = time.monotonic()
        return LAST["at"]
    if SETTINGS["youtube"] in SHOWN and not (SETTINGS["youtube"] != "jinn" and forbidden(SETTINGS["youtube"])):
        return SETTINGS["youtube"]
    return ""


def ask(tool: str, given: dict[str, str], what: str = "YouTube") -> Result:
    """The question with its choices. The wish waits for the answer, so that he need not say it again."""
    rows = choices()
    WAIT.clear()
    WAIT.update(tool=tool, given=given, rows=rows, time=time.monotonic(), what=what)
    names = "; ".join(f"{n}. {SHOWN[k][1]}" for n, k in enumerate(rows, 1))
    return Result(f"Nothing was opened yet: he did not say where. Ask him exactly this, with these choices, and wait: “Where shall I open {what}? {names}”. Choose nothing for him. When he answers, call {tool} again with where set to it.", title="Where shall it open?", items=[SHOWN[k][1] for k in rows], show={"choose": {"bn": question(True), "en": question(False), "rows": [{"bn": SHOWN[k][0], "en": SHOWN[k][1]} for k in rows]}})


def question(bengali: bool) -> str:
    rows, what = WAIT.get("rows") or choices(), WAIT.get("what", "YouTube")
    names = [SHOWN[k][not bengali] for k in rows]
    return f"{what} কোথায় খুলব: {', '.join(names[:-1])}, নাকি {names[-1]}?" if bengali else f"Where shall I open {what}: {', '.join(n[0].lower() + n[1:] for n in names[:-1])}, or {names[-1][0].lower() + names[-1][1:]}?"


def answer(text: str) -> str:
    """Which of the choices he means."""
    text = _nfc(text).strip()
    if len(text) > 60:
        return ""
    if m := _NUMBER.fullmatch(text):
        n = _COUNT.get(m["n"].casefold(), 9)
        return WAIT["rows"][n] if n < len(WAIT["rows"]) else ""
    return "jinn" if _HERE.fullmatch(text) else next((k for k, rule in _ALONE.items() if rule.fullmatch(text)), "")


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """His answer to the question; or a wish that names its place itself: “youtube ta firefox e kholo”, “play hoor in brave”."""
    if WAIT and time.monotonic() - WAIT["time"] > ANSWER:
        WAIT.clear()
    if WAIT and (at := answer(text)):
        tool, given = WAIT["tool"], WAIT["given"]
        WAIT.clear()
        return tool, given | {"where": at}, ("", "")
    if len(text) < 160 and (at := said(text)):
        from . import commands, everyday

        rest = without(text)
        found = everyday.match(rest) or ((q.tool, q.values, q.done) if (q := commands.match(rest)) else None)
        if found and found[0] in ("open_website", "play_video"):
            return found[0], found[1] | {"where": at}, found[2]
    return None
