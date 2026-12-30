"""Starts Jinn: its server, Ollama when it is there, and its window. Closing the window ends what was started.

    python -m jinn                 the window
    python -m jinn --browser       in the web browser; Ctrl+C ends it
    python -m jinn --install       puts Jinn into the application menu (Linux) or the Start menu (Windows)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

from .system import machine, place

SOURCE = Path(__file__).resolve().parents[1]
URL = f"http://127.0.0.1:{place.PORT}"
OLLAMA = os.environ.get("JINN_OLLAMA", "http://127.0.0.1:11434")
ICON = Path(__file__).with_name("jinn.svg")


def _get(address: str, seconds: float) -> bytes:
    try:
        with urllib.request.urlopen(address, timeout=seconds) as reply:
            return reply.read()
    except OSError:
        return b""


def healthy() -> bool:
    try:
        return "model_ready" in json.loads(_get(f"{URL}/api/health", 4) or b"{}")
    except ValueError:
        return False


def _environment() -> dict[str, str]:
    return os.environ | {"PYTHONPATH": str(SOURCE), "PYTHONUTF8": "1", "JINN_PORT": place.PORT}


def _window_python() -> str | None:
    """The Python that has Qt: Jinn's own, or on Linux the system's."""
    for python in dict.fromkeys((str(place.python_of("window")), sys.executable, "/usr/bin/python3")):
        if Path(python).exists() and not subprocess.run([python, "-c", "import PySide6.QtWebEngineWidgets"], capture_output=True, **machine.NO_WINDOW).returncode:
            return python
    return None


class Server:
    """When memory runs out, the system may end the server to save the rest. It then comes back by itself,
    but a server that cannot even start is not tried for ever."""

    def __init__(self) -> None:
        self.child: subprocess.Popen | None = None
        self.ended = self.failed = False
        threading.Thread(target=self._keep, daemon=True).start()

    def _command(self) -> list[str]:
        command = [sys.executable, "-m", "jinn.server"]
        if place.WINDOWS:
            return command
        # Its ears and voices must not be moved to the disk when memory is full: then every word he says has to wait for them.
        keep = ["systemd-run", "--user", "--scope", "-q", "-p", "MemorySwapMax=0", "-p", "CPUWeight=400"]
        try:
            return [*keep, "--", *command] if not subprocess.run([*keep, "true"], capture_output=True).returncode else command
        except OSError:
            return command

    def _keep(self) -> None:
        command = self._command()
        log = None
        if sys.stderr is None or place.WINDOWS and not sys.stderr.isatty():  # started from a menu: what goes wrong is written down
            place.DATA.mkdir(parents=True, exist_ok=True)
            log = open(place.DATA / "server.log", "w", encoding="utf-8", errors="replace")  # noqa: SIM115
        while not self.ended:
            started = time.monotonic()
            self.child = subprocess.Popen(command, env=_environment(), stdin=subprocess.DEVNULL, stdout=log, stderr=log, **machine.NO_WINDOW)
            self.child.wait()
            if self.ended:
                return
            if time.monotonic() - started < 20:
                # A repair that Jinn made on itself in the last ten minutes, and now it does not start: the old code comes back.
                from .repair import take_back

                if take_back(time.time() - 600):
                    continue
                self.failed = True
                return
            time.sleep(2)

    def end(self) -> None:
        self.ended = True
        if self.child and self.child.poll() is None:
            self.child.terminate()
            try:
                self.child.wait(8)
            except subprocess.TimeoutExpired:
                self.child.kill()


def _ollama() -> subprocess.Popen | None:
    program = place.program("ollama")
    if _get(f"{OLLAMA}/api/tags", 3) or not program:
        return None
    child = subprocess.Popen([program, "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **machine.NO_WINDOW)
    for _ in range(20):
        if _get(f"{OLLAMA}/api/tags", 1):
            break
        time.sleep(0.5)
    return child


# Plasma keeps a drawing in its memory under the name of the icon: a new drawing under the old name was not seen in the taskbar
# until the next login (30 Dec 2026). So a new drawing gets a new name.
ICON_NAME = "jinn-orb"


def _entry(share: Path) -> bool:
    """The desktop entry says the new name. True when it was changed."""
    file = share / "applications/jinn.desktop"
    old = file.read_text("utf-8")
    new = re.sub(r"(?m)^Icon=.*$", f"Icon={ICON_NAME}", old)
    if new != old:
        file.write_text(new, "utf-8")
    return new != old


def _lay_icons(share: Path) -> bool:
    """The icon in the desktop's own folder, with a simpler drawing of its own for the smallest sizes. True when something was new."""
    base, new = share / "icons/hicolor", False
    for source, place_ in [(source, f"{where}/apps/{name}{source.suffix}") for name in (ICON_NAME, "jinn") for source, where in ((ICON, "scalable"), *((ICON.parent / f"icon/jinn-{n}.png", f"{n}x{n}") for n in (16, 22, 24)))]:
        target = base / place_
        if source.is_file() and (not target.is_file() or target.read_bytes() != source.read_bytes()):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
            new = True
    return new


def install() -> int:
    if place.WINDOWS:
        python = Path(sys.executable).with_name("pythonw.exe")
        script = (
            "$s=(New-Object -ComObject WScript.Shell);foreach($d in @([Environment]::GetFolderPath('Programs'),[Environment]::GetFolderPath('Desktop'))){"
            "$l=$s.CreateShortcut((Join-Path $d 'Jinn.lnk'));$l.TargetPath=$env:JINN_PY;$l.Arguments='-m jinn';$l.WorkingDirectory=$env:JINN_SRC;"
            "if(Test-Path $env:JINN_ICON){$l.IconLocation=$env:JINN_ICON};$l.Description='Personal assistant';$l.Save()}"
        )
        done = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            env=os.environ | {"JINN_PY": str(python), "JINN_SRC": str(SOURCE), "JINN_ICON": str(ICON.with_name("jinn-3.ico"))},
        )
        print("Jinn is in the Start menu and on the desktop." if not done.returncode else "The shortcut could not be made.")
        return done.returncode
    share = Path.home() / ".local/share"
    apps = share / "applications"
    apps.mkdir(parents=True, exist_ok=True)
    _lay_icons(share)
    (apps / "jinn.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=Jinn\nComment=Personal AI assistant\n"
        f'Exec="{SOURCE.parent / "scripts/jinn.sh"}"\nIcon={ICON_NAME}\nCategories=Utility;\nStartupWMClass=jinn\n',
        "utf-8",
    )
    if refresh := place.program("kbuildsycoca6", "update-desktop-database"):  # else KDE goes on starting what the entry said before (28 Dec 2026)
        subprocess.run([refresh] if refresh.endswith("6") else [refresh, str(apps)], capture_output=True)
    print("Jinn is in the application menu.")
    return 0


def _learn_on() -> None:
    """After the window is shut: a small process of its own reads and practises on, until Jinn is opened again or the computer goes off."""
    from .settings import SETTINGS

    if not SETTINGS["learn_closed"] or os.environ.get("JINN_STUDY", "on") == "off" or os.environ.get("JINN_NO_BROWSER"):
        return
    try:
        log = open(place.DATA / "learning.log", "w", encoding="utf-8", errors="replace")  # noqa: SIM115
        more = machine.NO_WINDOW if place.WINDOWS else {"start_new_session": True}
        subprocess.Popen([sys.executable, "-m", "jinn.study", "--closed"], env=_environment(), stdin=subprocess.DEVNULL, stdout=log, stderr=log, **more)
    except OSError:
        pass


def main() -> int:
    if "--install" in sys.argv:
        return install()
    share = Path.home() / ".local/share"
    if not place.WINDOWS and (share / "applications/jinn.desktop").is_file():
        try:
            if _lay_icons(share) | _entry(share) and (refresh := place.program("kbuildsycoca6")):  # a new version brought a new icon
                os.utime(share / "icons/hicolor")
                subprocess.run([refresh], capture_output=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            pass
    window = None if "--browser" in sys.argv or os.environ.get("JINN_NO_BROWSER") else _window_python()

    def show() -> None:
        if window:
            log = None
            if place.WINDOWS:  # a window without a console: what goes wrong is written down
                place.DATA.mkdir(parents=True, exist_ok=True)
                log = open(place.DATA / "window.log", "w", encoding="utf-8", errors="replace")  # noqa: SIM115
            while subprocess.run([window, "-m", "jinn.desktop", f"{URL}/"], env=_environment(), stdout=log, stderr=log, **machine.NO_WINDOW).returncode == 7:
                pass  # it wants to be opened again, drawn in another way
        elif not os.environ.get("JINN_NO_BROWSER"):
            webbrowser.open(URL)

    if healthy():
        print(f"Jinn is already running: {URL}")
        show()
        return 0
    ollama, server = _ollama(), Server()
    try:
        for _ in range(240):
            if healthy():
                break
            if server.failed:
                print(f"Jinn did not start. Is port {place.PORT} in use?", file=sys.stderr)
                return 1
            time.sleep(0.25)
        else:
            print("Jinn did not become ready.", file=sys.stderr)
            return 1
        print(f"Jinn is ready: {URL}", flush=True)
        show()
        while not window and not server.failed:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        server.end()
        if ollama:
            ollama.terminate()
        _learn_on()
    return 0


if __name__ == "__main__":
    sys.exit(main())
