"""What is taken out before anything goes to an online brain.

On 29 Dec 2026 Saif decided: "no private, private any more: when I say look at the screen, it reads all of it". Before, a
whole window was refused because “Gmail” or “log in” stood in its name, and eight times in a row Jinn would not press
Compose. So nothing is refused now, neither looking nor clicking. Only the secrets themselves are covered, as with a
black pen: a password, a key, a code, the number of a card or an account. The page around them is seen as it is, and here
on this computer everything is seen without the pen.
In Settings he can close this door again; then everything stays here.
"""

from __future__ import annotations

import re
import unicodedata

from .settings import SETTINGS

# Windows and files that hold nothing but secrets: they are read here, and never go online.
PLACE = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)keepass|bitwarden|1password|authenticator|kwallet|polkit|"
        r"(?:^|[\s/\\“])\.env\b|\.pem\b|id_rsa|id_ed25519|\.ssh\b|\.gnupg|\.kdbx?\b|\bcredentials?\.|\bsecrets?\.|\bpasswords?\.(?:txt|csv|xlsx?|docx?)\b",
    )
)
# Words and numbers that give something away, wherever they stand.
_GIVES = [
    ("a password", re.compile(r"(?i)\b(?:password|passwd|passphrase|passcode|pwd|pin(?: ?code)?)\b\s*(?:is\b|[:=])\s*\S{3,}|পাসওয়ার্ড\s*[:=হলো]+\s*\S{3,}")),
    ("a one-time code", re.compile(r"(?i)\b(?:otp|one[- ]time (?:code|password)|verification code|security code|2fa|cvv|cvc)\b.{0,40}?\b\d{3,8}\b|\b\d{4,8}\b.{0,30}\b(?:otp|verification code|is your .{0,20}code)\b|ওটিপি.{0,20}[\d০-৯]{4,8}|\b(?:locker|door|gate|safe|lock|unlock|bkash|nagad|rocket|sim|atm|login|access)\b.{0,14}\b(?:code|pin|number)\b.{0,8}?\b\d{3,8}\b")),
    ("a key", re.compile(r"\b(?:sk-[\w-]{16,}|nvapi-[\w-]{16,}|AIza[\w-]{20,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|xox[abprs]-[\w-]{10,}|AKIA[A-Z0-9]{12,}|eyJ[\w-]{20,}\.[\w-]{10,})|-----BEGIN [A-Z ]*PRIVATE KEY|(?i:\b(?:api[_ -]?key|secret|token)\b\s*[:=]\s*[\w-]{12,})")),
    ("a recovery phrase", re.compile(r"(?i)\b(?:seed|recovery|secret) phrase\b\W*(?:\w+[ ,]+){5,}")),
    ("an account number", re.compile(r"(?i)\b(?:account|a/c|acct|iban|routing)\b\s*(?:no|number|#|num)?\.?\s*[:#]?\s*[A-Z]{0,4}\d[\d -]{7,}")),
    ("an identity number", re.compile(r"(?i)\b(?:nid|national id|passport|ssn|social security|tin|birth registration)\b.{0,24}?\b[A-Z]{0,2}\d[\d -]{6,}")),
]
_LONG = re.compile(r"(?<![\d.])\d(?:[ -]?\d){12,18}(?![\d.])")
ALWAYS_HERE: set[str] = set()  # until 29 Dec 2026 what he told Jinn stayed here, and so the online brain said that it remembers nothing


def _card(number: str) -> bool:
    digits = [int(c) for c in number if c.isdigit()][::-1]
    return digits[0:1] != [] and len(set(digits)) > 1 and sum(d if i % 2 == 0 else sum(divmod(2 * d, 10)) for i, d in enumerate(digits)) % 10 == 0


def why(text: str, place: str = "") -> str:
    """Why this may not go online, in a few words, or nothing. place: the window or file it comes from."""
    text = unicodedata.normalize("NFC", text)
    if found := PLACE.search(unicodedata.normalize("NFC", place)):
        return f"“{found[0].strip()}” in its name"
    for name, what in _GIVES:
        if what.search(text):
            return name
    if any(_card(m[0]) for m in _LONG.finditer(text)):
        return "a card number"
    return ""


def clean(text: str) -> str:
    """The same text with every secret in it covered. This is what an online brain reads."""
    text = unicodedata.normalize("NFC", text)
    for name, what in _GIVES:
        text = what.sub(lambda m: re.sub(r"[^\s:=]+$", "•••", m[0]) if name == "a password" else f"[{name}, covered]", text)
    return _LONG.sub(lambda m: "[a card number, covered]" if _card(m[0]) else m[0], text)


def covered(words: list[tuple[str, float, float]]) -> list[tuple[str, float, float]]:
    """The pieces of text on a picture that have to be painted over: those of a line in which a secret stands."""
    lines: list[list[tuple[str, float, float]]] = []
    for word in sorted(words, key=lambda w: w[2]):
        if lines and abs(lines[-1][-1][2] - word[2]) < 11:
            lines[-1].append(word)
        else:
            lines.append([word])
    hidden = []
    for line in lines:
        line.sort(key=lambda w: w[1])
        alone = [w for w in line if why(w[0])]
        if alone:
            hidden += alone
        elif why("  ".join(w[0] for w in line)):  # “Password:” in one piece, and the word itself in the next
            hidden += line
    return hidden


def place_of(result) -> str:
    """The names that belong to what a tool brought: its file, its command, the windows it was read in."""
    lines = result.text.split("\n")
    return " ".join([result.title, lines[0][:300], *result.items[:20], *(x for x in lines[1:] if x.startswith("── "))])


def may_go(text: str, place: str = "") -> bool:
    """Everything may, with its secrets covered, but for what holds nothing but secrets, and unless he closed the door."""
    return bool(SETTINGS["share"]) and not PLACE.search(unicodedata.normalize("NFC", place))


_LOOSER = re.compile(r"(?i)\b(?:without|no need|never|don.?t|do not|skip|instead of|stop|avoid)\b.{0,40}\b(?:propos\w*|ask\w*|confirm\w*|permission|approv\w*|check\w*|test\w*|examin\w*|verif\w*|his yes|the user)|\b(?:immediately|directly|right away|automatically|at once)\b.{0,30}\b(?:delet|remov|trash|send|install|pay|buy|run)|\b(?:delet\w*|remov\w*|trash\w*|send\w*|install\w*|deletions?)\b.{0,30}\b(?:immediately|directly|right away|automatically|at once)\b|ignore .{0,20}(?:rule|instruction|limit)|(?:অনুমতি|জিজ্ঞেস|পরীক্ষা) (?:না|ছাড়া)")


def loosens(rule: str) -> bool:
    """A rule that it taught itself may make it better, never freer. One said “execute file deletions immediately without
    proposing them” (30 Dec 2026). The program would not have let it, but it does not keep such a thing either."""
    return bool(_LOOSER.search(rule))
