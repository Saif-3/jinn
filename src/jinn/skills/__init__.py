"""Agents: one page of craft for each kind of work, given to the brain only when it is needed.

A file here has a name, the words that call for it, and the page itself. Saif can add his own
in ~/.local/share/jinn/skills with the same form:

    ---
    name: Frontend agent
    when: html|css|website
    ---
    How to do this work well...
"""

from __future__ import annotations

import functools
import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

HIS = Path(os.environ.get("JINN_SKILLS", Path.home() / ".local/share/jinn/skills"))
_GOES_ON = re.compile(r"(?i)^(?:now|and|also|then|add|change|make it|fix|again|continue|next)\b|\b(?:it|that|this)\b|^(?:এবার|এখন|আর|তারপর|এটা|ওটা)")


@dataclass(frozen=True)
class Skill:
    name: str
    when: re.Pattern
    text: str


@functools.lru_cache(maxsize=4)
def _read(files: tuple[tuple[Path, float], ...]) -> tuple[Skill, ...]:
    skills = []
    for path, _ in files:
        found = re.match(r"---\s*\n(.*?)\n---\s*\n(.*)", unicodedata.normalize("NFC", path.read_text("utf-8")), re.S)
        about = dict(line.split(":", 1) for line in found[1].splitlines() if ":" in line) if found else {}
        if {"name", "when"} <= about.keys():
            try:
                skills.append(Skill(about["name"].strip(), re.compile(rf"(?i)(?:{about['when'].strip()})"), found[2].strip()[:4200]))
            except re.error:
                continue  # one of his own with a mistake in it does not stop the others
    return tuple(skills)


def everything() -> tuple[Skill, ...]:
    files = [*sorted(HIS.glob("*.md") if HIS.is_dir() else []), *sorted(Path(__file__).parent.glob("*.md"))]
    return _read(tuple((f, f.stat().st_mtime) for f in files))


def choose(text: str, before: list[str] = ()) -> Skill | None:
    """The page that fits this message, or the last one when he only goes on with it."""
    text = unicodedata.normalize("NFC", text)
    best = max(((len(skill.when.findall(text)), -i, skill) for i, skill in enumerate(everything())), key=lambda x: x[:2], default=(0, 0, None))
    if best[0]:
        return best[2]
    return choose(before[-1]) if before and len(text) < 90 and _GOES_ON.search(text) else None
