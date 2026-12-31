"""Jinn's window. Run with the system Python, which has Qt (pyside6).

It has two shapes: the room with the Orb, an ordinary window, and the small bar, which has no
frame, lies over every other program and lets clicks beside it through. The bar's place and
manner (top centre, grows downwards, one object) follow OpenSky's design, MIT licence, see
LICENSES/opensky.txt. On Wayland a program may not place or raise its own window, so KWin is
asked to do it with a few lines of script. On Windows Qt does it alone.

The window only shows Jinn's local page. It may use the microphone there and nowhere else,
and links to other sites open in the normal browser.
"""

from __future__ import annotations

import json
import os
import sys
import time
import tempfile
from pathlib import Path

from PySide6.QtCore import QBuffer, QEvent, QRect, QRectF, QSettings, QSize, QTimer, QUrl, Qt
from PySide6.QtGui import QColor, QCursor, QDesktopServices, QFont, QIcon, QKeySequence, QPainter, QPainterPath, QPen, QRegion, QShortcut
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEnginePermission, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMenu, QWidget

HOME = QUrl(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8786/")
ICON = Path(__file__).with_name("jinn.svg")
TITLE = "Jinn · Beta 21"
WINDOWS = sys.platform == "win32"
BAR = (420, 640)  # the small window; only the bar in it can be seen and touched
DOOR = f"jinn-window-{HOME.port()}"  # where a second start, or Jinn's server, finds this window


def is_jinn(url: QUrl) -> bool:
    return (url.scheme(), url.host(), url.port()) == (HOME.scheme(), HOME.host(), HOME.port())


def kwin(script: str) -> None:
    """Let KWin run a few lines. Other desktops (Windows, GNOME) let a program place its own window."""
    if WINDOWS or "KDE" not in os.environ.get("XDG_CURRENT_DESKTOP", "KDE"):
        return
    from PySide6.QtDBus import QDBusConnection, QDBusInterface

    bus = QDBusConnection.sessionBus()
    handle, name = tempfile.mkstemp(suffix=".js", prefix="jinn-window-", dir=os.environ.get("XDG_RUNTIME_DIR"))
    os.write(handle, script.encode())
    os.close(handle)
    scripting = QDBusInterface("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", bus)
    key = Path(name).stem
    number = scripting.call("loadScript", name, key).arguments()
    if number and isinstance(number[0], int) and number[0] >= 0:
        QDBusInterface("org.kde.KWin", f"/Scripting/Script{number[0]}", "org.kde.kwin.Script", bus).call("run")
    scripting.call("unloadScript", key)
    Path(name).unlink(missing_ok=True)


_OURS = f"const mine = workspace.windowList().filter(w => w.pid === {os.getpid()});\n"
_AS_BAR = _OURS + """for (const w of mine) if (w.caption.startsWith('Jinn bar')) {
  const area = workspace.clientArea(KWin.PlacementArea, w);
  w.keepAbove = true; w.onAllDesktops = true; w.skipTaskbar = true; w.skipSwitcher = true;
  if (PLACE) { const [h, v] = SPOT; w.frameGeometry = { x: Math.round(h === "left" ? area.x + 8 : h === "right" ? area.x + area.width - w.width - 8 : area.x + (area.width - w.width) / 2), y: Math.round(v === "bottom" ? area.y + area.height - w.height - 8 : v === "middle" ? area.y + area.height * 0.36 : area.y + 8), width: w.width, height: w.height }; }
  if (ACTIVE) workspace.activeWindow = w;
}"""
# Not in a picture of the screen: newer KWin can leave a window out of it, an older one makes it clear for that moment.
_VEIL = _OURS + "for (const w of mine) if (w.caption.startsWith('Jinn bar')) { if ('excludeFromCapture' in w) w.excludeFromCapture = ON; else w.opacity = ON ? 0 : 1; }"
_BAR_STAYS = _AS_BAR.replace("PLACE", "false").replace("SPOT", '["middle", "top"]').replace("ACTIVE", "true")
_IN_FRONT = _OURS + "for (const w of mine) if (w.caption.startsWith('Jinn') && !w.caption.startsWith('Jinn mark')) { w.minimized = false; workspace.activeWindow = w; }"
# A question for his permission lies over everything, wherever he is; afterwards the window goes back to where it was.
_ASKS = _OURS + "for (const w of mine) if (w.caption.startsWith('Jinn') && !w.caption.startsWith('Jinn mark')) { w.minimized = false; w.keepAbove = true; if (w.desktops.length && !w.desktops.includes(workspace.currentDesktop)) w.desktops = [workspace.currentDesktop]; workspace.activeWindow = w; }"
_ASKED = _OURS + """for (const w of mine) if (w.caption.startsWith('Jinn') && !w.caption.startsWith('Jinn mark')) { if (!w.caption.startsWith('Jinn bar')) w.keepAbove = false; if (DOWN) w.minimized = true; }
if (BEHIND) { const other = workspace.stackingOrder.filter(w => w.normalWindow && !w.minimized && !w.skipTaskbar && !mine.includes(w)).pop(); if (other) workspace.activeWindow = other; }"""
_AS_MARK = _OURS + "for (const w of mine) if (w.caption.startsWith('Jinn mark')) { w.keepAbove = true; w.skipTaskbar = true; w.skipSwitcher = true; w.frameGeometry = workspace.clientArea(KWin.ScreenArea, w); }"


_AS_CARD = _OURS + "for (const w of mine) if (w.caption.startsWith('Card of Jinn')) { const area = workspace.clientArea(KWin.PlacementArea, w); w.keepAbove = true; w.onAllDesktops = true; w.skipTaskbar = true; w.skipSwitcher = true; w.frameGeometry = { x: area.x + area.width - w.width - 16, y: area.y + area.height - w.height - 16, width: w.width, height: w.height };"
_AS_CARD += """ if (workspace.activeWindow === w && FRESH) { // Wayland knows no window without a keyboard: his own program gets it back at once (seen on his KDE, 31 Dec 2026)
  const other = workspace.stackingOrder.filter(o => o.normalWindow && !o.minimized && !o.skipTaskbar && !mine.includes(o)).pop(); if (other) workspace.activeWindow = other; } }"""
_MENU = "QMenu{background:#0a1c38;color:#f4f7ff;border:1px solid #2a4a72;padding:5px} QMenu::item{padding:7px 26px} QMenu::item:selected{background:#17396a}"


# How the picture reaches the screen on Windows. The usual way is Direct3D; some graphics drivers flicker with it, and then
# another way helps. He chooses it in Settings, This computer; it is read before anything is drawn.
AGAIN = 7  # the window ends with this number when it wants to be opened once more
DRAWING = {
    "opengl": {"QSG_RHI_BACKEND": "opengl"},
    "soft": {"QT_QUICK_BACKEND": "software", "QTWEBENGINE_CHROMIUM_FLAGS": "--disable-gpu"},
}


# Windows lays pictures of a program on a plane of their own when it thinks that is cheaper, and takes them away again. On
# laptops with two graphics chips every such change is a flash. It also stops drawing a window that it believes to be covered
# and starts anew when it is not. Both are turned off, so that each picture goes the same way as the one before.
STEADY = "--disable-features=DirectCompositionVideoOverlays,CalculateNativeWinOcclusion --disable-direct-composition-video-overlays --disable-backgrounding-occluded-windows --disable-renderer-backgrounding --disable-background-timer-throttling"


def way_of_drawing() -> str:
    from jinn.settings import SETTINGS

    if WINDOWS:
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = f"{os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS', '')} {STEADY}".strip()

    way = SETTINGS["drawing"] if WINDOWS else ""
    for name, value in DRAWING.get(way, {}).items():
        os.environ[name] = f"{os.environ.get(name, '')} {value}".strip() if name.endswith("FLAGS") else os.environ.get(name, value)
    return way


class Page(QWebEnginePage):
    def __init__(self, profile: QWebEngineProfile, view: "Window"):
        super().__init__(profile, view)
        self.view = view
        self.permissionRequested.connect(self._permit)

    def acceptNavigationRequest(self, url: QUrl, kind: QWebEnginePage.NavigationType, main: bool) -> bool:
        if is_jinn(url) or url.scheme() in ("blob", "data", "about"):
            return True
        if main and url.scheme() in ("http", "https"):
            QDesktopServices.openUrl(url)
        return False

    def createWindow(self, kind: QWebEnginePage.WebWindowType) -> QWebEnginePage:
        """A link for a new window: only its address matters, it opens in his browser."""
        away = QWebEnginePage(self.profile(), self)
        away.urlChanged.connect(lambda url: (QDesktopServices.openUrl(url) if url.scheme() in ("http", "https") else None, away.deleteLater()))
        return away

    def javaScriptConsoleMessage(self, level, text: str, line: int, source: str) -> None:
        if text.startswith("jinn:window ") and is_jinn(QUrl(source)):
            self.view.obey(json.loads(text.removeprefix("jinn:window ")))
        elif level != QWebEnginePage.JavaScriptConsoleMessageLevel.InfoMessageLevel or os.environ.get("JINN_WINDOW_CHECK"):
            print(f"page {line}: {text}", file=sys.stderr, flush=True)

    def _permit(self, permission: QWebEnginePermission) -> None:
        wanted = permission.permissionType() in (QWebEnginePermission.PermissionType.MediaAudioCapture, QWebEnginePermission.PermissionType.ClipboardReadWrite)
        good = wanted and is_jinn(permission.origin())
        permission.grant() if good else permission.deny()
        print(f"{permission.permissionType().name}: {'granted' if good else 'refused'}", file=sys.stderr, flush=True)


class Window(QWebEngineView):
    def __init__(self) -> None:
        super().__init__()
        self.was: str | None = None  # where it lay before it had to ask him something
        self.settings_ = QSettings("Jinn", "Jinn")
        self.shape = ""
        self.web = None
        self.placed = False  # did he drag the bar somewhere himself?
        self.spot = str(self.settings_.value("spot") or "top")  # where the bar stands: “bottom right”
        self.away = ""  # and where it went for a moment
        self.back = QTimer(self, singleShot=True)
        self.back.timeout.connect(lambda: self.park(self.spot))
        self.veiled = QTimer(self, singleShot=True, interval=2500)  # whatever happens, it is seen again
        self.veiled.timeout.connect(lambda: self.veil(False))
        self.card: Card | None = None  # the lantern over his other programs
        self.region: tuple[int, ...] = ()
        self.shrink = QTimer(self, singleShot=True, interval=350)
        self.shrink.timeout.connect(lambda: self.shape == "small" and self._cut(self.region))
        self.clear(not WINDOWS)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def clear(self, on: bool) -> None:
        """Whether one can look through the window. Only the small bar needs it. On Windows a large window that is
        mixed with what lies behind it is drawn on another path of the graphics, and that one flickered (29 Dec 2026)."""
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, on)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, on)
        self.setAutoFillBackground(False)
        self.setStyleSheet("background: transparent; border: none;" if on else "background: #070d1c; border: none;")

    def lay(self, region: tuple[int, ...]) -> None:
        """Clicks beside the bar go to what lies under it. Each new outline makes Windows draw the window and what is
        under it once more, so there it grows at once, shrinks once at the end, and stays when nothing has changed."""
        if region == self.region:
            return
        old, self.region = self.region, region
        if not WINDOWS or not old:
            return self._cut(region)
        left, top = min(old[0], region[0]), min(old[1], region[1])
        both = (left, top, max(old[0] + old[2], region[0] + region[2]) - left, max(old[1] + old[3], region[1] + region[3]) - top)
        if both != old:
            self._cut(both)
        if both != region:
            self.shrink.start()

    def _cut(self, region: tuple[int, ...]) -> None:
        if not WINDOWS:
            return self.setMask(QRegion(*region))
        path = QPainterPath()  # the window is solid there, so its corners are cut round
        path.addRoundedRect(QRectF(*region), 22, 22)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    # ── Where the small one stands ────────────────────────────────────────

    @staticmethod
    def _sides(spot: str) -> tuple[str, str]:
        across = "left" if "left" in spot else "right" if "right" in spot else "middle"
        return across, "bottom" if "bottom" in spot else "top" if "top" in spot else "middle"

    def _corner(self, spot: str) -> tuple[int, int]:
        """The upper left point of the window for a place, in the desktop's own points."""
        area, (h, v) = self.screen().availableGeometry(), self._sides(spot)
        x = area.x() + 8 if h == "left" else area.right() - BAR[0] - 7 if h == "right" else area.x() + (area.width() - BAR[0]) // 2
        return x, area.bottom() - BAR[1] - 7 if v == "bottom" else area.y() + round(area.height() * 0.36) if v == "middle" else area.y() + 8

    def _place(self, spot: str, active: bool = False) -> None:
        if WINDOWS or "KDE" not in os.environ.get("XDG_CURRENT_DESKTOP", "KDE"):
            self.move(*self._corner(spot))
        else:
            h, v = self._sides(spot)
            kwin(_AS_BAR.replace("PLACE", "true").replace("SPOT", json.dumps([h, v])).replace("ACTIVE", "true" if active else "false"))
        self.page().runJavaScript(f"window.jinn.anchor?.({json.dumps(self._sides(spot))})")

    def park(self, spot: str) -> None:
        """To an edge or a corner, for good."""
        if self.shape != "small":
            return
        self.back.stop()
        self.spot, self.away, self.placed = spot, "", False
        self.settings_.setValue("spot", spot)
        self._place(spot)

    def step_aside(self, box: list[float] | None, seconds: float = 6) -> None:
        """Away from a place that is needed now. It comes back by itself. box: in the screen's own pixels; None: he only wants it gone from here."""
        if self.shape != "small" or not self.region:
            return
        h, v = self._sides(self.away or self.spot)
        other = f"{'bottom' if v != 'bottom' else 'top'} {'' if h == 'middle' else h}".strip()
        if box is None:
            return self.park(other)
        k, (x, y) = self.devicePixelRatioF(), (self.x(), self.y()) if self.placed and WINDOWS else self._corner(self.away or self.spot)
        mine = QRectF(x + self.region[0], y + self.region[1], self.region[2], self.region[3]).adjusted(-10, -10, 10, 10)
        if self.placed or mine.intersects(QRectF(box[0] / k, box[1] / k, max(1.0, box[2] / k), max(1.0, box[3] / k))):
            self.away = other
            self._place(other)
        if self.away:
            self.back.start(round(seconds * 1000))

    def veil(self, on: bool) -> None:
        """Out of the picture while the screen is photographed, without a flicker where the system can do that."""
        self.veiled.stop()
        if WINDOWS:
            import ctypes

            if not ctypes.windll.user32.SetWindowDisplayAffinity(int(self.winId()), 0x11 if on else 0):  # Windows 10 of 2020 and later
                self.setWindowOpacity(0.0 if on else 1.0)
        else:
            kwin(_VEIL.replace("ON", "true" if on else "false"))
        if on:
            self.veiled.start()

    def paste(self) -> None:
        """What lies in the clipboard goes into the field he is in. Done by the window itself, so that it also
        works with a Bangla keyboard, where Ctrl+V is no V, and by mouse alone (28 Dec 2026: he could not paste his key)."""
        board = QApplication.clipboard()
        if board.mimeData().hasImage() and not (board.image().isNull() or board.text().strip()):  # a screenshot
            image, kept = board.image(), QBuffer()
            kept.open(QBuffer.OpenModeFlag.WriteOnly)
            if image.width() > 2600:
                image = image.scaledToWidth(2600, Qt.TransformationMode.SmoothTransformation)
            image.save(kept, "PNG")
            self.page().runJavaScript(f"window.jinn.pasteImage('data:image/png;base64,{bytes(kept.data().toBase64()).decode()}')")
            return
        if text := board.text():
            self.setFocus()
            self.page().runJavaScript(f"window.jinn.paste({json.dumps(text[:200_000])})")

    def obey(self, wish: dict) -> None:
        what = wish.get("what")
        if what == "shape":
            QTimer.singleShot(0, lambda: self.take(wish["shape"]))
        elif what == "region" and self.shape == "small":
            self.lay(tuple(int(v) for v in wish["region"]))
        elif what == "down":  # into the taskbar
            self.showMinimized()
            kwin(_OURS + "for (const w of mine) if (w.caption.startsWith('Jinn') && !w.caption.startsWith('Jinn mark')) w.minimized = true;")
        elif what == "up":
            if self.isMinimized() or not self.isVisible():
                self.called()
        elif what == "front":  # an alarm rings: in front of whatever he does, and never hidden by it
            if self.isMinimized() or not self.isVisible() or not self.isActiveWindow():
                self.called()
        elif what == "there":  # small, and something is due: the bar is seen, and his keyboard stays where it is
            if self.isMinimized() or not self.isVisible():
                self.showNormal()
                self._place(self.away or self.spot)
        elif what == "card":  # a lantern over his other programs, while Jinn itself is behind them
            self.lantern(bool(wish.get("on")))
        elif what == "asks":
            self.asks()
        elif what == "asked":
            self.asked()
        elif what == "paste":
            self.paste()
        elif what == "again":  # another way of drawing: start.py opens the window once more
            QTimer.singleShot(900, lambda: QApplication.exit(AGAIN))
        elif what in ("copy", "cut"):
            self.page().triggerAction(QWebEnginePage.WebAction.Copy if what == "copy" else QWebEnginePage.WebAction.Cut)
        elif what == "words":  # the right mouse button on text that he can only read
            menu = QMenu(self)
            menu.addAction("Copy", lambda: self.page().triggerAction(QWebEnginePage.WebAction.Copy))
            menu.setStyleSheet(_MENU)
            menu.popup(QCursor.pos())
        elif what == "edit":  # the right mouse button on a field
            menu = QMenu(self)
            for name, action in (("Cut", QWebEnginePage.WebAction.Cut), ("Copy", QWebEnginePage.WebAction.Copy)):
                menu.addAction(name, lambda a=action: self.page().triggerAction(a))
            menu.addAction("Paste", self.paste)
            menu.addAction("Select all", lambda: self.page().triggerAction(QWebEnginePage.WebAction.SelectAll))
            menu.setStyleSheet(_MENU)
            menu.popup(QCursor.pos())
        elif what == "web" and self.shape == "full":
            self.room().obey(wish)
        elif what == "drag" and self.shape == "small" and self.windowHandle():
            self.placed = True
            self.windowHandle().startSystemMove()
        elif what == "park" and self.shape == "small":
            to = str(wish.get("to", ""))
            if to in ("dot", "bar"):
                self.page().runJavaScript(f"window.jinn.dot?.({'true' if to == 'dot' else 'false'})")
            else:
                self.step_aside(None) if to == "aside" else self.park(to)
        elif what == "clear":
            self.step_aside([float(v) for v in wish["box"]])
        elif what == "veil" and self.shape == "small":
            self.veil(bool(wish.get("on")))
        elif what == "fade" and self.shape == "small" and WINDOWS:  # on Linux the page itself becomes clear
            self.setWindowOpacity(max(0.25, min(1.0, float(wish.get("to", 1)))))

    def lantern(self, on: bool) -> None:
        if on:
            self.card = self.card or Card(self)
            self.card.come()
        elif self.card is not None:
            self.card.go()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() in (QEvent.Type.ActivationChange, QEvent.Type.WindowStateChange) and self.page():
            behind = self.isMinimized() or not self.isActiveWindow()  # his web pages lie inside this window and count as it. (Asked for by itself the room of the web had no such answer, and every change of shape broke off half way: the bar was lost, 31 Dec 2026)
            self.page().runJavaScript(f"window.jinn?.behind?.({'true' if behind else 'false'})")

    def room(self):
        """The web inside this window. Made when it is needed the first time."""
        if self.web is None:
            from jinn.web_room import Room

            self.web = Room(self, lambda told: self.page().runJavaScript(f"window.jinn.web?.told({json.dumps(told)})"))
        return self.web

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.web:
            self.web.lay()

    def take(self, shape: str) -> None:
        if shape == self.shape:
            return
        if shape == "small" and self.web:
            self.web.obey({"do": "quiet"})
        if self.shape == "full":
            self.settings_.setValue("window", self.saveGeometry())
        self.shape = shape
        self.hide()
        self.region = ()
        if shape == "small":
            self.setZoomFactor(1.0)
            self.page().setBackgroundColor(QColor("#070d1c") if WINDOWS else Qt.GlobalColor.transparent)
            self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | (Qt.WindowType.Tool if WINDOWS else Qt.WindowType.Window))
            self.setWindowTitle("Jinn bar")
            self.setWindowState(Qt.WindowState.WindowNoState)
            self.setFixedSize(*BAR)
            if WINDOWS and not self.placed:
                self.move(*self._corner(self.spot))
            self.show()
            for wait in (120, 500, 1500):  # KWin knows the window a moment after it is shown
                QTimer.singleShot(wait, lambda: self.shape == "small" and (kwin(_BAR_STAYS) if self.placed else self._place(self.spot, True)))
        else:
            self.clearMask()
            self.back.stop()
            self.setWindowOpacity(1.0)
            self.setZoomFactor(1.12 if self.screen().size().width() / max(1.0, self.logicalDpiX() / 96) >= 1800 else 1.0)  # letters are small on a wide screen
            self.page().setBackgroundColor(QColor("#070d1c"))
            self.setMinimumSize(480, 420)
            self.setMaximumSize(16777215, 16777215)
            self.setWindowFlags(Qt.WindowType.Window)
            self.setWindowTitle(TITLE)
            if not self.restoreGeometry(self.settings_.value("window") or b""):
                self.resize(1500, 900)
                self.setWindowState(Qt.WindowState.WindowMaximized)
            self.show()
            QTimer.singleShot(150, lambda: kwin(_IN_FRONT))
        self.setFocus()

    def asks(self) -> None:
        """It needs his yes. On 30 Dec 2026 such a question lay hidden behind his browser, and he could not know of it."""
        if self.was is None:
            self.was = "down" if self.isMinimized() or not self.isVisible() else "" if self.isActiveWindow() else "behind"
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        kwin(_ASKS)
        if WINDOWS:  # Windows lets no program take the keyboard by itself, but it lets it lie on top
            import ctypes

            ctypes.windll.user32.SetWindowPos(int(self.winId()), -1, 0, 0, 0, 0, 0x43)

    def asked(self) -> None:
        """He has answered: back to where it was, and what he had in front is in front again."""
        was, self.was = self.was, None
        if was is None:
            return
        if WINDOWS and self.shape == "full":
            import ctypes

            ctypes.windll.user32.SetWindowPos(int(self.winId()), -2, 0, 0, 0, 0, 0x13)
            if was == "behind":
                self.lower()
        kwin(_ASKED.replace("DOWN", "true" if was == "down" else "false").replace("BEHIND", "true" if was else "false"))
        if was == "down" and (WINDOWS or not self.isMinimized()):
            self.showMinimized()

    def called(self) -> None:
        """Started again, or his key was pressed: come forward; and go away when it was there already."""
        if self.shape == "small" and self.isVisible() and self.isActiveWindow():
            self.hide()
            return
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        kwin(_BAR_STAYS if self.shape == "small" else _IN_FRONT)
        self.page().runJavaScript("window.jinn.focus?.()")


class Card(QWebEngineView):
    """The lantern over his other programs, while Jinn itself is behind them or put away: a timer that runs, or what is due now. Until
    31 Dec 2026 the whole of Jinn came in front of his work for it. It lies at the lower right, takes no keyboard, and lets every click
    beside it through. Made when it is needed; its memory is given back a minute after it was needed last."""

    SIZE = (400, 460)

    def __init__(self, main: Window) -> None:
        super().__init__()
        self.main = main
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        if not WINDOWS:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setStyleSheet(f"background: {'#070d1c' if WINDOWS else 'transparent'}; border: none;")
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.setWindowTitle("Card of Jinn")
        self.setFixedSize(*self.SIZE)
        page = Page(main.page().profile(), self)
        page.setBackgroundColor(QColor("#070d1c") if WINDOWS else Qt.GlobalColor.transparent)
        self.setPage(page)
        self.setMask(QRegion(0, 0, 1, 1))  # nothing of it is seen before the page says how large it is
        self.load(HOME.resolved(QUrl("/ui/card.html")))
        self.leaving = QTimer(self, singleShot=True, interval=60_000)
        self.leaving.timeout.connect(self.end)

    def come(self) -> None:
        self.leaving.stop()
        area = self.screen().availableGeometry()
        self.move(area.right() - self.SIZE[0] - 15, area.bottom() - self.SIZE[1] - 15)
        self.show()
        self.page().runJavaScript("window.jinn?.agenda?.again()")
        for wait in (80, 400):
            QTimer.singleShot(wait, lambda: self.isVisible() and kwin(_AS_CARD.replace("FRESH", "true")))

    def go(self) -> None:
        self.hide()
        self.leaving.start()

    def end(self) -> None:
        self.main.card = None
        page = self.page()
        self.setPage(None)
        page.deleteLater()
        self.deleteLater()

    def obey(self, wish: dict) -> None:
        what = wish.get("what")
        if what == "region":
            x, y, w, h = (int(v) for v in wish["region"])
            if not WINDOWS:
                return self.setMask(QRegion(x, y, w, h))
            path = QPainterPath()
            path.addRoundedRect(QRectF(x, y, w, h), 22, 22)
            self.setMask(QRegion(path.toFillPolygon().toPolygon()))
        elif what == "told":  # he pressed something here: the large page hears of it at once, so the bell stops
            self.main.page().runJavaScript("window.jinn?.agenda?.again()")
        elif what == "come":
            self.main.called()


class Over(QWebEngineView):
    """Draws what Jinn does over the real screen, with the same pictures as in its room. It takes no
    clicks, is made when it is needed, and its memory is given back when nothing was drawn for a while."""

    KEEP = 90_000  # milliseconds

    def __init__(self, profile: QWebEngineProfile) -> None:
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.Tool)
        for sign in (Qt.WidgetAttribute.WA_TranslucentBackground, Qt.WidgetAttribute.WA_ShowWithoutActivating, Qt.WidgetAttribute.WA_NoSystemBackground, Qt.WidgetAttribute.WA_TransparentForMouseEvents):
            self.setAttribute(sign)
        self.setStyleSheet("background: transparent; border: none;")
        self.setWindowTitle("Jinn mark")
        self.ready, self.waiting = False, []
        page = QWebEnginePage(profile, self)
        page.setBackgroundColor(Qt.GlobalColor.transparent)
        page.loadFinished.connect(self._loaded)
        self.setPage(page)
        self.load(HOME.resolved(QUrl("/ui/over.html")))
        self.leaving = QTimer(self, singleShot=True)

    def _loaded(self, ok: bool) -> None:
        self.ready = ok
        while ok and self.waiting:
            self._play(self.waiting.pop(0))

    def show_act(self, wish: dict) -> None:
        screen = QApplication.primaryScreen()
        for mark in wish.get("marks") or []:
            mark["box"] = [v / screen.devicePixelRatio() for v in mark["box"]]
        if box := wish.get("box"):
            wish["box"] = [v / screen.devicePixelRatio() for v in box]  # the screen's own pixels
        elif window := wish.pop("window", None):
            wish["box"] = window  # KWin counts as Qt does
        else:
            return
        wish["text"] = str(wish.get("text", ""))[:80]
        fresh = not self.isVisible()
        self.setGeometry(screen.geometry())
        self.show()
        if fresh:
            QTimer.singleShot(60, lambda: kwin(_AS_MARK))
        self._play(wish) if self.ready else self.waiting.append(wish)
        self.leaving.start(int(min(20.0, max(1.0, float(wish.get("seconds", 1.5)))) * 1000) + 2200)

    def _play(self, wish: dict) -> None:
        self.page().runJavaScript(f"window.play({json.dumps(wish)})")


class Ring(QWidget):
    """The mark over the real screen on Windows: only as large as what it marks and drawn by the processor. A clear page over
    the whole screen made Windows change the way of drawing for everything under it, and that flashed."""

    EDGE = 26

    def __init__(self) -> None:
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.Tool)
        for sign in (Qt.WidgetAttribute.WA_TranslucentBackground, Qt.WidgetAttribute.WA_ShowWithoutActivating, Qt.WidgetAttribute.WA_TransparentForMouseEvents):
            self.setAttribute(sign)
        self.setWindowTitle("Jinn mark")
        self.words, self.began, self.long = "", 0.0, 1.0
        self.beat = QTimer(self, interval=33)
        self.beat.timeout.connect(self._step)

    def show_act(self, wish: dict) -> None:
        screen = QApplication.primaryScreen()
        box = [v / screen.devicePixelRatio() for v in wish["box"]] if wish.get("box") else wish.get("window")
        if not box:
            return
        whole = screen.geometry().adjusted(2, 2, -2, -2)
        self.words = str(wish.get("text", ""))[:60]
        self.long = min(6.0, max(0.7, float(wish.get("seconds", 1.2))))
        self.setGeometry(QRect(round(box[0]) - self.EDGE, round(box[1]) - self.EDGE, round(box[2]) + 2 * self.EDGE, round(box[3]) + 2 * self.EDGE + (22 if self.words else 0)).intersected(whole))
        self.began = time.monotonic()
        self.show()
        self.beat.start()

    def _step(self) -> None:
        if time.monotonic() - self.began > self.long:
            self.beat.stop()
            self.hide()
        self.update()

    def paintEvent(self, event) -> None:
        past = (time.monotonic() - self.began) / self.long
        strong = max(0.0, min(1.0, past * 6, (1 - past) * 4))
        pen = QPainter(self)
        pen.setRenderHint(QPainter.RenderHint.Antialiasing)
        low = 22 if self.words else 0
        out = max(0.0, 1 - past * 5) * 12  # it comes from outside and settles on the thing
        frame = QRectF(self.rect()).adjusted(18 - out, 18 - out, -18 + out, -18 - low + out)
        for wide, seen in ((9, 40), (5, 80), (2, 255)):
            colour = QColor("#5fb7ff")
            colour.setAlpha(int(seen * strong))
            pen.setPen(QPen(colour, wide))
            pen.drawRoundedRect(frame, 12, 12)
        if self.words:
            pen.setFont(QFont("Segoe UI", 9))
            colour = QColor("#eaf4ff")
            colour.setAlpha(int(255 * strong))
            pen.setPen(colour)
            pen.drawText(self.rect().adjusted(18, 0, -4, -2), Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft, self.words)


class Marks(QWidget):
    """The numbered boxes on Windows: a window that consists only of the frames and the numbers (its mask), without anything clear in
    it, so that Windows keeps its way of drawing for everything below."""

    def __init__(self) -> None:
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setWindowTitle("Jinn mark")
        self.marks: list[tuple[QRect, QRect, str, bool]] = []
        self.leaving = QTimer(self, singleShot=True)
        self.leaving.timeout.connect(self.hide)

    def show_act(self, wish: dict) -> None:
        screen = QApplication.primaryScreen()
        ratio, whole = screen.devicePixelRatio(), screen.geometry().adjusted(1, 1, -1, -1)
        self.marks, region = [], QRegion()
        for one in wish["marks"]:
            x, y, w, h = (round(v / ratio) for v in one["box"])
            frame = QRect(x - 3, y - 3, w + 6, h + 6).translated(-whole.x(), -whole.y())
            tag = QRect(frame.x() - 2, frame.y() - 10 if frame.y() > 12 else frame.bottom() - 8, 10 + 8 * len(str(one["n"])), 17)
            self.marks.append((frame, tag, str(one["n"]), bool(one.get("risky"))))
            region += QRegion(frame) - QRegion(frame.adjusted(2, 2, -2, -2))
            region += QRegion(tag)
        self.setGeometry(whole)
        self.setMask(region)
        self.show()
        self.update()
        self.leaving.start(int(min(20.0, float(wish.get("seconds", 18))) * 1000))

    def paintEvent(self, event) -> None:
        pen = QPainter(self)
        pen.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        for frame, tag, number, risky in self.marks:
            colour = QColor("#ffbf5e" if risky else "#7cd8ff")
            pen.fillRect(frame, colour)
            pen.fillRect(tag, colour)
            pen.setPen(QColor("#04122a"))
            pen.drawText(tag, Qt.AlignmentFlag.AlignCenter, number)


class Acts:
    """Keeps the picture over the screen only as long as it is of use."""

    def __init__(self, profile: QWebEngineProfile) -> None:
        self.profile, self.over = profile, None
        self.rest = QTimer(singleShot=True)
        self.rest.timeout.connect(self.end)

    def show(self, wish: dict) -> None:
        if WINDOWS or os.environ.get("JINN_RING"):
            self.boxes = getattr(self, "boxes", None) or Marks()
            if wish.get("marks"):
                return self.boxes.show_act(wish)
            self.boxes.hide()  # something is done now: the numbers go
            self.ring = getattr(self, "ring", None) or Ring()
            return self.ring.show_act(wish)
        if self.over is None:
            self.over = Over(self.profile)
            self.over.leaving.timeout.connect(self.over.hide)
        self.over.show_act(wish)
        self.rest.start(Over.KEEP)

    def end(self) -> None:
        if self.over is not None:
            over, self.over = self.over, None
            page = over.page()
            over.setPage(None)
            page.deleteLater()
            over.deleteLater()


def main() -> int:
    # The desktop's own style (Darkly, Breeze and others) paints a solid background behind every
    # window, also behind one that asked to be clear: the bar then stood in a dark box.
    way = way_of_drawing()
    QApplication.setStyle("Fusion")
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Jinn")
    app.setDesktopFileName("jinn")
    face = QIcon(str(ICON))
    for n in (16, 22, 24):  # drawn by itself for the smallest sizes, so that it stays clear there
        face.addFile(str(ICON.parent / f"icon/jinn-{n}.png"), QSize(n, n))
    app.setWindowIcon(face)
    if WINDOWS:  # its own place in the taskbar, not Python's
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Jinn.Assistant")
    app.setQuitOnLastWindowClosed(False)  # the bar can be hidden

    knock = QLocalSocket()
    knock.connectToServer(DOOR)
    if knock.waitForConnected(300):  # Jinn is open already: that window comes instead of a second one
        knock.write(b'{"what": "come"}\n')
        knock.waitForBytesWritten(500)
        return 0

    view = Window()
    profile = QWebEngineProfile("jinn", view)  # keeps choices such as voice on or off
    acts = Acts(profile)
    page = Page(profile, view)
    page.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
    page.setBackgroundColor(QColor("#070d1c"))
    view.setPage(page)

    door = QLocalServer()
    door.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    QLocalServer.removeServer(DOOR)
    door.listen(DOOR)

    def answer() -> None:
        guest, gone, unseen = door.nextPendingConnection(), [], []

        def speak(told: dict) -> None:
            if not gone and guest.isOpen():
                guest.write(json.dumps(told).encode() + b"\0")
                guest.flush()

        def left() -> None:
            if view.web and view.web.talks is speak:
                view.web.talks = None
            if unseen:
                unseen.pop().end()
            gone.append(True)
            guest.deleteLater()

        guest.disconnected.connect(left)

        def read() -> None:
            if guest.property("web"):  # Jinn's brain works in the web room: its sentences end with a zero
                waiting = bytes(guest.property("rest") or b"") + bytes(guest.readAll())
                *whole, rest = waiting.split(b"\0")
                guest.setProperty("rest", rest)
                for one in whole:
                    try:
                        (unseen[0] if unseen else view.room()).command(json.loads(one))
                    except (ValueError, KeyError, TypeError) as exc:
                        print(f"web room: {exc}", file=sys.stderr, flush=True)
                return
            while guest.canReadLine():
                try:
                    wish = json.loads(bytes(guest.readLine()).decode())
                except ValueError:
                    continue
                if wish.get("what") == "web":
                    ready = view.shape == "full" or bool(wish.get("unseen"))
                    guest.write(b"yes\n" if ready else b"no\n")
                    guest.flush()
                    if ready:
                        guest.setProperty("web", True)
                        if wish.get("unseen"):  # it looks something up by itself: never in front of him
                            unseen.append(view.room().aside())
                            unseen[0].talks = speak
                        else:
                            view.room().talks = speak
                        return
                elif wish.get("what") == "come":
                    view.called()
                elif wish.get("what") in ("front", "park", "clear", "veil", "asks", "asked"):
                    view.obey(wish)
                elif wish.get("what") == "act":
                    acts.show(wish)

        guest.readyRead.connect(read)
        if not gone:
            read()

    door.newConnection.connect(answer)

    view.closeEvent = lambda event: (view.settings_.setValue("window", view.saveGeometry()) if view.shape == "full" else None, app.quit())
    QShortcut(QKeySequence("F11"), view, lambda: view.shape == "full" and (view.showNormal() if view.isFullScreen() else view.showFullScreen()))
    QShortcut(QKeySequence("Ctrl+R"), view, view.reload)
    QShortcut(QKeySequence("Ctrl+Q"), view, app.quit)

    def loaded(ok: bool) -> None:
        if not ok:  # the server is still starting
            QTimer.singleShot(700, lambda: view.load(address))
        elif not view.shape:  # the page says which shape it wants; without a word from it, the room
            view.take("full")

    page.loadFinished.connect(loaded)

    # When memory runs out, Linux ends the part that draws the page and leaves an empty window
    # (28 Dec 2026). It is drawn again, but not more than five times in ten minutes.
    ends: list[float] = []

    def drawn_again(status, code: int) -> None:
        now = time.monotonic()
        ends[:] = [t for t in ends if now - t < 600] + [now]
        print(f"Jinn's page ended ({status}, {code}).", file=sys.stderr, flush=True)
        if len(ends) <= 5:
            QTimer.singleShot(2000 * len(ends), view.reload)

    page.renderProcessTerminated.connect(drawn_again)

    address = QUrl(HOME)
    address.setQuery("window=1&still=1" if way == "soft" else "window=1")
    view.load(address)
    if check := os.environ.get("JINN_WINDOW_CHECK"):  # used by the tests: report and quit

        def report() -> None:
            view.grab().save(check)
            page.runJavaScript("[document.body.dataset.shape, document.body.dataset.orb, window.jinn.scene.fps, !!navigator.mediaDevices].join(' | ')", lambda text: (print(text, flush=True), app.quit()))

        QTimer.singleShot(int(os.environ.get("JINN_WINDOW_WAIT", "12000")), report)
    code = app.exec()
    door.close()
    acts.end()
    if view.card:
        view.card.end()
    if view.web:
        view.web.end()
    view.setPage(None)
    page.deleteLater()
    return code


if __name__ == "__main__":
    sys.exit(main())
