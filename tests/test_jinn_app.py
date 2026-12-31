"""Tests for the Jinn text-chat server. Ollama and TTS are fakes here (component
tests); the real engines are exercised separately in the browser check."""

from __future__ import annotations

import asyncio
import io
import json
import sys
import wave

import numpy as np
import pytest

pytest.importorskip("aiohttp")
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from jinn import brain
from jinn import server as jinn_app


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """No test may reach NVIDIA or write to Saif's real learning folder."""
    monkeypatch.setattr(brain, "nvidia_key", lambda: None)
    monkeypatch.setattr("jinn.learning.DEFAULT_FOLDER", tmp_path / "learning")
    monkeypatch.setattr(jinn_app.SETTINGS, "file", tmp_path / "settings.json")


class FakeOllama:
    def __init__(self):
        self.requests = []
        self.chunks = ["ঢা", "কা", "।"]
        self.mode = "ok"
        self.closed_early = asyncio.Event()

    async def tags(self, request):
        return web.json_response({"models": [{"name": brain.MODEL}]})

    async def chat(self, request):
        self.requests.append(await request.json())
        if self.mode == "http500":
            return web.json_response({"error": "boom"}, status=500)
        resp = web.StreamResponse()
        await resp.prepare(request)

        async def line(obj):
            await resp.write(json.dumps(obj, ensure_ascii=False).encode() + b"\n")

        try:
            if self.mode == "slow":
                for _ in range(200):
                    await line({"message": {"content": "x"}, "done": False})
                    await asyncio.sleep(0.02)
            if self.mode == "midfail":
                await line({"message": {"content": "half"}, "done": False})
                await line({"error": "model crashed"})
                return resp
            for c in [] if self.mode == "empty" else self.chunks:
                await line({"message": {"content": c}, "done": False})
            await line({"message": {"content": ""}, "done": True})
        except (ConnectionResetError, asyncio.CancelledError):
            self.closed_early.set()
            raise
        return resp


def run(coro_fn, monkeypatch, synthesize=None):
    async def go():
        fake = FakeOllama()
        up = web.Application()
        up.router.add_get("/api/tags", fake.tags)
        up.router.add_post("/api/chat", fake.chat)
        async with TestServer(up) as upstream:
            monkeypatch.setattr(brain, "OLLAMA", str(upstream.make_url("")).rstrip("/"))
            monkeypatch.setattr(brain, "free_memory", lambda: 99.0)  # how full the laptop is does not choose the model here
            server = TestServer(jinn_app.create_app(synthesize=synthesize), host="127.0.0.1")
            async with TestClient(server) as client:
                await coro_fn(client, fake)

    asyncio.run(asyncio.wait_for(go(), 30))


async def chat(client, text, session="s1", **kw):
    r = await client.post("/api/chat", json={"text": text, "session": session}, **kw)
    assert r.status == 200, await r.text()
    return [json.loads(x) for x in (await r.text()).splitlines() if x.strip()]


def test_the_page_and_only_its_own_files_are_served(monkeypatch):
    async def t(client, fake):
        body = await (await client.get("/")).text()
        for name, kind in (("ui.css", "text/css"), ("scene.js", "javascript"), ("app.js", "javascript")):
            assert f"/ui/{name}" in body
            got = await client.get(f"/ui/{name}")
            assert got.status == 200 and kind in got.headers["Content-Type"]
        for name in ("..%2Fbrain.py", "brain.py", "%2Fetc%2Fpasswd", "nothing.js"):
            assert (await client.get(f"/ui/{name}")).status == 404

    run(t, monkeypatch)


def test_what_was_said_before_can_be_read_and_searched(monkeypatch, tmp_path):
    async def t(client, fake):
        await chat(client, "the first question about mangoes")
        await chat(client, "another one")
        past = await (await client.get("/api/history")).json()
        assert [turn["question"] for turn in past["turns"]] == ["the first question about mangoes", "another one"] and past["more"] is False
        found = await (await client.get("/api/history", params={"find": "MANGOES first"})).json()
        assert len(found["turns"]) == 1
        assert (await client.get("/api/history?before=x")).status == 400

    run(t, monkeypatch)


def test_settings_accept_only_what_exists(monkeypatch, tmp_path):
    monkeypatch.setattr(jinn_app.SETTINGS, "file", tmp_path / "settings.json")

    async def t(client, fake):
        assert (await (await client.get("/api/settings")).json())["ask"] == "matters"
        assert (await (await client.post("/api/settings", json={"name": "ask", "value": "all"})).json())["ask"] == "all"
        for name, value in (("ask", "never"), ("own_folder", 1), ("nothing", True), ("youtube", ["firefox"])):
            assert (await client.post("/api/settings", json={"name": name, "value": value})).status == 400
        assert (await (await client.get("/api/settings")).json())["ask"] == "all"

    run(t, monkeypatch)


def test_reply_text_is_exactly_what_the_model_produced(monkeypatch):
    async def t(client, fake):
        ev = await chat(client, "বাংলাদেশের রাজধানী কী?")
        assert "".join(e["text"] for e in ev if e["type"] == "delta") == "ঢাকা।"
        assert ev[-1]["type"] == "done" and ev[-1]["language"] == "bn"
        sent = fake.requests[0]
        assert sent["model"] == brain.MODEL and sent["think"] is False
        assert sent["messages"][0]["role"] == "system"
        assert sent["messages"][-1]["role"] == "user"
        assert sent["messages"][-1]["content"].startswith("বাংলাদেশের রাজধানী কী?")
        await chat(client, "next")
        assert fake.requests[1]["messages"][1]["content"] == "বাংলাদেশের রাজধানী কী?"

    run(t, monkeypatch)


def test_history_is_sent_is_per_session_and_is_capped(monkeypatch):
    async def t(client, fake):
        for i in range(8):
            await chat(client, f"q{i}", "a")
        msgs = fake.requests[-1]["messages"]
        assert len(msgs) == 1 + 2 * jinn_app.brain.LOCAL_TURNS + 1
        assert msgs[1]["content"] == "q2" and msgs[2]["role"] == "assistant"
        await chat(client, "other", "b")
        # A new window goes on where the last one stopped (29 Dec 2026: “it does not hold memory”).
        assert [m["content"] for m in fake.requests[-1]["messages"] if m["role"] == "user"][:-1][-1] == "q7"
        assert (await client.delete("/api/session/a")).status == 204

    run(t, monkeypatch)


@pytest.mark.parametrize("mode", ["http500", "midfail", "empty"])
def test_failures_are_reported_and_not_remembered(monkeypatch, mode):
    async def t(client, fake):
        fake.mode = mode
        ev = await chat(client, "hi")
        assert ev[-1]["type"] == "error" and ev[-1]["message"]
        assert not any(e["type"] == "done" for e in ev)
        fake.mode = "ok"
        await chat(client, "again")
        assert len(fake.requests[-1]["messages"]) == 2

    run(t, monkeypatch)


def test_ollama_down_is_an_error_not_a_canned_answer(monkeypatch):
    async def t(client, fake):
        monkeypatch.setattr(brain, "OLLAMA", "http://127.0.0.1:9")
        ev = await chat(client, "hi")
        assert [e["type"] for e in ev if e["type"] != "mood"] == ["error"]
        h = await (await client.get("/api/health")).json()
        assert h["ollama"] is False and h["model_ready"] is False

    run(t, monkeypatch)


def test_disconnect_stops_generation_and_frees_the_lock(monkeypatch):
    async def t(client, fake):
        fake.mode = "slow"
        r = await client.post("/api/chat", json={"text": "long", "session": "s"})
        await r.content.readline()
        r.close()
        await asyncio.wait_for(fake.closed_early.wait(), 5)
        fake.mode = "ok"
        await asyncio.wait_for(chat(client, "and then", "s"), 5)
        assert len(fake.requests[-1]["messages"]) == 2

    run(t, monkeypatch)


def test_rejects_foreign_host_origin_type_and_bad_input(monkeypatch):
    async def t(client, fake):
        good = {"text": "hi", "session": "s"}
        assert (await client.get("/", headers={"Host": "evil.example"})).status == 403
        assert (await client.post("/api/chat", json=good, headers={"Origin": "http://evil.example"})).status == 403
        assert (await client.post("/api/chat", json=good, headers={"Origin": "http://127.0.0.1:1"})).status == 403
        own = f"http://127.0.0.1:{client.port}"
        assert (await client.post("/api/chat", json=good, headers={"Origin": own})).status == 200
        assert (await client.post("/api/chat", data="{}", headers={"Content-Type": "text/plain"})).status == 415
        for bad in ({}, [], {"text": "  ", "session": "s"}, {"text": "a" * (jinn_app.MAX_PASTED + 1), "session": "s"},
                    {"text": 5, "session": "s"}, {"text": "a", "session": ""}, {"text": "a", "session": "s" * 65}):
            assert (await client.post("/api/chat", json=bad)).status == 400, bad
        assert (await client.post("/api/chat", data="{", headers={"Content-Type": "application/json"})).status == 400
        r = await client.get("/api/health")
        assert "Access-Control-Allow-Origin" not in r.headers

    run(t, monkeypatch)


def test_speak_picks_language_stays_offline_and_returns_wav(monkeypatch):
    calls = []

    def synth(text, **kw):
        calls.append((text, kw))
        return {"audio": np.array([0, 0.5, 2.0, -2.0], dtype=np.float32), "sample_rate": 24000, "backend": "fake"}

    async def t(client, fake):
        r = await client.post("/api/speak", json={"text": "**আমি** জিন https://x.y/z"})
        assert r.status == 200 and r.headers["Content-Type"].startswith("audio/wav")
        with wave.open(io.BytesIO(await r.read())) as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 24000, 4)
            pcm = np.frombuffer(w.readframes(4), dtype="<i2")
        assert pcm[2] == 32767 and pcm[3] <= -32767
        assert calls[0] == ("আমি জিন", {"language": "bn", "connectivity": "OFFLINE_ONLY"})
        await client.post("/api/speak", json={"text": "Hello"})
        assert calls[1][1]["language"] == "en"
        assert (await client.post("/api/speak", json={"text": "** ##"})).status == 400

    run(t, monkeypatch, synth)


def test_speak_failure_is_reported(monkeypatch):
    def synth(text, **kw):
        raise RuntimeError("no voice model")

    async def t(client, fake):
        r = await client.post("/api/speak", json={"text": "Hello"})
        assert r.status == 500 and "no voice model" in (await r.json())["error"]

    run(t, monkeypatch, synth)


@pytest.mark.parametrize(
    "text,expected",
    [("তুমি কে?", "bn"), ("tumi ki korte paro?", "bn"), ("Amar naam Saif", "bn"), ("What is the capital?", "en"),
     ("Python দিয়ে লেখো", "bn"), ("Write a sort function in Python", "en"), ("2+2", "en")],
)
def test_reply_language(text, expected):
    assert brain.reply_language(text) == expected


def test_long_speech_is_split_without_losing_words():
    text = "One two three. " * 60 + "x" * 700
    parts = jinn_app.split_for_speech(text)
    assert max(map(len, parts)) <= jinn_app.SPEECH_CHUNK
    assert "".join("".join(parts).split()) == "".join(text.split())


def test_listen_validates_and_reports(monkeypatch, tmp_path):
    heard = []

    def fake(recording, language):
        heard.append((recording, language))
        if recording == b"bad":
            raise ValueError("cannot decode")
        return "hello"

    async def go():
        server = TestServer(jinn_app.create_app(transcribe=fake), host="127.0.0.1")
        async with TestClient(server) as c:
            async def listen(data, lang="en", kind="audio/webm"):
                return await c.post(f"/api/listen?language={lang}", data=data, headers={"Content-Type": kind})

            r = await listen(b"sound", "bn", "audio/webm;codecs=opus")
            assert r.status == 200 and (await r.json())["text"] == "hello"
            assert heard == [(b"sound", "bn")]
            assert (await listen(b"x", "fr")).status == 400
            assert (await listen(b"")).status == 400
            assert (await listen(b"x", kind="application/json")).status == 415
            assert (await listen(b"x" * (jinn_app.MAX_AUDIO_BYTES + 1))).status == 413
            r = await listen(b"bad")
            assert r.status == 500 and "cannot decode" in (await r.json())["error"]
        monkeypatch.setattr(jinn_app, "HEAR_BN", str(tmp_path / "missing"))
        monkeypatch.setattr(jinn_app.ears, "installed", lambda: False)
        async with TestClient(TestServer(jinn_app.create_app(), host="127.0.0.1")) as c:
            r = await c.post("/api/listen?language=bn", data=b"x", headers={"Content-Type": "audio/webm"})
            assert r.status == 503 and "Bangla" in (await r.json())["error"]

    asyncio.run(asyncio.wait_for(go(), 30))


@pytest.mark.skipif(sys.platform == "win32", reason="these are words for bash")
def test_terminal_runs_and_remembers_the_folder(monkeypatch):
    async def t(client, fake):
        async def run_line(line):
            r = await client.post("/api/terminal", json={"text": line, "session": "t"})
            return [json.loads(x) for x in (await r.text()).splitlines()]

        out = await run_line("cd /usr && echo hi && false")
        assert "".join(e["text"] for e in out if e["type"] == "out") == "hi\n"
        assert out[-1] == {"type": "end", "code": 1, "folder": "/usr"}
        assert (await run_line("pwd"))[0]["text"] == "/usr\n"

    run(t, monkeypatch)


def test_confirm_and_feedback_reject_unknown_ids(monkeypatch):
    async def t(client, fake):
        assert (await client.post("/api/confirm", json={"id": "x", "allow": True})).status == 404
        assert (await client.post("/api/feedback", json={"turn": "x", "good": True})).status == 404
        done = (await chat(client, "hi"))[-1]
        r = await client.post("/api/feedback", json={"turn": done["turn"], "good": False, "correction": "better"})
        assert (await r.json())["learned"] is True

    run(t, monkeypatch)


def test_a_knock_is_not_a_voice():
    pytest.importorskip("faster_whisper")
    t = np.arange(16000) / 16000
    knock = 0.5 * np.exp(-t * 40) * np.sin(2 * np.pi * 180 * t)

    async def go():
        async with TestClient(TestServer(jinn_app.create_app(), host="127.0.0.1")) as client:
            headers = {"Content-Type": "audio/wav"}
            reply = await client.post("/api/voice", data=jinn_app._wav(knock, 16000), headers=headers)
            assert reply.status == 200 and (await reply.json())["voice"] == 0
            assert (await client.post("/api/voice", data=b"not sound", headers=headers)).status == 400

    asyncio.run(go())
