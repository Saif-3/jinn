"""Jinn's own browser: the web room inside Jinn's window, or a real Brave with its own profile.

Saif's tabs, history and sign-ins in his normal browser are never touched. Jinn
talks to the window over a private pipe, so no debugging port is open for other
programs. Pages are read from their structure, not from pictures.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .settings import SETTINGS
from .system import door, place
from .tools import ToolError

PROFILE = Path(os.environ.get("JINN_BROWSER", place.DATA / "browser"))
# Pages with somebody's messages, mail, files or money: their text stays on the laptop.
_PRIVATE = re.compile(
    r"(^|\.)(whatsapp\.com|messenger\.com|facebook\.com|instagram\.com|telegram\.org|discord\.com|slack\.com|linkedin\.com|x\.com|"
    r"twitter\.com|tiktok\.com|(?:mail|drive|docs|calendar|contacts|photos|myaccount|accounts|messages|chat|meet)\.google\.com|"
    r"(?:outlook|onedrive|login)\.(?:live|office|microsoftonline)\.com|proton\.me|icloud\.com|paypal\.com|bkash\.com|nagad\.com\.bd|notion\.so)$|bank",
    re.I,
)
# Numbers every visible control and returns it with the page's words.
_LOOK = r"""(() => {
  const seen = [], out = [];
  const visible = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 3 && r.height > 3 && s.visibility !== 'hidden' && s.display !== 'none' && s.opacity !== '0'; };
  const label = (e) => (e.getAttribute('aria-label') || e.labels?.[0]?.innerText || e.innerText || e.placeholder || e.title || e.alt || e.querySelector?.('img')?.alt || e.name || '').replace(/\s+/g, ' ').trim().slice(0, 90);
  const near = (e) => { const r = e.getBoundingClientRect(); return r.bottom > -200 && r.top < innerHeight * 2; };
  for (const e of document.querySelectorAll('a[href],button,input:not([type=hidden]),textarea,select,[role=button],[role=link],[role=textbox],[role=tab],[role=menuitem],[role=option],[role=checkbox],[contenteditable=true],summary')) {
    if (out.length >= 90) break;
    if (!visible(e) || !near(e) || e.closest('[aria-hidden=true]')) continue;
    const kind = e.matches('input,textarea,[role=textbox],[contenteditable=true]') ? (e.type === 'password' ? 'password' : ['checkbox','radio','submit','button','file'].includes(e.type) ? e.type : 'field') : e.matches('a,[role=link]') ? 'link' : e.matches('select') ? 'list' : 'button';
    const name = label(e) || (kind === 'submit' || kind === 'button' ? e.value || '' : '');
    if (!name && kind !== 'field') continue;
    seen.push(e); out.push({ kind, name, href: e.href || '', value: kind === 'field' ? String(e.value ?? e.innerText ?? '').slice(0, 60) : '' });
  }
  window.__jinn = seen;
  const main = document.querySelector('main,article,[role=main]') || document.body;
  let text = (main?.innerText || '').replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
  if (text.length < 300) text = (document.body?.innerText || '').replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
  const shownFrame = [...document.querySelectorAll('iframe[src*="recaptcha/api2/bframe"],iframe[src*="recaptcha/enterprise/bframe"],iframe[src*="challenges.cloudflare.com"],iframe[src*="hcaptcha.com"],iframe[title*="challenge" i],#captcha-form,form[action*="captcha" i],#cf-challenge-running')].some(visible);
  const asksHuman = /unusual traffic|verify (?:that )?you(?:'| a)re (?:a )?human|are you a robot|not a robot|confirm you.re human|prove (?:that )?you.re human|checking your browser|অস্বাভাবিক ট্র্যাফিক|রোবট ন[নয]/i.test(text.slice(0, 1200));
  const player = [...document.querySelectorAll('video,audio')].some((m) => !m.paused && !m.ended && m.readyState > 2 && !m.muted);
  return { check: shownFrame || (asksHuman && text.length < 2500), playing: player, url: location.href, title: document.title, items: out, text: text.slice(0, 6000),
    account: !!document.querySelector('input[type=password]') || /\b(log ?out|sign ?out)\b|লগ আউট|সাইন আউট/i.test(out.map(o => o.name).join('|')) };
})()"""


@dataclass
class Page:
    url: str = ""
    title: str = ""
    text: str = ""
    items: list[dict[str, str]] = field(default_factory=list)
    account: bool = False
    check: bool = False  # it wants proof that a human is there
    playing: bool = False

    @property
    def private(self) -> bool:
        return self.account or bool(_PRIVATE.search(urlsplit(self.url).hostname or ""))

    @property
    def site(self) -> str:
        return (urlsplit(self.url).hostname or self.url).removeprefix("www.")


class _Line:
    """The browser's door on Windows, with the two words that a pipe has: read until zero, and write."""

    def __init__(self, line: aiohttp.ClientWebSocketResponse) -> None:
        self.line = line
        self.sending: set[asyncio.Task] = set()

    async def readuntil(self, _: bytes) -> bytes:
        said = await self.line.receive()
        if said.type is not aiohttp.WSMsgType.TEXT:
            raise OSError("the browser was closed")
        return said.data.encode() + b"\0"

    def write(self, message: bytes) -> None:
        if self.line.closed:
            raise OSError("the browser was closed")
        self.sending.add(task := asyncio.create_task(self.line.send_str(message[:-1].decode())))
        task.add_done_callback(self.sending.discard)


class Browser:
    def __init__(self, unseen: bool = False) -> None:
        self.unseen = unseen  # for what Jinn looks up by itself: it never shows anything
        self.process: asyncio.subprocess.Process | None = None
        self.page = Page()
        self._waiting: dict[int, asyncio.Future] = {}
        self._loaded = asyncio.Event()
        self._id = 0
        self.inside = False  # in Jinn's own window, not in Brave
        self._session = self._tab = ""
        self._pumping: asyncio.Task | None = None

    # ── Connection ────────────────────────────────────────────────────────

    async def _enter(self) -> bool:
        """The web room in Jinn's own window, when it is open and he wants it there."""
        if not await self._leave():
            return False
        found = await door.walk_in({"what": "web", "unseen": True} if self.unseen else {"what": "web"}) if self.unseen or SETTINGS["browser"] == "inside" else None
        if found is None:
            return False
        reader, self._out = found
        self.inside = True
        self._waiting.clear()
        self._pumping = asyncio.create_task(self._pump(reader))
        await self._first_page()
        return True

    async def _leave(self) -> bool:
        if self._pumping:
            self._pumping.cancel()
            await asyncio.gather(self._pumping, return_exceptions=True)
        self._tab, self.inside = "", False
        return True

    async def _start(self, outside: bool = False) -> None:
        """outside: a page that needs a real browser with his sign-in, such as WhatsApp or Gmail."""
        if self._tab and (self.inside and not outside and (self.unseen or SETTINGS["browser"] == "inside") or not self.inside and self.process and self.process.returncode is None):
            return
        if not outside and await self._enter():
            return
        program = place.program("brave", "brave-browser", "chromium", "chrome", "google-chrome-stable", "msedge")
        if not program:
            raise ToolError("Jinn needs Brave, Chromium, Chrome or Edge for this, and found none")
        room = PROFILE.with_name("browser-unseen") if self.unseen else PROFILE
        hidden = ["--headless=new", "--mute-audio", "--window-size=1280,900"] if self.unseen else []
        room.mkdir(parents=True, exist_ok=True, mode=0o700)
        if place.WINDOWS:
            await self._start_on_windows(program, room, hidden)
            return
        in_read, in_write = os.pipe()
        out_read, out_write = os.pipe()
        # Chromium reads commands from descriptor 3 and answers on 4.
        self.process = await asyncio.create_subprocess_exec(
            "bash", "-c", f'exec "$@" 3<&{in_read} 4>&{out_write} {in_read}<&- {out_write}>&-', "jinn", program,
            "--remote-debugging-pipe", *hidden, f"--user-data-dir={room}", "--no-first-run", "--no-default-browser-check",
            "--hide-crash-restore-bubble", "--disable-background-mode", *os.environ.get("JINN_BROWSER_FLAGS", "").split(), "about:blank",
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
            pass_fds=(in_read, out_write), start_new_session=True,
        )  # fmt: skip
        os.close(in_read)
        os.close(out_write)
        loop = asyncio.get_running_loop()
        reader = asyncio.StreamReader(limit=64 * 1024 * 1024)
        await loop.connect_read_pipe(lambda: asyncio.StreamReaderProtocol(reader), os.fdopen(out_read, "rb", 0))
        self._out = os.fdopen(in_write, "wb", 0)
        self._waiting.clear()
        self._pumping = asyncio.create_task(self._pump(reader))
        await self._first_page()

    async def _start_on_windows(self, program: str, room: Path, hidden: list[str]) -> None:
        """There the browser cannot be spoken to over two pipes, so it opens a door on this computer only,
        with a number that is new each time and that it writes into its own folder."""
        told = room / "DevToolsActivePort"
        told.unlink(missing_ok=True)
        self.process = await asyncio.create_subprocess_exec(
            program, "--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1", *hidden, f"--user-data-dir={room}", "--no-first-run", "--no-default-browser-check",
            "--hide-crash-restore-bubble", "--disable-background-mode", *os.environ.get("JINN_BROWSER_FLAGS", "").split(), "about:blank",
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )  # fmt: skip
        for _ in range(100):
            if told.exists() and len(lines := told.read_text().split()) == 2:
                break
            await asyncio.sleep(0.15)
        else:
            raise ToolError("The browser window did not open")
        self._http = aiohttp.ClientSession()
        self._out = _Line(await self._http.ws_connect(f"ws://127.0.0.1:{lines[0]}{lines[1]}", max_msg_size=0))
        self._waiting.clear()
        self._pumping = asyncio.create_task(self._pump(self._out))
        await self._first_page()

    async def _first_page(self) -> None:
        self._session = self._tab = ""
        try:
            for _ in range(60):
                targets = (await self._call("Target.getTargets", session=False))["targetInfos"]
                if pages := [t for t in targets if t["type"] == "page"]:
                    break
                await asyncio.sleep(0.15)
            else:
                raise ToolError("The browser window did not open")
            await self._attach(pages[0]["targetId"])
        except BaseException:
            await self.close()
            raise

    async def _attach(self, tab: str) -> None:
        self._session = (await self._call("Target.attachToTarget", {"targetId": tab, "flatten": True}, session=False))["sessionId"]
        self._tab = tab
        await self._call("Page.enable")

    async def _pump(self, reader: Any) -> None:
        try:
            while True:
                event = json.loads((await reader.readuntil(b"\0"))[:-1])
                if (waiting := self._waiting.pop(event.get("id", -1), None)) and not waiting.done():
                    waiting.set_result(event)
                elif event.get("method") == "Page.loadEventFired" and event.get("sessionId") == self._session:
                    self._loaded.set()
        except (asyncio.IncompleteReadError, ValueError, OSError):
            pass
        finally:
            self._tab = ""
            for waiting in self._waiting.values():
                if not waiting.done():
                    waiting.set_exception(ToolError("The browser window was closed"))
            self._waiting.clear()

    async def _call(self, method: str, params: dict[str, Any] | None = None, session: bool = True, seconds: float = 20) -> dict[str, Any]:
        self._id += 1
        answer = self._waiting[self._id] = asyncio.get_running_loop().create_future()
        message = {"id": self._id, "method": method, "params": params or {}}
        if session:
            message["sessionId"] = self._session
        try:
            self._out.write(json.dumps(message).encode() + b"\0")
        except (OSError, ValueError):
            self._tab = ""
            raise ToolError("The browser window was closed") from None
        try:
            event = await asyncio.wait_for(answer, seconds)
        except asyncio.TimeoutError:
            raise ToolError("The browser did not answer in time") from None
        if "error" in event:
            raise ToolError(f"The browser refused: {event['error'].get('message', 'unknown reason')}")
        return event["result"]

    async def run(self, script: str) -> Any:
        done = await self._call("Runtime.evaluate", {"expression": script, "awaitPromise": True, "returnByValue": True, "userGesture": True})
        if "exceptionDetails" in done:
            raise ToolError("The page did not allow that")
        return done["result"].get("value")

    async def wait_for(self, script: str, seconds: float) -> Any:
        for _ in range(int(seconds / 0.25)):
            try:
                if value := await self.run(script):
                    return value
            except ToolError:  # the page is changing under us
                if not self._tab:
                    raise
            await asyncio.sleep(0.25)
        return None

    async def close(self) -> None:
        if not self.inside and self.process and self.process.returncode is None:
            try:
                await self._call("Browser.close", session=False, seconds=3)
                await asyncio.wait_for(self.process.wait(), 5)
            except (ToolError, asyncio.TimeoutError):
                self.process.terminate()
        if self._pumping:
            self._pumping.cancel()
        self._tab = ""

    async def rest(self) -> None:
        """The unseen page is given back."""
        if self.inside:
            if self._pumping:
                self._pumping.cancel()
            with contextlib.suppress(OSError):
                self._out.close()
            self._tab, self.inside = "", False
        else:
            await self.close()

    # ── What Jinn does with it ────────────────────────────────────────────

    async def open(self, url: str, front: bool = True, outside: bool = False) -> Page:
        await self._start(outside)
        self._loaded.clear()
        done = await self._call("Page.navigate", {"url": url}, seconds=40)
        if done.get("errorText"):
            raise ToolError(f"The page could not be opened: {done['errorText']}")
        await self.wait_for("document.readyState!=='loading'", 12)
        try:
            await asyncio.wait_for(self._loaded.wait(), 1.8)
        except asyncio.TimeoutError:
            pass  # slow pictures and advertisements; the words are there already
        await self._quiet()
        if front and not self.unseen:
            await self._call("Page.bringToFront")
        return await self.look()

    async def look(self) -> Page:
        if not self._tab and not await self._enter():  # he may have opened the web himself, by hand
            raise ToolError("Jinn's browser is not open yet. Open a website first")
        await self._newest_tab()
        await asyncio.sleep(0.35)
        self.page = Page(**await self.run(_LOOK))
        if len(self.page.items) < 6 and len(self.page.text) < 300 and await self.run("document.readyState") != "complete":
            await self.wait_for("(document.body?.innerText||'').length>900", 9)  # a slow connection
            await self._quiet(3)
            self.page = Page(**await self.run(_LOOK))
        return self.page

    async def _newest_tab(self) -> None:
        """Follow a link that opened its own tab."""
        targets = (await self._call("Target.getTargets", session=False))["targetInfos"]
        pages = {t["targetId"]: t for t in targets if t["type"] == "page"}
        opened = [t for t in pages.values() if t.get("openerId") == self._tab]
        if opened:
            await self._attach(opened[-1]["targetId"])
            await asyncio.sleep(1)
        elif self._tab not in pages and pages:
            await self._attach(next(iter(pages)))

    def item(self, number: str) -> tuple[int, dict[str, str]]:
        """By number, or by its words, which is what a model often gives instead."""
        asked = str(number).strip()
        if found := re.fullmatch(r"\[?(?:element )?#?(\d+)\]?", asked):
            index = int(found[1])
        else:
            words = asked.casefold()
            names = [x["name"].casefold() for x in self.page.items]
            close = [i for i, n in enumerate(names, 1) if n == words] or [i for i, n in enumerate(names, 1) if n and (words in n or n in words and len(n) > 6)]
            index = close[0] if close else 0
        if not 1 <= index <= len(self.page.items):
            raise ToolError(f"There is no element {asked[:60]} on the page. Use a number from look_at_page")
        return index - 1, self.page.items[index - 1]

    async def _spot(self, index: int) -> tuple[float, float]:
        spot = await self.run(
            f"(()=>{{const e=window.__jinn?.[{index}];if(!e?.isConnected)return null;e.scrollIntoView({{block:'center',behavior:'instant'}});"
            "const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()"
        )
        if not spot:
            raise ToolError("The page has changed. Look at it again")
        return spot[0], spot[1]

    async def click(self, number: str) -> Page:
        index, item = self.item(number)
        before = self.page.url
        x, y = await self._spot(index)
        self._loaded.clear()
        for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self._call("Input.dispatchMouseEvent", {"type": kind, "x": x, "y": y, "button": "none" if kind == "mouseMoved" else "left", "clickCount": 1})
        await self._settle()
        if item["kind"] == "link":
            await self.wait_for(f"location.href!=={json.dumps(before)}", 2)
        await self._quiet()
        return await self.look()

    answered = True  # did the page do anything after the last Enter?

    async def type(self, number: str, text: str, enter: bool) -> Page:
        index, item = self.item(number)
        if item["kind"] == "password":
            raise ToolError("Passwords are only typed by Saif himself")
        if item["kind"] != "field":
            raise ToolError("That element is not a text field")
        await self._spot(index)
        await self.run(f"(()=>{{const e=window.__jinn[{index}];e.focus();e.select?e.select():getSelection().selectAllChildren(e)}})()")
        await self._call("Input.insertText", {"text": text})
        if enter:
            state = "location.href+'|'+(document.body?document.body.innerText.length:0)"
            self._loaded.clear()
            before = await self.run(state)
            await self.key("Enter", 13, "\r")
            await self._settle()
            # YouTube and its like change the page without loading a new one, and take a second for it. Until 31 Dec 2026 the old page was
            # read meanwhile, and he heard “I searched” over results of another search.
            self.answered = False
            for _ in range(16):
                try:
                    self.answered = await self.run(state) != before
                    if self.answered:
                        break
                except ToolError:  # it is just being changed for another one
                    if not self._tab:
                        raise
                await asyncio.sleep(0.25)
            await self._quiet()
        return await self.look()

    async def key(self, name: str, code: int, text: str = "", modifiers: int = 0) -> None:
        common = {"key": name, "code": name, "windowsVirtualKeyCode": code, "modifiers": modifiers}
        await self._call("Input.dispatchKeyEvent", {"type": "keyDown", "text": text, **common})
        await self._call("Input.dispatchKeyEvent", {"type": "keyUp", **common})

    async def scroll(self, down: bool) -> Page:
        # The part that scrolls is not always the page itself: YouTube, mail and chats scroll a box inside it.
        moved = await self.run(
            "(()=>{const d=innerHeight*" + ("0.8" if down else "-0.8") + ";const can=e=>e&&e.scrollHeight>e.clientHeight+40&&/auto|scroll|overlay/.test(getComputedStyle(e).overflowY);"
            "let e=document.elementFromPoint(innerWidth/2,innerHeight/2);while(e&&e!==document.body&&!can(e))e=e.parentElement;"
            "const boxes=[document.scrollingElement,e&&e!==document.body?e:null].filter(Boolean);"
            "for(const b of boxes){const at=b.scrollTop;b.scrollBy({top:d,behavior:'instant'});if(Math.abs(b.scrollTop-at)>4)return true}return false})()"
        )
        if not moved:
            raise ToolError(f"The page is already at its {'end' if down else 'beginning'}, so it did not move")
        return await self.look()

    async def back(self) -> Page:
        self._loaded.clear()
        await self.run("history.back()")
        await self._settle()
        return await self.look()

    @property
    def is_open(self) -> bool:
        return bool(self._tab)

    @property
    def on_shorts(self) -> bool:
        return self.is_open and "youtube.com/shorts/" in self.page.url

    async def go(self, action: str) -> Page:
        """One step that needs no looking around, and the proof that it happened."""
        if not self.is_open:
            raise ToolError("Jinn's browser window is not open")
        await self._newest_tab()
        before = await self.run("location.href")
        if action in ("next_short", "previous_short"):
            if "/shorts/" not in before:
                raise ToolError("No short video is open. Open YouTube Shorts first")
            for name, code in (("ArrowDown", 40), ("ArrowDown", 40)) if action == "next_short" else (("ArrowUp", 38), ("ArrowUp", 38)):
                await self.run("document.activeElement?.blur?.()")  # a key in the search box would only move its caret
                await self.key(name, code)
                if await self.wait_for(f"location.href!=={json.dumps(before)}", 2.2):
                    break
            else:
                raise ToolError("YouTube stayed on the same short" + (" because this is the first one" if action == "previous_short" else ""))
        elif action in ("refresh", "back", "forward"):
            self._loaded.clear()
            await self.run({"refresh": "location.reload()", "back": "history.back()", "forward": "history.forward()"}[action])
            await asyncio.sleep(0.25)
            await self._settle()
            if action != "refresh" and await self.run("location.href") == before:
                raise ToolError("There is no page to go to")
        elif action in ("top", "bottom"):
            await self.run(f"(document.scrollingElement||document.body).scrollTo({{top:{'0' if action == 'top' else '1e9'},behavior:'instant'}})")
        elif action == "new_tab":
            made = await self._call("Target.createTarget", {"url": "about:blank"}, session=False)
            await self._attach(made["targetId"])
        elif action == "close_tab":
            await self._call("Target.closeTarget", {"targetId": self._tab}, session=False)
            await asyncio.sleep(0.4)
            targets = (await self._call("Target.getTargets", session=False))["targetInfos"]
            pages = [t["targetId"] for t in targets if t["type"] == "page"]
            if not pages:
                self.page = Page()
                return self.page
            await self._attach(pages[-1])
        elif action in ("full_screen", "exit_full_screen"):
            want = action == "full_screen"
            if bool(await self.run("!!document.fullscreenElement")) != want:
                await self.run("document.activeElement?.blur?.()")
                await self.key("f", 70, "f") if want else await self.key("Escape", 27)
                if not await self.wait_for(f"!!document.fullscreenElement==={str(want).lower()}", 1.5) and want:
                    await self.run("(document.querySelector('.html5-video-player')||document.querySelector('video')||document.documentElement).requestFullscreen()")
                    if not await self.wait_for("!!document.fullscreenElement", 1.5):
                        raise ToolError("The page did not go to full screen")
        else:
            raise ToolError("Say next_short, previous_short, refresh, back, forward, top, bottom, new_tab, close_tab, full_screen or exit_full_screen")
        return await self.look()

    async def _quiet(self, seconds: float = 6) -> None:
        """Sites such as YouTube fill an empty page after it has loaded: wait until it stops growing."""
        before, same = -1, 0
        for _ in range(int(seconds / 0.35)):
            try:
                size = await self.run("(document.body?.innerText||'').length+50*document.querySelectorAll('a[href]').length")
            except ToolError:
                if not self._tab:
                    raise
                size = -1
            same = same + 1 if size == before and size > 0 else 0
            if same >= (2 if size > 2500 else 6):  # a short page may still be the empty frame
                return
            before = size
            await asyncio.sleep(0.35)

    async def _settle(self) -> None:
        """Wait for a page that this may have opened."""
        try:
            await asyncio.wait_for(self._loaded.wait(), 1.2)
        except asyncio.TimeoutError:
            for _ in range(24):
                try:
                    if await self.run("document.readyState") != "loading":
                        return
                except ToolError:
                    if not self._tab:
                        raise
                await asyncio.sleep(0.25)

    # ── Messages ──────────────────────────────────────────────────────────

    async def draft_whatsapp(self, to: str, text: str) -> str:
        """Find the chat and write the text into it, unsent. Returns the chat's real name."""
        if self.page.site != "web.whatsapp.com" or not self._tab:
            await self.open("https://web.whatsapp.com/", outside=True)
        ready = await self.wait_for("document.querySelector('#pane-side')?'in':document.querySelector('canvas,[data-ref]')?'login':''", 45)
        if ready == "login":
            raise ToolError("WhatsApp is not connected yet. Scan the QR code in Jinn's browser window with your phone, then ask again")
        if not ready:
            raise ToolError("WhatsApp did not open")
        box = "[...document.querySelectorAll('#side [contenteditable=true],#side input')][0]"
        await self.run(f"(()=>{{const e={box};e.focus();e.select?e.select():getSelection().selectAllChildren(e)}})()")
        await self._call("Input.insertText", {"text": to})
        await asyncio.sleep(1.6)
        names = await self.run("[...document.querySelectorAll('#pane-side [role=row],#pane-side [role=listitem]')].map(r=>r.querySelector('span[title]')?.title||'')") or []
        wanted = to.casefold().strip()
        match = [i for i, n in enumerate(names) if n.casefold().strip() == wanted] or [i for i, n in enumerate(names) if wanted in n.casefold()]
        if not match:
            raise ToolError(f"No chat called {to} was found in WhatsApp")
        if len({names[i] for i in match}) > 1:
            raise ToolError(f"More than one chat matches {to}: {', '.join(sorted({names[i] for i in match})[:5])}. Say the full name")
        await self.run(f"(()=>{{const r=[...document.querySelectorAll('#pane-side [role=row],#pane-side [role=listitem]')][{match[0]}].querySelector('span[title]');for(const t of ['mousedown','mouseup','click'])r.dispatchEvent(new MouseEvent(t,{{bubbles:true}}))}})()")
        name = names[match[0]]
        if not await self.wait_for("document.querySelector('#main footer [contenteditable=true]')", 8):
            raise ToolError("The chat did not open")
        shown = await self.run("document.querySelector('#main header')?.innerText||''")
        if name.casefold() not in shown.casefold():
            raise ToolError("The wrong chat opened, so nothing was written")
        await self.run("(()=>{const e=document.querySelector('#main footer [contenteditable=true]');e.focus();getSelection().selectAllChildren(e)})()")
        await self._call("Input.insertText", {"text": text})
        return name

    async def draft_gmail(self, to: str, subject: str, text: str) -> str:
        from urllib.parse import urlencode

        if not re.fullmatch(r"[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]+", to):
            raise ToolError("An email needs the full address, for example name@gmail.com")
        page = await self.open("https://mail.google.com/mail/?" + urlencode({"view": "cm", "fs": 1, "tf": 1, "to": to, "su": subject, "body": text}), outside=True)
        if page.site != "mail.google.com":
            raise ToolError("Gmail is not signed in yet. Sign in yourself in Jinn's browser window, then ask again")
        if not await self.wait_for("document.querySelector('[name=subjectbox]')&&document.querySelector('[role=textbox][contenteditable=true],[g_editable=true]')", 25):
            raise ToolError("The Gmail window did not open")
        return to


BROWSER = Browser()
UNSEEN = Browser(unseen=True)
