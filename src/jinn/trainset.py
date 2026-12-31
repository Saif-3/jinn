"""The lesson book for a real training of the small model, on a graphics card somewhere else.

Each lesson is a whole little scene as Jinn's local brain meets it: the instructions, what was
said, the tools that are offered, and the right call with its values, or a short good answer when
no tool is needed. All of it comes from public sentences and from Nemotron, whose licence allows
learning from it. Nothing that Saif said, wrote or owns is in this file, and no exam question.

    python -m jinn.trainset          writes train-qwen.jsonl, about a quarter of an hour
"""

from __future__ import annotations

import asyncio
import json
import random
import re

from . import brain, chooser, school
from .knowledge import FOLDER

OUT = FOLDER / "train-qwen.jsonl"
_VALUES = """These sentences were said to an assistant on a laptop, and the right tool is known. Give the values for the call.
{rows}

The tools:
{tools}

Rules: values exactly as the person said them (names, numbers, search words), in the same language; leave out what was not said and is optional; write useful real content where the tool needs content.
Answer only with JSON, one object per sentence in the same order: [{{"n": 1, "values": {{...}}}}, ...]"""
_TALKS = """Answer each of these as a warm, clever friend would when speaking: one to three short sentences, in the language of the sentence (for Bangla: everyday spoken Bangla in Bengali script, saying আপনি). Facts must be true; if something cannot be known, say so. No lists, no markdown.
{rows}
Answer only with JSON in the same order: [{{"n": 1, "answer": "..."}}, ...]"""


def _read(said: str) -> list[dict]:
    return json.loads(said[said.index("[") : said.rindex("]") + 1])


async def make(say=print) -> int:
    from .tools import TOOLS

    asked = {text for rows in chooser.exams().values() for text, _ in rows}
    rows = [r for r in chooser._rows("chooser.jsonl") + await chooser.public() if r["text"] not in asked and (r["tool"] in TOOLS or r["tool"] == chooser.TALK)]
    done = {r["said"] for r in chooser._rows("trainset-parts.jsonl")}
    random.Random(7).shuffle(rows)
    rows = [r for r in {r["text"]: r for r in rows}.values() if r["text"] not in done]
    acts, talks = [r for r in rows if r["tool"] != chooser.TALK], [r for r in rows if r["tool"] == chooser.TALK][:700]
    acts.sort(key=lambda r: r["tool"])
    gate = asyncio.Semaphore(3)

    async def some(part: list[dict], talk: bool) -> list[dict]:
        listed = "\n".join(f"{i}. {'' if talk else f'[{r['tool']}] '}{r['text']}" for i, r in enumerate(part, 1))
        names = sorted({r["tool"] for r in part})
        ask = _TALKS.format(rows=listed) if talk else _VALUES.format(rows=listed, tools="\n".join(f"- {n}: {TOOLS[n].description}. Values: {json.dumps(TOOLS[n].params, ensure_ascii=False)}" for n in names))
        async with gate:
            try:
                told = _read(await school.ask_teacher(ask, 3500))
            except (ValueError, brain.BrainError):
                return []
        out = []
        for one in told:
            try:
                row = part[int(one["n"]) - 1]
            except (KeyError, ValueError, IndexError, TypeError):
                continue
            if talk:
                answer = " ".join(str(one.get("answer") or "").split())
                if 4 < len(answer) < 700:
                    out.append({"said": row["text"], "tool": "", "answer": answer})
                continue
            tool, values = TOOLS[row["tool"]], one.get("values")
            if not isinstance(values, dict):
                continue
            values = {k: str(v) for k, v in values.items() if k in tool.params and str(v).strip()}
            if all(k in values for k, v in tool.params.items() if "(optional" not in v):
                out.append({"said": row["text"], "tool": row["tool"], "values": values})
        return out

    jobs = [some(acts[i : i + 14], False) for i in range(0, len(acts), 14)] + [some(talks[i : i + 9], True) for i in range(0, len(talks), 9)]
    count = 0
    for job in asyncio.as_completed(jobs):
        made = await job
        with (FOLDER / "trainset-parts.jsonl").open("a", encoding="utf-8") as file:
            file.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in made)
        count += len(made)
        say(f"{count} lessons")
    return write_out(say)


def write_out(say=print) -> int:
    from .tools import TOOLS

    pick, lessons = random.Random(11), []
    names = [n for n in TOOLS if n not in school._NOT_ASKED]
    for r in {r["said"]: r for r in chooser._rows("trainset-parts.jsonl")}.values():
        near = [n for n in brain.tools_for(r["said"]) if n in TOOLS]
        offered = list(dict.fromkeys(([r["tool"]] if r["tool"] else []) + near + pick.sample(names, 3)))[:6]
        pick.shuffle(offered)
        last = {"role": "assistant", "content": r["answer"]} if not r["tool"] else {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": r["tool"], "arguments": r["values"]}}]}
        lessons.append({"messages": [{"role": "system", "content": brain.LOCAL_PROMPT}, {"role": "user", "content": r["said"]}, last], "tools": [TOOLS[n].schema() for n in offered]})
    from . import solutions

    for r in solutions.lessons():  # what others solved, so that the model itself knows it and not only the notebook
        lessons.append({"messages": [{"role": "system", "content": brain.LOCAL_PROMPT}, {"role": "user", "content": r["said"]}, {"role": "assistant", "content": r["answer"]}], "tools": [TOOLS[n].schema() for n in pick.sample(names, 3)]})
    # Nothing private may leave with this file: paths of this laptop, addresses, numbers of phones.
    leak = re.compile(r"/home/\w+|[\w.]+@[\w.]+\.\w+|\+?880\d{8,}")
    clean = [x for x in lessons if not leak.search(json.dumps(x["messages"][1:], ensure_ascii=False))]
    pick.shuffle(clean)
    OUT.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in clean), "utf-8")
    say(f"{len(clean)} lessons in {OUT} ({OUT.stat().st_size >> 20} MB), {len(lessons) - len(clean)} left out")
    return len(clean)


if __name__ == "__main__":
    import jinn.server  # noqa: F401  (all tools)

    asyncio.run(make())
