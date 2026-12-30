"""The one part of Jinn's brain that is really trained on this laptop: which tool does a wish need?

The models inside Jinn stay as their makers trained them. This is a small layer of Jinn's own in
front of them: it has read thousands of wishes in Bangla and English, each with the tool that is
right for it, and its weights change every time it is trained. A training takes under a minute and
needs no graphics card.

Where the wishes come from: people's own sentences from the open set MASSIVE, sentences written by
Nemotron (its licence allows learning from it), and what Saif himself judged. His own lines stay in
one file on this laptop and are never sent anywhere.

Nothing gets worse unseen: new weights are used only when they do at least as well as the old ones
in the exams, and no sentence of an exam, or one that is nearly the same, is ever studied.

By hand:  python -m jinn.chooser --write 4     new sentences from Nemotron, then training
          python -m jinn.chooser               training only
"""

from __future__ import annotations

import argparse
import asyncio
import gzip
import json
import re
import time
import zlib
from pathlib import Path

import numpy as np

from .knowledge import FOLDER, SIZE, embed

TALK = "talk"  # no tool: he wants an answer, a story, a translation, advice
HASHED = 4096
_MASSIVE = "https://huggingface.co/datasets/mteb/amazon_massive_intent/resolve/main/train/{}.json.gz"
_MEANS = {
    "play_music": "play_video", "audio_volume_up": "set_volume", "audio_volume_down": "set_volume", "audio_volume_mute": "set_volume",
    "datetime_query": "current_time", "email_sendemail": "send_message", "qa_maths": "calculate",
    "qa_definition": TALK, "general_joke": TALK, "cooking_recipe": TALK, "general_greet": TALK,
}  # fmt: skip
_STYLES = (
    "short and direct, two to six words, the way one speaks to a machine",
    "natural and a little long, with a reason or a detail around the wish, as one speaks to a friend",
    "spoken carelessly: with fillers, a word said twice, a small slip of the tongue, or a word that speech recognition wrote slightly wrong",
    "indirect: he says what he needs or what bothers him and does not name the action itself",
)
_net: dict = {"seen": 0.0}


def _file(name: str) -> Path:
    return FOLDER / name


def _rows(name: str) -> list[dict]:
    try:
        return [json.loads(line) for line in _file(name).read_text("utf-8").splitlines() if line.strip()]
    except FileNotFoundError:
        return []


# ── From words to numbers ─────────────────────────────────────────────────


def _letters(text: str) -> np.ndarray:
    """Pieces of the words themselves: they see “volume” or “ভলিউম” even when the sentence is odd."""
    row = np.zeros(HASHED, np.float32)
    for word in re.findall(r"[\w\u0980-\u09ff]+", text.lower()):
        padded = f"<{word}>"
        for size in (3, 4, 5):
            for i in range(max(1, len(padded) - size + 1)):
                row[zlib.crc32(padded[i : i + size].encode()) % HASHED] += 1
        row[zlib.crc32(f"={word}".encode()) % HASHED] += 2
    row = np.sqrt(row)
    return row / max(float(np.linalg.norm(row)), 1e-6)


def _together(meaning: np.ndarray, texts: list[str]) -> np.ndarray:
    return np.hstack([meaning, np.stack([_letters(t) for t in texts]) * 0.8]).astype(np.float32)


async def _meanings(texts: list[str]) -> np.ndarray:
    """Their numbers from the small embedding model. Kept, because the same sentences come every time."""
    kept = _file("chooser-seen.npz")
    known: dict[str, np.ndarray] = {}
    if kept.exists():
        with np.load(kept, allow_pickle=False) as old:
            known = dict(zip(old["texts"].tolist(), old["points"], strict=True))
    new = [t for t in dict.fromkeys(texts) if t not in known]
    for i in range(0, len(new), 32):
        rows = await embed(new[i : i + 32], question=True)
        if rows is None:
            raise RuntimeError("The embedding model does not answer")
        known |= dict(zip(new[i : i + 32], rows, strict=True))
        await asyncio.sleep(0.15)  # the laptop is his
    if new:
        np.savez(kept, texts=np.array(list(known)), points=np.stack(list(known.values())).astype(np.float16))
    return np.stack([known[t] for t in texts]).astype(np.float32)


# ── What it studies ───────────────────────────────────────────────────────


async def write(rounds: int = 4, say=print, weak: list[str] | None = None) -> int:
    """Nemotron writes sentences for every tool, in several ways of speaking."""
    from . import school
    from .tools import TOOLS

    names = [n for n in weak or TOOLS if n in TOOLS and n not in school._NOT_ASKED]
    known = {r["text"] for r in _rows("chooser.jsonl")}
    gate, count = asyncio.Semaphore(3), 0

    async def some(part: list[str], style: str) -> list[dict]:
        listed = "\n".join(f"- {n}: {TOOLS[n].description}" for n in part)
        ask = f"""Saif talks to the assistant on his Linux laptop. These are some of its tools:
{listed}

For each tool write 12 sentences he could say, for which exactly this tool is right: 5 in English, 6 in Bangla (Bengali script, with the English words people really use) and 1 in Bangla written in Latin letters.
Way of speaking: {style}.
Vary names, things and wording strongly; no two sentences may begin alike. Never name the tool. Every sentence must be complete without an earlier conversation.
Answer only with JSON: {{"tool name": ["sentence", ...], ...}}"""
        async with gate:
            try:
                said = await school.ask_teacher(ask, 6000)
                found = json.loads(said[said.index("{") : said.rindex("}") + 1])
            except (ValueError, school.brain.BrainError) as exc:
                say(f"nothing for {part}: {type(exc).__name__}")
                return []
        return [{"text": s.strip(), "tool": n, "from": "Nemotron"} for n in part for s in found.get(n, []) if isinstance(s, str) and 3 < len(s) < 240]

    async def talk(style: str) -> list[dict]:
        ask = f"""Someone talks to an assistant on his laptop. Write 40 sentences that need no tool at all, only an answer in words: questions about how something works, stories, jokes, advice, feelings, translations, comparisons, ideas, explaining a word, small talk. 18 in English, 20 in Bangla (Bengali script), 2 in Bangla in Latin letters. Nothing about his files, his laptop, the time, sums, today's news, or doing something on a computer.
Way of speaking: {style}. Vary strongly. Answer only with JSON: ["sentence", ...]"""
        async with gate:
            try:
                said = await school.ask_teacher(ask, 5000)
                return [{"text": s.strip(), "tool": TALK, "from": "Nemotron"} for s in json.loads(said[said.index("[") : said.rindex("]") + 1]) if isinstance(s, str) and 3 < len(s) < 240]
            except (ValueError, school.brain.BrainError):
                return []

    jobs = [some(names[i : i + 4], _STYLES[(r if not weak else int(time.time())) % 4]) for r in range(rounds) for i in range(0, len(names), 4)] + [talk(_STYLES[r % 4]) for r in range(rounds)]
    for done in asyncio.as_completed(jobs):
        rows = [r for r in await done if r["text"] not in known]
        known |= {r["text"] for r in rows}
        with _file("chooser.jsonl").open("a", encoding="utf-8") as out:
            out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        count += len(rows)
        say(f"{count} sentences")
    return count


async def public(each: int = 90) -> list[dict]:
    """Sentences that real people wrote, in Bangla and in English (MASSIVE)."""
    kept = _file("massive.json")
    if not kept.exists():
        import aiohttp

        rows: list[dict] = []
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90)) as http:
            for language in ("bn", "en"):
                async with http.get(_MASSIVE.format(language)) as reply:
                    reply.raise_for_status()
                    raw = [json.loads(x) for x in gzip.decompress(await reply.read()).decode().splitlines()]
                count: dict[str, int] = {}
                for one in raw:
                    tool = _MEANS.get(one["label"])
                    if tool and count.get(one["label"], 0) < each:
                        count[one["label"]] = count.get(one["label"], 0) + 1
                        rows.append({"text": one["text"], "tool": tool, "from": "MASSIVE"})
        kept.write_text(json.dumps(rows, ensure_ascii=False), "utf-8")
    return json.loads(kept.read_text("utf-8"))


def exams() -> dict[str, list[tuple[str, str]]]:
    """Never studied. The first is the one the two models take as well."""
    from . import school

    second = school._load("wishes-second.json", [])
    from .words import latin

    first = [(w["wish"], w["tool"]) for w in school.wishes(exam=True)] + [(w["wish"], w["tool"]) for w in second]
    typed = [(latin(text), tool) for text, tool in first if re.search(r"[\u0980-\u09ff]", text)]  # the same Bangla wishes as people type them
    return {"latin": typed, "first": [(w["wish"], w["tool"]) for w in school.wishes(exam=True)], "second": [(w["wish"], w["tool"]) for w in second]}


# ── Training ──────────────────────────────────────────────────────────────


def _soft(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def fit(x: np.ndarray, y: np.ndarray, kinds: int, weight: np.ndarray, turns: int = 350, hold: float = 2e-5) -> tuple[np.ndarray, np.ndarray]:
    """One layer, learned by going downhill (Adam). weight: how much each sentence counts."""
    w, b = np.zeros((x.shape[1], kinds), np.float32), np.zeros(kinds, np.float32)
    goal = np.eye(kinds, dtype=np.float32)[y] * 0.95 + 0.05 / kinds
    m = [np.zeros_like(w), np.zeros_like(b)]
    v = [np.zeros_like(w), np.zeros_like(b)]
    weight = (weight / weight.sum()).astype(np.float32)[:, None]
    for t in range(1, turns + 1):
        off = (_soft(x @ w + b) - goal) * weight
        for i, (value, slope) in enumerate(((w, x.T @ off + hold * w), (b, off.sum(0)))):
            m[i] = 0.9 * m[i] + 0.1 * slope
            v[i] = 0.999 * v[i] + 0.001 * slope * slope
            value -= 0.05 * (m[i] / (1 - 0.9**t)) / (np.sqrt(v[i] / (1 - 0.999**t)) + 1e-8)
    return w, b


async def train(say=print) -> dict:
    """Learn from everything that is there; keep it only when it is not worse than what is in use."""
    from . import school
    from .words import latin

    tests = exams()
    asked = [text for rows in tests.values() for text, _ in rows]
    rows = _rows("chooser.jsonl") + await public() + [{"text": w[k], "tool": w["tool"], "from": "Nemotron"} for w in school.wishes(exam=False) for k in ("wish", "second")]
    rows += [r | {"from": "a task that went well"} for r in _rows("proved.jsonl") if r.get("tool")]
    rows += [{"text": r["text"], "tool": r["tool"], "from": "his wishes, said in other ways"} for r in _rows("phrases.jsonl") if r.get("tool") and not r.get("clash")]
    rows += [r | {"from": "Saif"} for r in _rows("judged.jsonl") if r.get("tool")]
    rows += [r | {"text": latin(r["text"]), "from": "in Latin letters"} for i, r in enumerate(rows) if i % 2 == 0 and re.search(r"[\u0980-\u09ff]", r["text"]) and r["from"] != "Saif"]
    rows = list({r["text"]: r for r in rows if r["text"] not in set(asked)}.values())
    x = _together(await _meanings([r["text"] for r in rows]), [r["text"] for r in rows])
    if asked:  # what is nearly an exam question is thrown out too
        seen = await _meanings(asked)
        far = (x[:, :SIZE] @ seen.T).max(axis=1) < 0.95
        rows, x = [r for r, ok in zip(rows, far, strict=True) if ok], x[far]
    names = sorted({r["tool"] for r in rows})
    y = np.array([names.index(r["tool"]) for r in rows])
    count = np.bincount(y, minlength=len(names))
    weight = np.array([(3.0 if r["from"] == "Saif" else 1.0) / np.sqrt(count[k]) for r, k in zip(rows, y, strict=True)], np.float32)
    began = time.monotonic()
    w, b = await asyncio.to_thread(fit, x, y, len(names), weight)
    new = {"names": np.array(names), "w": w, "b": b}
    marks = {}
    for name, test in tests.items():
        if test:
            marks[name] = await _mark(new, test) | {"before": (await _mark(_net, test))["right"] if load() else None}
    old = sum(m["before"] or 0 for m in marks.values())
    better = not load() or sum(m["right"] for m in marks.values()) >= old
    if better:
        np.savez(_file("chooser-new.npz"), **new)
        _file("chooser-new.npz").replace(_file("chooser.npz"))
    told = {"time": int(time.time()), "sentences": len(rows), "his": sum(r["from"] == "Saif" for r in rows), "tools": len(names), "seconds": round(time.monotonic() - began, 1), "exams": marks, "used": better}
    book = school.record()
    book.setdefault("own", []).append(told)
    school._save("school.json", book)
    said = ", ".join(f"{m['right']} of {m['of']}" for m in marks.values())
    school.tell(f"Jinn's own layer studied {len(rows):,} sentences and got {said}" + ("" if better else ". That was worse than before, so the old weights stay"), kind="own", to="jinn", ok=better, kept=better)
    say(told)
    return told


async def grow(say=lambda _: None) -> str:
    """A quiet step: new sentences for the tools it mixes up most, then a new training."""
    from . import school

    seen = [r["tool"] for r in _rows("chooser.jsonl")]
    if school.brain.nvidia_key():
        await write(1, say, weak=await _weak())
    told = await train(say)
    return f"{told['sentences']} sentences (before {len(seen)}), {'new weights in use' if told['used'] else 'the old weights stay'}"


async def _weak(most: int = 8) -> list[str]:
    """Which tools does it mix up? Asked with sentences it was not trained on, never with an exam."""
    rows = _rows("chooser.jsonl")
    if len(rows) < 200:
        return []
    texts = [r["text"] for r in rows]
    names = sorted({r["tool"] for r in rows})
    x, y = _together(await _meanings(texts), texts), np.array([names.index(r["tool"]) for r in rows])
    away = np.arange(len(rows)) % 4 == int(time.time()) % 4
    w, b = await asyncio.to_thread(fit, x[~away], y[~away], len(names), np.ones(int((~away).sum()), np.float32), 120)
    ok = (x[away] @ w + b).argmax(1) == y[away]
    share = {n: float(ok[y[away] == i].mean()) for i, n in enumerate(names) if (y[away] == i).any() and n != TALK}
    return sorted(share, key=share.get)[:most]


async def _mark(net: dict, test: list[tuple[str, str]]) -> dict:
    texts = [t for t, _ in test]
    p = _soft(_together(await _meanings(texts), texts) @ net["w"] + net["b"])
    names = net["names"].tolist()
    order = p.argsort(axis=1)[:, ::-1]
    firsts = [names[o[0]] for o in order]
    return {
        "right": sum(f == tool for f, (_, tool) in zip(firsts, test, strict=True)), "of": len(test),
        "among3": sum(tool in [names[i] for i in o[:3]] for o, (_, tool) in zip(order, test, strict=True)),
        "wrong": [[t, tool, f, round(float(p[i].max()), 2)] for i, (f, (t, tool)) in enumerate(zip(firsts, test, strict=True)) if f != tool],
    }  # fmt: skip


# ── In use ────────────────────────────────────────────────────────────────


def load() -> bool:
    try:
        changed = _file("chooser.npz").stat().st_mtime
    except FileNotFoundError:
        return False
    if changed != _net["seen"]:
        with np.load(_file("chooser.npz"), allow_pickle=False) as file:
            _net.update({k: file[k] for k in ("names", "w", "b")}, seen=changed)
    return True


async def pick(text: str, count: int = 3) -> list[tuple[str, float]]:
    """The tools this wish most likely needs, best first, each with how sure it is. “talk” means none."""
    if not load():
        return []
    from .words import banglish

    texts = [text, bangla] if (bangla := banglish(text)) else [text]  # “gaan ta chalao” is read in both scripts
    at = await embed(texts, question=True)
    if at is None:
        return []
    p = _soft(_together(at, texts) @ _net["w"] + _net["b"]).mean(axis=0)
    return [(str(_net["names"][i]), round(float(p[i]), 3)) for i in p.argsort()[::-1][:count]]


async def _main() -> None:
    import jinn.server  # noqa: F401  (all tools)

    from . import school

    say = argparse.ArgumentParser()
    say.add_argument("--write", type=int, default=0)
    say.add_argument("--second", action="store_true", help="write the second exam")
    asked = say.parse_args()
    FOLDER.mkdir(parents=True, exist_ok=True)
    if asked.second and not _file("wishes-second.json").exists():
        first = _file("wishes.json").read_text("utf-8")
        try:
            rows = await school.make_wishes(3)
            fresh = rows[len(json.loads(first)) :]
        finally:
            _file("wishes.json").write_text(first, "utf-8")
        school._save("wishes-second.json", fresh)
        print(f"second exam: {len(fresh)}")
    if asked.write:
        await write(asked.write)
    await train()


if __name__ == "__main__":
    asyncio.run(_main())
