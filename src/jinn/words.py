"""Bangla, English and Bangla in Latin letters are one language here, and he can add words of his own.

"downloads e jao", "gaan ta bondho koro" and "ভলিউম কমাও" are wishes like any other. Three things help:
a list of the words people really type, a way to write Bangla in Latin letters (so that Jinn's own layer
can study every Bangla sentence in both scripts), and his own list: "when I say X I mean Y". That list
stays on this computer and can be seen and changed in the settings.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from typing import Any
from difflib import SequenceMatcher
from pathlib import Path

from .learning import DEFAULT_FOLDER
from .tools import TOOLS, Files, Result, Tool, ToolError

FILE = Path(os.environ.get("JINN_WORDS", DEFAULT_FOLDER / "words.json"))


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


# How people type it: the Bangla word, then its spellings.
_TYPED = """করো koro kor korো koren korun koiro|কর kor|করে kore|করতে korte|করবা korba|করবে korbe|করবো korbo|করেন koren|করুন korun|করছি korchi korsi|করেছি korechi korsi|দাও dao deo daw|দেন den|দিন din|দিও dio|দিয়ে diye die|দিবা diba|দেখাও dekhao dekhaw dekaw|দেখি dekhi|দেখো dekho|দেখ dekh|খোলো kholo khulo|খুলে khule|খুলো khulo|খুলুন khulun|বন্ধ bondho bondo bandho off|চালাও chalao chalaw|চালু chalu|থামাও thamao thamaw|থামো thamo|বাজাও bajao bajaw|শোনাও shonao shunao sonao|বাড়াও barao baraw|বাড়িয়ে bariye barie|কমাও komao komaw|কমিয়ে komiye komie|যাও jao jaw|চলো cholo|আনো ano|নাও nao naw|লেখো lekho|লিখো likho|লিখে likhe|বানাও banao banaw|তৈরি toiri tori|মুছে muche|মুছো mucho|সরাও shorao sorao|সরিয়ে shoriye soriye|সাজাও shajao sajao|সাজিয়ে shajiye sajiye|গুছিয়ে guchiye|গোছাও gochao|পাঠাও pathao pathaw|পাঠিয়ে pathiye|পড়ো poro|পড়ে pore|বলো bolo|বলেন bolen|খুঁজো khojo khujo|খুঁজে khuje|খোঁজো khojo|রাখো rakho|মনে mone|নিচে niche nice|নীচে niche|উপরে upore opore uporে|পরের porer|আগের ager|নতুন notun natun|আবার abar|এখন ekhon akhon|একটা ekta akta|একটু ektu aktu|আমার amar amr|আমাকে amake amk|আমি ami|তুমি tumi|আপনি apni|তোমার tomar tmr|তোমাকে tomake|এটা eta ata|এইটা eita aita|ওটা ota|কী ki|কি ki|কেন keno kno|কেমন kemon|কোথায় kothay kothai|কখন kokhon|কত koto|কয়টা koyta koita|বাজে baje|আছে ache ase|আছো acho aso|নাই nai|নেই nei|হবে hobe|হয়েছে hoyeche hoise|গান gaan gan|গানটা gaanta ganta|ভিডিও video bhidio|ছবি chobi sobi|ফাইল file fail|ফোল্ডার folder|ফোল্ডারে foldere|ডাউনলোড download|ডাউনলোডস downloads|ডকুমেন্ট document|ডেস্কটপ desktop|পিকচার picture|স্ক্রিন screen|স্ক্রিনে screene|ভলিউম volume|আওয়াজ awaj aowaj|সাউন্ড sound|ব্যাটারি battery|চার্জ charge|ল্যাপটপ laptop|পিসি pc|কম্পিউটার computer|রিস্টার্ট restart|শাটডাউন shutdown|লক lock|ঘড়ি ghori|সময় shomoy somoy|তারিখ tarikh|আজ aj aaj|আজকে ajke aajke|কাল kal|আগামীকাল agamikal|পেজ page|পেজটা pageta pejta|ট্যাব tab|রিফ্রেশ refresh|সার্চ search|গুগলে googlee|ইউটিউব youtube|ইউটিউবে youtubee|ফুল full|হাত hat haat|হাতের hater haater|ইশারা ishara|চোখ chokh|জিন jinn jin|বাড়ি bari|গাড়ি gari|গাড়িটা garita|ফোন phone|মোবাইল mobile|থেকে theke|জন্য jonno|দিকে dike|বড় boro|ছোট choto soto|সামনে shamne samne|পেছনে pechone|পিছনে pichone|পাশে pashe|ভেতরে bhitore vitore|ঠিক thik|হ্যাঁ ha hae haa|না na|আচ্ছা accha acha|তারপর tarpor|এবং ebong|আর ar|সব shob sob|সবগুলো shobgulo sobgulo|গুলো gulo|মেসেজ message|ইমেইল email|মেইল mail|স্ক্রল scroll|ক্লিক click|বাটন button|বাটনে buttone|মিউট mute|ঘোরাও ghorao ghurao|আলাদা alada|জোড়া jora|লাগাও lagao|ব্রাউজার browser|ওয়েবসাইট website|খবর khobor|আবহাওয়া abohawa|কাজ kaj|সাহায্য shahajjo sahajjo|বুঝি bujhi|বুঝাও bujhao|শিখাও shikhao sikhao|লাগবে lagbe|চাই chai|পারো paro|পারবা parba"""
_BN: dict[str, str] = {}
for _row in _TYPED.split("|"):
    _word, *_ways = _row.split()
    for _way in _ways:
        _BN.setdefault(_way, _nfc(_word))
# English words that are also a Bangla word in Latin letters: only a neighbour that is surely Bangla makes them Bangla.
_BOTH = {"kor", "den", "din", "off", "niche", "nice", "bari", "gan", "ota", "aj", "kal", "hat", "ha", "na", "ar", "file", "fail", "folder", "video", "download", "downloads", "document", "desktop", "picture", "screen", "volume", "sound", "battery", "charge", "laptop", "pc", "computer", "restart", "shutdown", "lock", "page", "tab", "refresh", "search", "youtube", "full", "jinn", "jin", "phone", "mobile", "message", "email", "mail", "scroll", "click", "button", "mute", "browser", "website", "ase", "die", "tori", "ami", "nei", "bolo", "mone", "paro", "sob"}
_ENDS = [("er", "ের"), ("e", "-এ"), ("te", "তে"), ("ta", "টা"), ("ke", "কে"), ("gulo", "গুলো")]


def _word(typed: str) -> str:
    """The Bangla word for one typed word, also with an ending; or nothing."""
    if typed in _BN:
        return _BN[typed]
    for end, bangla in _ENDS:
        if typed.endswith(end) and len(typed) > len(end) + 2 and (root := _BN.get(typed[: -len(end)])):
            return root + bangla.removeprefix("-") if bangla != "-এ" else root + "ে"
    return ""


def own_letters(value: Any, asked: str = "") -> Any:
    """Bangla written with the letters of a neighbour goes back into Bangla. The online brain wrote “ਡੈਸਕਟਪ; ਡਾਕੂਮੈਂਟਸ” for ডেস্কটপ and
    ডকুমেন্টস (30 Dec 2026), and no window has such a name. The Indic alphabets stand in the same order in Unicode, so each letter
    has its place. What he wrote himself in such letters stays."""
    if isinstance(value, dict):
        return {k: own_letters(v, asked) for k, v in value.items()}
    if isinstance(value, list):
        return [own_letters(v, asked) for v in value]
    if not isinstance(value, str) or not re.search(r"[\u0901-\u0963\u0a01-\u0a74]", value) or re.search(r"[\u0901-\u0963\u0a01-\u0a74]", asked):
        return value
    signs = {"\u0a70": "ং", "\u0a71": "", "\u0935": "ব", "\u0a35": "ব", "\u0933": "ল", "\u0a33": "ল"}
    his = {bones(w): w for w in re.findall(r"[\u0980-\u09ff]+", _nfc(asked)) if len(bones(w)) > 2}
    back = "".join(signs.get(c) if c in signs else (n if unicodedata.name(n := chr(0x0980 + (ord(c) - 0x0900) % 0x80), "") else "") if "\u0901" <= c <= "\u0963" or "\u0a01" <= c <= "\u0a74" else c for c in unicodedata.normalize("NFD", value))
    return re.sub(r"[\u0980-\u09ff]+", lambda m: his.get(bones(m[0]), m[0]), _nfc(back))  # and best of all: as he wrote it himself


def bones(word: str) -> str:
    """The consonants of a word, the same for both ways of writing it: রিপোর্ট and report."""
    text = latin(word) if re.search(r"[\u0980-\u09ff]", word) else word
    text = text.casefold().replace("chr", "kr").replace("ng", "n").replace("ph", "f").replace("ck", "k").replace("sh", "s").replace("ch", "s")
    return re.sub(r"[aeiouyhw]", "", text.translate(str.maketrans("czqvj", "kskbs"))) or text


_TAILS = re.compile(_nfc(r"(?:টাতে|টায়|টাকে|টার|গুলো|টা|টি|তে|কে|ের|এর|য়)$"))
_KIND = re.compile(_nfc(r"^(?:প্রোফাইল|অ্যাকাউন্ট|বাটন|বোতাম|আইকন|ট্যাব|মেনু|লিংক|লিঙ্ক|অপশন)(?:ে|টা|টায়|টাতে|টি|ের)?$"))


def _heard(word: str) -> str:
    """How a word sounds, in its consonants: নেক্সট and next, ক্যান্সেল and cancel."""
    if re.search(r"[\u0980-\u09ff]", word):
        word = latin(_nfc(word).replace(_nfc("অ্যা"), _nfc("আ")).replace(_nfc("্য"), ""))
    word = word.casefold()
    for wrong, right in ((r"x", "ks"), (r"c(?=[eiy])", "s"), (r"ght", "t"), (r"gn(?=$|e?d$|s$)", "n"), (r"^kn", "n"), (r"ph", "f"), (r"ck", "k"), (r"sh|ch", "s"), (r"th", "t"), (r"bh|v", "b"), (r"ng", "n"), (r"[cq]", "k"), (r"z|j", "s"), (r"(?<=[bdgkpt])h", "")):
        word = re.sub(wrong, right, word)
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[aeiouyhw]", "", word)) or word


def alike(his: str, there: str) -> float:
    """“পার্সোনাল” and “Personal”, “সাবস্ক্রাইব” and “Subscribe”: a name said in Bangla that stands on the screen in English. 0 to 1.
    Only for words in Bangla letters against words in Latin ones; the consonants have to be the same, one by one."""
    if re.search(r"[A-Za-z]", his) or re.search(r"[\u0980-\u09ff]", there):
        return 0.0
    theirs, all_ = re.findall(r"[a-z]+", there.casefold()), re.findall(r"[\u0980-\u09ff]+", _nfc(his))
    best = 0.0
    for words_ in (all_, [w for w in all_ if not _KIND.match(w)]):  # “the personal profile”: there stands only “Personal”
        said, have = [_heard(_TAILS.sub("", w) or w) for w in words_], [_heard(w) for w in theirs]
        if not said or not have:
            continue
        if said == have:
            close = SequenceMatcher(None, latin("".join(words_)), "".join(theirs)).ratio()
            best = max(best, 0.95 if len("".join(said)) > 2 else 0.68 + 0.2 * close if len("".join(said)) == 2 and close > 0.5 else 0)
        elif max(map(len, said)) > 2 and len(have) < len(said) + 5 and all(any(s == h or len(s) > 3 and len(h) > 3 and (s in h or h in s) and abs(len(s) - len(h)) < 2 for h in have) for s in said):
            best = max(best, 0.86 - max(0, min(0.12, 0.03 * (len(have) - len(said)))))
    return best


def banglish(text: str) -> str:
    """The same sentence in Bangla script when it is Bangla in Latin letters, else nothing."""
    if re.search(r"[\u0980-\u09ff]", text):
        return ""
    parts = re.findall(r"[A-Za-z']+|\d+[A-Za-z]*|[^\sA-Za-z\d]+", text.lower())
    words = [p for p in parts if p[0].isalpha() and p not in ("e", "r", "ta", "te", "ke", "er")]  # endings that are typed apart
    sure = sum(bool(_word(w)) and w not in _BOTH for w in words)
    known = sum(bool(_word(w)) for w in words)
    if not words or not sure or sure < 2 and len(words) > 4 or known / len(words) < 0.5:
        return ""
    out = []
    for p in parts:
        if p == "e" and out:  # "downloads e jao"
            out[-1] += "-এ" if re.search(r"[a-z]$", out[-1]) else "ে"
        elif p in ("r", "ta", "te", "ke", "er") and out:
            out[-1] += {"r": "র", "ta": "টা", "te": "তে", "ke": "কে", "er": "ের"}[p]
        else:
            out.append(_word(p) or p if p[0].isalpha() else p)
    return _nfc(" ".join(out))


# ── Bangla written in Latin letters, as people type it ────────────────────

_CONS = {"ক": "k", "খ": "kh", "গ": "g", "ঘ": "gh", "ঙ": "ng", "চ": "ch", "ছ": "ch", "জ": "j", "ঝ": "jh", "ঞ": "n", "ট": "t", "ঠ": "th", "ড": "d", "ঢ": "dh", "ণ": "n", "ত": "t", "থ": "th", "দ": "d", "ধ": "dh", "ন": "n", "প": "p", "ফ": "f", "ব": "b", "ভ": "bh", "ম": "m", "য": "j", "র": "r", "ল": "l", "শ": "sh", "ষ": "sh", "স": "s", "হ": "h", "ড়": "r", "ঢ়": "r", "য়": "y", "ৎ": "t"}
_SIGNS = {"া": "a", "ি": "i", "ী": "i", "ু": "u", "ূ": "u", "ৃ": "ri", "ে": "e", "ৈ": "oi", "ো": "o", "ৌ": "ou"}
_VOWELS = {"অ": "o", "আ": "a", "ই": "i", "ঈ": "i", "উ": "u", "ঊ": "u", "ঋ": "ri", "এ": "e", "ঐ": "oi", "ও": "o", "ঔ": "ou"}
_OTHERS = {"ং": "ng", "ঃ": "", "ঁ": "", "।": ".", **{chr(0x09E6 + n): str(n) for n in range(10)}}
_BACK = {}
for _typed, _bangla in _BN.items():
    _BACK.setdefault(_bangla, _typed)


def latin(text: str) -> str:
    """করো → koro. Not exact science: the way it is typed in a chat."""
    text = _nfc(text).replace("ড়", "ড়").replace("ঢ়", "ঢ়").replace("য়", "য়")
    text = _nfc(text)
    out = []
    for word in re.split(r"([\u0980-\u09ff]+)", text):
        if not re.match(r"[\u0980-\u09ff]", word):
            out.append(word)
        elif word in _BACK:
            out.append(_BACK[word])
        else:
            out.append(_one(word))
    return "".join(out)


def _one(word: str) -> str:
    letters, out, i = list(word), "", 0
    while i < len(letters):
        c, after = letters[i], letters[i + 1] if i + 1 < len(letters) else ""
        if after == "\u09bc":  # a letter with its dot written apart
            c, after = c + after, letters[i + 2] if i + 2 < len(letters) else ""
            i += 1
        c = _nfc(c)
        consonant = _CONS.get(c) or {"ড\u09bc": "r", "ঢ\u09bc": "r", "য\u09bc": "y"}.get(c)
        if consonant:
            out += consonant
            if after in _SIGNS:
                out += _SIGNS[after]
                i += 1
            elif after == "্":
                i += 1
            elif i + 1 < len(letters):  # the vowel that is spoken but not written, not at the end of a word
                out += "o"
        else:
            out += _VOWELS.get(c) or _SIGNS.get(c) or _OTHERS.get(c, "")
        i += 1
    return out


# ── His own words ─────────────────────────────────────────────────────────

_kept: dict = {"seen": None, "rows": []}


def rows() -> list[dict]:
    try:
        seen = FILE.stat().st_mtime_ns
    except OSError:
        return []
    if seen != _kept["seen"]:
        try:
            _kept.update(seen=seen, rows=[r for r in json.loads(FILE.read_text("utf-8")) if r.get("said") and r.get("means")])
        except ValueError:
            _kept.update(seen=seen, rows=[])
    return _kept["rows"]


def _save(all_: list[dict]) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = FILE.with_suffix(".new")
    draft.write_text(json.dumps(all_, ensure_ascii=False, indent=1), "utf-8")
    draft.replace(FILE)


def learn(said: str, means: str) -> dict:
    said, means = (" ".join(_nfc(x).split()).strip(" .,!?।\"'“”")[:80] for x in (said, means))
    if len(said) < 2 or not means or said.casefold() == means.casefold():
        raise ValueError("Two different words are needed: what you say, and what it means")
    one = {"said": said, "means": means, "time": int(time.time())}
    _save([r for r in rows() if r["said"].casefold() != said.casefold()] + [one])
    return one


def drop(said: str) -> None:
    _save([r for r in rows() if r["said"] != said])


def mend(text: str) -> str:
    """His own list, put into what was heard or typed. Whole words only."""
    text = _nfc(text)
    for row in sorted(rows(), key=lambda r: -len(r["said"])):
        text = re.sub(rf"(?<![\w\u0980-\u09ff]){re.escape(row['said'])}(?![\w\u0980-\u09ff])", lambda _: row["means"], text, flags=re.I)
    return text


_TEACH = [
    re.compile(_nfc(r"(?i)^(?:from now on |jinn,? )?when(?:ever)? i say [\"“']?(.{2,60}?)[\"”']?,? (?:i|it|you should|that) (?:mean|means|understand)s? (?:is )?[\"“']?(.{1,60}?)[\"”']?[.!]?$")),
    re.compile(_nfc(r"^(?:এখন থেকে |জিন,? )?(?:আমি )?[\"“']?(.{2,60}?)[\"”']? বললে,? (?:তুমি |সেটা |মানে |ওটা )*(?:বুঝবা |বুঝবে |ধরবা )?[\"“']?(.{1,60}?)[\"”']?(?: বুঝবা| বুঝবে| বুঝবেন| বুঝে নিবা| ধরবা)?[।.!]?$")),
]


def taught(text: str) -> tuple[str, str] | None:
    """“When I say laptob I mean laptop.”"""
    text = " ".join(_nfc(text).split())
    if len(text) > 170 or re.search(r"\?|কেন|কী হবে", text):
        return None
    if found := _TEACH[0].match(text):
        return found[1], found[2]
    if (found := _TEACH[1].match(text)) and re.search(r"বুঝ|মানে|ধরবা", text):
        return found[1], found[2]
    return None


def learn_word(files: Files, said: str, means: str) -> Result:
    if " ".join(_nfc(said).casefold().split()) == " ".join(_nfc(means).casefold().split()):  # known so well that it was already read as what it means
        return Result(f"He has taught this before: it is understood as “{means}”.", title="Known already", items=[means])
    try:
        one = learn(said, means)
    except ValueError as exc:
        raise ToolError(str(exc)) from None
    text = f"From now on “{one['said']}” means “{one['means']}”."
    return Result(text, "The word is learned.", "Learned a word", [f"{one['said']} → {one['means']}"])


TOOLS["learn_word"] = Tool("learn_word", "Learn a word of his: when he says or types this, he means that. Only when he explains a word, a name or how something is misheard", {"said": "what he says, or how it is misheard", "means": "what he means by it"}, learn_word, "Learning the word")
