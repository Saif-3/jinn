"""What came with Beta 10: rooms by voice, Bangla in Latin letters, the tunnel to Claude, the models page, Gemini."""

import asyncio
import io
import json

import pytest

from jinn import commands, judge, rooms, school, tunnel, words
from jinn.learning import Learning


@pytest.mark.parametrize(
    "said, place",
    [("go home", "home"), ("হোমে যাও", "home"), ("home e jao", "home"), ("open the bench", "bench"), ("mind ta kholo", "mind"), ("মাইন্ডে যাও", "mind"), ("show me my space", "space"), ("web kholo", "web"), ("open settings", "settings"), ("report dekhao", "report")],
)
def test_he_goes_through_the_rooms_by_voice(said, place):
    found = commands.match(words.banglish(said) or said)
    assert found and (found.tool, found.values.get("place")) == ("visit", place)


@pytest.mark.parametrize("said", ["tell me about home loans", "what is a web server", "open the file report in documents", "আমার হোমওয়ার্কটা করে দাও"])
def test_a_place_is_not_heard_in_every_sentence(said):
    found = commands.match(said)
    assert not found or found.tool != "visit"


def test_bangla_in_latin_letters_is_the_same_sentence():
    assert words.banglish("gaan bondho koro") == words._nfc("গান বন্ধ করো")
    assert words.banglish("ekta gari r 3d model banao").startswith(words._nfc("একটা গাড়ির 3d"))
    for english in ("open the door", "play some music", "what time is it"):
        assert words.banglish(english) == ""


@pytest.mark.parametrize("said, thing", [("ekta gari r 3d model banao", "car"), ("একটা বাড়ির থ্রিডি মডেল বানাও", "house"), ("draw a 3d model of a laptop", "laptop"), ("draw a car in 3d", "car")])
def test_a_thing_is_drawn_and_not_only_talked_about(said, thing):
    found = commands.match(words.banglish(said) or said)
    assert (found.tool, found.values["thing"]) == ("take_apart", thing)


def test_from_a_picture():
    for said in ("make a 3d model from a picture", "turn this photo into a 3d model", "ছবি থেকে থ্রিডি মডেল বানাও"):
        assert commands.match(said).tool == "picture_to_3d", said


# ── The tunnel to Claude ──────────────────────────────────────────────────
@pytest.fixture
def cards(tmp_path, monkeypatch):
    monkeypatch.setattr(school, "FOLDER", tmp_path)
    monkeypatch.setattr(judge, "FOLDER", tmp_path)
    judge.put("Why is the sky blue?", {"gemma": "Because of the sea."}, why="The brains did not agree")
    judge.put_wish("open that thing from my bank again", ["open_file", "open_website"])
    return tmp_path


def test_claude_sees_only_what_it_may(cards):
    assert [c["question"] for c in judge.stuck()] == ["Why is the sky blue?"]
    wish = next(c for c in judge.shown()["cards"] if c["kind"] == "wish")
    with pytest.raises(KeyError):
        judge.leave_idea(wish["id"], "He means his bank's page")
    assert "bank" in judge.ask_claude(wish["id"])  # he pressed the button
    assert "open that thing from my bank again" in [c["question"] for c in judge.stuck()]


def test_an_idea_is_never_learned_only_his_words_are(cards, tmp_path):
    learning = Learning(tmp_path / "learned.db")
    card = next(c for c in judge.shown()["cards"] if c["kind"] == "answer")
    judge.leave_idea(card["id"], "Rayleigh scattering, short waves more")
    assert judge.shown()["cards"][-1].get("idea") or any(c.get("idea") for c in judge.shown()["cards"])
    assert "Rayleigh" not in json.dumps(learning.lessons, default=str)
    asyncio.run(judge.decide(card["id"], learning, own="Blue light is thrown about more by the air"))
    told = json.dumps(learning.lessons, default=str)
    assert "thrown about" in told and "Rayleigh" not in told


def test_the_tunnel_speaks_both_greetings(monkeypatch, capsys):
    monkeypatch.setattr(tunnel, "_jinn", lambda body=None: {"cards": [{"id": "a", "question": "Q"}]} if body is None else {"ok": True})
    asked = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"}, {"id": 3, "method": "server/discover"}, {"id": 4, "method": "tools/call", "params": {"name": "stuck_questions"}}, {"id": 5, "method": "tools/call", "params": {"name": "delete_everything"}}, {"id": 6, "method": "resources/list"}]
    monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(json.dumps(a) for a in asked) + "\nnonsense\n"))
    monkeypatch.setattr(tunnel.place, "WINDOWS", False)
    tunnel.serve()
    said = {s["id"]: s for s in map(json.loads, capsys.readouterr().out.splitlines())}
    assert said[1]["result"]["protocolVersion"] == "2025-06-18" and "resultType" not in said[1]["result"]
    assert {t["name"] for t in said[2]["result"]["tools"]} == {"stuck_questions", "leave_idea", "ask_saif"}
    assert said[3]["result"]["supportedVersions"] == ["2026-07-28"] and said[3]["result"]["resultType"] == "complete"
    assert "Q" in said[4]["result"]["content"][0]["text"]
    assert said[5]["error"]["code"] == -32602 and said[6]["error"]["code"] == -32601 and said[None]["error"]["code"] == -32700


def test_connecting_keeps_everything_else_in_the_file(tmp_path, monkeypatch):
    file = tmp_path / "Claude/claude_desktop_config.json"
    monkeypatch.setattr(tunnel, "config", lambda: file)
    with pytest.raises(ValueError):
        tunnel.connect()
    file.parent.mkdir()
    file.write_text('{"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}')
    assert tunnel.connect()["connected"]
    told = json.loads(file.read_text())
    assert told["theme"] == "dark" and set(told["mcpServers"]) == {"other", "jinn"}
    assert not tunnel.connect(False)["connected"] and set(json.loads(file.read_text())["mcpServers"]) == {"other"}
    file.write_text("{broken")
    with pytest.raises(ValueError):
        tunnel.connect()
    assert file.read_text() == "{broken"


def test_every_room_has_a_door_in_the_page():
    from pathlib import Path

    page = (Path(rooms.__file__).parent / "ui/app.js").read_text("utf-8")
    body = page[page.index("function visit(name") : page.index("// ── Views of the room")] + page[page.index("const PAPERS") : page.index("function goHome")]
    for name in rooms.ROOMS:
        assert name in body, name


def test_stop_ends_a_long_task_at_once(tmp_path):
    """Row 35 of his list, 28 Dec 2026: he said stop, and the task went on."""
    import time

    from aiohttp import ClientSession, ClientTimeout
    from aiohttp.test_utils import TestServer

    from jinn import server

    ended = []

    async def slow(session, text, emit, ask, **_):
        await emit({"type": "delta", "text": "I begin"})
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            ended.append(time.monotonic())
            raise

    async def go():
        app = server.create_app(learning=Learning(tmp_path / "learned.db"))
        app[server._STATE].brain.answer = slow
        async with TestServer(app) as house, ClientSession(timeout=ClientTimeout(20)) as http:
            answer = await http.post(house.make_url("/api/chat"), json={"text": "a long task", "session": "s1"})
            await answer.content.readline()
            began = time.monotonic()
            answer.close()
            while not ended and time.monotonic() - began < 5:
                await asyncio.sleep(0.05)
            assert ended and ended[0] - began < 1.5

    asyncio.run(go())


# ── The computer it runs on, and the best brain for each work ─────────────
def test_it_finds_the_fastest_way_for_this_computer(tmp_path, monkeypatch):
    from jinn.system import hardware

    monkeypatch.setattr(hardware, "FILE", tmp_path / "hardware.json")
    monkeypatch.setattr(hardware, "cores", lambda: 6)
    monkeypatch.setattr(hardware, "graphics", lambda: ("", 0.0))
    assert hardware.options("a") == {"num_gpu": 0, "num_thread": 2}  # a careful guess first
    monkeypatch.setattr(hardware, "_speed", lambda ollama, model, how: {2: 9.0, 3: 14.0, 6: 7.0}[how["num_thread"]])
    assert hardware.tune("", "a")["num_thread"] == 3 and hardware.tuned("a")
    assert hardware.options("a") == {"num_gpu": 0, "num_thread": 3}
    monkeypatch.setattr(hardware, "graphics", lambda: ("RTX 4060", 8.0))  # another computer: nothing measured counts there
    assert not hardware.tuned("a") and hardware.options("a") == {}


def test_the_best_brain_is_taken_for_each_work(tmp_path, monkeypatch):
    from jinn import brain

    small, big = brain.LIGHT, "qwen3.5:4b-q4_K_M"
    monkeypatch.setattr(brain.place, "DATA", tmp_path)
    assert brain.best("reading") == brain.MODEL  # nothing measured yet
    (tmp_path / "knowledge").mkdir()
    marks = {brain.MODEL: {"tools": [34, 36, 4.0], "reading": [7, 14, 4.0]}, small: {"tools": [35, 36, 10.0], "reading": [8, 14, 6.0]}, big: {"tools": [35, 36, 19.0], "reading": [13, 14, 9.0]}}
    (tmp_path / "knowledge/compare.json").write_text(json.dumps({m: {w: dict(zip(("right", "of", "seconds"), v)) for w, v in t.items()} for m, t in marks.items()}))
    assert brain.best("tools") == brain.MODEL  # nearly as good and much quicker
    assert brain.best("reading") == big


def test_the_first_thing_from_a_picture_is_kept(tmp_path, monkeypatch):
    from jinn import sculpt

    monkeypatch.setattr(sculpt, "FOLDER", tmp_path / "things/made")  # the folder is not there yet
    thing = sculpt.keep(b"glTF", "Biplane", "somebody", cut=True, tint=["#ffffff"])
    assert sculpt.made(thing["id"]).read_bytes() == b"glTF" and sculpt.lately()[0]["tint"] == ["#ffffff"]


@pytest.mark.skipif(__import__("os").name != "nt", reason="Windows has words of its own")
def test_the_terminal_on_windows(tmp_path):
    from jinn import tools

    async def go(line):
        return [e async for e in tools.shell(line, tmp_path, seconds=30)]

    out = asyncio.run(go("Write-Output 'হ্যালো hi'; mkdir sub | Out-Null; cd sub"))
    assert "হ্যালো hi" in "".join(e[1] for e in out if e[0] == "out")
    assert out[-1][1] == 0 and out[-1][2].name == "sub"
    assert asyncio.run(go("Get-Item nothing-here"))[-1][1] != 0


# ── Live: his voice to Gemini, and nothing private with it ────────────────
def test_live_says_everything_in_one_voice_with_secrets_covered(monkeypatch, tmp_path):
    from jinn import live
    from jinn.settings import SETTINGS, Settings

    monkeypatch.setattr(SETTINGS, "file", tmp_path / "s.json")
    assert live.answer({"brain": "local", "answer": "your letter says 500"}) == ("your letter says 500", True)
    assert "hunter2x" not in live.answer({"brain": "local", "answer": "Password: hunter2x"})[0]
    Settings(tmp_path / "s.json").set("share", False)  # he closed the door: then the voice of this computer says it

    assert live.answer({"brain": "nvidia", "answer": "Dhaka"}) == ("Dhaka", True)
    for private in ("local", "instant", "gemma4:e2b", ""):
        told, speak = live.answer({"brain": private, "answer": "your bank letter says 500"})
        assert "bank" not in told and not speak
    assert live.newest(["models/gemini-3.8-live", "gemini-3.8-live-extended-thinking", "gemini-3.5-live-translate-preview", "gemini-3.1-flash-live-preview", "gemini-3.8-flash"]) == "gemini-3.8-live"


def test_a_talk_goes_through_live(tmp_path, monkeypatch):
    import base64

    from aiohttp import ClientSession, WSServerHandshakeError, web
    from aiohttp.test_utils import TestServer

    from jinn import gemini, live, server
    from jinn.settings import SETTINGS, Settings

    heard = []

    async def google(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        heard.append((await ws.receive_json())["setup"])
        await ws.send_json({"setupComplete": {}})
        async for message in ws:
            told = json.loads(message.data)
            heard.append(told)
            if "audio" in told.get("realtimeInput", {}):
                await ws.send_json({"serverContent": {"inputTranscription": {"text": "show my letter"}}})
                await ws.send_json({"toolCall": {"functionCalls": [{"id": "c1", "name": "do_on_computer", "args": {"wish": "show my letter"}}]}})
            if "toolResponse" in told:
                await ws.send_bytes(json.dumps({"serverContent": {"modelTurn": {"parts": [{"inlineData": {"data": base64.b64encode(b"\1\0" * 8).decode()}}]}, "turnComplete": True}}).encode())
        return ws

    async def go():
        far = web.Application()
        far.router.add_get("/live", google)
        learning = Learning(tmp_path / "learned")
        async with TestServer(far) as away, TestServer(server.create_app(learning=learning)) as house, ClientSession() as http:
            monkeypatch.setattr(live, "URL", str(away.make_url("/live")).replace("http", "ws"))
            monkeypatch.setattr(gemini, "key", lambda: "k")
            monkeypatch.setitem(live.STATE, "model", "gemini-3.8-live")
            here, own = house.make_url("/api/live"), {"Origin": f"http://127.0.0.1:{house.port}"}
            monkeypatch.setattr(SETTINGS, "file", tmp_path / "settings.json")
            with pytest.raises(WSServerHandshakeError):  # it is off
                await http.ws_connect(here, headers=own)
            Settings(tmp_path / "settings.json").set("live", True)
            for origin in ({}, {"Origin": "https://evil.example"}):
                with pytest.raises(WSServerHandshakeError):
                    await http.ws_connect(here, headers=origin)
            async with http.ws_connect(here, headers=own) as page:
                assert (await page.receive_json(timeout=5))["type"] == "ready"
                await page.send_bytes(b"\0\0" * 160)
                assert (await page.receive_json(timeout=5)) == {"type": "he", "text": "show my letter"}
                wish = await page.receive_json(timeout=5)
                learning.record("t1", "show my letter", "The bank wants 500 taka", "local", [])
                await page.send_json({"do": "done", "id": wish["id"], "turn": "t1"})
                assert len(await page.receive_bytes(timeout=5)) == 16
                assert (await page.receive_json(timeout=5))["type"] == "over"

    asyncio.run(go())
    told = heard[-1]["toolResponse"]["functionResponses"][0]
    assert told["scheduling"] == "WHEN_IDLE" and "bank wants 500" in told["response"]["result"]


def test_a_slow_online_brain_gets_a_rival(monkeypatch):
    """He asked on 28 Dec 2026 that the best and quickest brain is taken by itself."""
    import time

    from aiohttp import ClientSession, web
    from aiohttp.test_utils import TestServer

    from jinn import brain, gemini

    asked = []

    async def house(request):
        body = await request.json()
        asked.append(body["model"])
        if body["model"] == brain.ONLINE_MODEL:
            await asyncio.sleep(5)
        return web.json_response({"who": body["model"]})

    async def go():
        app = web.Application()
        app.router.add_post("/chat/completions", house)
        async with TestServer(app) as far, ClientSession() as http:
            monkeypatch.setattr(brain, "NVIDIA", str(far.make_url("/")).rstrip("/"))
            monkeypatch.setattr(brain, "HEDGE", 0.2)
            monkeypatch.setattr(gemini, "usable", lambda: False)
            monkeypatch.setitem(brain._BUSY, "until", 0.0)
            began = time.monotonic()
            reply = await brain._knock(http, {"messages": []}, "k", False)
            assert (await reply.json())["who"] == brain.ONLINE_RESERVE and time.monotonic() - began < 2

    asyncio.run(go())
    assert asked == [brain.ONLINE_MODEL, brain.ONLINE_RESERVE]


def test_he_works_in_jinn_when_it_is_large_and_on_his_desktop_when_it_is_small():
    from jinn import self as own

    try:
        own.told_where({"small": False, "open": ["folder", "web", "My bank letters", 7]})
        said = own.where_he_is()
        assert "a folder" in said and "a web page" in said and "bank" not in said and "window_control" in said
        own.told_where({"small": True, "open": []})
        assert "desktop" in own.where_he_is()
        for nonsense in (None, "x", {"small": "no"}):
            own.told_where(nonsense)
            assert own.where_he_is() == ""
    finally:
        own.told_where(None)


def test_every_computer_gets_what_suits_it(monkeypatch, tmp_path):
    from jinn.system import hardware, machine

    def computer(real, threads, memory, free, card=("", 0.0)):
        import psutil

        for f in (hardware.fast, hardware.graphics):
            if hasattr(f, "cache_clear"):
                f.cache_clear()
        monkeypatch.setattr(psutil, "cpu_count", lambda logical=True: threads if logical else real)
        monkeypatch.setattr(machine, "memory", lambda: {"total": memory * 2**30, "free": free * 2**30})
        monkeypatch.setattr(hardware, "graphics", lambda: card)

    monkeypatch.setattr(hardware, "FILE", tmp_path / "hardware.json")
    computer(6, 8, 15.3, 6)  # his laptop: two quick cores
    assert (hardware.fast(), hardware.threads("ears"), hardware.threads("voice")) == (2, 2, 3)
    assert hardware.advice()["gemma"] == "best" and hardware.advice()["qwen9b"] == "large" and hardware.keep() == "4m"
    computer(4, 4, 7.7, 2)  # a small old one
    assert hardware.advice()["qwen"] == "best" and hardware.advice()["gemma"] == "large" and hardware.keep() == "75s"
    computer(16, 32, 64, 40, ("NVIDIA GeForce", 16.0))
    assert hardware.threads("ears") == 4 and hardware.threads("voice") == 6
    assert hardware.advice()["qwen9b"] == "best" and hardware.keep() == "30m"
    # What was measured stays when something else is noted.
    hardware._keep({"tuned": {"a": {"num_thread": 2}}})
    hardware.hands_on_processor()
    assert hardware.tuned("a") and not hardware.hands_on_graphics()


def test_the_space_knows_the_disks_of_this_computer():
    from jinn.system import machine

    found = machine.disks()
    assert found and all(set(d) == {"path", "name", "free", "size", "home"} and 0 <= d["free"] <= d["size"] for d in found)
    assert sum(d["home"] for d in found) <= 1


def test_short_of_memory_his_own_trained_brain_steps_in(monkeypatch):
    import asyncio

    from jinn import brain
    from jinn.system import hardware

    here = {brain.MODEL, brain.LIGHT, brain.OWN}

    async def none():
        return set()

    async def all_():
        return here

    monkeypatch.setattr(brain, "_loaded", none)
    monkeypatch.setattr(brain, "installed", all_)
    monkeypatch.setattr(brain, "free_memory", lambda: 3.4)
    monkeypatch.setattr(hardware, "graphics", lambda: ("", 0.0))
    assert asyncio.run(brain.fitting(brain.MODEL)) == brain.OWN
    here.discard(brain.OWN)
    assert asyncio.run(brain.fitting(brain.MODEL)) == brain.LIGHT
    # A little more right, but twice as slow: he waits for every answer.
    monkeypatch.setattr(brain, "_compared", lambda: {brain.MODEL: {"tools": {"right": 31, "of": 36, "seconds": 7.1}}, brain.OWN: {"tools": {"right": 34, "of": 36, "seconds": 13.3}}})
    assert brain.best("tools") == brain.MODEL


@pytest.mark.parametrize(
    ("said", "tool", "values"),
    [
        ("screen on", "eyes_control", {"state": "on"}),
        ("স্ক্রিন অন", "eyes_control", {"state": "on"}),
        ("সি অন করো", "eyes_control", {"state": "on"}),
        ("হ্যান্ড কন্ট্রোল অন", "hand_control", {"state": "on"}),
        ("Take me to Bent", "visit", {"place": "bench"}),
        ("Take me to Benz", "visit", {"place": "bench"}),
        ("Open brave from my screen.", "open_app", {"name": "brave"}),
        ("আমার ব্রেভ ওপেন করো", "open_app", {"name": "brave"}),
        ("Choose profile 118", "click_on_screen", {"what": "profile 118"}),
        ("right click on Save", "click_on_screen", {"what": "save", "button": "right"}),
        ("Make a new tab and search for Wikipedia.", "search_in_browser", {"query": "wikipedia"}),
        ("Yes, download Spider-Man picture in Downloads folder.", "download_picture", {"about": "spider man", "folder": "Downloads"}),
        ("Download the first image you can see.", "save_picture_on_page", {"which": "first"}),
    ],
)
def test_what_he_said_on_the_evening_of_28_december(said, tool, values):
    from jinn import commands
    from jinn import self as own

    own.told_where({"small": True, "open": []})
    try:
        quick = commands.match(said)
        assert quick and (quick.tool, quick.values) == (tool, values)
    finally:
        own.told_where(None)


def test_a_profile_is_found_by_the_part_that_really_stands_there():
    from jinn.reach import find_on_screen
    from jinn.tools import ToolError

    words = [("Who's using Brave?", 500.0, 90.0), ("117", 300.0, 400.0), ("118", 500.0, 400.0), ("1180 results", 90.0, 700.0), ("Mahamudur", 700.0, 400.0)]
    assert find_on_screen(words, "profile 118")[1:] == (500.0, 400.0)
    assert find_on_screen(words, "Mahmudur profile")[1:] == (700.0, 400.0)
    with pytest.raises(ToolError):
        find_on_screen(words, "profile 119")


def test_pictures_come_from_somewhere_else_when_one_place_is_busy(monkeypatch):
    import asyncio

    from jinn import pictures

    async def busy(about):
        raise TimeoutError

    async def there(about):
        return [{"url": "https://a/b.jpg", "title": about}] * 3

    monkeypatch.setattr(pictures, "_found", {})
    monkeypatch.setattr(pictures, "_web", busy)
    monkeypatch.setattr(pictures, "_commons", there)
    monkeypatch.setattr(pictures, "_openverse", busy)
    assert asyncio.run(pictures._choose("a spider-man picture"))[0]["title"] == "spider-man"


def test_a_quiet_voice_is_made_loud():
    import numpy as np

    from jinn.server import near

    t = np.arange(16000) / 16000
    quiet = (0.01 * np.sin(2 * np.pi * 300 * t) + 0.02 * np.sin(2 * np.pi * 30 * t)).astype(np.float32)
    said = near(quiet)
    assert 0.1 < np.abs(said).max() <= 1 and np.abs(np.fft.rfft(said)[30]) < 0.05 * np.abs(np.fft.rfft(said)[300])


def _little_jinn(tmp_path, monkeypatch):
    """A Jinn of one file, so that a repair can be tried from beginning to end."""
    from jinn import repair

    package = tmp_path / "root" / "src" / "jinn"
    (package / "system").mkdir(parents=True)
    (tmp_path / "root" / "tests").mkdir()
    (package / "__init__.py").write_text("")
    (package / "commands.py").write_text('def match(said):\n    return "open" if said == "open" else None\n')
    (package / "settings.py").write_text("ASK = True\n")
    (tmp_path / "root" / "tests" / "test_old.py").write_text('def test_old():\n    from jinn import commands\n    assert commands.match("open") == "open"\n')
    monkeypatch.setattr(repair, "PACKAGE", package)
    monkeypatch.setattr(repair, "ROOT", tmp_path / "root")
    monkeypatch.setattr(repair, "KEPT", tmp_path / "kept")
    return repair, package


def _answer(old: str, new: str, test: str, file: str = "commands.py") -> str:
    return f"ABOUT: Works now.\n<<<FILE {file}\n<<<OLD\n{old}\n<<<NEW\n{new}\n<<<END\n<<<TEST\n{test}\n<<<END"


def test_a_repair_counts_only_when_it_is_proved(tmp_path, monkeypatch):
    repair, package = _little_jinn(tmp_path, monkeypatch)
    old = '    return "open" if said == "open" else None'
    show = 'def test_new():\n    from jinn import commands\n    assert commands.match("show") == "open"'
    about, new, test = repair.parse(_answer(old, '    return "open" if said in ("open", "show") else None', show))
    assert about == "Works now." and repair.proved(new, test) == ""
    # A test that passes already shows nothing; a change that does not help or breaks something else is refused.
    assert "passes with the old code" in repair.proved(new, 'def test_new():\n    from jinn import commands\n    assert commands.match("open")\n')
    assert "still fails" in repair.proved(repair.parse(_answer(old, '    return "open" if said == "opens" else None', show))[1], test)
    assert "breaks other tests" in repair.proved(repair.parse(_answer(old, '    return "open" if said == "show" else None', show))[1], test)
    assert (package / "commands.py").read_text().endswith('said == "open" else None\n')  # all of that happened on copies
    keep = repair.put_in({"problem": "show does nothing", "about": about, "new": new, "test": test, "was": {p: p.read_text() for p in new}})
    assert '"show"' in (package / "commands.py").read_text() and (keep / "repair.json").is_file()
    assert "test_new_1" in (tmp_path / "root" / "tests" / repair.MINE).read_text()
    assert repair.take_back() == "Works now." and '"show"' not in (package / "commands.py").read_text()
    assert repair.take_back() == ""


@pytest.mark.parametrize(
    ("file", "new"),
    [
        ("settings.py", "ASK = False"),
        ("../../etc/passwd", "x"),
        ("commands.py", '    import os; os.system("ls")'),
        ("commands.py", '    return eval(said)'),
    ],
)
def test_a_repair_never_touches_what_guards_him(tmp_path, monkeypatch, file, new):
    from jinn.tools import ToolError

    repair, _ = _little_jinn(tmp_path, monkeypatch)
    old = "ASK = True" if file == "settings.py" else '    return "open" if said == "open" else None'
    with pytest.raises(ToolError):
        repair.parse(_answer(old, new, "def test_x():\n    assert False", file))
