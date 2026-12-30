"""The web inside Jinn's own window: real browser pages that lie in the frame which the page draws.

They are made with the same engine as Jinn's window (Chromium in Qt), so films play smoothly and his
hands, mouse and keyboard work in them as anywhere else. They have a profile of their own: what he signs
in to here stays here, apart from Jinn and from his other browsers.

Jinn's brain works in these pages through a small part of the language that browsers speak with their
makers' tools (Chrome DevTools), so browser.py need not know which of its two browsers it talks to.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QEvent, QPointF, QRect, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QInputMethodEvent, QKeyEvent, QMouseEvent
from PySide6.QtWebEngineCore import QWebEngineDownloadRequest, QWebEnginePage, QWebEngineProfile, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

from .system import place

_KEYS = {13: Qt.Key.Key_Return, 27: Qt.Key.Key_Escape, 40: Qt.Key.Key_Down, 38: Qt.Key.Key_Up, 70: Qt.Key.Key_F}


class WebPage(QWebEnginePage):
    def __init__(self, profile: QWebEngineProfile, room: "Room", tab: QWebEngineView) -> None:
        super().__init__(profile, tab)
        self.room = room
        self.permissionRequested.connect(lambda asked: asked.deny())  # no page gets his camera, microphone or place
        self.fullScreenRequested.connect(lambda asked: (asked.accept(), room.fill(asked.toggleOn())))
        self.certificateError.connect(lambda wrong: wrong.rejectCertificate())

    def acceptNavigationRequest(self, url: QUrl, kind: QWebEnginePage.NavigationType, main: bool) -> bool:
        return url.scheme() in ("http", "https", "about", "data", "blob")  # nothing that would start another program

    def createWindow(self, kind: QWebEnginePage.WebWindowType) -> QWebEnginePage:
        return self.room.tab().page()

    def javaScriptConsoleMessage(self, *_) -> None:
        pass  # other people's mistakes


class Room:
    def __init__(self, window: QWebEngineView, tell: Callable[[dict], None]) -> None:
        self.window, self._tell = window, tell
        self.tabs: list[QWebEngineView] = []
        self.now: QWebEngineView | None = None
        self.box, self.shown, self.whole = QRect(0, 0, 800, 600), False, False
        self.talks: Callable[[dict], None] | None = None  # to browser.py, while it is connected
        self.number, self.names = 0, {}
        self.asked: dict[int, QWebEngineDownloadRequest] = {}
        folder = place.DATA / "browser-room"
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.profile = QWebEngineProfile("jinn-web", window)
        self.profile.setPersistentStoragePath(str(folder))
        self.profile.setCachePath(str(folder / "cache"))
        self.profile.downloadRequested.connect(self._download)
        self.soon = QTimer(window, singleShot=True)
        self.soon.timeout.connect(self.report)

    # ── Tabs ──────────────────────────────────────────────────────────────

    def tab(self, address: str = "") -> QWebEngineView:
        view = QWebEngineView(self.window)
        page = WebPage(self.profile, self, view)
        view.setPage(page)
        page.setBackgroundColor(QColor("#0b1424"))
        settings = page.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScreenCaptureEnabled, False)
        self.number += 1
        view.name = f"tab{self.number}"
        self.names[view.name] = view
        self.tabs.append(view)
        for signal in (view.titleChanged, view.urlChanged, view.loadStarted, view.loadProgress, page.recentlyAudibleChanged, view.iconUrlChanged):
            signal.connect(lambda *_: self.soon.isActive() or self.soon.start(90))
        view.loadFinished.connect(lambda ok, view=view: (self.event("Page.loadEventFired", view), self.report()))
        self.go(view)
        if address:
            view.load(QUrl(address))
        return view

    def go(self, view: QWebEngineView) -> None:
        self.now = view
        for other in self.tabs:
            other.setVisible(other is view and self.shown)
        self.lay()
        self.report()

    def drop(self, view: QWebEngineView) -> None:
        if view not in self.tabs:
            return
        at = self.tabs.index(view)
        self.tabs.remove(view)
        self.names.pop(view.name, None)
        view.hide()
        view.stop()
        page = view.page()
        view.setPage(None)
        page.deleteLater()
        view.deleteLater()
        if self.tabs:
            self.go(self.tabs[min(at, len(self.tabs) - 1)])
        else:
            self.now = None
            self.report()

    def lay(self) -> None:
        if self.now:
            self.now.setGeometry(self.window.rect() if self.whole else self.box)
            if self.shown:
                self.now.raise_()

    def fill(self, on: bool) -> None:
        self.whole = on
        self.lay()

    # ── What Jinn's page says ─────────────────────────────────────────────

    def obey(self, wish: dict) -> None:
        do, view = wish.get("do"), self.now
        if do == "frame":  # where the page has left room for it, in the page's own measure
            zoom = self.window.zoomFactor()
            x, y, w, h = (round(float(v) * zoom) for v in wish["box"])
            self.box = QRect(x, y, max(80, w), max(80, h))
            self.shown = bool(wish.get("on", True))
            if self.shown and not self.tabs:
                self.tab(wish.get("url") or "")
            if view := self.now:
                view.setVisible(self.shown)
            self.lay()
        elif do == "still":  # something lies over it for a moment: the page shows a picture of it instead
            if view and view.isVisible():
                shot = view.grab()
                from PySide6.QtCore import QBuffer, QByteArray, QIODevice

                data = QByteArray()
                file = QBuffer(data)
                file.open(QIODevice.OpenModeFlag.WriteOnly)
                shot.save(file, "JPG", 82)
                self._tell({"still": "data:image/jpeg;base64," + bytes(data.toBase64()).decode()})
                QTimer.singleShot(60, view.hide)
        elif do == "open":
            (view or self.tab()).load(QUrl(wish["url"]))
        elif do == "new":
            self.tab(wish.get("url", ""))
        elif do == "tab" and wish.get("tab") in self.names:
            self.go(self.names[wish["tab"]])
        elif do == "drop" and wish.get("tab") in self.names:
            self.drop(self.names[wish["tab"]])
        elif do == "download" and (one := self.asked.pop(int(wish.get("n", -1)), None)):
            if wish.get("yes") is True:
                one.accept()
            else:
                one.cancel()
        elif view and do in ("back", "forward", "reload", "stop"):
            getattr(view, do)()
        elif view and do == "zoom":
            view.setZoomFactor(max(0.5, min(3.0, view.zoomFactor() * float(wish.get("by", 1)))))
        elif view and do == "focus":
            view.setFocus()
        elif do == "quiet":  # Jinn's window becomes small: nothing goes on unseen
            for one in self.tabs:
                one.setVisible(False)
            self.shown = False

    def report(self) -> None:
        view = self.now
        told = {"tabs": [{"tab": v.name, "title": v.title()[:120], "url": v.url().toString()[:600], "on": v is view, "sound": v.page().recentlyAudible()} for v in self.tabs]}
        if view:
            history = view.history()
            told |= {"url": view.url().toString()[:2000], "title": view.title()[:200], "loading": view.page().isLoading(), "back": history.canGoBack(), "forward": history.canGoForward()}
        self._tell(told)

    def _download(self, one: QWebEngineDownloadRequest) -> None:
        """Nothing comes onto his computer before he has said yes in the page."""
        if one.page() is not None and one.page().property("unseen"):
            return one.cancel()
        folder = Path.home() / "Downloads"
        one.setDownloadDirectory(str(folder))
        self.asked[one.id()] = one
        name = one.downloadFileName()
        one.stateChanged.connect(lambda state: self._tell({"downloaded": name}) if state == QWebEngineDownloadRequest.DownloadState.DownloadCompleted else None)
        self._tell({"download": {"n": one.id(), "name": name, "size": one.totalBytes(), "from": one.url().host()}})

    # ── What Jinn's brain does in it ──────────────────────────────────────

    def event(self, method: str, view: QWebEngineView) -> None:
        if self.talks:
            self.talks({"method": method, "sessionId": view.name})

    def command(self, message: dict) -> None:
        """One sentence of the browser's language, and its answer."""
        number, method, params = message.get("id"), message.get("method", ""), message.get("params") or {}
        talks = self.talks or (lambda _: None)
        view = self.names.get(message.get("sessionId") or "") or self.now

        def answer(result: dict | None = None) -> None:
            talks({"id": number, "result": result or {}})

        if method == "Target.getTargets":
            if not self.tabs:
                self.tab()
            return answer({"targetInfos": [{"targetId": v.name, "type": "page", "url": v.url().toString()} for v in self.tabs]})
        if method == "Target.attachToTarget":
            if (chosen := self.names.get(params.get("targetId"))) is not None:
                self.go(chosen)
            return answer({"sessionId": params.get("targetId")})
        if method == "Target.createTarget":
            return answer({"targetId": self.tab().name})
        if method == "Target.closeTarget":
            if (chosen := self.names.get(params.get("targetId"))) is not None:
                self.drop(chosen)
            return answer()
        if method in ("Page.enable", "Browser.close"):
            return answer()
        if view is None:
            return talks({"id": number, "error": {"message": "no page is open"}})
        if method == "Page.bringToFront":
            self._tell({"show": True})
            return answer()
        if method == "Page.navigate":
            self._tell({"show": True})
            view.load(QUrl(params["url"]))
            return answer()
        if method == "Runtime.evaluate":
            script = f"(()=>{{try{{const v=({params['expression'].rstrip().rstrip(';')});return JSON.stringify({{v:v===undefined?null:v}})}}catch(e){{return JSON.stringify({{e:String(e)}})}}}})()"

            def said(value) -> None:
                try:
                    found = json.loads(value) if value else {"v": None}
                except ValueError:
                    found = {"v": None}
                answer({"exceptionDetails": {"text": found["e"]}, "result": {}} if "e" in found else {"result": {"value": found.get("v")}})

            view.page().runJavaScript(script, said)
            return None
        target = view.focusProxy() or view
        if method == "Input.dispatchMouseEvent":
            kind = {"mouseMoved": QEvent.Type.MouseMove, "mousePressed": QEvent.Type.MouseButtonPress, "mouseReleased": QEvent.Type.MouseButtonRelease}[params["type"]]
            at = QPointF(params["x"] * view.zoomFactor(), params["y"] * view.zoomFactor())
            button = Qt.MouseButton.LeftButton if params.get("button") == "left" else Qt.MouseButton.NoButton
            held = Qt.MouseButton.LeftButton if kind == QEvent.Type.MouseButtonPress else Qt.MouseButton.NoButton
            QApplication.postEvent(target, QMouseEvent(kind, at, QPointF(target.mapToGlobal(at.toPoint())), button, held, Qt.KeyboardModifier.NoModifier))
            QTimer.singleShot(30, answer)
            return None
        if method == "Input.insertText":
            wish = QInputMethodEvent()
            wish.setCommitString(params.get("text", ""))
            QApplication.postEvent(target, wish)
            QTimer.singleShot(60, answer)
            return None
        if method == "Input.dispatchKeyEvent":
            down = params["type"] == "keyDown"
            key = _KEYS.get(params.get("windowsVirtualKeyCode"), Qt.Key.Key_unknown)
            more = Qt.KeyboardModifier.ControlModifier if params.get("modifiers") == 2 else Qt.KeyboardModifier.NoModifier
            QApplication.postEvent(target, QKeyEvent(QEvent.Type.KeyPress if down else QEvent.Type.KeyRelease, key, more, params.get("text", "")))
            QTimer.singleShot(20, answer)
            return None
        return talks({"id": number, "error": {"message": f"{method} is not known here"}})

    def aside(self) -> "Unseen":
        return Unseen(self)

    def end(self) -> None:
        for view in list(self.tabs):
            page = view.page()
            view.setPage(None)
            page.deleteLater()


class Unseen(Room):
    """One page that nobody sees and nobody hears, for what Jinn looks up by itself.

    Its questions used to open the web in front of Saif, each time with another one (he said so on 30 Dec 2026).
    It has no way to come forward: it is in no window, and it tells his page nothing."""

    def __init__(self, seen: Room) -> None:
        self.window, self.profile = seen.window, seen.profile
        self._tell: Callable[[dict], None] = lambda _: None
        self.tabs, self.now, self.names, self.number = [], None, {}, 0
        self.box, self.shown, self.whole, self.asked, self.talks = QRect(0, 0, 1280, 900), False, False, {}, None

    def tab(self, address: str = "") -> QWebEngineView:
        view = QWebEngineView()
        view.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        view.resize(1280, 900)
        page = WebPage(self.profile, self, view)
        page.setProperty("unseen", True)
        page.setAudioMuted(True)
        page.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, True)
        view.setPage(page)
        self.number += 1
        view.name = f"unseen{self.number}"
        self.names[view.name] = view
        self.tabs.append(view)
        view.loadFinished.connect(lambda ok, view=view: self.event("Page.loadEventFired", view))
        self.now = view
        if address:
            view.load(QUrl(address))
        return view

    def go(self, view: QWebEngineView) -> None:
        self.now = view

    def lay(self) -> None:
        pass

    def fill(self, on: bool) -> None:
        pass

    def report(self) -> None:
        pass
