"""The way of working that Claude gave to Jinn (ways.md), part by part, for the brains that do the work.

A brain that is smaller than Claude does not become Claude by reading this. But most of what makes work good is habit, and a habit can be
handed on: look first, do it whole, check it with his eyes, say honestly what is open. What a habit cannot do, the program does:
fixer.py looks at the real file, goal.py keeps the plan and has it examined, coder.py runs the tests.
"""

from __future__ import annotations

import functools
from pathlib import Path

FILE = Path(__file__).parent / "ways.md"
FOR = {
    "do": ("heart", "understand", "look", "think", "say"),  # the chat
    "work": ("heart", "understand", "look", "think", "check", "say", "go on"),  # a piece of work to its end
    "code": ("understand", "look", "think", "build", "check"),
    "teach": ("heart", "teach", "say"),
}


@functools.lru_cache(maxsize=1)
def parts() -> dict[str, str]:
    return {name.strip(): text.strip() for name, _, text in (p.partition("\n") for p in FILE.read_text("utf-8").split("\n## ")[1:])}


def told(what: str) -> str:
    """The parts that this kind of work needs, as one text."""
    return "\n".join(parts()[name] for name in FOR[what])
