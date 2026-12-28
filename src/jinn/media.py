"""Music, videos and the volume: what is playing, pausing it, and making room for a voice."""

from __future__ import annotations

import asyncio
import json
import os
import re

from .system import place
from .tools import ToolError

_EARPHONES = re.compile(r"(?i)head|ear|bluez|airpod|buds")
_lowered: dict = {}  # what was turned down, and how loud it had been


async def _windows(ask, *given):
    """On Windows the sound system is asked in a thread of its own; without its two small packages Jinn says so."""

    def work():
        import comtypes

        comtypes.CoInitialize()
        try:
            return ask(*given)
        finally:
            comtypes.CoUninitialize()

    try:
        return await asyncio.to_thread(work)
    except ToolError:
        raise
    except Exception as exc:  # comtypes has an error of its own, for example when no loudspeaker is there
        raise ToolError(f"The sound of Windows cannot be controlled: {exc}") from None


async def _pactl(*words: str) -> str:
    process = await asyncio.create_subprocess_exec("pactl", *words, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"})
    try:
        out, _ = await asyncio.wait_for(process.communicate(), 4)
    except asyncio.TimeoutError:
        process.kill()
        return ""
    return out.decode("utf-8", "replace")


async def _streams() -> list[dict]:
    """Everything that makes a sound now, except Jinn itself."""
    try:
        found = json.loads(await _pactl("-f", "json", "list", "sink-inputs") or "[]")
    except (ValueError, OSError):
        return []
    ours = ("jinn", "QtWebEngine", "desktop.py")
    return [
        s for s in found
        if not s.get("corked") and not s.get("mute") and not any(word in json.dumps(s.get("properties", {})) for word in ours)
        and s.get("properties", {}).get("media.role") not in ("event", "Notification")
    ]  # fmt: skip


async def devices() -> dict[str, str]:
    """The names of the microphone and the loudspeaker in use, as the desktop shows them."""
    if place.WINDOWS:
        from .system import win_desk

        try:
            return await asyncio.to_thread(win_desk.devices)
        except Exception:  # noqa: BLE001  (only names: never a reason to stop)
            return {}
    names = {}
    for kind, default, listing in (("microphone", "get-default-source", "sources"), ("speaker", "get-default-sink", "sinks")):
        try:
            wanted = (await _pactl(default)).strip()
            for device in json.loads(await _pactl("-f", "json", "list", listing) or "[]"):
                if device["name"] == wanted:
                    port = next((p["description"] for p in device.get("ports", []) if p["name"] == device.get("active_port")), "")
                    names[kind] = device["description"] + (f" ({port})" if port and port not in device["description"] else "")
        except (ValueError, KeyError, OSError):
            pass
    return names


async def state() -> dict[str, bool]:
    if place.WINDOWS:
        from .system import win_desk

        try:
            playing = bool(await _windows(win_desk.sounds))
        except ToolError:
            playing = False
    else:
        playing = bool(await _streams())
    speaker = (await devices()).get("speaker", "") if playing else ""
    return {"playing": playing, "earphones": bool(_EARPHONES.search(speaker))}


async def duck(on: bool) -> None:
    """Turn music down while Jinn talks or listens, and back up afterwards."""
    if place.WINDOWS:
        from .system import win_desk

        def turn() -> None:
            if on:
                for name, own in win_desk.sounds():
                    if name not in _lowered:
                        _lowered[name] = own.GetMasterVolume()
                        own.SetMasterVolume(max(0.08, _lowered[name] / 5), None)
            elif _lowered:
                from pycaw.pycaw import AudioUtilities

                for session in AudioUtilities.GetAllSessions():
                    if session.Process and (loud := _lowered.get(session.Process.name())) is not None:
                        session.SimpleAudioVolume.SetMasterVolume(loud, None)
                _lowered.clear()

        try:
            await _windows(turn)
        except ToolError:
            pass
        return
    if on:
        for stream in await _streams():
            number = stream["index"]
            if number not in _lowered:
                loud = next(iter(stream["volume"].values()))["value_percent"]
                _lowered[number] = loud
                await _pactl("set-sink-input-volume", str(number), f"{max(8, int(loud.rstrip('%')) // 5)}%")
    else:
        for number, loud in list(_lowered.items()):
            await _pactl("set-sink-input-volume", str(number), loud)
            del _lowered[number]


async def volume(level: str) -> str:
    said = level.strip().lower().rstrip("%")
    if place.WINDOWS:
        from .system import win_desk

        said = {"off": "mute", "on": "unmute"}.get(said, said)
        if said not in ("up", "down", "mute", "unmute") and not said.isdigit():
            raise ToolError("Give a number from 0 to 100, or up, down, mute, unmute")
        return await _windows(win_desk.volume, said)
    if said in ("up", "down"):
        await _pactl("set-sink-volume", "@DEFAULT_SINK@", "+10%" if said == "up" else "-10%")
    elif said in ("mute", "off", "unmute", "on"):
        await _pactl("set-sink-mute", "@DEFAULT_SINK@", "1" if said in ("mute", "off") else "0")
    elif said.isdigit():
        await _pactl("set-sink-mute", "@DEFAULT_SINK@", "0")
        await _pactl("set-sink-volume", "@DEFAULT_SINK@", f"{min(100, int(said))}%")
    else:
        raise ToolError("Give a number from 0 to 100, or up, down, mute, unmute")
    now = re.search(r"(\d+)%", await _pactl("get-sink-volume", "@DEFAULT_SINK@"))
    return f"{now[1]}%" if now else "changed"


async def _bus():
    from dbus_fast.aio import MessageBus

    try:
        return await MessageBus().connect()
    except Exception as exc:  # no desktop session, or its address is not set
        raise OSError(f"the message bus cannot be reached: {exc}") from exc


_PLAYER = "org.mpris.MediaPlayer2.Player"


async def players() -> list[dict]:
    """Every program that plays something, with its title, state and clock."""
    if place.WINDOWS:
        from .system import win_desk

        try:
            return await win_desk.players()
        except (ImportError, OSError):
            return []
    try:
        from dbus_fast import Message

        bus, found = await _bus(), []
    except (ImportError, OSError):  # this desktop cannot be asked
        return []
    try:
        names = (await bus.call(Message(destination="org.freedesktop.DBus", path="/org/freedesktop/DBus", interface="org.freedesktop.DBus", member="ListNames"))).body[0]
        for name in names:
            if not name.startswith("org.mpris.MediaPlayer2.") or name.endswith("playerctld") or "qtwebengine" in name.lower():
                continue
            reply = await bus.call(Message(destination=name, path="/org/mpris/MediaPlayer2", interface="org.freedesktop.DBus.Properties", member="GetAll", signature="s", body=[_PLAYER]))
            if not reply.body or not isinstance(reply.body[0], dict):
                continue
            has = {key: value.value for key, value in reply.body[0].items()}
            about = {key: value.value for key, value in (has.get("Metadata") or {}).items()}
            found.append({"name": name, "status": has.get("PlaybackStatus", ""), "position": (has.get("Position") or 0) / 1e6, "length": (about.get("mpris:length") or 0) / 1e6, "title": about.get("xesam:title") or ""})
    finally:
        bus.disconnect()
    return found


async def tell(name: str, method: str) -> None:
    if place.WINDOWS:
        from .system import win_desk

        return await win_desk.tell(name, method)
    from dbus_fast import Message

    bus = await _bus()
    try:
        await bus.call(Message(destination=name, path="/org/mpris/MediaPlayer2", interface=_PLAYER, member=method))
    finally:
        bus.disconnect()


async def control(action: str) -> str:
    """Pause, play or skip, in the player that matters, and the proof that it did it."""
    method = {"pause": "Pause", "stop": "Pause", "play": "Play", "resume": "Play", "next": "Next", "previous": "Previous"}.get(action.strip().lower())
    if not method:
        raise ToolError("Say pause, play, next or previous")
    now = [p for p in await players() if p["title"] or p["status"] != "Stopped"]
    playing, paused = [p for p in now if p["status"] == "Playing"], [p for p in now if p["status"] == "Paused"]
    chosen = playing if method == "Pause" else paused[-1:] if method == "Play" else (playing or paused)[:1]
    if not chosen:
        raise ToolError({"Pause": "Nothing is playing", "Play": "It is playing already" if playing else "There is nothing to go on with"}.get(method, "Nothing is playing"))
    for player in chosen:
        await tell(player["name"], method)
    want = {"Pause": "Paused", "Play": "Playing"}.get(method)
    for _ in range(12):
        await asyncio.sleep(0.2)
        after = {p["name"]: p for p in await players()}
        states = [after.get(p["name"], {"status": "Paused", "title": ""}) for p in chosen]
        if all(s["status"] == want or want == "Paused" and s["status"] != "Playing" for s in states) if want else states[0]["title"] != chosen[0]["title"]:
            return method.lower()
    raise ToolError("The player did not react")
