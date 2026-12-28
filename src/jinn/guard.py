"""What never leaves this computer, whatever brain answers.

On 28 Dec 2026 Saif decided: "everything except personal sensitive data may go online". So the screen, a file or the
output of a command may be read by an online brain, quick and with good eyes, unless something here says no: money,
passwords, codes, cards, identity papers, health, and what people write to him. When in doubt it stays here.
In Settings he can close this door again; then everything private stays here, as before.
"""

from __future__ import annotations

import re
import unicodedata

from .settings import SETTINGS

# Windows and files of this kind: closed by their name alone.
PLACE = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)private brows|incognito|inprivate|password|passwd|keepass|bitwarden|1password|authenticator|kwallet|\bwallet\b|polkit|\bbank(?:ing)?\b|bkash|nagad|\brocket\b.{0,12}(?:dbbl|mobile)|\bupay\b|paypal|payoneer|binance|"
        r"checkout|payment|\blog ?in\b|\bsign ?in\b|tor browser|whatsapp|messenger|telegram|\bsignal\b|\bimo\b|viber|gmail|outlook|thunderbird|\binbox\b|proton ?mail|"
        r"\.env\b|\.pem\b|\.key\b|id_rsa|id_ed25519|\.ssh\b|\.gnupg|\.kdbx?\b|credential|secret|\bnid\b|passport|birth.?certificate|bank.?statement|salary|payslip|medical|prescription|diagnos|"
        r"পাসওয়ার্ড|ব্যাংক|বিকাশ|নগদ|জাতীয় পরিচয়|পাসপোর্ট|জন্ম ?নিবন্ধন|প্রেসক্রিপশন",
    )
)
# Words and numbers that give something away, wherever they stand.
_GIVES = [
    ("a password", re.compile(r"(?i)\b(?:password|passwd|passphrase|passcode|pwd|pin(?: ?code)?)\b\s*(?:is\b|[:=])\s*\S{3,}|পাসওয়ার্ড\s*[:=হলো]+\s*\S{3,}")),
    ("a one-time code", re.compile(r"(?i)\b(?:otp|one[- ]time (?:code|password)|verification code|security code|2fa|cvv|cvc)\b.{0,40}?\b\d{3,8}\b|\b\d{4,8}\b.{0,30}\b(?:otp|verification code|is your .{0,20}code)\b|ওটিপি|কোডটি")),
    ("a key", re.compile(r"\b(?:sk-[\w-]{16,}|nvapi-[\w-]{16,}|AIza[\w-]{20,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|xox[abprs]-[\w-]{10,}|AKIA[A-Z0-9]{12,}|eyJ[\w-]{20,}\.[\w-]{10,})|-----BEGIN [A-Z ]*PRIVATE KEY|(?i:\b(?:api[_ -]?key|secret|token)\b\s*[:=]\s*[\w-]{12,})")),
    ("a recovery phrase", re.compile(r"(?i)\b(?:seed|recovery|secret) phrase\b")),
    ("an account number", re.compile(r"(?i)\b(?:account|a/c|acct|iban|routing)\b\s*(?:no|number|#|num)?\.?\s*[:#]?\s*[A-Z]{0,4}\d[\d -]{7,}")),
    ("a balance", re.compile(r"(?i)\b(?:available|current|account|total) balance\b|ব্যালেন্স")),
    ("an identity number", re.compile(r"(?i)\b(?:nid|national id|passport|ssn|social security|tin|birth registration)\b.{0,24}?\b[A-Z]{0,2}\d[\d -]{6,}")),
]
_LONG = re.compile(r"(?<![\d.])\d(?:[ -]?\d){12,18}(?![\d.])")
ALWAYS_HERE = {"recall", "remember", "forget", "notifications", "send_message"}  # what he told Jinn, and what others write to him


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


def place_of(result) -> str:
    """The names that belong to what a tool brought: its file, its command, the windows it was read in."""
    lines = result.text.split("\n")
    return " ".join([result.title, lines[0][:300], *result.items[:20], *(x for x in lines[1:] if x.startswith("── "))])


def may_go(text: str, place: str = "") -> bool:
    return bool(SETTINGS["share"]) and not why(text, place)
