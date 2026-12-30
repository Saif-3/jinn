"""Linux input backend: a virtual mouse and keyboard through /dev/uinput.

It works the same on X11 and Wayland and needs no permission dialog, only write
access to /dev/uinput, which logind gives to the person at the screen. Takes the
same OSEvents as the macOS and Windows backends.
"""

from __future__ import annotations

import fcntl
import os
import struct
import subprocess
import time

from .events import OSEvent

_EV_SYN, _EV_KEY, _EV_REL, _EV_ABS = 0, 1, 2, 3
_REL_HWHEEL, _REL_WHEEL = 6, 8
_SET_EVBIT, _SET_KEYBIT, _SET_RELBIT, _SET_ABSBIT, _SET_PROPBIT = (0x40045564 + n for n in (0, 1, 2, 3, 10))
_DEV_CREATE, _DEV_DESTROY = 0x5501, 0x5502
_ABS_MAX = 32767
_BUTTONS = {"left": 0x110, "right": 0x111, "middle": 0x112}
# linux/input-event-codes.h, by the key names of act/keys.py
_KEYS = {
    **{c: 2 + i for i, c in enumerate("1234567890-=")},
    **{c: 16 + i for i, c in enumerate("qwertyuiop[]")},
    **{c: 30 + i for i, c in enumerate("asdfghjkl;'`")},
    **{c: 43 + i for i, c in enumerate("\\zxcvbnm,./")},
    **{f"f{n}": 58 + n for n in range(1, 11)},
    "f11": 87, "f12": 88, "escape": 1, "delete": 14, "tab": 15, "return": 28, "control": 29, "shift": 42, "rightshift": 54,
    "option": 56, "space": 57, "capslock": 58, "rightcontrol": 97, "rightoption": 100, "home": 102, "up": 103, "pageup": 104,
    "left": 105, "right": 106, "end": 107, "down": 108, "pagedown": 109, "forwarddelete": 111, "cmd": 125, "rightcmd": 126,
    "keypadenter": 96, "+": 13, "print": 99, "insert": 110, "help": 138,
}  # fmt: skip


def available() -> bool:
    return os.access("/dev/uinput", os.W_OK)


class UinputBackend:
    name = "uinput"
    max_type_chars = 5000

    def __init__(self, width: int, height: int) -> None:
        self.size = (width, height)
        # Two devices: one that is both a keyboard and an absolute pointer is ignored by libinput.
        self._pointer = self._create(b"Jinn pointer", _BUTTONS.values(), pointer=True)
        self._keyboard = self._create(b"Jinn keyboard", set(_KEYS.values()))
        time.sleep(0.4)  # the desktop needs a moment to notice them

    @staticmethod
    def _create(name: bytes, keys, pointer: bool = False) -> int:
        fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        fcntl.ioctl(fd, _SET_EVBIT, _EV_KEY)
        for key in keys:
            fcntl.ioctl(fd, _SET_KEYBIT, key)
        limits = [0] * 64
        if pointer:
            fcntl.ioctl(fd, _SET_PROPBIT, 0)  # INPUT_PROP_POINTER
            fcntl.ioctl(fd, _SET_EVBIT, _EV_REL)
            for wheel in (_REL_WHEEL, _REL_HWHEEL):
                fcntl.ioctl(fd, _SET_RELBIT, wheel)
            fcntl.ioctl(fd, _SET_EVBIT, _EV_ABS)
            for axis in (0, 1):
                fcntl.ioctl(fd, _SET_ABSBIT, axis)
                limits[axis] = _ABS_MAX
        os.write(fd, struct.pack("80sHHHHi64i64i64i64i", name, 3, 0x4A, 1 + pointer, 1, 0, *limits, *[0] * 192))
        fcntl.ioctl(fd, _DEV_CREATE)
        return fd

    def close(self) -> None:
        for fd in (self._pointer, self._keyboard):
            fcntl.ioctl(fd, _DEV_DESTROY)
            os.close(fd)

    @staticmethod
    def _send(fd: int, *events: tuple[int, int, int]) -> None:
        for kind, code, value in (*events, (_EV_SYN, 0, 0)):
            os.write(fd, struct.pack("llHHi", 0, 0, kind, code, value))
        time.sleep(0.008)

    def _key(self, name: str, down: bool) -> None:
        if name not in _KEYS:
            raise ValueError(f"unavailable key on Linux: {name!r}")
        self._send(self._keyboard, (_EV_KEY, _KEYS[name], int(down)))

    def _paste(self, text: str, terminal: bool = False) -> None:
        """Key codes cannot spell Bengali, so text goes through the clipboard, which is then put back."""
        klipper = ["qdbus6", "org.kde.klipper", "/klipper"]

        def call(*args: str) -> str:
            return subprocess.run([*klipper, *args], capture_output=True, text=True, timeout=5, check=True).stdout.rstrip("\n")

        before = call("org.kde.klipper.klipper.getClipboardContents")
        call("org.kde.klipper.klipper.setClipboardContents", text)
        time.sleep(0.12)
        held = ("control", "shift") if terminal else ("control",)
        for name, down in (*((key, True) for key in held), ("v", True), ("v", False), *((key, False) for key in reversed(held))):
            self._key(name, down)
        time.sleep(0.25)
        if before:
            call("org.kde.klipper.klipper.setClipboardContents", before)

    def post(self, e: OSEvent) -> None:
        if e.kind == "sleep":
            time.sleep(e.ms / 1000)
        elif e.kind in ("key_down", "key_up"):
            self._key(e.key or "", e.kind == "key_down")
        elif e.kind == "unicode":
            self._paste(e.text or "", terminal=e.key == "terminal")
        elif e.kind in ("mouse_move", "mouse_drag", "mouse_down", "mouse_up", "scroll"):
            if e.x is not None and e.y is not None:
                spots = (max(0, min(_ABS_MAX, round(v * _ABS_MAX / (size - 1)))) for v, size in zip((e.x, e.y), self.size))
                self._send(self._pointer, *((_EV_ABS, axis, spot) for axis, spot in enumerate(spots)))
            if e.kind in ("mouse_down", "mouse_up"):
                self._send(self._pointer, (_EV_KEY, _BUTTONS[e.button], int(e.kind == "mouse_down")))
            elif e.kind == "scroll":
                self._send(self._pointer, (_EV_REL, _REL_WHEEL, e.dy), (_EV_REL, _REL_HWHEEL, -e.dx))
        else:
            raise ValueError(f"unknown event kind {e.kind}")
