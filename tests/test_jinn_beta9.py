"""Beta 9: a key that runs out, the part in his hand, two hands, and who sits there."""

from __future__ import annotations

import asyncio
import base64
import json
import os
import math
import stat

import pytest
from aiohttp import web

from jinn import brain, commands, face, heard, online, workbench
from jinn.hands import Gestures
from jinn.learning import Learning
from jinn.settings import Settings
from test_jinn_beta5 import hand


# ── The key ───────────────────────────────────────────────────────────────
async def nvidia(status_of):
    """A small NVIDIA of our own: status_of(key, model) says what it answers."""

    async def talk(request):
        body = await request.json()
        status = status_of(request.headers["Authorization"].removeprefix("Bearer "), body["model"])
        if status != 200:
            return web.json_response({}, status=status)
        return web.Response(text='data: {"choices": [{"delta": {"content": "Hello."}}]}\n\ndata: [DONE]\n\n', content_type="text/event-stream")

    app = web.Application()
    app.router.add_post("/chat/completions", talk)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    return runner, f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"


OLD, NEW = "nvapi-" + "o" * 60, "nvapi-" + "n" * 60


@pytest.fixture
def key(tmp_path, monkeypatch):
    file = tmp_path / "nvidia/agent.env"
    file.parent.mkdir()
    file.write_text(f"# mine\nNVIDIA_API_KEY={OLD}\nOTHER=1\n")
    monkeypatch.setattr(brain, "KEY_FILE", file)
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.setenv("JINN_NOTIFY", "no")
    monkeypatch.setitem(online.STATE, "state", "")
    monkeypatch.setitem(brain._BUSY, "until", 0.0)
    return file


def with_nvidia(monkeypatch, status_of, work):
    async def go():
        runner, address = await nvidia(status_of)
        monkeypatch.setattr(brain, "NVIDIA", address)
        try:
            return await work()
        finally:
            await runner.cleanup()

    return asyncio.run(go())


def test_a_dead_key_is_told_apart_from_a_full_server(key, monkeypatch):
    assert with_nvidia(monkeypatch, lambda k, m: 403, online.check) == "refused"
    assert with_nvidia(monkeypatch, lambda k, m: 429, online.check) == "full"
    assert with_nvidia(monkeypatch, lambda k, m: 429 if m == brain.ONLINE_MODEL else 200, online.check) == "works"


def test_a_new_key_is_tried_first_and_then_kept(key, monkeypatch):
    accepts = lambda k, m: 200 if k == NEW else 403  # noqa: E731
    good, said = with_nvidia(monkeypatch, accepts, lambda: online.renew("nvapi-" + "x" * 60))
    assert not good and OLD in key.read_text() and "nvapi" not in said
    good, said = with_nvidia(monkeypatch, accepts, lambda: online.renew(f"  {NEW}\n"))
    assert good and NEW not in said
    assert key.read_text() == f"# mine\nNVIDIA_API_KEY={NEW}\nOTHER=1\n"
    assert OLD in key.with_name("agent.env.save").read_text()
    assert stat.S_IMODE(key.stat().st_mode) == (0o600 if os.name != "nt" else 0o666)  # on Windows his own folder is closed to others, not the file
    assert not with_nvidia(monkeypatch, accepts, lambda: online.renew("hello"))[0]
    assert "nvapi" not in json.dumps(online.shown())


@pytest.mark.parametrize("said", ["Check Nvidia API is running or not.", "Is the NVIDIA API working?", "Has my nvidia key expired", "NVDA API might be expired, but can I do not?", "এনভিডিয়া এপিআই ঠিক আছে কি না"])
def test_he_asks_whether_the_key_works(said):
    quick = commands.match(said)
    assert quick and quick.tool == "check_online_brain"


@pytest.mark.parametrize("said", ["online", "check my email", "Tell me about Nvidia", "nvidia is a company"])
def test_other_words_do_not_check_the_key(said):
    quick = commands.match(said)
    assert not quick or quick.tool != "check_online_brain"


def test_an_ear_that_goes_round_in_a_circle():
    assert len(heard.mend("Yes I pointed it. It s a bit of a bit of a bit of a bit of a bit of a bit of a")) < 45
    assert heard.mend("no no no stop") == "no no no stop"


# ── The part in his hand ──────────────────────────────────────────────────
PICTURE = "data:image/jpeg;base64," + base64.b64encode(b"x" * 300).decode()
CAR = {"thing": "Electric Car", "count": 64, "apart": True, "names": ["Object 1"], "part": {"name": "Object 12", "place": "low at the front left", "size": "about a tenth of the whole", "color": "dark grey"}, "picture": PICTURE}


@pytest.mark.parametrize("said", ["I am holding a part right now. What is this part? Explain me.", "Tell me about the thing I pointed at", "what is this", "আমি যে জিনিসটা পয়েন্ট করেছি সেটা সম্পর্কে বলো", "এটা কী"])
def test_he_asks_about_the_part(said):
    assert workbench.asks_about_part(said)


@pytest.mark.parametrize("said", ["how can I use my hand gesture here", "what time is it", "open this file", "make it bigger", "play this song"])
def test_he_asks_something_else(said):
    assert not workbench.asks_about_part(said)


def test_only_what_is_expected_comes_from_the_page():
    told = workbench.checked(CAR | {"part": CAR["part"] | {"about": "x" * 9000}, "names": ["a" * 99] * 99, "picture": "https://example.org/a.jpg"})
    assert len(told["part"]["about"]) == 400 and len(told["names"]) == 24 and "picture" not in told
    assert workbench.checked("car") is None and workbench.checked({"thing": ""}) is None
    assert "Object 12" not in workbench.known(workbench.checked(CAR), False)


@pytest.mark.parametrize("own", [False, True])
def test_the_part_is_explained_and_his_own_model_stays_here(tmp_path, monkeypatch, own):
    asked = []

    async def far(messages, key, deep, must, plain=False, large=False, **_):
        asked.append(("online", messages, plain))
        yield "That is the front suspension."

    async def near(messages, offered, model, long=False, quick=False):
        asked.append(("here", messages, offered))
        yield "That is the front suspension."

    async def same(model):
        return model

    async def nothing(self, *a):
        return {}

    monkeypatch.setattr(brain, "_nvidia", far)
    monkeypatch.setattr(brain, "_ollama", near)
    monkeypatch.setattr(brain, "fitting", same)
    monkeypatch.setattr(brain.Brain, "_extra", nothing)
    monkeypatch.setattr(brain, "nvidia_key", lambda: "k")
    events = []

    async def emit(event):
        events.append(event)

    jinn = brain.Brain(Learning(tmp_path))
    asyncio.run(jinn.answer("s", "What is this part? Explain me.", emit, None, bench=workbench.checked(CAR | {"own": own})))
    (where, messages, _), = asked
    assert where == ("here" if own else "online")
    assert "PICTURE" not in str(messages) and PICTURE.split(",")[1] in json.dumps(messages)
    assert "".join(e["text"] for e in events if e["type"] == "delta") == "That is the front suspension."
    assert jinn.sessions["s"].turns[-1].stays_here is False  # he may come back to it with any brain


@pytest.mark.parametrize(("name", "asked"), [("Front wheel", ["online with picture", "online"]), ("Object 12", ["online with picture", "here with picture"])])
def test_the_online_eyes_are_closed(tmp_path, monkeypatch, name, asked):
    """With a name the words go online; without one the laptop looks at it, and says that this takes a while."""
    seen = []

    async def far(messages, key, deep, must, plain=False, large=False, **_):
        seen.append("online with picture" if "image_url" in str(messages) else "online")
        if large:
            raise brain.BrainError("content safety screening is temporarily unavailable")
        yield "The wheel."

    async def near(messages, offered, model, long=False, quick=False):
        seen.append("here with picture" if "images" in messages[-1] else "here")
        yield "The wheel."

    async def same(model):
        return model

    async def nothing(self, *a):
        return {}

    for what, instead in (("_nvidia", far), ("_ollama", near), ("fitting", same), ("nvidia_key", lambda: "k")):
        monkeypatch.setattr(brain, what, instead)
    monkeypatch.setattr(brain.Brain, "_extra", nothing)
    said = []

    async def emit(event):
        said.append(event.get("text", ""))

    asyncio.run(brain.Brain(Learning(tmp_path)).answer("s", "What is this part?", emit, None, bench=workbench.checked(CAR | {"part": CAR["part"] | {"name": name}})))
    assert seen == asked and "".join(said).endswith("The wheel.") and ("half a minute" in "".join(said)) is ("here" in asked[-1])


# ── Two hands ─────────────────────────────────────────────────────────────
def act(g, clock, seconds, one, two=None):
    """one, two: functions from 0…1 to a hand."""
    out = []
    n = max(1, round(seconds * 25))
    for i in range(n):
        clock[0] += 0.04
        out += g.see([one(i / n)] + ([two(i / n)] if two else []), clock[0])
    return out


def ready(room=True):
    g, clock = Gestures(), [10.0]
    g.room = room
    act(g, clock, 0.9, lambda t: hand("open", 0.35))
    assert g.awake
    return g, clock


def test_two_hands_turn_roll_and_stretch_the_whole():
    g, clock = ready()
    act(g, clock, 0.5, lambda t: hand("pinch", 0.35), lambda t: hand("pinch", 0.65))
    assert g.both["kind"] == "whole"
    acts = act(g, clock, 0.8, lambda t: hand("pinch", 0.35 - 0.1 * t), lambda t: hand("pinch", 0.65 + 0.1 * t))
    assert g.both["grow"] > 0.25 and abs(g.both["spin"]) < 0.05 and not acts  # in the room the mouse does nothing
    at = g.both["x"]
    act(g, clock, 0.8, lambda t: hand("pinch", 0.25 + 0.12 * t), lambda t: hand("pinch", 0.75 + 0.12 * t))
    assert g.both["x"] - at > 0.06
    spin = g.both["spin"]
    act(g, clock, 1.0, lambda t: hand("pinch", 0.37, 0.6 - 0.15 * t), lambda t: hand("pinch", 0.87, 0.6 + 0.15 * t))
    assert g.both["spin"] - spin > 0.25
    assert not [a for a in act(g, clock, 0.3, lambda t: hand("open", 0.37)) if a.kind in ("click", "down")]


def test_outside_the_room_two_hands_are_the_zoom_of_before():
    g, clock = ready(room=False)
    act(g, clock, 0.4, lambda t: hand("pinch", 0.4), lambda t: hand("pinch", 0.6))
    acts = act(g, clock, 0.8, lambda t: hand("pinch", 0.4 - 0.15 * t), lambda t: hand("pinch", 0.6 + 0.15 * t))
    assert sum(a.by for a in acts if a.kind == "zoom") >= 4


def test_one_hand_holds_a_part_and_the_other_makes_it_larger():
    g, clock = ready()
    act(g, clock, 0.4, lambda t: hand("point", 0.4))
    acts = act(g, clock, 0.8, lambda t: hand("pinch", 0.4))
    assert "down" in [a.kind for a in acts]
    acts = act(g, clock, 0.3, lambda t: hand("pinch", 0.4), lambda t: hand("pinch", 0.6))
    acts += act(g, clock, 0.6, lambda t: hand("pinch", 0.4), lambda t: hand("pinch", 0.6 + 0.2 * t))
    assert g.both["kind"] == "part" and g.both["grow"] > 0.3 and "up" not in [a.kind for a in acts]
    assert [a.kind for a in act(g, clock, 0.3, lambda t: hand("point", 0.4)) if a.kind != "move"] == ["up"]


def test_one_points_and_the_other_clicks():
    g, clock = ready()
    act(g, clock, 0.4, lambda t: hand("point", 0.4))
    act(g, clock, 0.2, lambda t: hand("point", 0.4), lambda t: hand("open", 0.7))
    act(g, clock, 0.2, lambda t: hand("point", 0.4), lambda t: hand("pinch", 0.7))
    acts = act(g, clock, 0.4, lambda t: hand("point", 0.4), lambda t: hand("open", 0.7))
    assert [a.kind for a in acts if a.kind != "move"] == ["click"]
    act(g, clock, 0.4, lambda t: hand("point", 0.4), lambda t: hand("pinch", 0.7))
    acts = act(g, clock, 0.4, lambda t: hand("point", 0.4, 0.6 - 0.1 * t), lambda t: hand("pinch", 0.7))
    acts += act(g, clock, 0.4, lambda t: hand("point", 0.4), lambda t: hand("open", 0.7))
    kinds = [a.kind for a in acts if a.kind != "move"]
    assert kinds[-1] == "up" and "click" not in kinds


def test_open_hands_thrown_apart_and_together():
    g, clock = ready()
    act(g, clock, 0.4, lambda t: hand("open", 0.42), lambda t: hand("open", 0.58))
    acts = act(g, clock, 0.4, lambda t: hand("open", 0.42 - 0.22 * t), lambda t: hand("open", 0.58 + 0.22 * t))
    assert [(a.kind, a.by) for a in acts] == [("spread", 1)]
    act(g, clock, 1.2, lambda t: hand("open", 0.2), lambda t: hand("open", 0.8))
    acts = act(g, clock, 0.4, lambda t: hand("open", 0.2 + 0.22 * t), lambda t: hand("open", 0.8 - 0.22 * t))
    assert [(a.kind, a.by) for a in acts] == [("spread", -1)]


# ── Who sits there ────────────────────────────────────────────────────────
def one(angle):
    return [math.cos(angle), math.sin(angle)] + [0.0] * 126


def seen(angle, **more):
    return {"faces": [{"box": [0.3, 0.2, 0.3, 0.4], "sure": 0.95, "turn": 0.0, "up": 0.6, "light": 120, "print": one(angle)} | more]}


HIM = [one(0.0), one(0.1), one(-0.1)]


@pytest.mark.parametrize(
    ("pictures", "who"),
    [
        ([seen(0.3)] * 2, "owner"),
        ([seen(1.5)] * 6, "other"),
        ([seen(1.5)] * 4, "unsure"),  # too few pictures to send anybody away
        ([seen(1.5, light=20)] * 9, "unsure"),  # too dark for that as well
        ([seen(1.5, turn=0.6)] * 9, "unsure"),
        ([seen(1.5)] * 6 + [seen(1.28)], "unsure"),  # once a little like him
        ([{"faces": []}] * 5, "nobody"),
        ([{"faces": [], "dark": True}] * 5, "dark"),
    ],
)
def test_somebody_is_only_a_stranger_when_that_is_sure(pictures, who):
    assert face.judge(pictures, HIM) == who


def test_a_shaken_head_and_no_other_movement():
    def moves(turns):
        shake, now = face.Shake(), 0.0
        return any([shake(t, now := now + 0.1) for t in turns])

    assert moves([0, 0, 0.3, 0.35, -0.3, -0.35, 0.3, 0.3, 0])
    assert not moves([0, 0, 0.3, 0.35, 0.4, 0.4, 0.3, 0.1, 0])
    assert not moves([0.02, -0.03, 0.05, -0.05] * 8)


@pytest.mark.parametrize(("said", "name"), [("I am Rafi", "Rafi"), ("My name is Tanvir Ahmed.", "Tanvir Ahmed"), ("আমার নাম রাফি", "রাফি"), ("Nadia", "Nadia"), ("I am just looking around", ""), ("I am his friend", ""), ("Open the downloads folder please now", "")])
def test_names_of_guests(said, name):
    assert face.called(said) == name


def test_a_guest_may_talk_and_nothing_more(tmp_path, monkeypatch):
    monkeypatch.setattr(face, "FOLDER", tmp_path / "face")
    monkeypatch.setattr(face, "SETTINGS", Settings(tmp_path / "settings.json"))
    asked = []

    async def far(messages, key, deep, must, plain=False, large=False, **_):
        asked.append((messages, plain))
        yield "Only Saif can ask for that."

    monkeypatch.setattr(brain, "_nvidia", far)
    monkeypatch.setattr(brain, "nvidia_key", lambda: "k")
    who = face.Face()
    who.who = "guest"
    said = []

    async def emit(event):
        said.append(event["text"])

    async def go():
        for text in ("Delete all the files", "I am Rafi", "Delete all the files"):
            await who.answer_guest(text, False, emit)

    asyncio.run(go())
    assert said[0].endswith("Who are you?") and "Rafi" in said[1] and said[2] == "Only Saif can ask for that."
    (messages, plain), = asked
    assert plain and "Saif's laptop" in messages[0]["content"] and "What you know about" not in str(messages)


def test_it_never_looks_before_he_taught_it(tmp_path, monkeypatch):
    monkeypatch.setattr(face, "FOLDER", tmp_path / "face")
    monkeypatch.setattr(face, "SETTINGS", Settings(tmp_path / "settings.json"))
    who = face.Face()
    who.pictures = lambda seconds: pytest.fail("the camera stays off")
    assert asyncio.run(who.look(True)) == ""
    who.keep(HIM)
    assert stat.S_IMODE((tmp_path / "face/him.json").stat().st_mode) == (0o600 if os.name != "nt" else 0o666)  # on Windows his own folder is closed to others, not the file
    assert asyncio.run(who.look(True)) == ""  # taught, but the setting is off


def test_learning_and_then_knowing_him(tmp_path, monkeypatch):
    monkeypatch.setattr(face, "FOLDER", tmp_path / "face")
    monkeypatch.setattr(face, "SETTINGS", Settings(tmp_path / "settings.json"))
    who = face.Face()
    views = iter([[seen(0.0)] * 8, [seen(0.1, turn=0.3)] * 8, [seen(0.1, turn=0.3)] * 3 + [seen(-0.1, turn=-0.3)] * 8, [seen(0.05)] * 8, [seen(0.1)] * 3, [seen(1.5)] * 8, [seen(0.0)] * 3])

    async def pictures(seconds, mirror=False):
        for p in next(views):
            yield p

    who.pictures = pictures

    async def go():
        steps = [s async for s in who.learn()]
        assert steps[-1]["good"] and [s["n"] for s in steps if s["type"] == "step"] == [0, 1, 2, 3]
        assert await who.look(True) == "owner"
        assert await who.look(True) == "other" and who.who == "guest"
        assert await who.look(True) == "owner" and who.who == "owner"

    asyncio.run(go())
    assert len(who.prints) == 12


# ── His yes ───────────────────────────────────────────────────────────────
def test_no_name_is_given_twice():
    """In Beta 8 the judge's cards had a second function called verdict, and it took the place of the one that
    understands "yes": every spoken yes became a no, and nothing complained."""
    import re
    from collections import Counter
    from pathlib import Path

    for file in (Path(brain.__file__).parent / "ui").glob("*.js"):
        if file.name in ("three.js", "temml.js"):
            continue
        names = Counter(re.findall(r"(?m)^  (?:async )?function\*? ?(\w+)\(", file.read_text("utf-8")))
        assert not [n for n, times in names.items() if times > 1], file.name


def test_a_question_is_only_answered_by_yes_or_no():
    from aiohttp.test_utils import TestClient, TestServer

    from jinn import server as jinn_app

    async def go():
        app = jinn_app.create_app()
        answer = app[jinn_app._STATE].questions["q"] = asyncio.get_running_loop().create_future()
        async with TestClient(TestServer(app)) as page:
            for wrong in ({}, "yes", None, 1):
                assert (await page.post("/api/confirm", json={"id": "q", "allow": wrong})).status == 400
            assert not answer.done()
            assert (await page.post("/api/confirm", json={"id": "q", "allow": True})).status == 204
            assert answer.result() is True

    asyncio.run(go())


@pytest.mark.parametrize(("said", "kept"), [("Download folder-এ যাও", True), ("Terminal-টা বন্ধ করো", True), ("দেন swipe up", False), ("দিস one", False)])
def test_english_and_bengali_in_one_sentence(monkeypatch, said, kept):
    """His mix stays as he said it; one English word written in Bengali letters does not."""
    from jinn.speech import ears

    monkeypatch.setattr(ears, "hear", lambda audio, language="auto": ("in English", "en", 1.0))
    monkeypatch.setattr(ears, "_ask", lambda folder, audio: "in English")
    assert (ears.english_first(said, None, "en", None) == said) is kept
