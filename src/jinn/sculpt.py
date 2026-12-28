"""A picture becomes a thing on the workbench. Three ways, and he chooses each time:

  like    A model with eyes says what it is, and the library of 800,000 open models brings a real one
          of the same kind, with its real parts. The best way for everyday things.
  parts   The model describes the thing part by part, and the bench builds that from its own shapes.
          Rougher, but every part has its name and what it does.
  build   Hunyuan3D (Tencent) makes the very body that is in the picture, on Hugging Face's shared
          computers. The picture goes there, and guests have a few minutes a day.

For the first two he also chooses who looks: the model on this computer, which keeps the picture here,
or the quicker and better one at NVIDIA.

Nothing is sent anywhere before he has pressed one of these three.
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, AsyncIterator

import aiohttp

from .system import place
from .tools import ToolError

FOLDER = Path(os.environ.get("JINN_THINGS", place.DATA / "things")) / "made"
MOST = 80_000_000
_TIME = aiohttp.ClientTimeout(total=420, sock_connect=15)

_SEE = """Look at the picture. Work out what the main thing in it is, and describe that thing as parts that can be taken apart, for a 3D drawing.
Look closely: how many wheels, windows, legs, keys or doors there are, what sits where, which colour each part really has in the picture. Parts that cannot be seen but must be inside may be added at the end, at most four.
"""


def token() -> str:
    """His own free Hugging Face key, if he gave one: the daily limit is larger with it."""
    try:
        found = re.search(r"HF_TOKEN=[\"']?(hf_\w+)", (place.CONFIG / "huggingface.env").read_text())
    except OSError:
        return ""
    return found[1] if found else ""


def small(picture: bytes, side: int = 1024) -> bytes:
    """The picture without its hidden notes (place, time, camera), upright and not larger than needed."""
    from PIL import Image, ImageOps

    try:
        with Image.open(io.BytesIO(picture)) as image:
            image = ImageOps.exif_transpose(image)
            image.thumbnail((side, side))
            out = io.BytesIO()
            clear = image.mode in ("RGBA", "LA", "P")
            image.convert("RGBA" if clear else "RGB").save(out, "PNG" if clear else "JPEG", **({} if clear else {"quality": 90}))
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ToolError("That is not a picture that can be read") from exc
    return out.getvalue()


class Space:
    """One talk with a program on Hugging Face (Gradio's queue)."""

    def __init__(self, http: aiohttp.ClientSession, base: str) -> None:
        self.http, self.base, self.name = http, base, uuid.uuid4().hex[:11]
        self.known: dict[str, int] = {}
        self.head = {"Authorization": f"Bearer {key}"} if (key := token()) else {}

    async def send(self, data: bytes, name: str) -> dict:
        form = aiohttp.FormData()
        form.add_field("files", data, filename=name)
        async with self.http.post(f"{self.base}/upload", data=form, headers=self.head) as reply:
            if reply.status != 200:
                raise ToolError(f"Hugging Face did not take the file (error {reply.status})")
            return {"path": (await reply.json())[0], "orig_name": name, "meta": {"_type": "gradio.FileData"}}

    async def ask(self, what: str, *values: Any) -> list:
        if not self.known:
            async with self.http.get(f"{self.base}/config", headers=self.head) as reply:
                if reply.status != 200:
                    raise ToolError(f"The free computer is asleep or closed (error {reply.status})")
                self.known = {one["api_name"]: one["id"] for one in (await reply.json(content_type=None))["dependencies"] if one.get("api_name")}
        wish = {"data": list(values), "fn_index": self.known[what], "session_hash": self.name, "event_data": None, "trigger_id": None}
        async with self.http.post(f"{self.base}/queue/join", json=wish, headers=self.head) as reply:
            told = await reply.json(content_type=None)
            if reply.status != 200 or "event_id" not in told:
                raise ToolError(_why(told.get("detail") if isinstance(told, dict) else ""))
        async with self.http.get(f"{self.base}/queue/data", params={"session_hash": self.name}, headers=self.head) as reply:
            async for raw in reply.content:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                said = json.loads(line[5:])
                if said.get("msg") == "process_completed" and said.get("event_id") == told["event_id"]:
                    if not said.get("success"):
                        raise ToolError(_why(said.get("output") or {}))
                    return said["output"].get("data") or []
                if said.get("msg") in ("unexpected_error", "close_stream"):
                    raise ToolError(_why(said.get("message")))
        raise ToolError("The free computer stopped before it was ready")

    async def fetch(self, file: Any) -> bytes:
        file = file.get("value", file) if isinstance(file, dict) and "path" not in file else file
        path = file["path"] if isinstance(file, dict) else str(file)
        async with self.http.get(f"{self.base}/file={path}", headers=self.head) as reply:
            if reply.status != 200 or (reply.content_length or 0) > MOST:
                raise ToolError("The finished model could not be fetched")
            return await reply.read()


def _why(said: Any) -> str:
    text = str(said.get("error") if isinstance(said, dict) else said or "")
    if re.search(r"(?i)quota|limit|exceeded|gpu", text):
        return "Today's free time on Hugging Face is used up. Tomorrow it works again, or put a free Hugging Face key into Settings, Models"
    return f"The free computer could not build it{f': {text[:140]}' if text and text != 'None' else ''}"


# Tried on 28 Dec 2026: a biplane from a drawing took 27 seconds. Colours and ready-made pieces would need
# more of the shared computer than it gives to guests, so the bench cuts the body into pieces itself.
_WAYS = (
    ("https://tencent-hunyuan3d-2-1.hf.space", "Hunyuan3D 2.1", lambda file: ("shape_generation", [None, file, None, None, None, None, 24, 5, 7, 256, True, 8000, False])),
    ("https://tencent-hunyuan3d-2.hf.space", "Hunyuan3D 2", lambda file: ("shape_generation", [None, file, None, None, None, None, 24, 5, 7, 256, True, 8000, False])),
)


async def build(picture: bytes, name: str) -> AsyncIterator[dict]:
    """The real body from the picture. Yields what is going on; the last one has the finished thing."""
    picture = await asyncio.to_thread(small, picture)
    problem = ToolError("The free computers on Hugging Face do not answer now. Try it later, or take one of the other ways")
    async with aiohttp.ClientSession(timeout=_TIME) as http:
        for turn, (base, who, wish) in enumerate(_WAYS):
            yield {"say": f"{who} builds the body from your picture. About half a minute" if not turn else f"The first one has no room, now {who}", "part": 0.12 + 0.2 * turn}
            try:
                space = Space(http, base)
                sent = await space.send(picture, "picture.png" if picture[:4] == b"\x89PNG" else "picture.jpg")
                what, values = wish(sent)
                body = await space.fetch((await space.ask(what, *values))[0])
                if body[:4] != b"glTF":
                    raise ToolError("What came back is not a 3D model")
                yield {"say": "Ready", "part": 1, "thing": keep(body, name, f"Built from your picture by {who} (Tencent)", cut=True, tint=await asyncio.to_thread(colours, picture))}
                return
            except ToolError as exc:
                problem = exc
            except (KeyError, IndexError, TypeError, ValueError, aiohttp.ClientError, asyncio.TimeoutError):
                continue
    raise problem


def colours(picture: bytes, many: int = 5) -> list[str]:
    """The main colours of the thing in the picture, without its background. The bench paints the pieces with them."""
    from PIL import Image

    with Image.open(io.BytesIO(picture)) as image:
        image = image.convert("RGBA").resize((96, 96))
    dots = [p for p in image.getdata() if p[3] > 128]
    edge = [image.getpixel((x, y)) for x in range(0, 96, 4) for y in (0, 95)] + [image.getpixel((x, y)) for y in range(0, 96, 4) for x in (0, 95)]
    if sum(p[3] > 128 for p in edge) > len(edge) * 0.6:  # no clear background: what the border looks like is left out
        ground = tuple(sorted(p[i] for p in edge)[len(edge) // 2] for i in range(3))
        dots = [p for p in dots if sum(abs(p[i] - ground[i]) for i in range(3)) > 70] or dots
    line = Image.new("RGB", (len(dots) or 1, 1))
    line.putdata([p[:3] for p in dots] or [(143, 163, 194)])
    few = line.quantize(many)
    palette = few.getpalette()
    return ["#%02x%02x%02x" % tuple(palette[n * 3 : n * 3 + 3]) for _, n in sorted(few.getcolors(), reverse=True)][:many]


_NAME = "What is the main thing in this picture? Answer only with two to four English words that somebody would search a library of 3D models with, the most exact name first, for example: vintage biplane; gaming keyboard; two storey villa. No sentence."


async def like(picture: bytes, online: bool) -> dict:
    """It is recognised, and the library brings a real model of the same thing, with real parts."""
    from . import things

    said = (await _see(picture, _NAME, online, 40)).splitlines()
    name = re.sub(r"[^A-Za-z0-9 -]", "", said[0] if said else "").strip().lower()[:50]
    if not name:
        raise ToolError("I could not recognise what is in the picture")
    for wish in dict.fromkeys((name, " ".join(name.split()[-2:]), name.split()[-1])):
        if real := await things.find(wish):
            return things.on_bench(real, wish) | {"saw": name}
    raise ToolError(f"I see “{name}”, but the library has no good model of it. Let one of the other ways build it")


async def work(way: str, picture: bytes, name: str, online: bool = False) -> AsyncIterator[dict]:
    if way == "build":
        async for step in build(picture, name):
            yield step
        return
    if way not in ("like", "parts"):
        raise ToolError("There is no such way")
    yield {"say": ("NVIDIA’s model looks at it" if online else "The model on this computer looks at it. One to three minutes"), "part": 0.3}
    thing = await (like(picture, online) if way == "like" else describe(picture, online))
    yield {"say": "Ready", "part": 1, "thing": thing}


def keep(body: bytes, name: str, credit: str, **more: Any) -> dict:
    number = uuid.uuid4().hex
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{number}.glb").write_bytes(body)
    told = {"id": number, "name": name[:60] or "From your picture", "credit": credit, "time": time.time(), **more}
    (FOLDER / f"{number}.json").write_text(json.dumps(told, ensure_ascii=False), "utf-8")
    return {"model": f"/api/thing?made={number}", **told}


def made(number: str) -> Path:
    path = FOLDER / f"{number}.glb"
    if not re.fullmatch(r"[0-9a-f]{32}", number) or not path.is_file():
        raise ToolError("There is no such model")
    return path


def lately() -> list[dict]:
    """What was built from pictures, newest first."""
    out = []
    for path in sorted(FOLDER.glob("*.json"), key=lambda p: -p.stat().st_mtime)[:24] if FOLDER.is_dir() else []:
        try:
            told = json.loads(path.read_text("utf-8"))
            out.append({"model": f"/api/thing?made={told['id']}", **told})
        except (OSError, ValueError, KeyError):
            continue
    return out


async def _see(picture: bytes, ask: str, online: bool, length: int) -> str:
    """One question about one picture. online: he allowed NVIDIA (or Gemini) to see it."""
    from . import brain

    seen = await asyncio.to_thread(small, picture, 896)
    if online:
        if not brain.online_ready():
            raise ToolError("The online brain has no key yet")
        kind = "png" if seen[:4] == b"\x89PNG" else "jpeg"
        message = [{"role": "user", "content": [{"type": "text", "text": ask}, {"type": "image_url", "image_url": {"url": f"data:image/{kind};base64,{base64.b64encode(seen).decode()}"}}]}]
        stream = brain._nvidia(message, brain.nvidia_key() or "", False, False, plain=True, large=True, length=length)
    else:
        stream = brain._ollama([{"role": "user", "content": ask, "images": [base64.b64encode(seen).decode()]}], [], await brain.fitting(brain.MODEL), long=length > 200, quick=length <= 200)
    said = ""
    try:
        async for piece in stream:
            said += piece if isinstance(piece, str) else ""
    except brain.BrainError as exc:
        raise ToolError(f"{exc}. Try it once more, or take another way") from None
    return said.strip()


async def describe(picture: bytes, online: bool) -> dict:
    """Seen part by part by a model with eyes, and built from the bench's own shapes."""
    from . import space

    said = await _see(picture, _SEE + space._MAKE.format(thing="the thing in the picture"), online, 7000)
    try:
        found = json.loads(said[said.index("{") : said.rindex("}") + 1])
    except ValueError:
        raise ToolError("The model could not describe this picture part by part. Take another way") from None
    return space.checked(found, "From your picture") | {"about": "Drawn from your picture, part by part. A drawing to learn from, not an exact plan."}


if __name__ == "__main__":
    import sys

    async def main() -> None:
        async for step in build(Path(sys.argv[1]).read_bytes(), Path(sys.argv[1]).stem):
            print(round(time.monotonic()), step, flush=True)

    asyncio.run(main())
