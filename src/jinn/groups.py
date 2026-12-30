"""What he has to do, sorted by what it is about, so that every kind has its own place on the water.

31 Dec 2026, Saif: “do not leave them scattered: understand what kind of task it is, keep the kinds together, each kind in its own
place, and let me change them there.”

A timer or an alarm belongs to the time. Of all other things the words decide: first the words of what he himself has put somewhere
(his correction is worth more than any rule, and is kept), then a plain list of words. What neither knows lies under “other”, and is
not guessed. Everything happens on this computer, at once, and without a model.
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from .system import place

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
FILE = place.DATA / "agenda_groups.json"
# id: name in Bangla, in English, and the words that belong to it
GROUPS: dict[str, tuple[str, str, str]] = {
    "time": ("সময়", "Time", ""),
    "work": ("কাজ", "Work", r"report|contract|agreement|চুক্তি|meeting|client|office|boss|project|deadline|deploy|code|bug|server|website|web ?page|app\b|design|email|e-mail|mail|presentation|slides?|invoice|proposal|youtube|video|edit|thumbnail|script|channel|jinn|upload|publish|file|document|রিপোর্ট|মিটিং|ক্লায়েন্ট|অফিস|প্রজেক্ট|প্রোজেক্ট|ডেডলাইন|কোড|বাগ|সার্ভার|ওয়েবসাইট|অ্যাপ|ডিজাইন|ইমেইল|মেইল|প্রেজেন্টেশন|স্লাইড|ইনভয়েস|ইউটিউব|ভিডিও|এডিট|থাম্বনেইল|স্ক্রিপ্ট|চ্যানেল|আপলোড|ফাইল|ডকুমেন্ট|জিন"),
    "study": ("পড়াশোনা", "Study", r"study|exam|class|lecture|assignment|homework|thesis|paper|course|tutorial|lesson|book|chapter|read|learn|university|school|college|quiz|পড়া|পড়তে|পড়ব|পড়াশোনা|পরীক্ষা|ক্লাস|লেকচার|অ্যাসাইনমেন্ট|এসাইনমেন্ট|হোমওয়ার্ক|থিসিস|কোর্স|বই|অধ্যায়|শিখ|শেখা|ভার্সিটি|বিশ্ববিদ্যালয়|স্কুল|কলেজ|কুইজ"),
    "home": ("বাসা", "Home", r"home|room|clean|tidy|laundry|wash|dishes|cook|kitchen|repair|fix the|garden|plants?|water the|trash|garbage|bed|furniture|gas|electric|plumber|বাসা|বাড়ি|ঘর|রুম|গোছা|পরিষ্কার|কাপড়|ধোয়া|ধুতে|রান্না|রান্নাঘর|মেরামত|বাগান|গাছ|ময়লা|বিছানা|গ্যাস|মিস্ত্রি|পানির"),
    "people": ("মানুষ", "People", r"call|phone|ring up|text|message|whatsapp|visit|birthday|wedding|party|invite|friend|mother|mom|mum|father|dad|brother|sister|uncle|aunt|gift|wish|meet|কল|ফোন|মেসেজ|হোয়াটসঅ্যাপ|দেখা কর|জন্মদিন|বিয়ে|দাওয়াত|বন্ধু|মা\b|আম্মু|আম্মা|আব্বু|আব্বা|বাবা|ভাই|বোন|আপু|চাচা|মামা|খালা|উপহার|গিফট"),
    "health": ("শরীর", "Health", r"doctor|dentist|medicine|pills?|tablet|hospital|gym|exercise|workout|walk|run|sleep|water\b|drink|diet|check-?up|vaccine|pray(?:er)?|namaz|ডাক্তার|ওষুধ|ঔষধ|হাসপাতাল|ক্লিনিক|জিম|ব্যায়াম|হাঁট|দৌড়|ঘুম|পানি খা|পানি পান|টিকা|চেকআপ|নামাজ|নামায|দাঁত"),
    "money": ("টাকা আর কেনাকাটা", "Money and shopping", r"pay|bill|rent|bank|loan|fee|salary|tax|buy|shop|grocer|market|order|money|recharge|bkash|nagad|টাকা|বিল|ভাড়া|ব্যাংক|ঋণ|ফি\b|বেতন|ট্যাক্স|কিনতে|কেনা|কিনব|কিনে|বাজার|দোকান|অর্ডার|রিচার্জ|বিকাশ|নগদ"),
    "other": ("অন্যান্য", "Other", ""),
}
_LOOKS = {k: re.compile(_nfc(rf"(?i)(?<![\w\u0980-\u09ff])(?:{words})" if words else r"(?!)")) for k, (_, _, words) in GROUPS.items()}
_PLAIN = {_nfc(w) for w in "the a an to my of for and in on at with i me it is this that করতে করা করো হবে আমার একটা এই ওই সেই টা টি আর ও জন্য দিয়ে নিয়ে গিয়ে থেকে কথা মনে".split()}


def _kept() -> dict[str, Any]:
    try:
        kept = json.loads(FILE.read_text("utf-8"))
    except (OSError, ValueError):
        kept = {}
    return {"words": kept.get("words") or {}, "mine": kept.get("mine") or []}


def _save(kept: dict[str, Any]) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    new = FILE.with_suffix(".new")
    new.write_text(json.dumps(kept, ensure_ascii=False, indent=1), "utf-8")
    new.replace(FILE)


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[\w\u0980-\u09ff]{2,}", _nfc(text).casefold()) if w not in _PLAIN and not w.isdigit()}


def of(row: dict[str, Any]) -> str:
    """Where this belongs. What he has decided himself stays as he decided."""
    if row.get("group"):
        return row["group"]
    if row["kind"] in ("timer", "alarm"):
        return "time"
    text, votes = _nfc(row.get("text", "")), {}
    learned = _kept()["words"]
    for word in _words(text):
        for group, n in (learned.get(word) or {}).items():
            votes[group] = votes.get(group, 0) + n
    if votes:
        return max(votes, key=lambda g: votes[g])
    hits = {k: len(set(m.group(0).casefold() for m in look.finditer(text))) for k, look in _LOOKS.items()}
    best = max(hits, key=lambda k: hits[k])
    return best if hits[best] else "other"


def names() -> list[dict[str, str]]:
    return [{"id": k, "bn": bn, "en": en} for k, (bn, en, _) in GROUPS.items()] + [{"id": m, "bn": m, "en": m, "mine": "yes"} for m in _kept()["mine"]]


def named(word: str) -> str:
    """The place that he means with a name, or "" when there is none of that name."""
    want = re.sub(_nfc(r"(?:টার|টাতে|টায়|টা|ের|এর|তে|ে|র|য়)$"), "", _nfc(word).casefold().strip()) or word
    more = {"study": "পড়া পড়ালেখা পড়াশুনা reading studies", "home": "ঘর বাড়ি house", "people": "মানুষজন family পরিবার calls", "health": "স্বাস্থ্য body", "money": "টাকা কেনাকাটা shopping বাজার money", "other": "অন্য others misc", "time": "ঘড়ি clock timers", "work": "job কাজে অফিস office"}
    for one in names():
        all_ = {_nfc(one["bn"]).casefold(), one["en"].casefold(), one["id"].casefold(), *_nfc(more.get(one["id"], "")).split()}
        if any(want == a or _nfc(word).casefold().strip() == a or len(want) > 2 and a.startswith(want) and len(a) - len(want) < 3 for a in all_):
            return one["id"]
    return ""


def put(row: dict[str, Any], group: str) -> str:
    """He says where it belongs. A name that is not there yet becomes a new place. The words are kept for the next time."""
    name = " ".join(_nfc(group).split())[:28]
    known, kept = named(name), _kept()
    if not known:
        kept["mine"] = [*kept["mine"], name][-12:]
        known = name
    if row["kind"] in ("task", "reminder"):
        for word in _words(row.get("text", "")):
            tally = kept["words"].setdefault(word, {})
            for other in list(tally):
                if other != known:
                    tally[other] -= 1
                    if tally[other] <= 0:
                        del tally[other]
            tally[known] = min(9, tally.get(known, 0) + 2)
        kept["words"] = dict(list(kept["words"].items())[-1500:])
    _save(kept)
    return known


def drop(name: str, rows: list[dict[str, Any]]) -> bool:
    """One of his own places is taken away again. What lay in it is sorted anew."""
    kept = _kept()
    if name not in kept["mine"]:
        return False
    kept["mine"].remove(name)
    kept["words"] = {w: t for w, tally in kept["words"].items() if (t := {g: n for g, n in tally.items() if g != name})}
    _save(kept)
    for r in rows:
        if r.get("group") == name:
            r.pop("group")
    return True
