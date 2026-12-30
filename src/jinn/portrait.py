"""A picture of him: colours and patterns made by Jinn itself, out of what it truly knows.

31 Dec 2026, Saif: “Based on everything you know about me, create an abstract colour pattern that represents my personality. No
characters, no text … This is how Jinn has to understand. If you take this prompt apart, it is a very large one.” So it is taken apart,
and the order of the steps lies in the code, where even a small brain cannot leave one out:

1. known   what is really known, counted from his own record on this computer: when he works, in which languages, how many different
           things, how often he goes on after something went wrong, how much he builds. Each with its numbers. What is not known is not drawn.
2. means   what that says about how he is; carefully, as a way of working and not as a judgement of him.
3. form    every trait gets one form and one colour, always the same, so that two pictures can be compared.
4. paint   mathematics, no model of pictures: fields that flow into each other. So there can be no face and no letter in it.
5. check   is every form in the picture backed by a number, and is it neither empty nor grey?
6. learn   “calmer”, “more blue”, “that is not me”: kept, and the next one follows it. The older ones stay, so that the change is seen.
Nothing of this leaves the computer.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import time
import unicodedata
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError, card

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
BOOK = place.DATA / "portrait.json"
_LEAST = 25  # fewer wishes than this say nothing about anybody
_BUILD = re.compile(_nfc(r"(?i)\b(?:build|make|create|design|code|write|edit|website|app|project|video|program|3d|draw|fix)\b|বানাও|তৈরি|ডিজাইন|কোড|এডিট|ভিডিও|প্রজেক্ট|আঁকো|লেখো|ঠিক করো"))
_ASK = re.compile(_nfc(r"(?i)\?|\b(?:why|how|what|explain)\b|কেন|কীভাবে|কিভাবে|কী\b|বুঝাও"))
_WAIT = asyncio.Lock()


def _book() -> dict[str, Any]:
    try:
        book = json.loads(BOOK.read_text("utf-8"))
    except (OSError, ValueError):
        book = {}
    return {"taste": book.get("taste") or {}, "made": book.get("made") or [], "not_me": book.get("not_me") or []}


def _keep(book: dict[str, Any]) -> None:
    BOOK.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    new = BOOK.with_suffix(".new")
    new.write_text(json.dumps(book, ensure_ascii=False, indent=1), "utf-8")
    new.replace(BOOK)


# ── 1 and 2: what is known, and what it means ─────────────────────────────


def known(rows: list[dict[str, Any]], tasks: list[dict[str, Any]] = ()) -> list[dict[str, Any]]:
    """Traits with their strength from 0 to 1 and the numbers on which they rest. Only what can be counted."""
    asked = [r for r in rows if r.get("asked") and r.get("time")]
    if len(asked) < _LEAST:
        return []
    out: list[dict[str, Any]] = []

    def trait(id_: str, strong: float, bn: str, en: str, form_bn: str, form_en: str) -> None:
        if strong >= 0.12:
            out.append({"id": id_, "strong": round(max(0.0, min(1.0, strong)), 2), "bn": bn, "en": en, "form_bn": form_bn, "form_en": form_en})

    n = len(asked)
    hours = [datetime.fromtimestamp(r["time"]).hour for r in asked]
    night = sum(h >= 22 or h < 5 for h in hours) / n
    trait("night", night * 1.25, f"{n}টা কথার মধ্যে {round(100 * night)}% রাত ১০টা থেকে ভোর ৫টার মধ্যে: রাত জেগে কাজ করেন", f"{round(100 * night)}% of your {n} wishes came between 10 at night and 5 in the morning: you work at night", "গভীর নীল জমি", "a ground of deep blue")
    bangla = sum(bool(re.search(r"[\u0980-\u09ff]", r["asked"])) for r in asked) / n
    english = sum(len(re.findall(r"[A-Za-z]{3,}", r["asked"])) > 2 for r in asked) / n
    both = 1 - abs(bangla - english) if min(bangla, english) > 0.05 else 0
    trait("two", both, f"{round(100 * bangla)}% কথায় বাংলা, {round(100 * english)}% কথায় ইংরেজি: দুই ভাষায় ভাবেন", f"Bangla in {round(100 * bangla)}% of your wishes and English in {round(100 * english)}%: you think in two languages", "দুটো স্রোত, একটা সবুজাভ নীল আর একটা সোনালি, যা এক জায়গায় মেলে", "two currents, teal and amber, that meet")
    days: dict[str, set] = {}
    for r in asked:
        days.setdefault(datetime.fromtimestamp(r["time"]).strftime("%F"), set()).update(s.get("tool", "") for s in r.get("steps", []) if s.get("tool"))
    wide = sum(len(t) for t in days.values()) / max(1, len(days))
    trait("many", wide / 14, f"দিনে গড়ে {wide:.0f} রকমের কাজ: একসাথে অনেক কিছু ধরেন", f"{wide:.0f} different kinds of work on a usual day: you hold many things at once", "অনেকগুলো সরু ধারা", "many fine threads")
    wrong = [i for i, r in enumerate(asked) if r.get("good") is False]
    again = sum(1 for i in wrong if i + 1 < n and asked[i + 1]["time"] - asked[i]["time"] < 900)
    if len(wrong) >= 5:
        trait("goes_on", again / len(wrong), f"{len(wrong)} বার কিছু ভুল হয়েছে, {again} বার আপনি ১৫ মিনিটের মধ্যেই আবার চেষ্টা করেছেন: ছেড়ে দেন না", f"{len(wrong)} things went wrong and {again} times you went on within a quarter of an hour: you do not give up", "ঢেউ, যা বারবার ফিরে আসে", "rings that come back again and again")
    builds = sum(bool(_BUILD.search(_nfc(r["asked"]))) for r in asked) / n
    trait("builds", builds * 1.8, f"{round(100 * builds)}% কথা কিছু বানানো বা ঠিক করা নিয়ে: আপনি গড়েন", f"{round(100 * builds)}% of your wishes are about building or mending something: you make things", "উষ্ণ আলোর কেন্দ্র", "a warm core of light")
    asks = sum(bool(_ASK.search(_nfc(r["asked"]))) for r in asked) / n
    trait("asks", asks * 1.6, f"{round(100 * asks)}% কথা প্রশ্ন: জানতে চান কেন আর কীভাবে", f"{round(100 * asks)}% of your wishes are questions: you want to know why and how", "ছোট ছোট তারার মতো আলো", "small lights, like stars")
    gaps = sorted(b["time"] - a["time"] for a, b in zip(asked, asked[1:]) if 0 < b["time"] - a["time"] < 1800)
    if len(gaps) > 15:
        pace = gaps[len(gaps) // 2]
        trait("quick", max(0.0, 1 - pace / 240), f"দুই কথার মাঝে সাধারণত {round(pace)} সেকেন্ড: দ্রুত এগোন", f"usually {round(pace)} seconds between two wishes: you move fast", "স্রোতের গতি আর তীক্ষ্ণতা", "how fast and sharp the currents run")
    if tasks and (kinds := Counter(t.get("group", "other") for t in tasks)):
        main, count = kinds.most_common(1)[0]
        trait("cares", count / max(4, len(tasks)), f"আপনার তালিকায় সবচেয়ে বেশি “{main}”: {count}টা", f"most of what lies ahead is “{main}”: {count}", "একটা বেগুনি আভা", "a violet glow")
    return out


# ── 3 and 4: form and paint ───────────────────────────────────────────────

_COLOURS = {"ground": (6, 12, 34), "deep": (14, 34, 88), "day": (54, 92, 132), "teal": (38, 196, 190), "amber": (255, 176, 74), "core": (255, 226, 170), "rose": (236, 96, 138), "violet": (146, 104, 250), "ice": (170, 222, 255)}


def form(traits: list[dict[str, Any]], taste: dict[str, float]) -> dict[str, float]:
    """The numbers of the picture. The same traits give the same form; his taste only bends it."""
    s = {t["id"]: t["strong"] for t in traits}
    calm, bright, warm = taste.get("calm", 0.0), taste.get("bright", 0.0), taste.get("warm", 0.0)
    return {
        "night": s.get("night", 0.0), "two": s.get("two", 0.0), "threads": round((3 + 11 * s.get("many", 0.0)) * (1 - 0.4 * max(0.0, calm))), "rings": s.get("goes_on", 0.0) * (1 - 0.6 * max(0.0, calm)), "core": s.get("builds", 0.0), "stars": s.get("asks", 0.0),
        "sharp": max(0.1, 0.35 + 0.9 * s.get("quick", 0.0) - 0.5 * calm), "violet": s.get("cares", 0.0), "bright": 1 + 0.35 * bright, "warm": warm, "blue": taste.get("blue", 0.0), "swirl": max(0.15, 0.55 + 0.5 * s.get("many", 0.0) - 0.45 * calm),
    }  # fmt: skip


def paint(f: dict[str, float], seed: int, size: tuple[int, int] = (1920, 1080)) -> Any:
    """Fields that flow into each other. The seed comes from the day, so that each day has its own."""
    import numpy as np
    from PIL import Image

    w, h = size
    rng = np.random.default_rng(seed)
    small = (max(8, w // 2), max(8, h // 2))
    y, x = np.mgrid[0 : small[1], 0 : small[0]].astype(np.float32)
    ratio = small[0] / small[1]
    u, v = (x / small[0] - 0.5) * ratio * 2, (y / small[1] - 0.5) * 2

    def noise(a: Any, b: Any, scale: float) -> Any:
        """Soft noise out of a few waves: smooth everywhere, and quick."""
        out = np.zeros_like(a)
        for k in range(6):
            angle, phase, speed = rng.uniform(0, 2 * math.pi), rng.uniform(0, 2 * math.pi), scale * rng.uniform(0.6, 1.9)
            out += np.sin((a * math.cos(angle) + b * math.sin(angle)) * speed + phase + 0.7 * np.sin((a * math.sin(angle) - b * math.cos(angle)) * speed * 0.7 + phase * 2)) / (1 + 0.35 * k)
        return out / 3.2

    q = noise(u, v, 1.5), noise(u + 5.2, v + 1.3, 1.5)
    U, V = u + f["swirl"] * q[0], v + f["swirl"] * q[1]
    field = noise(U, V, 2.1)
    c = lambda name: np.array(_COLOURS[name], np.float32) / 255  # noqa: E731
    down = np.clip(0.5 + 0.5 * v, 0, 1)[..., None]
    ground = c("ground") * (0.55 + 0.45 * f["night"]) + c("day") * 0.55 * (1 - f["night"])
    image = ground * (1 - down * 0.4) + c("deep") * (0.35 + 0.35 * field[..., None]) * (0.5 + 0.5 * down)
    line = lambda d, wide: np.exp(-((d / wide) ** 2))  # noqa: E731
    # Two currents, one for each language, that meet where he is.
    path = 0.34 * np.sin(U * 1.25 + 0.5) + 0.16 * q[0]
    apart = 0.10 + 0.34 * np.abs(np.tanh(U * 0.9)) * (0.4 + 0.6 * f["two"])
    for sign, colour in ((-1, "teal"), (1, "amber")):
        strong = 1.0 if sign < 0 else f["two"]
        d = V - path - sign * apart
        image += c(colour) * (strong * (0.50 * line(d, 0.16) + 0.30 * line(d, 0.05 / (0.6 + f["sharp"]))))[..., None]
    # Fine threads: the many things that he holds at once.
    for k in range(int(f["threads"])):
        off, wave = rng.uniform(-0.75, 0.75), rng.uniform(1.0, 2.6)
        d = V - path * 0.7 - off - 0.12 * np.sin(U * wave * 2 + k)
        tone = ("ice", "teal", "violet", "amber", "rose")[k % 5]
        image += c(tone) * (0.24 * line(d, 0.010 + 0.012 * rng.random()) * (0.35 + 0.65 * np.clip(noise(U + k, V, 1.3) + 0.5, 0, 1)))[..., None]
    # The core: what he builds. Round it the rings: that he comes back.
    r = np.hypot(U + 0.12, V - 0.06)
    image += c("core") * (f["core"] * (0.75 * np.exp(-((r / 0.20) ** 2)) + 0.28 * np.exp(-((r / 0.60) ** 2))))[..., None]
    image += c("rose") * (f["rings"] * 0.32 * np.exp(-r * 1.3) * np.clip(np.sin(r * (17 + 10 * f["sharp"])), 0, 1) ** 3)[..., None]
    image += c("violet") * (f["violet"] * 0.42 * np.exp(-(((u - 0.9) ** 2 + (v + 0.5) ** 2) / 0.55)))[..., None]
    for _ in range(int(420 * f["stars"])):  # what he asks
        sx, sy, big = rng.integers(2, small[0] - 2), rng.integers(2, small[1] - 2), rng.random() ** 5
        image[sy - 1 : sy + 2, sx - 1 : sx + 2] += c("ice") * np.array([[0.1, 0.35, 0.1], [0.35, 1, 0.35], [0.1, 0.35, 0.1]], np.float32)[..., None] * (0.25 + 0.75 * big)
    image *= np.array([1 + 0.16 * f["warm"] - 0.10 * f["blue"], 1.0, 1 - 0.12 * f["warm"] + 0.16 * f["blue"]], np.float32) * f["bright"]
    image = 1 - np.exp(-1.25 * np.clip(image, 0, None))  # light adds up and never tears
    grey = image.mean(axis=2, keepdims=True)
    image = np.clip(grey + (image - grey) * 1.32, 0, 1) ** (1.12 + 0.18 * f["night"])  # fuller colours, and a night that is one
    image *= (1 - 0.32 * np.clip((u / ratio) ** 2 + v**2 - 0.55, 0, 1))[..., None]
    image += rng.normal(0, 0.006, image.shape).astype(np.float32)
    return Image.fromarray((np.clip(image, 0, 1) * 255).astype(np.uint8)).resize(size, Image.Resampling.BICUBIC)


# ── 5: the check ──────────────────────────────────────────────────────────


def checked(image: Any, traits: list[dict[str, Any]]) -> str:
    """"" when it may be shown, else what is wrong with it."""
    import numpy as np

    a = np.asarray(image.resize((192, 108))).astype(np.float32)
    if a.std() < 14:
        return "it is almost empty"
    if (a.max(axis=2) - a.min(axis=2)).mean() < 18:
        return "it is almost grey"
    return "" if traits and all(t["en"] and t["form_en"] for t in traits) else "a form in it has no reason"


# ── What he says ──────────────────────────────────────────────────────────

_WISH = re.compile(_nfc(r"(?i)\b(?:my|represents? me|about me|of me|who i am)\b.{0,80}\b(?:personality|character|abstract|patterns?|colou?rs?|portrait|soul|mind)\b|\b(?:abstract|colou?r|pattern|portrait)s?\b.{0,90}\b(?:represents?|of) (?:me|my)\b|(?:আমার|আমাকে).{0,60}(?:ব্যক্তিত্ব|স্বভাব|চরিত্র|আমি কেমন).{0,60}(?:ছবি|নকশা|রং|প্যাটার্ন|আঁক|বানা)|(?:আমার|আমাকে নিয়ে) (?:একটা )?(?:অ্যাবস্ট্রাক্ট|বিমূর্ত) (?:ছবি|নকশা|প্যাটার্ন)"))
_WHY = re.compile(_nfc(r"(?i)^(?:why (?:is it|does it look|these colou?rs?|this|did you (?:draw|paint|make) it) ?.{0,30}|what does (?:it|the picture|this picture) (?:mean|say)(?: about me)?|(?:ছবিটা |এটা )?(?:কেন এমন|কেন এই রং|এই রং কেন|এর মানে কী|মানে কী)(?: .{0,20})?)[ ?।]*$"))
_BEND = {
    "calm": (r"calmer|quieter|softer|less busy|simpler|শান্ত|নরম|কম ভিড়|হালকা করো", r"wilder|livelier|busier|more (?:life|energy)|প্রাণবন্ত|জীবন্ত|এলোমেলো"),
    "bright": (r"brighter|lighter|more light|উজ্জ্বল|আলো বাড়াও", r"darker|less bright|গাঢ়|অন্ধকার|আলো কমাও"),
    "warm": (r"warmer|more (?:gold|orange|yellow|red)|উষ্ণ|সোনালি|কমলা", r"cooler|colder|less (?:gold|orange|yellow|red)|ঠান্ডা"),
    "blue": (r"more blue|bluer|আরও নীল|নীল বাড়াও", r"less blue|নীল কমাও"),
}  # fmt: skip
_NOT_ME = re.compile(_nfc(r"(?i)^(?:that(?:'s| is)|this is) not me\b|^(?:এটা|ওটা) আমি না|আমি এরকম না|আমার মতো (?:না|হয়নি)"))
_PAST = re.compile(_nfc(r"(?i)how (?:did|has) (?:my |the )?(?:picture|portrait) change|(?:show|compare).{0,20}(?:old|earlier|all) (?:pictures of me|portraits)|(?:আমার )?(?:ছবি|নকশা)টা? (?:কীভাবে|কতটা) বদলে"))


def _fresh() -> bool:
    made = _book()["made"]
    return bool(made) and time.time() - made[-1]["at"] < 900


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    line = " ".join(_nfc(text).split())
    if _WISH.search(line) and len(line) < 400:
        return "paint_me", {"do": "paint", "words": line}, ("", "")
    if _PAST.search(line):
        return "paint_me", {"do": "past"}, ("", "")
    if _fresh() and len(line) < 90 and not re.search(_nfc(r"(?i)\b(?:your|own|floor|orb|page|window|bar|button|settings?|website|site|file|folder|volume|timer)\b|তোমার|জিনের|ফ্লোর|অরব|উইন্ডো|বাটন|ফাইল|ফোল্ডার|টাইমার"), line):  # that is another wish
        if _WHY.match(line):
            return "paint_me", {"do": "why"}, ("", "")
        if _NOT_ME.search(line) or any(re.search(rf"(?i)(?:{_nfc(a)})|(?:{_nfc(b)})", line) for a, b in _BEND.values()) and re.search(_nfc(r"(?i)\b(?:make|it|picture|more|less|a bit|please)\b|er$|করো|ছবি|এটা|আরও|একটু"), line):
            return "paint_me", {"do": "bend", "words": line}, ("", "")
    return None


def _bend(words: str, taste: dict[str, float]) -> list[str]:
    done = []
    for name, looks in _BEND.items():
        for sign, look in ((1, looks[0]), (-1, looks[1])):
            if re.search(rf"(?i){_nfc(look)}", _nfc(words)):
                taste[name] = max(-1.0, min(1.0, taste.get(name, 0.0) + 0.35 * sign))
                done.append(f"{name} {'+' if sign > 0 else '-'}")
    return done


async def paint_me(files: Files, do: str = "paint", words: str = "") -> Result:
    """The picture of him, why it looks so, and what he wants different."""
    book, do = _book(), do.strip().lower()
    if do.startswith("past"):
        if len(book["made"]) < 2:
            return Result("There is only one picture of him yet, so nothing can be compared." if book["made"] else "No picture of him was made yet.", title="Too early", items=[])
        paths = [p for m in book["made"][-8:] if (p := Path(m["file"])).is_file()]
        first, last = book["made"][0], book["made"][-1]
        grown = [f"{t['id']} {f['strong']} → {t['strong']}" for t in last["traits"] for f in first["traits"] if f["id"] == t["id"] and abs(f["strong"] - t["strong"]) >= 0.05]
        return Result("How the picture of him changed: " + ("; ".join(grown) or "hardly at all") + f". New in it: {', '.join(t['id'] for t in last['traits'] if t['id'] not in {f['id'] for f in first['traits']}) or 'nothing'}.", title="How it changed", items=grown, cards=[card(files, p) for p in paths])
    if do.startswith("why"):
        if not book["made"]:
            raise ToolError("No picture of him was made yet")
        last = book["made"][-1]
        return Result("Why it looks so: " + "; ".join(f"{t['form_en']}, because {t['en']}" for t in last["traits"]), title="Why it looks so", items=[f"{t['form_en']}: {t['en']}" for t in last["traits"]])
    if do.startswith("bend"):
        if _NOT_ME.search(_nfc(words)):
            book["not_me"].append({"at": time.time(), "words": words[:200]})
            _keep(book)
            strongest = max(book["made"][-1]["traits"], key=lambda t: t["strong"]) if book["made"] else None
            return Result("He says that it is not him. Ask one question: which of these is wrong? " + "; ".join(t["en"] for t in (book["made"][-1]["traits"] if book["made"] else [])), title="Not him", items=[strongest["id"]] if strongest else [])
        if not _bend(words, book["taste"]):
            raise ToolError("Say what should be different: calmer, livelier, brighter, darker, warmer, cooler, more blue or less blue")
        _keep(book)
    from .deeds import DEEDS

    rows = await asyncio.to_thread(lambda: DEEDS.rows(120))
    from . import agenda, groups

    traits = known(rows, [{"group": groups.of(r)} for r in agenda.AGENDA.open() if r["kind"] == "task"])
    if not traits:
        raise ToolError(f"I know too little about him for a true picture: {len(rows)} wishes in my record, and I need at least {_LEAST}. I would have to invent him, and I do not do that")
    seed = zlib.crc32(f"{datetime.now():%F}{len(book['made']) if do.startswith('paint') else ''}".encode())
    async with _WAIT:
        image = await asyncio.to_thread(paint, form(traits, book["taste"]), seed)
    if wrong := checked(image, traits):
        raise ToolError(f"I painted it and threw it away: {wrong}")
    folder = files.home / "Documents/Jinn/Portraits"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{datetime.now():%Y-%m-%d %H-%M-%S}.png"
    await asyncio.to_thread(image.save, target)
    book["made"] = [*book["made"], {"at": time.time(), "file": str(target), "traits": traits, "taste": dict(book["taste"])}][-60:]
    _keep(book)
    face = card(files, target)
    return Result(f"The picture of him is painted and lies in front of him: {files.show(target)}. It was made by you, with mathematics, on this computer. Every form has a reason: " + "; ".join(f"{t['form_en']}, because {t['en']}" for t in traits) + ". He can ask why, or say calmer, brighter, warmer, or “that is not me”.", title="Painted", items=[t["en"] for t in traits], cards=[face], show={"look": face})


def say(result: Result, bengali: bool) -> str:
    made = _book()["made"]
    traits = made[-1]["traits"] if made else []
    top = sorted(traits, key=lambda t: -t["strong"])[:3]
    if result.title == "Painted":
        return ("এই যে, আপনাকে যেভাবে চিনি। " + "। ".join(f"{t['form_bn']}: কারণ {t['bn'].split(': ')[-1]}" for t in top) + "। কোনটা ঠিক হয়নি বলুন, পরেরটা সেভাবে আঁকব।") if bengali else ("This is you, as I know you. " + ". ".join(f"{t['form_en'][0].upper()}{t['form_en'][1:]}, because {t['en'].split(': ')[-1]}" for t in top) + ". Tell me what is not right, and the next one follows it.")
    if result.title == "Why it looks so":
        return "। ".join(f"{t['form_bn']}: {t['bn']}" for t in traits) + "।" if bengali else ". ".join(f"{t['form_en'][0].upper()}{t['form_en'][1:]}: {t['en']}" for t in traits) + "."
    if result.title == "Not him":
        return "ঠিক আছে, লিখে রাখলাম। কোনটা ভুল? " + "; ".join(t["bn"].split(": ")[-1] for t in top) + "?" if bengali else "All right, I keep that in mind. Which of these is wrong: " + "; ".join(t["en"].split(": ")[-1] for t in top) + "?"
    if result.title == "Too early":
        return "এখনো একটাই ছবি, তুলনা করার মতো কিছু নেই।" if bengali else result.text
    return "আগের ছবিগুলো পাশাপাশি রাখলাম।" if bengali else result.text


TOOLS["paint_me"] = Tool("paint_me", "An abstract picture of him, colours and patterns only, painted by yourself out of what you truly know of him from his record on this computer, with a reason for every form. Not for any other picture (make_picture)", {"do": "paint, why (its reasons), bend (he wants it different: say how in words) or past (how it changed)", "words": "(optional) his words"}, paint_me, "Painting what I know of you")
