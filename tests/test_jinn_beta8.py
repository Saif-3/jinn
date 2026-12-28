"""Beta 8: sorting a folder, words put right, Jinn's own trained layer, Saif as the judge, the large 3D library."""

from __future__ import annotations

import asyncio
import json
import sqlite3

import numpy as np
import pytest

import jinn.server  # noqa: F401  (all tools)
from jinn import brain, chooser, commands, heard, judge, library, school, tidy
from jinn.learning import Learning
from jinn.tools import TOOLS, Files, ToolError


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(tidy, "LOG", tmp_path / "undo/sorted.json")
    (tmp_path / "Downloads/Images").mkdir(parents=True)
    for name in ("a.jpg", "b.PNG", "c.pdf", "e.md", "h.part", ".hid", "Images/a.jpg"):
        (tmp_path / "Downloads" / name).write_text(name)
    return tmp_path


def test_sorting_moves_everything_once_and_comes_back(home):
    files = Files(home)
    title, detail = tidy._question(files, "Downloads")
    assert title == "Sort 4 files in Downloads?" and "2 to Images" in detail
    said = tidy.sort_folder(files, "Downloads")
    down = home / "Downloads"
    assert said.ok and (down / "Images/a (2).jpg").read_text() == "a.jpg" and (down / "Images/a.jpg").read_text() == "Images/a.jpg"  # nothing written over
    assert (down / "h.part").exists() and (down / ".hid").exists()  # half downloads and hidden files stay
    assert tidy._question(files, "Downloads") is None and "sorted already" in tidy.sort_folder(files, "Downloads").text
    assert "4 files are back" in tidy.undo_sorting(files).text
    assert (down / "a.jpg").read_text() == "a.jpg" and not (down / "Documents").exists() and (down / "Images").exists()


def test_a_project_or_the_home_folder_is_not_sorted(home):
    (home / "Work/.git").mkdir(parents=True)
    for folder in ("Work", "home"):
        with pytest.raises(ToolError):
            tidy.sort_folder(Files(home), folder)


@pytest.mark.parametrize(
    ("said", "tool"),
    [("sort my downloads folder", "sort_folder"), ("Short the downloads", "sort_folder"), ("ডাউনলোড ফোল্ডারটা সর্ট করো", "sort_folder"), ("undo the sorting", "undo_sorting"), ("Read me my email.", "open_website"), ("download any image on my Pictures folder", "download_picture"), ("open my downloads folder", "open_folder")],
)
def test_commands_that_need_no_model(said, tool):
    assert commands.match(heard.mend(said)).tool == tool


@pytest.mark.parametrize(
    ("ear", "meant"),
    [("Fine Fries called Ching", "find files called Jinn"), ("Fine Price Cold Jing", "find files called Jinn"), ("Fine I is called sin.", "find files called Jinn."), ("Fine eyes called gym", "find files called Jinn"), ("Hands are off.", "hand control off"), ("Next shot", "Next short"), ("Open K write.", "Open KWrite.")],
)
def test_misheard_commands_are_put_right(ear, meant):
    assert heard.mend(ear) == meant


@pytest.mark.parametrize("said", ["Open documents folder", "Pause the short", "I want you to do it.", "Find me a good song", "Who is he", "Where are you?", "Tell me a joke", "I don't know.", "Five friends called me", "Fine, this is called rain", "The film is called Sin", "Find the song called King"])
def test_other_sentences_stay_as_they_are(said):
    assert heard.mend(said) == said


def test_the_layer_learns_and_never_gets_worse_unseen(tmp_path, monkeypatch):
    monkeypatch.setattr(chooser, "FOLDER", tmp_path)
    monkeypatch.setattr(school, "FOLDER", tmp_path)
    monkeypatch.setattr(chooser, "_net", {"seen": 0.0})
    rows = [{"text": f"{a} {b}", "tool": t, "from": "x"} for t, a in (("set_volume", "volume louder"), ("open_folder", "open the folder"), ("talk", "tell me a story")) for b in "abcdefghij"]
    (tmp_path / "chooser.jsonl").write_text("\n".join(map(json.dumps, rows)))
    (tmp_path / "massive.json").write_text("[]")
    (tmp_path / "wishes-second.json").write_text(json.dumps([{"wish": "make the volume louder now", "tool": "set_volume"}, {"wish": "open that folder please", "tool": "open_folder"}]))

    async def points(texts, question=False):
        rng = [np.random.default_rng(sum(map(ord, t))) for t in texts]
        out = np.stack([r.normal(size=256) for r in rng]).astype(np.float32)
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    monkeypatch.setattr(chooser, "embed", points)
    told = asyncio.run(chooser.train(lambda _: None))
    assert told["exams"]["second"]["right"] == 2 and told["used"]
    assert asyncio.run(chooser.pick("volume louder please"))[0][0] == "set_volume"
    good = (tmp_path / "chooser.npz").read_bytes()
    (tmp_path / "chooser.jsonl").write_text("\n".join(json.dumps(r | {"tool": "talk" if r["tool"] == "set_volume" else "set_volume"}) for r in rows))  # wrong lessons
    assert not asyncio.run(chooser.train(lambda _: None))["used"] and (tmp_path / "chooser.npz").read_bytes() == good


def test_the_small_brain_gets_fewer_tools_when_the_layer_is_sure():
    assert brain.narrowed(["find_files", "read_file"], [("open_folder", 0.9), ("talk", 0.05)]) == ["open_folder"]
    assert brain.narrowed(["find_files"], [("open_folder", 0.5), ("read_file", 0.2)]) == ["open_folder", "read_file", "find_files"]
    assert brain.narrowed(["find_files"], []) == ["find_files"]
    assert "open_folder" in brain.hint([("open_folder", 0.9)]) and not brain.hint([("talk", 0.99)])


@pytest.mark.parametrize("said", ["I am starting now.", "I will sort your Downloads folder first.", "I found five scores.", "ঠিক আছে, মনে রাখলাম।"])
def test_promises_without_a_deed_are_caught(said):
    assert brain._CLAIM.search(brain._nfc(said))


def test_saif_judges_and_the_brain_tries_again(tmp_path, monkeypatch):
    for module in (judge, school, chooser):
        monkeypatch.setattr(module, "FOLDER", tmp_path)
    asked = []

    async def pupil(who, prompt, words=400):
        asked.append((who, prompt))
        return "সালাম সবচেয়ে খাটো।"

    async def ready(who):
        return True

    monkeypatch.setattr(school, "ask_pupil", pupil)
    monkeypatch.setattr(school, "pupil_ready", ready)
    learning = Learning(tmp_path / "learning")
    judge._save([{"id": "1", "kind": "answer", "time": 1, "question": "সবচেয়ে খাটো কে?", "answers": [{"who": "gemma", "said": "রহিম"}]}, {"id": "2", "kind": "wish", "time": 1, "question": "ওইটা সামনে আনো", "choices": ["window_control", "open_file"]}])
    assert judge.shown()["waiting"] == 2
    told = asyncio.run(judge.decide("1", learning, who="gemma", ok=False, right="সালাম"))
    assert told["done"] and "সালাম" in told["again"] and "সালাম" in asked[0][1]
    lesson = next(iter(learning.lessons.values()))
    assert lesson["public"] is False  # his words stay here unless he allows it
    asyncio.run(judge.decide("2", learning, tool="window_control"))
    assert chooser._rows("judged.jsonl")[0]["tool"] == "window_control" and judge.shown()["waiting"] == 0
    with pytest.raises(KeyError):
        asyncio.run(judge.decide("nothing", learning, ok=True))


def test_the_large_library_finds_by_name(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "INDEX", tmp_path / "library.sqlite")
    assert library.search("steam engine") == []
    base = sqlite3.connect(library.INDEX)
    base.execute("create virtual table models using fts5(name, tags, id unindexed, shelf unindexed, likes unindexed, faces unindexed, size unindexed, licence unindexed, maker unindexed, tokenize='porter unicode61')")
    base.executemany("insert into models values (?,?,?,?,?,?,?,?,?)", [("Steam Engine", "train", "a", "000-000", 50, 40000, 5, "by", "Ann"), ("Kitchen", "steam engine", "b", "000-000", 900, 40000, 5, "by", "Bob"), ("Steam engines of 1890, wheel only, broken", "", "c", "000-001", 1, 40000, 5, "cc0", "Cy")])
    base.commit()
    assert [one["id"] for one in library.search("a steam engine")][0] == "a"
    assert library.search("zebra") == []


def test_new_tools_ask_first():
    assert all(TOOLS[name].confirm for name in ("sort_folder", "download_picture"))


def test_a_full_server_hands_over_to_the_smaller_one():
    """The large online brain is full: the smaller one answers, and the laptop's slow one is not needed."""
    from aiohttp import web

    asked = []

    async def talk(request):
        model = (await request.json())["model"]
        asked.append(model)
        if model == brain.ONLINE_MODEL:
            return web.json_response({}, status=429)
        words = json.dumps({"choices": [{"delta": {"content": "Hello."}}]})
        return web.Response(text=f"data: {words}\n\ndata: [DONE]\n\n", content_type="text/event-stream")

    async def run():
        app = web.Application()
        app.router.add_post("/chat/completions", talk)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        before, brain.NVIDIA = brain.NVIDIA, f"http://127.0.0.1:{port}"
        brain._BUSY["until"] = 0.0
        try:
            for _ in range(2):
                assert [x async for x in brain._nvidia([{"role": "user", "content": "hi"}], "k", False, False)] == ["Hello."]
        finally:
            brain.NVIDIA = before
            brain._BUSY["until"] = 0.0
            await runner.cleanup()

    import asyncio

    asyncio.run(run())
    assert asked == [brain.ONLINE_MODEL, brain.ONLINE_RESERVE, brain.ONLINE_RESERVE]  # the second question does not knock at the full one again
    assert brain._BUSY["answered"] == brain.ONLINE_RESERVE


@pytest.mark.parametrize(("said", "thing"), [("tear apart a laptop", "laptop"), ("tare apart a laptop", "laptop"), ("show me a laptop that i can tear apart", "laptop"), ("dismantle a car", "car"), ("I want to see inside a phone", "phone"), ("Take the Iron Man suit apart.", "iron man suit"), ("Can you break a camera apart?", "camera")])
def test_words_for_the_workbench(said, thing):
    quick = commands.match(said)
    assert quick and quick.tool == "take_apart" and quick.values["thing"].lower() == thing


@pytest.mark.parametrize("said", ["show me inside my downloads", "Look inside the folder", "tear it apart", "They were torn apart by the war"])
def test_not_for_the_workbench(said):
    quick = commands.match(said)
    assert not quick or quick.tool != "take_apart"


def test_the_name_of_a_tool_is_never_an_answer(tmp_path, monkeypatch):
    """The laptop's model answered "system_status" to him. It gets a second chance, and then an honest sentence."""
    import asyncio

    tries = []

    async def local(messages, offered, model, long=False, quick=False):
        tries.append(list(offered))
        yield "system_status"

    async def same(model):
        return model

    async def extra(self, *a):
        return {"picks": [("take_apart", 0.45), ("power", 0.1)]}

    monkeypatch.setattr(brain, "_ollama", local)
    monkeypatch.setattr(brain, "fitting", same)
    monkeypatch.setattr(brain.Brain, "_extra", extra)
    monkeypatch.setattr(brain, "nvidia_key", lambda: None)
    said = []

    async def emit(event):
        if event.get("type") == "delta":
            said.append(event["text"])

    async def ask(*a):
        return False

    b = brain.Brain(Learning(tmp_path))
    asyncio.run(b.answer("s", "I would like the laptop in pieces", emit, ask))
    assert "system_status" not in "".join(said) and "".join(said)
    assert tries[-1] == ["take_apart"]
