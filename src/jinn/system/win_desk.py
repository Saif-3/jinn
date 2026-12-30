"""The desktop of Windows 10 and 11: windows, pictures of the screen, volume, music, programs, power.

Only calls that Windows offers to every program of the person who is logged in; no administrator rights.
Everything here is asked by windows.py, media.py, reach.py and desk.py, which speak the same words on Linux.
"""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
from pathlib import Path

from .machine import NO_WINDOW

if os.name == "nt":
    from ctypes import wintypes

    from ._win32 import ensure_dpi_aware

    _user = ctypes.WinDLL("user32", use_last_error=True)
    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _dwm = ctypes.WinDLL("dwmapi")
    _EACH = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    for _name in ("GetForegroundWindow", "GetWindow"):
        getattr(_user, _name).restype = wintypes.HWND
    _user.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
    _user.EnumWindows.argtypes = [_EACH, wintypes.LPARAM]
    for _name in ("IsWindowVisible", "IsIconic", "SetForegroundWindow", "GetWindowTextLengthW", "BringWindowToTop"):
        getattr(_user, _name).argtypes = [wintypes.HWND]
    _user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    _user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _user.MoveWindow.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL]
    _user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    _user.MonitorFromWindow.restype = wintypes.HANDLE
    _user.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    _user.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    _user.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    _user.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
    _dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    _kernel.OpenProcess.restype = wintypes.HANDLE
    _kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]

_OURS = ("Jinn", "Jinn bar", "Jinn mark", "Card of Jinn")
_TOOL_WINDOW, _NO_ACTIVATE = 0x80, 0x08000000


def _text(window) -> str:
    size = _user.GetWindowTextLengthW(window)
    if not size:
        return ""
    words = ctypes.create_unicode_buffer(size + 1)
    _user.GetWindowTextW(window, words, size + 1)
    return words.value


def _program(window) -> str:
    pid = wintypes.DWORD()
    _user.GetWindowThreadProcessId(window, ctypes.byref(pid))
    process = _kernel.OpenProcess(0x1000, False, pid.value)
    if not process:
        return ""
    try:
        size, name = wintypes.DWORD(1024), ctypes.create_unicode_buffer(1024)
        known = _kernel.QueryFullProcessImageNameW(process, 0, name, ctypes.byref(size))
        return Path(name.value).stem if known else ""
    finally:
        _kernel.CloseHandle(process)


def _place(window) -> tuple[int, int, int, int]:
    box = wintypes.RECT()
    if _dwm.DwmGetWindowAttribute(window, 9, ctypes.byref(box), ctypes.sizeof(box)):  # what is seen, without the unseen border
        _user.GetWindowRect(window, ctypes.byref(box))
    return box.left, box.top, box.right - box.left, box.bottom - box.top


def windows() -> list[dict]:
    """Every window that has a place in the taskbar, the lowest first, as KWin gives them."""
    ensure_dpi_aware()
    found, front = [], _user.GetForegroundWindow()

    def one(window, _) -> bool:
        title, style = _text(window), _user.GetWindowLongW(window, -20)
        cloaked = ctypes.c_int()
        _dwm.DwmGetWindowAttribute(window, 14, ctypes.byref(cloaked), 4)
        if not title or not _user.IsWindowVisible(window) or cloaked.value or style & (_TOOL_WINDOW | _NO_ACTIVATE) or title == "Program Manager":
            return True
        program = _program(window)
        ours = program.lower() in ("python", "pythonw", "jinn") and title.startswith(_OURS)
        x, y, w, h = _place(window)
        found.append({"id": str(int(window)), "title": title, "app": "jinn" if ours else program, "small": bool(_user.IsIconic(window)), "front": window == front, "x": x, "y": y, "w": w, "h": h})
        return True

    _user.EnumWindows(_EACH(one), 0)
    return found[::-1]


def place_of(title: str) -> tuple[float, float] | None:
    """The upper left point of the window whose title begins so, also when it has no place in the taskbar."""
    ensure_dpi_aware()
    found = []

    def one(window, _) -> bool:
        if _user.IsWindowVisible(window) and _text(window).startswith(title):
            found.append(_place(window)[:2])
        return True

    _user.EnumWindows(_EACH(one), 0)
    return found[0] if found else None


def pointer() -> tuple[float, float]:
    ensure_dpi_aware()
    point = wintypes.POINT()
    _user.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


def _to_front(window) -> None:
    if _user.IsIconic(window):
        _user.ShowWindow(window, 9)
    # Windows lets a program come forward only just after a key was pressed: an Alt that does nothing counts as one.
    _user.keybd_event(0x12, 0, 0, 0)
    _user.SetForegroundWindow(window)
    _user.keybd_event(0x12, 0, 2, 0)
    _user.BringWindowToTop(window)


def do(action: str, number: str) -> None:
    window = wintypes.HWND(int(number))
    if action == "front":
        _to_front(window)
    elif action == "minimise":
        _user.ShowWindow(window, 6)
    elif action == "maximise":
        _user.ShowWindow(window, 3)
        _to_front(window)
    elif action == "close":
        _user.PostMessageW(window, 0x0010, 0, 0)
    elif action in ("left", "right"):
        x, y, w, h = area()
        lay([(number, x + (w / 2 if action == "right" else 0), y, w / 2, h)])


def area() -> tuple[float, float, float, float]:
    """The free part of the screen that holds the window in front: without the taskbar."""
    ensure_dpi_aware()

    class Info(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("whole", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]

    info = Info(size=ctypes.sizeof(Info))
    if not _user.GetMonitorInfoW(_user.MonitorFromWindow(_user.GetForegroundWindow(), 2), ctypes.byref(info)):  # 2: the nearest one
        _user.SystemParametersInfoW(0x0030, 0, ctypes.byref(info.work), 0)
    r = info.work
    return float(r.left), float(r.top), float(max(1, r.right - r.left)), float(max(1, r.bottom - r.top))


def lay(places: list[tuple[str, float, float, float, float]]) -> None:
    """Each window to its place, so that what is SEEN of it fills the place: Windows gives every window an unseen border."""
    ensure_dpi_aware()
    for number, x, y, w, h in reversed(places):
        window = wintypes.HWND(int(number))
        _user.ShowWindow(window, 9)  # neither maximised nor minimised
        outer = wintypes.RECT()
        _user.GetWindowRect(window, ctypes.byref(outer))
        sx, sy, sw, sh = _place(window)
        left, top, right, bottom = sx - outer.left, sy - outer.top, outer.right - sx - sw, outer.bottom - sy - sh
        x0, y0, x1, y1 = round(x), round(y), round(x + w), round(y + h)
        _user.SetWindowPos(window, None, x0 - left, y0 - top, x1 - x0 + left + right, y1 - y0 + top + bottom, 0x0040)
        _to_front(window)


def screen_size() -> tuple[int, int]:
    ensure_dpi_aware()
    return _user.GetSystemMetrics(0), _user.GetSystemMetrics(1)


def picture(target: Path, only_front: bool) -> None:
    """The whole main screen or the window in front, as a file that the caller deletes at once."""
    from PIL import ImageGrab

    ensure_dpi_aware()
    box = None
    if only_front and (front := _user.GetForegroundWindow()):
        x, y, w, h = _place(front)
        wide, high = screen_size()
        box = (max(0, x), max(0, y), min(wide, x + w), min(high, y + h))
        if box[2] - box[0] < 20 or box[3] - box[1] < 20:
            box = None
    ImageGrab.grab(box).save(target)


# ── Sound ─────────────────────────────────────────────────────────────────


def _speaker():
    from pycaw.pycaw import AudioUtilities

    return AudioUtilities.GetSpeakers()


def volume(say: str) -> str:
    """up, down, mute, unmute or a number; the answer is what it is now."""
    import comtypes

    comtypes.CoInitialize()
    try:
        master = _speaker().EndpointVolume
        now = round(master.GetMasterVolumeLevelScalar() * 100)
        if say in ("mute", "unmute"):
            master.SetMute(say == "mute", None)
        else:
            now = max(0, min(100, now + 10 if say == "up" else now - 10 if say == "down" else int(say)))
            master.SetMute(0, None)
            master.SetMasterVolumeLevelScalar(now / 100, None)
        return f"{now}%"
    finally:
        comtypes.CoUninitialize()


def sounds() -> list[tuple[str, object]]:
    """Every program that makes a sound now, except Jinn: its name and its own volume."""
    from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

    found = []
    for session in AudioUtilities.GetAllSessions():
        name = session.Process.name() if session.Process else ""
        if not name or name.lower().startswith(("python", "qtwebengine")) or session.State != 1:
            continue
        if session._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue() > 0.0005:
            found.append((name, session.SimpleAudioVolume))
    return found


def devices() -> dict[str, str]:
    import comtypes

    comtypes.CoInitialize()
    try:
        from pycaw.pycaw import AudioUtilities

        names = {}
        for kind, ask in (("speaker", AudioUtilities.GetSpeakers), ("microphone", AudioUtilities.GetMicrophone)):
            try:
                one = ask()
                one = one if hasattr(one, "FriendlyName") else AudioUtilities.CreateDevice(one)
                names[kind] = one.FriendlyName or ""
            except Exception:  # noqa: BLE001  (no such device)
                continue
        return names
    finally:
        comtypes.CoUninitialize()


async def players() -> list[dict]:
    """What Windows itself shows above the volume: every program that plays, with title and clock."""
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager

    manager = await Manager.request_async()
    found = []
    for session in manager.get_sessions():
        about, clock, state = await session.try_get_media_properties_async(), session.get_timeline_properties(), session.get_playback_info()
        status = {4: "Playing", 5: "Paused"}.get(int(state.playback_status), "Stopped")
        found.append({"name": session.source_app_user_model_id, "status": status, "position": clock.position.total_seconds(), "length": clock.end_time.total_seconds(), "title": about.title or ""})
    return found


async def tell(name: str, method: str) -> None:
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager

    for session in (await Manager.request_async()).get_sessions():
        if session.source_app_user_model_id == name:
            await {"Pause": session.try_pause_async, "Play": session.try_play_async, "Next": session.try_skip_next_async, "Previous": session.try_skip_previous_async}[method]()
            return


# ── Programs and power ────────────────────────────────────────────────────


def applications() -> dict[str, tuple[str, str]]:
    """The Start menu: name, the shortcut that starts it, and nothing else to search in."""
    found: dict[str, tuple[str, str]] = {}
    for root in (os.environ.get("APPDATA"), os.environ.get("PROGRAMDATA")):
        for link in sorted((Path(root) / "Microsoft/Windows/Start Menu/Programs").rglob("*.lnk")) if root else ():
            if not re.search(r"(?i)uninstall|readme|help|website|documentation|manual", link.stem):
                found.setdefault(link.stem, (str(link), link.parent.name.lower()))
    for name, opens in (("Settings", "ms-settings:"), ("Calculator", "calculator:"), ("Microsoft Store", "ms-windows-store:"), ("Camera", "microsoft.windows.camera:"), ("Photos", "ms-photos:"), ("Clock", "ms-clock:")):
        found.setdefault(name, (opens, ""))
    for name, program in (("Notepad", "notepad.exe"), ("File Explorer", "explorer.exe"), ("Task Manager", "taskmgr.exe"), ("Paint", "mspaint.exe")):
        found.setdefault(name, (program, ""))
    return found


POWER = {
    "restart": ["shutdown", "/r", "/t", "0"], "shut_down": ["shutdown", "/s", "/t", "0"], "log_out": ["shutdown", "/l"],
    "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"], "lock": ["rundll32.exe", "user32.dll,LockWorkStation"],
}  # fmt: skip


def show_in_explorer(path: Path) -> None:
    subprocess.Popen(["explorer", str(path)] if path.is_dir() else f'explorer /select,"{path}"', **NO_WINDOW)
