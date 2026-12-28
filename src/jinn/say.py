"""Writes an answer the way it is said aloud: numbers, units, times and signs as words.

Bengali voices read "১৫.৩ GB" or "৫৪%" wrongly or not at all, so they get "পনেরো দশমিক তিন
জিবি" and "চুয়ান্ন শতাংশ". English voices know numbers but not every unit.
"""

from __future__ import annotations

import re
import unicodedata

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_ONES = _nfc(
    "শূন্য এক দুই তিন চার পাঁচ ছয় সাত আট নয় দশ এগারো বারো তেরো চৌদ্দ পনেরো ষোলো সতেরো আঠারো উনিশ "
    "বিশ একুশ বাইশ তেইশ চব্বিশ পঁচিশ ছাব্বিশ সাতাশ আটাশ ঊনত্রিশ ত্রিশ একত্রিশ বত্রিশ তেত্রিশ চৌত্রিশ পঁয়ত্রিশ ছত্রিশ সাঁইত্রিশ আটত্রিশ ঊনচল্লিশ "
    "চল্লিশ একচল্লিশ বিয়াল্লিশ তেতাল্লিশ চুয়াল্লিশ পঁয়তাল্লিশ ছেচল্লিশ সাতচল্লিশ আটচল্লিশ ঊনপঞ্চাশ পঞ্চাশ একান্ন বায়ান্ন তিপ্পান্ন চুয়ান্ন পঞ্চান্ন ছাপ্পান্ন সাতান্ন আটান্ন ঊনষাট "
    "ষাট একষট্টি বাষট্টি তেষট্টি চৌষট্টি পঁয়ষট্টি ছেষট্টি সাতষট্টি আটষট্টি ঊনসত্তর সত্তর একাত্তর বাহাত্তর তিয়াত্তর চুয়াত্তর পঁচাত্তর ছিয়াত্তর সাতাত্তর আটাত্তর ঊনআশি "
    "আশি একাশি বিরাশি তিরাশি চুরাশি পঁচাশি ছিয়াশি সাতাশি আটাশি ঊননব্বই নব্বই একানব্বই বিরানব্বই তিরানব্বই চুরানব্বই পঁচানব্বই ছিয়ানব্বই সাতানব্বই আটানব্বই নিরানব্বই"
).split()
assert len(_ONES) == 100
_ORDER = {"১ম": "প্রথম", "২য়": "দ্বিতীয়", "৩য়": "তৃতীয়", "৪র্থ": "চতুর্থ", "৫ম": "পঞ্চম", "৬ষ্ঠ": "ষষ্ঠ", "৭ম": "সপ্তম", "৮ম": "অষ্টম", "৯ম": "নবম", "১০ম": "দশম"}
_TO_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_TO_EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BN_UNITS = [  # after a number
    (r"%", "শতাংশ"), (r"°\s?C\b", "ডিগ্রি সেলসিয়াস"), (r"°\s?F\b", "ডিগ্রি ফারেনহাইট"), (r"°", "ডিগ্রি"),
    (r"TB\b", "টেরাবাইট"), (r"GB\b", "জিবি"), (r"MB\b", "এমবি"), (r"KB\b", "কেবি"), (r"GHz\b", "গিগাহার্টজ"), (r"Mbps\b", "এমবিপিএস"),
    (r"km/h\b", "কিলোমিটার প্রতি ঘণ্টা"), (r"km\b", "কিলোমিটার"), (r"cm\b", "সেন্টিমিটার"), (r"mm\b", "মিলিমিটার"), (r"kg\b", "কেজি"), (r"ms\b", "মিলিসেকেন্ড"),
    (r"m/s\b", "মিটার প্রতি সেকেন্ড"), (r"min\b", "মিনিট"), (r"h\b", "ঘণ্টা"), (r"sec\b|s\b", "সেকেন্ড"), (r"g\b", "গ্রাম"), (r"m\b", "মিটার"),
]  # fmt: skip
_EN_UNITS = [
    (r"%", " percent"), (r"°\s?C\b", " degrees"), (r"°\s?F\b", " degrees Fahrenheit"), (r"°", " degrees"),
    (r"TB\b", " terabytes"), (r"GB\b", " gigabytes"), (r"MB\b", " megabytes"), (r"KB\b", " kilobytes"), (r"GHz\b", " gigahertz"),
    (r"km/h\b", " kilometres an hour"), (r"km\b", " kilometres"), (r"kg\b", " kilograms"), (r"ms\b", " milliseconds"), (r"min\b", " minutes"),
]  # fmt: skip
# English words that come up all day, as Bengali speakers say them.
_LATIN = {
    "jinn": "জিন", "ram": "র‍্যাম", "cpu": "সিপিইউ", "gpu": "জিপিইউ", "gb": "জিবি", "mb": "এমবি", "ai": "এআই", "ok": "ওকে", "pdf": "পিডিএফ", "usb": "ইউএসবি",
    "html": "এইচটিএমএল", "css": "সিএসএস", "javascript": "জাভাস্ক্রিপ্ট", "python": "পাইথন", "linux": "লিনাক্স", "github": "গিটহাব", "youtube": "ইউটিউব",
    "whatsapp": "হোয়াটসঅ্যাপ", "facebook": "ফেসবুক", "google": "গুগল", "gmail": "জিমেইল", "brave": "ব্রেভ", "browser": "ব্রাউজার", "wifi": "ওয়াইফাই",
    "download": "ডাউনলোড", "downloads": "ডাউনলোডস", "document": "ডকুমেন্ট", "documents": "ডকুমেন্টস", "desktop": "ডেস্কটপ", "folder": "ফোল্ডার", "file": "ফাইল", "files": "ফাইল",
    "laptop": "ল্যাপটপ", "battery": "ব্যাটারি", "memory": "মেমোরি", "disk": "ডিস্ক", "swap": "সোয়াপ", "processor": "প্রসেসর", "screen": "স্ক্রিন", "tab": "ট্যাব", "app": "অ্যাপ",
    "txt": "টেক্সট", "terminal": "টার্মিনাল", "command": "কমান্ড", "code": "কোড", "website": "ওয়েবসাইট", "video": "ভিডিও", "password": "পাসওয়ার্ড", "captcha": "ক্যাপচা",
    "nemotron": "নিমোট্রন", "gemma": "জেমা", "n8n": "এন এইট এন", "docker": "ডকার", "api": "এপিআই", "email": "ইমেইল", "online": "অনলাইন", "offline": "অফলাইন",
}  # fmt: skip
_LATIN = {key: _nfc(value) for key, value in _LATIN.items()}
_LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz", _nfc("এ বি সি ডি ই এফ জি এইচ আই জে কে এল এম এন ও পি কিউ আর এস টি ইউ ভি ডাব্লিউ এক্স ওয়াই জেড").split()))


def bengali_number(value: int) -> str:
    if value < 100:
        return _ONES[value]
    for size, name in ((10_000_000, "কোটি"), (100_000, "লাখ"), (1000, "হাজার")):
        if value >= size:
            rest = value % size
            return f"{bengali_number(value // size)} {name}" + (f" {bengali_number(rest)}" if rest else "")
    rest = value % 100
    return f"{_ONES[value // 100]}শো" + (f" {_ONES[rest]}" if rest else "")


def _bengali_digits(match: re.Match) -> str:
    whole, part = match[1].replace(",", ""), match[2]
    if len(whole) > 1 and whole[0] == "0" or len(whole) > 9:  # a telephone number or a code
        said = " ".join(_ONES[int(d)] for d in whole)
    elif 1100 <= int(whole) <= 1999 and "," not in match[1] and not part:  # a year
        said = f"{_ONES[int(whole) // 100]}শো" + (f" {_ONES[int(whole) % 100]}" if int(whole) % 100 else "")
    else:
        said = bengali_number(int(whole))
    return said + (" দশমিক " + " ".join(_ONES[int(d)] for d in part) if part else "")


_EN_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_EN_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_EN_ORDER = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}
_MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def english_number(value: int) -> str:
    if value < 20:
        return _EN_ONES[value]
    if value < 100:
        return _EN_TENS[value // 10 - 2] + (f"-{_EN_ONES[value % 10]}" if value % 10 else "")
    for size, name in ((10**12, "trillion"), (10**9, "billion"), (10**6, "million"), (1000, "thousand")):
        if value >= size:
            return f"{english_number(value // size)} {name}" + (f" {english_number(value % size)}" if value % size else "")
    return f"{_EN_ONES[value // 100]} hundred" + (f" {english_number(value % 100)}" if value % 100 else "")


def _english_order(value: int) -> str:
    said = english_number(value)
    head, sign, last = said.rpartition("-") if "-" in said.split(" ")[-1] else said.rpartition(" ")
    last = _EN_ORDER.get(last) or (last[:-1] + "ieth" if last.endswith("y") else last + "th")
    return head + sign + last


def _english_year(value: int) -> str:
    high, low = divmod(value, 100)
    if 2000 <= value < 2010:
        return english_number(value)
    return english_number(high) + (" hundred" if not low else f" oh {_EN_ONES[low]}" if low < 10 else f" {english_number(low)}")


def _english_digits(match: re.Match) -> str:
    whole, parts = match[1], match[2]
    digits = whole.replace(",", "")
    if len(digits) > 1 and digits[0] == "0" or len(digits) > 12 or len(digits) > 7 and "," not in whole and not parts:  # a telephone number or a code
        return " ".join(_EN_ONES[int(d)] for d in digits)
    said = english_number(int(digits))
    if not parts:
        return said
    more = parts[1:].split(".")
    if len(more) > 1:  # a version: 3.14.10
        return " point ".join([said, *(english_number(int(x)) for x in more)])
    return f"{said} point " + " ".join(_EN_ONES[int(d)] for d in more[0])


def _english(text: str) -> str:
    """Every number in words. The voices guess at figures, and guess wrong: "265.7", "4:18 PM", "2026"."""

    def clock(match: re.Match) -> str:
        hour, minute, half = int(match[1]), int(match[2]), (match[3] or "").upper().replace(".", "")
        said = english_number(hour) + ("" if not minute and half else " o'clock" if not minute else f" oh {_EN_ONES[minute]}" if minute < 10 else f" {english_number(minute)}")
        return said + (f" {half[0]} M" if half else "")

    text = re.sub(r"\b([01]?\d|2[0-3]):([0-5]\d)(?::[0-5]\d)?(?:\s?([AaPp]\.[Mm]\.|[AaPp][Mm]\b))?", clock, text)
    text = re.sub(r"\b(\d{1,2})\s?([AaPp])(?:\.[Mm]\.|[Mm]\b)", lambda m: f"{english_number(int(m[1]))} {m[2].upper()} M", text)
    text = re.sub(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTHS})\b(?:,?\s+(\d{{4}}))?", lambda m: f"the {_english_order(int(m[1]))} of {m[2]}" + (f", {_english_year(int(m[3]))}" if m[3] else ""), text)
    text = re.sub(rf"\b({_MONTHS})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(\d{{4}}))?", lambda m: f"{m[1]} {_english_order(int(m[2]))}" + (f", {_english_year(int(m[3]))}" if m[3] else ""), text)
    text = re.sub(rf"(?i)\b(in|since|of|from|until|by|before|after|year|{_MONTHS})(,?\s+)((?:1[1-9]|20)\d\d)\b(?![.,]\d)", lambda m: m[1] + m[2] + _english_year(int(m[3])), text)
    text = re.sub(r"\$\s?(\d[\d,]*)\.(\d\d)(?!\d)(?! (?:million|billion|thousand))", lambda m: f"{m[1]} dollars" + (f" and {int(m[2])} cents" if int(m[2]) else ""), text)
    for sign, one, many in ((r"\$", "dollar", "dollars"), ("৳", "taka", "taka"), ("€", "euro", "euros"), ("£", "pound", "pounds"), ("₹", "rupee", "rupees")):
        text = re.sub(rf"{sign}\s?(\d[\d,]*(?:\.\d+)?)( (?:million|billion|thousand))?", lambda m: f"{m[1]}{m[2] or ''} {one if m[1] == '1' else many}", text)
    text = re.sub(r"\b(\d+)(?:st|nd|rd|th)\b", lambda m: _english_order(int(m[1])), text)
    text = re.sub(r"(?<=\d)\s?[-–]\s?(?=\d)", " to ", text)
    text = re.sub(r"\b(\d{1,3})/(\d{1,3})\b", r"\1 over \2", text)
    text = re.sub(r"(?<=[\w)])\s*\+\s*(?=[\w(])", " plus ", text)
    text = re.sub(r"(?<=[\w)])\s+[-−]\s*(?=[\w(])", " minus ", text)
    text = re.sub(r"\b(squared|cubed) ?[-−] ?(?=\w)", r"\1 minus ", text)
    text = re.sub(r"(?<=\d)\s*[×*]\s*(?=\d)", " times ", text)
    text = re.sub(r"(?<![\w.])[-−](?=\d|[a-z]\b)", "minus ", text)
    text = re.sub(r"(\d[\d,]*)((?:\.\d+)*)(?=[A-Za-z])", lambda m: f"{m[0]} ", text)  # 5x, 16GB
    return re.sub(r"(\d+(?:,\d{3})*)((?:\.\d+)*)", _english_digits, text)


def _plain(text: str) -> str:
    """Markdown and code taken out; each line of a list becomes a sentence."""
    text = re.sub(r"```.*?(?:```|$)", " ", text, flags=re.S)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(?:https?://|www\.)\S+", " ", text)
    text = re.sub(r"(?m)^\s*(?:[-*•▪]|\d{1,2}[.)])\s+", "", text)
    text = re.sub(r"[*_`#>|~]+", " ", text)
    end = "।" if re.search(r"[\u0980-\u09ff]", text) else "."
    text = re.sub(r"[ \t]*\n+\s*", lambda m: " " if m.start() and text[m.start() - 1] in ".!?।:,;" else f"{end} ", text.strip())
    text = re.sub(r"([.!?।])\s*[।.](?=\s|$)", r"\1", text)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\ufe0f]", "", text)
    return re.sub(r"\s+", " ", text).strip()


# What the signs of a formula are called.
_SIGNS = [
    (r"\\times|\\cdot", ("times", "গুণ")), (r"\\div", ("divided by", "ভাগ")), (r"\\pm", ("plus or minus", "প্লাস মাইনাস")), (r"\\leq?\b", ("is at most", "ছোট বা সমান")), (r"\\geq?\b", ("is at least", "বড় বা সমান")),
    (r"\\neq", ("is not", "সমান নয়")), (r"\\approx", ("is about", "প্রায় সমান")), (r"\\infty", ("infinity", "অসীম")), (r"\\int", ("the integral of", "ইন্টিগ্রাল")), (r"\\sum", ("the sum of", "যোগফল")), (r"\\to\b|\\rightarrow", ("to", "থেকে")),
]  # fmt: skip


def _formula(text: str, bengali: bool) -> str:
    """LaTeX in words: \\frac{a}{b} is "a over b", x^2 is "x squared"."""
    n = int(bengali)
    text = re.sub(r"\$\$|\\[()\[\]]|\\(?:left|right|displaystyle|,|;|!|quad)|\\(?:text|mathrm|mathbf|boxed)(?=\{)|(?<!\w)\$(?=[^\d])|(?<=\S)\$(?!\d)", " ", text)
    limits = r"_\{?([^{}^_\s]+)\}?\^\{?([^{}^_\s]+)\}?"
    text = re.sub(r"(\\int|\\sum)" + limits, r"\1 \2 থেকে \3 " if bengali else r"\1 from \2 to \3 of ", text).replace("the integral of from", "the integral from")
    for _ in range(4):  # from the inside out
        text = re.sub(r"\\d?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", rf" \1 {('over', 'ভাগ')[n]} \2 ", text)
        text = re.sub(r"\\sqrt\s*\{([^{}]*)\}", rf" {('the square root of', 'বর্গমূল')[n]} \1 ", text)
        text = re.sub(r"\^(?:\{2\}|2)(?!\d)", (" squared", " স্কয়ার")[n], text)
        text = re.sub(r"\^(?:\{([^{}]*)\}|(\w))", lambda m: f" {('to the power', 'টু দি পাওয়ার')[n]} {m[1] or m[2]} ", text)
        text = re.sub(r"_(?:\{([^{}]*)\}|(\w))", lambda m: f" {m[1] or m[2]} ", text)
    text = re.sub(r"[{}]", " ", text)
    for sign, said in _SIGNS:
        text = re.sub(sign, f" {said[n]} ", text)
    text = re.sub(r"\bof\s+from\b", "from", text)
    return re.sub(r"\\([A-Za-z]+)", r" \1 ", text)  # \\pi, \\alpha, \\sin are said as they are written


def aloud(text: str, language: str) -> str:
    if re.search(r"\\[a-zA-Z(\[]|\$\$|\w\^[\w{]", text):
        text = _formula(text, language == "bn")
    text = _plain(_nfc(text))
    text = re.sub(r"\s*[—–]\s*", ", ", text)
    if language != "bn":
        text = text.translate(_TO_EN)
        for unit, said in _EN_UNITS:
            text = re.sub(rf"(?<=\d)\s?(?:{unit})", said, text)
        text = re.sub(r"\b1 (percent|degree|gigabyte|megabyte|terabyte|kilometre|kilogram|minute)s\b", r"1 \1", text)
        text = _english(text)
        text = re.sub(r"(\S)/(\S)", r"\1 \2", text).replace("&", " and ").replace("=", " equals ")
        text = re.sub(r"(\w)\.(txt|py|html|css|js|pdf|md|json)\b", r"\1 dot \2", text)
        return re.sub(r"\s+", " ", text).strip()
    for short, said in _ORDER.items():
        text = re.sub(rf"(?<![০-৯]){_nfc(short)}(?![\u0980-\u09ff])", _nfc(said), text)
    text = re.sub(r"([০-৯0-9]{1,2}):([০-৯0-9]{2})(?!\d)", lambda m: f"{m[1]}টা" + (f" {m[2].lstrip('0০') or 0} মিনিট" if m[2].strip("0০") else ""), text)
    text = text.translate(_TO_EN)
    text = re.sub(r"৳\s?([\d.,]+)", r"\1 টাকা", text)
    text = re.sub(r"\$\s?([\d.,]+)", r"\1 ডলার", text)
    for unit, said in _BN_UNITS:
        text = re.sub(rf"(?<=\d)\s?(?:{unit})", f" {_nfc(said)}", text)
    text = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", " থেকে ", text)
    text = re.sub(r"(\d{1,2})(শে|ই|লা|রা|ঠা)(?![\u0980-\u09ff])", lambda m: {"1লা": "পহেলা", "2রা": "দোসরা", "3রা": "তেসরা", "4ঠা": "চৌঠা"}.get(m[0], _ONES[int(m[1])] + ("ই" if m[2] == "ই" else "ে")), text)
    text = re.sub(r"(?<=\d) ?\+ ?(?=\d)", " যোগ ", text)
    text = re.sub(r"(?<=\d) ?[×x*] ?(?=\d)", " গুণ ", text)
    text = re.sub(r" ?= ?", " সমান ", text)
    text = re.sub(r"(\d+(?:,\d{2,3})*)(?:\.(\d+))?", _bengali_digits, text)
    text = text.replace("&", " আর ").replace("%", " শতাংশ")
    text = re.sub(r"(\S)/(\S)", r"\1 \2", text)
    text = re.sub(r"(?<=[A-Za-z])\.(?=[A-Za-z])", " ডট ", text)

    def latin(match: re.Match) -> str:
        word = match[0]
        if known := _LATIN.get(word.lower()):
            return known
        if 1 < len(word) <= 5 and word.isupper() or len(word) == 1:
            return " ".join(_LETTERS[c] for c in word.lower())
        return word

    text = re.sub(r"[A-Za-z][A-Za-z0-9]*", latin, text)
    return re.sub(r"\s+", " ", _nfc(text)).strip()
