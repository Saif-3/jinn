import shutil
"""Pages and programs that the small brain makes: the parts that need no model."""

import asyncio
import json

import pytest

from jinn import brain, page, program, study, tools  # noqa: F401  (brain adds the tools)
from jinn.tools import Files

PLAN = {
    "name": "Cha Ghor Landing", "headline": "Tea worth stopping traffic for", "intro": "Boiled slowly, open 6 AM to 10 PM.", "button": "See the menu",
    "colour": "amber", "mode": "dark", "scene": "grid", "feeling": "bold", "drawing": "gear", "demo_title": "Orders",
    "demo": [{"what": "Dudh cha", "state": "30 taka"}, {"what": "Lebu cha", "state": "ready"}, {"what": "Malai cha", "state": "ready"}],
    "words": ["Dudh cha", "Lebu cha", "Malai cha", "Ada cha"],
    "sections": [
        {"kind": "list", "heading": "Our tea", "items": [{"title": "Dudh cha", "text": "Milk <b>& sugar</b>"}, {"title": "Lebu cha", "text": "Lime, ৳20"}, {"title": "Ada cha", "text": "Ginger"}]},
        {"kind": "list", "heading": "Why us", "items": [{"title": "Fresh leaves", "text": "Every day"}, {"title": "Fast", "text": "Two minutes"}, {"title": "Call us", "text": "+880 1711-000000"}]},
        {"kind": "steps", "heading": "How we boil", "items": [{"title": "Leaves", "text": "From Sylhet"}, {"title": "Boil", "text": "Slowly"}, {"title": "Pour", "text": "From high"}]},
    ],
    "closing": "The kettle is on", "closing_text": "Come to [address].",
}  # fmt: skip


def plan(said="tea stall Cha Ghor"):
    return page.tidy(json.loads(json.dumps(PLAN)), said)


def test_invented_facts_become_gaps_but_his_own_stay():
    text = json.dumps(plan(), ensure_ascii=False)
    assert "taka" not in text and "৳20" not in text and "1711" not in text and "6 AM" not in text
    assert "[price]" in text and "[phone]" in text and "[hours]" in text
    assert "৳20" in json.dumps(plan("tea stall, lebu cha ৳20"), ensure_ascii=False)


def test_plan_is_tidied():
    tidy = plan()
    assert tidy["name"] == "Cha Ghor" and tidy["drawing"] == "cup" and tidy["scene"] == "steam"
    assert len({part["kind"] for part in tidy["sections"]}) == 3  # no two sections look the same


def test_page_is_complete_and_keeps_its_plan():
    built = page.build(plan())
    whole = tools.with_kit(built)
    assert "jinn-kit" not in whole and "data-scene" in whole and whole.count("<h1") == 1 and whole.rstrip().endswith("</html>")
    assert "<b>& sugar" not in built  # what the model writes is text, never markup
    assert page.plan_in(whole)["headline"] == PLAN["headline"]
    assert tools.without_kit(whole).count("<style") == 0 and len(tools.without_kit(whole)) < len(whole) / 2


@pytest.mark.parametrize(("said", "key", "value"), [("make it green", "colour", "green"), ("রঙটা নীল করো", "colour", "blue"), ("light mode please", "mode", "light"), ("ডার্ক করে দাও", "mode", "dark")])
def test_quick_changes_need_no_model(said, key, value):
    start = plan() | {"mode": "light" if value == "dark" else "dark"}
    assert page._quick(start, said)[key] == value


@pytest.mark.parametrize("text", ["Build a landing page for a tea stall", "আমার দোকানের জন্য একটা ওয়েবসাইট বানাও", "ekta landing page banaw"])
def test_wants_page(text):
    assert page.WANTS_PAGE.search(brain._nfc(text))


@pytest.mark.parametrize("text", ["What is a web page?", "Open the website of BBC", "ওয়েবসাইটটা খোলো"])
def test_does_not_want_page(text):
    assert not page.WANTS_PAGE.search(brain._nfc(text))


@pytest.mark.parametrize("text", ["Write a Python script that counts words in a text file", "একটা স্নেক গেম বানাও", "make a calculator web page in html", "create a bash script for backup"])
def test_wants_program(text):
    assert program.wanted(brain._nfc(text))


@pytest.mark.parametrize("text", ["What is Python?", "Write a poem about rain", "Create a text file with today's plan", "ক্যালকুলেটর খোলো"])
def test_does_not_want_program(text):
    assert not program.wanted(brain._nfc(text))


def test_code_and_mistakes():
    assert program._code("Sure!\n```python\nprint(1)\n```\nDone") == "print(1)\n"
    good = "<html><body><button id='a'>x</button><script>document.getElementById('a').onclick = () => {}</script></body></html>"
    assert program._mistake_in_page(good) == ""
    assert "“b”" in program._mistake_in_page(good.replace("getElementById('a')", "getElementById('b')"))
    assert "stops in the middle" in program._mistake_in_page("<html><body>")


def test_program_place(tmp_path):
    files = Files(tmp_path)
    (tmp_path / "Documents").mkdir()
    assert program._place(files, "write a python script Documents/tools/count.py")[0] == tmp_path / "Documents/tools/count.py"
    assert program._place(files, "একটা স্নেক গেম বানাও")[0].suffix == ".html"


@pytest.mark.skipif(not shutil.which("bwrap"), reason="needs bubblewrap")
def test_small_brain_corrects_its_program(tmp_path, monkeypatch):
    answers = iter(["```python\nprint(1/0)\n```", "```python\nprint('works')\n```"])

    async def write(_):
        return next(answers)

    async def nothing(*_, **__):
        return []

    monkeypatch.setattr(program, "_write", write)
    monkeypatch.setattr("jinn.knowledge.Net.near", nothing)
    monkeypatch.setattr("jinn.knowledge.Net.add", nothing)
    files = Files(tmp_path)
    result = asyncio.run(program.write_program(files, "write a python script Documents/a.py"))
    assert "works" in result.text and "2 tries" in result.text
    assert "works" in (tmp_path / "Documents/a.py").read_text()


def test_study_looks_on_github_by_itself():
    record = {"read": {}, "wishes": [{"field": "css", "query": "container queries"}]}
    field, source, at = study._on_github(record)
    assert source.startswith("github:") and at == 0
    record["read"] = {f"github:{q}": -1 for queries in study.FIND.values() for q in queries}
    assert study._on_github(record) == ("css", "github:container queries", 0)


def test_game_rules_become_a_page():
    rules = "// title: Snake\n// hint: Eat\n// hue: 140\nGame({ cols: 10, rows: 10, start(g) {}, tick(g) {}, draw(g) {} });\n"
    assert program._mistake_in_game(rules) == ""
    whole = tools.with_kit(program._game_page(rules))
    assert "function Game(" in whole and "<title>Snake</title>" in whole and "--hue:140" in whole
    assert "jinn-game" in tools.without_kit(whole) and "function Game(" not in tools.without_kit(whole)
    assert "document." in program._mistake_in_game(rules + "document.body")
    assert "Game({" in program._mistake_in_game("let a = 1;")


def test_writing_into_a_file_never_wipes_it_out(tmp_path, monkeypatch):
    from jinn import desk

    monkeypatch.setattr(desk, "UNDO", tmp_path / "undo")
    files = Files(tmp_path)
    tools.write_file(files, "Documents/a.txt", "first")
    files.asked = "in this file write second"
    desk.edit_file(files, "Documents/a.txt", "second", "everything")
    assert (tmp_path / "Documents/a.txt").read_text() == "first\nsecond"
    files.asked = "replace it with third"
    desk.edit_file(files, "Documents/a.txt", "third", "everything")
    assert (tmp_path / "Documents/a.txt").read_text() == "third"


def test_values_that_are_optional_are_optional():
    assert tools.TOOLS["edit_file"].arguments({"file": "a", "text": "b"}) == {"file": "a", "text": "b"}


def test_notifications_are_read_from_the_bus():
    from jinn import notices

    line = json.dumps({"type": "method_call", "member": "Notify", "payload": {"type": "susssasa{sv}i", "data": ["Telegram", 0, "icon", "Hrida", "<b>Hi</b> &amp; bye", [], {}, -1]}})
    notices.SEEN.clear()
    assert notices.take(line)["text"] == "Hi & bye"
    assert notices.take(line) is None  # the bus shows it twice
    assert notices.take("not json") is None
    told = notices.notifications(Files())
    assert "Hrida" in told.text and "Hrida" not in told.public and told.read_locally
    notices.SEEN.clear()


def test_a_solution_of_another_task_is_not_shown(tmp_path, monkeypatch):
    import numpy as np

    from jinn import knowledge

    net = knowledge.Net("t", tmp_path)
    net.notes = [{"id": "a", "text": "Python exercise: sum of a list"}, {"id": "b", "text": "Lists: append adds one"}]
    net.points = np.zeros((2, knowledge.SIZE), np.float32)
    net.points[0, 0], net.points[1, 0] = 0.7, 0.6

    async def embed(texts, question=False):
        at = np.zeros((1, knowledge.SIZE), np.float32)
        at[0, 0] = 1
        return at

    monkeypatch.setattr(knowledge, "embed", embed)
    assert [n["id"] for n in asyncio.run(net.near("a list", 2, 0.5))] == ["b"]
    net.points[0, 0] = 0.9
    assert [n["id"] for n in asyncio.run(net.near("a list", 2, 0.5))] == ["a", "b"]


def test_every_field_gets_its_turn():
    first = next(iter(study.COURSE))
    record = {"read": {source: -1 for source in study.COURSE[first]}}  # one field is finished
    assert study._next_source(record)[0] != first
    record["read"][study.COURSE["css"][0]] = -1  # a finished lesson counts as read
    assert study._next_source(record)[0] not in (first, "css")


def test_only_one_brain_is_in_the_memory(monkeypatch):
    gone = []

    async def loaded():
        return {brain.MODEL, "embeddinggemma:300m"}

    async def unload(model):
        gone.append(model)

    monkeypatch.setattr(brain, "_loaded", loaded)
    monkeypatch.setattr(brain, "unload", unload)
    assert asyncio.run(brain.fitting(brain.MODEL)) == brain.MODEL and gone == []
    assert asyncio.run(brain.fitting(brain.LIGHT)) == brain.LIGHT and gone == [brain.MODEL]
