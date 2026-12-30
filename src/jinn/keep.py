"""How Jinn puts a file on the disk: whole or not at all, looked at again, and never over something of his.

30 Dec 2026, Saif: "file create and save jinis ta perfect korte hobe, eta vul val korle to somossa, file ba flow harai jabe".
Until then a file was written straight to its place. A full disk or a crash in the middle left half of it, two writers at
once could swallow one another, on Windows every line end was changed, and nobody looked whether it really was there.

Now: a draft beside the place, written through to the disk, read back and compared, and only then given its name.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import shutil
import time
from pathlib import Path

from .system import place
from .tools import ToolError

UNDO = place.DATA / "undo"
_RESERVED = re.compile(r"(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?")
_BAD = re.compile(r'[<>:"|?*\x00-\x1f]')
_WHY = {
    errno.ENOSPC: "the disk is full", errno.EDQUOT if hasattr(errno, "EDQUOT") else -1: "the space that he may use is full", errno.EACCES: "that place may not be written to", errno.EPERM: "that place may not be written to",
    errno.EROFS: "that place can only be read", errno.ENAMETOOLONG: "the name is too long", errno.EINVAL: "the system does not take that name",
}  # fmt: skip


def why(exc: OSError) -> str:
    """What stopped it, in plain words."""
    if getattr(exc, "winerror", 0) in (32, 33):
        return "another program has that file open and holds it"
    return _WHY.get(exc.errno or 0, (exc.strerror or type(exc).__name__).lower())


def short_enough(path: Path) -> None:
    """Asked before anything else: the system cannot even look whether a name that is too long is there."""
    if any(len(part.encode()) > 240 for part in path.parts):
        raise ToolError("That name is too long. Make it shorter than 80 letters")


def good_name(path: Path) -> None:
    """A name that every system can keep: a file made on Linux has to live on his Windows laptop too."""
    parts = path.parts[1:] if path.is_absolute() else path.parts
    for part in parts:
        if not place.WINDOWS and part is not path.name and (Path(*path.parts[: path.parts.index(part) + 1])).exists():
            continue  # a folder that is there already
        if bad := _BAD.search(part):
            raise ToolError(f"The name “{part}” has “{bad[0]}” in it, which Windows cannot keep. Choose another name")
        if _RESERVED.fullmatch(part):
            raise ToolError(f"“{part}” is a name that Windows keeps for itself. Choose another one")
        if part != part.rstrip(". ") and part not in (".", ".."):
            raise ToolError(f"The name “{part}” ends with a dot or a blank, which Windows drops. Choose another name")


def free(path: Path) -> Path:
    """The same name with a number behind it, when it is taken."""
    stem, n, target = re.sub(r" \(\d+\)$", "", path.stem), 1, path
    while target.exists():
        n += 1
        target = path.with_name(f"{stem} ({n}){path.suffix}")
    return target


def aside(path: Path, room: Path | None = None) -> Path:
    """The version before a change, so that nothing of his is ever lost. The last hundred are kept."""
    room = room or UNDO
    room.mkdir(parents=True, exist_ok=True, mode=0o700)
    kept = room / f"{time.time_ns()}-{path.name[-60:]}"
    shutil.copyfile(path, kept)
    old = sorted(p for p in room.iterdir() if p.name != "index.jsonl")
    for older in old[:-100]:
        older.unlink(missing_ok=True)
    rows = [r for r in _rows(room) if (room / r["kept"]).exists()] + [{"at": int(time.time()), "path": str(path), "kept": kept.name}]
    (room / "index.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    return kept


def _rows(room: Path) -> list[dict]:
    try:
        return [json.loads(line) for line in (room / "index.jsonl").read_text("utf-8").splitlines() if line.strip()]
    except (OSError, ValueError):
        return []


def versions(path: Path, room: Path | None = None) -> list[dict]:
    """The earlier versions of one file that are kept, the newest first."""
    room = room or UNDO
    return [{**r, "file": room / r["kept"]} for r in reversed(_rows(room)) if r["path"] == str(path) and (room / r["kept"]).is_file()]


def _through(handle) -> None:  # noqa: ANN001
    handle.flush()
    try:
        os.fsync(handle.fileno())
    except OSError:
        pass  # some places (a network folder) cannot do it


def save(path: Path, what: str | bytes, over: bool = False, room: Path | None = None) -> int:
    """Puts it there and gives its size. over: he or Jinn changes a file that is there; its old version is kept.
    Raises ToolError in plain words, and then everything is as it was before."""
    data = what if isinstance(what, bytes) else what.encode("utf-8")
    short_enough(path)
    path = path.resolve() if path.is_symlink() else path  # the file behind a link is changed, the link stays a link
    if not path.exists():
        good_name(path)
    draft = path.with_name(f".{hashlib.sha1(path.name.encode()).hexdigest()[:12]}.{os.getpid()}-{time.time_ns() % 10**9}.jinn")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with draft.open("xb") as handle:
            handle.write(data)
            _through(handle)
        if draft.read_bytes() != data:
            raise ToolError("What came back from the disk is not what was written. Nothing was saved. The disk may be failing")
        if path.exists():
            if not over:
                raise ToolError("A file with that name already exists. Use edit_file to change it or add to it, or choose another name")
            aside(path, room)
            try:
                draft.chmod(path.stat().st_mode)
            except OSError:
                pass
            for again in range(5):
                try:
                    os.replace(draft, path)
                    break
                except PermissionError:  # Windows: a virus scanner or an editor looks at it this moment
                    if again == 4:
                        raise
                    time.sleep(0.15 * (again + 1))
        else:
            _name(draft, path)
        if path.stat().st_size != len(data) or path.read_bytes() != data:
            raise ToolError(f"“{path.name}” is there, but not as it was written. Write it again")
    except OSError as exc:
        raise ToolError(f"“{path.name}” could not be saved: {why(exc)}. Nothing was changed") from None
    finally:
        try:
            draft.unlink(missing_ok=True)
        except OSError:
            pass
    return len(data)


def _name(draft: Path, path: Path) -> None:
    """Gives the draft its name, and never takes the place of a file that somebody has put there in this moment."""
    try:
        if place.WINDOWS:
            os.rename(draft, path)  # on Windows this fails when the name is taken
        else:
            os.link(draft, path)
    except FileExistsError:
        raise ToolError("A file with that name already exists. Use edit_file to change it or add to it, or choose another name") from None
    except OSError as exc:
        if exc.errno not in (errno.EPERM, errno.EOPNOTSUPP, errno.EXDEV, errno.EMLINK, errno.ENOSYS, errno.EACCES):
            raise
        if path.exists():
            raise ToolError("A file with that name already exists. Choose another name") from None
        os.replace(draft, path)  # a USB stick (FAT) knows no second name for one file


def text_of(path: Path) -> tuple[str, str, str]:
    """A text file as (its text with plain line ends, its line end, its encoding), so that a change leaves the rest as it was."""
    data = path.read_bytes()
    code = "utf-8-sig" if data.startswith(b"\xef\xbb\xbf") else "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8"
    try:
        text = data.decode(code)
    except UnicodeDecodeError:
        raise ToolError("That file is not text") from None
    if "\x00" in text:
        raise ToolError("That file is not text")
    ends = "\r\n" if text.count("\r\n") * 2 > text.count("\n") else "\n"
    return text.replace("\r\n", "\n"), ends, code


def put_back(text: str, ends: str = "\n", code: str = "utf-8") -> bytes:
    return (text.replace("\r\n", "\n").replace("\n", ends) if ends != "\n" else text).encode(code)
