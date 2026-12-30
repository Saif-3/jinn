"""The builder's book: how each part of Jinn is made, so that it can make another one like it.

31 Dec 2026, Saif: “Give Jinn all the libraries of what you have built from the beginning until now, so that it can understand them and
build such things itself. Otherwise we have to make everything separately.”

recipes.md says for each kind of part what it is for, how to make a new one, and what went wrong before. The places in the code are only
named there; the lines themselves are read out of the real files each time, so the book never shows code that is gone. repair.py and
redesign.py get the recipe that fits before they write anything, and he can ask for it: “how do you build a timer like that?”
"""

from __future__ import annotations

import ast
import functools
import re
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .tools import TOOLS, Files, Result, Tool, ToolError

HERE = Path(__file__).parent
FILE = HERE / "recipes.md"
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731


@dataclass(frozen=True)
class Recipe:
    name: str
    words: re.Pattern
    where: tuple[tuple[str, tuple[str, ...]], ...]  # file, and the names in it
    text: str
    said: tuple[str, str] = ("", "")  # how it is made, in a few spoken sentences: Bangla, English


@functools.lru_cache(maxsize=2)
def _read(stamp: float) -> tuple[Recipe, ...]:
    out = []
    for part in _nfc(FILE.read_text("utf-8")).split("\n## ")[1:]:
        name, _, rest = part.partition("\n")
        words = re.search(r"^words: (.+)$", rest, re.M)
        where = re.search(r"^where: (.+)$", rest, re.M)
        places = []
        for one in (where[1] if where else "").split(";"):
            file, _, names = one.strip().partition(":")
            if file:
                places.append((file.strip(), tuple(n.strip() for n in names.split(",") if n.strip())))
        told = re.search(r"^said: (.+?) \| (.+)$", rest, re.M)
        text = re.sub(r"^(?:words|where|said): .+\n?", "", rest, flags=re.M).strip()
        out.append(Recipe(name.strip(), re.compile(rf"(?i){words[1]}" if words else r"(?!)"), tuple(places), text, (told[1].strip(), told[2].strip()) if told else ("", "")))
    return tuple(out)


def recipes() -> tuple[Recipe, ...]:
    return _read(FILE.stat().st_mtime)


def find(wish: str, most: int = 2) -> list[Recipe]:
    """The recipes that a wish needs, the best first."""
    wish = _nfc(wish)
    hits = [(len({m.group(0).casefold() for m in r.words.finditer(wish)}) + 2 * bool(set(re.findall(r"\w{4,}", r.name.casefold())) & set(re.findall(r"\w{4,}", wish.casefold()))), -i, r) for i, r in enumerate(recipes())]
    return [r for n, _, r in sorted(hits, key=lambda h: h[:2], reverse=True)[:most] if n]


def lines(file: str, name: str, most: int = 40) -> str:
    """The real lines of one name in one file, or "" when it is not there any more."""
    path = HERE / file
    if not path.is_file():
        path = HERE.parent.parent / file
    if not path.is_file():
        return ""
    text = path.read_text("utf-8")
    rows = text.split("\n")
    if path.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return ""
        for node in ast.walk(tree):
            named = getattr(node, "name", None) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else next((t.id for t in getattr(node, "targets", [getattr(node, "target", None)]) if isinstance(t, ast.Name)), None) if isinstance(node, (ast.Assign, ast.AnnAssign)) else None
            if named == name:
                a, b = node.lineno, min(node.end_lineno or node.lineno, node.lineno + most - 1)
                return f"{file}:{a}\n" + "\n".join(r[:400] for r in rows[a - 1 : b])
        return ""
    if found := next((i for i, r in enumerate(rows) if re.search(rf"\bfunction {re.escape(name)}\b|\b(?:const|let) {re.escape(name)}\b|^\s*{re.escape(name)}\(|,\s*{re.escape(name)} = ", r)), None):
        return f"{file}:{found + 1}\n" + "\n".join(r[:400] for r in rows[found : found + most])
    return ""


def page(wish: str, most: int = 2, code: int = 5000) -> str:
    """What to read before building: the recipes, and a few real lines of each."""
    out = []
    for r in find(wish, most):
        shown, room = [], code
        for file, names in r.where:
            for name in names[:3]:
                piece = lines(file, name, 26)
                if piece and room - len(piece) > 0:
                    shown.append(piece)
                    room -= len(piece)
        places = "; ".join(f"{f}{': ' + ', '.join(n) if n else ''}" for f, n in r.where)
        out.append(f"RECIPE “{r.name}”\n{r.text}\nPlaces: {places}\n" + ("\n\n".join(shown) if shown else ""))
    return "\n\n".join(out)


_ASKS = re.compile(_nfc(r"(?i)^(?:(?:jinn|জিন|tell me|বলো) )*(?:how (?:do|did|would) you (?:build|make|made|create)|how (?:is|are|was|were) (?:your|the) .{2,60} (?:built|made)|(?:show|open) (?:me )?(?:your |the )?(?:builder'?s? book|recipes?)|(?:তোমার |তুমি )?.{2,60} (?:কীভাবে|কিভাবে) (?:বানিয়েছ|বানাইছ|বানাও|বানাবে|তৈরি (?:করেছ|করো|করবে))\S*|(?:নির্মাণ[- ]?খাতা|রেসিপি)(?:টা)? (?:দেখাও|খোলো|বলো))"))


_CODE = re.compile(_nfc(r"(?i)(?:please |আচ্ছা |হ্যাঁ,? )?(?:(?:show|open|let me see)(?: me)? (?:the|its|that) code|(?:কোড|code)(?:টা|গুলো|ta)? ?(?:দেখাও|দেখি|dekhao|দাও))"))
_LAST: dict = {"about": "", "at": -999.0}


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    line = " ".join(_nfc(text).strip(" .!?।").split())
    if time.monotonic() - _LAST["at"] < 300 and _LAST["about"] and _CODE.fullmatch(line):
        return "builders_book", {"about": f"code: {_LAST['about']}"}, ("", "")
    if _ASKS.search(line) and (find(line) or re.search(_nfc(r"(?i)book|recipe|খাতা|রেসিপি"), line)):
        return "builders_book", {"about": line}, ("", "")
    return None


async def builders_book(files: Files, about: str = "") -> Result:
    found = find(about, 2)
    if not found:
        names = [r.name for r in recipes()]
        return Result("The builder's book has these recipes: " + "; ".join(names) + ". Ask which one he wants.", title="The builder's book", items=names)
    if not (text := page(about)):
        raise ToolError("The book has nothing about that")
    return Result("From your own builder's book, with the real lines of your code. Say in a few plain sentences how it is made and how another one would be made; name the files.\n\n" + text, title=f"Recipe: {found[0].name}", items=[f"{f}" for f, _ in found[0].where])


TOOLS["builders_book"] = Tool("builders_book", "Your own builder's book: how a part of you is made (timers, tasks, lanterns, views, glass, windows, quick sentences, tools, learning, the picture of him), how to make another one like it, and what went wrong before. Look here first when he wants something new built into you", {"about": "what is to be built or explained"}, builders_book, "Looking into my builder's book")


def say(about: str, bengali: bool) -> str:
    """How it is made, at once and without a brain: a small brain took a minute and a half to put a recipe into words."""
    found = find(about, 1)
    if about.startswith("code: ") and found:
        for file, names in found[0].where:
            for name in names:
                if piece := lines(file, name, 34):
                    where, _, code = piece.partition("\n")
                    return (f"এই যে আসল কোড, {where} থেকে:" if bengali else f"Here is the real code, from {where}:") + f"\n\n```{'python' if file.endswith('.py') else 'js'}\n{code}\n```"
    _LAST.update(about=about, at=time.monotonic())
    if not found or not found[0].said[0]:
        names = "; ".join(r.name for r in recipes())
        return f"আমার বইয়ে আছে: {names}। কোনটা বলব?" if bengali else f"My book has: {names}. Which one shall I tell?"
    return found[0].said[not bengali] + (" কোডটা দেখতে চাইলে বলুন “কোডটা দেখাও”।" if bengali else " Say “show me the code” to see it.")
