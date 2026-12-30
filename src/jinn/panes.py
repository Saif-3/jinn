"""The windows inside Jinn, moved by his words.

30 Dec 2026, Saif: "ami bolle jeno sore jai specific jei window ta sorate bolle seta sorabe ja samne ante bolbo anbe".
Until then “close the Jinn window” and “জিনের স্ক্রিন থেকে সব উইন্ডো সরিয়ে দাও” looked for a program of that name on
his desktop, found none, and the brain then said "Done". Now one plain sentence is understood here, without a model:
which window (by its kind, its name, or “this one”), and what becomes of it. A sentence with any word in it that is not
understood is left to the brain, which has the same tool. The page (ui/panes.js) keeps the windows from ever lying over
each other, and tells back where each of them stands, so that nothing is called done before it was seen.
"""

from __future__ import annotations

import re
import unicodedata

from . import onscreen
from .self import INSIDE
from .tools import TOOLS, Files, Result, Tool, ToolError

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731

# kind: how he calls it, its name in Bangla and in English
KINDS: dict[str, tuple[str, str, str]] = {
    "web": (r"web ?(?:site|page|view)?|browser|brave|chrome|internet|you ?tube|google|page|site|ওয়েব ?(?:সাইট|পেজ)?|ব্রাউজার|ব্রেভ|ক্রোম|ইন্টারনেট|ইউটিউব|গুগল|পেজ|সাইট", "ওয়েব", "the web"),
    "folder": (r"folders?|files? list|downloads?|documents?|music|desktop folder|ফোল্ডার|ডাউনলোডস?|ডকুমেন্টস?|মিউজিক", "ফোল্ডার", "the folder"),
    "file": (r"files?|document|pdf|picture|photo|image|card|ফাইল|ডকুমেন্ট|পিডিএফ|ছবি|কার্ড", "ফাইল", "the file"),
    "pictures": (r"pictures?|photos?|images?|gallery|screen ?shots?|ছবি(?:গুলো)?|গ্যালারি|স্ক্রিনশট", "ছবিগুলো", "the pictures"),
    "scribe": (r"code (?:writing|window)|writing window|(?:the )?window (?:with|of) (?:the )?code|live code|কোড(?:ের)? (?:লেখার )?(?:জানালা|উইন্ডো)|কোড লেখা", "কোডের জানালা", "the code window"),
    "code": (r"edith|idith|edit|code|coding|coder|coding agent|এডিথ|ইডিথ|এডিট|কোড(?:িং)?", "Edith", "Edith"),
    "lu": (r"lu|l u|el ?you|এলইউ|এল ইউ|লু", "LU", "LU"),
    "tree": (r"trees?|branches|mind ?map|pattern|ট্রি|গাছ|ডালপালা|প্যাটার্ন", "ট্রি", "the tree"),
    "report": (r"reports?|manual|log|paper|research|রিপোর্ট|ম্যানুয়াল|লগ|রিসার্চ", "রিপোর্ট", "the report"),
    "terminal": (r"terminal|console|command line|টার্মিনাল|কনসোল", "টার্মিনাল", "the terminal"),
    "lesson": (r"hand training|training|lesson|camera|ট্রেনিং|ক্যামেরা", "হাতের ট্রেনিং", "the hand training"),
    "settings": (r"settings?|সেটিংস?", "সেটিংস", "the settings"),
    "talk": (r"conversation|chat|talk|কথাবার্তা|চ্যাট|আলাপ|কথোপকথন", "কথাবার্তা", "the conversation"),
}  # fmt: skip
SIDES = ("left", "right", "top", "bottom")
root = lambda kind: re.sub(r"\d$", "", kind)  # noqa: E731  (“folder2” is the second folder that stands there)
DOES = ("front", *SIDES, "large", "small", "tidy", "down", "close")
_GO = r"(?:সরাও|সরিয়ে|রাখো|রাখ|রেখে|নাও|নিয়ে|আনো|আন|এনে|বসাও|পাঠাও|করো|কর|দাও|যাও|দেন|দিন|দিয়ে|sorao|shorao|soraw|soriye|rakho|rakh|rekhe|nao|niye|niya|ano|an|ane|ene|boshao|bosao|koro|kor|kore|dao|daw|jao|den|din)"
_DO: list[tuple[str, str]] = [  # the first that is found counts
    ("tidy", r"(?:পাশাপাশি|side by side|next to each other|pashapashi)|(?:সাজাও|সাজিয়ে|সাজায়ে|গোছাও|গুছিয়ে|গুছায়ে|shajao|sajao|sajiye|shajiye|sajaye|guchiye|gochao|guchaye|tidy(?: up)?|arrange|organi[sz]e|tile|line up)"),
    ("front", r"(?:to |in |into |on )?(?:the )?front|forward|সামনে|samne|shamne|ফ্রন্টে?"),
    ("left", r"(?:to |on |at |in )?(?:the |my )?left(?: ?(?:side|half|hand side|corner))?|(?:বাম|বাঁ|বা) ?(?:দিকে|পাশে|সাইডে|পাশ|ধারে)|বামে|বাঁয়ে|বায়ে|(?:bam|ba|baam) ?(?:dike|pashe|pase|side ?e?)|bame|baye|baame|left ?(?:e|এ|side ?e)"),
    ("right", r"(?:to |on |at |in )?(?:the |my )?right(?: ?(?:side|half|hand side|corner))?|(?:ডান) ?(?:দিকে|পাশে|সাইডে|পাশ|ধারে)|ডানে|(?:dan|daan) ?(?:dike|pashe|pase|side ?e?)|dane|daane|right ?(?:e|এ|side ?e)"),
    ("large", r"(?:to |in |into )?(?:the )?full ?(?:screen|size|window)?|maximi[sz]e|enlarge|bigger|larger|big|large|whole screen|ফুল ?(?:স্ক্রি?ন)?(?:ে)?|পুরো স্ক্রি?ন(?:ে|জুড়ে)?|ম্যাক্সিমাইজ|বড়|boro|puro screen(?: ?e| jure)?"),
    ("small", r"smaller|small|restore|back to (?:its )?size|ছোট|আগের মাপে|choto|ager map ?e"),
    ("top", r"(?:to |on |at )?(?:the )?top(?: half)?|(?:move |put )?up(?:wards?)?|উপরে|ওপরে|উপরের দিকে|upore|opore"),
    ("bottom", r"(?:to |on |at )?(?:the )?bottom(?: half)?|নিচের দিকে|নিচে|নীচে|niche|nice"),
    ("close", r"close|shut|exit|quit|get rid of|dismiss|kill|বন্ধ|ক্লোজ|কেটে|কাটো|বাতিল|bondho|bondo|bandho|kete|kato|off ?(?=$| koro)"),
    ("down", r"minimi[sz]e|minimis|hide|put (?:away|aside|down)|move (?:away|aside|out)|take away|remove|clear|out of (?:the|my) way|aside|away|মিনিমাইজ|লুকাও|লুকিয়ে|হাইড|নামাও|নামিয়ে|সরাও|সরিয়ে|সরায়ে|সরে|সরান|sorao|shorao|soraw|soriye|soraye|sore|namao|namiye|lukao|lukiye"),
]  # fmt: skip
_ALL = r"all(?: of (?:them|it|these|those|the))?|every(?:thing| ?(?:one|window|screen))?|both|সব ?(?:গুলো(?:কে)?|গুলি|গুলা|টা|কয়টা|কিছু|ই)?|সকল|সমস্ত|প্রতিটা|দুইটাই|দুটোই|shob ?(?:gulo|gula|kichu|koita)?|sob ?(?:gulo|gula|kichu|koita)?|shobgulo|sobgulo|sobgula"
_BUT = r"(?:ছাড়া|বাদে|বাদ দিয়ে|chara|charah|bade|bad diye)"
_UP = r"(?:bring|get|take|put|open|show)? ?(?:me )?(?:them |it |the windows? |these )?(?:all )?(?:back|again)(?: up)?|restore|আবার|ফিরিয়ে|ফেরত|abar|firiye|ferot"
# Words that carry no other wish. Anything else in the sentence, and it is not for this place.
_FILL = _nfc(
    r"(?:jinn|jin|gene|hey|ok|okay|please|plz|now|just|then|can|could|would|you|will|i|want|need|to|the|a|an|my|your|this|that|these|those|it|its|one|ones|them|window|windows|windo|tab|tabs|panel|view|screen|screens|inside|in|on|at|of|from|into|here|there|open|opened|which|is|are|be|"
    r"bring|move|put|place|drag|snap|shift|take|keep|send|get|make|set|show|let|see|come|go|me|for|side|half|corner|do|with|and|current|currently|first|over|jinn's|jinns|"
    r"জিন|জিনের|জ্বিন|জ্বিনের|তোমার|আমার|আমাকে|তোমাকে|তুমি|আমি|আচ্ছা|ওকে|এখন|এখনই|প্লিজ|একটু|তো|দেখি|হ্যাঁ|এই|ওই|সেই|এটা|ওটা|এইটা|ওইটা|এটাকে|ওটাকে|এগুলো|ওগুলো|এগুলোকে|যে|যেই|যেটা|আছে|খোলা|উইন্ডো|উইন্ডোটা|উইন্ডোগুলো|উইন্ডোগুলোকে|উইন্ডোকে|জানালা|জানালাটা|জানালাগুলো|স্ক্রিন|স্ক্রিনের|স্ক্রিনে|ভেতরে|ভেতরের|ভিতরে|ভিতরের|মধ্যে|থেকে|কে|টা|টাকে|গুলো|গুলোকে|গুলা|এর|এ|তে|করে|করো|কর|করুন|দাও|দে|দেও|দিয়ে|দিন|দেন|রাখো|রাখ|রেখে|রাখুন|আনো|আন|এনে|আনুন|নাও|নিয়ে|আসো|আসুন|এসো|যাও|নেও|হও|হয়ে|হোক|পাশে|দিকে|সাইডে|সামনের|"
    r"tomar|amar|amake|tumi|ami|accha|acha|ekhon|akhon|ektu|to|dekhi|ei|oi|sei|eta|ota|eita|oita|etake|otake|egulo|egula|ogulo|je|jei|jeta|ache|acche|khola|window ?ta|window ?gula|window ?gulo|windowta|windowgula|windowgulo|screen ?er|screen ?e|screener|bhetore|vetore|vitore|bhitore|moddhe|theke|thake|ke|ta|take|gulo|gula|gulake|er|r|e|te|kore|koro|kor|korun|dao|daw|de|diye|din|den|rakho|rakh|rekhe|ano|an|ane|ene|anen|nao|niye|niya|aso|asho|eso|jao|hoy|hoye|pashe|dike|side ?e|samner|somne)"
)
_TA = r"(?:টা|টাকে|টি|গুলো|গুলোকে|কে|ের|র|য়|ে)?"
_ENDS = r"(?: ?(?:ta|take|ke|er|gulo|gula))?"
_WORD = lambda names: re.compile(_nfc(rf"(?i)(?<![\w\u0980-\u09ff])(?:{names})(?:{_TA}|{_ENDS})(?![\w\u0980-\u09ff])"))  # noqa: E731
_PLACE = re.compile(_nfc(r"(?i)(?:downloads?|documents?|music|ডাউনলোডস?|ডকুমেন্টস?|মিউজিক)(?:টা|টাকে)?"))
_KIND = {kind: _WORD(names) for kind, (names, *_) in KINDS.items()}
_DOES = [(do, _WORD(words)) for do, words in _DO]
_EVERY, _EXCEPT, _AGAIN = _WORD(_ALL), _WORD(_BUT), _WORD(_UP)
_BUT_EN = re.compile(r"(?i)\b(?:except|but|other than|apart from|without)(?: for)?\b(.*)$|\b(?:only|just) (?:keep |leave |show )(.*)$")
_ONLY_BN = re.compile(_nfc(r"(?i)^(?:.*?)(?:শুধু|খালি|shudhu|sudhu|khali)(?: মাত্র)? (.+?)(?:টা|টাই| ta| tai)? (?:রাখো|রেখে|থাকুক|থাকবে|rakho|rekhe|thakuk|thakbe)\b"))
_HOME = re.compile(_nfc(r"(?i)(?<![\w\u0980-\u09ff])(?:desktop|task ?bar|outside|my computer|laptop|programs?|apps?|konsole|dolphin|whatsapp|ডেস্কটপ|টাস্ক ?বার|বাইরে|প্রোগ্রাম|অ্যাপ|ল্যাপটপ)(?![\w\u0980-\u09ff])"))
_NEW = re.compile(_nfc(r"(?i)(?<![\w\u0980-\u09ff])(?:an?|new|another|একটা|একটি|নতুন|ekta|notun|natun)(?![\w\u0980-\u09ff])"))  # something is to be made, not moved
_FROM = re.compile(_nfc(r"(?i)সামনের? থেকে|(?:amar |আমার )?samn?er? theke|from (?:the |my )?(?:front|top)(?: of me)?|in front of me"))
_TWO = re.compile(_nfc(r"(?i)\s+(?:and|আর|এবং|ar|r|ebong)\s+|\s*[,;]\s*"))


def _here() -> list[dict]:
    """Everything that is open in Jinn or waits in its dock."""
    return [{**w, "down": False} for w in onscreen.STATE["open"]] + [{"place": "", **k, "down": True} for k in onscreen.STATE["docked"]]


def _named(said: str) -> tuple[str, str]:
    """The window that he names, as (its kind, the words for it). What is really there comes before what only could be."""
    there, plain = _here(), said.casefold()
    from .arrange import _FOLDERS

    for one in there:  # by the name that stands on it
        name = _nfc(one["name"]).casefold().strip()
        if one["kind"] == "folder" and (rule := _FOLDERS.get(one["name"])) and (m := re.search(_nfc(rf"(?i)(?<![\w\u0980-\u09ff])(?:{rule})"), said)):
            return one.get("key") or one["kind"], said[m.start() : m.end()]
        if len(name) > 2 and name not in ("home", "web") and (m := re.search(rf"(?<![\w\u0980-\u09ff]){re.escape(name)}(?![\w\u0980-\u09ff])", plain)):
            return one.get("key") or one["kind"], said[m.start() : m.end()]
    fits = [(kind, m) for kind, rule in _KIND.items() if (m := rule.search(said))]
    kinds = [o["kind"] for o in there]
    for kind, m in sorted(fits, key=lambda f: (f[0] not in kinds, f[1].start())):
        if kind == "folder" and "folder" in kinds and _PLACE.fullmatch(m[0].strip()):
            continue  # “close the Downloads” while only Pictures is open: that is not the folder he means
        return next((o.get("key") or o["kind"] for o in there if o["kind"] == kind and not o["down"]), kind), m[0]  # of several, the one he touched last
    return "", ""


def _one(said: str) -> tuple[str, str] | None:
    """One wish about one window, or None when there is a word in it that is not understood."""
    kind, words = _named(said)
    rest = said.replace(words, " ", 1) if words else said
    every = bool(_EVERY.search(rest))
    rest = _EVERY.sub(" ", rest)
    do = ""
    for name, rule in _DOES:
        if rule.search(rest):
            do, rest = name, rule.sub(" ", rest)
            break
    if do in ("front", *SIDES, "small", "large", "tidy"):  # "বামে সরাও", "bring back in front": the second verb only helps
        rest = dict(_DOES)["down"].sub(" ", rest)
    if again := _AGAIN.search(rest):
        rest, do = _AGAIN.sub(" ", rest), do if do in SIDES else "front" if do in ("", "front") else do
        every = every and bool(again)
    if not do or re.sub(rf"(?i)(?<![\w\u0980-\u09ff]){_FILL}(?![\w\u0980-\u09ff])", " ", rest).strip(" '’.,"):
        return None
    if every and kind and not re.search(_nfc(r"(?i)\bwind[ow]*|উইন্ডো|জানালা"), said):
        return None  # “move all files” speaks of the files, not of a window
    if every and not kind:
        return {"front": "all up", "down": "all down", "close": "all closed"}.get(do, "tidy" if do in ("tidy", *SIDES) else ""), ""
    return do, kind


# The place at the left edge where windows wait has a name of its own: the Harbour, in Bangla ঘাট.
_HARBOUR = _nfc(r"(?:(?:the )?(?:harbou?r|dock)|ঘাট(?:টা|টাকে|ে|ের)?|হারবার|হার্বার|ডক(?:টা|ে|ের)?|ghat(?:ta|e|er)?)")
_HARBOUR_OPEN = re.compile(_nfc(rf"(?i)^(?:(?:please |now |jinn,? |জিন,? |আচ্ছা |এখন |একটু )*)(?:(?:open|show|see|let me see|what(?:'s| is| do i have)? (?:waiting )?(?:in|at)|bring up)(?: me)?(?: what is (?:in|at))? {_HARBOUR}|{_HARBOUR}(?: ?(?:খোলো|খোল|খুলো|দেখাও|দেখা|আনো|ওপেন করো|open(?: koro)?|kholo|khulo|dekhao|ano)| ?(?:কী কী|কি কি|কী|কি|ki ki|ki) ?(?:আছে|ache|acche)(?: দেখাও| dekhao)?)"
                                    r"|(?:show|list|what are)(?: me)?(?: all)? (?:the |my )?(?:open |minimi[sz]ed |waiting )+(?:windows|things)|what (?:is|have i) (?:open|minimi[sz]ed)(?: now)?|(?:কী কী|কি কি|ki ki) (?:খোলা|মিনিমাইজ করা|khola|minimize kora) (?:আছে|ache|acche))[ ?।.]*$"))
_HARBOUR_SHUT = re.compile(_nfc(rf"(?i)^(?:close|hide|shut) {_HARBOUR}$|^{_HARBOUR} (?:বন্ধ করো|বন্ধ কর|লুকাও|সরাও|bondho koro|close koro|shorao)$"))


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“Web টা বামে রাখো আর folder ডানে”, “bring the terminal to the front”, “সব সরাও”: the wish, when Jinn's window is large."""
    said = " ".join(re.sub(r"[.!?।:“”\"]+|[-–](?=\S)", " ", _nfc(text)).split())
    if INSIDE["small"] is False and said and len(said) < 80 and (_HARBOUR_OPEN.search(said) or _HARBOUR_SHUT.search(said)):
        return "windows_inside", {"do": "harbour closed" if _HARBOUR_SHUT.search(said) else "harbour"}, ("", "")
    said = " ".join(_FROM.sub(" ", said).split())
    if INSIDE["small"] is not False or not said or len(said) > 100 or _HOME.search(said) or _NEW.search(said) or not _here():
        return None
    but = _BUT_EN.search(said) or _ONLY_BN.search(said)
    if but or _EXCEPT.search(said):
        kept = _named(next((g for g in but.groups() if g), "") if but else said[: _EXCEPT.search(said).start()])[0]
        gone = next((d for d in ("close", "down") if dict(_DOES)[d].search(said)), "down")
        if kept and any(kept in (w["kind"], w.get("key")) for w in _here()) and (but and re.search(_nfc(r"(?i)only|just|শুধু|খালি|shudhu|sudhu|khali"), said) or _EVERY.search(said) or re.search(_nfc(r"(?i)বাকি|baki|others?|rest"), said)):
            return "windows_inside", {"do": "only closed" if gone == "close" else "only", "window": kept}, ("", "")
        return None
    parts = [p for p in _TWO.split(said) if p.strip()]
    if len(parts) > 1:
        found = [_one(p) for p in parts]
        if found[-1] and found[0] is None and len(parts) == 2 and _named(parts[0])[0]:  # “the web and the folder side by side”
            kinds, last = [_named(p)[0] for p in parts], found[-1]
            left = parts[0].replace(_named(parts[0])[1], " ", 1)
            if all(kinds) and not re.sub(rf"(?i)(?<![\w\u0980-\u09ff]){_FILL}(?![\w\u0980-\u09ff])", " ", left).strip():
                do = ["left", "right"] if last[0] == "tidy" else [last[0]] * 2
                return "windows_inside", {"do": "; ".join(do), "window": "; ".join(kinds)}, ("", "")
        if not all(found) or any(not kind for _, kind in found):  # type: ignore[misc]
            return None
        return "windows_inside", {"do": "; ".join(d for d, _ in found), "window": "; ".join(k for _, k in found)}, ("", "")  # type: ignore[misc]
    one = _one(said)
    if not one or not one[0]:
        return None
    do, kind = one
    if kind and all(kind not in (w["kind"], w.get("key")) for w in _here()):
        return None  # that window is not here: it may be opened, or stand on his desktop
    if not kind and not do.startswith("all") and do != "tidy" and not re.search(_nfc(r"(?i)\b(?:this|it|that|window|windows|windo|tab|eta|ota|eita|oita|etake|windowta|front|current)\b|এটা|ওটা|এইটা|ওইটা|উইন্ডো|জানালা|সামনের"), said):
        return None  # “বড় করো” alone may mean many things
    return "windows_inside", {"do": do, "window": kind}, ("", "")


def windows_inside(files: Files, do: str, window: str = "") -> Result:
    """Moves the windows that are open inside Jinn. The page says afterwards where they stand (onscreen.seen)."""
    if INSIDE["small"] is not False:
        raise ToolError("Jinn is only the small bar now, so no window is open inside it. For a program on his desktop use window_control")
    if (one := do.strip().casefold()) in ("harbour", "harbor", "dock", "harbour closed"):
        act = "harbour closed" if one == "harbour closed" else "harbour"
        there = [f"{w['name']} ({'waits' if w['down'] else 'open'})" for w in _here()]
        return Result("The Harbour is " + ("closed" if act != "harbour" else "open in front of him. In it: " + (", ".join(there) or "nothing")), title="Harbour", items=[f"{act}|"], show={"windows": [{"do": act, "of": ""}]})
    if not (there := _here()):
        raise ToolError("No window is open inside Jinn now, and none waits in the dock")
    wishes, kinds = [w.strip().casefold() for w in do.split(";")], [w.strip() for w in window.split(";")]
    acts, items = [], []
    for i, wish in enumerate(wishes):
        said = _nfc(kinds[i] if i < len(kinds) else "").strip()
        every = bool(re.fullmatch(_nfc(rf"(?i)(?:{_ALL}|jinn|windows?|open windows?)"), said)) if said else False
        wish = {"minimise": "down", "minimize": "down", "hide": "down", "put down": "down", "move away": "down", "up": "front", "show": "front", "open": "front", "bring": "front", "restore": "small", "full": "large", "maximise": "large", "maximize": "large",
                "arrange": "tidy", "side by side": "tidy", "close all": "all closed", "clear": "all down", "hide all": "all down", "show all": "all up"}.get(wish, wish)  # fmt: skip
        if every and wish in ("down", "close", "front"):
            wish = {"down": "all down", "close": "all closed", "front": "all up"}[wish]
        if wish not in (*DOES, "all down", "all closed", "all up", "only", "only closed"):
            raise ToolError(f"“{wish}” is not one of: {', '.join(DOES)}, all down, all closed, all up, only")
        kind = "" if every or not said else said if root(said) in KINDS else _named(said)[0]
        names = ", ".join(dict.fromkeys(KINDS.get(w["kind"], ("", "", w["name"]))[2] + (" (in the dock)" if w["down"] else "") for w in there))
        if said and not every and not kind or kind and all(kind not in (w["kind"], w.get("key")) for w in there):
            raise ToolError(f"“{said}” is not open inside Jinn. There are: {names}")
        acts.append({"do": wish, "of": kind})
        name = next((w["name"] for w in there if kind and kind == (w.get("key") or w["kind"]) and root(kind) in ("folder", "file")), "")
        items.append(f"{wish}|{kind}|{name}" if name else f"{wish}|{kind}")
    done = "; ".join(f"{a['do']} {KINDS[root(a['of'])][2] if a['of'] else ''}".strip() for a in acts)
    return Result(f"Inside Jinn's window: {done}. The windows there never lie over each other.", title="Windows", items=items, show={"windows": acts})


def say(result: Result, bengali: bool) -> str:
    """What was done, in his language, one short sentence for each window."""
    told = []
    for do, kind, name in ((*i.split("|"), "", "")[:3] for i in result.items):
        kind = root(kind)
        bn, en = (f"{name} ", name) if name else (KINDS[kind][1] + ("টা" if kind not in ("code", "lu", "pictures", "settings", "talk") else ""), KINDS[kind][2]) if kind else ("এটা", "it")
        told.append({
            "harbour": ("ঘাট খুলেছি", "here is the Harbour"), "harbour closed": ("ঘাট বন্ধ করেছি", "the Harbour is closed"),
            "front": (f"{bn} সামনে এনেছি", f"{en} is in front"), "left": (f"{bn} বাঁয়ে রেখেছি", f"{en} is on the left"), "right": (f"{bn} ডানে রেখেছি", f"{en} is on the right"), "top": (f"{bn} উপরে রেখেছি", f"{en} is at the top"),
            "bottom": (f"{bn} নিচে রেখেছি", f"{en} is at the bottom"), "large": (f"{bn} পুরো জায়গা জুড়ে", f"{en} has the whole room"), "small": (f"{bn} ছোট করেছি", f"{en} is smaller"), "tidy": ("সব পাশাপাশি সাজিয়ে দিয়েছি", "all of them stand side by side"),
            "down": (f"{bn} সরিয়ে ঘাটে রেখেছি", f"{en} waits in the Harbour at the left"), "close": (f"{bn} বন্ধ করেছি", f"{en} is closed"), "all down": ("সব সরিয়ে ঘাটে রেখেছি", "all of them wait in the dock at the left"),
            "all closed": ("সব বন্ধ করেছি", "all of them are closed"), "all up": ("সব ফিরিয়ে এনেছি", "all of them are back"), "only": (f"শুধু {bn} রেখেছি, বাকি সব ঘাটে", f"only {en} is left, the others wait in the dock"), "only closed": (f"শুধু {bn} রেখে বাকি সব বন্ধ করেছি", f"only {en} is left, the others are closed"),
        }[do][0 if bengali else 1])  # fmt: skip
    line = (", " if bengali else ", ").join(told)
    return line[:1].upper() + line[1:] + ("।" if bengali else ".")


def stand(acts: list[dict]) -> bool:
    """Whether the page tells that it is so: which windows are open, and where on the free room each of them lies."""
    key = lambda w: w.get("key") or w["kind"]  # noqa: E731
    at = {key(w): w for w in onscreen.STATE["windows"]}
    opened, kept = {key(w) for w in onscreen.STATE["open"]} - {"talk"}, {key(k) for k in onscreen.STATE["docked"]}
    for act in acts:
        do, kind = act["do"], act["of"]
        if do.startswith("harbour"):
            return bool(onscreen.STATE["harbour"]) == (do == "harbour")
        if do in ("all down", "all closed"):
            if opened & set(at) or do == "all closed" and kept:
                return False
        elif do in ("only", "only closed"):
            if set(at) - {kind} or kind not in opened:
                return False
        elif do in ("down", "close"):
            if kind and (kind in opened or do == "close" and kind in kept):
                return False
        elif do in SIDES and kind in at:
            box = at[kind]
            if not {"left": box["x"] < 4, "right": box["x"] + box["w"] > 96, "top": box["y"] < 4, "bottom": box["y"] + box["h"] > 96}[do]:
                return False
        elif kind and (kind not in opened or do == "front" and kind in at and len(acts) == 1 and next(iter(at)) != kind):
            return False
    return not onscreen.STATE["over"]


TOOLS["windows_inside"] = Tool(
    "windows_inside",
    "Move the windows that are open INSIDE Jinn's own screen (web, folder, file, pictures, code = Edith, lu, tree, report, terminal): bring one to the front, put it on a side, make it large, put it down into the dock, close it, or tidy up all of them. For programs on his desktop use window_control",
    {"do": f"{', '.join(DOES)}, all down, all closed, all up, only (every other one goes down), or harbour (shows the Harbour: everything that is open or put down, as a tree). For two windows at once: left; right", "window": "which one: web, folder, file, pictures, code, lu, tree, report, terminal, or its name; leave out for the one in front; for two at once: web; folder (optional)"},
    windows_inside,
    "Moving the windows",
)
