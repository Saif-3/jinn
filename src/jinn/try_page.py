"""Opens a web page unseen, presses its buttons and keys once, and prints the first mistake.

A program of its own (python3 try_page.py page.html), because it needs a Qt window system.
"""

import sys

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings, QWebEngineUrlRequestInterceptor
from PySide6.QtWidgets import QApplication

PRESS = """(() => {
  const all = [...document.querySelectorAll('button, [role=button], input[type=checkbox]')].filter((x) => !x.disabled).slice(0, 40);
  for (const x of all) x.click();
  for (const key of ['1', '+', '2', 'Enter', 'ArrowRight', 'ArrowDown', ' ', 'Escape'])
    for (const kind of ['keydown', 'keyup']) (document.activeElement || document.body).dispatchEvent(new KeyboardEvent(kind, {key, bubbles: true, cancelable: true}));
})()"""
LOOK = """(() => {
  // What an eye would see at once: letters under each other, things wider than the window.
  for (const x of document.querySelectorAll('main *, body > *')) {
    const words = [...x.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent.trim()).join('');
    const box = x.getBoundingClientRect(), size = parseFloat(getComputedStyle(x).fontSize);
    if (words.length > 6 && box.width > 0 && box.width < size * 1.6) return `The text “${words.slice(0, 30)}” is squeezed to one letter in a line: its box is too narrow.`;
    let cut = false; // a moving band is wide on purpose, and its parent hides the rest
    for (let p = x.parentElement; p && p !== document.body; p = p.parentElement) cut ||= getComputedStyle(p).overflowX !== 'visible';
    if (!cut && box.width > innerWidth + 4 && getComputedStyle(x).position !== 'fixed') return `<${x.tagName.toLowerCase()} class="${x.className}"> is wider than the window.`;
  }
  return '';
})()"""


class Offline(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):  # noqa: N802
        if info.requestUrl().scheme() not in ("file", "data", "blob"):
            info.block(True)


class Page(QWebEnginePage):
    def javaScriptConsoleMessage(self, level, message, line, source):  # noqa: N802
        if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel and "ERR_" not in message and "Failed to load" not in message:
            print(f"{message[:300]} (line {line})", flush=True)
            app.exit(1)

    def javaScriptAlert(self, *_):  # noqa: N802
        return None

    def javaScriptConfirm(self, *_):  # noqa: N802
        return True

    def javaScriptPrompt(self, *_):  # noqa: N802
        return True, "1"


app = QApplication([sys.argv[0], "--disable-gpu"])
profile = QWebEngineProfile()  # nothing is kept
offline = Offline()
profile.setUrlRequestInterceptor(offline)
page = Page(profile)
page.settings().setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, True)


def pressed(said):
    if said:
        print(said, flush=True)
        app.exit(1)


view = __import__("PySide6.QtWebEngineWidgets", fromlist=["QWebEngineView"]).QWebEngineView()
view.setPage(page)
view.resize(1100, 800)
view.show()
page.loadFinished.connect(lambda _: QTimer.singleShot(700, lambda: page.runJavaScript(PRESS)))
page.loadFinished.connect(lambda _: QTimer.singleShot(3000, lambda: page.runJavaScript(LOOK, 0, pressed)))
QTimer.singleShot(4500, app.quit)
page.load(QUrl.fromLocalFile(sys.argv[1]))
code = app.exec()
del view, page
sys.exit(code)
