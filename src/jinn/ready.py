"""The first start, one thing at a time.

31 Dec 2026, Saif: “When somebody installs Jinn for the first time, it has to explain the first step, then the next, and do it itself
where it can: which model, how it is fetched. With Live, if that is not on yet, because it goes fastest. In the end everything works.”

Jinn looks at the computer first and says what suits it. Then the steps, always the first one that is still open:
    key     the free key of Gemini: the quick brain, and the door to Live. Only he can make it; Jinn opens the page and shows the button.
    live    talking through Live. It needs the key, and his yes, because his voice goes to Google then.
    mic     one word, to see that it arrives.
    parts   ears and voices for this computer, so that it also works without the internet.
    brain   the brain that this computer can carry, chosen by its memory and its card (system/hardware.py).
    hands, eyes   what is only nice to have, and may be left out.
    test    the voice says a sentence, the ear has to understand it, each brain has to answer. Only then it is called ready.
The page (ui/ready.js) shows one card for the step and a light round the thing that he has to press. By voice, also inside Live:
“help me set up”, “next”, “do it for me”, “show me where”, “skip this”.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
import unicodedata
from typing import Any

import aiohttp

from . import gemini, store
from .settings import SETTINGS
from .system import hardware, machine, place
from .tools import TOOLS, Files, Result, Tool, ToolError

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
FILE = place.DATA / "ready.json"
ORDER = ("key", "live", "mic", "parts", "brain", "hands", "eyes", "test")
MAY = {"live", "hands", "eyes", "brain"}  # these can be left out without harm
STATE: dict[str, Any] = {"on": 0.0}  # when the guide was used last


def _kept() -> dict[str, Any]:
    try:
        kept = json.loads(FILE.read_text("utf-8"))
        return kept if isinstance(kept, dict) else {}
    except (OSError, ValueError):
        return {}


def _keep(**new: Any) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = FILE.with_suffix(".new")
    draft.write_text(json.dumps(_kept() | new), "utf-8")
    draft.replace(FILE)


def size(n: float, bengali: bool = False) -> str:
    text = f"{n / 1e9:.1f} GB" if n > 9e8 else f"{max(1, round(n / 1e6))} MB"
    return text.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) if bengali else text


def _computer(shown: dict[str, Any]) -> tuple[str, str]:
    """This computer in one sentence, and which brain suits it."""
    memory, (card, vram) = round(machine.memory()["total"] / 2**30), hardware.graphics()
    best = next((p for p in shown["parts"] if p.get("fits") == "best"), None)
    bn = f"এই কম্পিউটারে {memory} জিবি মেমোরি" + (f", আর গ্রাফিক্স {card}" + (f" ({vram:.0f} জিবি)" if vram else "") if card else "")
    en = f"This computer has {memory} GB of memory" + (f" and {card}" + (f" with {vram:.0f} GB" if vram else "") if card else "")
    if best:
        bn += f"। এর জন্য সবচেয়ে মানানসই মডেল {best['name']}"
        en += f". {best['name']} suits it best"
    return bn.translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) + "।", en + "."


async def look() -> dict[str, Any]:
    """How far it is: every step with ok, busy, open or left out, and what is to say and to do in the first open one."""
    shown, kept = await store.shown(), _kept()
    doing, skipped, tested = shown["doing"], set(kept.get("skipped", [])), kept.get("tested") or {}
    parts = [p for p in shown["parts"] if p["group"] in ("ears", "voice") and p["need"]]
    missing = [p for p in parts if not p["there"]]
    best = next((p for p in shown["parts"] if p.get("fits") == "best"), None)
    hands = [p for p in shown["parts"] if p["group"] == "hands" and not p["there"]]
    busy = lambda ps: [doing[p["id"]] for p in ps if p["id"] in doing and not doing[p["id"]]["error"] and doing[p["id"]]["say"] != "Ready"]  # noqa: E731
    share = lambda ds: round(100 * sum(d["done"] for d in ds) / max(1, sum(d["of"] or 0 for d in ds))) if ds else 0  # noqa: E731
    how = {
        "key": "ok" if gemini.key() else "open", "live": "ok" if SETTINGS["live"] is True and gemini.key() else "open", "mic": "ok" if kept.get("mic") else "open",
        "parts": "ok" if not missing else "busy" if busy(missing) else "open",
        "brain": "ok" if best and best["there"] else "busy" if best and busy([best]) else "open",
        "hands": "ok" if not hands else "busy" if busy(hands) else "open", "eyes": "ok" if SETTINGS["eyes"] else "open",
        "test": "ok" if tested.get("good") else "open",
    }  # fmt: skip
    how = {k: "skipped" if v == "open" and k in skipped else v for k, v in how.items()}
    if not gemini.key():
        how["live"] = "skipped" if how["key"] == "skipped" else "waits"
    now = next((k for k in ORDER if how[k] == "open"), "") or next((k for k in ORDER if how[k] == "busy"), "")
    need, brain = sum(p["size"] for p in missing), best or {"name": "", "size": 0}
    bn_pc, en_pc = await asyncio.to_thread(_computer, shown)
    words = {
        "key": ("বিনামূল্যের একটা চাবি", "A free key", "প্রথমে গুগলের জেমিনির একটা ফ্রি কি লাগবে। এতে আমি দ্রুত ভাবতে পারি, আর লাইভে কথা বলতে পারি। আমি পাতাটা খুলে দিচ্ছি। ওখানে সাইন ইন করে “Create API key” চাপুন, কি-টা কপি করে এখানে পেস্ট করুন।", "First a free key for Google's Gemini. With it I think quickly, and we can talk in Live. I open the page. Sign in there, press “Create API key”, copy the key and paste it here."),
        "live": ("লাইভে কথা", "Talk in Live", "এখন লাইভ চালু করতে পারি। তাহলে বাকিটা আমরা কথা বলেই দ্রুত সেরে ফেলব। লাইভে আপনার গলা গুগলে যায়। চালু করব?", "Now I can turn on Live, and we do the rest by talking, quickly. In Live your voice goes to Google. Shall I turn it on?"),
        "mic": ("মাইক্রোফোন", "The microphone", "এবার মাইক্রোফোন। “চেষ্টা করুন” চাপুন আর একটা কথা বলুন, আমি দেখি পৌঁছায় কি না।", "Now the microphone. Press “Try it” and say a word, and I see whether it arrives."),
        "parts": ("কান আর গলা", "Ears and voices", f"এবার আমার কান আর গলা, যাতে ইন্টারনেট ছাড়াও কথা বলা যায়। মোট {size(need, True)}। নামাব?", f"Now my ears and voices, so that we can talk without the internet too. {size(need)} in all. Shall I fetch them?"),
        "brain": ("এই কম্পিউটারের নিজের মগজ", "A brain on this computer", f"{bn_pc} এটা {size(brain['size'], True)}। ইন্টারনেট না থাকলে এটা দিয়েই ভাবব। নামাব?", f"{en_pc} It is {size(brain['size'])}. I think with it when the internet is away. Shall I fetch it?"),
        "hands": ("হাতের ইশারা", "Signs of your hand", f"চাইলে হাতের ইশারায় আমাকে চালাতে পারেন। {size(sum(p['size'] for p in hands), True)} লাগবে। না চাইলে বাদ দিন।", f"If you like, you can lead me with your hands. It takes {size(sum(p['size'] for p in hands))}. Or leave it out."),
        "eyes": ("স্ক্রিন দেখা", "Seeing your screen", "আপনি যে উইন্ডোতে কাজ করেন আমি সেটা দেখলে “এটা কী?” জিজ্ঞেস করতে পারবেন, আর আমি ঠিক জায়গায় চাপতে পারব। চালু করব?", "If I may see the window that you work in, you can ask “what is this?”, and I can press the right place. Shall I turn it on?"),
        "test": ("শেষ পরীক্ষা", "The last test", "সব বসে গেছে। এবার আমি নিজেই একটা কথা বলব, নিজেই শুনব, আর প্রতিটা মগজকে একটা প্রশ্ন করব। শুরু করি?", "Everything is in its place. Now I say something, listen to it myself, and ask every brain a question. Shall I begin?"),
        "": ("সব তৈরি", "Everything is ready", "সব তৈরি। এখন শুধু কথা বলুন।", "Everything is ready. Just speak."),
    }  # fmt: skip
    running = busy(missing) + busy([best] if best else []) + busy(hands)
    errors = [d["error"] for d in doing.values() if d.get("error")]
    return {
        "now": now, "steps": [{"id": k, "how": how[k], "bn": words[k][0], "en": words[k][1], "may": k in MAY} for k in ORDER],
        "say": {"bn": words[now][2], "en": words[now][3]}, "title": {"bn": words[now][0], "en": words[now][1]}, "computer": {"bn": bn_pc, "en": en_pc},
        "busy": {"part": share(running), "names": [p["name"] for p in shown["parts"] if p["id"] in doing and doing[p["id"]] in running]} if running else None,
        "error": errors[-1] if errors else "", "ollama": shown["ollama_program"] or shown["ollama"], "tested": tested, "done": not now,
        "fetch": [p["id"] for p in (missing if now == "parts" else [best] if now == "brain" and best else hands if now == "hands" else [])],
    }  # fmt: skip


async def brains() -> list[dict[str, Any]]:
    """Each brain gets one small question. What does not answer is not there, whatever the settings say."""
    out: list[dict[str, Any]] = []
    from .brain import MODEL, OLLAMA

    if gemini.key():
        began = time.monotonic()
        state = await gemini.check()
        out.append({"id": "gemini", "good": state in ("works", "full"), "seconds": round(time.monotonic() - began, 1)})
    names = [m["name"] for m in (await store._ollama())[1]]
    mine = MODEL if MODEL in names else next((p.ollama for p in store.PARTS if p.group == "brain" and p.id != "meaning" and p.ollama in names), "")
    if mine:
        began, good = time.monotonic(), False
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=150)) as http:
                async with http.post(f"{OLLAMA}/api/generate", json={"model": mine, "prompt": "What is two plus three? Answer with the number only.", "stream": False, "think": False, "options": {"num_predict": 8, "temperature": 0}}) as reply:
                    good = bool(re.search(r"5|five", str((await reply.json()).get("response", "")).lower()))
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            pass
        out.append({"id": "here", "name": mine, "good": good, "seconds": round(time.monotonic() - began, 1)})
    return out


# ── By voice ──────────────────────────────────────────────────────────────

_START = re.compile(_nfc(r"(?i)^(?:(?:please|jinn|hey|can you|জিন|আমাকে|এখন|একটু) )*(?:help (?:me )?(?:with (?:the )?)?set(?:ting)? ?up|(?:start|open|continue|begin)(?: the)? (?:set ?up|first steps?|setup guide)|set (?:everything|yourself|jinn|it all) up(?: for me)?|(?:guide|walk) me through(?: the)? (?:set ?up|first steps?)|how do i (?:set (?:you|jinn|this) up|start with (?:you|jinn))|get (?:everything|yourself) ready|(?:সেট ?আপ|setup)(?:ে|টা|এ)? ?(?:সাহায্য করো|হেল্প করো|করো|করে দাও|শুরু করো|বুঝিয়ে দাও|চালু করো|দেখিয়ে দাও)|(?:সব(?:কিছু)?|নিজেকে) (?:সেট ?আপ|তৈরি|রেডি) (?:করো|করে নাও|করে দাও)|(?:(?:কীভাবে|কিভাবে) (?:সেট ?আপ|শুরু)|সেট ?আপ (?:কীভাবে|কিভাবে)) (?:করব|করবো|করতে হয়|করে))[ .?!।]*$"))
_WORDS = {
    "next": r"next(?: step)?|go on|continue|done|i did it|what now|and now|পরেরটা|পরের ধাপ|এরপর(?: কী)?|তারপর|হয়ে গেছে|করেছি|আগাও|এগোও",
    "do": r"(?:yes|ok(?:ay)?|sure|please)(?: do(?: it)?)?|do it(?: for me)?|turn it on|download(?: it| them)?|fetch (?:it|them)|you do it|হ্যাঁ|হ্যা|ঠিক আছে|আচ্ছা|করো|তুমি(?:ই)? করো|করে দাও|নামাও|চালু করো|দাও|শুরু করো|ji|ha|hae|koro",
    "skip": r"skip(?: (?:it|this|that))?|leave (?:it|this) out|not now|no|later|বাদ(?: দাও)?|না|লাগবে না|পরে|এটা বাদ দাও",
    "where": r"(?:show me )?where(?: (?:is it|do i press|to (?:press|click)))?|show me(?: where| the place)?|কোথায়(?: (?:চাপব|চাপবো|ক্লিক করব|আছে))?(?: দেখাও)?|দেখিয়ে দাও|জায়গাটা দেখাও",
    "state": r"how far(?: (?:are you|is it))?|what is (?:left|missing)|is (?:everything|it) ready|কতদূর|কতটুকু হলো|কী বাকি|আর কী বাকি|সব (?:ঠিক|রেডি|তৈরি)(?: আছে)?(?: কি)?",
    "stop": r"(?:close|stop|end)(?: the)? (?:set ?up|guide)|সেট ?আপ (?:বন্ধ|থামাও)(?: করো)?",
}  # fmt: skip


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    line = " ".join(_nfc(text).strip(" .!?।").split())
    if _START.match(line):
        return "help_setup", {"do": "start"}, ("", "")
    if time.monotonic() - STATE["on"] < 240 and STATE["on"]:
        for do, look_ in _WORDS.items():
            if re.fullmatch(_nfc(rf"(?i)(?:jinn |জিন )?(?:{look_})"), line):
                return "help_setup", {"do": do}, ("", "")
    return None


async def help_setup(files: Files, do: str = "start") -> Result:
    """The guide for the first start: one step at a time."""
    do = do.strip().lower()
    if do.startswith("stop"):
        STATE["on"] = 0.0
        return Result("The guide is closed. He can open it again with “help me set up”.", title="Guide closed", show={"ready": {"do": "close"}})
    STATE["on"] = time.monotonic()
    now = await look()
    step = now["now"]
    if do.startswith("skip") and step:
        if step not in MAY and step != "key" and step != "test":
            return Result(f"“{now['title']['en']}” cannot be left out: without it he cannot talk with you. Say why, and offer to do it.", title="Needed", show={"ready": {"do": "open"}})
        _keep(skipped=sorted({*_kept().get("skipped", []), step}))
        now = await look()
    elif do.startswith("where"):
        if step == "key":
            from .reach import point_at

            for name in ("Create API key", "Get API key", "Copy", "Sign in"):
                try:
                    await point_at(files, name)
                    return Result(f"A light points at “{name}” on his screen.", title="There")
                except (ToolError, OSError):
                    continue
            raise ToolError("I do not see that page on the screen. It has to be open in front")
        return Result("The light is round the thing that he has to press.", title="There", show={"ready": {"do": "show"}})
    elif do.startswith("do") and step:
        if step == "live":
            SETTINGS.set("live", True)
        elif step == "eyes":
            SETTINGS.set("eyes", True)
        elif step in ("parts", "brain", "hands"):
            if step == "brain" and not now["ollama"]:
                if place.WINDOWS or place.program("pacman"):
                    return await TOOLS["install_program"].run(files, "Ollama")  # asks him first, as every program does
                raise ToolError("Ollama is not here. It is the program in which the brain runs; he gets it from ollama.com")
            for one in now["fetch"]:
                store.begin(one)
        else:
            return Result(now["say"]["en"], title=now["title"]["en"], show={"ready": {"do": "act", "step": step}})
        await asyncio.sleep(0.4)
        now = await look()
    title = now["title"]["en"]
    left = [s["en"] for s in now["steps"] if s["how"] == "open"]
    text = now["say"]["en"] + (f" Still open after this: {', '.join(left[1:])}." if len(left) > 1 else "") + (f" On its way: {', '.join(now['busy']['names'])}, {now['busy']['part']} percent." if now["busy"] else "") + (f" An error: {now['error']}" if now["error"] else "")
    return Result(text + " Tell him this one step in your own short words, and wait for him.", title=title, items=left, show={"ready": {"do": "open", "live": do.startswith("do") and step == "live"}}, cards=[])


async def spoken(result: Result, bengali: bool) -> str:
    if result.title in ("Guide closed", "There"):
        return {"Guide closed": ("ঠিক আছে, পরে আবার “সেটআপে সাহায্য করো” বললেই হবে।", "All right. Say “help me set up” whenever you like."), "There": ("এই যে, আলোটা যেখানে।", "There, where the light is.")}[result.title][0 if bengali else 1]
    now = await look()
    first = ""
    if now["busy"]:
        first = (f"নামছে, {now['busy']['part']} শতাংশ। " if bengali else f"It is on its way, {now['busy']['part']} percent. ").translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯") if bengali else {})
    if now["now"] in ("parts", "brain", "hands") and now["busy"]:
        return first + ("ততক্ষণে আপনি আমাকে ব্যবহার করতে পারেন।" if bengali else "Meanwhile you can use me already.")
    return first + now["say"]["bn" if bengali else "en"]


for tool in (
    Tool("help_setup", "The guide for the first start of Jinn: says and shows one step at a time, and does it for him where it can (models, ears, voices, Live, screen, last test)", {"do": "start, next, do (do this step for him, after his yes), where (show the place to press), skip, state or stop"}, help_setup, "Setting up"),
):  # fmt: skip
    TOOLS[tool.name] = tool
