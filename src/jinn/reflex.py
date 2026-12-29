"""What was done once with a brain is done the next time without one.

On 29 Dec 2026 he asked that Jinn learns from its own work, so that it becomes quicker and better also without the internet.
The models themselves do not change by using them. What can be learned is which deed belonged to which words:

- a wish that was carried out well goes the same way at once when he says it again;
- two wishes that differ in one name only (“open my physics folder”, “open my music folder”) give a frame, and the frame
  fits the third one that nobody has ever said;
- and the small brain on this computer is shown the nearest wishes of the past with what was right for them.

Only deeds that look at or open something are done in this way. Whatever deletes, sends, buys or runs a command always goes
through a brain and its questions. If he protests, that way is given up at once. All of it lies in one file on this computer.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

from .learning import DEFAULT_FOLDER

SAFE = {
    "open_folder", "open_app", "open_file", "open_website", "search_in_browser", "visit", "media_control", "set_volume", "show_pictures", "play_video", "take_apart", "scroll_page", "browser_go", "browser_tab",
}  # fmt: skip
PATHS = {"open_folder": "folder", "open_file": "file", "show_pictures": "folder"}
MOST = 1500
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
# Words that mean something else each time they are said, and wishes with more than one deed.
_LOOSE = re.compile(
    _nfc(
        r"(?i)\b(?:it|its|this|that|these|those|here|there|him|her|them|again|same|other|another|first|second|third|last|latest|newest|recent|new|random|some|any|next|previous|today|yesterday|tomorrow|now playing|best|then|and|also|not|don'?t|if|file \d+)\b"
        r"|(?:^| )(?:এটা|ওটা|এইটা|ওইটা|এগুলো|ওগুলো|সেটা|এই|ওই|সেই|এখানে|ওখানে|আবার|একই|অন্য|আরেক\S*|প্রথম\S*|শেষ\S*|নতুন|সর্বশেষ|পরের\S*|আগের\S*|আজ\S*|গতকাল\S*|আগামী\S*|তারপর|এরপর|আর|এবং|না|যদি|কোনো|কিছু)(?= |$)"
    )
)


# Words that change nothing about which thing is meant, when somebody wants to have something before him.
_FILL = set(
    _nfc(
        "i we you me my mine our your the a an to of in on at for from with up out is are am be was where there please just now want wants need needs like would could can will let lets go get got take bring give show see look view open start launch run have has put "
        "stuff things thing place one ones all ok okay jinn "
        "আমি আমার আমাকে আমাদের তুমি তোমার আপনি কে টা টি এর একটু প্লিজ জিন এখন তো চাই চাচ্ছি লাগবে দরকার দাও দেন দিন দিও নিয়ে যাও চলো বের করো করে কর করুন খোলো খুলে খুলো খুলুন দেখাও দেখতে দেখি দেখব দেখান চালু জিনিস জিনিসপত্র সব "
        "ami amar amake lagbe dao den kholo khule dekhao dekhte chai cai ber koro kore chalu"
    ).split()
)
_ENDS = tuple(_nfc(e) for e in ("গুলোর", "গুলোকে", "গুলো", "গুলি", "টাকে", "টার", "টা", "টি", "ের", "কে", "তে", "র", "s"))


def core(text: str) -> frozenset[str]:
    """What is meant, without how it is said: “I need the drawing program now” and “open my drawing program” are the same."""
    out = set()
    for word in said(text).split():
        if word in _FILL:
            continue
        for end in _ENDS:
            if word.endswith(end) and len(word) - len(end) >= 3:
                word = word[: -len(end)]
                break
        out.add(word)
    return frozenset(out)


def said(text: str) -> str:
    from .commands import plain

    return plain(text)


def _grams(text: str) -> set[str]:
    text = f"  {text} "
    return {text[i : i + 3] for i in range(len(text) - 2)}


def alike(one: str, two: str) -> float:
    a, b = _grams(one), _grams(two)
    return 2 * len(a & b) / max(1, len(a) + len(b))


class Reflex:
    def __init__(self, folder: Path | None = None):
        self.folder = folder or DEFAULT_FOLDER
        self._seen, self._rows = -1.0, {}
        self.last: tuple[str, float] = ("", 0.0)

    @property
    def _file(self) -> Path:
        return self.folder / "reflex.json"

    @property
    def rows(self) -> dict[str, dict]:
        try:
            changed = self._file.stat().st_mtime
        except OSError:
            self._rows = {} if self._seen >= 0 else self._rows
            self._seen = -1.0
            return self._rows
        if changed != self._seen:
            try:
                rows = json.loads(self._file.read_text("utf-8"))
                self._rows = {k: r for k, r in rows.items() if isinstance(r, dict) and r.get("tool") in SAFE and isinstance(r.get("args"), dict)}
            except (ValueError, OSError, AttributeError):
                self._rows = {}
            self._seen = changed
        return self._rows

    def _save(self, rows: dict[str, dict]) -> None:
        if len(rows) > MOST:
            rows = dict(sorted(rows.items(), key=lambda x: (x[1]["good"], x[1]["time"]))[-MOST:])
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = self._file.with_suffix(".new")
        with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            json.dump(rows, out, ensure_ascii=False)
        draft.replace(self._file)
        self._rows, self._seen = rows, self._file.stat().st_mtime

    # ── Learning ──────────────────────────────────────────────────────────

    def learn(self, text: str, tool: str, args: dict[str, Any], files: Any = None) -> bool:
        """This wish was carried out with this one deed. Kept when it will mean the same the next time."""
        key = said(text)
        if tool not in SAFE or not 3 < len(key) <= 80 or _LOOSE.search(key) or len(key.split()) > 12:
            return False
        args = {k: str(v) for k, v in args.items() if v not in (None, "")}
        if (name := PATHS.get(tool)) and files is not None:  # “file 3” is another file tomorrow
            try:
                path = files.path(args.get(name, ""))
            except Exception:  # noqa: BLE001  (any fault here only means: not learned)
                return False
            args[name] = str(path)
        if any(re.fullmatch(r"(?i)\[?(?:file|folder|picture|link)?[ _]?#?\d+\]?", v) for k, v in args.items() if k != "level"):
            return False
        rows = dict(self.rows)
        old = rows.get(key)
        if old and (old["tool"], old["args"]) == (tool, args):
            row = {**old, "good": old["good"] + 1, "bad": 0 if old["good"] >= old["bad"] + 1 else old["bad"], "time": int(time.time())}
        else:
            row = {"said": text[:120], "tool": tool, "args": args, "good": 1, "bad": 0 if not old else old["bad"], "time": int(time.time())}
        rows[key] = row
        self._save(rows)
        self.last = (key, time.time())
        return True

    def protest(self) -> str:
        """He was not content with what was done just now."""
        key, when = self.last
        if not key or time.time() - when > 240 or key not in self.rows:
            return ""
        rows = dict(self.rows)
        rows[key] = {**rows[key], "bad": rows[key]["bad"] + 2}
        self._save(rows)
        self.last = ("", 0.0)
        return key

    def frames(self) -> list[dict]:
        """Wishes that differ in one place only, where the deed differs in the same way."""
        found: dict[tuple, dict] = {}
        for key, row in self.rows.items():
            if row["bad"] or not row["good"]:
                continue
            for name, value in row["args"].items():
                bare = said(Path(value).name if name == PATHS.get(row["tool"]) else value)
                if len(bare) < 2 or f" {bare} " not in f" {key} " or bare == key:
                    continue
                before, _, behind = f" {key} ".partition(f" {bare} ")
                rest = tuple(sorted((k, v) for k, v in row["args"].items() if k != name))
                home = str(Path(value).parent) if name == PATHS.get(row["tool"]) else ""
                frame = found.setdefault((before.strip(), behind.strip(), row["tool"], name, rest), {"before": before.strip(), "behind": behind.strip(), "tool": row["tool"], "name": name, "rest": dict(rest), "with": set(), "homes": []})
                frame["with"].add(bare)
                if home:
                    frame["homes"].append(home)
        return [f for f in found.values() if len(f["with"]) >= 2 and (f["before"] or f["behind"])]

    # ── Using ─────────────────────────────────────────────────────────────

    def match(self, text: str) -> tuple[str, dict[str, str]] | None:
        """The deed for these words, when it is known for certain."""
        key = said(text)
        if not key or len(key) > 80 or _LOOSE.search(key):
            return None
        rows = self.rows
        if (row := rows.get(key)) and row["good"] > row["bad"] and self._there(row["tool"], row["args"]):
            self.last = (key, time.time())
            return row["tool"], dict(row["args"])
        if key not in rows and len(key.split()) >= 2 and (what := core(key)) and max(map(len, what)) >= 4:  # the same thing, said in another way
            same = [(k, r) for k, r in rows.items() if core(k) == what]
            if same and all(r["good"] > r["bad"] and (r["tool"], r["args"]) == (same[0][1]["tool"], same[0][1]["args"]) for _, r in same) and self._there(same[0][1]["tool"], same[0][1]["args"]):
                self.last = (same[0][0], time.time())
                return same[0][1]["tool"], dict(same[0][1]["args"])
        for f in self.frames():
            inner = f" {key} "
            before, behind = f" {f['before']} " if f["before"] else " ", f" {f['behind']} " if f["behind"] else " "
            if not (inner.startswith(before) and inner.endswith(behind)) or len(inner) <= len(before) + len(behind):
                continue
            value = inner[len(before) : len(inner) - len(behind)].strip()
            if not value or len(value.split()) > 4 or key in rows:  # what he complained about is not tried again by the back door
                continue
            args = {**f["rest"], f["name"]: value}
            if f["homes"]:  # a folder: it has to be really there, under one of the places where the others were
                there = [p for home in dict.fromkeys(f["homes"]) if Path(home).is_dir() for p in Path(home).iterdir() if said(p.stem if f["tool"] == "open_file" else p.name) == value or said(p.name) == value]
                if len(there) != 1:
                    continue
                args[f["name"]] = str(there[0])
            self.last = ("", 0.0)
            return f["tool"], args
        return None

    @staticmethod
    def _there(tool: str, args: dict[str, str]) -> bool:
        return tool not in PATHS or Path(args.get(PATHS[tool], "")).exists()

    def like(self, text: str, most: int = 3, least: float = 0.45) -> list[dict]:
        """The nearest wishes of the past, for the small brain: examples out of his own life."""
        key = said(text)
        near = sorted(((alike(key, k), r) for k, r in self.rows.items() if r["good"] > r["bad"]), key=lambda x: -x[0])[:most]
        return [r for score, r in near if score >= least]

    def told(self, text: str) -> str:
        rows = self.like(text)
        if not rows:
            return ""
        return "\n(What was right for wishes like this one before: " + "; ".join(f"“{r['said'][:80]}” → {r['tool']}({', '.join(f'{k}={v!r}' for k, v in r['args'].items())})" for r in rows) + ". Do the same kind of thing when it fits, with what he names now.)"


REFLEX = Reflex()
