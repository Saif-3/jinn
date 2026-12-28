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
from datetime import datetime
from pathlib import Path

from .learning import DEFAULT_FOLDER
from .tools import TOOLS, Files, Result, Tool, ToolError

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


TOOLS["sort_folder"] = Tool("sort_folder", "Sort, tidy up or organise a whole folder at once: its loose files go into folders by kind (Images, Documents, Video …) or by month. Use this and never create_folder and move_file for it", {"folder": "the folder, for example Downloads", "by": "kind or month (optional: kind)"}, sort_folder, "Sorting the folder", _question)
TOOLS["undo_sorting"] = Tool("undo_sorting", "Take back the last sorting of a folder: every file goes back where it was", {}, undo_sorting, "Putting the files back")
