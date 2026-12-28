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
    """How good a model is for taking apart, from the beginning of its file: many bodies, not too heavy."""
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
    return min(bodies, 60) + (8 if bodies > 5 else 0) - max(0, bodies - 300) / 20 - points / 60_000, bodies


async def find(thing: str) -> dict | None:
    """A model of this thing, ready on the laptop, or None when the library has no such kind."""
    async with aiohttp.ClientSession(timeout=_TIME) as http:
        kinds = await _list(http)
        kind = kind_of(thing, list(kinds))
        from . import library

        words = library.words_of(thing)
        exact = len(words) == 1 or kind and kind.replace("_", " ").split(" (")[0].lower() == " ".join(words)
        if (not kind or not exact) and (named := await _by_name(http, thing)):  # he asks for something more exact than a kind
            return named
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
        if chosen is None or not chosen[0]:  # nothing of this kind is really called so: the large list by name knows more
            if named := await _by_name(http, thing):
                return named
            if chosen is None or kind in _LOOSE:
                return None
        name, mine = chosen[2].split("/")[1], chosen[3]
        body = await _get(http, f"glbs/{chosen[2]}.glb")
    licence = {"by": "CC BY 4.0", "by-sa": "CC BY-SA 4.0", "by-nc": "CC BY-NC 4.0", "by-nc-sa": "CC BY-NC-SA 4.0", "cc0": "CC0"}.get(str(mine.get("license")), str(mine.get("license") or "Creative Commons"))
    maker = " ".join("".join(c for c in str((mine.get("user") or {}).get("displayName") or "an unknown maker") if c.isprintable()).split())
    made = {"id": name, "name": str(mine.get("name") or thing.title())[:60], "by": maker[:60], "licence": licence, "parts": chosen[4]}
    (FOLDER / f"{name}.glb").write_bytes(body)
    told.write_text(json.dumps(made, ensure_ascii=False), "utf-8")
    return made


async def _by_name(http: aiohttp.ClientSession, thing: str) -> dict | None:
    """From all 800,000: the one that is called like this and is best built for taking apart."""
    from . import library

    told = FOLDER / f"named-{re.sub(r'[^a-z0-9]+', '-', thing.lower()).strip('-')[:60]}.json"
    try:
        made = json.loads(told.read_text("utf-8"))
        if (FOLDER / f"{made['id']}.glb").is_file():
            return made
    except (OSError, ValueError, KeyError):
        pass
    found = await asyncio.to_thread(library.search, thing, 16)
    if not found or found[0]["fit"] < 2.2:  # only some of the words fit: that would be the wrong thing
        return None
    top = [one for one in found if one["fit"] > found[0]["fit"] - 1.1 and 0 < one["size"] < MOST][:12]

    async def look(one: dict) -> tuple[float, int, dict]:
        try:
            head = await _get(http, f"glbs/{one['path']}.glb", 0, 19)
            long = struct.unpack("<I", head[12:16])[0]
            if not 0 < long < 6_000_000:
                return 0, 0, one
            score, bodies = weigh(head[:20] + await _get(http, f"glbs/{one['path']}.glb", 20, 19 + long))
            return (score / 22 + one["fit"] * 2 if score > 0 else 0), bodies, one
        except (aiohttp.ClientError, asyncio.TimeoutError, struct.error, ToolError, KeyError, IndexError, TypeError):
            return 0, 0, one

    seen = sorted(await asyncio.gather(*map(look, top)), key=lambda x: -x[0])
    if not seen or seen[0][0] <= 0:
        return None
    _, bodies, one = seen[0]
    licence = {"by": "CC BY 4.0", "by-sa": "CC BY-SA 4.0", "by-nd": "CC BY-ND 4.0", "by-nc": "CC BY-NC 4.0", "by-nc-sa": "CC BY-NC-SA 4.0", "by-nc-nd": "CC BY-NC-ND 4.0", "cc0": "CC0"}.get(one["licence"], one["licence"] or "Creative Commons")
    body = await _get(http, f"glbs/{one['path']}.glb")
    made = {"id": one["id"], "name": one["name"][:60], "by": " ".join(one["maker"].split()) or "an unknown maker", "licence": licence, "parts": bodies}
    (FOLDER / f"{one['id']}.glb").write_bytes(body)
    told.write_text(json.dumps(made, ensure_ascii=False), "utf-8")
    return made


def model(name: str) -> Path:
    path = FOLDER / f"{name}.glb"
    if not re.fullmatch(r"[0-9a-f]{32}", name) or not path.is_file():
        raise ToolError("There is no such model")
    return path
