"""What Saif asked for on the evening of 29 Dec 2026, with his own sentences from the log where there are any."""

from __future__ import annotations

import asyncio
import json
import sys
import time
import zipfile
from types import SimpleNamespace

import pytest
from PIL import Image

from pathlib import Path

from jinn import atwork, commands, journal, onscreen, reach, research, rooms, self as own, sight, tools
from jinn.tools import Files, Result, ToolError

# ── Working on the screen, step by step ───────────────────────────────────


@pytest.fixture
def desk(monkeypatch):
    """A screen made of words, and a hand that only writes down what it would do."""
    now = SimpleNamespace(words=[("Compose", 100, 200)], did=[], steps=[], changes=True)

    async def read(only_front=False):
        sight.SHOT.update(image=Image.new("RGB", (1000, 800), "white"), words=now.words, front=False, at=time.monotonic())
        return now.words

    async def nothing(*_, **__):
        return None

    async def step(goal, done, words):
        now.seen = list(done)
        return now.steps.pop(0)

    async def press_in(window, text="", keys=""):
        now.did.append(("type", text) if text else ("key", keys))

    async def press(kind, name, x, y):
        now.did.append((kind, name))

    async def changed(before):
        return now.changes

    monkeypatch.setattr(sight, "ready", lambda: True)
    monkeypatch.setattr(atwork, "outside", nothing)
    monkeypatch.setattr(atwork, "next_step", step)
    monkeypatch.setattr(atwork, "_press", press)
    monkeypatch.setattr(reach, "read_screen", read)
    monkeypatch.setattr(reach, "work_window", nothing)
    monkeypatch.setattr(reach, "press_in", press_in)
    monkeypatch.setattr(reach, "_changed", changed)
    monkeypatch.setattr(reach, "_his_hands_are_still", nothing)
    monkeypatch.setattr(asyncio, "sleep", nothing)
    return now


def _asks(answer, heard):
    async def ask(title, detail):
        heard.append(detail)
        return answer

    return ask


def test_a_goal_is_reached_step_by_step_and_sending_asks_once(desk, tmp_path):
    desk.words = [("Compose", 100, 200), ("Send", 500, 700)]
    desk.steps = [{"do": "click", "n": 0, "see": "Inbox"}, {"do": "type", "text": "hello", "see": "a letter"}, {"do": "click", "n": 1, "final": True, "see": "ready"}, {"do": "done", "see": "Message sent stands there"}]
    heard = []

    async def go():
        tools.ASK.set(_asks(True, heard))
        return await atwork.work_on_screen(Files(tmp_path), "write hello and send it")

    result = asyncio.run(go())
    assert desk.did == [("click", "Compose"), ("type", "hello"), ("click", "Send")] and len(heard) == 1 and "Send" in heard[0]
    assert "Reached" in result.text and not result.doubt


@pytest.mark.parametrize("last", [{"do": "click", "n": 0, "final": True}, {"do": "key", "text": "ctrl+enter"}, {"do": "click", "n": 0}])
def test_his_no_leaves_the_last_step_undone(desk, tmp_path, last):
    desk.words, heard = [("Delete account", 100, 200)], []
    desk.steps = [last | {"see": "ready"}]

    async def go():
        tools.ASK.set(_asks(False, heard))
        return await atwork.work_on_screen(Files(tmp_path), "do it")

    result = asyncio.run(go())
    assert not desk.did and len(heard) == 1 and result.doubt and "NOT reached" in result.text


def test_it_stops_when_nothing_moves_and_never_types_a_password(desk, tmp_path):
    desk.changes = False
    desk.steps = [{"do": "click", "n": 0, "see": "x"}] * 9
    ok, why, done = asyncio.run(atwork.work(Files(tmp_path), "press it"))
    assert not ok and "changed nothing" in why and len(done) == 5 and "nothing on the screen changed" in done[0]
    desk.steps = [{"do": "type", "text": "abc", "label": "Password field", "see": "x"}]
    ok, why, _ = asyncio.run(atwork.work(Files(tmp_path), "sign in"))
    assert not ok and "only he may type" in why


def test_the_words_are_surer_than_the_eyes():
    words = [("Compose", 100.0, 200.0), ("Send", 500.0, 700.0)]
    assert atwork.place_of({"x": 90, "y": 240, "label": "Compose"}, words, 1000, 800) == words[0]  # close to it: onto it
    assert atwork.place_of({"x": 700, "y": 100, "label": "a gear"}, words, 1000, 800) == ("a gear", 700.0, 80.0)
    assert atwork.place_of({"x": 4000, "y": 1}, words, 1000, 800) is None and atwork.parse("no json") == {}
    assert atwork.parse('Sure: {"see": "a", "do": "click", "n": 3} ok')["n"] == 3


def test_a_mail_goes_through_the_browser_where_he_is_signed_in(desk, tmp_path, monkeypatch):
    opened = []

    async def browser(url):
        opened.append(url)
        return True, "Checked on the screen."

    monkeypatch.setattr(reach, "in_his_browser", browser)
    desk.words = [("Send", 500, 700), ("rafi@example.com", 300, 300)]

    async def press_in(window, text="", keys=""):
        desk.did.append(keys)
        desk.words = [("Message sent", 100, 700)]

    monkeypatch.setattr(reach, "press_in", press_in)
    result = asyncio.run(reach.send_message(Files(tmp_path), "gmail", "rafi@example.com", "আসেন", "Notes"))
    assert "mail.google.com" in opened[0] and "rafi%40example.com" in opened[0] and desk.did == ["ctrl+enter"] and result.title == "Sent"
    desk.words = [("Use your Google Account", 1, 1), ("Email or phone", 1, 1)]
    with pytest.raises(ToolError, match="not signed in"):
        asyncio.run(reach.send_message(Files(tmp_path), "gmail", "rafi@example.com", "hi"))


# ── Inside and outside ────────────────────────────────────────────────────


@pytest.mark.parametrize(("said", "to"), [("minimize Jinn", "away"), ("minimize yourself", "away"), ("go to my desktop", "outside"), ("go outside", "outside"), ("open the small mode", "small"), ("Open a small", "small")])
def test_he_sends_jinn_away_or_outside(said, to):
    found = commands.match(said)
    assert found and found.tool == "visit" and found.values["place"].split()[0].startswith(to[:4]), found


# ── The log that writes itself ────────────────────────────────────────────


def test_the_log_knows_where_files_are_and_what_failed(tmp_path, own_log):
    own_log.home = tmp_path
    files = Files(tmp_path)
    (tmp_path / "Downloads").mkdir()
    files.asked = "make a text file called jog in downloads"
    made = tools.write_file(files, "Downloads/jog.txt", "hello")
    own_log.step("write_file", {"file": "Downloads/jog.txt"}, made, files)
    files.asked = "click on compose"
    own_log.step("click_on_screen", {"name": "Compose"}, Result("Failed: “Compose” cannot be seen", ok=False), files)
    own_log.turn("make a text file", "Done.", ["write_file"], 2.0)
    assert own_log.known("log.txt")[0]["path"] == str(tmp_path / "Downloads/jog.txt")  # the microphone wrote “log” for “jog”
    told = own_log.told("find the jog file")
    assert "~/Downloads/jog.txt" in told and "Compose" in told
    day, backlog = own_log.write()[:2]
    page = day.read_text("utf-8")
    assert "jog.txt" in page and "What failed" in page and "Compose" in backlog.read_text("utf-8")
    own_log.add("did", tool="click_on_screen", what="Clicked")
    assert own_log.faults()  # a moment later is not enough
    rows = [json.loads(x) for x in (own_log.folder / "events.jsonl").read_text("utf-8").splitlines()]
    rows[-1]["time"] += 120
    (own_log.folder / "events.jsonl").write_text("\n".join(map(json.dumps, rows)) + "\n", "utf-8")
    assert not own_log.faults()  # it works again: the fault leaves the backlog by itself


def test_the_log_covers_secrets_and_follows_a_moved_file(tmp_path, own_log):
    own_log.home = tmp_path
    own_log.turn("my password: hunter2x", "ok", [], 1)
    assert "hunter2x" not in (own_log.folder / "events.jsonl").read_text("utf-8")
    old, new = tmp_path / "a.txt", tmp_path / "b" / "a.txt"
    new.parent.mkdir()
    new.write_text("x")
    own_log.file(old, "made", "x")
    own_log.moved(old, new)
    assert [f["path"] for f in own_log.files] == [str(new)]


@pytest.mark.parametrize(("said", "tool", "what"), [
    ("open your log", "my_log", "today"), ("show me your backlog", "my_log", "backlog"), ("তোমার লগ দেখাও", "my_log", "today"), ("show me the full path", "where_is", ""), ("copy the path", "where_is", ""),
    ("what is the path of report.pdf", "where_is", "report.pdf"), ("এটা কোথায় আছে", "where_is", ""),
])  # fmt: skip
def test_the_log_and_the_path_are_understood_at_once(said, tool, what):
    found = journal.match(said)
    assert found and found[0] == tool and found[1]["what"] == what


@pytest.mark.parametrize("said", ["log out of my account", "where is Dhaka", "open the blog", "I log my hours in a file every day"])
def test_other_things_are_not_the_log(said):
    assert journal.match(said) is None


def test_the_path_of_what_lies_open(tmp_path, monkeypatch, own_log):
    (tmp_path / "Pictures").mkdir()
    (tmp_path / "Pictures/a.png").write_text("x")
    monkeypatch.setitem(own.INSIDE, "small", False)
    monkeypatch.setitem(onscreen.STATE, "open", [{"kind": "file", "name": "a.png", "place": "Pictures/a.png"}])
    result = journal.where_is(Files(tmp_path))
    assert result.items == [str(tmp_path / "Pictures/a.png")] and result.show == {"copy": result.items[0]}


# ── Files ─────────────────────────────────────────────────────────────────


def test_a_name_that_was_heard_wrongly_is_offered(tmp_path, own_log):
    (tmp_path / "Downloads").mkdir()
    (tmp_path / "Downloads/jog.txt").write_text("x")
    own_log.file(tmp_path / "Downloads/jog.txt", "made", "")
    found = tools.find_files(Files(tmp_path), "log.txt")
    assert "sound alike" in found.text and "jog.txt" in found.text


def test_the_second_search_does_not_walk_the_disk_again(tmp_path, monkeypatch, own_log):
    for i in range(30):
        (tmp_path / f"Work/{i}").mkdir(parents=True)
        (tmp_path / f"Work/{i}/plan{i}.txt").write_text("x")
    names = tools._Names()
    names._walk(tmp_path)
    monkeypatch.setattr(tools, "NAMES", names)
    monkeypatch.setattr(tools, "_walk_for", lambda *a: pytest.fail("walked again"))
    assert "plan17.txt" in tools.find_files(Files(tmp_path), "plan17").text


def test_unpacking_asks_nothing_and_stays_in_its_folder(tmp_path):
    with zipfile.ZipFile(tmp_path / "site.zip", "w") as z:
        z.writestr("site/index.html", "hi")
        z.writestr("../../evil.txt", "no")
    result = tools.unpack(Files(tmp_path), "site.zip")
    assert "Unpacked 2 files" in result.text and (tmp_path / "site.zip").exists() and not (tmp_path.parent / "evil.txt").exists() and not (tmp_path.parent.parent / "evil.txt").exists()
    assert tools.TOOLS["unpack"].confirm is None
    again = tools.unpack(Files(tmp_path), "site.zip")
    assert "site 2" in again.text  # what is there is never overwritten


@pytest.mark.parametrize(("command", "free"), [
    ("ls -la Downloads", True), ("df -h", True), ("git status", True), ("Get-Process", True), ("ls; rm -rf x", False), ("ls > a.txt", False), ("git diff --output=x", False), ("find . -delete", False), ("rm a", False),
    ("Get-Process | Stop-Process", False), ("git branch new", False), ("date $(rm x)", False),
])  # fmt: skip
def test_only_commands_that_look_run_without_a_question(command, free):
    assert tools.only_looks(command) is free


def test_always_is_kept_for_harmless_kinds_only(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "_ALLOWED", tmp_path / "allowed.json")
    files = Files(tmp_path)
    (tmp_path / "a.txt").write_text("x")
    ask = lambda name, **v: asyncio.run(tools.question_for(tools.TOOLS[name], files, v))  # noqa: E731
    assert ask("rename_file", file="a.txt", new_name="b.txt")
    for name in ("rename_file", "trash_file", "run_command", "send_message", "power"):
        tools.allow_always(name)
    assert tools.allowed() == {"rename_file"}
    assert ask("rename_file", file="a.txt", new_name="b.txt") is None and ask("trash_file", file="a.txt")
    tools.allow_always("")
    assert ask("rename_file", file="a.txt", new_name="b.txt")


# ── Research ──────────────────────────────────────────────────────────────


def test_research_goes_on_until_the_gap_is_closed_and_is_kept(tmp_path, monkeypatch, own_log):
    monkeypatch.setattr(research, "FOLDER", tmp_path / "research")
    asked, judged = [], []

    async def think(prompt, length=0):
        if "Break it into" in prompt:
            return {"kind": "usual", "premises": ["It is sold already"], "questions": [{"q": "Is it sold?", "searches": ["first words"]}]}
        if "Judge only" in prompt:
            judged.append(prompt)
            if len(judged) == 1:
                return {"answered": False, "answer": "Not clear [1]", "sure": "low", "missing": "a date", "searches": ["second words"]}
            return {"answered": True, "answer": "Yes, since May [2][99].", "sure": "high", "against": "", "missing": ""}
        return {"title": "Sold or not", "short": "It is sold.", "premises": [{"a": "It is sold already", "b": "right"}], "next": []}

    async def search(http, words, fresh=False, science=False):
        asked.append(words)
        return [{"title": words, "url": f"https://site{len(asked)}.example/a", "text": "t", "date": "2026-05-01", "kind": ""}]

    async def read(http, url):
        return "Something is sold here since May 2026 and people buy it in shops. " * 6, "2026-05-02"

    for name, new in (("think", think), ("search", search), ("read", read)):
        monkeypatch.setattr(research, name, new)
    result = asyncio.run(research.research(Files(tmp_path), "Is the thing sold already?"))
    p = research.projects()[0]
    assert asked == ["first words", "second words"] and p.data["rounds"] == 2 and not p.open
    q = p.data["questions"][0]
    assert q["cites"] == [2] and "[99]" not in q["answer"] and q["sure"] == "medium"  # one plain website is never “high”
    assert "https://site2.example/a" in p.data["report"] and "Medium" in p.data["report"] and "{" not in p.data["report"].split("## Sources")[0]
    assert "1 of 1 questions are answered" in result.text and (tmp_path / "Documents/Jinn/Research/Sold or not.md").exists()
    again = asyncio.run(research.research(Files(tmp_path), "Is the thing sold already?"))
    assert "not old yet" in again.text and len(asked) == 2  # nothing is searched twice
    p.data["changed"] -= 200 * 86400
    p.path.write_text(json.dumps(p.data), "utf-8")
    asyncio.run(research.research(Files(tmp_path), "Is the thing sold already?"))
    assert len(asked) > 2  # it had grown old


def test_a_web_page_gives_its_words_and_its_day():
    page = '<meta property="article:published_time" content="2026-03-04T10:00"><nav>Menu Home</nav><script>x()</script><p>Rice costs 62 taka &amp; more.</p>'
    text, date = research.readable(page)
    assert text == "Rice costs 62 taka & more." and date == "2026-03-04"
    assert research.trust("https://bbs.gov.bd/x") == "official" and research.trust("https://www.reddit.com/r/x") == "somebody's word" and research.trust("https://doi.org/10.1/x") == "scientific"


# ── The camera ────────────────────────────────────────────────────────────


def test_a_silent_camera_is_opened_again_and_only_the_newest_picture_counts(monkeypatch):
    sys.path.insert(0, str(own.__file__).rsplit("self.py", 1)[0])
    import hand_camera as camera

    made = []

    class Fake:
        def __init__(self):
            made.append(self)
            self.n = 0

        def read(self):
            self.n += 1
            if len(made) == 1 and self.n > 5:
                time.sleep(0.02)
                return False, None  # it falls silent, as on his Windows
            time.sleep(0.005)
            return True, len(made) * 1000 + self.n

        def release(self):
            pass

    monkeypatch.setattr(camera, "opened", lambda way: Fake())
    monkeypatch.setattr(camera, "ways", lambda source: [(0,)])
    monkeypatch.setattr(camera.Newest, "SILENT", 0.3)
    eye, seen, got = camera.Newest("0"), 0, []
    until = time.monotonic() + 4
    while time.monotonic() < until and not any(p > 2000 for p in got):
        if new := eye.look(seen, 0.1):
            seen = new[0]
            got.append(new[2])
    assert len(made) == 2 and got[-1] > 2000 and not eye.error
    time.sleep(0.2)  # he looks away for a moment: then the picture of now comes, not the next of a queue
    assert eye.look(seen)[2] - got[-1] > 10
    eye.turn += 1
    sys.path.pop(0)


# ── Rooms know their new places ───────────────────────────────────────────


def test_outside_and_away_are_places():
    assert {"outside", "away"} <= set(rooms.ROOMS)


# ── Pictures and the other free AIs ───────────────────────────────────────


def studio_settings():
    from jinn.settings import SETTINGS

    return SETTINGS


def test_a_picture_is_asked_for_only_when_the_part_is_there_and_never_a_bad_one(tmp_path, monkeypatch):
    from jinn import store, studio

    monkeypatch.setattr(store, "MODELS", tmp_path / "models")
    from io import BytesIO

    from PIL import Image

    asked = []

    async def online(description, wide, high):
        asked.append((description, wide, high))
        out = BytesIO()
        Image.new("RGB", (64, 36), "red").save(out, "JPEG")
        return out.getvalue()

    monkeypatch.setattr(studio, "_online_picture", online)
    usual = studio_settings().all()
    monkeypatch.setattr(type(studio_settings()), "all", lambda self: usual | {"share": False})
    with pytest.raises(ToolError, match="is off"):
        asyncio.run(studio.draw_picture(Files(tmp_path), "a red boat on the Meghna at dawn"))
    monkeypatch.setattr(type(studio_settings()), "all", lambda self: usual | {"share": True})
    made = asyncio.run(studio.draw_picture(Files(tmp_path), "a red boat on the Meghna at dawn", "wide"))
    assert asked == [("a red boat on the Meghna at dawn", 1152, 640)] and "Pollinations" in made.text and (tmp_path / "Pictures/Jinn/a red boat on the Meghna at.png").is_file()
    for bad in ("a naked woman", "নগ্ন ছবি"):
        with pytest.raises(ToolError, match="do not draw"):
            asyncio.run(studio.draw_picture(Files(tmp_path), bad))


def test_the_right_free_ai_is_opened_with_his_words(tmp_path, monkeypatch):
    from jinn import studio

    opened = []

    async def browser(url):
        opened.append(url)
        return True, "Checked on the screen."

    monkeypatch.setattr(reach, "in_his_browser", browser)
    assert asyncio.run(studio.open_helper(Files(tmp_path), "draw a logo", "a blue lion")).show == {"copy": "a blue lion"} and "perchance" in opened[0]
    assert "duck.ai" in asyncio.run(studio.open_helper(Files(tmp_path), "Duck.ai")).items[0] and len(opened) == 2
    listed = asyncio.run(studio.open_helper(Files(tmp_path), "what is there"))
    assert len(listed.items) == 12 and len(opened) == 2


def test_a_packed_program_is_laid_out_flat_and_can_run(tmp_path):
    from jinn import store

    with zipfile.ZipFile(tmp_path / "x.zip", "w") as z:
        z.writestr("a/tool", "x"), z.writestr("a/models/m.bin", "y"), z.writestr("input.jpg", "z"), z.writestr("../../out.txt", "no")
    store.unpack(tmp_path / "x.zip", tmp_path / "in")
    assert {p.name for p in (tmp_path / "in").iterdir()} == {"tool", "m.bin", "out.txt"} and not (tmp_path.parent / "out.txt").exists()


def test_days_are_counted_not_guessed(tmp_path):
    files = Files(tmp_path)
    assert "Sunday, 10 January 2027" in tools.calculate(files, "2027-01-01 + 9 days").text
    assert "45 days" in tools.calculate(files, "2026-12-29 to 2027-02-12").text and "= 12" in tools.calculate(files, "3*4").text
    with pytest.raises(ToolError):
        tools.calculate(files, "2027-02-31 + 1 day")


def test_a_day_that_is_over_is_said_to_be_over(tmp_path):
    from datetime import date, timedelta

    then = date.today() - timedelta(30)
    told = tools.calculate(Files(tmp_path), f"{then} - today").text
    assert "30 days AGO" in told and str(then.year + 1) in told or "30 days AGO" in told
    assert "AGO" not in tools.calculate(Files(tmp_path), f"today to {date.today() + timedelta(30)}").text


def test_the_file_he_means_is_the_last_one_that_was_made(tmp_path, own_log):
    for name in ("a.txt", "b.txt"):
        (tmp_path / name).write_text("x")
        own_log.file(tmp_path / name, "made", "")
    own_log.file(tmp_path, "opened", "")
    assert journal.where_is(Files(tmp_path), "the text file you made").items == [str(tmp_path / "b.txt")]


@pytest.mark.parametrize(("said", "wrong"), [
    ("Jinn does not retain memory from one session to the next.", False), ("I don't retain memory from one session to the next.", True), ("I cannot remember our previous conversations.", True),
    ("আমি আপনার আগের কথা থেকে মনে রাখতে পারি না, কারণ", True), ("I don't remember that you told me what you ate.", False), ("আপনার প্রিয় রং নীল, মনে রেখেছি।", False), ("You have not told me that yet.", False),
])  # fmt: skip
def test_it_never_says_that_it_forgets_everything(said, wrong):
    from jinn import brain

    assert bool(brain._FORGETS.search(brain._nfc(said))) is wrong


@pytest.mark.parametrize("said", ["Which AI models are the best now for code that are open?", "which free apps are open source"])
def test_open_models_are_not_open_windows(tmp_path, said):
    assert onscreen.match(said, Files(tmp_path)) is None


@pytest.mark.parametrize(("said", "tool"), [
    ("Remember that my physics exam is on 12 February", "remember"), ("আমার প্রিয় রং নীল, মনে রাখো", "remember"), ("my exam was moved to 20 February, remember that", "remember"), ("do you remember my exam?", ""), ("What do you remember about me?", ""),
    ("forget my favourite colour", "forget"), ("research solid state batteries", "research"), ("ব্যাটারি নিয়ে রিসার্চ করো", "research"), ("I read a research paper today", ""), ("Which AI models are the best now for code that are open?", "model_ranking"),
    ("Who is the prime minister of Bangladesh now?", "web_search"), ("বাংলাদেশের প্রধানমন্ত্রী কে?", "web_search"), ("price of gold today", "web_search"), ("who is this guy?", ""), ("ফ্রি AI কী কী আছে?", "open_helper"), ("memory check", "memory_check"), ("take a screenshot", "take_screenshot"), ("open my downloads", ""), ("what is the best biryani in Dhaka?", ""),
])  # fmt: skip
def test_a_plain_order_goes_to_its_own_tool(said, tool):
    from jinn import brain

    assert brain.demanded(said) == ({tool} if tool else set())


def test_the_log_knows_files_from_before_it_began(tmp_path, own_log):
    own_log.home = tmp_path
    (tmp_path / "Downloads").mkdir()
    (tmp_path / "Downloads/jog.txt").write_text("x")
    turns = tmp_path / "turns.jsonl"
    rows = [{"time": 5, "question": "make a file jog", "answer": "I made ~/Downloads/jog.txt.", "tools": ["write_file"]}, {"time": 6, "question": "x", "answer": "I made ~/Downloads/gone.txt", "tools": ["write_file"]}, {"time": 7, "question": "x", "answer": "~/Downloads", "tools": ["open_folder"]}]
    turns.write_text("\n".join(map(json.dumps, rows)), "utf-8")
    assert own_log.look_back(turns) == 1 and own_log.files[0]["path"].endswith("jog.txt") and own_log.look_back(turns) == 0


def test_a_number_that_contradicts_the_place_is_not_followed():
    words = [("Page ONE", 70.0, 20.0), ("Compose", 90.0, 182.0), ("To", 798.0, 368.0)]
    assert atwork.place_of({"n": 0, "x": 620, "y": 480, "label": "Recipients field"}, words, 1366, 768)[1] > 800  # not the tab of another page
    assert atwork.place_of({"n": 1, "x": 0, "y": 0, "label": "Compose"}, words, 1366, 768)[0] == "Compose"
    assert atwork.place_of({"n": 2, "x": 583, "y": 479, "label": "To field"}, words, 1366, 768)[0] == "To"


def test_a_form_is_filled_in_one_look_and_a_click_is_looked_at_first(desk, tmp_path):
    desk.steps = [{"do": "click", "n": 0, "see": "x", "then": [{"do": "type", "text": "too early"}]}, {"do": "type", "n": 0, "text": "a@b.c", "see": "x", "then": [{"do": "type", "x": 500, "y": 500, "text": "Hello", "label": "body"}, {"do": "click", "n": 0, "final": True}]}, {"do": "done", "see": "sent"}]
    ok, _, done = asyncio.run(atwork.work(Files(tmp_path), "write it"))
    assert ok and len(done) == 2 and "too early" not in done[0] and "Hello" in done[1] and "click" not in done[1]


def test_one_of_two_buttons_that_were_read_as_one_line(monkeypatch):
    monkeypatch.setattr(reach, "_BOXES", {(200.0, 50.0): (100.0, 40.0, 200.0, 20.0)})
    line = ("Student  Teacher", 200.0, 50.0)
    assert reach.within(line, "Student")[1] < 160 and reach.within(line, "Teacher")[1] > 240 and reach.within(line, "Pupil") == line
    assert atwork.place_of({"do": "click", "n": 0, "x": 200, "y": 50, "label": "Student"}, [line], 1000, 1000)[1] < 160


def test_a_form_is_never_sent_off_blindly_and_an_empty_field_is_noticed(desk, tmp_path):
    desk.words = [("Create my card", 500, 700)]
    seen, steps = [], [{"do": "type", "x": 500, "y": 300, "text": "Saif Rahman", "see": "x", "then": [{"do": "click", "n": 0, "label": "Create"}]}, {"do": "stuck", "see": "x"}]

    async def step(goal, done, words):
        seen.append(list(done))
        return steps.pop(0)

    atwork_next, atwork.next_step = atwork.next_step, step
    try:
        asyncio.run(atwork.work(Files(tmp_path), "fill it in"))
    finally:
        atwork.next_step = atwork_next
    assert ("click", "Create my card") not in desk.did and "cannot be read on the screen" in seen[1][0]


# ── “It is open” is said only after a look (29 Dec 2026) ──────────────────


class _Desk:
    """A desktop whose windows come, stay away or stay behind."""

    def __init__(self, later):
        self.now, self.later, self.done = [], later, []


def _window(id_, title, front=True, small=False, app="kcalc"):
    from jinn.windows import Window

    return Window(id_, title, app, small, front, 0, 0, 800, 600)


@pytest.mark.parametrize(
    "steps, there, words",
    [
        ([[], [_window("1", "KCalc")]], True, "Checked on the screen"),
        ([[]], False, "no window of it has come"),
        ([[], [_window("1", "KCalc", front=False), _window("2", "Firefox", app="firefox")]], False, "lies in front of it"),
        ([[], [_window("1", "KCalc", front=False, small=True)]], False, "taskbar"),
    ],
)
def test_opened_is_claimed_only_when_the_window_stands_there(monkeypatch, steps, there, words):
    from jinn import desk, windows

    left = list(steps)

    async def now():
        return left.pop(0) if len(left) > 1 else left[0]

    async def nothing(*a, **k):
        return None

    class Quick:
        t = 0.0

        def time(self):
            Quick.t += 0.5
            return Quick.t

    monkeypatch.setattr(windows.DESKTOP, "windows", now)
    monkeypatch.setattr(windows.DESKTOP, "do", nothing)
    monkeypatch.setattr(windows.asyncio, "get_running_loop", lambda: Quick())
    monkeypatch.setattr(windows.asyncio, "sleep", nothing)
    monkeypatch.setattr(desk, "show_act", nothing)
    steps_before = [_window("2", "Firefox", app="firefox")] if any(w.id == "2" for s in steps for w in s) else []
    ok, says = asyncio.run(desk._in_front(steps_before))
    assert ok is there and words in says


@pytest.mark.parametrize("said", ["I can't see it", "it is not on my screen", "is it really open?", "আমি তো দেখছি না", "খুলেছে কি?", "কিছু তো খুলে নাই"])
def test_when_he_sees_nothing_the_screen_is_looked_at(said):
    from jinn import brain

    assert brain.demanded(said) == {"what_is_on_screen"}


def test_one_mouth_for_both_voices():
    app = (Path(tools.__file__).parent / "ui/app.js").read_text()
    assert "await quietLips(speaker.signal)" in app and "settings.share !== true && !event.online" in app and "live.playing" not in app


@pytest.mark.parametrize(
    "said, where, words",
    [
        ("is KCalc open? check the screen", "behind", "KWrite"), ("KWrite কি খোলা আছে?", "front", "সামনে"), ("ব্রেভ চালু আছে কি?", "small", "টাস্কবারে"), ("Okular খুলেছে কি? আমি তো দেখছি না", "none", "খোলা নেই"), ("ক্যালকুলেটর খোলা আছে কি?", "behind", "KWrite"),
    ],
)
def test_whether_something_is_open_comes_from_the_windows_themselves(tmp_path, monkeypatch, said, where, words):
    from jinn import windows

    async def now():
        return [_window("1", "KCalc", front=False), _window("3", "News - Brave", front=False, small=True, app="brave-browser"), _window("2", "notes.txt — KWrite", app="org.kde.KWrite")]

    monkeypatch.setattr(windows.DESKTOP, "windows", now)
    tool, values, _ = onscreen.match(said, Files(tmp_path))
    result = asyncio.run(onscreen.is_open(Files(tmp_path), values["name"]))
    assert tool == "is_open" and result.items[1] == where and words.casefold() in onscreen.say_open(result, any("\u0980" <= c <= "\u09ff" for c in said)).casefold()


def test_a_thing_to_remember_is_written_down():
    """Real Live, 29 Dec 2026: “remember: cousin Mitu's wedding …” got “I've saved that”, and nothing had been saved."""
    from jinn.brain import _KEPT, _PAST, demanded

    for said in ("remember: cousin Mitu's wedding is on March 20th", "Remember: he likes tea without sugar", "মনে রেখো: মিতুর বিয়ে ২০ মার্চ", "আমার পরীক্ষার তারিখটা মনে রেখো, চৌদ্দই জানুয়ারি"):
        assert demanded(said) == {"remember"} and not _PAST.search(said), said
    assert _KEPT.search("Got it — I've saved that") and _PAST.search("do you remember my exam?")
    assert demanded("do you remember my exam?") != {"remember"} and demanded("আমার পরীক্ষা কবে, মনে আছে?") != {"remember"}


def test_what_is_said_in_live_is_kept(tmp_path, monkeypatch):
    """29 Dec 2026: "it will not forget what was said in Live, will it?" It did: only what went through Jinn's tools was kept."""
    from jinn import brain, journal, live
    from jinn.learning import Learning

    he, you = (lambda t: {"serverContent": {"inputTranscription": {"text": t}}}), (lambda t: {"serverContent": {"outputTranscription": {"text": t}}})
    over, cut = {"serverContent": {"turnComplete": True}}, {"serverContent": {"interrupted": True}}
    kept = []
    ear = live.Heard(lambda a, b: kept.append((a, b)))
    for said in (he("How are "), he("you?"), you("Fine, "), you("and you?"), over):
        ear.hear(said)
    assert kept == [("How are you?", "Fine, and you?")]
    for said in (he("Tell me a story"), you("Once there was"), he("no, a short one"), cut, you("A fox slept."), over):  # he speaks into it
        ear.hear(said)
    assert kept[1:] == [("Tell me a story", "Once there was"), ("no, a short one", "A fox slept.")]
    for said in (he("open my"), {"toolCall": {"functionCalls": []}}, he(" folder"), over, you("It is open."), over):  # Jinn keeps that itself
        ear.hear(said)
    for said in (he("And what"), cut, he(" is new?"), you("Nothing."), {"serverContent": {"outputTranscription": {"text": " Really."}, "turnComplete": True}}):
        ear.hear(said)
    ear.hear(he("bye")), ear.hear(you("See you"))
    ear.close()
    assert kept[3:] == [("And what is new?", "Nothing. Really."), ("bye", "See you")]

    monkeypatch.setattr(journal, "JOURNAL", journal.Journal(tmp_path / "journal"))
    mind = brain.Brain(Learning(tmp_path / "learned"))
    talk = mind.session("page")
    mind.overheard("My cousin is called Mitu", "A nice name")
    assert talk.turns[-1].user == "My cousin is called Mitu"  # known at once, also with Live off
    again = brain.Brain(Learning(tmp_path / "learned"))  # and after a new start
    assert again.session("page").turns[-1].reply == "A nice name" and again.learning.history(find="mitu")["turns"]
