"""The small door between Jinn's server and Jinn's window: one line of JSON goes through it.

On Linux it is a socket in the temporary folder that only he can open, on Windows a pipe with a name."""

from __future__ import annotations

import asyncio
import json
import socket
import tempfile
from pathlib import Path

from .place import PORT, WINDOWS

NAME = f"jinn-window-{PORT}"


async def walk_in(wish: dict) -> tuple[asyncio.StreamReader, asyncio.StreamWriter] | None:
    """A longer talk with the window. None when there is no window, or when it has no time for this."""
    try:
        if WINDOWS:
            loop = asyncio.get_running_loop()
            reader = asyncio.StreamReader(limit=64 * 1024 * 1024)
            protocol = asyncio.StreamReaderProtocol(reader)
            transport, _ = await loop.create_pipe_connection(lambda: protocol, rf"\\.\pipe\{NAME}")  # type: ignore[attr-defined]
            writer = asyncio.StreamWriter(transport, protocol, reader, loop)
        else:
            reader, writer = await asyncio.open_unix_connection(str(Path(tempfile.gettempdir()) / NAME), limit=64 * 1024 * 1024)
        writer.write(json.dumps(wish).encode() + b"\n")
        if (await asyncio.wait_for(reader.readline(), 3)).strip() == b"yes":
            return reader, writer
        writer.close()
    except (OSError, asyncio.TimeoutError):
        pass
    return None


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
