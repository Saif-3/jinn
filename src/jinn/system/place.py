"""Where Jinn keeps its things, on Linux and on Windows."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

WINDOWS = sys.platform == "win32"
_LOCAL = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local")
_ROAMING = Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")

DATA = Path(os.environ.get("JINN_DATA") or (_LOCAL / "Jinn" if WINDOWS else Path.home() / ".local/share/jinn"))
CONFIG = Path(os.environ.get("JINN_CONFIG") or (_ROAMING / "Jinn" if WINDOWS else Path.home() / ".config/jinn"))
KEYS = CONFIG if WINDOWS or os.environ.get("JINN_CONFIG") else Path.home() / ".config/nvidia"  # on Linux Jinn found the NVIDIA key here first
PORT = os.environ.get("JINN_PORT", "8786")


def run_folder() -> str | None:
    """A folder in memory for things that live a second, where there is one."""
    return os.environ.get("XDG_RUNTIME_DIR") if not WINDOWS else None


def python_of(name: str) -> Path:
    """The Python of one part (hands, window). Where everything was installed into one, that one."""
    own = DATA / "venvs" / name / ("Scripts/python.exe" if WINDOWS else "bin/python")
    return own if own.exists() else Path(sys.executable)


def program(*names: str) -> str | None:
    """A program by its name, also where Windows puts programs that are not on the path."""
    for name in names:
        if found := shutil.which(name):
            return found
    if WINDOWS:
        roots = [Path(p) for p in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), str(_LOCAL), str(_LOCAL / "Programs")) if p]
        known = {
            "brave": "BraveSoftware/Brave-Browser/Application/brave.exe", "chrome": "Google/Chrome/Application/chrome.exe",
            "msedge": "Microsoft/Edge/Application/msedge.exe", "firefox": "Mozilla Firefox/firefox.exe", "ollama": "Ollama/ollama.exe",
        }  # fmt: skip
        for name in names:
            for root in roots if name in known else ():
                if (path := root / known[name]).is_file():
                    return str(path)
    return None
