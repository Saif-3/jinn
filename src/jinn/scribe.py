"""The code while it is being written, for a small window that he can put away.

30 Dec 2026, Saif: “While it writes Python code, show in a small window what it writes, beautifully. I can take it away from the
front, and the work goes on. When it is finished, show me with a meaningful animation that it is complete; when it fails in the
middle, show me the error in a meaningful way, and report it.”

What is shown is what is really there: the letters as they come from the brain, the check that really runs, the line at which
Python really stopped. The page (scribe.js) only draws it. Without a page nobody waits for anything here.
"""

from __future__ import annotations

import re
import time
import uuid
from contextvars import ContextVar
from typing import Any

from . import guard
from .tools import TELL

NOW: ContextVar[Any] = ContextVar("jinn_scribe", default=None)
EVERY = 0.09  # seconds between two pieces: the page writes them evenly

# What a man who does not know Python understands by it.
_PLAIN = [
    (r"SyntaxError|cannot be read by Python|IndentationError", "a slip in the writing, like a missing bracket", "লেখায় একটা ভুল, যেমন একটা ব্র্যাকেট বাদ পড়েছে"),
    (r"NameError|is not defined", "it uses a name that was never given", "এমন একটা নাম ব্যবহার করেছে যেটা আগে ঠিক করা হয়নি"),
    (r"KeyError", "it looked for an entry that is not there", "এমন একটা তথ্য খুঁজেছে যেটা সেখানে নেই"),
    (r"IndexError", "it wanted one more than there are", "যত আছে তার চেয়ে একটা বেশি চেয়েছে"),
    (r"TypeError", "it mixed two kinds of things, like a word and a number", "দুই রকম জিনিস মিশিয়ে ফেলেছে, যেমন লেখা আর সংখ্যা"),
    (r"ValueError", "a value was not what it expected", "একটা মান যেমন ভেবেছিল তেমন ছিল না"),
    (r"ZeroDivisionError", "it divided by zero", "শূন্য দিয়ে ভাগ করতে গেছে"),
    (r"AttributeError", "it asked a thing for something it does not have", "জিনিসটার কাছে এমন কিছু চেয়েছে যেটা তার নেই"),
    (r"ModuleNotFoundError|ImportError|No module named", "a library that it needs is not on this computer", "যে লাইব্রেরি দরকার সেটা এই কম্পিউটারে নেই"),
    (r"FileNotFoundError|No such file", "a file that it needs is not there", "যে ফাইল দরকার সেটা সেখানে নেই"),
    (r"AssertionError|own check|proves nothing|check\(\)", "its own test came to another result", "নিজের পরীক্ষায় অন্য ফল এসেছে"),
    (r"Timeout|too long|time ran out|took more", "it ran too long, so it was stopped", "অনেক বেশি সময় নিচ্ছিল, তাই থামানো হয়েছে"),
    (r"MemoryError", "it needed too much memory", "অনেক বেশি মেমোরি লাগছিল"),
    (r"examined|objects|does not do what he asked", "somebody who looked at the result says it is not what you wanted", "ফল দেখে আরেকজন বলেছে এটা আপনার চাওয়া জিনিস না"),
]


def plain(error: str) -> tuple[str, str]:
    """The mistake in everyday words, in English and in Bangla."""
    for rule, en, bn in _PLAIN:
        if re.search(rule, error, re.I):
            return en, bn
    return "", ""


def line_of(error: str, code: str) -> int:
    """The line of the program at which it stopped, or 0. The last one named in a traceback is where it really happened."""
    lines = [int(n) for n in re.findall(r"\bline (\d+)", error)]
    count = code.count("\n") + 1
    if lines := [n for n in lines if 0 < n <= count]:
        return lines[-1]
    if (name := re.search(r"(?:name|option|options\[|KeyError:?)\s*['\"](\w+)['\"]", error)) and name[1] in code:
        return code[: code.index(name[1])].count("\n") + 1
    return 0


def code_in(answer: str) -> str:
    """The program out of an answer that is still being written: what stands after the first fence, up to its end."""
    answer = re.sub(r"(?s)<think>.*?(?:</think>|\Z)", "", answer)
    if not (begin := re.search(r"```[\w.+-]*[ \t]*\n", answer)):
        return ""
    body = answer[begin.end() :]
    return body.split("\n```", 1)[0] if "\n```" in body else re.sub(r"\n`{0,2}\Z", "", body)


class Scribe:
    def __init__(self, title: str, lang: str = "python"):
        self.id, self.title, self.lang = uuid.uuid4().hex[:10], " ".join(title.split())[:70], lang
        self.raw = self.sent = ""
        self.at, self.began, self.tries, self.on, self.code = 0.0, time.monotonic(), 0, False, ""
        self.over = False

    async def _send(self, label: str, /, **what: Any) -> None:
        if tell := TELL.get():
            await tell(label, code={"id": self.id, "title": self.title, "lang": self.lang, "try": self.tries, **what})

    async def again(self) -> None:
        """A new draft begins."""
        self.tries, self.raw, self.sent = self.tries + 1, "", ""
        await self._send("Thinking it out" if self.tries == 1 else f"Writing it again, {self.tries}", state="thinking")

    async def piece(self, text: str) -> None:
        self.raw += text
        if time.monotonic() - self.at < EVERY:
            return
        await self._flow()

    async def _flow(self) -> None:
        self.at, code = time.monotonic(), code_in(self.raw)
        if len(code) <= len(self.sent):
            return
        if code.startswith(self.sent):
            at, new = len(self.sent), code[len(self.sent) :]
        else:
            at, new = 0, code
        self.sent = code
        await self._send(f"Writing, line {code.count(chr(10)) + 1}", state="writing", at=at, text=new)

    async def whole(self, code: str) -> None:
        """The program as it will be run, so that the numbers of its lines are right."""
        self.code = code.rstrip("\n")
        if self.code and self.code != self.sent:
            self.sent = self.code
            await self._send("Written", state="writing", at=0, text=self.code)

    async def stage(self, state: str, said: str) -> None:
        """checking, running, looking."""
        await self._send(said, state=state)

    async def wrong(self, where: str, error: str) -> None:
        """It stopped at a line. The next draft mends it."""
        en, bn = plain(f"{where} {error}")
        first = next((x.strip() for x in reversed(error.strip().split("\n")) if re.match(r"\s*\w*(?:Error|Exception)\b", x)), "") or error.strip().split("\n")[0]
        await self._send(f"A mistake: {en or first[:80]}", state="wrong", line=line_of(error, self.code), error=guard.clean(first)[:240], plain=en, plain_bn=bn, where=where)

    async def done(self, said: str = "", name: str = "") -> None:
        if self.over:
            return
        self.over = True
        lines = self.code.count("\n") + 1 if self.code else 0
        await self._send("It is done", state="done", name=name[:60], said=guard.clean(said).strip()[:400], lines=lines, seconds=round(time.monotonic() - self.began, 1))

    async def failed(self, error: str) -> None:
        if self.over:
            return
        self.over = True
        en, bn = plain(error)
        await self._send("It did not come right", state="failed", line=line_of(error, self.code), error=guard.clean(error)[:300], plain=en, plain_bn=bn, seconds=round(time.monotonic() - self.began, 1))


class _Nobody:
    """Nobody writes at the moment, or nobody looks."""

    async def _none(self, *_: Any, **__: Any) -> None:
        return None

    again = piece = whole = stage = wrong = done = failed = _none


NOBODY = _Nobody()


def begin(title: str, lang: str = "python") -> Any:
    pen = Scribe(title, lang) if TELL.get() else NOBODY
    NOW.set(pen)
    return pen


def pen() -> Any:
    return NOW.get() or NOBODY
