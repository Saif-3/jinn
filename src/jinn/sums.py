"""Small sums at once: “what is 17 times 23”, “২৪০০ টাকার ১৫ শতাংশ কত?”.

31 Dec 2026, in the great test on his laptop: a multiplication took nine seconds, because a brain had to be woken for it. A sum needs
none. Only sentences that are a sum and nothing else are taken; everything with a story in it goes on to the brain as before.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

from .tools import Files, ToolError, calculate

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_BN, _LATIN = "০১২৩৪৫৬৭৮৯", "0123456789"
_N = r"(\d+(?:\.\d+)?)"
_MONEY = _nfc(r"(?: ?(?:টাকা|taka|tk|dollars?|euros?|ডলার|৳|\$))?(?:র|য়|তে|থেকে|কে)?")
_ASK = _nfc(r"(?:what(?:'s| is| are)|how much is|calculate|compute|tell me|বলো|হিসাব করো|হিসেব করো)")
_END = _nfc(r"(?: ?(?:কত(?: হয়| হবে| টাকা)?|কতো|হয় কত|koto(?: hoy)?|equals?(?: what)?|=|বলো|করো|করলে কত(?: হয়)?|হিসাব করো))*")
_SIGN = [("*", r"times|into|multiplied by|multiply by|x|×|\*|গুণ(?:ন)?|গুন|ইন্টু|gun"), ("+", r"plus|and|added to|\+|যোগ|আর|প্লাস|jog"), ("-", r"minus|less|-|−|বিয়োগ|মাইনাস|biyog"), ("/", r"divided by|over|by|/|÷|ভাগ|vag")]


_KIND = _nfc(r"(?:ভ্যাট|ট্যাক্স|কর|ছাড়|ডিসকাউন্ট|vat|tax|discount)")
_VAT = re.compile(_nfc(rf"(?:what is |how much is |jinn |জিন )?(?:(?P<n1>\d+(?:\.\d+)?) ?(?:টাকা|taka|tk)?(?:র|য়)?(?: (?:ওপর|উপর|এ|with|plus))? (?P<p1>\d+(?:\.\d+)?) ?(?:%|percent|শতাংশ|পারসেন্ট|পার্সেন্ট) {_KIND}|(?P<p2>\d+(?:\.\d+)?) ?(?:%|percent|শতাংশ|পারসেন্ট|পার্সেন্ট) {_KIND} (?:on|of|for) (?P<n2>\d+(?:\.\d+)?)(?: ?(?:taka|tk|dollars?))?)(?: (?:কত|হবে|হয়|আর|মোট|সহ|দিলে|দিয়ে|যোগ|করলে|and|the|total|in all|altogether|what is|how much|বাদে|বাদ|দিতে))*"))


def _say(value: str, bengali: bool) -> str:
    return value.translate(str.maketrans(_LATIN, _BN)) if bengali else value


def expression(text: str) -> str:
    """The sum in a sentence, or "" when it is none."""
    line = " ".join(re.sub(r"[?।!]", " ", _nfc(text).casefold().translate(str.maketrans(_BN, _LATIN))).split()).rstrip(".")
    line = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", line)
    line = re.sub(rf"^(?:jinn |জিন |please )?(?:{_ASK} )?", "", line)
    line = re.sub(rf"{_END}$", "", line).strip()
    percent = _nfc(r"(?: ?%| percent| per cent| শতাংশ| পারসেন্ট| পার্সেন্ট| ভাগ)")
    for look, order in ((rf"{_N}{percent}(?: of| এর)? {_N}{_MONEY}", (1, 2)), (rf"{_N}{_MONEY}(?: এর)? {_N}{percent}", (2, 1))):
        if m := re.fullmatch(look, line):
            return f"{m[order[0]]} * {m[order[1]]} / 100"
    for sign, words in _SIGN:
        if m := re.fullmatch(rf"{_N}(?:{_nfc('কে|এর|র|থেকে| কে| থেকে| এর')})? ?(?:{_nfc(words)}) ?{_N}{_nfc('(?: দিয়ে(?: গুণ| ভাগ)?)?')}", line):
            return f"{m[1]} {sign} {m[2]}"
        if m := re.fullmatch(rf"{_N}(?:{_nfc('কে|র|থেকে| কে| থেকে| আর| ও')})? {_N}(?: {_nfc('দিয়ে')})? (?:{_nfc(words)})", line):
            return f"{m[1]} {sign} {m[2]}"
    return line if re.fullmatch(r"[\d.()+\-*/ ]{3,60}", line) and re.search(r"\d *[+\-*/] *\(?\d", line) and not re.search(r"\d-\d+-\d", line) else ""


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    line = " ".join(re.sub(r"[?।!,]", " ", _nfc(text).casefold().translate(str.maketrans(_BN, _LATIN)).replace(",", "")).split())
    if m := _VAT.fullmatch(line):
        base, part = (float(m["n1"]), float(m["p1"])) if m["n1"] else (float(m["n2"]), float(m["p2"]))
        vat, show = base * part / 100, lambda x: (lambda t: t.rstrip("0").rstrip(".") if "." in t else t)(f"{Decimal(str(round(x, 6))).quantize(Decimal('0.01'), ROUND_HALF_UP):,}")
        minus = bool(re.search(_nfc(r"ছাড়|ডিসকাউন্ট|discount"), line))
        whole = base - vat if minus else base + vat
        return "calculate", {"expression": f"{base:g} {'-' if minus else '+'} {base:g} * {part:g} / 100"}, (f"{'ছাড়' if minus else 'ভ্যাট'} {_say(show(vat), True)}, {'দিতে হবে' if minus else 'মোট'} {_say(show(whole), True)}।", f"The {'discount' if minus else 'tax'} is {show(vat)}, {'to pay' if minus else 'in all'} {show(whole)}.")
    if len(text) > 90 or not (what := expression(text)):
        return None
    try:
        answer = calculate(Files(), what).items[0].rpartition("= ")[2]
    except (ToolError, IndexError):
        return None
    return "calculate", {"expression": what}, (f"{_say(answer, True)}।", f"{answer}.")
