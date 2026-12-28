"""Jinn's growing knowledge: short notes that are found by meaning, not by the same words.

Every note is a point with 256 numbers from a small model on this laptop (EmbeddingGemma).
Notes that are close in meaning are linked, so what is learned becomes one net: a question
finds its nearest notes, and those bring their neighbours. Bengali finds English and back.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

import aiohttp
import numpy as np

from .learning import DEFAULT_FOLDER
from .system import hardware

OLLAMA = os.environ.get("JINN_OLLAMA", "http://127.0.0.1:11434")
EMBEDDER = "embeddinggemma:300m"
SIZE = 256
SAME_TASK = 0.85
FOLDER = Path(os.environ.get("JINN_KNOWLEDGE", DEFAULT_FOLDER.parent / "knowledge"))


async def embed(texts: list[str], question: bool = False) -> np.ndarray | None:
    """One row of numbers for each text, or None when the small model is not there."""
    start = "task: search result | query: " if question else "title: none | text: "
    payload = {"model": EMBEDDER, "input": [start + t[:2500] for t in texts], "keep_alive": "30m", "options": {"num_gpu": 0, "num_thread": hardware.threads("ears")}}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60, sock_connect=3)) as http:
            async with http.post(f"{OLLAMA}/api/embed", json=payload) as reply:
                if reply.status != 200:
                    return None
                rows = np.asarray((await reply.json())["embeddings"], np.float32)[:, :SIZE]
    except (aiohttp.ClientError, TimeoutError, KeyError, ValueError):
        return None
    return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-6)


class Net:
    """Notes in one file, their numbers in another beside it."""

    def __init__(self, name: str, folder: Path | None = None):
        self.folder = folder or FOLDER
        self.name = name
        self.notes: list[dict] = []
        self.points = np.zeros((0, SIZE), np.float32)
        self._seen = 0.0

    @property
    def _file(self) -> Path:
        return self.folder / f"{self.name}.jsonl"

    def load(self) -> None:
        """Read again only when the file has changed: the study process writes it too."""
        try:
            changed = self._file.stat().st_mtime
        except FileNotFoundError:
            return
        if changed == self._seen:
            return
        rows = [json.loads(line) for line in self._file.read_text("utf-8").splitlines() if line.strip()]
        gone = {r["gone"] for r in rows if "gone" in r}
        latest = {r["id"]: r for r in rows if "id" in r and r["id"] not in gone}
        self.notes = list(latest.values())
        self.points = np.array([n.pop("at") for n in self.notes], np.float32).reshape(-1, SIZE) / 127 if self.notes else np.zeros((0, SIZE), np.float32)
        self._seen = changed

    def _write(self, record: dict) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(self._file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    async def add(self, text: str, **about) -> dict | None:
        """Keep a note and tie it to what is already known. The same thing twice is kept once."""
        at = await embed([text])
        if at is None:
            return None
        self.load()
        near = self.points @ at[0] if self.notes else np.zeros(0)
        links = []
        if near.size:
            order = near.argsort()[::-1][:4]
            if near[order[0]] > 0.965:
                return None
            links = [self.notes[i]["id"] for i in order if near[i] > 0.55]
        note = {"id": uuid.uuid4().hex[:12], "text": text, "time": int(time.time()), "links": links, **about}
        self._write({**note, "at": np.round(at[0] * 127).astype(int).tolist()})
        return note

    def forget(self, note_id: str) -> None:
        self._write({"gone": note_id})

    async def near(self, text: str, count: int = 3, least: float = 0.45) -> list[dict]:
        self.load()
        if not self.notes:
            return []
        at = await embed([text], question=True)
        if at is None:
            return []
        close = self.points @ at[0]
        # Measured on 27 Dec 2026: the solution of a similar but different exercise made the small brain
        # copy it and fail (14 tasks: 10 right without it, 5 with it). So a solution has to be of nearly the same task.
        enough = lambda i: close[i] >= (max(least, SAME_TASK) if self.notes[i]["text"].startswith("Python exercise:") else least)  # noqa: E731
        order = [int(i) for i in close.argsort()[::-1] if close[i] >= least and enough(i)][:count]
        return [{**self.notes[i], "close": round(float(close[i]), 3)} for i in order]


NOTES = Net("notes")  # from public sources and from his own lessons
