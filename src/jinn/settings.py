"""Saif's own choices about how Jinn behaves, in one small file on this laptop."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .system import place

FILE = Path(os.environ.get("JINN_SETTINGS", place.DATA / "settings.json"))
CHOICES = {
    "ask": ("matters", "all"),  # before what costs something, or before every step that touches the laptop
    "shell": ("ask", "free"),  # free: commands run at once, only the dangerous ones are asked (console.py)
    "own_folder": (False, True),  # new files in Documents/Jinn without a question
    "eyes": (True, False),  # always reads the window in front
    "share": (True, False),  # online brains may see what is not sensitive (guard.py). His decision of 28 Dec 2026
    "face": (False, True),  # looks for two seconds who is there when a talk begins
    "browser": ("inside", "brave"),  # where web pages open: in Jinn's own window, or in a Brave window of its own
    "follow": (False, True),  # learns from what he does himself: programs, windows, buttons (follow.py)
    "learn_closed": (True, False),  # goes on learning with the online brains when its window is shut (study.py). He asked for it on 30 Dec 2026
    "mentor_a_day": (20, 5, 10, 40, 80),  # how often Claude may be asked, each time after his yes (mentor.py)
    "live": (False, True),  # talking through Google's Gemini Live: quick, but his voice leaves this computer
    "live_voice": ("Charon", "Kore", "Puck", "Aoede", "Orus", "Leda", "Fenrir", "Zephyr"),
    "voice_online": (True, False),  # answers are read by the voice of Live also outside of it (reader.py). The words go to Google
    "drawing": ("", "opengl", "soft"),  # Windows: how the window reaches the screen, for graphics that flicker (desktop.py)
    "lu_brain": ("online", "here"),  # LU thinks with the online brain, or on this computer alone (lu.py)
    "youtube": ("ask", "his", "jinn", "firefox"),  # where YouTube opens when he does not say it: ask him (where.py)
}


class Settings:
    def __init__(self, file: Path | None = None):
        self.file = file or FILE

    def all(self) -> dict:
        try:
            saved = json.loads(self.file.read_text("utf-8"))
        except (OSError, ValueError):
            saved = {}
        return {name: saved.get(name) if saved.get(name) in allowed else allowed[0] for name, allowed in CHOICES.items()}

    def __getitem__(self, name: str):
        return self.all()[name]

    def set(self, name: str, value) -> None:
        if name not in CHOICES or value not in CHOICES[name] or type(value) is not type(CHOICES[name][0]):
            raise ValueError(f"unknown setting {name}")
        self.file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        new = self.file.with_suffix(".new")
        new.write_text(json.dumps(self.all() | {name: value}), "utf-8")
        new.replace(self.file)


SETTINGS = Settings()
