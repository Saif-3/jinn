"""What was learned, and the proof that it helps: counted, never believed.

31 Dec 2026, Saif: what Live does for him has to be known without the internet the next time, proven; light in the mind should run only
where something truly worked; and he wants to see day by day what became better and what went wrong.

1. From Live. Gemini hears him and hands a wish on in its own words, so until now only Gemini's words were learned, never his. Here the two
   are laid together: what he really said, and the one deed that carried it out well. His own sentence is then known to the quick way,
   and to the examples that the small brain on this computer gets.
2. The proof. The same sentence is tried again without any online brain, and nothing is done, only read: is it understood at once, or
   by the small brain, or not at all? Only what was understood counts as proven. What was not is tried again on another day.
3. Notes that worked. A note from its own study is marked when it lay before the brain in an answer that he did not object to. In the
   mind the light runs from those notes, and from no others.
4. The days. All of it is read from the files in which it was written when it happened."""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from . import guard
from .learning import DEFAULT_FOLDER

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
FOLDER = DEFAULT_FOLDER
MOST = 600


def _file(name: str) -> Path:
    return FOLDER / name


def _rows(name: str) -> list[dict[str, Any]]:
    """Every line once; a later line about the same one adds to it."""
    out: dict[str, dict] = {}
    try:
        for n, line in enumerate(_file(name).read_text("utf-8").splitlines()):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                key = str(row.get("id") or n)
                out[key] = {**out.get(key, {}), **row}
    except OSError:
        pass
    return list(out.values())


def _write(name: str, row: dict[str, Any]) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
    with os.fdopen(os.open(_file(name), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as out:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")


# ── 1. What Live did, kept under his own words ─────────────────────────────

_LETTERS = re.compile(r"[A-Za-z\u0980-\u09ff]")
_FOREIGN = re.compile(r"[^\W\d_A-Za-z\u0964\u0965\u0980-\u09ff]")  # Google writes Bangla down in other letters at times


def usable(he: str) -> bool:
    """Was his sentence written down rightly enough to learn from it?"""
    he = " ".join(_nfc(he).split())
    return 5 < len(he) < 140 and len(he.split()) > 1 and len(_LETTERS.findall(he)) > 4 and not _FOREIGN.search(he) and guard.may_go(he) and guard.clean(he) == he


def from_live(he: str, wish: str, turn: str) -> dict[str, Any] | None:
    """He said it to Live, Live handed it on, and one deed carried it out: from now on his own sentence stands for that deed."""
    from .deeds import DEEDS
    from .reflex import REFLEX, SAFE

    he = " ".join(_nfc(he).split())
    row = next((r for r in reversed(DEEDS.last) if r.get("id") == turn), None)
    if not row or not row.get("good") or not usable(he):
        return None
    real = [s for s in row["steps"] if s.get("ok") and not s.get("doubt")]
    if len(real) != 1 or len(row["steps"]) != 1:
        return None  # several steps: which of his words belong to which of them is not known
    tool, given = real[0]["tool"], {k: v for k, v in (real[0].get("with") or {}).items() if v}
    if any(r["he"] == he and r["tool"] == tool for r in _rows("from-live.jsonl")):
        return None
    before = offline(he)
    if tool in SAFE and (not before or before[0] != tool):
        last = REFLEX.last
        REFLEX.learn(he, tool, given)
        REFLEX.last = last
    now = offline(he)
    said = {"id": turn, "time": int(time.time()), "he": he, "wish": " ".join(wish.split())[:200], "tool": tool, "with": given, "knew": bool(before and same(before[0], tool)), "way": "quick" if now and same(now[0], tool) else ""}
    if said["way"]:
        said["proven"] = said["time"]
    _write("from-live.jsonl", said)
    return said


async def learn(he: str, wish: str, turn: str) -> dict[str, Any] | None:
    """And when no quick way fits, it becomes an example for the brain on this computer."""
    import asyncio

    row = await asyncio.to_thread(from_live, he, wish, turn)
    if row and not row["way"]:
        from . import school

        given = ", ".join(f"{k}={str(v)[:60]!r}" for k, v in row["with"].items())
        await school.WAYS.add(f"“{row['he']}” → {row['tool']}({given})", field="his wishes", tool=row["tool"], teacher="Live", pupil="")
    return row


def same(a: str, b: str) -> bool:
    from .rehearse import like

    return like(a, b)


def offline(text: str) -> tuple[str, dict[str, str]] | None:
    """What is done with this sentence without the internet and without any brain. Nothing is carried out."""
    from . import rehearse

    return rehearse.quick(text)


# ── 2. The proof with the small brain, in quiet hours ──────────────────────


async def chosen(text: str) -> str:
    """Which tool the brain on this computer takes for a sentence. It only chooses; nothing runs."""
    from . import brain, school
    from .reflex import REFLEX
    from .tools import TOOLS

    ways = await school.similar(text)
    offered = list(dict.fromkeys([*(w["tool"] for w in ways or [] if w.get("tool") in TOOLS), *sorted(brain.demanded(text) & set(TOOLS)), *brain.tools_for(text)]))[:14]
    examples = "\n(Wishes like this one before, and what was right: " + "; ".join(str(w.get("text", ""))[:160] for w in (ways or [])[:3]) + ")" if ways else ""
    async for piece in brain._ollama([{"role": "system", "content": brain.LOCAL_PROMPT}, {"role": "user", "content": text + REFLEX.told(text) + examples}], offered, await brain.fitting(brain.MODEL)):
        if isinstance(piece, brain.Call):
            return piece.name
    return ""


async def step() -> str:
    """One sentence that he said to Live and that is not proven yet: does it work without the internet?"""
    now = time.time()
    open_ = [r for r in _rows("from-live.jsonl") if r.get("he") and not r.get("proven") and r.get("tried", 0) < 3 and now - r.get("at", 0) > 20 * 3600]
    if not open_:
        return ""
    row = open_[0]
    found = offline(row["he"])
    way = "quick" if found and same(found[0], row["tool"]) else ""
    if not way:
        took = await chosen(row["he"])
        way = "brain" if took and same(took, row["tool"]) else ""
    _write("from-live.jsonl", {"id": row["id"], "tried": row.get("tried", 0) + 1, "at": int(now), **({"way": way, "proven": int(now)} if way else {})})
    return f"“{row['he'][:60]}”, said to Live: " + ("understood without the internet" if way else "not understood without the internet yet")


# ── 3. Notes that lay before a good answer ─────────────────────────────────


def worked(notes: list[str], turn: str) -> None:
    if notes and turn:
        _write("notes-used.jsonl", {"id": turn, "time": int(time.time()), "notes": notes[:4]})


def _spoiled() -> set[str]:
    """Answers to which he objected, by word or with the thumb."""
    from .deeds import DEEDS

    bad = {r["id"] for r in DEEDS.rows(60) if r.get("good") is False}
    for name in ("mistakes.jsonl", "feedback.jsonl"):
        bad |= {str(r.get("id")) for r in _rows(name) if name == "mistakes.jsonl" or r.get("good") is False}
    return bad


def used(days: float = 60) -> dict[str, dict[str, int]]:
    """Note → how often it helped, and when last."""
    out: dict[str, dict[str, int]] = {}
    bad, since = _spoiled(), time.time() - days * 86400
    for row in _rows("notes-used.jsonl"):
        if row.get("time", 0) < since or row.get("id") in bad:
            continue
        for note in row.get("notes", []):
            one = out.setdefault(note, {"n": 0, "last": 0})
            one["n"], one["last"] = one["n"] + 1, max(one["last"], int(row["time"]))
    return out


# ── 4. Day by day ──────────────────────────────────────────────────────────


def _day(when: float) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(when))


def days(most: int = 14) -> dict[str, dict[str, Any]]:
    """{day: {done, failed, ways, live, proven, notes, faults, slow}}: what was really written down on that day."""
    from . import honest
    from .deeds import DEEDS

    out: dict[str, dict[str, Any]] = {}
    one = lambda when: out.setdefault(_day(when), {"done": 0, "failed": 0, "live": 0, "proven": 0, "helped": 0, "faults": 0, "quick": 0, "wrong": []})  # noqa: E731
    for r in DEEDS.rows(most + 1):
        d = one(r["time"])
        if r.get("good") is True:
            d["done"] += 1
            d["quick"] += r.get("model") == "instant"
        elif r.get("good") is False:
            d["failed"] += 1
            if len(d["wrong"]) < 12:
                d["wrong"].append({"asked": r["asked"][:120], "why": r.get("class", ""), "mended": bool(r.get("solved") or (r.get("idea") or {}).get("tool"))})
    for r in _rows("from-live.jsonl"):
        if r.get("he"):
            one(r["time"])["live"] += 1
        if r.get("proven"):
            one(r["proven"])["proven"] += 1
    bad = _spoiled()
    for r in _rows("notes-used.jsonl"):
        if r.get("id") not in bad:
            one(r["time"])["helped"] += 1
    for day, faults in honest.caught_days(most).items():
        if day in out:
            out[day]["faults"] = sum(faults.values())
    return dict(sorted(out.items(), reverse=True)[:most])


def shown() -> dict[str, Any]:
    """For the page."""
    rows = [r for r in _rows("from-live.jsonl") if r.get("he")]
    how = Counter(r.get("way") or "open" for r in rows)
    return {
        "live": len(rows), "quick": how["quick"], "brain": how["brain"], "open": how["open"],
        "lately": [{k: r.get(k) for k in ("he", "tool", "way", "time", "knew")} for r in rows[-12:]][::-1],
    }  # fmt: skip
