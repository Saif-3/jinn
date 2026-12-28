"""May Jinn use the microphone and the camera, and if not, who says no?

Windows asks nobody when an ordinary program wants them. It has switches in its settings, and when one of them
is off the program only hears that access is denied, or gets pure silence. So the switches are read here
and he is told which one it is (29 Dec 2026: on his Windows neither worked, and nothing said why).
They are only read. Turning them on is his to do; Jinn opens the right page.
"""

from __future__ import annotations

import os
import sys

WINDOWS = sys.platform == "win32"
KINDS = {"microphone": "ms-settings:privacy-microphone", "webcam": "ms-settings:privacy-webcam"}
_STORE = r"SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore"


def _switches(kind: str) -> list[tuple[str, str]]:
    """Which switch, and what it says: Allow or Deny."""
    import winreg

    def value(root: int, path: str) -> str:
        try:
            with winreg.OpenKey(root, path) as key:
                return str(winreg.QueryValueEx(key, "Value")[0])
        except OSError:
            return ""

    his = rf"{_STORE}\{kind}"
    found = [("computer", value(winreg.HKEY_LOCAL_MACHINE, his)), ("programs", value(winreg.HKEY_CURRENT_USER, his)), ("desktop", value(winreg.HKEY_CURRENT_USER, rf"{his}\NonPackaged"))]
    try:  # newer Windows also remembers a no for one single program
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{his}\NonPackaged") as key:
            for i in range(winreg.QueryInfoKey(key)[0]):
                name = winreg.EnumKey(key, i)
                if name.lower().endswith(("#python.exe", "#pythonw.exe", "#qtwebengineprocess.exe")):
                    found.append(("jinn", value(winreg.HKEY_CURRENT_USER, rf"{his}\NonPackaged\{name}")))
    except OSError:
        pass
    return found


def blocked(kind: str) -> str:
    """The switch that is off: computer, programs, desktop or jinn. Empty when none is."""
    if not WINDOWS or kind not in KINDS:
        return ""
    return next((name for name, says in _switches(kind) if says.lower() == "deny"), "")


def why(kind: str) -> str:
    thing = "microphone" if kind == "microphone" else "camera"
    return {
        "computer": f"Windows blocks the {thing} for everybody on this computer. Turn on “{thing.capitalize()} access”.",
        "programs": f"Windows lets no program use the {thing}. Turn on “Let apps access your {thing}”.",
        "desktop": f"Windows lets no desktop program use the {thing}. Turn on “Let desktop apps access your {thing}”.",
        "jinn": f"Windows blocks the {thing} for Jinn. In the list of desktop programs turn on Python or QtWebEngineProcess.",
    }.get(blocked(kind), "")


def show(kind: str) -> bool:
    """Opens the page of the Windows settings where the switch is."""
    if not WINDOWS or kind not in KINDS:
        return False
    os.startfile(KINDS[kind])  # type: ignore[attr-defined]
    return True
