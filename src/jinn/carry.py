"""What Jinn has learned on one computer, taken along to another one.

On 29 Dec 2026 he wanted the Jinn on Windows to begin with all that the one on Linux had learned, so that both can be tried
alike. A pack holds: its checked notes, which wish needs which tool and the weights trained from that, his lessons and
corrections, his words, the facts and days of its memory, patterns, trees, and deeds that need no brain any more.

It never holds: keys, recordings of his voice, his face, files, the record of what he did on his screen. His conversations are
only in it when he asks for that (--talks).

Taking in never overwrites: what this computer has learned by itself stays, and what the other one knows more comes to it.

    python -m jinn.carry pack jinn-learned.zip [--talks]
    python -m jinn.carry take jinn-learned.zip
"""

from __future__ import annotations

import argparse
import json
import re
import time
import zipfile
from pathlib import Path
from typing import Any

from .system import place

ROWS = {  # one thing in each line, and by what it is known again
    "knowledge/notes.jsonl": "id", "knowledge/ways.jsonl": "id", "knowledge/worked.jsonl": "id", "knowledge/train.jsonl": "", "knowledge/chooser.jsonl": "text", "knowledge/judged.jsonl": "text", "learning/lessons.jsonl": "id",
}  # fmt: skip
NAMED = ("patterns.json", "memory/days.json", "memory/daybook.json", "learning/reflex.json")  # a name, and what belongs to it
LISTS = {"learning/taught.json": "id", "craft/lessons.json": "lesson"}  # what he taught, and what mistakes in programs taught
TALKS = "learning/turns.jsonl"
HERE = Path(__file__).resolve().parents[2] / "learned"  # beside the program, where the ZIP for Windows has it
_SECRET = re.compile(r"nvapi-[\w-]{12,}|AIza[\w-]{20,}|\bsk-[\w-]{16,}|gh[pousr]_\w{20,}|\bhf_\w{20,}|-----BEGIN [A-Z ]*PRIVATE KEY")


def _lines(text: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _json(text: str, empty: Any) -> Any:
    try:
        found = json.loads(text)
        return found if isinstance(found, type(empty)) else empty
    except ValueError:
        return empty


def _read(path: Path) -> str:
    try:
        return path.read_text("utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def pack(target: Path, talks: bool = False, data: Path | None = None) -> dict[str, int]:
    data, count = data or place.DATA, {}
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:

        def put(name: str, text: str, many: int) -> None:
            if many:
                out.writestr(name, text)
                count[name] = many

        for name in (*ROWS, *((TALKS,) if talks else ())):
            rows = [r for r in _lines(_read(data / name)) if not _SECRET.search(json.dumps(r, ensure_ascii=False))]
            put(name, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), len(rows))
        for name in ("knowledge/study.json", "knowledge/school.json", *NAMED):
            what = _json(_read(data / name), {})
            put(name, json.dumps(what, ensure_ascii=False), len(what))
        cards = _json(_read(data / "knowledge/judge.json"), [])
        put("knowledge/judge.json", json.dumps(cards, ensure_ascii=False), len(cards))
        facts = [f for f in _json(_read(data / "memory/facts.json"), []) if isinstance(f, dict) and not _SECRET.search(str(f.get("fact")))]
        put("memory/facts.json", json.dumps(facts, ensure_ascii=False), len(facts))
        for name in LISTS:
            rows = [r for r in _json(_read(data / name), []) if isinstance(r, dict) and not _SECRET.search(json.dumps(r, ensure_ascii=False))]
            put(name, json.dumps(rows, ensure_ascii=False), len(rows))
        proven = {i: r for i, r in _json(_read(data / "scratch/parts.json"), {}).items() if isinstance(r, dict) and r.get("proven") and re.fullmatch(r"\w+", i) and (data / f"scratch/parts/part_{i}.py").is_file()}
        put("scratch/parts.json", json.dumps(proven, ensure_ascii=False), len(proven))
        for i in proven:  # what it built from nothing, each examined
            out.writestr(f"scratch/parts/part_{i}.py", _read(data / f"scratch/parts/part_{i}.py"))
        for tree in sorted((data / "trees").glob("*.json")) if (data / "trees").is_dir() else []:
            out.write(tree, f"trees/{tree.name}")
            count["trees"] = count.get("trees", 0) + 1
        if (data / "knowledge/chooser.npz").is_file():
            out.write(data / "knowledge/chooser.npz", "knowledge/chooser.npz")
        out.writestr("about.json", json.dumps({"made": int(time.time()), "on": "Windows" if place.WINDOWS else "Linux", "count": count}))
    return count


def _open(source: Path) -> dict[str, bytes]:
    if source.is_dir():
        return {p.relative_to(source).as_posix(): p.read_bytes() for p in source.rglob("*") if p.is_file()}
    with zipfile.ZipFile(source) as packed:
        return {n: packed.read(n) for n in packed.namelist() if not n.endswith("/")}


def _save(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = path.with_name(path.name + ".new")
    draft.write_bytes(data)
    draft.replace(path)


def take(source: Path, data: Path | None = None) -> dict[str, int]:
    """What the other one knows more comes to what is here. Gives how many of each came."""
    data, came = data or place.DATA, {}
    parts = _open(source)
    text = lambda name: parts.get(name, b"").decode("utf-8", "replace")  # noqa: E731
    before = {name: len(_lines(_read(data / name))) for name in ROWS}
    for name, by in (*ROWS.items(), (TALKS, "id")):
        new = _lines(text(name))
        if not new:
            continue
        old = _read(data / name)
        key = lambda r: str(r.get(by)) if by and by in r else json.dumps(r, sort_keys=True, ensure_ascii=False)  # noqa: B023, E731
        have = {key(r) for r in _lines(old)}
        more = [r for r in new if key(r) not in have]
        if more:
            rows = old.splitlines() + [json.dumps(r, ensure_ascii=False) for r in more]
            if name == TALKS:
                rows.sort(key=lambda line: (_lines(line) or [{}])[0].get("time", 0))
            _save(data / name, ("\n".join(rows) + "\n").encode())
            came[name] = len(more)
    if parts.get("knowledge/chooser.npz") and (not (data / "knowledge/chooser.npz").is_file() or before["knowledge/chooser.jsonl"] < len(_lines(text("knowledge/chooser.jsonl")))):
        _save(data / "knowledge/chooser.npz", parts["knowledge/chooser.npz"])  # trained from more sentences than the one here
        came["the trained layer"] = 1
    for name in NAMED:
        new, old = _json(text(name), {}), _json(_read(data / name), {})
        if more := {k: v for k, v in new.items() if k not in old}:
            _save(data / name, json.dumps(old | more, ensure_ascii=False).encode())
            came[name] = len(more)
    for name, by in LISTS.items():
        new, old = [r for r in _json(text(name), []) if isinstance(r, dict) and r.get(by)], _json(_read(data / name), [])
        have = {r.get(by) for r in old if isinstance(r, dict)}
        if more := [r for r in new if r[by] not in have]:
            _save(data / name, json.dumps(old + more, ensure_ascii=False).encode())
            came[name] = len(more)
    from . import craft
    from .ground import PARTS

    new, old = _json(text("scratch/parts.json"), {}), _json(_read(data / "scratch/parts.json"), {})
    more = {}
    for i, r in new.items():
        code = text(f"scratch/parts/part_{i}.py")
        if i in PARTS and isinstance(r, dict) and r.get("proven") and code and not (old.get(i) or {}).get("proven") and not (place.WINDOWS and craft.not_allowed(code)):  # Windows has no closed box
            _save(data / f"scratch/parts/part_{i}.py", code.encode())
            more[i] = r
    if more:
        _save(data / "scratch/parts.json", json.dumps(old | more, ensure_ascii=False).encode())
        came["parts built from nothing"] = len(more)
    new, old = _json(text("knowledge/study.json"), {}), _json(_read(data / "knowledge/study.json"), {})
    if isinstance(new.get("read"), dict):
        first, second = (new, old) if len(new["read"]) >= len(old.get("read", {})) else (old, new)
        read = {**second.get("read", {}), **first["read"]}  # what one has read the other need not read again
        _save(data / "knowledge/study.json", json.dumps(second | first | {"read": read}, ensure_ascii=False).encode())
    new, old = _json(text("knowledge/school.json"), {}), _json(_read(data / "knowledge/school.json"), {})
    if new and new.get("taught", 0) > old.get("taught", 0):
        _save(data / "knowledge/school.json", json.dumps(new, ensure_ascii=False).encode())
    cards, here = _json(text("knowledge/judge.json"), []), _json(_read(data / "knowledge/judge.json"), [])
    if more := [c for c in cards if isinstance(c, dict) and c.get("id") not in {h.get("id") for h in here if isinstance(h, dict)}]:
        _save(data / "knowledge/judge.json", json.dumps(here + more, ensure_ascii=False).encode())
        came["questions for him"] = len(more)
    for name in parts:
        if re.fullmatch(r"trees/[\w.-]+\.json", name) and not (data / name).exists():
            _save(data / name, parts[name])
            came["trees"] = came.get("trees", 0) + 1
    came |= _facts(_json(text("memory/facts.json"), []), data)
    return came


def _facts(new: list, data: Path) -> dict[str, int]:
    from .memory import Memory, _core, clash

    memory, count = Memory(data / "memory"), 0
    rows = memory.facts()
    for f in new:
        if not isinstance(f, dict) or not isinstance(f.get("fact"), str) or not isinstance(f.get("time"), (int, float)):
            continue
        twin = next((r for r in rows if _core(r["fact"]) == _core(f["fact"]) or clash(r["fact"], f["fact"])), None)
        if twin is None:
            rows.append(f)
        elif clash(twin["fact"], f["fact"]) and f["time"] > twin["time"]:  # it changed later, on the other computer
            rows[rows.index(twin)] = f | {"versions": [*twin.get("versions", []), {"fact": twin["fact"], "time": twin["time"], "until": f["time"]}][-20:]}
        else:
            continue
        count += 1
    if count:
        memory.copy()
        memory._save(sorted(rows, key=lambda r: r["time"]))
    return {"facts": count} if count else {}


def at_start() -> str:
    """When the program came with a pack beside it: taken in once."""
    if not (HERE / "about.json").is_file():
        return ""
    made, mark = _json(_read(HERE / "about.json"), {}).get("made", 0), place.DATA / "learned.json"
    if _json(_read(mark), {}).get("made") == made:
        return ""
    came = take(HERE)
    _save(mark, json.dumps({"made": made, "taken": int(time.time()), "came": came}).encode())
    return ", ".join(f"{n} {k}" for k, n in came.items()) or "nothing new"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=("pack", "take"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--talks", action="store_true", help="his conversations too")
    given = parser.parse_args()
    done = pack(given.file, given.talks) if given.what == "pack" else take(given.file)
    print("\n".join(f"{n:6} {k}" for k, n in done.items()) or "nothing")


if __name__ == "__main__":
    main()
