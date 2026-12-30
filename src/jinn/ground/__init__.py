"""The parts that large programs are made of: what each is, what it stands on, and an examination of it.

Written for Jinn on 30 Dec 2026. The kinds of things to build come from the list “build-your-own-x” (CC0, github.com/codecrafters-io/
build-your-own-x). The parts, the order and the examinations are Jinn's own; no code of a tutorial is in here. Each examination
compares with something that does not come from the brain that is examined: with Python's own library, with a slow and simple way
of doing the same, or with values worked out by hand. Whoever writes a part does not see its examination.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass


@dataclass(frozen=True)
class Part:
    id: str
    name: str
    bn: str
    kinds: tuple[str, ...]  # of build-your-own-x
    needs: tuple[str, ...]
    never: tuple[str, ...]  # what would only call the finished thing
    spec: str
    check: str


PARTS: dict[str, Part] = {}


def part(id: str, name: str, bn: str, kinds: str, needs: str, never: str, spec: str, check: str) -> None:
    PARTS[id] = Part(id, name, bn, tuple(k.strip() for k in kinds.split(",") if k.strip()), tuple(needs.split()), tuple(never.split()), textwrap.dedent(spec).strip(), textwrap.dedent(check).strip("\n"))


from . import languages, machines, storing, thinking  # noqa: E402, F401
