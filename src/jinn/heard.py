"""What the English ear wrote, brought back to what Saif surely said.

He speaks English with a Bangladeshi accent, and a short command gives a machine little to go by:
"find files called Jinn" came out as "fine fries called Ching". Two steps, both without a model:
words that are only wrong in one place ("K write"), and whole short commands that sound like one
that he really uses. A sentence that is not a command stays exactly as it was heard.
"""

from __future__ import annotations

import re

_NAME = r"(?:gene|jean|jeans|jane|jen|jenn|gin|jin|gina|chain|ching|chin|zinn|jeen|jinx|djinn|genie|G|J|CN)"
_WORDS = [
    (r"\b(?:fine|find|found|five|fight|fan|friend)(?: me)? (?:the )?(?:files?|fries|flies|five|scores|face|fights?|piles?)(?= (?:called|call|named|name|with|about)\b)", "find files"),
    # "Fine I is called sin", heard on 28 Dec 2026: two short sounds before "called" can only be "find files".
    (r"^(?:fine|find|found|five|fight),? (?:(?:i|eye|my|a|the|five)\W? ?(?:is|it's|its|his|eyes|ice|fails?|fires?)|i'?s|eyes|ice|isles?|aisles?|vials?) (?=(?:called|named) \w+\W*$)", "find files "),
    (r"(?<=find files )(?:called|named) (?:sin|sing|zin|shin|gym|jim|jing|king)(?=\W*$)", "called Jinn"),
    (rf"(?<=find files )(?:called|call|named|name) {_NAME}\b", "called Jinn"),
    (rf"^((?:hey|hi|hello|ok|okay|yo|listen)[, ]+){_NAME}\b", r"\1Jinn"),
    (rf"^{_NAME}(?=, )", "Jinn"),
    (rf"^(open|show|start|close|restart|minimi[sz]e) {_NAME}\b(?! \w+(?:'s|s)\b)", r"\1 Jinn"),
    (r"\bhand (?:jester|jesture|just your|gesture)s?\b", "hand gesture"),
    (r"^(?:hands?|and|hen) ?(?:jester|gestures?|just|setter|controls?|are|sister of) (on|off|of)\b\.?$", r"hand control \1"),
    (r"^(hand control) of$", r"\1 off"),
    (r"\bk[ -]?(?:write|right|rite|wright)\b", "KWrite"),
    (r"\b(next|previous|last|another|youtube) (shot|sort)(s?)\b", r"\1 short\3"),
    (r"\b(?:down ?loads?|downlodes?|down lord) (?:folder|holder|fodder)\b", "Downloads folder"),
    (r"\bsplid\b", "split"),
    (r"\bswap (up|down)\b", r"swipe \1"),
    (r"\b(?:short|shot|start) (?=(?:my |the )?(?:downloads?|documents?|desktop|pictures)\b)", "sort "),
    (r"\bG ?mail\b|\bgee mail\b", "Gmail"),
]
_WORDS = [(re.compile(a, re.I), b) for a, b in _WORDS]

# Commands as he says them. A short sentence that sounds nearly like one of these is meant as it.
COMMANDS = """open terminal|close terminal|open brave|close brave|close the window|minimize the window|maximize the window|full screen|exit full screen|next song|previous song|pause|play|pause the song|volume up|volume down|mute
swipe up|swipe down|next short|previous short|scroll down|scroll up|open youtube|open youtube shorts|refresh the page|go back|new tab|skip the ad
go to downloads|open downloads|open my downloads folder|open documents|open pictures|open videos|open music|open desktop|open screenshots|sort my downloads|sort the downloads folder|sort my documents|undo the sorting
hand control on|hand control off|where are we|show my space|show your mind|open the workbench|take a car apart|take a laptop apart|put it together|take it apart|show the report|open the manual
go home|go to the bench|open the bench|go to space|go to mind|open settings|open the web|open your eyes|close your eyes|turn on hands|turn off hands|show me my screenshots one by one|draw a 3d model of a car|draw a 3d model of a house|make a 3d model from a picture|another model|teach me the hand signs
what is on my screen|what can you see on my screen|what time is it|read my email|restart my laptop|lock the screen|turn off the laptop|find files called jinn""".replace("\n", "|").split("|")

_SOUNDS = [("tion", "xn"), ("ture", "xr"), ("ck", "k"), ("ph", "f"), ("sh", "x"), ("ch", "x"), ("th", "t"), ("wr", "r"), ("kn", "n"), ("gh", ""), ("qu", "kw"), ("ce", "se"), ("ci", "si"), ("ge", "je"), ("gi", "ji")]
_ALIKE = str.maketrans({"c": "k", "q": "k", "g": "k", "z": "s", "x": "s", "j": "s", "v": "f", "b": "p", "d": "t", "y": "", "h": "", "w": ""})


def sound(text: str) -> str:
    """How it sounds, roughly: consonants that his accent and the machine mix up become the same."""
    out = []
    for word in re.findall(r"[a-z']+", text.lower()):
        for a, b in _SOUNDS:
            word = word.replace(a, b)
        first, rest = word[:1], re.sub(r"[aeiou']", "", word[1:])
        key = (("a" if first in "aeiou" else first) + rest).translate(_ALIKE)
        out.append(re.sub(r"(.)\1+", r"\1", key))
    return " ".join(out)


def _steps(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        before, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (x != y))
    return row[-1]


def _likeness(a: str, b: str) -> float:
    return 1 - _steps(a, b) / max(len(a), len(b), 1)


_KEYS = [(c, sound(c)) for c in COMMANDS]
_FIND = sound("find files called")
_OWN = {w for c in COMMANDS for w in c.split()}


_AGAIN = re.compile(r"\b((?:\S+ ){0,5}?\S+?)(?:[ ,.]+\1\b){2,}", re.I)


def _once(text: str) -> str:
    """An ear that finds no words sometimes goes round in a circle: "It's a bit of a bit of a bit of a…"."""
    short = _AGAIN.sub(lambda m: m[1], text)
    return short if len(text) - len(short) > 12 else text  # "no no no" is really said


def mend(text: str, known: bool = False) -> str:
    """known: the words are a command already, then only names are put right."""
    fixed = text = _once(text)
    for pattern, better in _WORDS:
        fixed = pattern.sub(better, fixed)
    plain = re.sub(r"[^a-z ]", "", fixed.lower()).strip()
    words = plain.split()
    # "Find files called …" with any name after it: the first three words are judged by their sound alone.
    if plain.startswith("find files called"):
        return fixed
    if 4 <= len(words) <= 7 and not known:
        one, two, three = (sound(w) for w in words[:3])
        if one[:1] == "f" and two[:1] in ("f", "p") and three[:2] in ("kl", "kr") and _likeness(f"{one} {two} {three}", _FIND) >= 0.55:
            name = " ".join(fixed.rstrip(" .!?").split()[3:])
            return "find files called " + ("Jinn" if re.fullmatch(_NAME + "|jing|king|june", name, re.I) else name)
    if known or not 2 <= len(words) <= 6 or plain in COMMANDS or text.rstrip().endswith("?"):
        return fixed
    mine = sound(plain)
    # Both must agree: how it sounds, and how it is written. Only the sound made "I want you to do it" a command.
    # A word that is a command word itself was heard rightly: "documents" never becomes "downloads".
    sure = {w for w in words if len(w) > 3 and w in _OWN}
    fits = [k for k in _KEYS if sure <= set(k[0].split())]
    if not fits:
        return fixed
    best = max(fits, key=lambda k: _likeness(mine, k[1]) + 0.7 * _likeness(plain, k[0]))
    sounds, written = _likeness(mine, best[1]), _likeness(plain, best[0])
    if sounds >= 0.75 and written >= 0.66 and abs(len(best[0].split()) - len(words)) <= 1:
        return best[0]
    return fixed
