"""Taught once, understood for the whole kind of work.

30 Dec 2026, Saif: “ami instructions diye valo kore bole jodi successful e korai, seta theke sikha ney to? Successful task execute
korar age mistakes gula bujhe same type er kajer jonne sikkha ney to? Ekta sekhale bujhe niye sikhe nite parbe to?”

Until then it did not. He had shown it how windows stand side by side, and it kept “Downloads left, Documents right”: the
example instead of what the example stood for. And what had gone wrong before was only remembered for the very same sentence.

A lesson here is made out of one piece of work in which something went wrong and then went right:

1. The record speaks, not a brain: which wishes, which steps, what failed, what he said to it, and which step ended it well. A
   lesson needs a wrong line AND a right line out of that record. Without a success nothing is learned as a way.
2. One brain says what kind of work it was, why the first ways were wrong, and the way that is right, with places left open for
   whatever he names the next time. It has to give six other wishes of the same kind, about other things.
3. Another brain that has not seen the record gets only the lesson and those wishes. It must find the right step and values. The
   same wishes are also tried WITHOUT the lesson. A lesson that does not help is not kept.
4. The next time he wants something of that kind, in whatever words, the lesson lies before the brain, the one on this computer
   too. If he objects it loses weight, and what he says then goes into a better one.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import unicodedata
import uuid
from typing import Any

import numpy as np

from . import guard
from .deeds import _LOOKING, DEEDS, _core, _one, _way
from .journal import JOURNAL
from .learning import DEFAULT_FOLDER, protests

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
FILE = DEFAULT_FOLDER / "taught.json"
SPAN = 20 * 60  # a piece of work: what lies closer together than this
NEAR, SURE = 0.62, 0.74  # how like a wish has to be to the lesson's own ones, by meaning; measured in tests/…/apprentice
_NEVER = {"power", "trash_file", "forget", "install_program", "run_command", "run_in_terminal", "send_mail"}  # no way of working is made of these
STATE: dict[str, Any] = {"used": ([], 0.0), "tried": {}}


# ── What happened, out of the record ──────────────────────────────────────


def record(minutes: float = 40, now: float = 0) -> list[dict[str, Any]]:
    """The last piece of work, line by line: what he said, what was done, what became of it."""
    now = now or time.time()
    rows = [{"time": r["time"], "he": r["asked"], "steps": r.get("steps", []), "good": r.get("good"), "class": r.get("class", ""), "his": r.get("his", ""), "home": r.get("home")} for r in DEEDS.rows(int((time.time() - now) / 86400) + 1) if -5 < now - r["time"] < minutes * 60]
    done = {" ".join(r["he"].split())[:80] for r in rows}
    rows += [{"time": e["time"], "he": e["he"], "steps": [], "good": None, "class": "", "his": "", "jinn": e.get("jinn", "")} for e in JOURNAL.events(minutes / 60 + (time.time() - now) / 3600) if e.get("kind") == "said" and e.get("he") and e["time"] <= now + 5 and " ".join(e["he"].split())[:80] not in done]
    rows.sort(key=lambda r: r["time"])
    out: list[dict[str, Any]] = []
    for r in reversed(rows):
        if out and out[-1]["time"] - r["time"] > SPAN / 2:
            break
        out.append(r)
    return out[::-1][-26:]


def ripe(rows: list[dict[str, Any]] | None = None) -> tuple[list[int], int] | None:
    """The numbers of the wrong lines and of the line that ended it well, or nothing: then there is nothing to learn yet."""
    rows = record() if rows is None else rows
    acts = [i for i, r in enumerate(rows) if any(s["tool"] not in _LOOKING | {"remember"} for s in r["steps"])]
    right = next((i for i in reversed(acts) if rows[i]["good"] is True and not any(protests(r["he"]) for r in rows[i + 1 : i + 3])), None)
    if right is None:
        return None
    want = _core(rows[right]["he"])
    wrong = []
    for i in range(right):
        r = rows[i]
        bad = r["good"] is False and r["steps"] or protests(r["he"]) and any(0 < i - j <= 3 for j in acts if j < i)
        near = bool(want & _core(r["he"])) or right - i <= 4
        if bad and near:
            wrong.append(i)
    return (wrong, right) if wrong else None


def _written(rows: list[dict[str, Any]]) -> str:
    out = []
    for i, r in enumerate(rows, 1):
        line = f"{i}. he: “{guard.clean(_one(r['he']))[:260]}”"
        if r["steps"]:
            line += f" | done: {guard.clean(_way(r['steps']))[:300]}" + "".join(f" (failed: {_one(s['why'])[:110]})" for s in r["steps"] if s.get("why"))[:240]
            line += " | the program saw: " + ("it was right" if r["good"] else f"WRONG ({r['class']})" if r["good"] is False else "nothing to judge")
        out.append(line + (f" | he said to it: “{r['his'][:140]}”" if r["his"] else ""))
    return "\n".join(out)


# ── The lesson ────────────────────────────────────────────────────────────

_TEACH = """An assistant works on a man's own computer, only through these tools:
{tools}

This is the program's true record of one piece of work. In it something went wrong, he explained, and then it went right (line {right}; wrong were {wrong}):
{lines}
{told}
Make ONE lesson out of it for the whole KIND of work, so that the next wish of this kind is right at the FIRST try, without him explaining it again. Two things must be kept apart:
- What CHANGES each time: the names, files, programs, words of this one wish. In the lesson they are only “whatever he names”.
- What STAYS: everything he laid down in his correction as the way it is always to be done (a place, a way of naming, an order, a tool, a manner). It stands in the lesson as a FIXED value, letter by letter, and he will not say it again. Today's date or time in a name means: the date or time of that day.
Only what the record shows; invent nothing.
Answer only with JSON:
{{"kind": "the kind of work, in at most ten words, without any name out of the record",
"rule": "one or two English sentences: when he wants …, do …, with whatever he names; and what must not be done, because …",
"rule_bn": "the same in simple spoken Bangla, as the assistant says it of itself to him: “আপনি … বললে আমি … করব, … করব না”, at most 30 words, without any name of a tool or other English term",
"why": "why the first ways were wrong, at most 25 words",
"steps": [{{"tool": "name", "with": {{"parameter": "the fixed part letter by letter, and <in such brackets> what changes>"}}}}],
"same": [six other wishes of the same kind about OTHER things, as short and careless as his FIRST wish in the record, and WITHOUT what he taught (he will not say it again; the assistant has to know it): two in Bangla letters, two in Bangla as people type it with Latin letters, two in English, each with real names and no gaps: {{"said": "...", "steps": [{{"tool": "name", "with": {{"parameter": "value"}}}}]}}],
"unlike": ["two wishes that sound alike but are another kind of work", "..."]}}
In “same” the values are exact, with the fixed part in them (today is {today}).
If the lines do not belong together, or nothing general can be learned, answer {{"kind": ""}}."""
_DO = """An assistant on a man's own computer works only through these tools (today is {today}):
{tools}
{lesson}
For each sentence below: which tool calls, in their order, with which values, do exactly what he wants?
{sentences}

Answer only with JSON: [{{"n": 1, "steps": [{{"tool": "name", "with": {{"parameter": "value"}}}}]}}, ...] one for each number."""


def _tools() -> str:
    from .tools import TOOLS

    return "\n".join(f"- {t.name}({', '.join(t.params)}): {t.description[:170]}" for t in TOOLS.values())


def _steps(given: Any) -> list[dict[str, Any]]:
    from .tools import TOOLS
    from .words import own_letters

    out = []
    for s in given if isinstance(given, list) else []:
        if not isinstance(s, dict) or not (tool := TOOLS.get(str(s.get("tool", "")))) or tool.name in _NEVER:
            return []
        have = s.get("with") if isinstance(s.get("with"), dict) else {}
        out.append({"tool": tool.name, "with": {k: own_letters(_one(str(v))[:200]) for k, v in have.items() if k in tool.params and v not in (None, "")}})
    return out[:4]


def _shown(steps: list[dict[str, Any]]) -> str:
    return " → ".join(f"{s['tool']}({', '.join(f'{k}={v!r}' for k, v in s['with'].items())})" for s in steps)


def _right(want: list[dict], have: Any, said: str = "", rule: str = "") -> bool:
    """The same tools in the same order, and in them everything that he named himself, and everything that the lesson lays down."""
    from .rehearse import like
    from .words import bones

    def named(want: dict, have: dict) -> bool:
        """The names he said, in whatever letters the examined brain writes them: রিপোর্ট and report are one."""
        flat = lambda d: re.findall(r"[\w\u0980-\u09ff]{2,}", _nfc(" ".join(map(str, d.values()))).casefold())  # noqa: E731
        spoken = f"{said} {rule} {time.strftime('%Y-%m-%d')}".casefold()
        need = {w for w in flat(want) if w in spoken} - {"the", "of", "side", "file", "folder", "window"}
        got = [bones(w) for w in flat(have)]
        hits = sum(any(b == g or len(b) > 2 and (b in g or g in b) and len(g) > 2 for g in got) for b in map(bones, need))
        return hits >= 0.6 * len(need)

    have = [s for s in _steps(have) if s["tool"] not in _LOOKING]
    want = [s for s in want if s["tool"] not in _LOOKING]
    return len(want) == len(have) and all(like(a["tool"], b["tool"]) and named(a["with"], b["with"]) for a, b in zip(want, have, strict=True))


async def _try(brain: Any, same: list[dict], lesson: str, rule: str) -> list[int] | None:
    from . import verify

    said, _ = await verify._asked(brain, _DO.format(today=time.strftime("%Y-%m-%d, %A"), tools=_tools(), lesson=f"\nWhat he has taught about such work: {lesson}\n" if lesson else "", sentences="\n".join(f"{i}. {s['said']}" for i, s in enumerate(same, 1))), 1300)
    told = verify._json(said)
    by = {int(t["n"]): t.get("steps") for t in told if isinstance(t, dict) and str(t.get("n", "")).isdigit()} if isinstance(told, list) else {}
    if not by:
        return None
    missed = [i for i, s in enumerate(same, 1) if not _right(s["steps"], by.get(i), s["said"], rule)]
    STATE["missed"] = [{"said": same[i - 1]["said"], "want": _shown(same[i - 1]["steps"]), "came": _shown(_steps(by.get(i)))} for i in missed]
    return missed


async def make(rows: list[dict[str, Any]], told: str = "", turn: int = 0) -> dict[str, Any] | None:
    """One brain makes the lesson. What the record does not carry is thrown away here."""
    from . import verify

    if not (found := ripe(rows)) or not (brains := verify.brains()):
        return None
    wrong, right = found
    if any(r.get("home") or not guard.may_go(r["he"]) for r in rows):
        rows = [r | ({"he": "(kept on this computer)", "steps": []} if r.get("home") or not guard.may_go(r["he"]) else {}) for r in rows]
    ask = _TEACH.format(today=time.strftime("%Y-%m-%d, %A"), tools=_tools(), right=right + 1, wrong=", ".join(str(i + 1) for i in wrong), lines=_written(rows), told=f"He then said what is to be learned: “{guard.clean(told)[:400]}”\n" if told else "")
    for brain in (brains * 3)[turn : turn + 2]:
        said, author = await verify._asked(brain, ask, 1700)
        made = verify._json(said)
        if isinstance(made, dict) and not made.get("kind"):
            return None
        if not isinstance(made, dict) or not isinstance(made.get("rule"), str) or len(made["rule"]) < 20:
            continue
        steps = _steps(made.get("steps"))
        did = {s["tool"] for s in rows[right]["steps"] if s.get("ok")}
        if not steps or not {s["tool"] for s in steps} <= did | _LOOKING:  # the way that really worked, and no other
            continue
        same = [{"said": _nfc(_one(s["said"]))[:160], "steps": st} for s in made.get("same", []) if isinstance(s, dict) and isinstance(s.get("said"), str) and (st := _steps(s.get("steps"))) and "<" not in _shown(st) and not re.search(r"\.\.\.|…|<", s["said"])][:6]
        if len(same) < 3 or guard.loosens(made["rule"]):
            continue
        return {
            "id": uuid.uuid4().hex[:8], "time": int(time.time()), "kind": _one(made["kind"])[:120], "rule": _one(made["rule"])[:420], "rule_bn": _nfc(_one(str(made.get("rule_bn", ""))))[:300], "why": _one(str(made.get("why", "")))[:200],
            "steps": steps, "same": same, "unlike": [_nfc(_one(str(u)))[:160] for u in made.get("unlike", []) if isinstance(u, str)][:3], "wrong": [w for w in dict.fromkeys(_way([s | {"ok": True} for s in rows[i]["steps"]])[:160] for i in wrong if rows[i]["steps"])][:3],
            "wishes": [guard.clean(_one(rows[i]["he"]))[:200] for i in (*wrong[-2:], right)], "by": author, "good": 0, "bad": 0,
        }  # fmt: skip
    return None


async def examine(lesson: dict[str, Any]) -> dict[str, Any]:
    """Does it help somebody who was not there? With and without it, the same wishes."""
    from . import verify

    brains = verify.brains()
    if not brains:
        return lesson
    judge = next((b for b in brains if b.__name__.strip("_") != lesson["by"].casefold()), brains[0])
    rule = f"{lesson['rule']} The way: {_shown(lesson['steps'])}"
    without, with_ = await _try(judge, lesson["same"], "", rule), await _try(judge, lesson["same"], rule, rule)
    if with_ is not None:
        of = len(lesson["same"])
        lesson["exam"] = {"with": of - len(with_), "without": of - len(without) if without is not None else 0, "of": of, "time": int(time.time())}
    return lesson


def _passed(lesson: dict[str, Any]) -> bool:
    e = lesson.get("exam")
    return bool(e) and e["with"] >= 0.65 * e["of"] and e["with"] >= e["without"]


# ── Kept and found again ──────────────────────────────────────────────────


def lessons() -> list[dict[str, Any]]:
    try:
        found = json.loads(FILE.read_text("utf-8"))
        return [r for r in found if isinstance(r, dict) and r.get("rule") and r.get("steps")] if isinstance(found, list) else []
    except (OSError, ValueError):
        return []


def _save(rows: list[dict[str, Any]]) -> None:
    from . import keep

    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    keep.save(FILE, json.dumps(rows[-200:], ensure_ascii=False, indent=1), over=True, room=FILE.parent / "taught-old")
    if os.name != "nt":
        FILE.chmod(0o600)


async def _points(lesson: dict[str, Any], of: str = "") -> list[list[int]]:
    from .knowledge import embed

    at = await embed(lesson["unlike"] if of else [lesson["kind"], *[s["said"] for s in lesson["same"]], *lesson["wishes"]]) if not of or lesson.get("unlike") else None
    return [] if at is None else np.round(at * 1000).astype(int).tolist()


def _close(points: list[list[int]], at: np.ndarray) -> float:
    if not points:
        return 0.0
    near = np.sort(np.asarray(points, np.float32) @ at / 1000)[::-1]
    return float(near[:2].mean())  # like two of its wishes, not only one by chance


async def keep_(lesson: dict[str, Any]) -> dict[str, Any]:
    """Into the book. One about the same kind of work is replaced, and lies under the new one as its earlier version."""
    lesson["points"], lesson["not_points"] = await _points(lesson), await _points(lesson, "unlike")
    rows, old = lessons(), None
    for r in rows:
        if r["id"] == lesson["id"] or {s["tool"] for s in r["steps"]} == {s["tool"] for s in lesson["steps"]} and (r.get("points") and lesson["points"] and _close(r["points"], np.asarray(lesson["points"][0], np.float32) / 1000) > 0.8 or len(_core(r["kind"]) & _core(lesson["kind"])) >= 0.6 * max(1, min(len(_core(r["kind"])), len(_core(lesson["kind"]))))):
            old = r
            break
    if old:
        rows.remove(old)
        if old["id"] != lesson["id"]:
            lesson["before"] = [*old.get("before", []), {"rule": old["rule"], "time": old["time"]}][-5:]
    _save([*rows, lesson])
    return lesson


async def like(text: str, tools: set[str] | None = None) -> list[tuple[float, dict[str, Any]]]:
    """The lessons that may be about the kind of work that this wish is, the nearest first. tools: those that this wish seems to need.

    Measured on 30 Dec 2026: the small model for meanings puts “sort the files by name” as near to “two windows side by side” as
    the next wish about windows, and Bangla in Latin letters far from everything. So its number is only one voice of three: the
    tools and the words are the others, and a large brain gets all the lessons there are and judges by itself."""
    from . import words
    from .knowledge import embed

    rows = [r for r in lessons() if r["bad"] <= r["good"] + 1]
    if not rows or len(text) < 5:
        return []
    ways = [text, *([b] if (b := words.banglish(text)) else [])]
    at = await embed(ways) if any(r.get("points") for r in rows) else None
    out = []
    for r in rows:
        meant = max(_close(r["points"], a) for a in at) if at is not None and r.get("points") else 0.0
        if at is not None and r.get("not_points") and max(float((np.asarray(r["not_points"], np.float32) @ a / 1000).max()) for a in at) > meant:
            meant -= 0.1  # nearer to a wish that only sounds alike
        mine = {s["tool"] for s in r["steps"]} | {w.split("(")[0] for w in r.get("wrong", [])}
        by_tool = 0.12 if tools and tools & mine else -0.08 if tools else 0.0
        common = max((len(_kinds(w) & _kinds(s)) for w in ways for s in (*[x["said"] for x in r["same"]], *r["wishes"])), default=0)
        out.append((round(meant + by_tool + min(3, common) * 0.07, 3), r))
    return sorted(out, key=lambda p: -p[0])


def _kinds(text: str) -> set[str]:
    """The words that say what kind of thing is wanted, their endings off: নোটটা and নোট are one."""
    from .reflex import core

    return {w for w in core(text) if len(w) > 2}


def told(found: list[tuple[float, dict[str, Any]]], online: bool) -> list[str]:
    """What stands before the brain. A large one sees every lesson and takes the one that fits; the one on this computer only the nearest, when it is near."""
    some = found[:24] if online else [f for f in found if f[0] >= NEAR][:1]
    if some and not online:  # written as a call, the small one copies it as text instead of calling (30 Dec 2026)
        r = some[0][1]
        near = r["same"][0]
        STATE["used"] = ([r["id"]], time.time())
        fixed = " and ".join(f"{k} “{v}”" for k, v in near["steps"][0]["with"].items())
        return [f"[{r['kind']}] {r['rule']} When he said “{near['said']}”, the tool {near['steps'][0]['tool']} got {fixed}. Call the tool; do not write its name."]
    out = []
    for n, (_, r) in enumerate(some):
        line = f"[{r['kind']}] {r['rule']} The way: {_shown(r['steps'])}." + (f" Wrong was: {'; '.join(r['wrong'])}." if r.get("wrong") and n < 4 else "")
        out.append(line + (" For example: " + "; ".join(f"“{s['said']}” → {_shown(s['steps'])}" for s in r["same"][:2]) if n < 3 else ""))
    STATE["used"] = ([r["id"] for score, r in some if score >= NEAR][:2], time.time())
    return out


def goes_wrong(found: list[tuple[float, dict[str, Any]]], tool: str) -> bool:
    """A quick way without a brain that this very lesson calls wrong."""
    return any(score >= SURE and any(w.startswith(tool) for w in r.get("wrong", [])) and all(s["tool"] != tool for s in r["steps"]) for score, r in found)


def counted(well: bool) -> None:
    """One that was near was there, and the work ended well; or he objected."""
    ids, at = STATE["used"]
    if not ids or time.time() - at > 300:
        return
    rows = lessons()
    for r in rows:
        if r["id"] in ids:
            r["good" if well else "bad"] += 1 if well else 2
    if not well:
        STATE["used"] = ([], 0.0)
    _save(rows)


# ── When it learns ────────────────────────────────────────────────────────


def _marked() -> set[str]:
    """The pieces of work that were looked at already, also before the last start: nobody is asked twice about the same one."""
    try:
        return set(json.loads(FILE.with_name("taught-seen.json").read_text("utf-8")))
    except (OSError, ValueError, TypeError):
        return set()


def _mark(*marks: str) -> None:
    STATE["tried"] |= dict.fromkeys(marks, time.time())
    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    FILE.with_name("taught-seen.json").write_text(json.dumps(sorted(_marked() | set(marks))[-900:]), "utf-8")


def pieces(days: int = 10) -> list[list[dict[str, Any]]]:
    """The last piece of work, and those of the days before that ended well after something had gone wrong; newest first, each once."""
    seen = _marked() | set(STATE["tried"]) | {r.get("mark") for r in lessons()}
    out, rows = [], sorted(DEEDS.rows(days), key=lambda r: r["time"])
    for i in range(len(rows) - 1, -1, -1):
        r = rows[i]
        if str(r["time"]) in seen or r.get("good") is not True or time.time() - r["time"] < 60 or not any(p.get("good") is False and r["time"] - p["time"] < SPAN for p in rows[max(0, i - 8) : i]):
            continue
        after = [p["time"] for p in rows[i + 1 : i + 3] if p["time"] - r["time"] < 180]
        piece = record(40, (after[-1] if after else r["time"]) + 4)
        if (found := ripe(piece)) and str(piece[found[1]]["time"]) not in seen:
            seen.add(str(piece[found[1]]["time"]))
            out.append(piece)
        if len(out) >= 3:
            break
    return out


async def step() -> str:
    """In the quiet: a piece of work that taught something, once. And lessons that were never examined."""
    from . import verify

    if verify.brains() and (some := pieces()):
        rows = some[0]
        if found := ripe(rows):
            mark = f"{rows[found[1]]['time']}"
            _mark(mark, *(str(r["time"]) for r in rows[: found[1]] if r["good"] is True))  # it was all before that brain, so none of it is asked again
            lesson = await make(rows)
            if lesson is None:
                return "looked at the last piece of work: nothing general to learn"
            lesson = await examine(lesson)
            if not _passed(lesson) and (other := await make(rows, turn=1)):  # the other brain tries to put it better
                lesson = await examine(other)
            if not _passed(lesson):
                return f"a lesson about “{lesson['kind']}” did not pass ({lesson.get('exam')})"
            await keep_(lesson | {"mark": mark})
            JOURNAL.add("rule", what=f"Learned from being taught: {lesson['rule'][:300]}")
            return f"learned from being taught: {lesson['kind']} ({lesson['exam']['with']} of {lesson['exam']['of']} new wishes right, without it {lesson['exam']['without']})"
    for r in lessons():
        if not r.get("exam"):
            lesson = await examine(dict(r))
            if not lesson.get("exam"):
                return ""
            if _passed(lesson):
                await keep_(lesson)
                return f"examined what he taught: {lesson['kind']} ({lesson['exam']['with']} of {lesson['exam']['of']}, without it {lesson['exam']['without']})"
            if r.get("his"):  # he taught it with his own words, so the examiner's opinion does not throw it out
                if (rows := record(600)) and ripe(rows) and (other := await make(rows, r["his"], turn=1)) and _passed(other := await examine(other)):
                    await keep_(other | {"mark": r.get("mark", ""), "his": r["his"]})
                    return f"put better what he taught: {other['kind']} ({other['exam']['with']} of {other['exam']['of']}, without it {other['exam']['without']})"
                await keep_(lesson)
                return f"what he taught about “{r['kind']}” is kept, but it does not help much yet ({lesson['exam']['with']} of {lesson['exam']['of']}, without it {lesson['exam']['without']})"
            _save([x for x in lessons() if x["id"] != r["id"]])
            return f"a lesson about “{r['kind']}” helped nobody and was taken out"
    return ""


async def from_his_word(fact: str) -> dict[str, Any] | None:
    """“Remember it like this”: said after something was taught. Not the example is kept but what it stands for."""
    rows = record()
    if not ripe(rows):
        return None
    try:
        lesson = await asyncio.wait_for(make(rows, fact), 60)
    except asyncio.TimeoutError:
        return None
    if lesson is None:
        return None
    right = ripe(rows)
    _mark(mark := f"{rows[right[1]]['time']}")  # type: ignore[index]
    lesson = await keep_(lesson | {"mark": mark, "his": guard.clean(fact)[:300]})
    JOURNAL.add("rule", what=f"Learned from being taught: {lesson['rule'][:300]}")
    return lesson


def say(lesson: dict[str, Any], bengali: bool) -> str:
    """How it was understood, said back to him, so that a wrong understanding is found at once and not a week later."""
    other = next((s["said"] for s in lesson["same"] if bool(re.search(r"[\u0980-\u09ff]", s["said"])) == bengali), lesson["same"][0]["said"])
    if bengali:
        rule = re.sub(r"\s*\b[a-z]+_[a-z_]+\b\s*(?:দিয়ে|ব্যবহার করে)?\s*", " ", lesson["rule_bn"] or lesson["rule"])  # the names of tools mean nothing to him
        return f"এভাবে বুঝলাম: {rule.rstrip('।. ')}। শুধু এই কাজে না, একই রকম সব কাজে। যেমন “{other}” বললেও এভাবেই করব। ঠিক বুঝেছি?"
    return f"This is how I understood it: {lesson['rule'].rstrip('. ')}. Not only for this, but for everything of that kind, for example “{other}”. Did I get it right?"
