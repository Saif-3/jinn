"""The school of the models: what one of them can do, the others learn.

All of Jinn's brains get the same task. The answer is checked by something that is no opinion:
the tests of a program, the number of a sum, the tool that two independent readings agree on.
Whoever was wrong gets a short lesson from one who was right: first from the other brain on
this laptop, and from the large one online only when both were wrong. The lesson is kept when
the pupil then solves a second task of the same kind that it has not seen; otherwise it is
thrown away. Kept lessons go into the same net from which every brain is helped when it answers.

What this is not: the weights inside the models stay as they are, that needs a graphics card.
Every checked pair is written to train.jsonl, so that such a training could start from it.
The tasks come from public sets and from the large model; nothing of Saif's is ever in them.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections import deque
from typing import Any

import aiohttp

from . import brain, commands
from .knowledge import FOLDER, Net
from .tools import TOOLS

WAYS = Net("ways")  # a wish, and the tool that was right for it
TEACHER = "nemotron"
PUPILS = {"gemma": brain.MODEL, "qwen": brain.LIGHT}
NAMES = {TEACHER: "Nemotron", "gemma": "Gemma 4", "qwen": "Qwen 3.5", "jinn": "Jinn's own layer"}
_ROWS = "https://datasets-server.huggingface.co/rows"
GANIT = {"dataset": "dipta007/Ganit", "config": "SFT", "split": "train"}  # sums in Bangla, Apache 2.0
EVENTS: deque[dict] = deque(maxlen=60)  # what the page shows, as it happens
_count = [0]
_running: list[asyncio.Task] = []


def tell(said: str, **what: Any) -> None:
    _count[0] += 1
    EVENTS.append({"at": _count[0], "time": int(time.time()), "said": said, **what})
    if "kept" in what or "ok" in what:
        FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (FOLDER / "diary.jsonl").open("a", encoding="utf-8") as book:
            book.write(json.dumps({"time": int(time.time()), "said": said, **what}, ensure_ascii=False) + "\n")


def _load(name: str, empty: Any) -> Any:
    try:
        return json.loads((FOLDER / name).read_text("utf-8"))
    except (FileNotFoundError, ValueError):
        return empty


def _save(name: str, what: Any) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = FOLDER / f"{name}.new"
    draft.write_text(json.dumps(what, ensure_ascii=False, indent=1), "utf-8")
    draft.replace(FOLDER / name)


def record() -> dict:
    return {"taught": 0, "passed": 0, "by": {}, "done": [], "exams": [], "agents": []} | _load("school.json", {})


# ── Asking a model ────────────────────────────────────────────────────────


async def ask_teacher(prompt: str, words: int = 1500, system: str = "", think: bool = False, quick: bool = False) -> str:
    """quick: when the large one is full, the smaller one answers instead of waiting. The large open model online (its licence allows learning from it). Waits when the free limit is reached."""
    key = brain.nvidia_key()
    if not key:
        raise brain.BrainError("There is no key for the online teacher")
    payload = {
        "model": brain.ONLINE_MODEL, "temperature": 0.4, "max_tokens": words, "chat_template_kwargs": {"enable_thinking": think},
        "messages": [*([{"role": "system", "content": system}] if system else []), {"role": "user", "content": prompt}],
    }  # fmt: skip
    for wait in (3, 12, 30, 0):
        if quick:
            payload["model"] = brain.large() if wait == 3 else brain.ONLINE_RESERVE
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=180)) as http:
            async with http.post(f"{brain.NVIDIA}/chat/completions", json=payload, headers={"Authorization": f"Bearer {key}"}) as reply:
                if reply.status == 200:
                    return (await reply.json())["choices"][0]["message"]["content"] or ""
        if brain.gone(payload["model"], reply.status) and payload["model"] != brain.large():
            payload["model"] = brain.large()
            continue
        if reply.status not in (429, 500, 502, 503) or not wait:
            break
        await asyncio.sleep(wait)
    raise brain.BrainError(f"The teacher does not answer (error {reply.status})")


async def ask_pupil(who: str, prompt: str, words: int = 400) -> str:
    said = ""
    async for piece in brain._ollama([{"role": "user", "content": prompt}], [], PUPILS[who], long=words > 400):
        if isinstance(piece, str):
            said += piece
    return said


async def pupil_ready(who: str) -> bool:
    """One brain at a time, and never when Saif's programs need the memory."""
    model, loaded = PUPILS[who], await brain._loaded()
    if model in loaded:
        return brain.free_memory() > 1.6
    for other in loaded & set(PUPILS.values()):
        await brain.unload(other)
    return brain.free_memory() > (brain.ROOM.get(PUPILS[who], brain.NEEDS))


async def choose(who: str, wish: str, help_: bool = True) -> tuple[str, dict]:
    """Which tool this brain takes for a wish. Nothing is carried out."""
    from . import chooser

    ways = await similar(wish) if help_ else []
    picks = await chooser.pick(wish) if help_ and who != TEACHER else []
    if who == TEACHER:
        prompt = "You are the assistant on Saif's Linux laptop. Call the one tool that does what he says."
        stream = brain._nvidia([{"role": "system", "content": prompt}, {"role": "user", "content": wish + told(ways)}], brain.nvidia_key() or "", False, True)
    else:
        offered = brain.narrowed(list(dict.fromkeys([*(w["tool"] for w in ways), *brain.tools_for(wish)])), picks)
        stream = brain._ollama([{"role": "system", "content": brain.LOCAL_PROMPT}, {"role": "user", "content": wish + told(ways) + brain.hint(picks)}], offered, PUPILS[who])
    try:
        async for piece in stream:
            if isinstance(piece, brain.Call):
                return piece.name, piece.arguments if isinstance(piece.arguments, dict) else {}
    finally:
        await stream.aclose()
    return "", {}


# ── Lessons about his wishes, used in real answers too ────────────────────


async def similar(wish: str, count: int = 2) -> list[dict]:
    """Wishes like this one, and what was right for them."""
    return [w for w in await WAYS.near(wish, count, 0.62) if w.get("tool") in TOOLS]


def told(ways: list[dict]) -> str:
    if not ways:
        return ""
    return "\n\n(What was right for similar wishes; use it only if it fits:\n" + "\n".join(f"- {w['text'][:320]}" for w in ways) + ")"


# ── The tasks ─────────────────────────────────────────────────────────────

_WISHES = """Saif talks to the assistant on his Linux laptop (KDE Plasma, Brave browser). These are some of its tools:
{tools}

For each of these tools write {many} wishes that he could say aloud, for which exactly this tool is right and no other one. Everyday words, as people speak: some short, some with a detail. About half in English, half in Bangla (Bengali script, English words are normal in it). Name files, folders, songs, people and programs where the tool needs one. Never name the tool itself. Every wish must be complete without an earlier conversation.
For every wish write a second one of the same kind with other words and other details.
Answer only with JSON: [{{"tool": "...", "wish": "...", "second": "...", "args": {{"name of value": "value for the first wish"}}}}]"""
_NOT_ASKED = {"change_program", "change_page", "edit_file", "look_at_page", "read_page", "click_on_page", "type_on_page", "forget"}  # need something that is open already


async def make_wishes(many: int = 4, say: Any = print) -> list[dict]:
    """The large model invents wishes, and must find the same tool again when it only sees the wish."""
    names = [n for n in TOOLS if n not in _NOT_ASKED]
    kept_before = _load("wishes.json", [])  # new ones come after the old ones, so the exam stays the same
    known = {w["wish"] for w in kept_before}
    drafts: list[dict] = []
    for i in range(0, len(names), 6):
        part = names[i : i + 6]
        listed = "\n".join(f"- {n}: {TOOLS[n].description}. Values: {', '.join(TOOLS[n].params) or 'none'}" for n in part)
        said = await ask_teacher(_WISHES.format(tools=listed, many=many), 6000)
        try:
            rows = json.loads(said[said.index("[") : said.rindex("]") + 1])
        except ValueError:
            say(f"unreadable: {part}")
            continue
        drafts += [r for r in rows if isinstance(r, dict) and r.get("tool") in part and all(isinstance(r.get(k), str) and 5 < len(r[k]) < 200 for k in ("wish", "second")) and r["wish"] not in known]
    gate = asyncio.Semaphore(3)

    async def agreed(row: dict) -> dict | None:
        if commands.match(row["wish"]) or commands.match(row["second"]):
            return None  # done at once, without any brain
        async with gate:
            for wait in (4, 20, 40, 0):
                try:
                    seen = [(await choose(TEACHER, row[k], help_=False))[0] for k in ("wish", "second")]
                    return row if seen == [row["tool"]] * 2 else None
                except brain.BrainError as exc:
                    if "limit" not in str(exc) or not wait:
                        return None
                    await asyncio.sleep(wait)
        return None

    kept = [r for r in await asyncio.gather(*map(agreed, drafts)) if r]
    say(f"{len(drafts)} wishes written, {len(kept)} confirmed by a second reading")
    _save("wishes.json", kept_before + kept)
    return kept_before + kept


def wishes(exam: bool) -> list[dict]:
    """Every fourth one is only for the exam and is never studied."""
    return [w for i, w in enumerate(_load("wishes.json", [])) if (i % 4 == 0) == exam]


async def bangla_sums() -> list[dict]:
    rows = _load("ganit.json", [])
    if not rows:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as http:
            for offset in (0, 100, 200, 300):
                async with http.get(_ROWS, params=GANIT | {"offset": offset, "length": 100}) as reply:
                    reply.raise_for_status()
                    rows += [{"question": r["row"]["problem"], "answer": str(r["row"]["bengali_solution"]), "level": r["row"].get("difficulty", "")} for r in (await reply.json())["rows"]]
        _save("ganit.json", rows)
    return rows


_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def number(text: str) -> float | None:
    found = re.findall(r"-?\d[\d,]*(?:\.\d+)?", text.translate(_DIGITS).split("####")[-1])
    return float(found[-1].replace(",", "")) if found else None


# ── Lessons ───────────────────────────────────────────────────────────────


def _keep_pair(field: str, ask: str, answer: str, teacher: str) -> None:
    with (FOLDER / "train.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps({"field": field, "user": ask, "assistant": answer, "from": NAMES[teacher]}, ensure_ascii=False) + "\n")


async def _why(teacher: str, row: dict, wrong: str) -> str:
    """The rule behind it in one sentence, from whoever was right."""
    prompt = f"An assistant on a laptop heard: “{row['wish']}”. Right was the tool {row['tool']} ({TOOLS[row['tool']].description}). It wrongly took {wrong or 'no tool'}{f' ({TOOLS[wrong].description})' if wrong in TOOLS else ''}. Give the general rule for wishes of this kind in one short English sentence of at most 22 words. Only the sentence."
    said = await (ask_teacher(prompt, 80) if teacher == TEACHER else ask_pupil(teacher, prompt, 60))
    return re.sub(r"\s+", " ", said).strip().strip('"“”')[:200]


async def tool_lesson(rows: list[dict], book: dict) -> None:
    """Both brains of the laptop get the same wishes; then those who were right teach those who were wrong."""
    took: dict[str, dict[str, str]] = {}
    for who in PUPILS:
        if not await pupil_ready(who):
            tell(f"{NAMES[who]} stays outside: the laptop needs its memory", kind="skip", to=who)
            continue
        took[who] = {}
        for row in rows:
            took[who][row["wish"]] = (await choose(who, row["wish"]))[0]
    for who in took:
        wrong = [r for r in rows if took[who][r["wish"]] != r["tool"]]
        lessons = []
        for row in wrong:
            other = next((w for w in took if w != who and took[w][row["wish"]] == row["tool"]), TEACHER)
            rule = await _why(TEACHER, row, took[who][row["wish"]])  # who was right decides whom it learns from; the sentence is best written by the large one
            args = json.dumps(row.get("args") or {}, ensure_ascii=False)
            lessons.append((other, row, f"“{row['wish']}” → {row['tool']} {args}. {rule}"))
        if lessons and not await pupil_ready(who):
            continue
        for teacher, row, text in lessons:
            note = {"text": text, "tool": row["tool"]}
            offered = list(dict.fromkeys([row["tool"], *brain.tools_for(row["second"])]))
            again = ""
            stream = brain._ollama([{"role": "system", "content": brain.LOCAL_PROMPT}, {"role": "user", "content": row["second"] + told([note])}], offered, PUPILS[who])
            async for piece in stream:
                if isinstance(piece, brain.Call):
                    again = piece.name
                    break
            await stream.aclose()
            passed = again == row["tool"]
            kept = passed and await WAYS.add(text, field="tools", tool=row["tool"], teacher=teacher, pupil=who)
            _mark(book, teacher, who, passed)
            if passed:
                _keep_pair("tools", row["wish"], json.dumps({"tool": row["tool"], "arguments": row.get("args") or {}}, ensure_ascii=False), teacher)
            tell(
                f"{NAMES[teacher]} taught {NAMES[who]}: {TOOLS[row['tool']].label.lower()}. {'It passed the second task.' if passed else 'It did not help, so it was thrown away.'}",
                kind="teach", to=who, field="tools", ok=passed, kept=bool(kept), ask=row["wish"], right=TOOLS[row["tool"]].label, by="two separate readings", rule=text.split(". ", 1)[-1][:200], second=row["second"],
                answers={w: {"said": TOOLS[took[w][row["wish"]]].label if took[w][row["wish"]] in TOOLS else "no tool", "ok": took[w][row["wish"]] == row["tool"]} for w in took}, **{"from": teacher},
            )  # fmt: skip
            if not passed:
                from . import judge

                judge.put_wish(row["wish"], [row["tool"], *(t for t in (took[w][row["wish"]] for w in took) if t in TOOLS)], why="The brains did not agree what this means")


async def sum_lesson(rows: list[dict], book: dict) -> None:
    """Sums in Bangla. The number decides."""
    from .knowledge import NOTES

    end = "\nছোট ছোট ধাপে করো। শেষে লেখো: #### সংখ্যা"
    right = {row["question"]: number(row["answer"]) for row in rows}
    took: dict[str, dict[str, bool]] = {}
    for who in PUPILS:
        if await pupil_ready(who):
            took[who] = {r["question"]: number(await ask_pupil(who, r["question"] + end)) == right[r["question"]] for r in rows[::2]}
    for who in took:
        for i, row in enumerate(rows[::2]):
            if took[who][row["question"]]:
                continue
            second = rows[i * 2 + 1]
            teacher = next((w for w in took if w != who and took[w][row["question"]]), TEACHER)
            way = await ask_teacher(f"A pupil could not solve this sum:\n{row['question']}\nThe right solution:\n{row['answer'][:900]}\nWrite the general method for sums of this kind in Bangla, at most 45 words, without the numbers of this sum. Only the method.", 260)
            if not await pupil_ready(who):
                return
            passed = number(await ask_pupil(who, f"পদ্ধতি: {way}\n\n{second['question']}{end}")) == right[second["question"]]
            kept = passed and await NOTES.add(f"অঙ্কের পদ্ধতি: {way.strip()}", field="math", source="Ganit (Apache 2.0)", teacher=teacher)
            _mark(book, teacher, who, passed)
            if passed:
                _keep_pair("bangla-math", row["question"], row["answer"], teacher)
            tell(
                f"{NAMES[teacher]} taught {NAMES[who]}: a sum in Bangla. {'It passed the second task.' if passed else 'It did not help, so it was thrown away.'}",
                kind="teach", to=who, field="math", ok=passed, kept=bool(kept), ask=row["question"][:240], right=f"{right[row['question']]:g}" if right[row["question"]] is not None else "", by="the number", rule=way.strip()[:260], second=second["question"][:240],
                answers={w: {"said": "right number" if took[w][row["question"]] else "wrong number", "ok": took[w][row["question"]]} for w in took}, **{"from": teacher},
            )  # fmt: skip


def _mark(book: dict, teacher: str, who: str, passed: bool) -> None:
    book["taught"] += 1
    book["passed"] += passed
    way = book["by"].setdefault(f"{teacher}>{who}", [0, 0])
    way[0] += 1
    way[1] += passed


async def exam(who: str, size: int = 30, help_: bool = True) -> dict:
    """The same wishes every time, never studied. Which tool does it take?"""
    rows, right, wrong = wishes(exam=True)[:size], 0, []
    began = time.monotonic()
    for row in rows:
        tool = (await choose(who, row["wish"], help_))[0]
        right += tool == row["tool"]
        if tool != row["tool"]:
            wrong.append([row["wish"], row["tool"], tool])
    return {"time": int(time.time()), "who": who, "help": help_, "lessons": len(WAYS.notes) if help_ else 0, "right": right, "of": len(rows), "seconds": round((time.monotonic() - began) / max(1, len(rows)), 1), "wrong": wrong}


async def agent_exam(who: str) -> dict:
    """Can it build an agent? It writes one, and tests that it has not seen decide."""
    from .agent_exam import measure

    said = await measure(who, lambda prompt: ask_teacher(prompt, 3000) if who == TEACHER else ask_pupil(who, prompt, 1200))
    return {"time": int(time.time()), "who": who, **said}


async def term(rounds: int = 1, size: int = 6, step_aside: Any = None) -> str:
    """Some rounds of school. step_aside: a function that says whether Saif needs the laptop now."""
    if not _load("wishes.json", []):
        tell("Nemotron writes the tasks", kind="begin", to=TEACHER)
        await make_wishes(say=lambda said: tell(said, kind="note", to=TEACHER))
    book = record()
    for turn in range(rounds):
        if step_aside and await step_aside():
            return "Saif needs the laptop"
        if len(book["done"]) % 3 == 2:
            all_ = await bangla_sums()
            at = (len(book["done"]) // 3 * size) % max(1, len(all_) - size)
            tell("Sums in Bangla", kind="begin", to="gemma")
            await sum_lesson(all_[at : at + size], book)
        else:
            open_ = [w for w in wishes(exam=False) if w["wish"] not in book["seen"]] if book.get("seen") else wishes(exam=False)
            if not open_:
                book["seen"], open_ = [], wishes(exam=False)
            rows = open_[:size]
            tell("Which tool is right?", kind="begin", to="gemma")
            await tool_lesson(rows, book)
            book["seen"] = [*book.get("seen", []), *(r["wish"] for r in rows)]
        book["done"].append(int(time.time()))
        _save("school.json", book)
        if len(book["done"]) % 12 == 0:  # now and then the same exams again, so that he sees whether it helps
            for who in PUPILS:
                if (step_aside and await step_aside()) or not await pupil_ready(who):
                    continue
                tell(f"{NAMES[who]} takes its exam", kind="exam", to=who)
                book["exams"].append({k: v for k, v in (await exam(who, 36)).items() if k != "wrong"})
                book["agents"].append(await agent_exam(who))
                _save("school.json", book)
    return "done"


# ── For the page ──────────────────────────────────────────────────────────


def running() -> bool:
    return bool(_running and not _running[0].done())


def start(rounds: int = 3) -> str:
    if running():
        return "School is on already."

    async def go() -> None:
        try:
            await term(rounds)
            tell("School is over for now", kind="end", to="gemma")
        except (brain.BrainError, aiohttp.ClientError, asyncio.TimeoutError, OSError) as exc:
            tell(f"School stopped: {exc}", kind="end", to="gemma")

    _running[:] = [asyncio.create_task(go())]
    return "The models begin to teach each other. Every line you see is a real lesson."


def stop() -> str:
    if running():
        _running[0].cancel()
    return "School is over."


ABOUT = {
    TEACHER: "The large one, online. It teaches when both others were wrong. It never sees private things.",
    "gemma": "On this laptop. It answers when something must stay here, and studies by itself.",
    "qwen": "On this laptop. Lighter on memory, and quicker at programs.",
}


def lately(count: int = 40) -> list[dict]:
    """The last things that happened, also those of earlier days."""
    try:
        rows = [json.loads(line) for line in (FOLDER / "diary.jsonl").read_text("utf-8").splitlines()[-count:] if line.strip()]
    except FileNotFoundError:
        return []
    return rows


def shown(loaded: set[str]) -> dict:
    """How each model came along. Only what was measured, oldest first."""
    book = record()

    def tally(place: int, who: str) -> list[int]:
        ways = [count for way, count in book["by"].items() if way.split(">")[place] == who]
        return [sum(c[0] for c in ways), sum(c[1] for c in ways)]

    def history(kind: str, who: str) -> list[dict]:
        return [{k: e[k] for k in ("time", "right", "of")} for e in book.get(kind, []) if e["who"] == who][-20:]

    models = [
        {"id": who, "name": NAMES[who], "about": ABOUT[who], "here": PUPILS.get(who) in loaded, "teacher": who == TEACHER, "tools": history("exams", who), "agents": history("agents", who), "gave": tally(0, who), "got": tally(1, who)}
        for who in (TEACHER, *PUPILS)
    ]
    WAYS.load()
    from . import chooser

    own = [{"time": e["time"], "right": sum(m["right"] for m in e["exams"].values()), "of": sum(m["of"] for m in e["exams"].values()), "sentences": e["sentences"], "his": e.get("his", 0), "used": e["used"]} for e in book.get("own", []) if e.get("exams")]
    return {"taught": book["taught"], "passed": book["passed"], "ways": len(WAYS.notes), "models": models, "running": running(), "own": own[-20:], "layer": chooser.load()}
