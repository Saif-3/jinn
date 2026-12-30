"""Beta 20: what it says is true, windows wait in the Harbour, and what lies in a folder is shown as it is."""

import asyncio
import json
import re
import unicodedata
from pathlib import Path

import pytest

from jinn import honest, live, onscreen, panes, space
from jinn.brain import Call
from jinn.tools import Files, Result

ROOT = Path(__file__).resolve().parent.parent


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


# ── He shows it once with the mouse ───────────────────────────────────────

from jinn import controls, teach  # noqa: E402
from jinn.controls import Control, Told  # noqa: E402
from jinn.windows import Window  # noqa: E402


@pytest.mark.parametrize("said, state, name", [
    ("Watch me, I'll show you how to send a photo", "start", "send a photo"), ("watch me and learn", "start", ""), ("teach mode", "start", ""), ("let me show you how to open the wifi settings", "start", "open the wifi settings"),
    ("আমি দেখাচ্ছি, দেখে শেখো", "start", ""), ("ছবি পাঠানো কীভাবে করতে হয় দেখাচ্ছি", "start", "ছবি পাঠানো"), ("শেখার মোড চালু করো", "start", ""), ("দেখে শেখো", "start", ""),
])
def test_showing_begins_with_his_words(said, state, name):
    tool, given, _ = teach.match(said)
    assert (tool, given["state"], given.get("name", "")) == ("watch_me", state, name)


@pytest.mark.parametrize("said", ["show me the weather", "watch this video", "open the folder", "আমাকে আবহাওয়া দেখাও", "what is teaching", "show me my pictures"])
def test_other_sentences_do_not_begin_a_lesson(said, tmp_path, monkeypatch):
    monkeypatch.setattr(teach, "FILE", tmp_path / "shown.json")
    assert teach.match(said) is None


@pytest.mark.parametrize("said", ["that's it", "I'm done showing", "দেখানো শেষ", "এভাবেই করতে হয়", "শেষ"])
def test_showing_ends_with_his_words(said, monkeypatch):
    assert teach.match(said) is None or teach.match(said)[1].get("state") != "done"
    monkeypatch.setattr(teach.WATCH, "on", True)
    assert teach.match(said) == ("watch_me", {"state": "done"}, ("", ""))


@pytest.mark.parametrize("said, given", [("show me what I can press", {}), ("সব বক্স করে দেখাও", {}), ("কোথায় কোথায় চাপা যায়", {}), ("number everything", {})])
def test_boxes_by_voice(said, given):
    assert teach.match(said)[:2] == ("mark_screen", given)


def test_a_number_means_a_box_only_while_boxes_stand_there(monkeypatch):
    monkeypatch.setitem(teach._LAST, "marks", [])
    assert teach.match("press 5") is None
    monkeypatch.setitem(teach._LAST, "marks", [("Save", "button", (1, 1, 20, 20))] * 6)
    monkeypatch.setitem(teach._LAST, "at", teach.time.monotonic())
    assert teach.match("press 5")[1] == {"press": "5"} and teach.match("পাঁচ নাম্বারটা চাপো")[1] == {"press": "5"} and teach.match("click on box three")[1] == {"press": "3"}


def raw(do, name, role="button", app="dolphin", title="Home"):
    return {"do": do, "name": name, "role": role, "app": app, "title": title, "t": 1}


def test_only_real_steps_are_kept_and_nothing_secret():
    steps = teach.clean([raw("window", "Home"), raw("press", "New Folder"), raw("press", "New Folder"), raw("press", "Name", "field"), raw("write", "Name", "field"), raw("press", "Password", "field"), raw("press", "OK"), raw("press", "Log in", title="My bank"), raw("press", "Views", app="Jinn", title="Jinn")])
    assert [(s["do"], s["name"]) for s in steps] == [("press", "New Folder"), ("write", "Name"), ("press", "OK")]


def test_what_a_program_does_by_itself_is_not_taken_for_his_press():
    """As a real program told it on 31 December, when its second page was opened with the mouse."""
    at = lambda do, name, role, by, t: {**raw(do, name, role), "by": by, "t": t}  # noqa: E731
    steps = teach.clean([at("window", "Notes", "window", "activate", 10.0), at("press", "New note", "button", "focused", 10.1), at("press", "Dark theme", "switch", "focused", 12.0), at("press", "Options", "tab", "selected", 12.01), at("press", "Dark theme", "switch", "focused", 12.02), at("press", "Dark theme", "switch", "checked", 13.5)])
    assert [s["name"] for s in steps] == ["Options", "Dark theme"]


class Desk:
    """A small program on a desktop that is not there: pressing one thing brings the next."""

    def __init__(self, pages):
        self.pages, self.at, self.pressed, self.wrote = pages, 0, [], []
        self.window = Window("w1", "Home", "dolphin", False, True, 0, 0, 800, 600)

    async def read(self, window=None, fresh=False):
        return Told(self.window, [Control(n, r, 10 + 50 * i, 10, 40, 20, way=[i]) for i, (n, r) in enumerate(self.pages[min(self.at, len(self.pages) - 1)])])

    async def act(self, told, control, do="press", text=""):
        (self.wrote if do == "write" else self.pressed).append(text or control.name)
        self.at += 1
        return True


@pytest.fixture
def desk(monkeypatch, tmp_path):
    monkeypatch.setattr(teach, "FILE", tmp_path / "shown.json")

    def make(*pages):
        one = Desk(pages)
        monkeypatch.setattr(controls, "read", one.read), monkeypatch.setattr(controls, "act", one.act)

        async def window(step):
            return one.window

        async def nothing(*a, **k):
            return False

        monkeypatch.setattr(teach, "_window_of", window)
        monkeypatch.setattr("jinn.bar.out_of", nothing), monkeypatch.setattr("jinn.reach.show_act", nothing)
        monkeypatch.setattr(teach._there, "__defaults__", (0.5,))
        return one

    return make


def lesson(name, *steps):
    teach._save([{"id": "a", "name": name, "steps": [{"do": d, "name": n, "role": r, "app": "dolphin", "title": "Home"} for d, n, r in steps], "ok": 0, "bad": 0, "row": 0}])


def test_what_was_shown_is_done_step_by_step_and_counted(desk):
    one = desk([("Menu", "button")], [("New Folder", "menu"), ("Quit", "menu")], [("Done", "button")])
    lesson("make a new folder", ("press", "Menu", "button"), ("press", "New Folder", "menu"))
    assert teach.match("make a new folder")[1] == {"name": "make a new folder"}
    result = asyncio.run(teach.do_shown(Files(), "make a new folder"))
    assert result.ok and not result.doubt and one.pressed == ["Menu", "New Folder"]
    assert teach._load()[0]["ok"] == 1


def test_it_stops_at_the_first_step_that_is_not_there(desk):
    one = desk([("Menu", "button")], [("Something else", "menu")])
    lesson("make a new folder", ("press", "Menu", "button"), ("press", "New Folder", "menu"), ("press", "OK", "button"))
    with pytest.raises(teach.ToolError, match="Stopped at step 2 of 3"):
        asyncio.run(teach.do_shown(Files(), "make a new folder"))
    assert one.pressed == ["Menu"] and teach._load()[0]["bad"] == 1


def test_another_name_in_the_sentence_takes_its_place(desk):
    one = desk([("Rahim", "item"), ("Karim", "item")], [("Message", "field")])
    lesson("open Rahim's chat", ("press", "Rahim", "item"))
    tool, given, _ = teach.match("open Karim's chat")
    assert tool == "do_shown" and json.loads(given["names"]) == {"Rahim": "karim"}
    asyncio.run(teach.do_shown(Files(), **given))
    assert one.pressed == ["Karim"]


def test_it_asks_what_to_write_and_never_kept_what_he_wrote(desk):
    one = desk([("Name", "field")], [("OK", "button")])
    lesson("rename it", ("write", "Name", "field"))
    with pytest.raises(teach.ToolError, match="Ask him what to write"):
        asyncio.run(teach.do_shown(Files(), "rename it"))
    asyncio.run(teach.do_shown(Files(), "rename it", "Holidays"))
    assert one.wrote == ["Holidays"]


def test_what_sends_or_deletes_is_asked_first(desk):
    desk([("Send", "button")])
    lesson("send the photo", ("press", "Send", "button"))
    assert teach._asks(Files(), "send the photo")[1].endswith("Send” (button)")
    lesson("open the menu", ("press", "Menu", "button"))
    assert teach._asks(Files(), "open the menu") is None


# ── Lanterns ──────────────────────────────────────────────────────────────


@pytest.fixture
def lanterns(monkeypatch, tmp_path):
    from datetime import datetime, timedelta

    from jinn import agenda

    monkeypatch.setattr(agenda.AGENDA, "_own", tmp_path / "agenda.json")
    monkeypatch.setattr(agenda.groups, "FILE", tmp_path / "groups.json")
    agenda.AGENDA.add("timer", "", datetime.now() + timedelta(minutes=5))
    agenda.AGENDA.add("task", "ঘর গোছানো", None)
    agenda.AGENDA.add("task", "finish the report", None)
    return agenda


@pytest.mark.parametrize("said, do", [
    ("টাইমারটা সামনে আনো", "front"), ("bring the timer to the front", "front"), ("টাইমারের কতক্ষণ বাকি?", "left"), ("how much time is left on the timer?", "left"), ("টাইমার পেছনে নাও", "back"), ("put the timer back", "back"),
    ("ঘর গোছানো অর্ধেক হয়েছে", "part"), ("the report is 60% done", "part"), ("ঘর গোছানো সামনে আনো", "front"), ("টাইমার বাতিল করো", "remove"), ("টাইমারটা বামে নাও", "front"), ("move the timer to the right", "front"), ("show my timers", "list"),
])
def test_a_lantern_by_voice(lanterns, said, do):
    assert lanterns.match(said)[1]["do"] == do


@pytest.mark.parametrize("said", ["ক্রোম সামনে আনো", "bring chrome to the front", "how long is the film", "ব্যাটারি কত আছে"])
def test_other_things_are_no_lantern(lanterns, said):
    assert lanterns.match(said) is None


@pytest.mark.parametrize("text, group", [("রিপোর্ট শেষ করা", "work"), ("ঘর গোছানো", "home"), ("call Rafi", "people"), ("pay the electricity bill", "money"), ("ডাক্তারের কাছে যাওয়া", "health"), ("read chapter 4", "study"), ("আম্মুকে ফোন করা", "people"), ("kjhk", "other")])
def test_every_kind_has_its_place(lanterns, text, group):
    assert lanterns.groups.of({"kind": "task", "text": text}) == group
    assert lanterns.groups.of({"kind": "timer", "text": text}) == "time"


@pytest.mark.parametrize("said, do, when", [
    ("ঘর গোছানো পড়াশোনায় রাখো", "sort", "পড়াশোনা"), ("ঘর গোছানো ইউটিউব ভাগে রাখো", "sort", "ইউটিউব"), ("put the report in study", "sort", "study"), ("ঘর গোছানো কাল সকাল ৯টায় করো", "time", "কাল সকাল 9টা"), ("move finish the report to tomorrow 5 pm", "time", "tomorrow 5 pm"),
    ("rename finish the report to send the report", "name", "send the report"), ("show my work tasks", "open", None), ("আমার কাজগুলো দেখাও", "open", None),
])
def test_what_he_changes_by_voice(lanterns, said, do, when):
    given = lanterns.match(said)[1]
    assert given["do"] == do and given.get("when") == (unicodedata.normalize("NFC", when) if when else when)
    assert asyncio.run(lanterns.agenda(Files(), **given)).ok


def test_his_correction_is_learned(lanterns):
    row = lanterns.AGENDA.add("task", "thumbnail for the space video", None)
    assert lanterns.groups.of(row) == "work"
    lanterns.AGENDA.edit(row["id"], group="YouTube")
    assert lanterns.groups.of({"kind": "task", "text": "a new thumbnail"}) == "YouTube" and lanterns.groups.of({"kind": "task", "text": "finish the report"}) == "work"
    assert lanterns.groups.drop("YouTube", rows := lanterns.AGENDA.rows()) and all(r.get("group") != "YouTube" for r in rows)


def test_how_far_a_task_is_done_is_kept_and_shown(lanterns):
    result = asyncio.run(lanterns.agenda(Files(), "part", "the report", "60"))
    assert result.show["agenda"]["did"] == "front" and result.show["agenda"]["item"]["part"] == 60
    assert "60 percent" in asyncio.run(lanterns.agenda(Files(), "left", "the report")).text
    with pytest.raises(lanterns.ToolError):
        asyncio.run(lanterns.agenda(Files(), "part", "timer", "60"))


def test_more_time_keeps_what_has_gone_by(lanterns):
    row = lanterns.AGENDA.open()[0]
    longer = lanterns.AGENDA.more(row["id"], 5)
    assert 299 < longer["at"] - row["at"] < 301 and longer["made"] == row["made"]


# ── The first start ───────────────────────────────────────────────────────

from jinn import gemini, ready, store  # noqa: E402


@pytest.fixture
def bare(monkeypatch, tmp_path):
    """A computer on which nothing is there yet."""
    monkeypatch.setattr(ready, "FILE", tmp_path / "ready.json")
    monkeypatch.setattr(gemini, "key", lambda: "")
    monkeypatch.setattr(store, "there", lambda part, ollama: False)
    monkeypatch.setitem(ready.STATE, "on", 0.0)
    fetched = []
    monkeypatch.setattr(store, "begin", fetched.append)
    return fetched


def test_the_first_step_is_the_key_and_it_goes_on_from_there(bare, monkeypatch):
    now = asyncio.run(ready.look())
    assert now["now"] == "key" and {s["id"]: s["how"] for s in now["steps"]}["live"] == "waits" and not now["done"]
    asyncio.run(ready.help_setup(Files(), "skip"))
    assert asyncio.run(ready.look())["now"] == "mic"
    ready._keep(mic="EarPods")
    result = asyncio.run(ready.help_setup(Files(), "do"))
    assert "english-ear" in bare and "bangla-voice" in bare and result.show["ready"]["do"] == "open"


def test_with_a_key_live_comes_next_and_only_with_his_yes(bare, monkeypatch):
    monkeypatch.setattr(gemini, "key", lambda: "x")
    monkeypatch.setattr(ready, "SETTINGS", type("S", (dict,), {"set": lambda self, name, value: self.__setitem__(name, value)})(live=False, eyes=False))
    assert asyncio.run(ready.look())["now"] == "live"
    asyncio.run(ready.help_setup(Files(), "next"))
    assert ready.SETTINGS["live"] is False
    asyncio.run(ready.help_setup(Files(), "do"))
    assert ready.SETTINGS["live"] is True and asyncio.run(ready.look())["now"] == "mic"


def test_what_is_needed_cannot_be_left_out(bare):
    ready._keep(skipped=["key"])
    assert "cannot be left out" in asyncio.run(ready.help_setup(Files(), "skip")).text


@pytest.mark.parametrize("said, do", [("help me set up", "start"), ("সেটআপে সাহায্য করো", "start"), ("সেটআপ কীভাবে করব", "start"), ("how do I set you up", "start")])
def test_the_guide_opens_by_voice(bare, said, do):
    assert ready.match(said)[1] == {"do": do} and ready.match("yes") is None and ready.match("set up a meeting") is None
    ready.STATE["on"] = ready.time.monotonic()
    assert ready.match("হ্যাঁ")[1] == {"do": "do"} and ready.match("পরেরটা")[1] == {"do": "next"} and ready.match("play a song") is None


# ── Work with a length ────────────────────────────────────────────────────


@pytest.mark.parametrize("said, name, seconds", [
    ("কালকে ১ ঘণ্টা ধরে রিপোর্ট লিখব", "রিপোর্ট লিখব", 3600), ("আমার কালকের টাস্ক আমি 1 ঘন্টা ধরে কোডিং করব", "কোডিং করব", 3600), ("কাল বিকেল ৫টায় ৪৫ মিনিট পড়ব", "পড়ব", 2700), ("tomorrow I will work on the video for one hour", "work on the video", 3600),
    ("add a task: study physics for 30 minutes at 6 pm", "study physics", 1800), ("I want to practice English for half an hour", "practice English", 1800),
])
def test_he_says_how_long_he_will_work(lanterns, said, name, seconds):
    tool, given, _ = lanterns.match(said)
    assert (given["do"], given["about"], json.loads(given["when"])["span"]) == ("work", unicodedata.normalize("NFC", name), seconds)


@pytest.mark.parametrize("said", ["play music for one hour", "what can I do in one hour", "how long is one hour", "wait for five minutes", "open the video for one minute"])
def test_other_lengths_are_no_work(lanterns, said):
    assert not (asked := lanterns.match(said)) or asked[1].get("do") != "work"


def test_the_whole_way_of_an_hour_of_work(lanterns, monkeypatch):
    say = lambda text: asyncio.run(lanterns.agenda(Files(), **lanterns.match(text)[1]))  # noqa: E731
    assert "At what time" in say("কালকে ১ ঘণ্টা ধরে রিপোর্ট লিখব").text  # he said no hour, so he is asked, once
    assert "10:00 AM" in say("সকাল ১০টায়").text
    row = next(r for r in lanterns.AGENDA.open() if r.get("span"))
    assert not row.get("run") and lanterns.groups.of(row) == "work"
    lanterns.AGENDA.change(row["id"], at=lanterns.time.time() - 1)
    assert lanterns.AGENDA.beat()[0]["id"] == row["id"]  # it is time: he is called
    say("শুরু করো")
    row = next(r for r in lanterns.AGENDA.open() if r["id"] == row["id"])
    assert row["run"] and row["state"] == "waiting" and 3595 < row["at"] - lanterns.time.time() <= 3600


def test_any_time_keeps_only_the_day(lanterns):
    say = lambda text: asyncio.run(lanterns.agenda(Files(), **lanterns.match(text)[1]))  # noqa: E731
    say("tomorrow I will work on the video for one hour"), say("any time")
    row = lanterns.AGENDA.open()[-1]
    assert row["at"] is None and row["day"] and row["span"] == 3600


# ── The builder's book, and the picture of him ────────────────────────────

from jinn import book, portrait  # noqa: E402


def test_the_book_names_only_code_that_is_there():
    for recipe in book.recipes():
        for file, names in recipe.where:
            for name in names:
                assert book.lines(file, name), f"{recipe.name}: {file} has no {name}"
            assert (book.HERE / file).is_file() or (book.HERE.parent.parent / file).is_file(), file


@pytest.mark.parametrize("wish, recipe", [("make a timer for cooking", "waits for its hour"), ("বাতিগুলো কীভাবে বানিয়েছ", "on the water"), ("teach yourself to be faster on every gpu", "Quick on every"), ("sort my tasks by category", "Sorting things")])
def test_the_right_recipe_is_found(wish, recipe):
    assert any(recipe in r.name for r in book.find(wish)) and "RECIPE" in book.page(wish)


def test_he_can_ask_how_it_is_made():
    assert book.match("how did you build the lanterns?")[0] == "builders_book" and book.match("how do you make tea") is None and book.match("make a timer") is None


def his_days(n=60):
    base = portrait.datetime(2026, 12, 20, 23, 0).timestamp()
    return [{"asked": ("ভিডিও এডিট করো" if i % 2 else "make a website for my project"), "time": base + i * 90, "good": i % 5 != 0, "steps": [{"tool": f"t{i % 9}"}]} for i in range(n)]


def test_the_picture_rests_only_on_what_was_counted():
    traits = {t["id"]: t for t in portrait.known(his_days())}
    assert traits["night"]["strong"] == 1.0 and traits["two"]["strong"] > 0.9 and "60" in traits["night"]["en"] and "asks" not in traits
    assert portrait.known(his_days(10)) == []  # too little is known: nothing is invented


def test_the_picture_is_painted_checked_and_has_reasons(monkeypatch, tmp_path):
    from jinn import agenda, deeds

    monkeypatch.setattr(portrait, "BOOK", tmp_path / "portrait.json")
    monkeypatch.setattr(agenda.AGENDA, "_own", tmp_path / "agenda.json")
    monkeypatch.setattr(deeds.DEEDS, "rows", lambda days=60: his_days())
    real = portrait.paint
    monkeypatch.setattr(portrait, "paint", lambda f, seed: real(f, seed, (320, 180)))
    files = Files(tmp_path)
    result = asyncio.run(portrait.paint_me(files, "paint"))
    assert result.title == "Painted" and len(list((tmp_path / "Documents/Jinn/Portraits").glob("*.png"))) == 1 and "because" in result.text
    assert portrait.match("why is it like that?")[1]["do"] == "why" and portrait.match("আরও শান্ত করো")[1]["do"] == "bend"
    asyncio.run(portrait.paint_me(files, "bend", "make it calmer and more blue"))
    assert portrait._book()["taste"] == {"calm": 0.35, "blue": 0.35}
    assert asyncio.run(portrait.paint_me(files, "bend", "that is not me")).title == "Not him"


def test_the_deep_wish_is_understood_and_others_are_not_taken_for_it():
    wish = "Based on everything you know about me, create an abstract colour pattern that represents my personality. No characters, no text, just colours and patterns."
    assert portrait.match(wish)[0] == "paint_me" and portrait.match("আমার ব্যক্তিত্ব নিয়ে একটা ছবি আঁকো")[0] == "paint_me"
    assert portrait.match("draw a cat") is None and portrait.match("make a colour pattern for my website") is None


def test_every_pane_is_the_same_glass():
    """A pane that is in the list of the glass, but not in the rules of the page, keeps its old solid ground: that is how one card differs from all others."""
    ui = book.HERE / "ui"
    glass, css = (ui / "glass.js").read_text("utf-8"), (ui / "ui.css").read_text("utf-8")
    listed = re.search(r"const PANES = \{(.*?)\n  \};", glass, re.S)[1]
    clear = " ".join(m[1] for m in re.finditer(r"html\.clear :is\(([^{]*)\) \{ background: none; box-shadow: none; \}", css))
    for selector in re.findall(r'"([^"]+)": \[', listed):
        for one in re.sub(r"^:is\((.*)\)$", r"\1", selector).split(","):
            assert one.strip() in clear, f"{one} is glass in glass.js, and has a ground of its own in ui.css"


# ── Small sums ────────────────────────────────────────────────────────────

from jinn import sums  # noqa: E402


@pytest.mark.parametrize("said, answer", [
    ("what is 17 times 23", "391."), ("১৫ শতাংশ ২৪০০ টাকার কত?", "360."), ("২৪০০ টাকার ১৫ শতাংশ কত", "360."), ("What is 20% of 350?", "70."), ("১২ যোগ ৩০ কত", "42."), ("১০০ থেকে ৩৫ বিয়োগ করলে কত হয়", "65."), ("১২ কে ৫ দিয়ে গুণ করো", "60."), ("calculate (3+4)*5", "35."), ("1,200 plus 350", "1550."),
])
def test_a_small_sum_needs_no_brain(said, answer):
    assert sums.match(said)[2][1] == answer


@pytest.mark.parametrize("said", ["what is 5 minutes in seconds", "12-12-2026", "set a timer for 10 minutes", "open 2 windows", "I have 3 apples and 4 pears", "call 01712-345678", "২০ মিনিট পরে মনে করিয়ে দিও", "what is 2026"])
def test_a_sentence_with_numbers_is_no_sum(said):
    assert sums.match(said) is None


@pytest.mark.parametrize("said, path, words", [
    ("Documents-এ notes.txt নামে একটা ফাইল বানাও, লেখো: কাল মিটিং", "Documents/notes.txt", "কাল মিটিং"), ("make a file called ideas.txt in Documents and write: a lamp on water", "Documents/ideas.txt", "a lamp on water"), ("create a file called jog in Downloads", "Downloads/jog.txt", ""),
])
def test_a_new_file_with_its_words(said, path, words):
    from jinn import direct

    tool, given, _ = direct._new_thing(said)
    assert tool == "write_file" and given == {"file": path, "content": unicodedata.normalize("NFC", words)}


def test_small_is_never_clear():
    """In Small there is no water behind the bar, only his own programs: clear glass there would be no ground at all (seen on 31 December)."""
    glass = (book.HERE / "ui/glass.js").read_text("utf-8")
    assert 'classList.toggle("clear", !small)' in glass and 'attributeFilter: ["data-shape", "data-view"]' in glass


@pytest.mark.parametrize("said", ["did you send the message to Rahim?", "tell me about timers in JavaScript", "রহিমকে মেসেজটা পাঠিয়েছ?", "have you done the report?", "explain alarm clocks"])
def test_a_question_ticks_nothing_off(said, tmp_path, monkeypatch):
    from jinn import agenda

    monkeypatch.setattr(agenda, "AGENDA", agenda.Agenda(tmp_path / "a.json"))
    agenda.AGENDA.add("task", "send the file", None)
    assert agenda.match(said) is None


@pytest.mark.parametrize("said, tool, value", [
    ("make a tree of physics", "make_tree", "physics"), ("make me a map of chemistry", "make_tree", "chemistry"), ("আজকে কী কী করেছ?", "my_log", "today"), ("what did you do yesterday", "my_log", "yesterday"),
])
def test_quick_ways_found_by_the_wish_test(said, tool, value):
    from jinn import branches, journal

    name, given, _ = branches.match(said) or journal.match(said)
    assert name == tool and value in given.values()


def test_one_wish_does_not_eat_another():
    from jinn import brain, portrait

    portrait._fresh, was = (lambda: True), portrait._fresh
    assert portrait.match("change your own design: make the floor calmer") is None
    portrait._fresh = was
    assert brain.demanded("change your own design: make the floor calmer") == {"change_own_design"}
    assert brain.demanded("what does chapter 1 of my physics book say") == {"ask_book"}


def test_the_lantern_outside_is_the_same_card():
    """What is due stands over his other programs in the look it has inside: one code, one glass, no second design."""
    ui = book.HERE / "ui"
    card, desk = (ui / "card.html").read_text("utf-8"), (book.HERE / "desktop.py").read_text("utf-8")
    assert "/ui/agenda.js" in card and "/ui/ui.css" in card and "/ui/small.js" in card
    assert "class Card(" in desk and "WindowDoesNotAcceptFocus" in desk and "WA_ShowWithoutActivating" in desk
    assert 'kit.setShape("full")' not in (ui / "agenda.js").read_text("utf-8")  # Jinn as a whole does not come over his work for it


def test_a_drawing_never_lies_over_a_window():
    assert "if (covered) return;" in (book.HERE / "ui/stage.js").read_text("utf-8")


@pytest.mark.parametrize("said, tool, has", [
    ("ইউটিউব খোলো", "open_website", "youtube"), ("open facebook", "open_website", "facebook"), ("ফেসবুকটা খুলে দাও", "open_website", "facebook"), ("youtube kholo", "open_website", "youtube"),
    ("স্ক্রিনশট নাও", "take_screenshot", ""), ("take a screenshot", "take_screenshot", ""), ("একটা রবীন্দ্রসংগীত চালাও", "play_video", "রবীন্দ্রসংগীত"), ("play some calm music", "play_video", "calm music"),
    ("run df -h in the terminal", "run_in_terminal", "df -h"), ("check my linux kernel version", "computer_info", ""), ("install VLC", "install_program", "VLC"), ("ভিএলসি ইনস্টল করো", "install_program", "VLC"),
    ("রহিমকে হোয়াটসঅ্যাপে লেখো আমি আসছি", "send_message", "আমি আসছি"), ("send a whatsapp message to Rahim: I am coming", "send_message", "I am coming"),
    ("ব্রেভ আর ফাইল ম্যানেজার পাশাপাশি রাখো", "arrange_windows", "Brave; Dolphin"), ("minimize this window", "window_control", "hide"), ("সামনের উইন্ডোটা বড় করো", "window_control", "maximise"), ("এই জানালাটা নামিয়ে রাখো", "window_control", "hide"), ("ডাউনলোড ফোল্ডারে কী আছে?", "list_folder", "Downloads"), ("what is in my downloads", "list_folder", "Downloads"),
])
def test_everyday_wishes_need_no_brain(said, tool, has):
    from jinn import everyday
    from jinn.tools import TOOLS

    name, given, _ = everyday.match(said)
    assert name == tool and unicodedata.normalize("NFC", has) in " ".join(given.values()) and set(given) <= set(TOOLS[tool].schema()["function"]["parameters"]["properties"])


@pytest.mark.parametrize("said", [
    "open youtube and play a song", "how do I take a screenshot", "install it", "install a program for cutting videos", "তাকে হোয়াটসঅ্যাপে লেখো আমি আসছি", "google why the sky is blue", "আমি ইউটিউব দেখছিলাম", "a map of Dhaka", "run a test in the terminal of my project",
    "I saw a screenshot", "ডাউনলোডে সবচেয়ে বড় ফাইল কোনটা", "play the song that I heard yesterday", "কার্নেল কী কাজ করে",
])
def test_what_is_more_than_a_plain_wish_goes_to_a_brain(said):
    from jinn import everyday

    assert everyday.match(said) is None


def test_the_answer_is_said_out_of_the_result():
    from jinn import everyday
    from jinn.tools import Result

    assert everyday.say("list_folder", Result("", items=["a.txt", "b.txt"]), False, {"folder": "Downloads"}) == "In Downloads: a.txt, b.txt."
    assert "error 2" in everyday.say("run_in_terminal", Result("I typed “ls x”. It ended with error 2.", items=["$ ls x"]), False, {})
    assert everyday.say("install_program", Result("nothing sure", items=["VLC"], title="?"), False, {}) == ""
    assert "6.1" in everyday.say("computer_info", Result("", items=["System: Arch", "Kernel: 6.1"]), False, {}, "check my linux kernel version")


def test_offline_the_tool_gets_his_words_when_the_small_brain_only_talks():
    """31 December: “Edith, add a dark mode …” was answered with “tell me which project”, and nothing was done."""
    import inspect

    import jinn.server  # noqa: F401
    from jinn import brain
    from jinn.tools import TOOLS

    for tool, field in brain._WHOLE_WISH.items():
        schema = TOOLS[tool].schema()["function"]["parameters"]
        needs = [n for n, p in inspect.signature(TOOLS[tool].run).parameters.items() if n != "files" and p.default is p.empty]
        assert field in schema["properties"] and set(needs) <= {field}
    assert brain._BOOK_NAME.search("what does chapter 1 of my physics book say")[1] == "physics"


@pytest.mark.parametrize("said, has", [
    ("১৮৭৫ টাকার ওপর ৭.৫% ভ্যাট কত হবে, আর মোট কত?", "২,০১৫.৬৩"), ("what is 15% VAT on 2,400", "2,760"), ("২০০০ টাকায় ১০% ছাড় দিলে কত দিতে হবে?", "১,৮০০"),
])
def test_tax_and_discount_at_once(said, has):
    from jinn import sums

    _, _, (bn, en) = sums.match(said)
    assert has in bn + en


@pytest.mark.parametrize("said, given", [
    ("will it rain tomorrow in Dhaka", {"town": "Dhaka", "day": "tomorrow"}), ("কালকে কি বৃষ্টি হবে?", {"day": "tomorrow"}), ("ঢাকায় আজকে বৃষ্টি হবে?", {"town": "ঢাকা", "day": "today"}), ("will it rain in Khulna", {"town": "Khulna", "day": "today"}),
])
def test_rain_is_asked_of_the_weather(said, given):
    from jinn import everyday

    name, values, _ = everyday.match(said)
    assert name == "weather" and values == {k: unicodedata.normalize("NFC", v) for k, v in given.items()}


def test_when_the_large_online_brain_is_taken_away_the_smaller_one_answers(monkeypatch):
    """31 December: NVIDIA answered “404, function not found” for the large Nemotron, and everything fell to the slow brain of the laptop."""
    import asyncio

    from aiohttp import ClientSession, web
    from aiohttp.test_utils import TestServer

    from jinn import brain, gemini, omni

    asked = []

    async def house(request):
        asked.append((await request.json())["model"])
        return web.json_response({"title": "Not Found"}, status=404) if asked[-1] == brain.ONLINE_MODEL else web.json_response({"who": asked[-1]})

    async def go():
        app = web.Application()
        app.router.add_post("/chat/completions", house)
        async with TestServer(app) as far, ClientSession() as http:
            monkeypatch.setattr(brain, "NVIDIA", str(far.make_url("/")).rstrip("/"))
            monkeypatch.setattr(gemini, "usable", lambda: False)
            monkeypatch.setattr(omni, "usable", lambda: False)
            monkeypatch.setitem(brain._BUSY, "until", 0.0)
            monkeypatch.setitem(brain._GONE, "until", 0.0)
            monkeypatch.setitem(brain._AWAY, "writer", 9e12)
            for _ in range(2):
                reply = await brain._knock(http, {"messages": []}, "k", False)
                assert reply.status == 200 and (await reply.json())["who"] == brain.ONLINE_RESERVE
            assert brain.large() == brain.ONLINE_RESERVE

    asyncio.run(go())
    assert asked == [brain.ONLINE_MODEL, brain.ONLINE_RESERVE, brain.ONLINE_RESERVE]  # it is not asked again for ten minutes


def test_what_the_great_test_heard_as_a_poor_answer(tmp_path, monkeypatch):
    from jinn import agenda, brain, journal, mirror

    assert mirror.match("তোমার নিজের কোড কত লাইন?")[0] == "read_code"
    assert journal.match("what went wrong today?")[1] == {"what": "backlog"} and journal.match("আজকে কী কী ভুল করেছ?")[1] == {"what": "backlog"}
    for said in ("তুমি কে?", "who are you", "আপনার নাম কী?"):
        assert brain._WHO.fullmatch(unicodedata.normalize("NFC", said))
    for said in ("who made you", "তোমাকে কে বানিয়েছে?"):
        assert brain._MADE_BY.fullmatch(unicodedata.normalize("NFC", said))
    for said, talk in (("tell me a short joke", True), ("একটা ছোট কবিতা শোনাও", True), ("একটা গল্প বলো রাজার", True), ("write a story to a file", False), ("একটা গান শোনাও", False), ("tell me a time", False)):
        assert bool(brain._SAY_IT.search(unicodedata.normalize("NFC", said))) is talk, said
    monkeypatch.setattr(agenda, "AGENDA", agenda.Agenda(tmp_path / "a.json"))
    from datetime import datetime, timedelta

    one = agenda.AGENDA.add("timer", "", datetime.now() + timedelta(minutes=5))
    agenda.AGENDA.add("timer", "", datetime.now() + timedelta(minutes=10))
    import asyncio
    import inspect

    def remove():
        told = agenda.agenda(None, "remove", "timer")
        return asyncio.run(told) if inspect.iscoroutine(told) else told

    for r in agenda.AGENDA.open():
        agenda.AGENDA.change(r["id"], made=r["made"] - 900)
    asked = remove()  # two of them, both set long ago: he is asked, and they are called what they are
    assert "অ্যালার্ম" not in str(asked) + str(agenda.SAID) and len(agenda.AGENDA.open()) == 2
    agenda.AGENDA.front = one["id"]
    remove()
    assert one["id"] not in [r["id"] for r in agenda.AGENDA.open()] and len(agenda.AGENDA.open()) == 1
    agenda.AGENDA.add("timer", "", datetime.now() + timedelta(minutes=3))
    remove()  # the one set a moment ago
    assert len(agenda.AGENDA.open()) == 1


def test_the_lines_of_its_code_are_said_whole():
    from jinn import mirror
    from jinn.tools import Result

    assert "৭৯,১২৩ লাইন" in unicodedata.normalize("NFC", mirror.say(Result("", title="Read the code of Jinn", items=["273 files, 79,123 lines", "a: 1", "b: 2", "c: 3", "Report: x"]), True))


def test_headlines_are_told_with_paper_and_hour(monkeypatch):
    import asyncio

    from aiohttp import web
    from aiohttp.test_utils import TestServer

    from jinn import reach

    feed = """<?xml version="1.0"?><rss><channel><item><title>Tigers win the second Test - Prothom Alo</title><link>https://x</link><pubDate>Wed, 30 Dec 2026 10:00:00 GMT</pubDate><source url="https://p">Prothom Alo</source></item></channel></rss>"""
    asked = {}

    async def go():
        async def give(request):
            asked.update(request.query)
            return web.Response(text=feed, content_type="application/xml")

        app = web.Application()
        app.router.add_get("/rss/search", give)
        async with TestServer(app) as far:
            real = reach.aiohttp.ClientSession.get
            monkeypatch.setattr(reach.aiohttp.ClientSession, "get", lambda self, url, **k: real(self, str(far.make_url(url.removeprefix("https://news.google.com"))), **k))
            return await reach._headlines("what is the latest news about Bangladesh cricket")

    told = asyncio.run(go())
    assert asked["q"] == "Bangladesh cricket when:7d" and "Tigers win the second Test (Prothom Alo)" in told.text and "30 Dec" in told.text


def test_a_program_to_keep_is_no_task_of_its_own():
    import jinn.server  # noqa: F401
    from jinn import craft, program
    from jinn.tools import TOOLS

    said = "write a small calculator program in Python"
    assert program.wanted(said) and not craft.wanted(said) and craft.wanted("count the words in my files with python")
    assert TOOLS["python_task"].schema()["function"]["parameters"]["required"] == ["task"]
    assert TOOLS["code_project"].schema()["function"]["parameters"]["required"] == ["task"]


def test_every_recipe_can_be_told_without_a_brain():
    for recipe in book.recipes():
        bn, en = recipe.said
        assert re.search(r"[\u0980-\u09ff]{3}", bn) and 60 < len(en) < 420 and "said:" not in recipe.text, recipe.name
    assert "makeLantern" in book.say("বাতিগুলো কীভাবে বানিয়েছ", True) and "worked out" in book.say("how did you build the timer", False)
    name, given, _ = book.match("কোডটা দেখাও")
    assert name == "builders_book" and "```" in book.say(given["about"], True) and "agenda.py" in book.say(given["about"], True)


@pytest.mark.parametrize("said, query", [("আজকের খবর শোনাও", "খবর"), ("what is the latest news about Bangladesh cricket", "Bangladesh cricket news"), ("today's news", "news"), ("ক্রিকেটের খবর বলো", "ক্রিকেট খবর"), ("what's the news about your timer", None), ("আমার বোনের খবর কী", None)])
def test_news_at_once(said, query):
    from jinn import everyday

    found = everyday.match(said)
    assert (found is None) if query is None else found[:2] == ("web_search", {"query": unicodedata.normalize("NFC", query)})
    told = everyday.say("web_search", Result("", title="Headlines", items=["Rain stops play · New Age, 31 Dec", "Bridge opens · Prothom Alo, 30 Dec"]), False, {})
    assert "1. Rain stops play (New Age)." in told and "2. Bridge opens (Prothom Alo)." in told


def _live(monkeypatch, tmp_path):
    from jinn import deeds, proof, rehearse, school
    from jinn.reflex import Reflex

    reflex = Reflex(tmp_path)
    monkeypatch.setattr("jinn.reflex.REFLEX", reflex)
    monkeypatch.setattr(proof, "FOLDER", tmp_path)
    monkeypatch.setattr(deeds.DEEDS, "last", [])
    added = []

    async def add(text, **about):
        added.append((text, about))

    monkeypatch.setattr(school.WAYS, "add", add)
    return proof, deeds.DEEDS, reflex, added, rehearse


def test_what_he_said_to_live_is_known_without_the_internet(monkeypatch, tmp_path):
    proof, book_, reflex, added, _ = _live(monkeypatch, tmp_path)
    he, wish = "আমার পদার্থ বিজ্ঞানের জায়গাটা একবার মেলে ধরো", "open his physics folder"
    assert proof.offline(he) is None  # before: nobody without the internet knew what that means
    book_.last.append({"id": "t1", "good": True, "asked": wish, "steps": [{"tool": "open_website", "with": {"url": "https://physics.org/"}, "ok": True}]})
    row = asyncio.run(proof.learn(he, wish, "t1"))
    assert row["way"] == "quick" and row["proven"] and not row["knew"]
    assert proof.offline(he) == ("open_website", {"url": "https://physics.org/"})
    assert asyncio.run(proof.learn(he, wish, "t1")) is None  # once is enough
    # A deed that must not go without a brain is no quick way: it becomes an example, and is proven at night by the small brain.
    book_.last.append({"id": "t2", "good": True, "asked": "send", "steps": [{"tool": "send_message", "with": {"app": "whatsapp", "to": "Rafi", "text": "ok"}, "ok": True}]})
    row = asyncio.run(proof.learn("রাফিরে একটু ওইটা জানায়ে রাখো ভাই", "send", "t2"))
    assert row["way"] == "" and added and added[0][1]["tool"] == "send_message"

    async def chosen(text):
        return "send_message"

    monkeypatch.setattr(proof, "chosen", chosen)
    assert "understood without the internet" in asyncio.run(proof.step()) and proof.shown()["brain"] == 1 and proof.shown()["quick"] == 1 and proof.shown()["open"] == 0
    assert asyncio.run(proof.step()) == ""


@pytest.mark.parametrize("he, steps, good", [
    ("मेरा फोल्डर खोलो भाई", 1, True), ("ঠিক আছে ওটা খোলো তো ভাই", 2, True), ("ওই জিনিসটা একটু খোলো", 1, False), ("ok", 1, True),
])
def test_live_teaches_nothing_wrong(he, steps, good, monkeypatch, tmp_path):
    """Written down in other letters, several steps, or a failure: nothing is learned from it."""
    proof, book_, *_ = _live(monkeypatch, tmp_path)
    book_.last.append({"id": "x", "good": good, "asked": "w", "steps": [{"tool": "open_website", "with": {"url": "https://a.b"}, "ok": True}] * steps})
    assert proof.from_live(he, "w", "x") is None


def test_live_keeps_his_words_with_the_wish():
    heard = live.Heard(lambda he, you: None)
    heard.hear({"serverContent": {"inputTranscription": {"text": "পদার্থবিজ্ঞানের ফোল্ডারটা "}}})
    heard.hear({"serverContent": {"inputTranscription": {"text": "খোলো"}}})
    heard.hear({"toolCall": {"functionCalls": [{"id": "7", "name": "do_on_computer", "args": {"wish": "open the physics folder"}}]}})
    assert heard.asked["7"] == ("পদার্থবিজ্ঞানের ফোল্ডারটা খোলো", "open the physics folder")


def test_light_runs_only_from_notes_that_helped(monkeypatch, tmp_path):
    proof, book_, *_ = _live(monkeypatch, tmp_path)
    monkeypatch.setattr(book_, "rows", lambda days=60: [{"id": "bad", "time": 0, "good": False}])
    proof.worked(["n1", "n2"], "a"), proof.worked(["n1"], "b"), proof.worked(["n3"], "bad")
    used = proof.used()
    assert used["n1"]["n"] == 2 and used["n2"]["n"] == 1 and "n3" not in used
    stage = (book.HERE / "ui/stage.js").read_text("utf-8")
    assert "mind.used" in stage and "branches[Math.floor(Math.random() * branches.length)]" not in stage


# ── What he feels, the eye, and the line that says what Jinn does now ──────────
FELT = {
    "glad": ["খুব সুন্দর হয়েছে!", "ধন্যবাদ জিন", "দারুণ কাজ করছো", "well done", "it works!", "খারাপ না", "খুব সুন্দরই বানিয়েছো তুমি"],
    "hurt": ["ভালো হয়নি", "তুমি ভুল করছো", "কাজ করছে না তো", "that is wrong", "তুমি কিছুই পারো না", "you don't understand", "not good"],
    "care": ["আমার মন খারাপ", "আজকে খুব ক্লান্ত লাগছে", "আমার মাথা ব্যথা করছে", "I am so tired today", "পরীক্ষায় ফেল করেছি", "ভালো লাগছে না"],
    "wow": ["ওয়াও", "বাহ", "তাই নাকি"], "laugh": ["হাহাহা", "মজা পাইছি"], "night": ["শুভ রাত্রি", "good night jinn"], "hello": ["হ্যালো", "কেমন আছো?"],
    None: ["Downloads ফোল্ডার খোলো", "write a sad poem", "একটা দুঃখের গান চালাও", "find the song Happy", "what is wrong with this code", "delete the wrong file", "ছবিটা সুন্দর করে আঁকো", "how do I fix a wrong path in linux?", "আজকে কী কী কাজ আছে", ""],
}


@pytest.mark.parametrize(("feeling", "words"), [(f, w) for f, all_ in FELT.items() for w in all_])
def test_a_feeling_is_read_from_his_words_and_not_from_a_wish(feeling, words):
    from jinn import mood

    found = mood.read(words)
    assert (found and found[0]) == feeling


def test_the_brain_is_told_how_he_says_it():
    from jinn import mood

    assert "warm" in mood.hint("আমার মন খারাপ") and mood.hint("open Downloads") == ""


def _node(code: str) -> str:
    import shutil
    import subprocess

    if not (node := shutil.which("node")):
        pytest.skip("no node here")
    ran = subprocess.run([node, "-e", code], capture_output=True, text=True, timeout=30, cwd=ROOT / "src/jinn/ui", check=False)
    assert ran.returncode == 0, ran.stderr[-800:]
    return ran.stdout.strip()


def test_every_feeling_of_the_rules_has_a_shape_of_the_eye():
    from jinn import mood

    page = "global.window={jinn:{}};require('./feel.js');const f=window.jinn.feel,o={};"
    names = ["glad", "hurt", "care", "wow", "laugh", "night", "hello"]
    assert {n for f in FELT.values() for w in f if (n := (mood.read(w) or [None])[0])} == set(names)
    out = json.loads(_node(page + f"for(const n of {json.dumps(names)}){{f.clear();f.set(n,1);const p=f.pose;o[n]=[p.top,p.low,p.smile,p.big]}}console.log(JSON.stringify(o))"))
    assert out["glad"][2] > 0.4 and out["hurt"][0] < 0.5 and out["wow"][3] > 1.2 and len({tuple(v) for v in out.values()}) == len(names)


def test_the_eye_searches_only_while_something_is_searched():
    assert _node("global.window={jinn:{}};require('./feel.js');const f=window.jinn.feel;f.search('find_files');const a=f.searches;f.search('',true);const b=f.searches;f.search('set_volume');console.log(a,b,f.searches)") == "true false false"


def test_every_tool_has_its_words_for_the_line_in_bangla():
    page = (ROOT / "src/jinn/ui/tongue.js").read_text(encoding="utf-8")
    known = {pair.split("=")[0].strip() for pair in re.split(r"[|\n]", page[page.index("LIST = `") : page.index("`;")]) if "=" in pair}
    from jinn import server  # noqa: F401  (all tools are known then)
    from jinn.tools import TOOLS

    assert not sorted({t.label for t in TOOLS.values()} - known)


def test_the_home_view_keeps_the_ball_clear():
    scene, dial = ((ROOT / "src/jinn/ui" / f).read_text(encoding="utf-8") for f in ("scene.js", "dial.js"))
    assert "net.nodes && melt.opens" in scene and "of about.fields" not in dial


# ── Downloads go to the place he names, or to the one of their kind ─────────────
@pytest.mark.parametrize(
    ("said", "name", "folder", "place"),
    [("download it", "p.pdf", "", "Downloads"), ("download the song", "p.mp3", "", "Music"), ("download it", "p.jpg", "", "Pictures"), ("ভিডিওটা নামাও", "v.mp4", "", "Videos"),
     ("download it to my documents", "p.pdf", "", "Documents"), ("ডকুমেন্টসে রাখো", "p.pdf", "", "Documents"), ("download it", "p.jpg", "Documents", "Documents")],
)  # fmt: skip
def test_a_download_goes_where_it_belongs(tmp_path, said, name, folder, place):
    from jinn import reach

    for one in ("Downloads", "Music", "Pictures", "Videos", "Documents"):
        (tmp_path / one).mkdir()
    files = Files(home=tmp_path)
    files.asked = said
    assert reach.home_for(files, name, folder) == tmp_path / place


@pytest.mark.parametrize(("said", "known"), [("ডাউনলোড ফোল্ডারটা খোলো", True), ("আমার কাজগুলো দেখাও", True), ("পাঁচ মিনিটের টাইমার দাও", True), ("ব্ল্যাক হোল কী", False), ("ল্যাপটপ বন্ধ করো", None), ("", False)])
def test_a_known_wish_does_not_wait_for_the_large_ear(said, known):
    from jinn import server

    if known is not None:
        assert server.known_wish(said) is known
    assert not {"write_file", "trash_file", "power", "send_message"} - server._LARGE_EAR


def test_the_way_online_stays_open_between_two_questions(monkeypatch):
    from aiohttp import web

    from jinn import brain

    seen = []

    async def go():
        async def chat(request):
            seen.append(request.transport.get_extra_info("peername")[1])
            reply = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
            await reply.prepare(request)
            await reply.write(b'data: {"choices":[{"delta":{"content":"hi"}}]}\n\ndata: [DONE]\n\n')
            return reply

        async def models(request):
            seen.append(request.transport.get_extra_info("peername")[1])
            return web.json_response({"data": []})

        app = web.Application()
        app.router.add_post("/chat/completions", chat), app.router.add_get("/models", models)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        monkeypatch.setattr(brain, "NVIDIA", f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}")
        monkeypatch.setattr(brain, "nvidia_key", lambda: "k")
        monkeypatch.setattr(brain.gemini, "usable", lambda: False)
        monkeypatch.setitem(brain._WARM, "at", -99.0), monkeypatch.setitem(brain._WARM, "off", False)
        await brain.warm()
        for _ in range(3):
            assert [x async for x in brain._online([{"role": "user", "content": "x"}], "k", False, False, plain=True)] == ["hi"]
        monkeypatch.setitem(brain._WARM, "at", -99.0), monkeypatch.setitem(brain._WARM, "off", True)
        await brain.warm()  # the laptop only: nobody is greeted
        await brain._line().close()
        await runner.cleanup()

    asyncio.run(go())
    assert len(seen) == 4 and len(set(seen)) == 1


# ── What the walk through the ear found (31 Dec 2026): a spoken sentence, the real page, the first sound of the answer ──
def test_the_clock_is_no_blame():
    from jinn import mood

    assert mood.read("কয়টা বাজে") is None and mood.read("এখন কটা বাজে?") is None and mood.read("কত বাজে") is None
    assert mood.read("তুমি বাজে কাজ করছো")[0] == "hurt"


def test_a_timer_heard_a_little_wrong_and_the_next_sentence(monkeypatch, tmp_path):
    from jinn import agenda

    for said in ("পাঁচ মিনিটে টাইমার দাও", "পাঁচ মিনিটের টাইমার দাও", "10 minute timer"):
        assert agenda.when(said).span, said
    monkeypatch.setattr(agenda.AGENDA, "waiting", {"kind": "timer", "text": "", "said": "timer", "asked": agenda.time.time()})
    assert agenda.match("আমার মন খারাপ আজকে") is None  # it became a timer of four hours
    assert agenda.match("দশ মিনিট")[0] == "set_reminder"


def test_a_bengali_order_is_not_given_to_the_english_ear():
    from jinn import server

    assert server._ENDS_BENGALI.search("ডাউনলোড বোল্ডারটা খোলো") and not server._ENDS_BENGALI.search("ওপেন দা ডোর")


# ── Arrangements of windows with a name ─────────────────────────────────────────
def test_an_arrangement_is_kept_and_comes_back(tmp_path, monkeypatch):
    from jinn import arrange, setups

    monkeypatch.setattr(setups, "FILE", tmp_path / "setups.json")
    monkeypatch.setitem(onscreen.STATE, "open", [{"kind": "folder", "key": "folder", "name": "Downloads", "place": "Downloads", "url": ""}, {"kind": "terminal", "key": "terminal", "name": "", "place": "", "url": ""}])
    monkeypatch.setitem(onscreen.STATE, "windows", [{"kind": "folder", "key": "folder", "x": 0, "y": 0, "w": 60, "h": 100}, {"kind": "terminal", "key": "terminal", "x": 60, "y": 0, "w": 40, "h": 100}])
    assert len(arrange.inside_now()) == 2
    files = Files(home=tmp_path)
    kept = setups.match("এই সাজানোটা পড়া নামে রাখো")
    assert kept[:2] == ("window_setup", {"do": "save", "name": "পড়া"})
    asyncio.run(setups.window_setup(files, **kept[1]))
    assert setups.match("save this layout as work")[1] == {"do": "save", "name": "work"} and setups.match("bring the open windows") is None
    back = setups.match("পড়ার সাজানোটা আনো")
    assert back[1] == {"do": "bring", "name": "পড়া"}
    shown = asyncio.run(setups.window_setup(files, **back[1])).show["layout"]
    assert shown["items"][0]["folder"] == "Downloads" and shown["items"][1]["key"] == "terminal" and shown["boxes"] == [[0.0, 0.0, 0.6, 1.0], [0.6, 0.0, 0.4, 1.0]]
    assert setups.match("আমার সাজানোগুলো দেখাও")[1] == {"do": "list"}
    asyncio.run(setups.window_setup(files, "forget", "পড়া"))
    assert setups.rows() == {} and setups.match("পড়ার সাজানোটা আনো") is None


def test_bangla_is_written_by_the_one_that_can(monkeypatch):
    from aiohttp import ClientSession, web
    from aiohttp.test_utils import TestServer

    from jinn import brain, gemini, omni

    asked, away = [], []

    async def house(request):
        asked.append((await request.json())["model"])
        return web.json_response({}, status=404) if asked[-1] in away else web.json_response({"who": asked[-1]})

    async def go():
        app = web.Application()
        app.router.add_post("/chat/completions", house)
        async with TestServer(app) as far, ClientSession() as http:
            monkeypatch.setattr(brain, "NVIDIA", str(far.make_url("/")).rstrip("/"))
            monkeypatch.setattr(gemini, "usable", lambda: False), monkeypatch.setattr(omni, "usable", lambda: False)
            monkeypatch.setitem(brain._GONE, "until", 9e12), monkeypatch.setitem(brain._AWAY, "writer", 0.0)
            who = []
            for said in ("আমার মন খারাপ", "why is the sky blue"):
                who.append((await (await brain._knock(http, {"messages": [{"role": "user", "content": said}]}, "k", False)).json())["who"])
            away.append(brain.ONLINE_WRITER)
            who.append((await (await brain._knock(http, {"messages": [{"role": "user", "content": "আমার মন খারাপ"}]}, "k", False)).json())["who"])
            return who

    assert asyncio.run(go()) == [brain.ONLINE_WRITER, brain.ONLINE_RESERVE, brain.ONLINE_RESERVE]
    assert not brain._writer()


def test_the_voice_is_given_back_before_the_next_answer():
    page = (ROOT / "src/jinn/ui/app.js").read_text(encoding="utf-8")
    send = page[page.index("async function send(") :][:1400]
    assert "if (held && !live) goOn();" in send


@pytest.mark.parametrize("heard", ["ডাউনলোড বোল্ডারটা খোলো", "ডকুমেন্টস ফোলার খোল।", "স্ক্রিনশ নাও", "স্ক্রিনস নাও", "হুম যাও।", "আজকের খবর শোনাও।", "উইন্ডোটা মিনিমাইজ করো।", "ওয়ার্ল্ড বেঞ্চ খোলো।"])
def test_the_slips_of_the_small_ear_are_known(heard):
    from jinn import server

    assert server.known_wish(server.small_ear(unicodedata.normalize("NFC", heard)))
    assert server.small_ear("আমার ফোল্ডার আর রোড") == "আমার ফোল্ডার আর রোড"


def test_an_order_has_every_tool_before_it():
    from jinn import brain

    for said in ("search for the best laptop 2026 in my browser", "type hello world here", "এখানে hello লেখো", "please open it"):
        assert brain._TO_DO.search(unicodedata.normalize("NFC", said)), said
    for said in ("রবীন্দ্রনাথ কে ছিলেন?", "why is the sky blue", "আমার মন খারাপ", "how do I learn faster?"):
        assert not brain._TO_DO.search(unicodedata.normalize("NFC", said)), said


def test_a_word_taught_twice_is_simply_known():
    from jinn import words

    assert words.learn_word(Files(), "Brave", "brave").ok


def test_a_bare_typed_without_typing_is_caught():
    from jinn import honest, mousekeys

    for said in ("Typed.", "Done.", "Searching in your browser.", "খুলেছি।"):
        assert honest.idle(said, [])
    assert not honest.idle("The sky is blue because of the air.", [])
    assert mousekeys.match("type hello world here")[1] == {"text": "hello world"} and mousekeys.match("type of battery") is None


def test_searching_in_his_browser_needs_no_brain():
    from jinn import everyday, honest

    assert everyday.match("search for the best laptop 2026 in my browser")[:2] == ("search_in_browser", {"query": "the best laptop 2026"})
    assert everyday.match("ব্রাউজারে সস্তা ল্যাপটপ সার্চ করো")[:2] == ("search_in_browser", {"query": "সস্তা ল্যাপটপ"})
    assert honest.idle("Done. The results are in front of you.", [])
