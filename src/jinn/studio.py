"""Pictures made and mended for nothing, and the other free AIs: what each is good for and how it may be used.

He sent a list on 29 Dec 2026 (Freebuff, Whisper Web, Pinokio, Arena, Wan 2.2, Clipchamp, LM Studio, Perchance, Meta AI,
Duck.ai, Upscayl, Ollama): “understand the idea of each, and build in what can be used for free”. Each was looked up that day.
What is open and runs without anybody's server is built in here. What is somebody's website stays his to use: Jinn opens the
right one for a task and lays his words into the clipboard; it does not run a robot over pages whose owners forbid that.
"""

from __future__ import annotations

import asyncio
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

import aiohttp

from .system import machine, place
from .tools import TELL, TOOLS, Files, Result, Tool, ToolError, card

_BAD = re.compile(r"(?i)\b(?:nude|naked|nsfw|porn\w*|sex\w*|erotic|topless|undress\w*|lingerie|hentai|fetish)\b|নগ্ন|উলঙ্গ|ন্যাংটা|যৌন|সেক্স")
_SHAPES = {"wide": (1152, 640), "tall": (640, 1152), "square": (896, 896)}
_busy = asyncio.Lock()


def _program(part: str, name: str) -> Path | None:
    from .store import MODELS

    path = MODELS / part / (name + (".exe" if place.WINDOWS else ""))
    return path if path.is_file() else None


async def _work(command: list[str], where: Path, seconds: float, says: str) -> str:
    """Runs one program quietly and tells how far it is. It gets what is left of the computer, never all of it."""
    process = await asyncio.create_subprocess_exec(*command, cwd=where, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **({"creationflags": 0x08000000 | 0x00004000} if place.WINDOWS else {"preexec_fn": lambda: os.nice(12)}))
    told, last, tell = "", 0.0, TELL.get()
    try:
        async with asyncio.timeout(seconds):
            while piece := await process.stdout.read(512):
                told = (told + piece.decode("utf-8", "replace"))[-6000:]
                if tell and time.monotonic() - last > 1.5 and (now := re.findall(r"(\d{1,3}(?:\.\d+)?)%|(\d{1,3})/(\d{1,3})", told)):
                    last, (part, at, of) = time.monotonic(), now[-1]
                    await tell(f"{says}: {float(part):.0f}%" if part else f"{says}: step {at} of {of}")
            await process.wait()
    except TimeoutError:
        raise ToolError("It took too long on this computer, so I stopped it") from None
    finally:
        if process.returncode is None:
            await asyncio.to_thread(machine.end_group, process.pid, True) if not place.WINDOWS else process.kill()
    if process.returncode:
        print(f"Jinn's studio: {told[-600:]}", flush=True)
        raise ToolError("The program stopped with an error. This computer's graphics or memory may be too small for it")
    return told


_last_online = [-99.0]


async def _online_picture(description: str, wide: int, high: int) -> bytes:
    """Pollinations (open source, MIT) makes one picture at a time for nothing and without a key, one every 45 seconds, with its
    small mark in the corner. Tried on 29 Dec 2026: 6 seconds. NVIDIA's free painter refused even a bicycle that day, and
    Google's has no free share. It may close one day, so the painter on this computer comes first where it is installed."""
    from . import guard

    tell = TELL.get()
    if (left := _last_online[0] + 45 - time.monotonic()) > 0:
        if tell:
            await tell(f"The free painter takes one picture in 45 seconds, {left:.0f} to go")
        await asyncio.sleep(left)
    if tell:
        await tell("Painting online")
    url = "https://image.pollinations.ai/prompt/" + quote(guard.clean(description)[:900], safe="")
    for again in (True, False):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=70), headers={"User-Agent": "Jinn/1.0 (a personal assistant; https://github.com/Saif-3/jinn)"}) as http:
                async with http.get(url, params={"width": wide, "height": high, "safe": "true", "seed": int(time.time()) % 2**31}) as reply:
                    data = await reply.read()
                    if reply.status == 200 and data[:3] in (b"\xff\xd8\xff", b"\x89PN", b"RIF"):
                        _last_online[0] = time.monotonic()
                        return data
                    if reply.status == 429 and again:
                        await asyncio.sleep(20)
                        continue
                    raise ToolError(f"The free online painter did not take it now (answer {reply.status}). Try it again in a minute")
        except (aiohttp.ClientError, asyncio.TimeoutError):
            if not again:
                raise ToolError("The free online painter cannot be reached now") from None
    raise ToolError("The free online painter is crowded now. Try it again in a minute")


async def draw_picture(files: Files, description: str, shape: str = "square") -> Result:
    """A picture out of words: on his own graphics card where the painter is installed, else at a free place online."""
    if _BAD.search(description):
        raise ToolError("I do not draw that")
    from .settings import SETTINGS
    from .store import MODELS

    painter = _program("painter", "sd-cli")
    here = bool(painter) and (MODELS / "painter/ae.safetensors").is_file()
    if not here and not SETTINGS["share"]:
        raise ToolError("Pictures can be made online for free, but “Online brains may see” is off. On a computer with a graphics card of 4 GB or more the painter can also be installed: 6.5 GB, Settings, Models and set-up, “Picture maker”")
    wide, high = next((v for k, v in _SHAPES.items() if k in shape.lower()), _SHAPES["square"])
    folder = files.home / "Pictures" / "Jinn"
    folder.mkdir(parents=True, exist_ok=True)
    name = " ".join(re.sub(r"[^\w\u0980-\u09ff ]+", " ", description).split()[:7])[:60] or "picture"
    target, n = folder / f"{name}.png", 2
    while target.exists():
        target, n = folder / f"{name} {n}.png", n + 1
    if not here:
        async with _busy:
            data = await _online_picture(description, wide, high)
        from io import BytesIO

        from PIL import Image

        def keep() -> tuple[int, int]:
            with Image.open(BytesIO(data)) as image:
                image.convert("RGB").save(target)
                return image.size

        try:
            size = await asyncio.to_thread(keep)
        except OSError:
            raise ToolError("What came back was not a picture") from None
        files.mine.add(target)
        return Result(f"The picture ({size[0]} × {size[1]}) is made and lies in front of him: {files.show(target)} [{files.handle(target)}]. It was made online by Pollinations, for free; that is why its small mark stands in the corner. You have not looked at it, so do not describe details of it. sharpen_picture can make it larger.", title="Painted", items=[files.show(target)], cards=[card(files, target)], show={"look": card(files, target)})
    models = MODELS / "painter"
    async with _busy:
        await _work([str(painter), "--diffusion-model", str(models / "z_image_turbo.gguf"), "--vae", str(models / "ae.safetensors"), "--llm", str(models / "qwen3-4b.gguf"), "-p", description[:1500], "--cfg-scale", "1.0", "--steps", "8", "--offload-to-cpu", "--diffusion-fa", "--vae-tiling", "-W", str(wide), "-H", str(high), "-s", str(int(time.time()) % 2**31), "-o", str(target)], models, 900, "Painting")
    if not target.is_file():
        raise ToolError("No picture came out of it")
    files.mine.add(target)
    return Result(f"The picture is made and lies in front of him: {files.show(target)} [{files.handle(target)}]. You have not looked at it, so do not describe details of it.", title="Painted", items=[files.show(target)], cards=[card(files, target)], show={"look": card(files, target)})


async def sharpen_picture(files: Files, file: str, times: str = "4") -> Result:
    """A small picture made larger and clearer. The old one stays."""
    path = files.path(file)
    if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        raise ToolError("I can only do that with a picture (png, jpg, webp)")
    if not (program := _program("sharpen", "realesrgan-ncnn-vulkan")):
        raise ToolError("That part is not installed yet. It is free, 47 MB: Settings, Models and set-up, “Picture sharpener”")
    from PIL import Image

    with Image.open(path) as image:
        wide, high = image.size
    scale = next((n for n in (2, 3, 4) if str(n) in times), 4)
    while scale > 2 and wide * high * scale * scale > 60_000_000:
        scale -= 1
    if wide * high * scale * scale > 90_000_000:
        raise ToolError(f"This picture is large already ({wide} × {high})")
    target, n = path.with_name(f"{path.stem} x{scale}.png"), 2
    while target.exists():
        target, n = path.with_name(f"{path.stem} x{scale} {n}.png"), n + 1
    async with _busy:
        # The small model knows 2, 3 and 4 times and is quick; for four times the large one gives finer pictures of real things.
        await _work([str(program), "-i", str(path), "-o", str(target), "-n", "realesrgan-x4plus" if scale == 4 and wide * high < 1_200_000 else "realesr-animevideov3", "-s", str(scale), "-m", str(program.parent), "-t", "128"], program.parent, 900, "Making it clearer")
    if not target.is_file():
        raise ToolError("No picture came out of it")
    files.mine.add(target)
    return Result(f"{files.show(path)} was {wide} × {high}, and {files.show(target)} [{files.handle(target)}] is {wide * scale} × {high * scale}. The old one is still there. What cannot be seen in the small one is guessed: letters that were unreadable stay unreadable, so do not promise otherwise.", title="Larger and clearer", items=[files.show(target)], cards=[card(files, target)], show={"look": card(files, target)})


# ── The best models of today ──────────────────────────────────────────────

_KINDS = {"text": r"text|chat|talk|general|লেখা|কথা", "webdev": r"web ?dev|code|coding|website|কোড", "vision": r"vision|see|দেখা", "search": r"search|research|সার্চ", "text_to_image": r"image|picture|draw|ছবি", "text_to_video": r"video|ভিডিও", "document": r"document|pdf"}


async def model_ranking(files: Files, kind: str = "text", open_only: str = "") -> Result:
    """Arena's own list, where people judge answers without knowing whose they are. Open data, CC BY 4.0."""
    which = next((k for k, rule in _KINDS.items() if re.search(rule, kind, re.I)), "text")
    free = bool(re.search(r"(?i)yes|true|open|free|local|ওপেন|ফ্রি", open_only))
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as http:
        rows: list[dict[str, Any]] = []
        for start in (0, 100) if free else (0,):
            async with http.get("https://datasets-server.huggingface.co/rows", params={"dataset": "lmarena-ai/leaderboard-dataset", "config": which, "split": "latest", "offset": start, "length": 100}) as reply:
                if reply.status != 200:
                    raise ToolError("The list of Arena cannot be read now")
                rows += [r["row"] for r in (await reply.json())["rows"]]
    rows = [r for r in rows if r.get("category") == "overall" and (not free or r.get("license") and r["license"] != "Proprietary")]
    if not rows:
        raise ToolError("The list of Arena is empty for this")
    rows.sort(key=lambda r: r["rank"])
    lines = [f"{r['rank']:.0f}. {r['model_name']} ({r['organization']}, {'closed' if r['license'] == 'Proprietary' else 'open: ' + r['license']}), {r['rating']:.0f}" for r in rows[:12]]
    day = str(rows[0].get("leaderboard_publish_date", ""))[:10]
    return Result(f"Arena's ranking for {which}{', only open models' if free else ''}, published {day} (people compare answers blindly; near numbers mean about the same):\n" + "\n".join(lines), title=f"Ranking of {day}", items=lines)


# ── The other free AIs ────────────────────────────────────────────────────

HELPERS: dict[str, dict[str, str]] = {
    "freebuff": {"url": "https://freebuff.com", "does": "code in a terminal: it reads a project folder and changes it", "free": "free, paid for by advertisements; its makers say that some models and features may use data for training and advertising", "note": "npm install -g freebuff, then “freebuff” in the project's folder. Not for private code"},
    "whisper web": {"url": "https://whisperweb.dev", "does": "speech to text inside the browser", "free": "free, nothing leaves the computer", "note": "Jinn's own ears do the same, and Bangla better"},
    "pinokio": {"url": "https://pinokio.co", "does": "installs open AI programs with one press, such as ComfyUI and Wan", "free": "free and open (MIT)", "note": "each program runs with all rights on the computer, so only take known ones"},
    "arena": {"url": "https://arena.ai", "does": "two unknown models answer the same question, and he judges", "free": "free; the talks may be published", "note": "model_ranking reads its list without opening it"},
    "wan": {"url": "https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B", "does": "short videos out of words or a picture, on his own graphics card", "free": "free and open (Apache 2.0)", "note": "needs about 8 GB of graphics memory; easiest through Pinokio and ComfyUI"},
    "clipchamp": {"url": "https://app.clipchamp.com", "does": "cutting videos, captions, spoken text", "free": "the usual tools are free with a Microsoft account; some material costs money", "note": "it is part of Windows 11"},
    "lm studio": {"url": "https://lmstudio.ai", "does": "runs open models on this computer, with a window of its own", "free": "free, not open", "note": "the same work as Ollama, which Jinn uses already"},
    "perchance": {"url": "https://perchance.org/ai-text-to-image-generator", "does": "pictures out of words, without an account", "free": "free, with advertisements; for people over 18", "note": "no interface for programs, so he presses the button himself"},
    "meta ai": {"url": "https://www.meta.ai", "does": "talk, pictures and small videos", "free": "free with an account, not in every country", "note": "what is written there goes to Meta"},
    "duck.ai": {"url": "https://duck.ai", "does": "talk with several models without an account", "free": "free up to a daily limit", "note": "its terms forbid questions asked by programs, so Jinn only opens it"},
    "upscayl": {"url": "https://upscayl.org", "does": "makes pictures larger and clearer", "free": "free and open (AGPL)", "note": "sharpen_picture does it here with the same kind of model"},
    "ollama": {"url": "https://ollama.com/library", "does": "runs open models on this computer", "free": "free and open (MIT)", "note": "built in: Settings, Models and set-up"},
}  # fmt: skip
_FOR = [("perchance", r"picture|image|draw|logo|poster|ছবি|আঁক"), ("clipchamp", r"cut|edit.{0,12}video|caption|subtitle|ভিডিও (?:এডিট|কাট)"), ("wan", r"video|animat|ভিডিও"), ("upscayl", r"upscal|sharpen|clearer|blurr|enlarge|পরিষ্কার|ঝাপসা"), ("whisper web", r"transcri|speech|audio|গলা|অডিও"), ("freebuff", r"code|program|app|repo|কোড"), ("arena", r"compare|which model|তুলনা"), ("pinokio", r"install|ইন্সটল"), ("duck.ai", r"chat|ask|question|second opinion|প্রশ্ন|মতামত")]  # fmt: skip


async def open_helper(files: Files, name: str, words: str = "") -> Result:
    """Opens the free AI that fits, with his words ready to paste."""
    from .reach import in_his_browser

    said = name.lower().strip()
    key = next((k for k in HELPERS if k in said or said.replace(" ", "") == k.replace(" ", "").replace(".", "")), "") or next((k for k, rule in _FOR if re.search(rule, f"{said} {words}", re.I)), "")
    if not key:
        lines = [f"{k}: {v['does']}. {v['free']}" for k, v in HELPERS.items()]
        return Result("The free AIs that you know:\n" + "\n".join(lines) + "\nAsk him which one, or for what.", title="Free AIs", items=lines)
    one = HELPERS[key]
    there, seen = await in_his_browser(one["url"])
    return Result(f"{key} ({urlsplit(one['url']).hostname}) was sent to his browser. {seen} It is for: {one['does']}. {one['free']}. {one['note']}." + (" His words are in the clipboard; he pastes them with Ctrl+V and presses the button himself." if words else ""), title=f"Opened {key}", items=[one["url"]], show={"copy": words[:4000]} if words else {})


for tool in (
    Tool("draw_picture", "Make a new picture out of words, free: on his own graphics card where the painter is installed, else online. For existing pictures of real things use show_picture or the web", {"description": "a full description in English: what, style, light, colours", "shape": "square, wide or tall (optional)"}, draw_picture, "Painting"),
    Tool("sharpen_picture", "Make a small or unclear picture larger and clearer, on this computer", {"file": "the picture: a number such as file 2, or its path", "times": "2, 3 or 4 (optional)"}, sharpen_picture, "Making it clearer"),
    Tool("model_ranking", "Which AI models are the best now, from Arena's own open list", {"kind": "text, code, vision, search, image or video (optional)", "open_only": "yes for models that are open and can run at home (optional)"}, model_ranking, "Reading the ranking"),
    Tool("open_helper", "Open another free AI that fits a task, or tell which ones there are: Freebuff, Whisper Web, Pinokio, Arena, Wan, Clipchamp, LM Studio, Perchance, Meta AI, Duck.ai, Upscayl, Ollama", {"name": "its name, or the task", "words": "the finished text for it, to paste there (optional)"}, open_helper, "Opening a helper"),
):  # fmt: skip
    TOOLS[tool.name] = tool
