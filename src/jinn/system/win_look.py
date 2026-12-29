"""Windows: where the mouse is, whether its left button is down, and the name of what lies under it.

The name comes from UI Automation, the service of Windows by which screen readers read aloud what is on the screen. Only
buttons, links, tabs and entries of menus and lists give their name; a field in which he writes gives nothing, and a field
for a password least of all.
"""

from __future__ import annotations

import ctypes
import os

if os.name == "nt":
    from ctypes import wintypes

    from ._win32 import ensure_dpi_aware

    _user = ctypes.WinDLL("user32")
    _user.GetAsyncKeyState.argtypes, _user.GetAsyncKeyState.restype = [ctypes.c_int], ctypes.c_short
    _user.GetSystemMetrics.argtypes, _user.GetSystemMetrics.restype = [ctypes.c_int], ctypes.c_int

# UIA control types: Button, CheckBox, ComboBox, Hyperlink, ListItem, MenuItem, RadioButton, SplitButton, TabItem, TreeItem
NAMED = {50000, 50002, 50003, 50005, 50007, 50011, 50013, 50019, 50024, 50031}


class Pointer:
    """Used by one thread only, from beginning to end: COM asks for that."""

    def __enter__(self) -> Pointer:
        ensure_dpi_aware()
        self.button = 2 if _user.GetSystemMetrics(23) else 1  # the buttons may be changed over for a left hand
        self.ask = self.point = None
        try:
            import comtypes
            import comtypes.client

            comtypes.CoInitialize()
            uia = comtypes.client.GetModule("UIAutomationCore.dll")
            self.ask = comtypes.client.CreateObject("{ff48dba4-60ef-4201-aa87-54103eef594e}", interface=uia.IUIAutomation)
            self.point = uia.tagPOINT
        except Exception as exc:  # noqa: BLE001  (without names the places are still known)
            print(f"Jinn: Windows does not tell the names of buttons: {type(exc).__name__}: {exc}", flush=True)
        return self

    def __exit__(self, *_: object) -> None:
        self.ask = None

    def down(self) -> bool:
        return bool(_user.GetAsyncKeyState(self.button) & 0x8000)

    @staticmethod
    def where() -> tuple[float, float]:
        at = wintypes.POINT()
        _user.GetCursorPos(ctypes.byref(at))
        return float(at.x), float(at.y)

    def under(self, x: float, y: float) -> str:
        if self.ask is None:
            return ""
        try:
            one = self.ask.ElementFromPoint(self.point(int(x), int(y)))
            for _ in range(3):  # the picture on a button lies on the button
                if one is None or one.CurrentIsPassword:
                    return ""
                if one.CurrentControlType in NAMED:
                    return " ".join((one.CurrentName or "").split())[:60]
                one = self.ask.ControlViewWalker.GetParentElement(one)
        except Exception:  # noqa: BLE001  (the window is gone already, or does not answer)
            return ""
        return ""
