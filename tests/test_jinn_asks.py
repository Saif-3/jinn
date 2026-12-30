"""A question for his yes lies in front of everything, and half a sentence is no order."""

import asyncio
import json

import pytest

from jinn import brain
from jinn import server as jinn_app
from test_jinn_app import run
from test_jinn_brain import home, talk, text_of  # noqa: F401


@pytest.mark.parametrize("allow", [True, False])
def test_the_window_is_called_before_he_is_asked(monkeypatch, allow):
    knocked = []
    monkeypatch.setattr(jinn_app.door, "knock", lambda wish: knocked.append(wish["what"]) or True)

    async def answer(self, session, text, emit, ask, **more):
        said = await ask("Move this to Trash?", "a.txt", "মুছব?")
        await emit({"type": "delta", "text": "yes" if said else "no"})
        await emit({"type": "done"})

    monkeypatch.setattr(brain.Brain, "answer", answer)

    async def t(client, fake):
        r = await client.post("/api/chat", json={"text": "delete a.txt", "session": "s1"})
        said = ""
        async for line in r.content:
            event = json.loads(line)
            if event["type"] == "confirm":
                assert knocked == ["asks"]  # it lies in front already when the question comes
                assert (await client.post("/api/confirm", json={"id": event["id"], "allow": allow})).status == 204
            said += event.get("text", "")
        await asyncio.sleep(0.05)
        assert said == ("yes" if allow else "no") and knocked == ["asks", "asked"]

    run(t, monkeypatch)


def test_half_a_sentence_is_told_to_the_brain_as_one(monkeypatch, tmp_path, home):  # noqa: F811
    models, events, _, _ = talk(monkeypatch, tmp_path, home, ["Which folder do you mean?"], [], "open the folder and", spoken=True, half=True)
    assert "probably broke off" in models.sent_online[0] and "Understand first, then act" in models.sent_online[0] and text_of(events) == "Which folder do you mean?"
    models, *_ = talk(monkeypatch, tmp_path, home, ["ok"], [], "tell me about the moon and its phases", spoken=True)
    assert "probably broke off" not in models.sent_online[0]


def test_what_ends_something_needs_more_than_the_second_ear(monkeypatch, tmp_path, home):  # noqa: F811
    seen = []

    async def use(self, call, files, emit, ask, bengali=False):
        seen.append(call.name)
        return brain.Result("ok")

    monkeypatch.setattr(brain.Brain, "_use", use)
    talk(monkeypatch, tmp_path, home, ["Do you mean the computer?"], [], "shoot town the lap up", spoken=True, other="shut down the laptop")
    assert "power" not in seen


@pytest.mark.parametrize("said, asks", [("ওটা মুছে দাও", "কোনটা মুছব"), ("delete it", "Which one"), ("এটা পাঠিয়ে দাও", "কী পাঠাব")])
def test_it_without_anything_that_it_could_mean(monkeypatch, tmp_path, home, said, asks):  # noqa: F811
    monkeypatch.setitem(brain.onscreen.STATE, "open", [])
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [], [], said, spoken=True)
    assert asks in text_of(events) and not models.sent_online


def test_it_means_what_lies_open(monkeypatch, tmp_path, home):  # noqa: F811
    monkeypatch.setitem(brain.onscreen.STATE, "open", [{"kind": "file", "name": "a.txt"}])
    models, *_ = talk(monkeypatch, tmp_path, home, ["ok"], [], "delete it")
    assert models.sent_online


def test_half_a_sentence_does_nothing_whatever_the_brain_wants(monkeypatch, tmp_path, home):  # noqa: F811
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [("list_folder", {"folder": "Downloads"}), "ডাউনলোড ফোল্ডারের কী করব?"], [], "ডাউনলোড ফোল্ডারের", spoken=True, half=True)
    assert text_of(events) == "ডাউনলোড ফোল্ডারের কী করব?" and not any(e["type"] == "tool" for e in events)


def test_half_a_sentence_starts_no_quick_command(monkeypatch, tmp_path, home):  # noqa: F811
    models, events, _, _ = talk(monkeypatch, tmp_path, home, ["And then?"], [], "open downloads", spoken=True, half=True)
    assert text_of(events) == "And then?" and not any(e["type"] == "tool" for e in events)


def test_a_brain_that_insists_is_stopped(monkeypatch, tmp_path, home):  # noqa: F811
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [("list_folder", {"folder": "Downloads"})] * 2, [], "ডাউনলোড ফোল্ডারের", spoken=True, half=True)
    assert "তারপর?" in text_of(events) and not any(e["type"] == "tool" for e in events)
