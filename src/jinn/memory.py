"""What Jinn remembers for good. Everything stays in one file on this laptop.

Every brain that answers him gets it, or the one online would say that it remembers
nothing. Only when he has closed the door in Settings (“share”) does it stay with the local model.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from contextvars import ContextVar
from pathlib import Path

from .learning import DEFAULT_FOLDER
from .settings import SETTINGS

MAX_FACTS = 200
ONLY_HERE: ContextVar[bool] = ContextVar("jinn_only_here", default=True)  # is the local model answering?


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[\w\u0980-\u09ff]+", unicodedata.normalize("NFC", text).lower()) if len(w) > 1}


class Memory:
    def __init__(self, folder: Path | None = None):
        self.folder = folder or DEFAULT_FOLDER.parent / "memory"

    @property
    def _file(self) -> Path:
        return self.folder / "facts.json"

    def facts(self) -> list[dict]:
        try:
            return json.loads(self._file.read_text("utf-8"))
        except (FileNotFoundError, ValueError):
            return []

    def _save(self, facts: list[dict]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self._file.with_suffix(".new")
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as handle:
            json.dump(facts, handle, ensure_ascii=False, indent=1)
        draft.replace(self._file)

    def add(self, fact: str) -> None:
        fact = " ".join(fact.split())[:400]
        new = _words(fact)
        # The same thing said again replaces the older wording.
        kept = [f for f in self.facts() if not new or len(new & _words(f["fact"])) / len(new | _words(f["fact"])) < 0.75]
        from .journal import JOURNAL

        JOURNAL.add("rule", what=fact)
        self._save([*kept, {"fact": fact, "time": int(time.time()), "only_here": ONLY_HERE.get()}][-MAX_FACTS:])

    def remove(self, about: str) -> list[str]:
        words, facts = _words(about), self.facts()
        gone = [f for f in facts if words and words <= _words(f["fact"])]
        gone = gone or [f for f in facts if len(words & _words(f["fact"])) >= max(2, len(words) * 0.6)]
        if gone:
            self._save([f for f in facts if f not in gone])
        return [f["fact"] for f in gone]

    def drop(self, fact: str) -> None:
        """Delete exactly this one."""
        self._save([f for f in self.facts() if f["fact"] != fact])

    def known(self, online: bool, limit: int) -> list[str]:
        """The newest facts, for the start of every conversation."""
        return [f["fact"] for f in self.facts() if not (online and f["only_here"] and not SETTINGS["share"])][-limit:]

    def search(self, about: str) -> tuple[str, str, list[str]]:
        """Matching facts and old answers: all of it, what an online model may see, and lines for the screen."""
        words = _words(about)
        found = [(len(words & _words(f["fact"])), f["fact"], f["only_here"] and not SETTINGS["share"]) for f in self.facts()]
        try:
            lines = (DEFAULT_FOLDER / "turns.jsonl").read_text("utf-8").splitlines()[-2000:]
        except FileNotFoundError:
            lines = []
        for line in lines:
            turn = json.loads(line)
            day = time.strftime("%d %b", time.localtime(turn["time"]))
            said = f"{day}, Saif: {turn['question'][:200]} / Jinn: {turn['answer'][:300]}"
            found.append((len(words & _words(turn["question"] + turn["answer"])), said, bool(turn.get("here")) or not SETTINGS["share"] and turn["brain"] != "nvidia"))
        best = sorted((f for f in found if f[0]), key=lambda f: -f[0])[:6]
        return "\n".join(b[1] for b in best), "\n".join(b[1] for b in best if not b[2]), [b[1][:140] for b in best]


MEMORY = Memory()
