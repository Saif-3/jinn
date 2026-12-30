"""The windows on the desktop: which are open, and bringing one to the front. On Linux with KDE, and on Windows.

On Wayland a program may not raise its own window, so a file that Jinn opens stays
blinking in the taskbar. KWin itself may do it, so Jinn hands KWin a few lines of script
and gets the answer back over the session's own message bus. Nothing leaves the laptop:
window titles contain file and chat names, so they are private.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import tempfile
import uuid
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from .system import place
from .tools import ToolError

_KWIN = "org.kde.KWin"
_OURS = f"org.jinn.Windows{os.getpid()}"
_READ = """
const list = workspace.stackingOrder.filter(w => w.normalWindow && !w.skipTaskbar).map(w => ({
  id: String(w.internalId), title: w.caption, app: String(w.desktopFileName || w.resourceClass), small: w.minimized,
  front: w === workspace.activeWindow, pid: w.pid, bx: w.bufferGeometry ? w.bufferGeometry.x : 0, by: w.bufferGeometry ? w.bufferGeometry.y : 0, bw: w.bufferGeometry ? w.bufferGeometry.width : 0, x: w.frameGeometry.x, y: w.frameGeometry.y, w: w.frameGeometry.width, h: w.frameGeometry.height }));
"""
_FIND = "const w = workspace.windowList().find(w => String(w.internalId) === ID);\n"
_DO = {
    "front": _FIND + "if (w) { w.minimized = false; if (w.desktops.length && !w.desktops.includes(workspace.currentDesktop)) workspace.currentDesktop = w.desktops[0]; workspace.activeWindow = w; }",
    "minimise": _FIND + "if (w) w.minimized = true;",
    "maximise": _FIND + "if (w) { w.minimized = false; w.setMaximize(true, true); workspace.activeWindow = w; }",
    "close": _FIND + "if (w) w.closeWindow();",
    "left": _FIND + "if (w) { w.minimized = false; workspace.activeWindow = w; workspace.slotWindowQuickTileLeft(); }",
    "right": _FIND + "if (w) { w.minimized = false; workspace.activeWindow = w; workspace.slotWindowQuickTileRight(); }",
}


# Several at once, each exactly where it is to stand. A quick tile or a maximised state would hold on to the old place, so
# both are taken off first; the first of the list lies on top and has the keyboard afterwards.
_LAY = """
const all = workspace.windowList();
const some = WANT.map(p => [all.find(w => String(w.internalId) === p[0]), p]).filter(p => p[0]).reverse();
for (const [w, p] of some) {
  w.minimized = false;
  if (w.fullScreen) w.fullScreen = false;
  if (w.desktops.length && !w.desktops.includes(workspace.currentDesktop)) w.desktops = [workspace.currentDesktop];
  if (w.tile) w.tile = null;
  w.setMaximize(false, false);
  w.frameGeometry = { x: Math.round(p[1]), y: Math.round(p[2]), width: Math.round(p[1] + p[3]) - Math.round(p[1]), height: Math.round(p[2] + p[4]) - Math.round(p[2]) };
  if (workspace.raiseWindow) workspace.raiseWindow(w);
  workspace.activeWindow = w;
}
"""
_AREA = """
const front = workspace.activeWindow, at = front && front.normalWindow ? front.output : workspace.activeScreen;
const room = workspace.clientArea(KWin.MaximizeArea, at, workspace.currentDesktop), list = [room.x, room.y, room.width, room.height];
"""


@dataclass
class Window:
    id: str
    title: str
    app: str
    small: bool
    front: bool
    x: float
    y: float
    w: float
    h: float
    pid: int = 0
    bx: float = 0  # where the program itself begins to draw: with its shadow, without the title bar of the desktop
    by: float = 0
    bw: float = 0

    @property
    def program(self) -> str:
        """org.kde.kwrite and brave-browser as a person would say them."""
        return self.app.rsplit(".", 1)[-1].replace("-browser", "").replace("-", " ").capitalize()


class Desktop:
    def __init__(self) -> None:
        self._bus: Any = None
        self._answers: dict[str, asyncio.Future] = {}
        self._loop: asyncio.AbstractEventLoop | None = None
        self._lock = asyncio.Lock()

    async def _connect(self) -> None:
        if self._bus and self._bus.connected and self._loop is asyncio.get_running_loop():
            return
        self._loop = asyncio.get_running_loop()
        try:
            from dbus_fast import Message
            from dbus_fast.aio import MessageBus
        except ImportError:
            raise ToolError("Windows cannot be controlled: dbus-fast is not installed") from None

        def report(message: Message) -> Message | None:
            if message.interface != "org.jinn.Inbox":
                return None
            token, text = message.body
            if (waiting := self._answers.pop(token, None)) and not waiting.done():
                waiting.set_result(text)
            return Message.new_method_return(message)

        try:
            self._bus = await MessageBus().connect()
            self._bus.add_message_handler(report)
            await self._bus.request_name(_OURS)
        except Exception as exc:
            self._bus = None
            raise ToolError(f"The desktop cannot be reached: {type(exc).__name__}") from exc

    async def _call(self, path: str, interface: str, member: str, signature: str = "", body: list | None = None) -> list:
        from dbus_fast import Message, MessageType

        reply = await asyncio.wait_for(
            self._bus.call(Message(destination=_KWIN, path=path, interface=interface, member=member, signature=signature, body=body or [])), 5
        )
        if reply.message_type == MessageType.ERROR:
            raise ToolError("The desktop refused to do that")
        return reply.body

    async def _run(self, script: str) -> str:
        """Let KWin run a few lines and return what they report."""
        async with self._lock:
            await self._connect()
            token = uuid.uuid4().hex
            answer = self._answers[token] = asyncio.get_running_loop().create_future()
            handle, name = tempfile.mkstemp(suffix=".js", prefix="jinn-", dir=place.run_folder())
            os.write(handle, f"{script}\ncallDBus({json.dumps(_OURS)}, '/jinn', 'org.jinn.Inbox', 'Report', {json.dumps(token)}, typeof list === 'undefined' ? '' : JSON.stringify(list));".encode())
            os.close(handle)
            try:
                number = (await self._call("/Scripting", "org.kde.kwin.Scripting", "loadScript", "ss", [name, token]))[0]
                await self._call(f"/Scripting/Script{number}", "org.kde.kwin.Script", "run")
                return await asyncio.wait_for(answer, 4)
            except asyncio.TimeoutError:
                raise ToolError("The desktop did not answer") from None
            finally:
                self._answers.pop(token, None)
                Path(name).unlink(missing_ok=True)
                try:
                    await self._call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", [token])
                except (ToolError, asyncio.TimeoutError):
                    pass

    async def windows(self) -> list[Window]:
        return [Window(**w) for w in json.loads(await self._run(_READ))]

    async def bar(self) -> tuple[float, float] | None:
        """Where the small Jinn lies. It stands in no list of windows, because it has no place in the taskbar."""
        found = json.loads(await self._run("const list = workspace.stackingOrder.filter(w => w.caption.startsWith('Jinn bar')).map(w => [w.frameGeometry.x, w.frameGeometry.y]);"))
        return tuple(found[-1]) if found else None

    async def area(self) -> tuple[float, float, float, float]:
        """The free part of the screen he works on: without the taskbar and other panels."""
        x, y, w, h = json.loads(await self._run(_AREA))
        return x, y, max(1.0, w), max(1.0, h)

    async def lay(self, places: list[tuple[str, float, float, float, float]]) -> None:
        """Each window to its own place, all in one step. Where they really stand must be read afterwards."""
        await self._run(f"const WANT = {json.dumps([list(p) for p in places])};\n{_LAY}")

    async def pointer(self) -> tuple[float, float]:
        x, y = json.loads(await self._run("const list = [workspace.cursorPos.x, workspace.cursorPos.y];"))
        return x, y

    async def wide(self) -> float:
        """How wide the desktop is in its own points; a picture of it can have more pixels."""
        return float(json.loads(await self._run("const list = [workspace.virtualScreenSize.width];"))[0])

    async def do(self, action: str, window: Window) -> None:
        await self._run(f"const ID = {json.dumps(window.id)};\n{_DO[action]}")

    async def find(self, name: str) -> Window:
        """The window he means, also when the name was heard a little wrong."""
        wanted, windows = name.casefold().strip(), [w for w in await self.windows() if w.app != "jinn"]
        if wanted in ("", "this", "it", "the window") and windows:
            return next((w for w in windows if w.front), windows[-1])

        def fits(window: Window) -> float:
            best = 0.0
            for said in (window.title.casefold(), window.program.casefold(), window.app.casefold()):
                if wanted == said:
                    return 3
                if wanted in said or len(said) > 3 and said in wanted:
                    best = max(best, 2)
                squeezed = wanted.replace(" ", ""), said.replace(" ", "")
                if squeezed[0] in squeezed[1]:
                    best = max(best, 1.8)
                best = max(best, SequenceMatcher(None, *squeezed).ratio(), *(SequenceMatcher(None, wanted, word).ratio() for word in said.split()))
            return best + (0.05 if window.front else 0)

        scored = sorted(((fits(w), i, w) for i, w in enumerate(windows)), key=lambda x: x[:2])
        if not scored or scored[-1][0] < 0.62:
            raise ToolError(f"No open window is called {name}")
        return scored[-1][2]

    async def bring_new(self, before: list[Window], hint: str = "", seconds: float = 6) -> Window | None:
        """After something was opened: wait for its window and put it in front of him."""
        old, hint = {w.id for w in before}, hint.casefold()
        end = asyncio.get_running_loop().time() + seconds
        while asyncio.get_running_loop().time() < end:
            now = await self.windows()
            new = [w for w in now if w.id not in old]
            named = [w for w in now if hint and hint in w.title.casefold()]
            found = [w for w in named if w in new] or named or (new if not hint else [])
            if found or (new and asyncio.get_running_loop().time() > end - seconds / 2):
                window = (found or new)[-1]
                await self.do("front", window)
                return window
            await asyncio.sleep(0.25)
        return None

    async def changed(self, before: list[Window], which: re.Pattern | None = None, seconds: float = 8) -> Window | None:
        """A window that is new, or one that shows something else than before: a page opened in a browser is only a new tab."""
        old = {w.id: w.title for w in before}
        end = asyncio.get_running_loop().time() + seconds
        while asyncio.get_running_loop().time() < end:
            now = [w for w in await self.windows() if w.app != "jinn" and (which is None or which.search(f"{w.app} {w.program}"))]
            if found := [w for w in now if w.id not in old or w.title != old[w.id]]:
                window = next((w for w in found if w.front), found[-1])
                if not window.front:
                    await self.do("front", window)
                return window
            await asyncio.sleep(0.25)
        return None

    async def stands(self, window: Window) -> tuple[bool, str]:
        """Looked at once more, after everything has settled: is it there, large enough to be seen, and in front?"""
        over = ""
        for _ in range(8):
            now = await self.windows()
            mine = next((w for w in now if w.id == window.id), None)
            if mine and mine.front and not mine.small and mine.w > 60 and mine.h > 40:
                return True, f"Checked on the screen: its window “{mine.title[:80]}” stands in front of him, {mine.w:.0f} × {mine.h:.0f}."
            front = next((w for w in now if w.front), None)
            over = "It was open for a moment and is gone again." if mine is None else "Its window lies in the taskbar, not on the screen." if mine.small else f"Its window is open, but {front.program if front else 'something else'} lies in front of it."
            if mine and not mine.front:
                await self.do("front", mine)
            await asyncio.sleep(0.2)
        return False, over


class WindowsDesktop(Desktop):
    """The same on Windows 10 and 11, where the system itself answers these questions."""

    async def windows(self) -> list[Window]:
        from .system import win_desk

        return [Window(**w) for w in await asyncio.to_thread(win_desk.windows)]

    async def bar(self) -> tuple[float, float] | None:
        from .system import win_desk

        return await asyncio.to_thread(win_desk.place_of, "Jinn bar")

    async def area(self) -> tuple[float, float, float, float]:
        from .system import win_desk

        return await asyncio.to_thread(win_desk.area)

    async def lay(self, places: list[tuple[str, float, float, float, float]]) -> None:
        from .system import win_desk

        await asyncio.to_thread(win_desk.lay, places)

    async def pointer(self) -> tuple[float, float]:
        from .system import win_desk

        return win_desk.pointer()

    async def do(self, action: str, window: Window) -> None:
        from .system import win_desk

        await asyncio.to_thread(win_desk.do, action, window.id)


DESKTOP = WindowsDesktop() if place.WINDOWS else Desktop()
