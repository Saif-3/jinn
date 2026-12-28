"""The small door between Jinn's server and Jinn's window: one line of JSON goes through it.

On Linux it is a socket in the temporary folder that only he can open, on Windows a pipe with a name."""

from __future__ import annotations

import json
import socket
import tempfile
from pathlib import Path

from .place import PORT, WINDOWS

NAME = f"jinn-window-{PORT}"


def knock(wish: dict) -> bool:
    """Tell the window something. False when Jinn runs in an ordinary browser."""
    line = json.dumps(wish).encode() + b"\n"
    try:
        if WINDOWS:
            with open(rf"\\.\pipe\{NAME}", "r+b", buffering=0) as pipe:
                pipe.write(line)
            return True
        with socket.socket(socket.AF_UNIX) as door:
            door.settimeout(0.5)
            door.connect(str(Path(tempfile.gettempdir()) / NAME))
            door.sendall(line)
        return True
    except OSError:
        return False
