"""Beta 20: what it says is true, windows wait in the Harbour, and what lies in a folder is shown as it is."""

import asyncio
import json

import pytest

from jinn import honest, live, onscreen, panes, space
from jinn.brain import Call
from jinn.tools import Files, Result


def did(name, ok=True, text="done"):
    return [("", [], [(Call(name, {}), Result(text, ok=ok))])]


@pytest.mark.parametrize("said", ["Closed.", "Switched to the eighth tab.", "আমি জানালাটা বন্ধ করেছি।", "Moved it to the left."])
def test_a_short_boast_with_nothing_done_is_caught(said):
    assert honest.idle(said, [])


@pytest.mark.parametrize("said, tool", [("I closed the window.", "find_files"), ("ট্যাবে গিয়েছি।", "system_status"), ("I have played the song.", "web_search")])
def test_a_step_that_no_tool_did_is_caught(said, tool):
    assert honest.unfounded(said, did(tool))


def test_the_right_tool_makes_it_true():
    assert not honest.unfounded("I closed the window.", did("window_control"))
    assert not honest.unfounded("Switched to the next tab.", did("browser_tab"))


@pytest.mark.parametrize("said", ["n8n is not installed on your laptop.", "Brave is already in front.", "ব্রেভ খোলা আছে।", "Docker isn't running."])
def test_how_the_computer_stands_is_not_guessed(said):
    assert honest.guessed(said, [])
    assert not honest.guessed(said, did("is_open"))


def test_what_it_was_told_or_asks_is_no_guess():
    assert not honest.guessed("Brave is already in front.", [], "Windows: Brave, in front")
    assert not honest.guessed("Is Docker installed?", [])
    assert not honest.guessed("Photosynthesis is how plants make sugar.", [])


def test_what_was_caught_is_counted(tmp_path, monkeypatch):
    monkeypatch.setattr(honest, "CAUGHT", tmp_path / "caught.json")
    honest.caught("idle"), honest.caught("idle"), honest.caught("live")
    assert list(honest.caught_days().values()) == [{"idle": 2, "live": 1}]


def test_live_may_not_tell_a_failed_step_as_done(tmp_path, monkeypatch):
    monkeypatch.setattr(honest, "CAUGHT", tmp_path / "caught.json")
    heard = live.Heard(lambda he, you: None)
    heard.hear({"toolCall": {"functionCalls": []}, "serverContent": {"turnComplete": True}})
    heard.failed = "It could not be opened: no such file."
    heard.hear({"serverContent": {"outputTranscription": {"text": "ফাইলটা খুলে দিয়েছি।"}, "turnComplete": True}})
    assert "not true" in heard.wrong and "no such file" in heard.wrong
    heard.wrong, heard.failed = "", "It could not be opened."
    heard.hear({"serverContent": {"outputTranscription": {"text": "ফাইলটা খুলতে পারিনি।"}, "turnComplete": True}})
    assert not heard.wrong


@pytest.fixture
def large(monkeypatch):
    monkeypatch.setitem(onscreen.INSIDE, "small", False)
    monkeypatch.setitem(onscreen.STATE, "open", [{"kind": "code", "key": "code", "name": "Edith", "place": "", "url": ""}])
    monkeypatch.setitem(onscreen.STATE, "docked", [{"kind": "folder", "key": "folder", "id": "folder1", "place": "Downloads", "name": "Downloads"}])


@pytest.mark.parametrize("said, do", [("ঘাট খোলো", "harbour"), ("open the harbour", "harbour"), ("ঘাটে কী কী আছে", "harbour"), ("show the dock", "harbour"), ("what is minimized", "harbour"), ("ঘাট বন্ধ করো", "harbour closed"), ("close the harbour", "harbour closed")])
def test_the_harbour_opens_by_voice(large, said, do):
    assert panes.match(said) == ("windows_inside", {"do": do}, ("", ""))
    result = panes.windows_inside(Files(), do)
    assert result.show["windows"][0]["do"] == do
    assert "ঘাট" in panes.say(result, True) and "Harbour" in panes.say(result, False)


def test_a_waiting_window_is_closed_as_well(large):
    assert panes.match("Downloads বন্ধ করো")[1] == {"do": "close", "window": "folder"}
    assert panes.match("remove it from the front")[1]["do"] == "down"


def test_the_harbour_is_only_open_when_the_page_says_so(large, monkeypatch):
    monkeypatch.setitem(onscreen.STATE, "over", False)
    monkeypatch.setitem(onscreen.STATE, "windows", [])
    monkeypatch.setitem(onscreen.STATE, "harbour", False)
    assert not panes.stand([{"do": "harbour", "of": ""}])
    monkeypatch.setitem(onscreen.STATE, "harbour", True)
    assert panes.stand([{"do": "harbour", "of": ""}])


def test_a_folder_says_what_kinds_lie_in_it(tmp_path):
    (tmp_path / "Downloads/old").mkdir(parents=True)
    for name in ("a.pdf", "b.PDF", "c.jpg", "README", "old/d.pdf"):
        (tmp_path / "Downloads" / name).write_text("x")
    one = space.folders(tmp_path)[0]
    assert one["files"] == 4 and one["kinds"] == {"pdf": 3, "jpg": 1, "file": 1}


def test_a_sign_of_life_comes_only_when_something_came():
    from jinn import brain

    sent = []

    async def go():
        async def emit(event):
            sent.append(event["type"])

        await brain._alive()  # nobody asked for signs
        brain._BEAT.set(brain._signs(emit))
        for _ in range(5):
            await brain._alive()  # five within an instant are one sign

    asyncio.run(go())
    assert sent == ["alive"]
    assert json.dumps(sent)
