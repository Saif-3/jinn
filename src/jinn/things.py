"""Real things for the workbench: open 3D models that others have made and given away.

Objaverse (Allen Institute for AI) holds 800,000 models from Sketchfab under Creative Commons
licences; 46,207 of them are sorted by people into 1,156 kinds of things. Jinn looks for the kind,
reads only the beginning of a few files to see which is built of many parts, and fetches the best
one. Who made it and under which licence stays with it and is shown on the bench. Nothing but the
name of the thing leaves the laptop.
"""

from __future__ import annotations

import asyncio
import gzip
import json
import math
import os
import re
import struct
from difflib import get_close_matches
from pathlib import Path

import aiohttp

from .system import place
from .tools import ToolError

FOLDER = Path(os.environ.get("JINN_THINGS", place.DATA / "things")) / "models"
_FROM = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/"
_TIME = aiohttp.ClientTimeout(total=90, sock_connect=10)
MOST = 40_000_000
# What he says, and what the list calls it.
_SAME = {"car": "car_(automobile)", "automobile": "car_(automobile)", "sports car": "car_(automobile)", "laptop": "laptop_computer", "notebook": "laptop_computer", "phone": "cellular_telephone", "plane": "airplane", "aeroplane": "airplane", "jet": "jet_plane", "bike": "bicycle", "motorbike": "motorcycle", "engine": "motor", "car engine": "motor", "monitor": "monitor_(computer_equipment) computer_monitor", "keyboard": "computer_keyboard", "mouse": "mouse_(computer_equipment)", "robot": "toy", "house": "dollhouse", "home": "dollhouse", "building": "dollhouse", "clock": "clock", "gun": "gun", "tv": "television_set", "television": "television_set", "fridge": "refrigerator", "fan": "fan", "headphones": "headset", "camera": "camera", "watch": "watch", "truck": "truck", "train": "train_(railroad_vehicle)", "ship": "ship"}

_LICENCE = {"by": "CC BY 4.0", "by-sa": "CC BY-SA 4.0", "by-nd": "CC BY-ND 4.0", "by-nc": "CC BY-NC 4.0", "by-nc-sa": "CC BY-NC-SA 4.0", "by-nc-nd": "CC BY-NC-ND 4.0", "cc0": "CC0"}
_LOOSE = {"dollhouse", "toy"}  # stand in for a thing that the list does not have: only if the name fits


async def _get(http: aiohttp.ClientSession, path: str, first: int = 0, last: int = 0) -> bytes:
    headers = {"Range": f"bytes={first}-{last}"} if last else {}
    async with http.get(_FROM + path, headers=headers) as reply:
        if reply.status not in (200, 206) or (reply.content_length or 0) > MOST:
            raise ToolError("The library of models did not answer")
        return await reply.read()


async def _list(http: aiohttp.ClientSession) -> dict[str, list[str]]:
    """The kinds of things and their files. Fetched once, two megabytes are kept."""
    kept = FOLDER / "kinds.json"
    try:
        return json.loads(kept.read_text("utf-8"))
    except (OSError, ValueError):
        pass
    kinds, places = await asyncio.gather(_get(http, "lvis-annotations.json.gz"), _get(http, "object-paths.json.gz"))

    def short() -> dict[str, list[str]]:
        where = json.loads(gzip.decompress(places))
        made = {kind: [where[one][5:-4] for one in ones if one in where] for kind, ones in json.loads(gzip.decompress(kinds)).items()}
        FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
        kept.write_text(json.dumps(made), "utf-8")
        return made

    return await asyncio.to_thread(short)


def kind_of(thing: str, kinds: list[str]) -> str:
    """The kind that is meant, or nothing. Never something that only sounds a little like it."""
    said = re.sub(r"\b(?:a|an|the|my|model|3d|of|modern|real)\b|[^a-z ]", " ", thing.lower())
    said = " ".join(said.split())
    if said in _SAME and _SAME[said] in kinds:
        return _SAME[said]
    plain = {re.sub(r"\s*\(.*?\)", "", kind.replace("_", " ")).strip(): kind for kind in reversed(kinds)}
    for word in (said, said.removesuffix("s"), said.split(" ")[-1] if said else ""):
        if word in plain:
            return plain[word]
        if word in _SAME and _SAME[word] in kinds:
            return _SAME[word]
    near = get_close_matches(said, plain, 1, 0.88)
    return plain[near[0]] if near else ""


def weigh(head: bytes) -> tuple[float, int]:
    """How good a model is, from the beginning of its file: several bodies to take apart, enough points to
    look real, pictures on its skin, and not so heavy that the laptop has to breathe hard."""
    if len(head) < 20 or head[:4] != b"glTF":
        return 0, 0
    long = struct.unpack("<I", head[12:16])[0]
    try:
        told = json.loads(head[20 : 20 + long])
    except ValueError:
        return 0, 0
    if any(str(one.get("uri", "data:")).split(":")[0] != "data" for kind in ("buffers", "images") for one in told.get(kind, [])) or set(told.get("extensionsRequired", [])) - {"KHR_materials_unlit", "KHR_texture_transform", "KHR_materials_pbrSpecularGlossiness"}:
        return 0, 0
    bodies = sum(len(mesh.get("primitives", [])) for mesh in told.get("meshes", []))
    points = sum(told["accessors"][p["attributes"]["POSITION"]]["count"] for mesh in told.get("meshes", []) for p in mesh.get("primitives", []) if "POSITION" in p.get("attributes", {}))
    if not bodies or points > 900_000 or points < 300:
        return 0, bodies
    fine = min(1.0, max(0.0, math.log10(points / 1500) / 2.0))  # 1,500 points: a toy; 150,000: every screw
    return 1 + min(bodies, 40) * 0.5 + (6 if bodies > 5 else 0) + 14 * fine + (4 if told.get("images") else 0) - max(0, bodies - 300) / 20 - max(0, points - 400_000) / 40_000, bodies


# One word is often too little for a good find: these are looked for as well.
_ALSO = {"house": ("modern house", "villa", "family house"), "home": ("modern house", "villa"), "building": ("modern building", "apartment building"), "computer": ("gaming pc", "desktop computer"), "pc": ("gaming pc", "computer tower"), "keyboard": ("mechanical keyboard", "computer keyboard"), "monitor": ("computer monitor", "gaming monitor"), "mouse": ("computer mouse", "gaming mouse"), "phone": ("smartphone",), "laptop": ("gaming laptop", "laptop computer"), "car": ("sports car", "race car"), "engine": ("car engine", "v8 engine"), "plane": ("airplane",), "robot": ("robot", "mech robot"), "chair": ("office chair",), "clock": ("mechanical clock",), "watch": ("mechanical watch", "wrist watch")}
_SHELF: dict[str, list[dict]] = {}


def _slug(thing: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", thing.lower()).strip("-")[:60]


async def _shelf(http: aiohttp.ClientSession, thing: str) -> list[dict]:
    """All good models of this thing, the best first. Looked up once and then remembered."""
    from . import library

    kept = FOLDER / f"shelf-{_slug(thing)}.json"
    if (known := _SHELF.get(thing)) is not None:
        return known
    try:
        _SHELF[thing] = json.loads(kept.read_text("utf-8"))
        return _SHELF[thing]
    except (OSError, ValueError):
        pass
    found: dict[str, dict] = {}
    if library.INDEX.is_file():
        plain = " ".join(library.words_of(thing))
        for n, name in enumerate((thing, *_ALSO.get(plain, ()))):
            for one in await asyncio.to_thread(library.search, name, 40):
                if one["fit"] >= 2.2 and 0 < one["size"] < MOST:
                    one["fit"] -= 0.15 * bool(n)
                    if one["id"] not in found or found[one["id"]]["fit"] < one["fit"]:
                        found[one["id"]] = one
    top = sorted(found.values(), key=lambda one: -one["fit"])[:28]

    async def look(one: dict) -> tuple[float, int, dict]:
        try:
            head = await _get(http, f"glbs/{one['path']}.glb", 0, 19)
            long = struct.unpack("<I", head[12:16])[0]
            if not 0 < long < 6_000_000:
                return 0, 0, one
            score, bodies = weigh(head[:20] + await _get(http, f"glbs/{one['path']}.glb", 20, 19 + long))
            return (score / 12 + one["fit"] * 1.6 if score > 0 else 0), bodies, one
        except (aiohttp.ClientError, asyncio.TimeoutError, struct.error, ToolError, KeyError, IndexError, TypeError):
            return 0, 0, one

    seen: list[tuple[float, int, dict]] = []
    for start in range(0, len(top), 10):
        seen += await asyncio.gather(*map(look, top[start : start + 10]))
    shelf = [
        {"id": one["id"], "path": one["path"], "name": one["name"][:60], "by": " ".join(one["maker"].split()) or "an unknown maker", "licence": _LICENCE.get(one["licence"], one["licence"] or "Creative Commons"), "parts": bodies}
        for score, bodies, one in sorted(seen, key=lambda x: -x[0]) if score > 0
    ]
    if shelf:
        FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
        kept.write_text(json.dumps(shelf, ensure_ascii=False), "utf-8")
        _SHELF[thing] = shelf
    return shelf


async def _bring(http: aiohttp.ClientSession, one: dict) -> dict:
    file = FOLDER / f"{one['id']}.glb"
    if not file.is_file():
        body = await _get(http, f"glbs/{one['path']}.glb")
        FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
        file.write_bytes(body)
    return one


async def another(thing: str, after: str = "") -> dict | None:
    """The next best model of the same thing; after the last one the first comes again."""
    async with aiohttp.ClientSession(timeout=_TIME) as http:
        shelf = await _shelf(http, thing)
        if not shelf:
            return None
        at = next((i for i, one in enumerate(shelf) if one["id"] == after), -1)
        for step in range(1, len(shelf) + 1):
            one = shelf[(at + step) % len(shelf)]
            if one["id"] == after:
                continue
            try:
                return {**await _bring(http, one), "of": len(shelf)}
            except (aiohttp.ClientError, asyncio.TimeoutError, ToolError):
                continue
    return None


def on_bench(real: dict, asked: str) -> dict:
    """What the page needs to lay it on the workbench."""
    return {"model": f"/api/thing?id={real['id']}", "id": real["id"], "name": real["name"], "asked": asked, "credit": f"By {real['by']}, {real['licence']}, from Objaverse"}


async def find(thing: str) -> dict | None:
    """A model of this thing, ready on the laptop, or None when the library has no such kind."""
    async with aiohttp.ClientSession(timeout=_TIME) as http:
        if shelf := await _shelf(http, thing):  # by name, from all 800,000: the best built of those that people liked
            for one in shelf[:4]:
                try:
                    return await _bring(http, one)
                except (aiohttp.ClientError, asyncio.TimeoutError, ToolError):
                    continue
        kinds = await _list(http)
        kind = kind_of(thing, list(kinds))
        from . import library

        words = library.words_of(thing)
        exact = len(words) == 1 or kind and kind.replace("_", " ").split(" (")[0].lower() == " ".join(words)
        if not kind or not exact and len(words) > 1 and words[-1] != kind.lower():
            return None
        told = FOLDER / f"{re.sub(r'[^a-z]+', '-', kind.lower()).strip('-')}.json"
        try:
            made = json.loads(told.read_text("utf-8"))
            if (FOLDER / f"{made['id']}.glb").is_file():
                return made
        except (OSError, ValueError, KeyError):
            pass

        async def look(path: str) -> tuple[float, int, str]:
            try:
                head = await _get(http, f"glbs/{path}.glb", 0, 19)
                long = struct.unpack("<I", head[12:16])[0] if len(head) >= 20 else 0
                whole = struct.unpack("<I", head[8:12])[0] if len(head) >= 20 else 0
                if not 0 < long < 6_000_000 or whole > MOST:
                    return 0, 0, path
                return (*weigh(head[:20] + await _get(http, f"glbs/{path}.glb", 20, 19 + long)), path)
            except (aiohttp.ClientError, asyncio.TimeoutError, struct.error, ToolError, KeyError, IndexError, TypeError):
                return 0, 0, path

        seen: list[tuple[float, int, str]] = []
        for start in range(0, 32, 8):
            seen += [one for one in await asyncio.gather(*(look(path) for path in kinds[kind][start : start + 8])) if one[0] > 0]
            if sum(one[0] > 22 for one in seen) >= 3:
                break
        # The best built ones are asked for their names: a model of the wrong thing is no help, however fine it is.
        words = {w for w in re.findall(r"[a-z]{3,}", f"{thing} {kind}".lower())} - {"the", "equipment", "real", "model"}
        chosen: tuple[int, float, str, dict, int] | None = None
        for score, bodies, path in sorted(seen, reverse=True)[:4]:
            shelf, name = path.split("/")
            about = await _get(http, f"metadata/{shelf}.json.gz")
            mine = (await asyncio.to_thread(lambda about=about: json.loads(gzip.decompress(about)))).get(name, {})
            text = f"{mine.get('name', '')} {' '.join(str(t.get('name', '')) for t in mine.get('tags') or [])} {mine.get('description') or ''}".lower()
            fits = sum(any(w.startswith(word[:5]) for w in re.findall(r"[a-z]+", text)) for word in words)
            if chosen is None or (min(fits, 1), score) > chosen[:2]:
                chosen = (min(fits, 1), score, path, mine, bodies)
            if fits:
                break
        if chosen is None or not chosen[0]:  # nothing of this kind is really called so
            if chosen is None or kind in _LOOSE:
                return None
        name, mine = chosen[2].split("/")[1], chosen[3]
        body = await _get(http, f"glbs/{chosen[2]}.glb")
    licence = _LICENCE.get(str(mine.get("license")), str(mine.get("license") or "Creative Commons"))
    maker = " ".join("".join(c for c in str((mine.get("user") or {}).get("displayName") or "an unknown maker") if c.isprintable()).split())
    made = {"id": name, "name": str(mine.get("name") or thing.title())[:60], "by": maker[:60], "licence": licence, "parts": chosen[4]}
    (FOLDER / f"{name}.glb").write_bytes(body)
    told.write_text(json.dumps(made, ensure_ascii=False), "utf-8")
    return made


def model(name: str) -> Path:
    path = FOLDER / f"{name}.glb"
    if not re.fullmatch(r"[0-9a-f]{32}", name) or not path.is_file():
        raise ToolError("There is no such model")
    return path
