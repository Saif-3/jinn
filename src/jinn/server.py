"""Jinn's local web app: the page (jinn/ui), brain, tools, terminal, speech and hearing.

One loopback-only process serves everything, so the page and its API share an
origin and no CORS is needed.

Run with:  python -m jinn.server
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import functools
import io
import json
import os

os.environ.setdefault("OMP_NUM_THREADS", "4")  # voices and ears leave some of the processor to the picture
import re
import threading
import time
import unicodedata
import uuid
import wave
from collections import OrderedDict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

import aiohttp
import numpy as np
from aiohttp import web

from jinn.system import door, hardware, machine, place, senses, speed
from jinn.speech import ears, english_voice, piper_bn
from jinn import brain, commands, facts, heard, media, notices, onscreen, play, redesign, repair, review, rooms, say, school, sculpt, shown, space, pictures, study, things, tidy, tutor, mcp  # noqa: F401  (pictures and tidy bring their tools)
from jinn.knowledge import NOTES
from jinn.brain import Brain
from jinn.eyes import EYES
from jinn.agenda import AGENDA
from jinn.follow import FOLLOWER
from jinn import gemini, health, journal, online, store, words, workbench
from jinn.face import FACE
from jinn import hands as hand_signs, tools
from jinn.hands import HANDS
from jinn.learning import Learning
from jinn import reader
from jinn.reader import READER
from jinn.settings import SETTINGS
from jinn.tools import ToolError, _check_url as check_url, shell, vitals
from jinn.watch import WATCHER

HOST = "127.0.0.1"
PORT = int(os.environ.get("JINN_PORT", "8786"))
# Whisper models: a name already in the local cache, or a folder. Never downloaded here.
HEAR_EN = os.environ.get("JINN_HEAR_EN", "small")
HEAR_BN = os.environ.get(
    "JINN_HEAR_BN", str(place.DATA / "models/bangla-asr-ct2")
)

_UI = Path(__file__).resolve().parent / "ui"
_ICON = _UI.parent / "jinn.svg"
_KINDS = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".woff2": "font/woff2"}

MAX_TEXT = 8000
MAX_PASTED = 60_000  # a whole log, or a file of code (fixer.py reads it)
MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_AUDIO_SECONDS = 180
HEARING_MARGIN = 300  # silence kept after a recording, in hundredths of a second
SPEECH_CHUNK = 300
CONFIRM_SECONDS = 180
MIN_VOICE = 0.15  # seconds of talking; a cough or a knock has less

_NO_STORE = {"Cache-Control": "no-store"}


class _ClientGone(Exception):
    """The browser stopped listening (Stop button, closed tab)."""


class _State:
    def __init__(self, synthesize: Callable[..., dict] | None, transcribe: Callable[[bytes, str], str] | None, learning: Learning | None):
        self.synthesize = synthesize
        self.transcribe = transcribe or _transcribe
        self.brain = Brain(learning)
        repair.STATE["learning"] = self.brain.learning
        self.brain_lock = asyncio.Lock()
        self.speech_lock = asyncio.Lock()
        self.hearing_lock = asyncio.Lock()
        self.questions: dict[str, asyncio.Future[Any]] = {}
        self.folders: dict[str, Path] = {}  # where each terminal is
        self.heard: OrderedDict[str, tuple[bytes, str]] = OrderedDict()  # the last recordings, by the words found in them


_MEASURING: web.AppKey[asyncio.Task] = web.AppKey("measuring", asyncio.Task)
_STATE: web.AppKey[_State] = web.AppKey("jinn_state", _State)
_WARM: web.AppKey[asyncio.Task] = web.AppKey("jinn_warm_up", asyncio.Task)
_KEY_LOG: web.AppKey[asyncio.Task] = web.AppKey("jinn_key_log", asyncio.Task)
_KEY_RING: web.AppKey[asyncio.Task] = web.AppKey("jinn_key_ring", asyncio.Task)
_KEY_LU: web.AppKey[asyncio.Task] = web.AppKey("jinn_key_lu", asyncio.Task)
_KEY_WATCH: web.AppKey[asyncio.Task] = web.AppKey("jinn_key_watch", asyncio.Task)
_KEY_NET: web.AppKey[asyncio.Task] = web.AppKey("jinn_key_net", asyncio.Task)
_KEY_GREET: web.AppKey[asyncio.Task] = web.AppKey("jinn_key_greet", asyncio.Task)


def clean_for_speech(text: str) -> str:
    """Numbers, units and signs in words, without markdown."""
    text = say.aloud(text, brain.detect_language(text))
    return text if any(ch.isalnum() for ch in text) else ""


def split_for_speech(text: str, limit: int = SPEECH_CHUNK) -> list[str]:
    """Group sentences into chunks; the English voice has a hard input limit."""
    pieces: list[str] = []
    for sentence in re.split(r"(?<=[.!?।])\s+", text):
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 1, limit)
            cut = cut if cut > 0 else limit
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if sentence:
            pieces.append(sentence)
    chunks: list[str] = []
    for piece in pieces:
        if chunks and len(chunks[-1]) + 1 + len(piece) <= limit:
            chunks[-1] += " " + piece
        else:
            chunks.append(piece)
    return chunks


def trim_silence(audio: np.ndarray, rate: int) -> np.ndarray:
    """Cut the silence a voice adds around each sentence, leaving a natural short pause."""
    loud = np.flatnonzero(np.abs(audio) > 0.01)
    if loud.size == 0:
        return audio
    return audio[max(0, loud[0] - rate // 50) : loud[-1] + rate // 5]


def _error(status: int, message: str) -> web.Response:
    return web.json_response({"error": message}, status=status, headers=_NO_STORE)


@web.middleware
async def _guard(request: web.Request, handler: Any) -> web.StreamResponse:
    """Only this machine's own page may talk to Jinn (also stops DNS rebinding)."""
    try:
        host = urlsplit(f"//{request.headers.get('Host', '')}")
        name, port = host.hostname, host.port or 80
    except ValueError:
        return _error(403, "forbidden host")
    if name not in ("127.0.0.1", "localhost"):
        return _error(403, "forbidden host")
    if request.method not in ("GET", "HEAD"):
        origin = request.headers.get("Origin")
        if origin is not None and origin not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}"):
            return _error(403, "forbidden origin")
    if request.method == "POST":
        expected = "audio/" if request.path in ("/api/listen", "/api/voice", "/api/turn") else "application/json"
        if not request.content_type.startswith(expected):
            return _error(415, f"expected {expected}")
    return await handler(request)


async def _read_object(request: web.Request) -> dict[str, Any]:
    try:
        body = await request.json()
    except ValueError:
        body = None
    return body if isinstance(body, dict) else {}


async def _read_text(request: web.Request) -> tuple[dict[str, Any], str]:
    body = await _read_object(request)
    if not isinstance(body.get("text"), str):
        raise ValueError("'text' is required")
    text = body["text"].strip()
    if not 1 <= len(text) <= MAX_PASTED:
        raise ValueError(f"'text' must be 1 to {MAX_PASTED} characters")
    return body, text


async def _page(request: web.Request) -> web.Response:
    """The page and its files. Only what lies in jinn/ui, by name."""
    name = request.match_info.get("name", "index.html")
    file = _ICON if name == _ICON.name else next((f for f in _UI.iterdir() if f.name == name and f.suffix in _KINDS), None)
    if file is None:
        return _error(404, "there is no such file")
    if file.suffix == ".woff2":
        return web.Response(body=file.read_bytes(), content_type=_KINDS[file.suffix], headers={"Cache-Control": "max-age=86400"})
    return web.Response(body=file.read_bytes(), content_type=_KINDS[file.suffix], charset="utf-8", headers=_NO_STORE)


async def _health(request: web.Request) -> web.Response:
    ollama = ready = False
    names: set[str] = set()
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3)) as http:
            async with http.get(f"{brain.OLLAMA}/api/tags") as resp:
                resp.raise_for_status()
                names = {m.get("name") for m in (await resp.json()).get("models", [])}
        ollama, ready = True, bool({brain.MODEL, f"{brain.MODEL}:latest"} & names)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        pass
    return web.json_response(
        {
            "ok": True,
            "ollama": ollama,
            "model": brain.MODEL,
            "model_ready": ready,
            "online_model": brain.ONLINE_MODEL.split("/")[-1] if brain.nvidia_key() else None,
            "models": brain.choices(sorted(names), brain.nvidia_key() is not None), "gemini": bool(gemini.key()),
            "hears": ["en", "bn"] if ears.installed() or Path(HEAR_BN).is_dir() else ["en"],
        },
        headers=_NO_STORE,
    )


def _event_stream(request: web.Request) -> tuple[web.StreamResponse, Callable[[dict[str, Any]], Any]]:
    out = web.StreamResponse(headers=_NO_STORE)
    out.content_type = "application/x-ndjson"
    out.charset = "utf-8"

    async def emit(event: dict[str, Any]) -> None:
        if request.transport is None or request.transport.is_closing():
            raise _ClientGone
        try:
            await out.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
        except ConnectionError:
            raise _ClientGone from None

    return out, emit


def _session_name(body: dict[str, Any]) -> str:
    session = body.get("session")
    if not isinstance(session, str) or not 1 <= len(session) <= 64:
        raise ValueError("'session' must be 1 to 64 characters")
    return session


async def _chat(request: web.Request) -> web.StreamResponse:
    try:
        body, text = await _read_text(request)
        session = _session_name(body)
    except ValueError as exc:
        return _error(400, str(exc))
    state = request.app[_STATE]
    out, emit = _event_stream(request)
    await out.prepare(request)

    async def ask(title: str, detail: str, say: str) -> bool:
        """Show Saif exactly what will happen. Silence or a closed page means no."""
        question = uuid.uuid4().hex
        answer = state.questions[question] = asyncio.get_running_loop().create_future()
        try:
            kind = tools.KIND.get()
            await asyncio.to_thread(door.knock, {"what": "asks"})  # in front of everything, also when Jinn is down in the taskbar or behind his browser
            await emit({"type": "confirm", "id": question, "title": title, "detail": detail, "say": say, "always": kind in tools.ALWAYS_OK})
            said = await asyncio.wait_for(answer, CONFIRM_SECONDS)
            if said == "always":
                await asyncio.to_thread(tools.allow_always, kind)
            return bool(said)
        except asyncio.TimeoutError:
            return False
        finally:
            del state.questions[question]
            if not state.questions:
                await asyncio.to_thread(door.knock, {"what": "asked"})

    try:
        spoken = body.get("spoken") is True
        if tutor.is_room(session) and body.get("level") in tutor.LEVELS:
            await asyncio.to_thread(tutor.change, session[5:], "level", body["level"])
            if body.get("kind") in tutor.KINDS_OF and not tutor.turns(session):  # it begins as what the page is for
                await asyncio.to_thread(tutor.change, session[5:], "kind", body["kind"])
                await asyncio.to_thread(tutor.change, session[5:], "root", str(body.get("root") or ""))
        onscreen.told(body.get("here"))
        study.LAST_USED[0] = time.monotonic()
        if FACE.who == "guest":  # not Saif: a kind talk, and nothing on his laptop
            began, bengali = time.monotonic(), brain.reply_language(text, "") == "bn"
            await FACE.answer_guest(text, bengali, emit)
            await emit({"type": "done", "turn": "", "language": "bn" if bengali else "en", "model": "guest", "online": True, "seconds": round(time.monotonic() - began, 1)})
            await out.write_eof()
            return out
        other = await _second_opinion(state, text) if spoken else ""
        async with state.brain_lock:
            work = asyncio.create_task(shown.answer(state.brain, session, text, body["picture"], emit, body.get("picture_online") is True)) if body.get("picture") else asyncio.create_task(state.brain.answer(session, text, emit, ask, spoken=spoken, other=other, half=spoken and body.get("half") is True, bench=workbench.checked(body.get("bench")), **brain.choose(str(body.get("model", "auto")), text)))
            try:
                # "Stop" closes the line. A long task would only notice when it has something to say, so it is watched.
                while not (await asyncio.wait({work}, timeout=0.3))[0]:
                    if request.transport is None or request.transport.is_closing():
                        raise _ClientGone
                work.result()
            finally:
                if not work.done():
                    work.cancel()
                    await asyncio.wait({work}, timeout=3)
        study.LAST_USED[0] = time.monotonic()
    except brain.BrainError as exc:
        try:
            await emit({"type": "error", "message": str(exc)})
        except _ClientGone:
            return out
    except _ClientGone:
        return out
    await out.write_eof()
    return out


async def _second_opinion(state: _State, text: str) -> str:
    """What another Bengali ear heard in the same recordings, and the recordings kept to learn from."""
    parts = [(said_, *state.heard[said_]) for said_ in list(state.heard) if said_ in text and len(said_) > 1]
    parts.sort(key=lambda p: text.index(p[0]))
    for said_, _, _ in parts:
        state.heard.pop(said_, None)
    if not parts or state.transcribe is not _transcribe:
        return ""

    asyncio.get_running_loop().run_in_executor(None, study.keep_voice, parts)
    if commands.match(text) or facts.wanted(text):
        return ""  # clear enough, so no time is spent on it

    def listen() -> str:
        latin = len(re.findall(r"[A-Za-z]+", text)) / max(1, len(re.findall(r"[A-Za-z]+|[\u0980-\u09ff]+", text)))
        said = []
        for _, sound, _ in parts:
            audio = decoded(sound)[: 28 * 16000]
            if latin < 0.6:
                said.append(ears.second_opinion(audio))
                continue
            said.append(ears.only_words(audio))  # the English ear alone: a third of a second
        return "" if _same_words(" ".join(said), text) else " ".join(said)

    try:
        return await asyncio.to_thread(listen)
    except Exception as exc:  # only a help, never a reason to fail
        print(f"Jinn second ear: {type(exc).__name__}: {exc}", flush=True)
        return ""


def _same_words(one: str, two: str) -> bool:
    return re.findall(r"\w+", one.casefold()) == re.findall(r"\w+", two.casefold())


async def _online(request: web.Request) -> web.Response:
    """Does the online brain's key work (GET), look again, or take a new one (POST). The key itself is never sent back."""
    if request.method == "POST":
        body = await _read_object(request)
        if isinstance(key := body.get("key"), str) and key.strip():
            good, said = await online.renew(key[:400])
            return web.json_response(online.shown() | {"good": good, "said": said}, headers=_NO_STORE)
        await online.check()
    elif not online.STATE["state"]:
        await online.check()
    return web.json_response(online.shown() | {"said": online.SAYS.get(online.STATE["state"], ("", ""))[0]}, headers=_NO_STORE)


async def _gemini(request: web.Request) -> web.Response:
    """His free key for Google's Gemini: is there one, does it work (GET); a new one, look again, or away with it (POST)."""
    body = await _read_object(request) if request.method == "POST" else {}
    if isinstance(key := body.get("key"), str) and key.strip():
        good, said = await gemini.renew(key[:400])
        return web.json_response(gemini.shown() | {"good": good, "said": said}, headers=_NO_STORE)
    if body.get("forget") is True:
        gemini.forget()
    elif gemini.key() and (request.method == "POST" or not gemini.STATE["state"]):
        await gemini.check()
    return web.json_response(gemini.shown(), headers=_NO_STORE)


async def _store(request: web.Request) -> web.Response:
    """Models and parts: what is there (GET); fetch, stop or remove one (POST)."""
    if request.method == "POST":
        body = await _read_object(request)
        what = str(body.get("what", ""))[:120].strip()
        try:
            if body.get("do") == "fetch":
                store.begin(what)
            elif body.get("do") == "stop":
                store.stop(what)
            elif body.get("do") == "remove":
                await store.remove(what)
            else:
                return _error(400, "'do' must be fetch, stop or remove")
        except (ToolError, OSError, aiohttp.ClientError, asyncio.TimeoutError) as exc:
            return _error(503, str(exc) or "That did not work")
    return web.json_response(await store.shown(), headers=_NO_STORE)


async def _words(request: web.Request) -> web.Response:
    """His own words: what he says, and what it means."""
    if request.method == "POST":
        body = await _read_object(request)
        try:
            words.drop(str(body["drop"])) if "drop" in body else words.learn(str(body.get("said", "")), str(body.get("means", "")))
        except ValueError as exc:
            return _error(400, str(exc))
    return web.json_response({"words": words.rows()[::-1]}, headers=_NO_STORE)


async def _face(request: web.Request) -> web.StreamResponse:
    """Who is there: what is known (GET); look, learn, forget, or "it is me" (POST)."""
    if request.method == "GET":
        return web.json_response(FACE.shown(), headers=_NO_STORE)
    body = await _read_object(request)
    what = body.get("do")
    if what == "learn":
        out, emit = _event_stream(request)
        await out.prepare(request)
        steps = FACE.learn()
        try:
            async for step in steps:
                await emit(step)
        except (ToolError, OSError) as exc:
            await emit({"type": "end", "good": False, "say": str(exc)})
        except _ClientGone:
            return out
        finally:
            await steps.aclose()
        await out.write_eof()
        return out
    said = saw = ""
    if what == "look":
        before = FACE.who
        try:
            saw = await FACE.look(body.get("force") is True)
        except (ToolError, OSError) as exc:
            return web.json_response(FACE.shown() | {"error": str(exc)}, headers=_NO_STORE)
        bengali = body.get("language") == "bn"
        if saw == "other" and before != "guest":
            said = FACE.greeting(bengali)
        elif saw == "owner" and before == "guest":
            said = "এই যে আপনি। আবার আপনার কথা শুনছি।" if bengali else "There you are. I am all yours again."
    elif what == "me":
        FACE.me()
    elif what == "forget":
        FACE.forget()
    return web.json_response(FACE.shown() | {"saw": saw, "say": said}, headers=_NO_STORE)


async def _sounds(request: web.Request) -> web.Response:
    """Whether music plays, and turning it down while somebody talks."""
    if request.method == "POST":
        await media.duck((await _read_object(request)).get("low") is True)
    return web.json_response(await media.state(), headers=_NO_STORE)


async def _watch(request: web.Request) -> web.Response:
    """Looking along: on or off, and what Jinn noticed."""
    if request.method == "POST":
        body = await _read_object(request)
        WATCHER.start(str(body.get("language", "bn")), "") if body.get("on") is True else WATCHER.stop()
    if "small" in request.query:
        EYES.whole = request.query["small"] == "1"  # Jinn is only a bar over his work: then it reads all that he sees
    if request.query.get("here") == "1":
        study.LAST_USED[0] = time.monotonic()  # he moves in Jinn: the study steps aside
    tips, WATCHER.tips = WATCHER.tips, []
    news, play.NEWS[:] = [*play.NEWS, *FOLLOWER.offers], []
    FOLLOWER.offers = []
    return web.json_response({"on": WATCHER.on, "tips": tips, "news": news, "hands": HANDS.on, "follow": FOLLOWER.on, "agenda": AGENDA.rev, "eyes": EYES.on, "sees": EYES.seen.get("program", "") if EYES.on else ""}, headers=_NO_STORE)


async def _screen(request: web.Request) -> web.Response:
    """The page of Jinn's own window says what lies open in it, each time that changes."""
    onscreen.told(await _read_object(request))
    return web.json_response({}, headers=_NO_STORE)


async def _senses(request: web.Request) -> web.Response:
    """What stands between Jinn and his voice or his hands: a switch of Windows, or a part that is not here yet."""
    if request.method == "POST":
        kind = str((await _read_object(request)).get("open", ""))
        return web.json_response({"opened": await asyncio.to_thread(senses.show, kind)}, headers=_NO_STORE)

    def look() -> dict:
        parts = {p.id: p for p in store.PARTS if p.group in ("ears", "voice", "hands") and p.need}
        missing = [p for p in parts.values() if not store.there(p, set())]
        return {
            "microphone": senses.why("microphone"), "camera": senses.why("webcam"), "windows": place.WINDOWS,
            "ears": [p.name for p in missing if p.group == "ears"], "hands": [p.name for p in missing if p.group == "hands"],
            "voice": [p.name for p in missing if p.group == "voice"],
        }

    if request.query.get("report"):
        return web.json_response({"text": await asyncio.to_thread(lambda: health.report(look()))}, headers=_NO_STORE)
    return web.json_response(await asyncio.to_thread(look), headers=_NO_STORE)


async def _hands(request: web.Request) -> web.StreamResponse:
    """Hand control: on, off, or (GET) where the joints are, about twenty times a second, for his eyes."""
    if request.method == "POST":
        body = await _read_object(request)
        if "show" in body:  # he learns the signs and wants to see himself meanwhile
            HANDS.tell(f"show {300 if body['show'] is True else 0}")
            return web.json_response({"on": HANDS.on}, headers=_NO_STORE)
        if "learn" in body:  # measured in the training: how he himself makes a sign
            return web.json_response({"mine": hand_signs.learn(body["learn"] if isinstance(body["learn"], dict) else None)}, headers=_NO_STORE)
        if "page" in body:  # the room says whether throws are meant for it
            HANDS.page = body["page"] is True
            return web.json_response({"on": HANDS.on}, headers=_NO_STORE)
        try:
            await asyncio.to_thread(HANDS.start) if body.get("on") is True else HANDS.stop()
        except (ToolError, OSError) as exc:
            return _error(503, str(exc))
        return web.json_response({"on": HANDS.on}, headers=_NO_STORE)
    out, emit = _event_stream(request)
    await out.prepare(request)
    shown = -1
    try:
        while HANDS.on:
            view = dict(HANDS.view)
            if view.get("shots") == shown:  # every small picture goes out once
                view.pop("shot", None)
            shown = view.pop("shots", shown)
            await emit({"type": "hands", **view})
            await asyncio.sleep(0.033)
        await emit({"type": "end", "error": HANDS.error})
    except _ClientGone:
        return out
    await out.write_eof()
    return out


async def _growth(request: web.Request) -> web.Response:
    """How much Jinn has really learned: checked notes and its test results, never a guess."""
    grown = await asyncio.to_thread(study.growth)
    grown["school"] = school.shown(await brain._loaded())
    grown["studying"] = grown["studying"] or ("the school of the models" if school.running() else "")
    return web.json_response(grown, headers=_NO_STORE)


async def _space(request: web.Request) -> web.Response:
    """His folders and open windows, for the page; or one of those windows to the front."""
    if request.method == "POST":
        try:
            asked = await _read_object(request)
            if disk := asked.get("disk"):
                if disk not in [d["path"] for d in await asyncio.to_thread(machine.disks)]:
                    return _error(404, "That disk is not there any more")
                machine.open_with_default(str(disk))
                return web.Response(status=204)
            await space.to_front(str(asked.get("window", "")))
        except ToolError as exc:
            return _error(404, str(exc))
        return web.Response(status=204)
    return web.json_response({"folders": await asyncio.to_thread(space.folders), "windows": await space.windows(), "disks": await asyncio.to_thread(machine.disks), "computer": {k: v for k, v in (await asyncio.to_thread(hardware.shown)).items() if k in ("system", "processor", "memory", "graphics")}}, headers=_NO_STORE)


async def _file(request: web.Request) -> web.Response:
    """A card in front of him: its picture (GET), or what he does with it. Only files that were shown in this talk."""
    brain_ = request.app[_STATE].brain
    try:
        if request.method == "GET":
            files = brain_.session(str(request.query.get("session", ""))[:64]).files
            number, large = int(request.query.get("n", 0)), request.query.get("large") == "1"
            kind = space.face(files.path(f"file {number}"))
            if request.query.get("count"):
                return web.Response(text=str(await asyncio.to_thread(space.pages, files, number)), headers=_NO_STORE)
            if large and "page" not in request.query:
                try:
                    path, type_ = space.whole(files, number)
                except ToolError:
                    pass
                else:  # a page of his is looked at without running: no scripts, nothing from the internet
                    # One that Jinn made itself moves, as it was made to; it still reaches nothing on this computer or outside but its typefaces.
                    own = tools.own_page(files, path)
                    shut = _ALONE if own else {"Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:"} if type_ == "text/html" else {}
                    if own and path.stat().st_size < 4_000_000:
                        from jinn import front

                        return web.Response(text=await asyncio.to_thread(front.standing_alone, path), headers={**_NO_STORE, **shut, "Content-Type": "text/html; charset=utf-8"})
                    return web.FileResponse(path, headers={**_NO_STORE, **shut, "Content-Type": type_ + ("; charset=utf-8" if shut else "")})
            if kind == "text":
                return web.Response(text=await asyncio.to_thread(space.first_lines, files, number, large), headers=_NO_STORE)
            return web.Response(body=await asyncio.to_thread(space.thumbnail, files, number, large, max(1, int(request.query.get("page", 1)))), content_type="image/webp", headers=_NO_STORE)
        body = await _read_object(request)
        files = brain_.session(_session_name(body)).files
        if folder := body.get("folder"):
            at = files.path(str(folder))
            inside = "" if at == files.home else at.relative_to(files.home).as_posix()
            return web.json_response({"cards": await space.lay_out(files, str(folder)), "path": inside, "full": str(at), "places": [{"name": f["name"], "files": f["files"] + sum(d["files"] for d in f["folders"])} for f in await asyncio.to_thread(space.folders)]}, headers=_NO_STORE)
        if body.get("do") == "card":  # something that was made for him, laid before him again
            from jinn import front

            path = next((m["path"] for m in front.made(400) if m["path"] == str(body.get("path"))), "")
            if not path:
                raise ToolError("That file is not there any more")
            return web.json_response({"card": tools.card(files, Path(path))}, headers=_NO_STORE)
        what, name = body.get("do"), f"file {int(body.get('n', 0))}"
        if what == "open":
            await brain.desk.open_file(files, name, "program")
        elif what == "folder":
            await brain.desk.open_folder(files, files.show(files.path(name).parent))
        elif what == "outside":
            await brain.desk.open_folder(files, str(body.get("path", "home")), "file manager")
        elif what == "keep":
            files.held = files.path(name)
        elif what == "drop":
            files.held = None
        else:
            return _error(400, "'do' must be open, folder, keep or drop")
    except (ToolError, OSError, ValueError) as exc:
        return _error(404, str(exc))
    return web.json_response({"ok": True}, headers=_NO_STORE)


async def _look(request: web.Request) -> web.Response:
    """The page says after a change of its own design that it runs, or what went wrong."""
    redesign.alive(str((await _read_object(request)).get("error") or ""))
    return web.Response(status=204)


async def _thing(request: web.Request) -> web.StreamResponse:
    """An open 3D model that lies on the laptop, for the workbench; or (POST) another one of the same thing."""
    if request.method == "POST":
        body = await _read_object(request)
        thing = str(body.get("thing", ""))[:90]
        try:
            real = await things.another(thing, str(body.get("after", ""))[:40])
        except (ToolError, OSError, aiohttp.ClientError, asyncio.TimeoutError) as exc:
            return _error(503, str(exc) or "The library could not be reached")
        if real is None:
            return _error(404, "There is no other model of this in the library")
        return web.json_response(things.on_bench(real, thing), headers=_NO_STORE)
    try:
        if number := request.query.get("made"):
            return web.FileResponse(sculpt.made(str(number)), headers={"Content-Type": "model/gltf-binary", "Cache-Control": "max-age=86400"})
        return web.FileResponse(things.model(str(request.query.get("id", ""))), headers={"Content-Type": "model/gltf-binary", "Cache-Control": "max-age=86400"})
    except ToolError as exc:
        return _error(404, str(exc))


async def _sculpt(request: web.Request) -> web.StreamResponse:
    """From a picture to a thing on the workbench. He chose the way, and with it whether the picture leaves the laptop."""
    if request.method == "GET":
        return web.json_response({"made": await asyncio.to_thread(sculpt.lately), "token": bool(sculpt.token())}, headers=_NO_STORE)
    body = await _read_object(request)
    out, emit = _event_stream(request)
    try:
        if number := body.get("n"):
            files = request.app[_STATE].brain.session(_session_name(body)).files
            path = files.path(f"file {int(number)}")
            picture, name = await asyncio.to_thread(path.read_bytes), path.stem
        else:
            picture, name = base64.b64decode(str(body.get("picture", "")).partition(",")[2], validate=True), str(body.get("name", ""))[:60]
        if not picture:
            raise ToolError("There is no picture")
    except (ToolError, OSError, ValueError) as exc:
        return _error(400, str(exc))
    await out.prepare(request)
    try:
        async for step in sculpt.work(str(body.get("way", "")), picture, name, online=body.get("online") is True):
            await emit(step)
    except (ToolError, aiohttp.ClientError, asyncio.TimeoutError, OSError) as exc:
        with contextlib.suppress(_ClientGone):
            await emit({"error": str(exc) or "The line was cut. Try it again"})
    except _ClientGone:
        return out
    await out.write_eof()
    return out


async def _outside(request: web.Request) -> web.Response:
    """A link that he wants in the browser he uses otherwise."""
    try:
        machine.open_with_default(check_url(str((await _read_object(request)).get("url", ""))))
    except (ToolError, OSError) as exc:
        return _error(400, str(exc))
    return web.Response(status=204)


async def _report(request: web.Request) -> web.Response:
    """What was learned, day by day."""
    return web.json_response(await asyncio.to_thread(study.report), headers=_NO_STORE)


async def _manual(request: web.Request) -> web.Response:
    """How Jinn is used, as Jinn itself knows it."""
    text = (Path(space.__file__).parent / "skills" / "9-manual.md").read_text("utf-8")
    return web.Response(text=text.split("---", 2)[-1].strip(), headers=_NO_STORE)


async def _school(request: web.Request) -> web.Response:
    """The lessons the models give each other: begin, end, or what happened since a number."""
    if request.method == "POST":
        if (await _read_object(request)).get("on") is not True:
            return web.json_response({"said": school.stop()}, headers=_NO_STORE)
        if not brain.nvidia_key():
            return _error(503, "The online teacher needs its key")
        if brain.free_memory() < 3.4 and not await brain._loaded():
            return _error(503, "The laptop's memory is nearly full. Close a large program first")
        return web.json_response({"said": school.start()}, headers=_NO_STORE)
    try:
        after = int(request.query.get("after") or 0)
    except ValueError:
        after = 0
    said = {"events": [e for e in school.EVENTS if e["at"] > after], "studying": school.running()}
    if request.query.get("lately"):
        said["lately"] = await asyncio.to_thread(school.lately)
    return web.json_response(said, headers=_NO_STORE)


async def _live(request: web.Request) -> web.StreamResponse:
    from jinn import live

    return await live.serve(request, request.app[_STATE].brain)


async def _tunnel(request: web.Request) -> web.Response:
    """What the Claude app may read here, and lay down (tunnel.py)."""
    from jinn import judge

    if request.method == "GET":
        return web.json_response({"cards": await asyncio.to_thread(judge.stuck)}, headers=_NO_STORE)
    told = await _read_object(request)
    if question := str(told.get("question", "")).strip():
        return web.json_response({"ok": True}) if judge.put_question(question, str(told.get("idea", ""))) else _error(409, "This question is there already, or too many wait for him")
    if len(idea := str(told.get("idea", "")).strip()) < 4:
        return _error(400, "The idea is empty")
    try:
        judge.leave_idea(str(told.get("id", "")), idea)
    except KeyError:
        return _error(404, "This card is not there any more")
    return web.json_response({"ok": True})


async def _helpers(request: web.Request) -> web.Response:
    """n8n and OmniRoute on this computer: are they there, and set one up when he presses the button."""
    from jinn import n8n, omni

    if request.method == "POST" and (await _read_object(request)).get("set_up") == "omniroute":
        global _setting_up
        if _setting_up is None or _setting_up.done():
            _setting_up = asyncio.create_task(omni.set_up())
    works, now = await asyncio.gather(n8n.alive(), omni.look())
    said = ""
    if _setting_up is not None:
        said = "Being fetched and started. That can take ten minutes" if not _setting_up.done() else str(_setting_up.exception() or "") if not _setting_up.cancelled() else ""
    return web.json_response({"n8n": {"works": works, "url": n8n.URL}, "omniroute": {"state": now["state"], "models": len(now["models"]), "url": omni.URL, "file": str(omni.FILE), "said": said}}, headers=_NO_STORE)


_setting_up: asyncio.Task | None = None


async def _lu(request: web.Request) -> web.Response:
    """LU's room: its tasks, what it does now, what it learned, and his word to it."""
    from jinn import lu

    if request.method == "POST":
        body = await _read_object(request)
        try:
            if "forget" in body:
                lu._write("rules.json", [r for r in lu._read("rules.json", []) if r["id"] != body["forget"]])
            else:
                await lu.lu(request.app[_STATE].brain.session("lu").files, str(body.get("do", "task")), str(body.get("what", ""))[:3000], str(body.get("when", ""))[:120])
        except ToolError as exc:
            return _error(400, str(exc))
    return web.json_response(await asyncio.to_thread(lu.shown), headers=_NO_STORE)


async def _claude(request: web.Request) -> web.Response:
    """His Claude account for "Ask Claude" (claude_link.py), and the Claude app on this computer (tunnel.py). Both only when he presses a button."""
    from jinn import claude_link, tunnel

    if request.method == "GET":
        return web.json_response(await asyncio.to_thread(tunnel.state) | {"account": await claude_link.state()}, headers=_NO_STORE)
    asked = await _read_object(request)
    try:
        if asked.get("login") is True:
            await claude_link.login()
            return web.json_response({"account": await claude_link.state()}, headers=_NO_STORE)
        if asked.get("logout") is True:
            await claude_link.logout()
            return web.json_response({"account": await claude_link.state(True)}, headers=_NO_STORE)
        return web.json_response(await asyncio.to_thread(tunnel.connect, asked.get("on") is not False))
    except (ValueError, OSError) as exc:
        return _error(409, str(exc))


async def _judge(request: web.Request) -> web.Response:
    """What waits for his verdict, and his verdict."""
    from jinn import judge

    if request.method == "GET":
        return web.json_response(await asyncio.to_thread(judge.shown), headers=_NO_STORE)
    asked, learning = await _read_object(request), request.app[_STATE].brain.learning
    try:
        if asked.get("claude") and asked.get("send") is True:
            return web.json_response({"idea": await judge.claude_answers(str(asked.get("id", "")))}, headers=_NO_STORE)
        if asked.get("claude"):
            return web.json_response({"text": judge.ask_claude(str(asked.get("id", "")))}, headers=_NO_STORE)
        if asked.get("more"):
            count = await judge.unsure(learning, 3)
            if brain.nvidia_key():
                count += await judge.think_up(3)
            return web.json_response({"count": count}, headers=_NO_STORE)
        said = await judge.decide(str(asked.get("id", "")), learning, tool=asked.get("tool"), who=str(asked.get("who", "")), ok=asked.get("ok") if isinstance(asked.get("ok"), bool) else None, right=str(asked.get("right", "")), share=asked.get("share") is True, skip=asked.get("skip") is True, own=str(asked.get("own", "")))
    except KeyError:
        return _error(404, "This card is not there any more")
    except (ValueError, brain.BrainError) as exc:
        return _error(503, str(exc))
    return web.json_response(said, headers=_NO_STORE)


async def _note(request: web.Request) -> web.Response:
    """The text of one light in the mind. Numbered like the lights: the last seven hundred notes."""
    NOTES.load()
    newest = NOTES.notes[-700:]
    try:
        note = newest[int(request.query.get("n", -1))]
    except (ValueError, IndexError):
        return _error(404, "there is no such note")
    return web.json_response({"text": f"{note['text'][:420]}", "source": note.get("source", "")}, headers=_NO_STORE)


async def _history(request: web.Request) -> web.Response:
    """What was said before, newest last: a page of it, or everything about a word."""
    try:
        before = float(request.query.get("before") or 0)
    except ValueError:
        return _error(400, "'before' must be a time")
    learning = request.app[_STATE].brain.learning
    return web.json_response(await asyncio.to_thread(learning.history, before, request.query.get("find", "")[:200]), headers=_NO_STORE)


async def _desk(request: web.Request) -> web.Response:
    """The first page of the desk; with ?find= his files by their names, for the @ in the writing box."""
    from jinn import front

    if request.query.get("code"):
        return web.json_response({"projects": await asyncio.to_thread(front.programs)}, headers=_NO_STORE)
    return web.json_response(await front.shown(request.query.get("find")), headers=_NO_STORE)


async def _addons(request: web.Request) -> web.Response:
    """Plugins and connections, as he sees them: the list (GET); on, off, away, tried, or a key put in (POST)."""
    from jinn import addons

    if request.method == "POST":
        try:
            body = await _read_object(request)
            await addons.change(str(body.get("do", "")), str(body.get("name", "")), body.get("value"))
        except (ValueError, tools.ToolError) as exc:
            return _error(400, str(exc))
    return web.json_response(await asyncio.to_thread(addons.seen), headers=_NO_STORE)


async def _room(request: web.Request) -> web.Response:
    """The talks of the learning room: the list, or one of them (GET); its title, level, pin, or put away (POST)."""
    try:
        if request.method == "POST":
            body = await _read_object(request)
            id_, do = str(body.get("id", "")), str(body.get("do", ""))
            if do == "set project":
                value = body.get("value") or {}
                await asyncio.to_thread(tutor.set_project, str(value.get("name", "")), value.get("about"), bool(value.get("gone")), str(value.get("rename") or ""))
                return web.json_response({"projects": tutor.projects()}, headers=_NO_STORE)
            if do in ("here", "main"):  # this talk is the open one now: what is said in Live belongs to it
                request.app[_STATE].brain.session(f"room-{id_}" if do == "here" and tutor.is_room(f"room-{id_}") else _session_name({"session": id_}))
                return web.json_response({"ok": True}, headers=_NO_STORE)
            if do == "forget":
                await asyncio.to_thread(tutor.forget, str(body.get("value") or ""))
                return web.json_response({"notes": tutor.notes()}, headers=_NO_STORE)
            if do == "undelete":
                return web.json_response(tutor.seen(await asyncio.to_thread(tutor.bring_back, id_)), headers=_NO_STORE)
            done = await asyncio.to_thread(tutor.change, id_, do, body.get("value"))
            if do == "cut":  # what was cut away is forgotten by the brain too
                request.app[_STATE].brain.sessions.pop(f"room-{id_}", None)
            if "file" in done:
                return web.json_response({"file": done["file"]}, headers=_NO_STORE)
            if "gone" in done:
                request.app[_STATE].brain.sessions.pop(f"room-{id_}", None)
                return web.json_response(done, headers=_NO_STORE)
            return web.json_response(tutor.seen(done), headers=_NO_STORE)
        if id_ := request.query.get("id", ""):
            return web.json_response(tutor.seen(t) if tutor.is_room(f"room-{id_}") and (t := await asyncio.to_thread(tutor.get, id_)) else None, headers=_NO_STORE)
        if not request.query.get("find"):
            brain._waking.add(ahead := asyncio.create_task(tutor.look_ahead(request.query.get("lang") != "en")))  # ready the next time he comes in
            ahead.add_done_callback(brain._waking.discard)
        levels = [{"id": k, "en": v[0], "bn": v[1]} for k, v in tutor.LEVELS.items()]
        return web.json_response({"rows": await asyncio.to_thread(tutor.rows, request.query.get("find", "")[:200]), "levels": levels, "projects": tutor.projects(), "notes": tutor.notes(), "due": len(await asyncio.to_thread(tutor.due)), "next": tutor.ahead()}, headers=_NO_STORE)
    except (ValueError, tools.ToolError) as exc:
        return _error(400, str(exc))


async def _learned(request: web.Request) -> web.Response:
    """The lessons that came from him, which he can take back, and the plain count of today."""
    learning = request.app[_STATE].brain.learning
    if request.method == "POST":
        learning.drop(str((await _read_object(request)).get("drop", "")))
    lessons = [{key: lesson.get(key, "") for key in ("id", "question", "answer")} for lesson in reversed(learning.lessons.values())]
    rows = review.judged(review.turns(learning, 16))
    bad, good = (sum(kind == wanted for _, kind, _ in rows) for wanted in ("bad", "good"))
    today = f"In the last hours: {len(rows)} answers. You were not content with {bad} of them and praised {good}." if rows else "Nothing was asked in the last hours."
    return web.json_response({"lessons": lessons, "waiting": await asyncio.to_thread(study.waiting), "today": today}, headers=_NO_STORE)


async def _settings(request: web.Request) -> web.Response:
    if request.method == "POST":
        body = await _read_object(request)
        try:
            SETTINGS.set(str(body.get("name")), body.get("value"))
            if body.get("name") == "eyes":
                EYES.follow()  # at once: on 28 Dec 2026 the button only changed the setting, and the eyes stayed as they were
            if body.get("name") == "follow":
                FOLLOWER.follow()
        except (ValueError, TypeError) as exc:
            return _error(400, str(exc))
    return web.json_response(SETTINGS.all(), headers=_NO_STORE)


async def _ready(request: web.Request) -> web.Response:
    """The first start, step by step: how far it is (GET); leave a step out, the microphone was heard, or ask the brains (POST)."""
    from jinn import ready

    if request.method == "POST":
        body = await _read_object(request)
        if body.get("brains") is True:
            return web.json_response({"brains": await ready.brains()}, headers=_NO_STORE)
        if isinstance(body.get("skip"), str) and body["skip"] in ready.ORDER:
            ready._keep(skipped=sorted({*ready._kept().get("skipped", []), body["skip"]}))
        if body.get("mic"):
            ready._keep(mic=str(body["mic"])[:80])
        if isinstance(body.get("tested"), dict):
            ready._keep(tested={k: v is True for k, v in list(body["tested"].items())[:8]} | {"at": int(time.time())})
    ready.STATE["on"] = time.monotonic()
    return web.json_response(await ready.look(), headers=_NO_STORE)


async def _agenda(request: web.Request) -> web.Response:
    """What lies ahead (GET), and his presses on it (POST)."""
    from jinn import agenda

    which = ""
    if request.method == "POST":
        body = await _read_object(request)
        what, which = str(body.get("do", "")), str(body.get("id", ""))
        if what == "rang":  # the page rings, so the desktop need not
            AGENDA.beat(), AGENDA.told.add(which)
        elif what in ("done", "removed"):
            AGENDA.end(which, what)
        elif what == "later":
            AGENDA.later(which, max(1.0, min(1440.0, float(body.get("minutes", 5)))))
        elif what == "more":
            AGENDA.more(which, max(1.0, min(1440.0, float(body.get("minutes", 5)))))
        elif what == "begin":
            row = next((r for r in AGENDA.rows() if r["id"] == which), None)
            if row is None or not (row.get("span") or body.get("minutes")):
                return _error(400, "How long?")
            if body.get("minutes"):
                row = AGENDA.change(which, span=max(60.0, min(43200.0, 60 * float(body["minutes"])))) or row
            agenda._begun(row)
        elif what == "edit":
            try:
                AGENDA.edit(which, text=str(body["text"]) if body.get("text") else None, when_=str(body["when"]) if body.get("when") else None, group=str(body.get("group", "")))
            except ToolError as exc:
                return _error(400, str(exc))
        elif what == "add":
            text, made = " ".join(str(body.get("text", "")).split()), None
            if text:
                found = agenda.when(text)
                late = not found.at or found.at <= datetime.now()
                made = AGENDA.add("task" if late else "reminder", text if late else agenda._bare(found.rest) or text, None if late else found.at, "" if late else found.repeat)
                which = made["id"]
                if body.get("group") and agenda.groups.of(made) != body["group"]:
                    AGENDA.edit(which, group=str(body["group"]))
        elif what == "drop":
            rows = AGENDA.rows()
            if agenda.groups.drop(which, rows):
                AGENDA.save(rows)
        elif what == "part":
            AGENDA.change(which, part=max(0, min(100, int(body.get("part", 0)))))
        elif what == "timer":
            made = AGENDA.add("timer", "", datetime.now() + timedelta(minutes=max(1.0, min(600.0, float(body.get("minutes", 5))))))
            which = made["id"]
        else:
            return _error(400, "unknown")
    return web.json_response({"id": which, "rows": [agenda.shown(r) for r in AGENDA.open()], "groups": agenda.groups.names(), "rev": AGENDA.rev}, headers=_NO_STORE)


async def _bar(request: web.Request) -> web.Response:
    """He has taken the small bar with the mouse: when he lets go it settles at the nearest edge."""
    from jinn import bar

    try:
        body = await _read_object(request)
        region, screen = [float(v) for v in body["region"]][:4], [max(1.0, float(v)) for v in body["screen"]][:2]
        return web.json_response({"spot": await bar.settle(region, screen) if len(region) == 4 and len(screen) == 2 else ""}, headers=_NO_STORE)
    except (KeyError, TypeError, ValueError):
        return _error(400, "where?")
    except brain.ToolError:
        return web.json_response({"spot": ""}, headers=_NO_STORE)  # this desktop does not tell where windows lie: it stays where he put it


# A page that Jinn made runs its scripts, and reaches nothing on this computer or outside but its typefaces.
_ALONE = {"Content-Security-Policy": "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src data: https://fonts.gstatic.com; img-src data: blob:; media-src data: blob:; form-action 'none'"}


async def _coder_page(request: web.Request) -> web.Response:
    """A page of the program that Edith works on, as it would be: also before it is in his project."""
    from jinn import coder, front

    work = coder.STATE["work"]
    root = (work.root if work.state == "in" else work.copy).resolve() if work and work.id == request.query.get("work") else None
    path = (root / request.query.get("path", "")).resolve() if root else None
    if not path or root not in path.parents or path.suffix.lower() not in (".html", ".htm") or not path.is_file():
        return _error(404, "That page is not there")
    return web.Response(text=await asyncio.to_thread(front.standing_alone, path), headers={**_NO_STORE, **_ALONE, "Content-Type": "text/html; charset=utf-8"})


async def _coder(request: web.Request) -> web.Response:
    """The coding agent: what it does and what it would change (GET), and his presses (POST)."""
    from jinn import coder

    await asyncio.to_thread(coder.wake)
    work = coder.STATE["work"]
    if request.method == "POST":
        body = await _read_object(request)
        what = str(body.get("do", ""))
        files = request.app[_STATE].brain.session("coder").files
        try:
            if what == "apply" and work and work.mode == "do":
                if work.state == "working":
                    raise coder.ToolError("It is still working")
                without = {str(k): {int(n) for n in v} for k, v in (body.get("without") or {}).items() if isinstance(v, list)}
                told = await asyncio.to_thread(work.put_in, without, {str(x) for x in body.get("leave") or []})
                if told["not"] and not told["in"]:
                    raise coder.ToolError(f"Not put in, because you changed it meanwhile: {', '.join(told['not'])}")
            elif what in ("apply", "say", "stop", "discard", "undo"):
                await coder.code_control(files, what, str(body.get("words", ""))[:2000])
            else:
                return _error(400, "unknown")
        except (coder.ToolError, ValueError, TypeError) as exc:
            return web.json_response({"error": str(exc)}, headers=_NO_STORE)
        work = coder.STATE["work"]
    undo = (coder.KEPT / "undo").is_dir() and any(not p.name.startswith("_") for p in (coder.KEPT / "undo").iterdir())
    return web.json_response({"work": await asyncio.to_thread(work.shown) if work else None, "undo": undo}, headers=_NO_STORE)


async def _keys(request: web.Request) -> web.Response:
    """KDE's own page for shortcuts. He sets the key there himself."""
    machine.open_with_default("ms-settings:easeofaccess-keyboard") if place.WINDOWS else machine.launch("systemsettings", "kcm_keys")
    return web.Response(status=204)


async def _memory(request: web.Request) -> web.Response:
    """What Jinn remembers, for Saif to see and to delete."""
    if request.method == "POST":
        body = await _read_object(request)
        brain.MEMORY.drop(str(body.get("forget", "")))
    from jinn.tending import KEEPER

    rows = brain.MEMORY.facts()[::-1]
    about = {f["fact"]: {"branch": f.get("branch", ""), "from": "" if f.get("source", "he said it") == "he said it" else f"You said on {time.strftime('%d %b', time.localtime(f['time']))}: “{f.get('proof', '')}”"} for f in rows}
    state = KEEPER.state()
    return web.json_response({"facts": [f["fact"] for f in rows], "about": about, "found": state.get("found"), "days": len(brain.MEMORY.days())}, headers=_NO_STORE)


async def _vitals(request: web.Request) -> web.Response:
    """The laptop's pulse, for the panel."""
    return web.json_response(await asyncio.to_thread(vitals), headers=_NO_STORE)


async def _net(request: web.Request) -> web.Response:
    """Whether the internet is there. It answers when something changes, so the page knows it at once and asks seldom."""
    from jinn import net

    seen = request.query.get("seen", "")
    return web.json_response(await net.told(int(seen) if seen.isdigit() else -1), headers=_NO_STORE)


async def _confirm(request: web.Request) -> web.Response:
    body = await _read_object(request)
    if body.get("forget") is True:
        await asyncio.to_thread(tools.allow_always, "")
        return web.Response(status=204)
    answer = request.app[_STATE].questions.get(body.get("id"))
    if answer is None or answer.done():
        return _error(404, "that question is no longer open")
    if not isinstance(body.get("allow"), bool):  # neither yes nor no: the question stays open, it is never taken for a no
        return _error(400, "'allow' must be true or false")
    if body.get("allow") is True and HANDS.clicked():
        return _error(409, "A hand gesture cannot say yes. Use the mouse, or say it")
    answer.set_result("always" if body["allow"] and body.get("always") is True else body["allow"])
    return web.Response(status=204)


async def _pace(request: web.Request) -> web.Response:
    """How long he waited for the first sound. Three numbers and the hour, nothing of what was said."""
    body = await _read_object(request)
    row = {k: body[k] for k in ("heard", "first", "sound") if isinstance(body.get(k), int) and 0 <= body[k] < 600_000}
    if len(row) == 3:
        file = request.app[_STATE].brain.learning.folder / "pace.jsonl"
        await asyncio.to_thread(lambda: (file.parent.mkdir(parents=True, exist_ok=True), file.open("a", encoding="utf-8").write(json.dumps({"time": int(time.time()), **row}) + "\n")))
    return web.Response(status=204)


async def _feedback(request: web.Request) -> web.Response:
    body = await _read_object(request)
    correction = body.get("correction") or ""
    if isinstance(correction, str) and 0 < len(correction) <= MAX_TEXT:
        from jinn import judge

        correction, _ = await judge.in_script(correction)
    if not isinstance(body.get("good"), bool) or not isinstance(correction, str) or len(correction) > MAX_TEXT:
        return _error(400, "'good' must be true or false")
    try:
        learned = await asyncio.to_thread(
            request.app[_STATE].brain.learning.feedback, str(body.get("turn")), body["good"], correction
        )
    except KeyError:
        return _error(404, "that answer is no longer in memory")
    return web.json_response({"learned": learned}, headers=_NO_STORE)


async def _wake(request: web.Request) -> web.Response:
    """He chose a model on the laptop: bring it into memory now, not at his first question."""
    name = brain.choose(str((await _read_object(request)).get("model")), "").get("local_model") or brain.MODEL
    return web.json_response({"awake": await brain.wake(name)}, headers=_NO_STORE)


async def _terminal(request: web.Request) -> web.StreamResponse:
    """Run a command Saif typed himself in the terminal window."""
    try:
        body, command = await _read_text(request)
        session = _session_name(body)
    except ValueError as exc:
        return _error(400, str(exc))
    folders = request.app[_STATE].folders
    out, emit = _event_stream(request)
    await out.prepare(request)
    run = shell(command, folders.get(session, Path.home()), seconds=1800)
    try:
        async for event in run:
            if event[0] == "out":
                await emit({"type": "out", "text": event[1]})
            else:
                folders[session] = event[2]
                shown = str(event[2]).replace(str(Path.home()), "~", 1)
                await emit({"type": "end", "code": event[1], "folder": shown})
    except _ClientGone:
        return out
    finally:
        await run.aclose()
    await out.write_eof()
    return out


def _wav(audio: np.ndarray, rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes((np.clip(audio, -1.0, 1.0) * 32767).astype("<i2").tobytes())
    return buffer.getvalue()


_SAID_WHY: set[str] = set()


def _speech_wav(synthesize: Callable[..., dict] | None, text: str, voice: str = "", english: str = "") -> tuple[bytes, str]:
    language = brain.detect_language(text)
    synthesize = synthesize or _voice_for(language, voice, english)
    parts = [synthesize(chunk, language=language, connectivity="OFFLINE_ONLY") for chunk in split_for_speech(text)]
    audio = np.concatenate([np.asarray(p["audio"], dtype=np.float32).reshape(-1) for p in parts])
    if audio.size == 0:
        raise RuntimeError("the voice engine returned no audio")
    audio = trim_silence(audio, int(parts[0]["sample_rate"]))
    return _wav(audio, int(parts[0]["sample_rate"])), str(parts[0].get("backend", "unknown"))


def _voice_for(language: str, voice: str, english: str) -> Callable[..., dict]:
    """The voice he chose. When it cannot speak another one does: an answer that is heard is better than a message."""
    if language == "bn":
        if voice == "swara" and (place.DATA / "models/tiny-swara/tiny_voca").is_dir():
            from jinn.speech import swara

            return lambda chunk, **_: swara.synthesize(chunk)
        if piper_bn.installed():
            return lambda chunk, **_: piper_bn.synthesize(chunk, voice or "nodi")
        raise RuntimeError("My Bangla voice is not installed yet. Open Settings, then “Models and set-up”")
    if not (why := english_voice.problem()):
        return lambda chunk, **_: english_voice.synthesize(chunk, english)
    if why not in _SAID_WHY:
        _SAID_WHY.add(why)
        print(f"Jinn's English voice: {why}", flush=True)
    if piper_bn.installed():  # it was trained on top of an English voice
        return lambda chunk, **_: piper_bn.synthesize(chunk, voice or "nodi")
    raise RuntimeError(f"My English voice cannot speak: {why}. " + ("It is not installed yet. Open Settings, then “Models and set-up”" if "not here" in why else "Copy the report in Settings, This laptop"))


async def _speak(request: web.Request) -> web.Response:
    try:
        body, text = await _read_text(request)
    except ValueError as exc:
        return _error(400, str(exc))
    voice, english = str(body.get("voice", "")), str(body.get("english", ""))
    text = clean_for_speech(text)
    if not text:
        return _error(400, "nothing to say")
    state = request.app[_STATE]
    if state.synthesize is None and body.get("here") is not True and (sound := await READER.read(text)):
        wav = _wav(trim_silence(np.frombuffer(sound, np.int16).astype(np.float32) / 32768, reader.RATE), reader.RATE)
        return web.Response(body=wav, content_type="audio/wav", headers={**_NO_STORE, "X-Jinn-Voice": "online"})
    try:
        async with state.speech_lock:
            if _gone(request):  # he said "stop" before it was its turn
                return _error(410, "no longer wanted")
            ears.WANTED.set(lambda: not _gone(request))
            wav, voice = await asyncio.to_thread(_speech_wav, state.synthesize, text, voice, english)
    except Exception as exc:  # any voice failure must reach the page, not kill the chat
        return _error(500, f"{type(exc).__name__}: {exc}")
    why = READER.why if state.synthesize is None and body.get("here") is not True and READER.why not in ("he turned it off", "no key") else ""
    return web.Response(body=wav, content_type="audio/wav", headers={**_NO_STORE, "X-Jinn-Voice": voice, **({"X-Jinn-Why": re.sub(r"[^ -~]", "", why)[:120]} if why else {})})


@functools.lru_cache(maxsize=2)
def _whisper(name: str) -> Any:
    from faster_whisper import WhisperModel  # heavy: only when the microphone is used

    return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=hardware.threads("voice"), local_files_only=True)


def voice_seconds(audio: np.ndarray) -> float:
    """How much of a 16 kHz recording is a person talking, not a knock, a click or rustling."""
    return sum(part["end"] - part["start"] for part in _voice_parts(audio)) / 16000


def only_talk(audio: np.ndarray) -> tuple[np.ndarray, str]:
    """The recording without coughs, and whether somebody talks in it: "talk", "doubt" or "nothing"."""
    parts = _voice_parts(audio)
    if sum(part["end"] - part["start"] for part in parts) < MIN_VOICE * 16000:
        return audio, "nothing"
    return ears.without_coughs(audio, parts)


def _voice_parts(audio: np.ndarray) -> list[dict]:
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    options = VadOptions(threshold=0.6, min_speech_duration_ms=100, min_silence_duration_ms=100, speech_pad_ms=0)
    return get_speech_timestamps(audio, options)


def near(audio: np.ndarray) -> np.ndarray:
    """A quiet voice as if he sat close by: the hum below every voice goes, and the rest becomes as loud as the ears like it."""
    spectrum = np.fft.rfft(audio)
    low = np.fft.rfftfreq(audio.size, 1 / 16000)
    spectrum *= np.clip((low - 60) / 40, 0, 1)
    audio = np.fft.irfft(spectrum, audio.size).astype(np.float32)
    loud = float(np.percentile(np.abs(audio), 99.5))
    return np.clip(audio * min(14.0, max(1.0, 0.5 / max(loud, 1e-4))), -1, 1)


def decoded(recording: bytes) -> np.ndarray:
    """Any recording as 16 kHz mono. Not with faster_whisper's own reader: it calls PyAV with a word that PyAV 19 no longer
    knows. On the laptop Jinn was made on that library had been mended by hand, so nobody saw it, and on Windows Jinn
    heard nothing at all (28 Dec 2026)."""
    try:
        return _sound(recording)  # what the page sends: nothing to convert
    except ValueError:
        pass
    import av

    pieces = []
    with av.open(io.BytesIO(recording), mode="r") as film:
        turner = av.AudioResampler(format="s16", layout="mono", rate=16000)
        for frame in film.decode(audio=0):
            pieces += [part.to_ndarray().reshape(-1) for part in turner.resample(frame)]
        pieces += [part.to_ndarray().reshape(-1) for part in turner.resample(None)]
    return np.concatenate(pieces).astype(np.float32) / 32768 if pieces else np.zeros(0, np.float32)


def _transcribe(recording: bytes, language: str) -> str:
    audio = decoded(recording)
    if audio.size > MAX_AUDIO_SECONDS * 16000:
        raise ValueError(f"the recording is longer than {MAX_AUDIO_SECONDS} seconds")
    # Whisper invents words for silence and noise, so do not ask it about a recording without a voice.
    if audio.size < 16000 * 0.3 or float(np.abs(audio).max()) < 0.004:
        return ""
    audio = near(audio)
    audio, left = only_talk(audio)
    # In doubt the English ear decides: on coughs it hears nothing at all, on his voice always something.
    if left == "nothing" or left == "doubt" and ears.installed() and not re.sub(r"(?i)\b(?:uh+|um+|m+-?hm+|mm+|hm+|ah+|oh)\b|\W", "", ears.only_words(audio)):
        return ""
    if ears.installed():
        if language != "both" and (text := _hear_long(audio, language)):
            return text
        if language == "both":  # a single yes or no is too short to tell the language
            return " | ".join(ears.hear(audio, code)[0] for code in ("bn", "en"))
        return ""
    if language == "both":  # a single yes or no is too short to tell the language
        return " | ".join(_transcribe_short(_whisper(name), audio, code) for name, code in ((HEAR_BN, "bn"), (HEAR_EN, "en")))
    if language.startswith("auto"):
        language = _spoken_language(audio, before=language[5:])
    whisper = _whisper(HEAR_BN if language == "bn" else HEAR_EN)
    if audio.size > 25 * 16000:
        segments, _ = whisper.transcribe(
            audio, language=language, beam_size=1, temperature=0.0, condition_on_previous_text=False, without_timestamps=True
        )
        return " ".join(segment.text.strip() for segment in segments).strip()
    # A single short word is sometimes missed at first; a little more silence before it helps.
    return _transcribe_short(whisper, audio, language) or _transcribe_short(whisper, np.pad(audio, (6400, 0)), language)


# Names the model writes as something more common. Only what Saif would hardly ever mean.
_MEANT = [(re.compile(r"(?i)\bbangalore\b"), "Bangla"), (re.compile(r"(?i)\bjin\b"), "Jinn"), (re.compile(r"(?i)^((?:hey|hi|hello|ok|okay)[, ]+)(?:gene|jean|jin|gin|zinn)\b"), r"\1Jinn")]


# What one small ear alone may not decide: what ends or removes something, writes his words down, or lives by a number in the sentence.
_LARGE_EAR = {
    "power", "window_control", "close_front", "close_view", "browser_go", "browser_tab", "trash_file", "forget", "install_repair", "undo_repair", "own_setting", "use_keyboard", "use_mouse",
    "windows_inside", "arrange_windows", "write_file", "edit_file", "send_message", "remember", "learn_word", "calculate", "run_command", "run_in_terminal", "use_shortcut", "press_button", "work_on_screen",
    "web_search", "research", "write_program", "make_page", "download_file", "install_program", "move_file", "rename_file", "create_folder", "change_own_design", "ask_master", "paint_me", "draw_picture",
}  # fmt: skip


def known_wish(text: str) -> bool:
    """A whole wish that Jinn does without asking any brain, also one it has learned from him: then nobody has to wait for the
    large ear or for more words. Until 31 Dec 2026 only the built-in commands counted; now everything learned makes it quicker."""
    if not text or len(text) > 90:
        return False
    if commands.match(text) is not None or facts.wanted(text) and facts.simple(text):
        return True
    from jinn import rehearse

    try:
        found = rehearse.quick(text)
    except Exception:  # a matcher must never cost him his words
        return False
    if found and found[0] == "window_control" and re.search(r"(?i)minimi|maximi|hide", str(found[1].get("action", ""))):
        return True  # nothing is lost by it
    if found and found[0] == "web_search" and re.search(unicodedata.normalize("NFC", r"(?i)news|খবর"), str(found[1].get("query", ""))) and len(text.split()) < 6:
        return True
    return bool(found) and found[0] not in _LARGE_EAR and (found[0] != "set_reminder" or len(text.split()) <= 6)


# What the small ear writes for these words, heard in two voices on his laptop (31 Dec 2026). Only its own slips, never his words.
_SLIPS = [(re.compile(unicodedata.normalize("NFC", a)), unicodedata.normalize("NFC", b)) for a, b in (
    (r"(?:ফোলার|ফোরডার|বোল্ডার|ফোলডার|ফলডার|ফোল্ডা)(?=টা|ে|\s|।|$)", "ফোল্ডার"), (r"ডাউন ?(?:রোড|লোড|লোর)", "ডাউনলোড"), (r"স্ক্রিন(?:শ|স|শর্ট| শট)(?=\s)", "স্ক্রিনশট"),
    (r"ওয়া(?:র্ল্ড|র্ক|ক) ?বেঞ্চ", "ওয়ার্কবেঞ্চ"), (r"^হুম(?= যাও)", "হোমে"), (r"(?<=নিজের )(?:লদ|লব|লগে)(?=\s)", "লগ"), (r"^ইউটিউব হল[।.]?$", "ইউটিউব খোলো"), (r"(?<=\s)খোল(?=[।.]?$)", "খোলো"), (r"(?<=ফোল্ডারটা )খুলব(?=[।.]?$)", "খোলো"),
)]  # fmt: skip


def small_ear(text: str) -> str:
    for pattern, meant in _SLIPS:
        text = pattern.sub(meant, text)
    return text


_ENDS_BENGALI = re.compile(
    unicodedata.normalize("NFC", r"(?:^|\s)(?:করো|করে|করবা|করবে|খোলো|খুলো|খোল|দাও|দেখাও|দেখি|বলো|বল|চালাও|থামাও|লেখো|লিখো|বানাও|আনো|রাখো|সরাও|নামাও|পাঠাও|খুঁজো|খোঁজো|শোনাও|আছে|আছো|নেই|নাই|কেন|কোথায়|কীভাবে|কিভাবে|হয়েছে|হইছে|লাগবে|পারো|পারবা|জানো|বাজে|তো|না)[\s।.!?]*$")
)


def _hear_long(audio: np.ndarray, language: str) -> str:
    """Up to 28 seconds at once; anything longer is cut where he takes a breath."""
    texts = []
    while audio.size:
        piece = audio[: 28 * 16000]
        if audio.size > piece.size:
            loud = np.abs(piece[14 * 16000 :]).reshape(-1, 1600).mean(1)
            piece = piece[: 14 * 16000 + int(loud.argmin()) * 1600 + 800]
        audio = audio[piece.size :]
        # A whole command in Bengali: the small ear needs a fifth of a second for it, the large one three.
        small = small_ear(ears.second_opinion(piece)) if language.startswith("auto") and piece.size < 16000 * 6 else ""
        if re.search(r"[\u0980-\u09ff]", small) and known_wish(small):
            texts.append(small)
            continue
        # “ডাউনলোড ফোল্ডারটা খোলো” is English to an English ear, “downloads folder to colo”: the word at the end tells it.
        if language.startswith("auto") and not _ENDS_BENGALI.search(small) and (text := ears.surely_english(piece, voice_seconds(piece), language[5:])) and not ears.phantom(text, piece, voice_seconds(piece)):
            texts.append(text)
            continue
        text, spoken, english = ears.hear(piece, language if language in ("bn", "en") else "auto")
        if language.startswith("auto-") and spoken != language[5:] and 0.1 < english < 0.9 and piece.size < 16000 * 2:
            text = ears.hear(piece, language[5:])[0]  # a word or two in between keeps the language before it
        if ears.phantom(text, piece, voice_seconds(piece)):
            continue
        if language.startswith("auto"):
            text = ears.english_first(text, piece, language[5:], _spoken_language if Path(HEAR_BN).is_dir() else None)
        texts.append(text)
    text = " ".join(filter(None, texts))
    for pattern, meant in _MEANT:
        text = pattern.sub(meant, text)
    text = words.mend(text)
    if text and not re.search(r"[\u0980-\u09ff]", text):
        text = heard.mend(text, known=commands.match(text) is not None)
    return text


def _spoken_language(audio: np.ndarray, before: str = "") -> str:
    """English or Bengali, from the first seconds. The model often calls Bengali Hindi or
    Assamese, so everything that is not English counts as Bengali, the only other choice.
    One or two words are often misjudged, so then the language used before counts too."""
    if not Path(HEAR_BN).is_dir():
        return "en"
    whisper = _whisper(HEAR_EN)
    likely = dict(whisper.model.detect_language(_ears(whisper, audio[: 16000 * 4]))[0])
    english = likely.get("<|en|>", 0)
    if before and voice_seconds(audio) < 1.1 and 0.03 < english < 0.97:
        return before
    return "en" if english > 0.5 else "bn"


def _ears(whisper: Any, audio: np.ndarray) -> Any:
    """Whisper normally processes 30 seconds however short the sentence is. Giving it
    only the real length is about ten times faster on this laptop."""
    import ctranslate2

    features = whisper.feature_extractor(audio)
    frames = min(3000, audio.size // 160 + HEARING_MARGIN)
    features = features[:, :frames]
    features = np.pad(features, ((0, 0), (0, frames - features.shape[-1])))
    return ctranslate2.StorageView.from_array(np.ascontiguousarray(features[None], dtype=np.float32))


def _transcribe_short(whisper: Any, audio: np.ndarray, language: str) -> str:
    from faster_whisper.tokenizer import Tokenizer

    tokenizer = Tokenizer(whisper.hf_tokenizer, whisper.model.is_multilingual, task="transcribe", language=language)
    heard = whisper.model.generate(
        _ears(whisper, audio),
        [[*tokenizer.sot_sequence, tokenizer.no_timestamps]],
        # Hesitating ("কি কি কি") sent the Bangla model round in circles. Both settings
        # together brought it from 36 to 24 wrong words in 100 on recordings of real people.
        beam_size=5,
        no_repeat_ngram_size=5 if language == "bn" else 0,
        max_length=224,
    )
    text = tokenizer.decode(heard[0].sequences_ids[0]).strip()
    # On a short recording Whisper sometimes repeats everything. Numbers are left as heard.
    return re.sub(r"^(.{8,}?|\D+?)(?:\s+\1)+$", r"\1", text, flags=re.S)


def _gone(request: web.Request) -> bool:
    """The page has given up this question. aiohttp does not tell; the work would be done for nobody, and what he says next would wait for it."""
    return request.transport is None or request.transport.is_closing()


async def _listen(request: web.Request) -> web.Response:
    """Turn a recording into text."""
    language = request.query.get("language", "auto")
    asyncio.get_running_loop().create_task(brain.warm())
    if language.startswith("quick-"):  # he talks while Jinn talks: one small ear, at once and beside everything else
        study.LAST_USED[0] = time.monotonic()
        audio = _sound(await request.read())

        def quick() -> dict:
            if not _voice_parts(audio):
                return {"voice": 0, "heard": ""}
            return {"voice": 1, "heard": (ears.second_opinion if language == "quick-bn" else ears.only_words)(near(audio))}

        return web.json_response(await asyncio.to_thread(quick), headers=_NO_STORE)
    if language not in ("auto", "auto-bn", "auto-en", "both", "bn", "en"):
        return _error(400, "'language' must be auto, both, bn or en")
    state = request.app[_STATE]
    if language == "bn" and state.transcribe is _transcribe and not ears.installed() and not Path(HEAR_BN).is_dir():
        return _error(503, "The Bangla listening model is not installed yet")
    recording = await request.read()
    if not recording:
        return _error(400, "the recording is empty")
    started = time.monotonic()
    try:
        async with state.hearing_lock:
            if _gone(request):  # he went on talking, so nobody waits for these words any more
                return _error(410, "no longer wanted")
            study.LAST_USED[0] = time.monotonic()
            ears.WANTED.set(lambda: not _gone(request))
            text = await asyncio.to_thread(state.transcribe, recording, language)
    except Exception as exc:  # any hearing failure must reach the page
        return _error(500, f"{type(exc).__name__}: {exc}")
    if _gone(request):
        return _error(410, "no longer wanted")
    if text and language != "both":
        state.heard[text] = (recording, language)
        while len(state.heard) > 12:
            state.heard.popitem(last=False)
    whole = bool(text) and language != "both" and await asyncio.to_thread(known_wish, text)  # a command that is complete: the page need not wait for more
    return web.json_response({"text": text, "command": whole, "seconds": round(time.monotonic() - started, 1)}, headers=_NO_STORE)


@functools.lru_cache(maxsize=1)
def _turn_model() -> Any:
    from jinn.speech.ears import FOLDER

    path = FOLDER / "smart-turn.onnx"
    if not path.is_file():
        return None
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = hardware.threads("small")
    from faster_whisper.feature_extractor import FeatureExtractor

    return onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"]), FeatureExtractor(feature_size=80, chunk_length=8)


def turn_finished(audio: np.ndarray) -> float:
    """How likely it is that somebody has finished talking, from the sound of the last 8 seconds.
    A pause in the middle of a sentence keeps its melody in the air."""
    found = _turn_model()
    if found is None:
        return 0.5
    session, features = found
    audio = audio[-8 * 16000 :]
    audio = np.pad(audio, (8 * 16000 - audio.size, 0)).astype(np.float32)
    audio = (audio - audio.mean()) / np.sqrt(audio.var() + 1e-7)
    mel = features(audio, padding=0)[:, :800]
    mel = np.pad(mel, ((0, 0), (0, 800 - mel.shape[-1])))
    return float(session.run(None, {"input_features": mel[None].astype(np.float32)})[0].reshape(-1)[0])


def _sound(recording: bytes) -> np.ndarray:
    try:
        with wave.open(io.BytesIO(recording)) as wav:
            if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (16000, 1, 2):
                raise ValueError("16 kHz mono sound is needed")
            return np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(np.float32) / 32768
    except (wave.Error, EOFError) as exc:
        raise ValueError(f"unreadable sound: {exc}") from None


async def _turn(request: web.Request) -> web.Response:
    """Asked at every pause: has he finished, or is he only thinking of the next word?"""
    try:
        audio = _sound(await request.read())
    except ValueError as exc:
        return _error(400, str(exc))
    return web.json_response({"finished": round(await asyncio.to_thread(turn_finished, audio), 3)}, headers=_NO_STORE)


async def _voice(request: web.Request) -> web.Response:
    """Whether the last moment of sound was a voice, asked while Jinn is busy or talking."""
    try:
        audio = _sound(await request.read())
    except ValueError as exc:
        return _error(400, str(exc))

    def talk() -> float:
        clean, left = only_talk(audio[-16000 * 3 :])
        return voice_seconds(clean) if left == "talk" else 0.0

    return web.json_response({"voice": round(await asyncio.to_thread(talk), 2)}, headers=_NO_STORE)


async def _forget(request: web.Request) -> web.Response:
    request.app[_STATE].brain.sessions.pop(request.match_info["id"], None)
    return web.Response(status=204)


def create_app(
    synthesize: Callable[..., dict] | None = None,
    transcribe: Callable[[bytes, str], str] | None = None,
    learning: Learning | None = None,
) -> web.Application:
    app = web.Application(middlewares=[_guard], client_max_size=MAX_AUDIO_BYTES)
    app[_STATE] = _State(synthesize, transcribe, learning)
    app.router.add_get("/", _page)
    app.router.add_get("/ui/{name}", _page)
    app.router.add_get("/api/health", _health)
    app.router.add_post("/api/chat", _chat)
    app.router.add_post("/api/confirm", _confirm)
    app.router.add_get("/api/history", _history)
    app.router.add_get("/api/desk", _desk)
    app.router.add_get("/api/addons", _addons)
    app.router.add_post("/api/addons", _addons)
    app.router.add_get("/api/room", _room)
    app.router.add_post("/api/room", _room)
    app.router.add_get("/api/learned", _learned)
    app.router.add_post("/api/learned", _learned)
    app.router.add_get("/api/settings", _settings)
    app.router.add_post("/api/settings", _settings)
    app.router.add_post("/api/keys", _keys)
    app.router.add_get("/api/online", _online)
    for path, handler in (("/api/gemini", _gemini), ("/api/store", _store), ("/api/words", _words)):
        app.router.add_get(path, handler)
        app.router.add_post(path, handler)
    app.router.add_get("/api/face", _face)
    app.router.add_post("/api/face", _face)
    app.router.add_post("/api/online", _online)
    app.router.add_get("/api/memory", _memory)
    app.router.add_post("/api/memory", _memory)
    app.router.add_get("/api/vitals", _vitals)
    app.router.add_get("/api/net", _net)
    app.router.add_post("/api/feedback", _feedback)
    app.router.add_post("/api/pace", _pace)
    app.router.add_post("/api/wake", _wake)
    app.router.add_get("/api/sounds", _sounds)
    app.router.add_post("/api/sounds", _sounds)
    app.router.add_get("/api/watch", _watch)
    app.router.add_post("/api/watch", _watch)
    app.router.add_post("/api/screen", _screen)
    app.router.add_post("/api/bar", _bar)
    app.router.add_get("/api/senses", _senses)
    app.router.add_post("/api/senses", _senses)
    app.router.add_get("/api/hands", _hands)
    app.router.add_post("/api/hands", _hands)
    app.router.add_get("/api/growth", _growth)
    app.router.add_get("/api/judge", _judge)
    app.router.add_post("/api/judge", _judge)
    app.router.add_get("/api/tunnel", _tunnel)
    app.router.add_get("/api/live", _live)
    app.router.add_get("/api/agenda", _agenda)
    app.router.add_get("/api/ready", _ready)
    app.router.add_post("/api/ready", _ready)
    app.router.add_post("/api/agenda", _agenda)
    app.router.add_get("/api/coder", _coder)
    app.router.add_get("/api/coder/page", _coder_page)
    app.router.add_post("/api/coder", _coder)
    app.router.add_post("/api/tunnel", _tunnel)
    app.router.add_get("/api/lu", _lu)
    app.router.add_post("/api/lu", _lu)
    app.router.add_get("/api/helpers", _helpers)
    app.router.add_post("/api/helpers", _helpers)
    app.router.add_get("/api/claude", _claude)
    app.router.add_post("/api/claude", _claude)
    app.router.add_get("/api/note", _note)
    app.router.add_get("/api/school", _school)
    app.router.add_post("/api/school", _school)
    app.router.add_get("/api/space", _space)
    app.router.add_post("/api/space", _space)
    app.router.add_post("/api/look", _look)
    app.router.add_get("/api/report", _report)
    app.router.add_post("/api/outside", _outside)
    app.router.add_get("/api/thing", _thing)
    app.router.add_post("/api/thing", _thing)
    app.router.add_get("/api/sculpt", _sculpt)
    app.router.add_post("/api/sculpt", _sculpt)
    app.router.add_get("/api/manual", _manual)
    app.router.add_get("/api/file", _file)
    app.router.add_post("/api/file", _file)
    app.router.add_post("/api/terminal", _terminal)
    app.router.add_post("/api/speak", _speak)
    app.router.add_post("/api/listen", _listen)
    app.router.add_post("/api/voice", _voice)
    app.router.add_post("/api/turn", _turn)
    app.router.add_delete("/api/session/{id}", _forget)
    return app


async def _know_the_computer(app: web.Application) -> None:
    """Once for each brain on this computer: which way does it run fastest here? Only while he does not use it."""

    async def measure() -> None:
        while True:
            await asyncio.sleep(45)
            try:
                installed = await brain.installed()
            except Exception:  # noqa: BLE001 - Ollama is not there yet
                continue
            left = [m for m in brain.LOCAL_MODELS if m in installed and not await asyncio.to_thread(hardware.tuned, m)]
            if installed and not left:
                return
            if left and time.monotonic() - study.LAST_USED[0] > 90 and not school.running() and brain.free_memory() > brain.ROOM.get(left[0], brain.NEEDS) and (machine.heat() or 0) < 80:
                told = await asyncio.to_thread(hardware.tune, brain.OLLAMA, left[0])
                print(f"Jinn measured {left[0]} on this computer: {told}", flush=True)

    app[_MEASURING] = asyncio.create_task(measure())  # type: ignore[misc]


async def _stop_measuring(app: web.Application) -> None:
    app[_MEASURING].cancel()


async def _warm_up(app: web.Application) -> None:
    """Load the voice and the ears before they are needed, so the first use is not slow."""

    def load() -> None:
        for step in (
            lambda: _transcribe(_speech_wav(None, "Hello, how are you?")[0], "en"),
            lambda: _transcribe(_speech_wav(None, "আপনি কেমন আছেন?")[0], "bn"),
            lambda: (ears.only_words(np.zeros(8000, np.float32)), ears.second_opinion(np.zeros(8000, np.float32))),  # they wait for "stop"
            lambda: turn_finished(np.zeros(16000, np.float32)),
            lambda: [english_voice.installed() and english_voice.synthesize(clean_for_speech(said)) for said in commands.OFTEN],
            lambda: ears.kind_of_sound(np.zeros(16000, np.float32)),
        ):
            try:
                step()
            except Exception as exc:  # reported again, on the page, when it is really used
                print(f"Jinn warm-up: {type(exc).__name__}: {exc}", flush=True)

        if english_voice.installed():
            from jinn import rooms

            always = [*brain.FILLERS, *(en for _, en in brain._READY.values()), *(en for *_, (_, en) in commands._TABLE), *(room[2] for room in rooms.ROOMS.values()), "Closed.", "Pressed.", "I make myself small.", "All of them are gone.", "Here are the results."]
            threading.Thread(target=english_voice.prepare, daemon=True, args=([said for said in dict.fromkeys(clean_for_speech(x) for x in always if x) if said], "grace", lambda: time.monotonic() - study.LAST_USED[0] < 25 or (machine.heat() or 0) > 86)).start()

    app[_WARM] = asyncio.create_task(asyncio.to_thread(load))


async def _hands_off(app: web.Application) -> None:
    HANDS.stop()
    EYES.stop()
    FOLLOWER.stop()
    for key in (_KEY_GREET, _KEY_NET, _KEY_WATCH, _KEY_LOG, _KEY_RING, _KEY_LU):
        if running := app.get(key):
            running.cancel()
    if journal.JOURNAL.dirty:
        await asyncio.to_thread(journal.JOURNAL.write)


async def _keep_log(app: web.Application) -> None:
    app[_KEY_LOG] = asyncio.create_task(journal.JOURNAL.keep())


async def _ring(app: web.Application) -> None:
    app[_KEY_RING] = asyncio.create_task(AGENDA.keep())
    from jinn import lu

    state = app[_STATE]
    app[_KEY_LU] = asyncio.create_task(lu.keep(state.brain.session("lu").files, lambda: not state.brain_lock.locked()))


async def _open_eyes(app: web.Application) -> None:
    EYES.follow()
    FOLLOWER.follow()
    from jinn import net

    app[_KEY_NET] = asyncio.create_task(net.watch())
    app[_KEY_WATCH] = asyncio.create_task(online.watch())
    app[_KEY_GREET] = asyncio.create_task(brain.warm())  # which of the online brains are there, before he asks


def main() -> None:
    speed.full_speed()
    try:
        from jinn import carry

        if said := carry.at_start():
            print(f"Jinn took in what it had learned elsewhere: {said}", flush=True)
    except (OSError, ValueError, KeyError) as exc:  # a pack is never a reason not to start
        print(f"Jinn: the pack beside the program cannot be read: {exc}", flush=True)
    app = create_app()
    app.on_startup.append(_keep_log)
    app.on_startup.append(_ring)
    app.on_startup.append(_warm_up)
    app.on_startup.append(study.start)
    app.on_startup.append(_know_the_computer)
    app.on_cleanup.append(_stop_measuring)
    app.on_startup.append(notices.start)
    app.on_cleanup.append(notices.stop)
    app.on_cleanup.append(mcp.close_all)
    app.on_startup.append(_open_eyes)
    app.on_cleanup.append(_hands_off)
    print(f"Jinn: http://{HOST}:{PORT}", flush=True)
    web.run_app(app, host=HOST, port=PORT, print=None, handler_cancellation=True, shutdown_timeout=3)


if __name__ == "__main__":
    main()
