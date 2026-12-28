"""The whole of Objaverse by name: 800,000 open models, searched on this laptop.

The first list (things.py) knows 1,156 kinds of everyday things. Whoever asks for something more
exact ("a steam engine", "Big Ben", "a powered suit") needs the names that the makers gave. They
are read once from the library's own list (550 MB, not kept) and stand then in one small database.
Models that their makers or Sketchfab marked as only for adults are left out.

    python -m jinn.library        builds it, about ten minutes with a good line
"""

from __future__ import annotations

import gzip
import json
import re
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

from .things import _FROM, FOLDER

INDEX = FOLDER / "library.sqlite"
_NOT = re.compile(r"(?i)\b(?:nsfw|nude|naked|porn\w*|sex\w*|hentai|erotic\w*|lingerie|bikini)\b")
_SMALL_WORDS = {"a", "an", "the", "my", "of", "with", "and", "for", "real", "actual", "model", "3d", "please", "some", "one", "here", "full", "whole", "complete"}


def build(say=print) -> int:
    FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = INDEX.with_suffix(".new")
    base = sqlite3.connect(draft)
    base.execute("create virtual table if not exists models using fts5(name, tags, id unindexed, shelf unindexed, likes unindexed, faces unindexed, size unindexed, licence unindexed, maker unindexed, tokenize='porter unicode61')")
    base.execute("create table if not exists done (shelf text primary key)")
    done = {row[0] for row in base.execute("select shelf from done")}
    shelves = [f"000-{n:03d}" for n in range(160)]
    count = 0
    for shelf in shelves:
        if shelf in done:
            continue
        for wait in (3, 15, 60, 0):
            try:
                with urllib.request.urlopen(f"{_FROM}metadata/{shelf}.json.gz", timeout=90) as reply:
                    told = json.loads(gzip.decompress(reply.read()))
                break
            except (OSError, ValueError) as exc:
                if not wait:
                    raise
                say(f"{shelf}: {type(exc).__name__}, again in {wait} s")
                time.sleep(wait)
        rows = []
        for name, one in told.items():
            tags = " ".join(str(t.get("name", "")) for t in one.get("tags") or [])[:300]
            glb = (one.get("archives") or {}).get("glb") or {}
            if one.get("isAgeRestricted") or _NOT.search(f"{one.get('name')} {tags}") or (glb.get("size") or 0) > 60_000_000:
                continue
            maker = "".join(c for c in str((one.get("user") or {}).get("displayName") or "") if c.isprintable())[:60]
            rows.append((str(one.get("name") or "")[:120], tags, name, shelf, one.get("likeCount") or 0, one.get("faceCount") or 0, glb.get("size") or 0, str(one.get("license") or ""), maker))
        base.executemany("insert into models values (?,?,?,?,?,?,?,?,?)", rows)
        base.execute("insert into done values (?)", (shelf,))
        base.commit()
        count += len(rows)
        say(f"{shelf}: {count:,} models")
        time.sleep(0.4)
    base.execute("insert into models(models) values ('optimize')")
    base.commit()
    base.close()
    draft.replace(INDEX)
    return count


def words_of(thing: str) -> list[str]:
    said = re.sub(r"(?i)\b(iron|spider|bat|super)[ -]?man\b", r"\1 man", thing)  # one word or two, makers write both
    return [w for w in re.findall(r"[a-z0-9]+", said.lower()) if w not in _SMALL_WORDS][:6]


def search(thing: str, most: int = 24) -> list[dict]:
    """The best fitting models: the words in their name first, then those that people liked."""
    words = words_of(thing)
    if not words or not INDEX.is_file():
        return []
    base = sqlite3.connect(f"file:{INDEX}?mode=ro", uri=True)
    try:
        joined = "".join(words[:2]) if len(words) > 1 else ""
        ways = [" ".join(f'"{w}"' for w in words)] + ([" ".join([f'"{joined}"', *(f'"{w}"' for w in words[2:])])] if joined else [])
        rows = []
        for way in ways:
            rows += base.execute("select name, tags, id, shelf, likes, faces, size, licence, maker from models where models match ? order by bm25(models, 8.0, 1.0) limit 160", (way,)).fetchall()
    except sqlite3.Error:
        return []
    finally:
        base.close()
    found = {}
    for name, tags, id_, shelf, likes, faces, size, licence, maker in rows:
        plain = re.findall(r"[a-z0-9]+", name.lower())
        hits = sum(any(p.startswith(w[:5]) for p in plain) for w in words) / len(words)
        extra = max(0, len(plain) - len(words))
        found[id_] = {"name": name, "id": id_, "path": f"{shelf}/{id_}", "licence": licence, "maker": maker, "faces": faces, "size": size, "fit": 3 * hits - 0.12 * extra + min(1.2, 0.25 * likes**0.4) + (0.3 if 2000 < faces < 600_000 else -0.6)}
    return sorted(found.values(), key=lambda one: -one["fit"])[:most]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for one in search(" ".join(sys.argv[1:]), 8):
            print(round(one["fit"], 2), one["name"], "|", one["maker"], one["licence"], one["faces"], one["size"] >> 20, "MB")
    else:
        print(f"{build():,} models")
