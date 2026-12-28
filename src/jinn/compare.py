"""Which brain on this computer is the best one for which work? Measured here, not read somewhere.

    python -m jinn.compare                         every brain that is installed
    python -m jinn.compare gemma4:e2b qwen3.5:4b   only these

Four exams, always the same questions, never studied:
  tools     36 wishes of his kind: does it take the right tool, with all the help Jinn gives it?
  reading   a private text and a question about it that needs one or two steps, half of them in Bangla
  sums      sums in Bangla (GanitLLM), answered at once
  thinking  the same sums, with time to think first

brain.py reads the result (compare.json) and takes for each kind of work the brain that was best there.
Between two that are nearly equal the quicker one is taken: he waits for every answer.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
import time

import aiohttp

from . import brain, school

FILE = "compare.json"
_BAZAAR = "বাজারের হিসাব, ২৪ ডিসেম্বর:\nচাল ৫ কেজি, কেজি ৭২ টাকা\nডাল ২ কেজি, কেজি ১৩০ টাকা\nতেল ১ লিটার ১৮৫ টাকা\nডিম ২ ডজন, ডজন ১৪০ টাকা\nদিয়েছি ১৫০০ টাকা"
_MEET = "Meeting notes, Monday 14 December.\nRafi brings the new camera on Wednesday.\nThe script is due two days before the shoot. The shoot is on Saturday 19 December.\nTania cannot come on Saturday, so Mim holds the light.\nBudget 12,000 taka, 4,500 spent."
_PLAN = "ভিডিওর কাজ:\n১. স্ক্রিপ্ট - শেষ\n২. ভয়েস - শেষ\n৩. এডিট - চলছে, নাদিম করছে\n৪. থাম্বনেইল - বাকি, সাইফ করবে\n৫. আপলোড - শুক্রবার রাত ৮টা, এডিট শেষ হলে"
_LOG = "10:02 backup started\n10:17 copied 1200 of 5000 files\n10:32 copied 2400 of 5000 files\n10:40 ERROR disk full on /mnt/usb\n10:41 backup stopped"
READING = [
    (_BAZAAR, "ডালের মোট দাম কত?", r"260|২৬০"),
    (_BAZAAR, "সব মিলিয়ে মোট কত টাকা খরচ হয়েছে?", r"1,?085|১,?০৮৫"),
    (_BAZAAR, "দোকানদার কত টাকা ফেরত দেবে?", r"\b415\b|৪১৫"),
    (_BAZAAR, "কোন জিনিসটার পেছনে সবচেয়ে বেশি টাকা গেছে?", r"চাল"),
    (_MEET, "On which day is the script due?", r"thursday|17"),
    (_MEET, "Who holds the light, and why?", r"mim[\s\S]*tania|tania[\s\S]*mim"),
    (_MEET, "How much of the budget is left?", r"7,?500"),
    (_MEET, "ক্যামেরা কে আনবে, কবে?", r"(?:রাফি|rafi)[\s\S]*(?:বুধ|wednesday)|(?:বুধ|wednesday)[\s\S]*(?:রাফি|rafi)"),
    (_PLAN, "কোন কাজটা এখনো শুরু হয়নি, কে করবে?", r"থাম্বনেইল[\s\S]*সাইফ|সাইফ[\s\S]*থাম্বনেইল"),
    (_PLAN, "এডিট শেষ না হলে কোন কাজ আটকে থাকবে?", r"আপলোড"),
    (_PLAN, "How many of the five tasks are finished?", r"\b(?:2|two)\b"),
    (_LOG, "Why did the backup stop?", r"full|space"),
    (_LOG, "ব্যাকআপ থামার আগে মোট কয়টা ফাইল কপি হয়েছিল?", r"2,?400|২,?৪০০"),
    (_LOG, "How many files were still missing after the last count?", r"2,?600"),
]


async def _say(model: str, prompt: str, think: bool = False, words: int = 300) -> str:
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "think": think, "keep_alive": "5m", "options": brain.OPTIONS | {"num_predict": words, "num_thread": 4, "temperature": 0}}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=420, sock_connect=5)) as http:
        async with http.post(f"{brain.OLLAMA}/api/chat", json=payload) as reply:
            said = await reply.json()
    if reply.status != 200:
        raise brain.BrainError(str(said.get("error", reply.status)))
    return said["message"].get("content", "")


async def reading(model: str) -> dict:
    right, wrong, began = 0, [], time.monotonic()
    for text, question, rule in READING:
        said = await _say(model, f"A text on his computer:\n---\n{text}\n---\nAnswer Saif's question about it in one or two short sentences, in the language of the question.\n{question}")
        good = bool(re.search(rule, said, re.I))
        right += good
        if not good:
            wrong.append([question, " ".join(said.split())[:160]])
    return {"right": right, "of": len(READING), "seconds": round((time.monotonic() - began) / len(READING), 1), "wrong": wrong}


async def sums(model: str, count: int = 16, think: bool = False) -> dict:
    rows = [r for r in await school.bangla_sums() if r["level"] in ("easy", "medium")][-count:]
    right, began = 0, time.monotonic()
    for row in rows:
        try:
            said = await _say(model, f"{row['question']}\n\nধাপে ধাপে ছোট করে হিসাব করো। শেষ লাইনে শুধু লেখো: #### উত্তর", think, 2600 if think else 500)
        except asyncio.TimeoutError:
            continue
        a, b = school.number(said), school.number(row["answer"])
        right += a is not None and b is not None and abs(a - b) < 0.01
    return {"right": right, "of": len(rows), "seconds": round((time.monotonic() - began) / max(1, len(rows)), 1)}


async def tools(model: str) -> dict:
    school.PUPILS["_"] = model
    try:
        told = await school.exam("_", 36)
    finally:
        del school.PUPILS["_"]
    return {k: told[k] for k in ("right", "of", "seconds", "wrong")}


async def main(models: list[str]) -> None:
    import jinn.server  # noqa: F401  (all tools)

    kept = school._load(FILE, {})
    for model in models:
        for other in await brain._loaded():
            if other != model and not other.startswith("embedding"):
                await brain.unload(other)
        marks = kept.setdefault(model, {})
        for name, exam in (("reading", reading), ("tools", tools), ("sums", sums), ("thinking", lambda m: sums(m, 8, True))):
            if name in marks and "--again" not in sys.argv:
                continue
            marks[name] = await exam(model) | {"time": int(time.time())}
            print(model, name, json.dumps(marks[name], ensure_ascii=False), flush=True)
            school._save(FILE, kept)
        await brain.unload(model)


if __name__ == "__main__":
    asyncio.run(main([a for a in sys.argv[1:] if not a.startswith("--")] or list(brain.LOCAL_MODELS)))
