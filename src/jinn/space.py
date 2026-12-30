"""What Jinn shows of the computer around the Orb: his folders, his files as cards, the open
windows, and things that can be taken apart on the workbench.

Everything here is for the page on this laptop. Names of files and windows go nowhere else.
"""

from __future__ import annotations

import asyncio
import html
import io
import json
import mimetypes
import os
import re
import shutil
import subprocess
import threading
import time
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .system import machine, place
from .learning import DEFAULT_FOLDER
from .tools import _SECRET_NAME, _SKIP_FOLDERS, TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

_PICTURES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
_MODELS = {".glb": "model/gltf-binary", ".gltf": "model/gltf+json", ".obj": "text/plain", ".stl": "model/stl"}
_FILMS = {".mp4", ".mkv", ".webm", ".mov", ".avi"}
_SOUNDS = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".opus"}
_OFFICE = {".docx": "word/document.xml", ".odt": "content.xml", ".pptx": "ppt/slides/slide1.xml", ".odp": "content.xml", ".xlsx": "xl/sharedStrings.xml", ".ods": "content.xml"}
_WORDS = {".txt", ".md", ".log", ".csv", ".tsv", ".json", ".jsonl", ".py", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".sh", ".css", ".scss", ".html", ".htm", ".c", ".h", ".cpp", ".rs", ".go", ".java", ".php", ".rb", ".lua", ".sql", ".xml", ".yml", ".yaml", ".toml", ".ini", ".rst"}
_shown: dict[tuple, bytes] = {}  # pictures already made, the last forty
_seen: dict[str, Any] = {"at": -1e9, "folders": []}
THINGS = DEFAULT_FOLDER.parent / "things"


# ── What an act looks like ────────────────────────────────────────────────

_SECRET = re.compile(r"(?i)pass(?:word|code)?|\bpin\b|\botp\b|token|secret|api.?key|পাসওয়ার্ড|পিন|ওটিপি|\d{4,}|[A-Za-z0-9+/_-]{24,}")


def showable(text: str) -> str:
    """His own words, to be seen flying to their place. Nothing that could be a password, a code or a number."""
    text = re.sub(r"\s+", " ", text).strip()
    return text[:80] if text and not _SECRET.search(text) and re.search(r"[^\W\d_]", text) else ""


def _thing(files: Files, path: Path) -> dict:
    """What the map shows of a file: its kind, its name, and the folder it lies in."""
    inside = path.parent
    at = inside.relative_to(files.home).as_posix() if inside != files.home and files.home in inside.parents else ""
    return {"kind": "folder" if path.is_dir() or not path.suffix and not path.is_file() else path.suffix.lower().lstrip(".") or "file", "file": path.name[:80], "at": "/".join(at.split("/")[:2])}


def moving(name: str, given: Any, files: Files) -> dict:
    """For acts on files: the thing that moves over the map, from where and to where. Empty if it is not known yet."""
    if not isinstance(given, dict):
        return {}
    try:
        if name in ("download_file", "download_picture"):
            ending = re.search(r"/[^/?#]*(\.[a-z0-9]{2,5})(?:[?#]|$)", str(given.get("url", "")).lower())
            if name == "download_file":
                from .reach import home_for

                into, what = home_for(files, f"x{ending[1]}" if ending else "x", str(given.get("folder") or "")), ending[1][1:] if ending else "file"
                return {"kind": what, "at": "/".join(into.relative_to(files.home).parts[:2]) if files.home in into.parents else "Downloads"}
            return {"kind": "jpg", "at": str(given.get("folder") or "Pictures").strip("~/").split("/")[0]} if name == "download_picture" else {"kind": ending[1][1:] if ending else "file", "at": "Downloads"}
        if name in ("write_file", "create_folder"):
            told = _thing(files, files.path(str(given.get("file") or given.get("folder") or ""), must_exist=False))
            return told | ({"kind": "folder"} if name == "create_folder" else {})
        if name in ("edit_file", "move_file", "trash_file", "read_file", "open_file") and given.get("file"):
            told = _thing(files, files.path(str(given["file"])))
            if name == "move_file":
                goal = files.path(str(given.get("to_folder", "")), must_exist=False)
                told["to"] = "/".join(goal.relative_to(files.home).parts[:2]) if files.home in goal.parents else ""
            return told
        if name in ("list_folder", "open_folder") and given.get("folder"):
            inside = files.path(str(given["folder"]))
            return {"at": "/".join(inside.relative_to(files.home).parts[:2])} if files.home in inside.parents else {}
        if name == "make_page":
            return {"kind": "html", "at": "Documents"}
    except (ToolError, OSError, ValueError):
        pass
    return {}


def came(files: Files, said: str) -> dict:
    """The file that an act has really made, from the number in its result."""
    if not (number := re.search(r"\[(file|folder) (\d+)\]", said)):
        return {}
    try:
        return _thing(files, files.path(f"file {number[2]}"))
    except (ToolError, OSError):
        return {}


def acting(name: str, given: Any) -> dict:
    """What the page needs to draw this act, and no more than that."""
    if not isinstance(given, dict):
        return {}
    told: dict[str, Any] = {}
    how = given.get("action") or given.get("direction") or given.get("state") or (given.get("keys") if name == "use_keyboard" else given.get("do") if name == "use_mouse" else given.get("keys") or given.get("what") if name == "use_shortcut" else "")
    if how:
        told["how"] = str(how)[:24].lower()
    said = str(given.get("text") or (given.get("query") if name == "search_here" else "") or given.get("fact") or given.get("content") or "")
    if said:
        told["count"] = min(400, len(said))
        if name in ("use_keyboard", "type_on_page", "remember", "search_here") or name in ("write_file", "edit_file", "send_message") and len(said) < 200:
            told["words"] = showable(said)
    # What it is about, in a few of its own words: for the line that says what Jinn does just now.
    about = next((str(given[k]) for k in ("url", "query", "question", "name", "file", "folder", "what", "task", "wish", "subject", "to", "town", "command", "windows", "app", "about", "expression", "topic") if given.get(k)), "")
    if about.startswith(("http://", "https://")):
        about = (urlsplit(about).hostname or "").removeprefix("www.")
    if about and not re.fullmatch(r"(?i)\[?(?:file|folder|picture|link)?[ _]?#?\d+\]?", about.strip()):
        told["about"] = showable(" ".join(about.split())[:70])
    if name == "set_volume" and (level := re.search(r"\d+", str(given.get("level", "")))):
        told["level"] = min(100, int(level[0])) / 100
    elif name == "set_volume" and "mute" == str(given.get("level", "")).strip().lower():
        told["level"] = 0.0
    return told


# ── His folders ───────────────────────────────────────────────────────────


def folders(home: Path | None = None) -> list[dict]:
    """The folders in his home and what lies in them, two levels deep. Hidden ones are not looked into."""
    if home is None and time.monotonic() - _seen["at"] < 20:
        return _seen["folders"]
    root, found = home or Files().home, []

    def look(place: Path, kinds: Counter[str]) -> tuple[int, list[Path]]:
        inside, count = [], 0
        try:
            with os.scandir(place) as entries:
                for entry in entries:
                    if entry.name.startswith(".") or _SECRET_NAME.search(entry.name):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name not in _SKIP_FOLDERS:
                            inside.append(Path(entry.path))
                    else:
                        count += 1
                        kinds[os.path.splitext(entry.name)[1].lower().lstrip(".")[:8] or "file"] += 1
        except OSError:
            pass
        return count, inside

    for top in look(root, Counter())[1]:
        kinds: Counter[str] = Counter()
        count, inside = look(top, kinds)
        found.append({"name": top.name, "files": count, "folders": [{"name": sub.name, "files": look(sub, kinds)[0]} for sub in sorted(inside)[:24]], "kinds": dict(kinds.most_common(24))})
    found.sort(key=lambda f: -(f["files"] + 3 * len(f["folders"])))
    found = sorted(found[:14], key=lambda f: f["name"].lower())
    if home is None:
        _seen.update(at=time.monotonic(), folders=found)
    return found


async def windows() -> list[dict]:
    try:
        return [{"id": w.id, "program": w.program, "title": w.title[:80], "small": w.small} for w in reversed(await DESKTOP.windows()) if w.app != "jinn"][:9]
    except ToolError:
        return []


async def to_front(window: str) -> None:
    found = next((w for w in await DESKTOP.windows() if w.id == window), None)
    if found is None:
        raise ToolError("That window is closed")
    await DESKTOP.do("front", found)


def face(path: Path) -> str:
    """Whether a card can show what the file really looks like: a picture, the first lines, or neither."""
    ending = path.suffix.lower()
    return "picture" if ending in _PICTURES | _FILMS | {".pdf"} else "text" if ending in _WORDS or ending in _OFFICE else ""


_two = threading.Semaphore(2)  # pictures are made two at a time, so that the page stays smooth


def _run(*command: str) -> bytes:
    try:
        return subprocess.run(command if place.WINDOWS else ("nice", "-n", "5", *command), capture_output=True, timeout=12, stdin=subprocess.DEVNULL, **machine.NO_WINDOW).stdout
    except (OSError, subprocess.TimeoutExpired):
        return b""


def pages(files: Files, number: int) -> int:
    if not shutil.which("pdfinfo"):
        import pypdfium2

        paper = pypdfium2.PdfDocument(files.path(f"file {number}"))
        try:
            return len(paper)
        finally:
            paper.close()
    told = re.search(rb"Pages:\s+(\d+)", _run("pdfinfo", str(files.path(f"file {number}"))))
    return int(told[1]) if told else 1


def _paper(path: Path, page: int, side: int) -> io.BytesIO:
    """One page of a PDF where poppler is not installed, as on Windows."""
    import pypdfium2

    out, paper = io.BytesIO(), pypdfium2.PdfDocument(path)
    try:
        sheet = paper[max(0, min(len(paper), page) - 1)]
        sheet.render(scale=side / max(sheet.get_size())).to_pil().convert("RGB").save(out, "JPEG", quality=90)
    finally:
        paper.close()
    out.seek(0)
    return out


def _frame(path: Path) -> io.BytesIO:
    """One frame of a film where ffmpeg is not installed."""
    import av

    out = io.BytesIO()
    try:
        with av.open(str(path)) as film:
            if (film.duration or 0) > 4_000_000:
                film.seek(2_000_000)
            next(film.decode(video=0)).to_image().save(out, "JPEG")
    except (av.error.FFmpegError, StopIteration, IndexError):
        pass
    out.seek(0)
    return out


def thumbnail(files: Files, number: int, large: bool = False, page: int = 1) -> bytes:
    """A picture, one page of a PDF or one frame of a film, small for its card or large to look at."""
    path = files.path(f"file {number}")
    ending, size = path.suffix.lower(), path.stat()
    if face(path) != "picture" or ending in _PICTURES and size.st_size > 60_000_000:
        raise ToolError("There is no picture of that")
    key = (str(path), size.st_mtime_ns, large, page)
    if key in _shown:
        return _shown[key]
    from PIL import Image

    with _two:
        source: Any = path
        if ending == ".pdf" and not shutil.which("pdftoppm"):
            source = _paper(path, page, 1500 if large else 420)
        elif ending in _FILMS and not shutil.which("ffmpeg"):
            source = _frame(path)
        elif ending == ".pdf":
            source = io.BytesIO(_run("pdftoppm", "-f", str(page), "-l", str(page), "-scale-to", "1500" if large else "420", "-jpeg", str(path)))
        elif ending in _FILMS:
            source = io.BytesIO(_run("ffmpeg", "-v", "error", "-ss", "2", "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-") or _run("ffmpeg", "-v", "error", "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-"))
        try:
            with Image.open(source) as image:
                image.draft("RGB", (1800, 1400) if large else (480, 320))
                image.thumbnail((1800, 1400) if large else (400, 300))
                out = io.BytesIO()
                image.convert("RGB").save(out, "WEBP", quality=84 if large else 76)
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise ToolError("There is no picture of that") from exc
    while len(_shown) >= 40:
        _shown.pop(next(iter(_shown)))
    _shown[key] = out.getvalue()
    return _shown[key]


def first_lines(files: Files, number: int, large: bool = False) -> str:
    """The beginning of what is written in a file. Only for his own screen."""
    path = files.path(f"file {number}")
    if face(path) != "text":
        raise ToolError("There are no words in that")
    most = 40_000 if large else 700
    if inner := _OFFICE.get(path.suffix.lower()):
        try:
            with zipfile.ZipFile(path) as packed, packed.open(inner) as handle:
                raw = handle.read(4_000_000 if large else 600_000).decode("utf-8", "ignore")
        except (OSError, KeyError, zipfile.BadZipFile) as exc:
            raise ToolError("There are no words in that") from exc
        raw = re.sub(r"</(?:w:p|a:p|text:p|text:h|si)>", "\n", raw)
        return re.sub(r"\n{3,}", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", raw))).strip()[:most]
    with path.open("rb") as handle:
        data = handle.read(most * 4)
    return "" if b"\0" in data else data.decode("utf-8", "replace")[:most]


def whole(files: Files, number: int) -> tuple[Path, str]:
    """A song, a film or a web page, to be played or looked at as it is."""
    path = files.path(f"file {number}")
    ending = path.suffix.lower()
    kind = _MODELS.get(ending) or "text/html" if ending in (".html", ".htm", *_MODELS) else mimetypes.guess_type(path.name)[0] if ending in _FILMS | _SOUNDS else None
    if not kind:
        raise ToolError("That is not shown this way")
    return path, kind


# ── Things for the workbench ──────────────────────────────────────────────

SHAPES = ("slab", "frame", "board", "chip", "lens", "port", "coil", "fan", "ball", "rod", "disc", "ring")
_MAKE = """Describe {thing} as parts that can be taken apart, for a 3D drawing to learn from.
Answer only with JSON: {{"name": "...", "about": "one short sentence", "parts": [...]}} with 8 to 18 parts. Each part:
{{"name": "...", "about": "what it does, one or two short sentences in simple English", "shape": one of slab (rounded box), frame (hollow rounded box), board (circuit board), chip, lens, port, coil, fan, ball, rod (cylinder standing along y), disc (round plate facing z), ring,
"size": [x, y, z], "at": [x, y, z], "apart": [x, y, z], "color": "#rrggbb", "mark": "very short label or empty", "metal": 0 to 1, "round": corner radius}}
Units: the whole thing is about 150 units tall or wide, centred on 0,0,0. x to the right, y up, z towards the viewer. "at" is where the middle of the part sits when it is assembled: parts must touch or enclose each other as in reality, and an outer shell must be larger than what is inside. "apart" is how far it moves when the thing is opened, 15 to 110 units, in the direction in which it really comes off, so that all parts can be seen apart from each other. Real colours, not too dark."""


def checked(raw: Any, thing: str) -> dict:
    """Only a drawing comes through: names, numbers in bounds, known shapes, colours."""
    if not isinstance(raw, dict) or not isinstance(raw.get("parts"), list):
        raise ToolError("The drawing could not be read")

    def three(value: Any, most: float, least: float = -1e9) -> list[float]:
        numbers = [float(v) for v in value][:3]
        if len(numbers) != 3 or any(n != n for n in numbers):
            raise ValueError
        return [round(max(least, -most, min(most, n)), 2) for n in numbers]

    def part(p: dict) -> dict:
        size = three(p["size"], 260, 0.4)
        made = {"name": str(p["name"])[:40], "about": str(p.get("about", ""))[:220], "shape": p["shape"], "size": size, "at": three(p.get("at", [0, 0, 0]), 220), "apart": three(p.get("apart", [0, 0, 40]), 190)}
        made["color"] = p["color"] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("color"))) else "#8fa3c2"
        if mark := str(p.get("mark") or "").strip()[:12]:
            made["mark"] = mark
        made["metal"] = max(0.0, min(1.0, float(p.get("metal") or 0.1)))
        made["round"] = max(0.0, min(min(size[:2]) / 2, float(p.get("round") or 2)))
        return made

    parts = []
    for p in raw["parts"][:24]:
        try:
            if p["shape"] in SHAPES:
                parts.append(part(p))
        except (KeyError, TypeError, ValueError):
            continue
    if len(parts) < 4:
        raise ToolError("The drawing had too few parts")
    return {"name": str(raw.get("name") or thing)[:40], "about": str(raw.get("about", ""))[:160], "parts": parts}


async def take_apart(files: Files, thing: str = "phone") -> Result:
    """Lays a thing on the workbench: the phone, a 3D file of his, an open model from the library, or a drawing by the brain."""
    thing = re.sub(r"\s+", " ", thing).strip()[:90] or "phone"
    if re.fullmatch(r"(?i)\[?file \d+\]?|.+\.(?:glb|gltf|obj|stl)", thing):
        path = files.path(thing)
        if path.suffix.lower() not in _MODELS:
            raise ToolError("Only .glb, .gltf, .obj and .stl files can lie on the workbench")
        number = files.handle(path).split()[1]
        return Result("His own model lies on the workbench.", "His own model lies on the workbench.", "Workbench", [path.name], show={"view": "bench", "thing": {"file": number, "kind": path.suffix.lower()[1:], "name": path.stem, "credit": "Your own file"}})
    if re.search(r"(?i)\b(phone|mobile|smartphone|iphone|android)\b|ফোন|মোবাইল", thing):
        return Result("The phone lies on the workbench on his screen. He can pull parts off, make them larger or smaller, lay them aside and add others, with the mouse or his hand.", title="Workbench", items=["Phone"], show={"view": "bench"})
    from . import brain, school, things

    try:
        real = None if re.search(r"(?i)\bdrawing|diagram|inside\b", thing) else await things.find(thing)
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError, ToolError):
        real = None
    if real:
        credit = f"By {real['by']}, {real['licence']}, from Objaverse"
        return Result(f"A real 3D model lies on the workbench on his screen: “{real['name']}”, made by {real['by']}. He can take it apart, turn every part all the way round, move parts, and say things like “rotate it left”, “only the wheel”, “put it together”.", title="Workbench", items=[real["name"], credit], show={"view": "bench", "thing": things.on_bench(real, thing)})
    name = re.sub(r"[^\w\u0980-\u09ff]+", "-", thing.casefold()).strip("-")
    kept = THINGS / f"{name}.json"
    try:
        made = checked(json.loads(kept.read_text("utf-8")), thing)
    except (OSError, ValueError, ToolError):
        try:
            said = await (school.ask_teacher(_MAKE.format(thing=thing), 7000) if brain.nvidia_key() else school.ask_pupil("gemma", _MAKE.format(thing=thing), 1800))
            made = checked(json.loads(said[said.index("{") : said.rindex("}") + 1]), thing)
        except (ValueError, brain.BrainError) as exc:
            raise ToolError(f"The drawing of {thing} did not succeed: {exc}") from None
        THINGS.mkdir(parents=True, exist_ok=True, mode=0o700)
        kept.write_text(json.dumps(made, ensure_ascii=False, indent=1), "utf-8")
    return Result(f"{made['name']} lies on the workbench on his screen, with {len(made['parts'])} parts: {', '.join(p['name'] for p in made['parts'][:8])}. It is a drawing to learn from, not an exact plan.", title="Workbench", items=[made["name"]], show={"view": "bench", "thing": made})


TOOLS["take_apart"] = Tool(
    "take_apart", "Lay any thing on the 3D workbench, where he turns it, takes it apart and moves its parts by hand or voice: a phone, car, laptop, engine, house, camera, guitar, heart and so on, or a .glb, .obj or .stl file of his", {"thing": "one or two English words for the thing, for example car; or the file, for example file 3"}, take_apart, "Laying it on the workbench"
)


async def lay_out(files: Files, folder: str) -> list[dict]:
    """The files of one folder as cards, newest first."""
    from .tools import card

    place = files.path(folder)
    if not place.is_dir():
        raise ToolError("That is not a folder")
    entries = await asyncio.to_thread(lambda: sorted((p for p in place.iterdir() if not p.name.startswith(".") and not _SECRET_NAME.search(p.name)), key=lambda p: -p.stat().st_mtime))
    return [card(files, p) for p in entries[:400]]
