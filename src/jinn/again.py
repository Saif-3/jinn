"""Jinn closes itself, or closes and starts again, while the computer stays on.

“Restart the Jinn application without restarting the laptop”, he said on 31 Dec 2026, and the laptop was restarted: there was only
that one tool. A small process of its own does it, because Jinn cannot start itself once it is gone.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import urllib.request

from .system import machine, place


def begin(start: bool) -> None:
    """Ends Jinn's window in a few seconds, so that he still hears the answer; start: and opens it again."""
    command = [sys.executable, "-m", "jinn.again", "start" if start else "stop", str(os.getpid())]
    env = os.environ | {"PYTHONPATH": os.pathsep.join(filter(None, [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.environ.get("PYTHONPATH", "")]))}
    if not place.WINDOWS and (run := place.program("systemd-run")):
        own = [run, "--user", "--collect", "-q", *(f"--setenv={k}={v}" for k, v in env.items() if k in ("PYTHONPATH", "WAYLAND_DISPLAY", "DISPLAY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE", "JINN_DATA", "JINN_PORT", "PATH")), "--", *command]
        if subprocess.run(own, stdin=subprocess.DEVNULL, capture_output=True).returncode == 0:
            return
    subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **(machine.NO_WINDOW if place.WINDOWS else {"start_new_session": True}))


def _alive() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{place.PORT}/api/health", timeout=2):
            return True
    except OSError:
        return False


def _windows() -> list[int]:
    if place.WINDOWS:
        told = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*-m jinn.desktop http*' } | ForEach-Object ProcessId"], capture_output=True, text=True, **machine.NO_WINDOW).stdout
    else:
        told = subprocess.run(["pgrep", "-f", "[-]m jinn.desktop http"], capture_output=True, text=True).stdout
    return [int(n) for n in told.split() if n.isdigit()]


def main() -> int:
    start, server = sys.argv[1] == "start", int(sys.argv[2])
    time.sleep(3.5)
    for pid in _windows():
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    for _ in range(40):  # its keeper ends the server when the window is gone
        if not _alive():
            break
        time.sleep(0.25)
    else:
        try:
            os.kill(server, signal.SIGTERM)
        except OSError:
            pass
        time.sleep(2)
    if start:
        time.sleep(1)
        os.execv(sys.executable, [sys.executable, "-m", "jinn"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
