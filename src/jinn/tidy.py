"""Sorting a folder as a whole: one question, one move, and one step back.

Asked file by file it never came to an end: the model made the folders one after the other, some
were there already, and then it only spoke about it. Here the program does the work and the model
only says which folder.
"""

from __future__ import annotations

import json
import re
import shutil
import time
import unicodedata
from datetime import datetime
from pathlib import Path

from .learning import DEFAULT_FOLDER
from .tools import TOOLS, Files, Result, Tool, ToolError

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731

LOG = DEFAULT_FOLDER.parent / "undo" / "sorted.json"
KINDS = {
    "Images": "jpg jpeg png gif webp svg bmp heic avif tiff ico psd xcf kra",
    "Video": "mp4 mkv webm mov avi m4v flv",
    "Audio": "mp3 wav ogg flac m4a opus aac mid",
    "Documents": "pdf doc docx odt rtf ppt pptx odp xls xlsx ods csv epub",
    "Text": "txt md log srt vtt",
    "Archives": "zip tar gz bz2 xz zst 7z rar",
    "Programs": "deb rpm appimage flatpakref exe msi apk iso dmg run",
    "Code": "py js ts jsx tsx css json sh yml yaml toml c cpp h rs go java ipynb sql",
    "Web": "html htm mhtml",
    "3D": "glb gltf obj stl blend fbx",
}
_OF = {ending: name for name, endings in KINDS.items() for ending in endings.split()}
_SAME = {"images": ("image", "pictures", "photos"), "video": ("videos", "movies"), "audio": ("music", "sounds"), "documents": ("document", "docs"), "archives": ("archive", "zips"), "text": ("texts", "notes")}
_HALF = (".part", ".crdownload", ".tmp", ".download")


def _plan(files: Files, folder: str, by: str = "") -> tuple[Path, list[tuple[Path, Path]]]:
    path = files.path(folder or "Downloads")
    if not path.is_dir():
        raise ToolError("That is a file, not a folder")
    if path == files.home or not (files.home in path.parents):
        raise ToolError("Only a folder inside the home folder can be sorted, not the home folder itself")
    if any((path / sign).exists() for sign in (".git", "package.json", "pyproject.toml", "Cargo.toml", "Makefile")):
        raise ToolError("That is a project. Its files belong where they are, so it is not sorted")
    there = {p.name.casefold(): p for p in path.iterdir() if p.is_dir()}
    moves, taken = [], set()
    for one in sorted(path.iterdir()):
        if not one.is_file() or one.is_symlink() or one.name.startswith(".") or one.name.endswith(_HALF):
            continue
        if re.search(r"(?i)month|date|মাস|তারিখ", by):
            name = datetime.fromtimestamp(one.stat().st_mtime).strftime("%Y-%m")
        else:
            name = _OF.get(one.suffix.lower().lstrip("."), "Other")
        # A folder that he has already is used, also when he calls it "Pictures" instead of "Images".
        home = next((there[n] for n in (name.casefold(), *_SAME.get(name.casefold(), ())) if n in there), path / name)
        target, n = home / one.name, 1
        while target.exists() or target in taken:  # nothing is ever written over
            n += 1
            target = home / f"{one.stem} ({n}){one.suffix}"
        taken.add(target)
        moves.append((one, target))
    return path, moves


def _counts(moves: list[tuple[Path, Path]]) -> str:
    count: dict[str, int] = {}
    for _, target in moves:
        count[target.parent.name] = count.get(target.parent.name, 0) + 1
    return ", ".join(f"{n} to {name}" for name, n in sorted(count.items(), key=lambda x: -x[1]))


def _question(files: Files, folder: str = "Downloads", by: str = "") -> tuple[str, str] | None:
    path, moves = _plan(files, folder, by)
    if not moves:
        return None
    return f"Sort {len(moves)} files in {path.name}?", f"{_counts(moves)}\n\nYour folders stay where they are. Nothing is deleted, and you can take it back.\n\n" + "\n".join(f"{a.name}  to  {b.parent.name}" for a, b in moves[:14]) + ("\n…" if len(moves) > 14 else "")


def sort_folder(files: Files, folder: str = "Downloads", by: str = "") -> Result:
    path, moves = _plan(files, folder, by)
    inside = path.relative_to(files.home).as_posix()
    if not moves:
        return Result(f"{files.show(path)} is sorted already: no loose files lie in it, only folders.", "It is sorted already: no loose files lie in it, only folders.", "Already sorted", [files.show(path)], show={"folder": inside})
    done: list[list[str]] = []
    made: list[str] = []
    try:
        for source, target in moves:
            if not target.parent.exists():
                target.parent.mkdir()
                made.append(str(target.parent))
            shutil.move(source, target)
            done.append([str(source), str(target)])
    finally:  # also when something went wrong in the middle, the way back is known
        LOG.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        LOG.write_text(json.dumps({"time": int(time.time()), "folder": str(path), "moves": done, "made": made}, ensure_ascii=False), "utf-8")
    left = [p for p, _ in moves if p.exists()]
    if left:
        raise ToolError(f"{len(done)} files were sorted, but {len(left)} are still loose")
    said = f"Sorted {len(done)} files: {_counts(moves)}. Checked: no loose file is left in the folder. He can say “undo the sorting”."
    return Result(said, said, "Sorted", [f"{n}" for n in _counts(moves).split(", ")], show={"folder": inside})


def undo_sorting(files: Files) -> Result:
    try:
        last = json.loads(LOG.read_text("utf-8"))
    except (FileNotFoundError, ValueError):
        raise ToolError("No folder was sorted before") from None
    back = 0
    for source, target in reversed(last["moves"]):
        if Path(target).exists() and not Path(source).exists():
            shutil.move(target, source)
            back += 1
    for folder in last["made"]:
        if Path(folder).is_dir() and not any(Path(folder).iterdir()):
            Path(folder).rmdir()  # only the empty ones that the sorting itself had made
    LOG.unlink()
    path = Path(last["folder"])
    return Result(f"{back} files are back where they were.", f"{back} files are back where they were.", "Taken back", [files.show(path)], show={"folder": path.relative_to(files.home).as_posix()} if files.home in path.parents else None)


def _nothing_in(path: Path, most: int = 3000) -> bool:
    """No file anywhere inside, only folders."""
    for n, one in enumerate(path.rglob("*")):
        if n > most or one.is_file() or one.is_symlink():
            return False
    return True


def empty_folders(files: Files, folder: str = "home") -> Result:
    """What stands there and holds nothing, since when, and whether Jinn made it. On 1 Jan 2027 he asked three times where two empty blocks came from."""
    from .journal import JOURNAL

    root = files.path(folder)
    if not root.is_dir():
        raise ToolError("That is a file, not a folder")
    mine = {Path(f["path"]) for f in JOURNAL.files}
    lines, items = [], []
    for one in sorted(root.iterdir()):
        if one.name.startswith(".") or not one.is_dir() or one.is_symlink():
            continue
        try:
            if not _nothing_in(one):
                continue
            made = time.strftime("%d %b %Y, %I:%M %p", time.localtime(one.stat().st_mtime))
        except OSError:
            continue
        inside = ", ".join(p.relative_to(one).as_posix() for p in list(one.rglob("*"))[:3])
        who = "I made it myself, it stands in my log" if one in mine else "it does not stand in my log, so I cannot say who made it"
        lines.append(f"{files.show(one)}: no file in it" + (f", only the empty folder {inside}" if inside else "") + f"; last changed {made}; {who}")
        items.append(one.name)
    if not lines:
        return Result(f"In {files.show(root)} no folder is empty.", title="No empty folders", items=[])
    return Result("Every block in Space is a folder of his. These hold nothing:\n" + "\n".join(lines) + "\nTell him this, and offer to put them into the trash (trash_file, one after the other, only after his yes). From there they can be brought back.", title=f"{len(items)} empty folders", items=items)


TOOLS["empty_folders"] = Tool("empty_folders", "Which of his folders (the blocks in Space) are empty, since when, and whether you made them. For “why is there an empty block”, “where did this folder come from”", {"folder": "where to look (optional, home by default)"}, empty_folders, "Looking for empty folders")
TOOLS["sort_folder"] = Tool("sort_folder", "Sort, tidy up or organise a whole folder at once: its loose files go into folders by kind (Images, Documents, Video …) or by month. Use this and never create_folder and move_file for it", {"folder": "the folder, for example Downloads", "by": "kind or month (optional: kind)"}, sort_folder, "Sorting the folder", _question)
TOOLS["undo_sorting"] = Tool("undo_sorting", "Take back the last sorting of a folder: every file goes back where it was", {}, undo_sorting, "Putting the files back")


# ── His words ─────────────────────────────────────────────────────────────

_EMPTY = re.compile(_nfc(r"(?i)^(?=.{8,170}$)(?!.*(?:trash|delete|remove|মুছ|ডিলিট|ফেলে দাও)).*(?:\b(?:empty|blank|khali|faka)\b.{0,30}(?:folders?|blocks?|buildings?|ফোল্ডার|ব্লক)|(?:খালি|ফাঁকা) (?:ফোল্ডার|ব্লক|বিল্ডিং|building|block))"))
_ASKS = re.compile(_nfc(r"(?i)\b(?:why|where|how|which|what|who|show|list|find|any)\b|\?|কেন|কোথা|কীভাবে|কিভাবে|কোন|কে |কি|কী|দেখাও|\b(?:keno|kotha|kivabe|kemne|kon|ki|dekhao)\b"))
_OPEN_EN = re.compile(r"(?i)^(?:(?:please|jinn|now|ok)[, ]+)*(?:open|show me|show|go to|take me to) (?:the |my )?(?:folder (?:named |called )?(?P<a>[\w .-]{2,40}?)|(?P<b>[\w .-]{2,40}?) folder)[.!]*$")
_OPEN_BN = re.compile(_nfc(r"(?i)^(?:(?:জিন|আমার|আচ্ছা)[, ]+)*(?P<a>[\w\u0980-\u09ff .-]{2,40}?) (?:ফোল্ডার|folder)(?:টা|ে|টাতে| ta| e)? ?(?:খোলো|খুলো|খুলে দাও|দেখাও|ওপেন করো|যাও|(?:নিয়ে|niye) যাও|kholo|khulo|dekhao)[.!।]*$"))


def match(text: str, files: Files) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """A folder that stands in his home under exactly this name, and the question where the empty ones come from."""
    said = _nfc(text).strip()
    if _EMPTY.search(said) and _ASKS.search(said):
        return "empty_folders", {}, ("", "")
    if m := _OPEN_EN.match(said) or _OPEN_BN.match(said):
        name = next(x for x in m.groups() if x).strip().casefold()
        try:
            there = next((p.name for p in files.home.iterdir() if p.is_dir() and _nfc(p.name).casefold() == name and not p.name.startswith(".")), "")
        except OSError:
            there = ""
        if there:
            return "open_folder", {"folder": there}, ("সামনে খুলে দিয়েছি।", "Here it is.")
    return None


def say(result: Result, bengali: bool) -> str:
    """The empty ones, in words."""
    if not result.items:
        return "কোনো ফোল্ডার খালি নেই।" if bengali else "No folder is empty."
    rows = [line for line in result.text.splitlines() if ": no file in it" in line]
    if not bengali:
        return "Every block in Space is a folder of yours. These hold no file: " + " ".join(f"{line}." for line in rows) + " Shall I put them into the trash?"
    out = []
    for line in rows:
        name, day = line.split(":")[0], (re.search(r"last changed ([^;]+);", line) or [0, ""])[1]
        inside = (re.search(r"only the empty folder ([^;]+);", line) or [0, ""])[1]
        out.append(f"{name}: কোনো ফাইল নেই" + (f", শুধু খালি ফোল্ডার “{inside}”" if inside else "") + f", শেষ বদল {day}, " + ("আমি বানিয়েছিলাম" if "I made it myself" in line else "আমার লগে এটা বানানোর কথা নেই"))
    return "স্পেসের প্রতিটা ব্লক তোমার একটা ফোল্ডার। এগুলোতে কোনো ফাইল নেই। ".replace("তোমার", "আপনার") + "। ".join(out) + "। ট্র্যাশে রাখব?"
