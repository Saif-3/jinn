"""What Jinn learns from Saif. Everything stays in files on this laptop.

Every answer is recorded with where it came from. An answer becomes a lesson for
the local model only if Saif corrected it, or approved one that the local model
wrote itself. NVIDIA's trial terms forbid using its answers to build a competing
product, so those are kept only as test questions and never as lessons.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from typing import Any
from pathlib import Path

from .system import place

# "you gave me wrong information" says that something was wrong, not what would be right.
_COMPLAINT = re.compile(
    r"(?i)\b(?:you|u|your|jinn)\b.{0,60}\b(?:wrong|not|n't|cant|dont|didnt|cannot|can't|don't|didn't|never|still|bad|worse|mistake|already|fail\w*|stupid|unable)\b"
    r"|^(?:wrong|bad|no|not good|incorrect)\b.{0,30}$|(?:তুমি|আপনি|তুই).{0,60}(?:ভুল|পারো না|পারেন না|বুঝ|করোনি|করেননি)|^ভুল.{0,25}$"
)
DEFAULT_FOLDER = Path(os.environ.get("JINN_LEARNING", place.DATA / "learning"))


# What he says to an answer that was no good, in his own words, and to one that was.
_PROTEST = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)\b(?:did ?n ?.?t|does ?n ?.?t|do ?n ?.?t|not|never|nothing(?:.?s)?) (?:work|refresh|play|open|happen\w*|change|do (?:it|that|anything)|see it|want to see|right|correct|what i)\b|\bi can ?.?t (?:see|hear|find)\b|\b(?:still|same) (?:the )?(?:same|playing|not|short|shot|video|thing)\b|\bwhy (?:same|is it still|did ?n.?t|not|the \w+ (?:just )?stops?)\b"
        r"|\bi (?:already )?told you\b|\bi.?m not asking\b|\bwrong\b|\bsomething went wrong\b|\bno,? (?:it|that|this|you|the)\b|\bi don.?t want\b|হয়নি|হয় নাই|হয়নাই|হচ্ছে না|কাজ করে(?:নি|\s?না)|ভুল|দেখতে পাচ্ছি না|শুনতে পাচ্ছি না|বলছি না|বলিনি|এটা না|এইটা না|আগেই (?:তো )?বল"
        r"|(?:শুধু|খালি) .{2,70}(?:ফেলেছ|ফেলছ|ফেলস|করেছ|করছ|রেখেছ)|কেন (?:\S+ ){0,3}(?:কর(?:েছ|ছ|ল|স)|চাল|সরা|বন্ধ)|\S+তে (?:বলছি|বলেছি|বলসি)(?: কি| নাকি)?\s*\?|(?:তোমাকে|তোমায়|আমি) (?:তোমাকে )?কি (?!কর).{0,24}তে (?:বলছি|বলেছি|বলসি)\s*\??$|বলি ?(?:নি|নাই)|বার ?বার (?:বল|একই)|(?:এভাবে|এইভাবে|ওভাবে|এমন|ওরকম|এরকম) না(?![\u0980-\u09ff])|ঠিক (?:হয়নি|হয় নাই|নাই|নেই)|(?:পাশাপাশি|সামনে|ঠিকমতো) (?:নাই|নেই|আসেনি|আসে নাই)"
        r"|\b(?:hoy ?ni|hoy ?nai|hoi ?nai|hocche na|hoitese na|hosse na|kaj (?:kore|korche|kortese|kortase) na|vul|bhul|bolsi na|bolchi na|boli ?(?:ni|nai)|eivabe na|evabe na|emon na|thik (?:hoyni|hoy nai|nai)|bar bar (?:bol\w*|eki))\b|\bwhy did you\b|\bi did ?n.?t (?:ask|tell|say)\b|\bnot what i\b|\byou only (?:moved|did|opened|put)\b",
    )
)
_PRAISE = re.compile(unicodedata.normalize("NFC", r"(?i)\byou did (?:it )?(?:right|well|good|great)\b|\b(?:good|great|nice|perfect|excellent|well done|awesome|love it|i like it)\b(?! idea to)|ভালো হয়েছে|দারুণ|সুন্দর হয়েছে|ঠিক (?:হয়েছে|করেছ)|সাবাস|শাবাশ"))


_USELESS = re.compile(r"(?i)\b(?:ask (?:him )?(?:for|to) (?:clarif|be more)|be more specific|ask (?:me |him )?for clarification|you most likely wanted|clarify what)")


def protests(said: str) -> bool:
    said = re.sub(r"(?i)\b(?:right or wrong|wrong or right|true or false)\b|ঠিক (?:না|নাকি|বা|আর|কি) ভুল|রাইট অর রং", " ", unicodedata.normalize("NFC", said))  # a task, not a complaint
    return bool(_PROTEST.search(said)) and len(said) < 400


def praises(said: str) -> bool:
    return bool(_PRAISE.search(unicodedata.normalize("NFC", said))) and not protests(said) and len(said) < 90


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[\w\u0980-\u09ff]+", text.lower()) if len(w) > 2}


class Learning:
    def __init__(self, folder: Path | None = None):
        self.folder = folder or DEFAULT_FOLDER
        self.turns: dict[str, dict] = {}
        self.lessons: dict[str, dict] = {}
        try:
            for line in (self.folder / "lessons.jsonl").read_text("utf-8").splitlines():
                self._keep(json.loads(line))
        except FileNotFoundError:
            pass

    def _keep(self, lesson: dict) -> None:
        if lesson.get("from") == "advice" and _USELESS.search(lesson.get("answer", "")):
            return  # “ask him to be more specific” made Jinn ask back where it had to act
        if lesson.get("answer", "").startswith("Saif himself explained: "):  # what he means by it, not the answer itself
            lesson = lesson | {"answer": "By this he means: " + lesson["answer"].removeprefix("Saif himself explained: ")}
        if lesson.get("answer"):
            self.lessons[lesson["id"]] = lesson
        else:
            self.lessons.pop(lesson["id"], None)

    def _append(self, name: str, record: dict) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(self.folder / name, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def recent(self, count: int = 16, hours: float = 36) -> list[dict]:
        """The last turns of the latest conversation, if it was not long ago."""
        try:
            lines = (self.folder / "turns.jsonl").read_text("utf-8").splitlines()[-4 * count :]
        except FileNotFoundError:
            return []
        return [t for t in [t for t in map(json.loads, lines) if not str(t.get("id", "")).startswith("r")][-count:] if time.time() - t["time"] < hours * 3600]

    def turn(self, id: Any) -> dict | None:
        """One turn by its id, wherever it was said, among the latest."""
        try:
            lines = (self.folder / "turns.jsonl").read_text("utf-8").splitlines()[-40:]
        except FileNotFoundError:
            return None
        return next((t for t in map(json.loads, reversed(lines)) if id and t.get("id") == id), None)

    def history(self, before: float = 0, find: str = "", most: int = 14) -> dict:
        """Earlier turns, oldest first. With words to find: every turn that has them all."""
        try:
            turns = [json.loads(line) for line in (self.folder / "turns.jsonl").read_text("utf-8").splitlines()]
        except FileNotFoundError:
            return {"turns": [], "more": False}
        if wanted := unicodedata.normalize("NFC", find).casefold().split():
            turns = [t for t in turns if all(w in unicodedata.normalize("NFC", f"{t['question']} {t['answer']}").casefold() for w in wanted)][-40:]
            return {"turns": turns, "more": False}
        turns = [t for t in turns if (not before or t["time"] < before) and not str(t.get("id", "")).startswith("r")]  # the learning room has its own list
        return {"turns": turns[-most:], "more": len(turns) > most}

    def record(self, turn: str, question: str, answer: str, brain: str, tools: list[str], here: bool = False) -> None:
        # What he says next is the best judge of an answer. A complaint is kept for the quiet
        # hours, when study.look_back makes a lesson of it.
        from .review import asked

        before = next(reversed(self.turns), "")
        if before and not asked(question) and time.time() - self.turns[before].get("time", 0) < 240 and protests(question) and not self.turns[before].get("judged"):
            seen = self.turns[before]
            seen["judged"] = True
            from .journal import JOURNAL

            JOURNAL.add("complaint", asked=seen["question"], answer=seen["answer"], why=question)
            from .deeds import DEEDS

            DEEDS.objected(question)
            from .reflex import REFLEX

            REFLEX.protest()  # that way of doing it is given up
            from . import apprentice

            apprentice.counted(False)
            self._append("mistakes.jsonl", {"id": before, "time": int(time.time()), "question": seen["question"], "answer": seen["answer"], "complaint": question})
        elif before and time.time() - self.turns[before].get("time", 0) < 240 and praises(question):
            from .journal import JOURNAL

            JOURNAL.add("praise", asked=self.turns[before]["question"], why=question)
        self.turns[turn] = {"question": question, "answer": answer, "brain": brain, "time": time.time()}
        while len(self.turns) > 200:
            self.turns.pop(next(iter(self.turns)))
        self._append(
            "turns.jsonl",
            {"id": turn, "time": int(time.time()), "question": question, "answer": answer, "brain": brain, "tools": tools, **({"here": True} if here else {})},
        )

    def feedback(self, turn: str, good: bool, correction: str = "") -> bool:
        """Store Saif's verdict. Returns whether it became a lesson."""
        seen = self.turns.get(turn)
        if seen is None:
            raise KeyError(turn)
        correction = correction.strip()
        if correction and _COMPLAINT.search(correction):
            # Kept for the nightly look back (study.py), where it becomes a lesson.
            self._append("mistakes.jsonl", {"id": turn, "time": int(time.time()), "question": seen["question"], "answer": seen["answer"], "complaint": correction})
            correction = ""
        if not good:
            from .reflex import REFLEX

            REFLEX.protest()
        self._append("feedback.jsonl", {"id": turn, "time": int(time.time()), "good": good, "correction": correction})
        answer = correction or (seen["answer"] if good and seen["brain"] == "local" else "")
        if answer or turn in self.lessons:
            lesson = {"id": turn, "question": seen["question"], "answer": answer, "from": "saif" if correction else "local", "time": int(time.time())}
            self._append("lessons.jsonl", lesson)
            self._keep(lesson)
        return bool(answer)

    def teach(self, question: str, advice: str, turn: str = "", public: bool = True) -> None:
        """A lesson that is not the right answer itself but how to find it."""
        lesson = {"id": turn or f"lesson-{time.time_ns()}", "question": question, "answer": advice, "from": "advice", "public": public, "time": int(time.time())}
        self._append("lessons.jsonl", lesson)
        self._keep(lesson)

    def drop(self, lesson: str) -> None:
        if lesson in self.lessons:
            self._append("lessons.jsonl", {"id": lesson, "question": "", "answer": ""})
            self.lessons.pop(lesson)

    def relevant(self, question: str, limit: int = 2) -> list[dict]:
        asked = _words(question)
        scored = []
        for lesson in self.lessons.values():
            known = _words(lesson["question"])
            if asked and known and (score := len(asked & known) / len(asked | known)) >= 0.34:
                scored.append((score, lesson))
        return [lesson for _, lesson in sorted(scored, key=lambda pair: -pair[0])[:limit]]
