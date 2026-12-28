"""The computer itself: memory, heat, battery, opening things, the waste bin. The same words for Linux and Windows.

Linux tells all of it in small files; on Windows psutil and a few calls of the system are asked."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from .place import WINDOWS

_QUIET = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
# Windows: no black window for a moment, and a group of its own so that it can be ended.
NO_WINDOW = {"creationflags": 0x08000000} if WINDOWS else {}


def quiet(flags: int) -> int:
    """Without a console of its own, unless one was asked for (a new console, detached)."""
    return flags if flags & (0x10 | 0x8) else flags | 0x08000000


if WINDOWS and not getattr(subprocess.Popen, "jinn_quiet", False):
    # Jinn's server has no console. Every small helper it starts then gets one from Windows, a black window that stands there
    # for a blink: he saw it as flicker (29 Dec 2026). One forgotten flag is enough, so it is set here for all of them.
    _begin = subprocess.Popen.__init__

    def _quietly(self, *args, **more):
        more["creationflags"] = quiet(more.get("creationflags", 0))
        _begin(self, *args, **more)

    subprocess.Popen.__init__ = _quietly  # type: ignore[method-assign]
    subprocess.Popen.jinn_quiet = True  # type: ignore[attr-defined]
OWN_GROUP = {"creationflags": 0x08000000 | 0x00000200} if WINDOWS else {"start_new_session": True}


class NotPossible(Exception):
    """This computer cannot do that; the words say why."""


def _proc_memory() -> dict[str, int]:
    return {key: int(value.split()[0]) * 1024 for key, value in (line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())}


def memory() -> dict[str, int]:
    """Bytes: total, free (what programs can still have), swap, swap_used."""
    if WINDOWS:
        import psutil

        now, swap = psutil.virtual_memory(), psutil.swap_memory()
        return {"total": now.total, "free": now.available, "swap": swap.total, "swap_used": swap.used}
    now = _proc_memory()
    return {"total": now["MemTotal"], "free": now["MemAvailable"], "swap": now["SwapTotal"], "swap_used": now["SwapTotal"] - now["SwapFree"]}


def load() -> int:
    """How busy the processor is, 0 to 100."""
    if WINDOWS:
        import psutil

        return round(psutil.cpu_percent())
    return min(100, round(100 * os.getloadavg()[0] / (os.cpu_count() or 1)))


def heat() -> int | None:
    """The processor's temperature in °C. Windows tells it only to administrators, so there it is unknown."""
    if WINDOWS:
        return None
    found = {}
    for zone in Path("/sys/class/thermal").glob("thermal_zone*"):
        try:
            found[(zone / "type").read_text().strip()] = int((zone / "temp").read_text()) // 1000
        except (OSError, ValueError):
            continue
    return found.get("x86_pkg_temp") or found.get("TCPU")


def battery() -> tuple[int, str] | None:
    """Its level and what it does, or None on a computer without one."""
    if WINDOWS:
        import psutil

        now = psutil.sensors_battery()
        return None if now is None else (round(now.percent), "charging" if now.power_plugged and now.percent < 100 else "full" if now.power_plugged else "discharging")
    for one in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            return int((one / "capacity").read_text()), (one / "status").read_text().strip().lower()
        except (OSError, ValueError):
            continue
    return None


def on_mains() -> bool:
    now = battery()
    if now is None:
        return True
    if WINDOWS:
        return now[1] != "discharging"
    supplies = [p for p in Path("/sys/class/power_supply").glob("*") if (p / "online").exists() and not p.name.startswith("hid")]
    return not supplies or any((p / "online").read_text().strip() == "1" for p in supplies)


def uptime() -> float:
    if WINDOWS:
        import psutil

        return time.time() - psutil.boot_time()
    return float(Path("/proc/uptime").read_text().split()[0])


def processor() -> str:
    if WINDOWS:
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        except OSError:
            return ""
    return next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")), "")


def system() -> str:
    """The name of the system as its owner would say it."""
    if WINDOWS:
        import platform

        build = int((re.search(r"(\d+)$", platform.version()) or ["0", "0"])[1])
        return f"Windows {11 if build >= 22000 else platform.release()}"
    found = re.search(r'^PRETTY_NAME="?([^"\n]+)', Path("/etc/os-release").read_text(), re.M) if Path("/etc/os-release").exists() else None
    return found[1] if found else "Linux"


def disks() -> list[dict]:
    """The disks and sticks that are in this computer now, with their room. The one with his home comes first."""
    import psutil

    found: dict[str, dict] = {}
    home = Path.home()
    for part in psutil.disk_partitions(all=False):
        place = Path(part.mountpoint)
        if part.fstype in ("squashfs", "overlay", "iso9660") or "cdrom" in part.opts or re.match(r"/(?:boot|efi|snap|var/lib)\b", part.mountpoint):
            continue
        try:
            room = psutil.disk_usage(part.mountpoint)
        except OSError:
            continue
        mine = home.is_relative_to(place)
        one = {"path": str(place), "name": "This computer" if mine else part.mountpoint.rstrip("\\") if WINDOWS else place.name or "Disk", "free": room.free, "size": room.total, "home": mine}
        known = found.get(part.device)
        if room.total > 2**28 and (known is None or mine and len(one["path"]) > len(known["path"]) or not known["home"] and mine):
            found[part.device] = one
    disks_ = sorted(found.values(), key=lambda d: (not d["home"], d["name"]))
    first = max((d for d in disks_ if d["home"]), key=lambda d: len(d["path"]), default=None)
    return [d for d in disks_ if d is first or not d["home"] and d["path"] != "/"][:6]


def launch(*command: str) -> None:
    subprocess.Popen(command, **_QUIET, **OWN_GROUP)


def open_with_default(what: str) -> None:
    """A file, folder or address in the program that he uses for it."""
    if WINDOWS:
        os.startfile(what)  # type: ignore[attr-defined]
    else:
        launch("xdg-open", what)


def bin_it(path: Path) -> None:
    """Into the waste bin, from where he can take it back."""
    if WINDOWS:
        import ctypes
        from ctypes import wintypes

        class Wish(ctypes.Structure):
            _fields_ = [
                ("hwnd", wintypes.HWND), ("func", wintypes.UINT), ("from_", wintypes.LPCWSTR), ("to", wintypes.LPCWSTR), ("flags", ctypes.c_ushort),
                ("aborted", wintypes.BOOL), ("maps", ctypes.c_void_p), ("title", wintypes.LPCWSTR),
            ]  # fmt: skip

        # Delete (3) with undo (0x40), without a question or a window (0x10 | 0x4 | 0x400). The list of names ends with two zeros.
        wish = Wish(None, 3, str(path) + "\0", None, 0x40 | 0x10 | 0x4 | 0x400, False, None, None)
        code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(wish))
        if code or wish.aborted or path.exists():
            raise NotPossible(f"Windows did not move it to the Recycle Bin (code {code})")
        return
    done = subprocess.run(["gio", "trash", str(path)], capture_output=True, text=True, timeout=30)
    if done.returncode:
        raise NotPossible(done.stderr.strip()[:200])


def note(title: str, text: str) -> bool:
    """A notification on the desktop."""
    if os.environ.get("JINN_NOTIFY") == "no":
        return False
    if WINDOWS:
        script = (
            "[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];"
            "$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(2);$t=$x.GetElementsByTagName('text');"
            "[void]$t.Item(0).AppendChild($x.CreateTextNode($env:JINN_TITLE));[void]$t.Item(1).AppendChild($x.CreateTextNode($env:JINN_TEXT));"
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Jinn').Show([Windows.UI.Notifications.ToastNotification]::new($x))"
        )
        subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], env=os.environ | {"JINN_TITLE": title, "JINN_TEXT": text}, **_QUIET, **NO_WINDOW)
        return True
    if not shutil.which("notify-send"):
        return False
    launch("notify-send", "-a", "Jinn", "-i", "jinn", title, text)
    return True


def end_group(pid: int, now: bool = False) -> None:
    """End a program that was started with OWN_GROUP, and everything that it started."""
    if WINDOWS:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], **_QUIET, **NO_WINDOW)
        return
    import signal

    try:
        os.killpg(pid, signal.SIGKILL if now else signal.SIGTERM)
    except ProcessLookupError:
        pass


def shell_words(script: str) -> list[str]:
    """How this system runs a line from the terminal."""
    if WINDOWS:
        return [shutil.which("pwsh") or "powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script]
    return ["bash", "-c", script]
