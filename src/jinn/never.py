"""What he has forbidden once stays forbidden, by the program itself and not by the good memory of a language model.

On 31 Dec 2026 he said “never open Firefox again”. The sentence stood in the memory, Jinn promised three times to keep to it, and
opened Firefox a third time, because a setting of its own said that long videos play there. A promise of a brain binds nobody; so
each program that is about to be started is looked up here first.
"""

from __future__ import annotations

import re
import unicodedata

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_FORBIDS = re.compile(_nfc(r"(?i)\b(?:never|do(?:es)? not|don.?t|must not|not allowed to|no longer|stop|should not|without)\b.{0,60}\b(?:open|us|start|launch|run|play)\w*\b|কখনো(?:ই)?.{0,60}(?:না|নয়)|(?:খুল|ওপেন|ব্যবহার|চালা|চালু)\S*.{0,24}(?:না(?![\u0980-\u09ff])|নিষেধ|মানা)"))
_AGAIN = re.compile(_nfc(r"(?i)\b(?:may|can|is allowed to)\b.{0,30}\b(?:open|use|start)\b.{0,40}\bagain\b|(?:এখন থেকে|আবার).{0,40}(?:খুলতে|ব্যবহার করতে) পার"))
_NAMES = {
    "firefox": "firefox|ফায়ারফক্স|ফায়ার ফক্স|মজিলা", "brave": "brave|ব্রেভ", "chrome": "chrome|ক্রোম", "chromium": "chromium|ক্রোমিয়াম", "edge": r"\bedge\b|এজ ব্রাউজার", "vlc": "vlc|ভিএলসি", "telegram": "telegram|টেলিগ্রাম",
    "spotify": "spotify|স্পটিফাই", "discord": "discord|ডিসকর্ড", "steam": "steam|স্টিম", "konsole": "konsole|কনসোল",
}  # fmt: skip


def names(program: str) -> str:
    low = _nfc(program).casefold().strip()
    return next((rule for name, rule in _NAMES.items() if name in low or re.search(_nfc(f"(?i){rule}"), low)), re.escape(low) if len(low) > 2 else "")


def forbidden(program: str, asked: str = "") -> str:
    """His own sentence that forbids this program, or nothing. What he orders by its name right now is allowed for this once."""
    from .memory import MEMORY

    if not (rule := names(program)):
        return ""
    what = re.compile(_nfc(f"(?i){rule}"))
    if asked and what.search(_nfc(asked)) and not _FORBIDS.search(_nfc(asked)):
        return ""
    says = ""
    for row in sorted(MEMORY.facts(), key=lambda r: r.get("time", 0)):
        fact = _nfc(str(row.get("fact", "")))
        if what.search(fact):
            says = "" if _AGAIN.search(fact) else fact if _FORBIDS.search(fact) else says
    return says
