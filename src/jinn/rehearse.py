"""Learning from his own wishes, with the other brains, while he does something else.

30 Dec 2026, Saif: “brain nijeki background learning korche na! Amader ato brain ache, internet access ache. Eta kmne ki korba
dekho.” Looked at, it did learn: 1,049 notes. But about category theory and GraphQL, and only while Jinn's window was open.
Nothing of it helped him the next day.

So his things come first now:

1. What went wrong for him and has no cure yet is thought over by two brains and the internet (insight.py).
2. What he asks for is practised here. One brain says the same wish in eight other ways, in Bangla, in Latin letters and in
   English, as he would. Another one, that does not see the answer, has to find the tool and its values from the sentence
   alone. Only where both agree it is kept: for the quick way without a brain, for the examples that the brain on this
   computer gets, and for Jinn's own layer. So the offline Jinn learns from the online ones.
3. Then an exam: his own wishes of the last weeks. How many does Jinn understand without any large brain? That number is
   the only thing that says whether it gets better, and he can see it.

What he said goes to the online brains only when he allows sharing, and never what guard.py holds back.
"""

from __future__ import annotations

import json
import os
import random
import re
import time
import unicodedata
from collections import Counter
from typing import Any

from . import guard
from .knowledge import FOLDER

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
ROUNDS = 3  # so often every wish is practised, each time with other sentences
_NOT = {"run_command", "run_in_terminal", "write_file", "edit_file", "trash_file", "forget", "power", "install_program", "remember", "send_mail", "change_program", "change_page", "learn_word", "fix_myself"}  # nothing here may be done without a brain that reads the whole sentence
_LOOKS = {"what_is_on_screen", "is_open", "look_at_screen", "current_time", "calculate"}


def _load(name: str, empty: Any) -> Any:
    try:
        found = json.loads((FOLDER / name).read_text("utf-8"))
        return found if isinstance(found, type(empty)) else empty
    except (OSError, ValueError):
        return empty


def _save(name: str, what: Any) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = FOLDER / f"{name}.new"
    with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
        json.dump(what, out, ensure_ascii=False, indent=1)
    draft.replace(FOLDER / name)


def his(days: float = 45, deeds: Any = None) -> list[dict[str, Any]]:
    """His wishes that ended well with one deed, each once: {asked, tool, with, times, hard}. The ones that had gone wrong before come first."""
    from .deeds import _core, DEEDS
    from .tools import TOOLS

    found: dict[str, dict] = {}
    for row in (deeds or DEEDS).rows(days):
        steps = row.get("steps", []) if row.get("good") else (row.get("solved") or {}).get("steps", [])
        real = [s for s in steps if s.get("ok") and not s.get("doubt") and s["tool"] not in _LOOKS]
        if len(real) != 1 or real[0]["tool"] not in TOOLS or row.get("home") or not 5 < len(row["asked"]) < 150 or not guard.may_go(row["asked"]) or guard.clean(row["asked"]) != row["asked"]:
            continue
        if any("optional" not in about for about in TOOLS[real[0]["tool"]].params.values()) and not real[0].get("with") or len(_core(row["asked"])) < 2:
            continue  # “yes do it” and “to the first conversation” say nothing by themselves
        key = " ".join(re.findall(r"[\w\u0980-\u09ff]+", _nfc(row["asked"]).casefold()))
        one = found.setdefault(key, {"key": key, "asked": row["asked"], "times": 0, "hard": False})
        one |= {"tool": real[0]["tool"], "with": {k: v for k, v in (real[0].get("with") or {}).items() if v}, "times": one["times"] + 1, "hard": one["hard"] or not row.get("good") or bool(row.get("solves"))}
    return sorted(found.values(), key=lambda r: (not r["hard"], -r["times"]))


def quick(text: str) -> tuple[str, dict[str, str]] | None:
    """What Jinn does with this sentence without asking any brain: the same order as in brain.answer."""
    from . import agenda, arrange, bar, book, branches, coder, commands, craft, direct, everyday, follow, journal, lu, mirror, panes, patterns, portrait, ready, research, scratch, setups, sums, teach, words
    from . import quiet as background
    from .reflex import REFLEX

    said = words.mend(_nfc(text))
    for one in dict.fromkeys(filter(None, (said, words.banglish(said)))):
        for match in (sums.match, research.match, portrait.match, book.match, ready.match, teach.match, lu.match, mirror.match, bar.match, setups.match, arrange.match, panes.match, direct.match, commands.match, journal.match, agenda.match, background.match, scratch.match, craft.match, patterns.match, branches.match, follow.match, coder.match, everyday.match):
            if hit := match(one):
                return (hit.tool, hit.values) if hasattr(hit, "tool") else (hit[0], hit[1])
    if hit := REFLEX.match(said):
        return hit
    return None


_SAME = [{"arrange_windows", "windows_inside", "window_control"}, {"open_website", "search_in_browser", "visit", "web_search"}, {"run_in_terminal", "run_command"}, {"where_windows", "is_open", "what_is_on_screen"}, {"open_app", "open_folder", "arrange_windows"}, {"agenda", "set_reminder"}, {"browser_go", "browser_tab", "click_on_screen"}, {"close_front", "window_control", "click_on_screen"}]


def like(a: str, b: str) -> bool:
    return a == b or any(a in s and b in s for s in _SAME)


_SAY = """A man in Dhaka talks to the assistant on his own computer. Once he said:
“{asked}”
and what he wanted was: {tool}({given})   [{about}]

Say exactly the same wish in eight other ways, as he would really say it aloud, short and careless, with the same names in it:
three in Bangla letters (“ডাউনলোডস ফোল্ডারটা খোলো তো”; names may be written in Bangla letters too), three in Bangla written with Latin letters (“downloads ta kholo to”), two in English.
Then three sentences that sound alike but want something ELSE.
Answer only with JSON: {{"bangla": ["", "", ""], "latin": ["", "", ""], "english": ["", ""], "else": ["", "", ""]}}"""
_FIND = """An assistant on a man's own computer works only through these tools:
{tools}

For each sentence below: which ONE tool, with which values, does what he wants? If no tool fits or he only talks, use "".
{sentences}

Answer only with JSON: [{{"n": 1, "tool": "name", "with": {{"value": "..."}}}}, ...] one for each number."""


async def step(deeds: Any = None) -> str:
    """One wish of his, said in other ways by one brain and understood by another."""
    from . import school, verify
    from .reflex import REFLEX, SAFE
    from .tools import TOOLS

    rows, book = [r for r in his(deeds=deeds) if r["tool"] not in _NOT], _load("rehearsed.json", {})
    open_ = [r for r in rows if book.get(r["key"], {}).get("n", 0) < ROUNDS]
    if not open_:
        return "nothing to rehearse"
    brains = verify.brains()
    if not brains:
        return "no brain online"
    row = min(open_, key=lambda r: (book.get(r["key"], {}).get("n", 0), rows.index(r)))
    mark = book.setdefault(row["key"], {"n": 0, "kept": 0})
    mark |= {"n": mark["n"] + 1, "at": int(time.time())}
    _save("rehearsed.json", book)
    says = brains[mark["n"] % len(brains)]
    finds = next((b for b in brains if b is not says), says)  # with one brain alone: the same one, that does not know the answer any more
    given = ", ".join(f"{k}={v!r}" for k, v in row["with"].items())
    said, author = await verify._asked(says, _SAY.format(asked=row["asked"], tool=row["tool"], given=given, about=TOOLS[row["tool"]].description[:160]), 700)
    made = verify._json(said)
    if not isinstance(made, dict):
        return f"“{row['asked'][:50]}”: no sentences came"
    same = [_nfc(" ".join(str(s).split())) for k in ("bangla", "latin", "english", "same") for s in (made.get(k) or []) if isinstance(s, str) and 3 < len(s) < 140][:9]
    other = [_nfc(" ".join(str(s).split())) for s in made.get("else", []) if isinstance(s, str) and 3 < len(s) < 140][:3]
    if not same:
        return f"“{row['asked'][:50]}”: no sentences came"
    mixed = [*((s, True) for s in same), *((s, False) for s in other)]
    random.shuffle(mixed)
    tools = "\n".join(f"- {t.name}({', '.join(t.params)}): {t.description[:120]}" for t in TOOLS.values())
    found, examiner = await verify._asked(finds, _FIND.format(tools=tools, sentences="\n".join(f"{i}. {s}" for i, (s, _) in enumerate(mixed, 1))), 1100)
    told = verify._json(found)
    if not isinstance(told, list):
        return f"“{row['asked'][:50]}”: the second brain gave no answer"
    by = {int(t["n"]): t for t in told if isinstance(t, dict) and str(t.get("n", "")).isdigit()}
    kept, known, clash = [], 0, []
    before = REFLEX.last
    for i, (text, meant) in enumerate(mixed, 1):
        if not meant or not (one := by.get(i)) or not like(str(one.get("tool") or ""), row["tool"]) or not _values(row["with"], one.get("with"), row["asked"]):
            continue
        now = quick(text)
        if now and like(now[0], row["tool"]):
            known += 1
            continue
        if now:
            clash.append({"text": text, "right": row["tool"], "took": now[0]})
            continue
        kept.append(text)
        if row["tool"] in SAFE and guard.may_go(text):
            REFLEX.learn(text, row["tool"], row["with"])
        await school.WAYS.add(f"“{text}” → {row['tool']}({given})", field="his wishes", tool=row["tool"], teacher=author, pupil=examiner)
    REFLEX.last = before  # his next “that was wrong” is about what he saw, not about this
    if kept or clash:
        rows_ = [{"text": t, "tool": row["tool"], "with": row["with"], "wish": row["asked"], "from": author, "checked": examiner, "time": int(time.time())} for t in kept] + [c | {"clash": True, "time": int(time.time())} for c in clash]
        with os.fdopen(os.open(FOLDER / "phrases.jsonl", os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as out:
            out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows_)
    mark["kept"] += len(kept)
    _save("rehearsed.json", book)
    what = f"Your wish “{row['asked'][:70]}”: {len(kept)} new ways of saying it learned, {known} I knew already" + (f", {len(clash)} I would have taken wrongly" if clash else "")
    school.tell(what, kind="his", to="jinn", field=row["tool"], by=f"{author} said it, {examiner} understood it", ok=True, kept=bool(kept), ask=row["asked"][:240], rule="; ".join(kept[:4])[:260])
    return what


def _values(want: dict, have: Any, asked: str = "") -> bool:
    """The same names in it. Small words and capital letters do not count."""
    have = have if isinstance(have, dict) else {}
    flat = lambda d: {w for v in d.values() for w in re.findall(r"[\w\u0980-\u09ff]{2,}", _nfc(str(v)).casefold())} - {"the", "of", "side", "file", "folder", "window"}  # noqa: E731
    a, b = flat(want), flat(have)
    if asked:  # only what he named himself has to come back; the rest was how the program wrote it down
        a = {w for w in a if w in _nfc(asked).casefold()}
    return not a or len(a & b) >= 0.6 * len(a)


async def exam(deeds: Any = None, most: int = 120) -> dict[str, Any] | None:
    """His own wishes, understood without a large brain: how many? Nothing is done with them, they are only read."""
    from . import chooser
    from .reflex import REFLEX

    rows = his(60, deeds)[:most]
    if len(rows) < 8:
        return None
    before, at, wrong = REFLEX.last, Counter(), []
    for r in rows:
        if now := quick(r["asked"]):
            how = "quick" if like(now[0], r["tool"]) else "wrong"
        else:
            try:
                picks = await chooser.pick(r["asked"], 1)
            except Exception:  # noqa: BLE001  (the small model that reads meanings is not there)
                picks = []
            how = "layer" if picks and like(picks[0][0], r["tool"]) else "not"
        at[how] += 1
        if how == "wrong":
            wrong.append({"asked": r["asked"], "right": r["tool"], "took": now[0]})
    REFLEX.last = before
    told = {"time": int(time.time()), "of": len(rows), "right": at["quick"] + at["layer"], "quick": at["quick"], "layer": at["layer"], "wrong": wrong[:12]}
    book = _load("his-exams.json", [])
    _save("his-exams.json", [*book[-60:], told])
    return told


def due() -> bool:
    book = _load("his-exams.json", [])
    return not book or time.time() - book[-1]["time"] > 20 * 3600


def shown() -> dict[str, Any]:
    """For the page and for his question whether it learns at all: numbers that were counted."""
    book, exams = _load("rehearsed.json", {}), _load("his-exams.json", [])
    try:
        rows = [json.loads(line) for line in (FOLDER / "phrases.jsonl").read_text("utf-8").splitlines() if line.strip()]
    except (OSError, ValueError):
        rows = []
    start = time.mktime((*time.localtime()[:3], 0, 0, 0, 0, 0, -1))
    good = [r for r in rows if not r.get("clash")]
    return {"wishes": len(book), "ways": len(good), "today": sum(r["time"] >= start for r in good), "clashes": [r for r in rows if r.get("clash")][-10:], "exams": [{k: e[k] for k in ("time", "of", "right", "quick", "layer")} for e in exams[-14:]]}


def interests(most: int = 24, deeds: Any = None) -> list[str]:
    """What he asked and did in the last days, for choosing what to read next."""
    from .deeds import DEEDS

    rows = [r["asked"] for r in reversed((deeds or DEEDS).rows(10)) if not r.get("home") and guard.may_go(r["asked"]) and 8 < len(r["asked"]) < 200]
    return [guard.clean(r) for r in dict.fromkeys(rows)][:most]
