"""Beta 21: what Saif found when he used Beta 20 himself, on the morning of 31 December 2026."""

import asyncio
import json
import re
import time
import unicodedata
from pathlib import Path

import aiohttp
import pytest

from jinn import commands, icons, live, mentor, mousekeys, onscreen, reach, rooms, sight, teach
from jinn.tools import Files, ToolError

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "src/jinn/ui"
bn = lambda t: unicodedata.normalize("NFC", t)  # noqa: E731


@pytest.fixture
def inside(monkeypatch):
    """Jinn fills the screen, and he looks at it."""
    monkeypatch.setitem(onscreen.INSIDE, "small", False)
    monkeypatch.setitem(onscreen.STATE, "hidden", False)
    monkeypatch.setitem(onscreen.STATE, "away", False)
    monkeypatch.setitem(onscreen.STATE, "buttons", ["Search", "Stop", "Bench, put down", "Views", "Talk", "Small", "Add"])


# ── The eye ───────────────────────────────────────────────────────────────


def test_what_the_small_eye_sets_the_large_one_sets_too():
    """Both are drawn by one program. After Space the large eye had kept uOwn = 1: a huge iris and no stars."""
    text = (UI / "glass.js").read_text("utf-8")
    calls = [set(re.findall(r"\b(u[A-Z]\w*):", c)) for c in re.findall(r"draw\(made\.ball, \{(.*?)\}, (?:null|wet)", text)]
    assert len(calls) == 2
    large, small = calls
    assert small <= large, small - large


def test_the_ball_is_the_same_in_every_state():
    text = (UI / "scene.js").read_text("utf-8")
    states = text[text.index("const STATES = {") : text.index("const NUMBERS")]
    assert not re.search(r"\b(?:a|b|ring|lens|knot|turb|tumble|race|work):", states)  # no other colour and no other form, only how fast it moves
    assert "LIVELY = {}" in (UI / "dial.js").read_text("utf-8")


def test_the_eye_is_never_drawn_with_fewer_points():
    scene, glass = (UI / "scene.js").read_text("utf-8"), (UI / "glass.js").read_text("utf-8")
    assert "canvas.width = out[0]" in scene and "scale / quality" in scene
    assert "null, width, height" not in glass  # everything that goes to the screen goes there in full
    assert "visibilitychange" in scene and "settled" in scene  # a window that comes back is no slow computer


def test_there_is_no_aura():
    assert not re.search(r"uAura|auraOn|\bAURA\b", (UI / "city.js").read_text("utf-8"))
    assert '"Aura"' not in (UI / "app.js").read_text("utf-8")


def test_the_middle_is_the_middle():
    scene, css, stage = ((UI / n).read_text("utf-8") for n in ("scene.js", "ui.css", "stage.js"))
    assert "docked" not in scene and "--dock" not in css
    assert 'if (view === "mind") scene.camera()' in stage


def test_a_change_of_the_window_never_asks_the_room_of_the_web():
    text = (ROOT / "src/jinn/desktop.py").read_text("utf-8")
    from_, to = text.index("def changeEvent"), text.index("def room(self)")
    assert "self.web." not in text[from_:to]


# ── Its own window ────────────────────────────────────────────────────────


@pytest.mark.parametrize("said, place", [
    ("Open the Views folder to see what is inside it.", "tray"), ("Open the Views folder inside the Jinn folder to see its contents.", "tray"), ("Navigate to the home view in Jinn", "home"),
    ("Navigate to the space view in Jinn", "space"), ("Click the Views button and navigate to the space view", "space"), ("Click on the space option visible on the screen", "space"),
    ("Open the work view in Jinn", "work"), ("Open the mind view in Jinn", "mind"), ("ভিউজে ক্লিক করো", "tray"), ("ভিউজ খোলো", "tray"), ("স্পেসে ক্লিক করো", "space"), ("ওয়ার্কে যাও", "work"), ("ওয়ার্ক খোলো", "work"),
])  # fmt: skip
def test_every_way_he_or_live_said_it_that_morning(inside, said, place):
    found = commands.match(said)
    assert found and found.tool == "visit" and found.values["place"] == place


@pytest.mark.parametrize("said", ["open the web folder", "open my work folder", "Click the home button", "click on settings", "press the search button"])
def test_a_word_that_stands_elsewhere_too_is_not_taken_for_jinns(inside, said):
    found = commands.match(said)
    assert not found or found.tool != "visit"


def test_a_click_while_he_works_elsewhere_is_not_for_jinn(inside, monkeypatch):
    monkeypatch.setitem(onscreen.STATE, "away", True)
    assert rooms._own("click on space") == "" and rooms._own("open the space view") == "space"


def test_a_view_is_opened_though_no_button_of_that_name_is_seen(inside, tmp_path):
    result = onscreen.press_button(Files(tmp_path), "space")
    assert result.show == {"visit": "space", "close": False}
    assert onscreen.press_button(Files(tmp_path), "Talk").show == {"press": "Talk"}
    with pytest.raises(ToolError):
        onscreen.press_button(Files(tmp_path), "launch rocket")


def test_views_is_shown_on_the_button_itself(inside, tmp_path, monkeypatch):
    async def never(*_a, **_k):
        raise AssertionError("another window was called to the front")

    monkeypatch.setattr(reach, "work_window", never)
    result = asyncio.run(reach.point_at(Files(tmp_path), "Views text in the bottom left tray"))
    assert result.show["point"] == "Views"
    assert asyncio.run(reach.point_at(Files(tmp_path), "space")).show["point"] == "Space"
    assert onscreen.mine("the microphone button in the Claude app") == ""


# ── Signs ─────────────────────────────────────────────────────────────────


def bar(size=20, dark=True, marks=("microphone", "send", "plus", "gear"), at=60):
    """A bar with buttons that bear no words, drawn at another size than the drawings have."""
    import numpy as np
    from PIL import Image

    ground, ink = ((38, 38, 36), (194, 192, 182)) if dark else ((250, 249, 245), (61, 61, 58))
    image = Image.new("RGB", (900, 300), ground)
    places = {}
    for i, name in enumerate(marks):
        drawn = Image.fromarray((icons._drawings()[name][0][0] * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
        x = at + i * 90
        image.paste(Image.new("RGB", (size, size), ink), (x, 200), drawn)
        places.setdefault(name, (x + size / 2, 200 + size / 2))
    return image, places


@pytest.mark.parametrize("size", [16, 20, 26])
@pytest.mark.parametrize("dark", [True, False])
@pytest.mark.parametrize("said, name", [("the microphone button in the Claude app", "microphone"), ("মাইক বাটন", "microphone"), ("send button", "send"), ("settings", "gear")])
def test_a_button_without_words_is_known_by_its_form(size, dark, said, name):
    image, places = bar(size, dark)
    one = icons.sure(icons.find(image, said))
    assert one and abs(one.middle[0] - places[name][0]) < 6 and abs(one.middle[1] - places[name][1]) < 6


def test_two_that_look_alike_are_not_guessed():
    image, _ = bar(marks=("microphone", "plus", "microphone"))
    found = icons.find(image, "microphone button")
    assert len(found) == 2 and icons.sure(found) is None


def test_no_sign_is_seen_where_there_is_none():
    image, _ = bar(marks=("plus", "bell", "trash"))
    assert icons.find(image, "microphone") == [] and icons.find(image, "the blue whale") == []


def screen(monkeypatch, image):
    class Window:
        id, app, program, title, small, front, x, y, w, h = "1", "com.anthropic.claude", "Claude", "Claude", False, True, 0, 0, 900, 300

    async def windows():
        return [Window]

    async def words(only_front=False, **_k):
        sight.SHOT.update(image=image, words=[("ওই মাইক বাটন নিয়ে কথা", 300.0, 60.0)], front=only_front, at=time.monotonic())
        reach._BOXES.clear()
        reach._BOXES[300.0, 60.0] = (200, 50, 200, 20)
        return sight.SHOT["words"]

    async def one():
        return 1.0

    async def nothing(*_a, **_k):
        return None

    monkeypatch.setattr(reach.DESKTOP, "windows", windows, raising=False)
    monkeypatch.setattr(reach, "read_screen", words)
    monkeypatch.setattr(reach, "_scale", one)
    monkeypatch.setattr("jinn.controls.read", nothing)
    monkeypatch.setattr(sight, "ready", lambda: False)
    monkeypatch.setitem(onscreen.INSIDE, "small", True)
    return Window


def test_the_sign_is_found_and_not_the_word_in_the_talk_beside_it(monkeypatch):
    image, places = bar()
    screen(monkeypatch, image)
    _, x, y = asyncio.run(reach._find("মাইক বাটন"))
    assert abs(x - places["microphone"][0]) < 6 and abs(y - places["microphone"][1]) < 6


def test_when_it_is_not_certain_he_gets_numbers_and_nothing_is_pressed(monkeypatch, tmp_path):
    image, _ = bar(marks=("microphone", "plus", "microphone"))
    window = screen(monkeypatch, image)
    shown, pressed = {}, []

    async def show(name, box=None, **about):
        shown[name] = about
        return True

    async def front():
        return window

    async def press(*a, **_k):
        pressed.append(a)
        from jinn.tools import Result

        return Result("Clicked", title="Clicked")

    async def aside(*_a):
        return None

    monkeypatch.setattr(reach, "show_act", show)
    monkeypatch.setattr(reach, "work_window", front)
    monkeypatch.setattr(reach, "_press_at", press)
    monkeypatch.setattr("jinn.bar.out_of", aside)
    result = asyncio.run(reach.click_on_screen(Files(tmp_path), "microphone button"))
    assert result.title == "Which one?" and result.doubt and not pressed and len(shown["mark_screen"]["marks"]) == 2
    asyncio.run(teach.mark_screen(Files(tmp_path), press="2"))
    assert pressed and pressed[0][0] == "microphone button" and reach._HOW["by"] == "icon" and reach._HOW["icon"]  # and it is kept with its picture


# ── The mouse, the master, Live ───────────────────────────────────────────


@pytest.mark.parametrize("said", ["where is my mouse", "Look at the screen where the mouse cursor is located", "Point at the current location of the mouse cursor", "আমার মাউস কোথায়"])
def test_where_the_mouse_is_the_desktop_tells(said):
    assert mousekeys.match(said)[0] == "where_is_mouse"


@pytest.mark.parametrize("said", ["ওস্তাদকে ডাকো।", "ওস্তাদের হেল্প নাও", "উস্তাদের সাহায্য নাও", "call the master", "তুমি ভুল পয়েন্ট করেছো, ওস্তাদকে জিজ্ঞেস করো।"])
def test_he_calls_the_master(said):
    assert mentor.match(said)[0] == "ask_master" and mentor._question(type("F", (), {"asked": said})(), said) is None


@pytest.mark.parametrize("said", ["ওস্তাদ জাকির হোসেনের গান চালাও", "open claude", "call my mother"])
def test_not_every_master_is_meant(said):
    mentor.STATE["offer"] = None
    assert mentor.match(said) is None


def test_the_master_gets_what_just_went_wrong(monkeypatch):
    now = time.time()
    monkeypatch.setattr(mentor.JOURNAL, "events", lambda hours: [{"time": now - 60, "kind": "fail", "tool": "press_button", "asked": "Navigate to the space view", "why": "There is no button “space”"}, {"time": now - 40, "kind": "complaint", "asked": "Point at Views", "answer": "Done.", "why": "তুমি ভুল পয়েন্ট করেছো"}])
    story = mentor._last_stuck()
    assert story["wish"] == "Point at Views" and "ভুল" in story["failed"]


@pytest.mark.parametrize("he, you", [("ওস্তাদকে ডাকো।", "আমি তো আছিই আপনার পাশে!"), ("এখন কয়টা বাজে?", "এখন ভোর ২টা ৪৭ মিনিট।"), ("আমি ক্লডের মাইক বোতামে ট্যাপ করছি।", "ঠিক আছে, আমি খেয়াল রাখছি।"), ("আমার স্ক্রিন দেখতে পাচ্ছ?", "জি, দেখতে পাচ্ছি।")])
def test_live_may_not_answer_that_out_of_its_head(he, you):
    assert "do_on_computer" in live.amiss(he, you)
    assert not live.amiss("আমিও ভালোই আছি।", "শুনে খুব ভালো লাগল।")


def test_live_knows_the_hour_it_began():
    assert time.strftime("%H:") in live.setup("x")["setup"]["systemInstruction"]["parts"][0]["text"].splitlines()[-1]


def test_a_sign_that_the_reader_took_for_a_letter_is_still_a_sign():
    """In the Claude app the microphone was read as one letter, and so it was left out."""
    words, boxes = [("Q", 10.0, 10.0), ("+ /", 60.0, 10.0), ("Reply to Claude", 200.0, 10.0)], {(10.0, 10.0): (2, 2, 16, 16), (60.0, 10.0): (50, 2, 20, 16), (200.0, 10.0): (120, 2, 160, 16)}
    assert icons.letters(words, boxes) == [(120, 2, 160, 16)]


def test_the_brain_knows_the_parts_of_its_own_window():
    from jinn.tools import TOOLS

    about = TOOLS["visit"].description
    assert "Views menu" in about and "never folders" in about and all(name in about for name in ("work", "log", "space", "mind"))


def test_a_picture_program_that_hangs_is_ended(monkeypatch, tmp_path):
    """It once hung, took all memory of his laptop, and nobody ended it."""
    if reach.place.WINDOWS:
        pytest.skip("Linux only")
    fake = tmp_path / "spectacle"
    fake.write_text(f"#!/bin/sh\necho $$ > {tmp_path}/pid\nexec sleep 60\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{__import__('os').environ['PATH']}")
    real = asyncio.wait_for
    monkeypatch.setattr(reach.asyncio, "wait_for", lambda what, _secs: real(what, 1))
    with pytest.raises(asyncio.TimeoutError):
        asyncio.run(reach._picture(tmp_path / "x.png", False))
    pid = int((tmp_path / "pid").read_text())
    assert not Path(f"/proc/{pid}").exists() and any("--data" in part for part in reach._LEASH)


# ── What he found after the first repair ──────────────────────────────────


def test_a_folder_inside_a_folder_does_not_turn_the_space_black():
    """Such a folder has no size of its own. Jinn swam to it, its place became no number, and every light of the Space went out until the next start."""
    text = (UI / "city.js").read_text("utf-8")
    swim = text[text.index("function swim(dt)") : text.index("let upFor = 0")]
    assert "p.s || 0.3" in swim and "Number.isFinite(J.x" in swim and not re.search(r"\* p\.s\b", swim)


def test_what_lies_in_the_trash_is_told(tmp_path):
    from jinn import tools

    info = tmp_path / ".local/share/Trash/info"
    info.mkdir(parents=True)
    (info / "ABCD.trashinfo").write_text(f"[Trash Info]\nPath={tmp_path}/Downloads/ABCD\nDeletionDate=2026-12-28T16:10:34\n")
    files = Files(tmp_path)
    assert tools._in_trash(files, ["abcd"]) == ["“ABCD” from ~/Downloads, thrown away on 2026-12-28"]
    assert "in the trash lies" in tools.find_files(files, "abcd").text
    (tmp_path / "abcd.txt").write_text("x")
    assert "in the trash" not in tools.find_files(files, "abcd").text


def test_space_is_no_window_but_it_is_open(inside, monkeypatch, tmp_path):
    from jinn import arrange

    async def none():
        return []

    monkeypatch.setattr(arrange, "stands", none)
    monkeypatch.setitem(onscreen.STATE, "windows", [])
    monkeypatch.setitem(onscreen.STATE, "open", [{"kind": "space", "key": "space", "name": "Space", "place": "", "url": ""}])
    said = asyncio.run(arrange.where_windows(Files(tmp_path), "space")).text
    assert "open there now" in said and "Not open anywhere" not in said
    assert "not open now" in asyncio.run(arrange.where_windows(Files(tmp_path), "mind")).text


# ── The network ───────────────────────────────────────────────────────────


def world(monkeypatch, link=True, doors=0.05, names=True):
    from jinn import net

    async def knock(host, port):
        if doors is None:
            raise OSError("no way")
        return doors

    class Loop:
        async def getaddrinfo(self, *_a):
            if not names:
                raise OSError("no name")
            return []

    monkeypatch.setattr(net, "_has_link", lambda: link)
    monkeypatch.setattr(net, "_knock", knock)
    monkeypatch.setattr(net.asyncio, "get_running_loop", lambda: Loop())
    return net


@pytest.mark.parametrize("how, state", [({}, "up"), ({"link": False}, "no_link"), ({"doors": None}, "no_internet"), ({"names": False}, "no_names"), ({"doors": 3.0}, "slow")])
def test_what_is_wrong_with_the_line_is_told_apart(monkeypatch, how, state):
    assert asyncio.run(world(monkeypatch, **how).look()) == state


def test_the_page_hears_of_a_change_at_once(monkeypatch):
    from jinn import net

    monkeypatch.setattr(net.JOURNAL, "add", lambda *a, **k: None)
    monkeypatch.setattr(net, "STATE", {"now": "up", "seq": 0, "since": time.time() - 100, "lasted": 0.0})

    async def both():
        net._turn = asyncio.Event()
        waits = asyncio.create_task(net.told(0, 5))
        await asyncio.sleep(0.05)
        assert not waits.done()
        net.turned("no_internet")
        return await asyncio.wait_for(waits, 1)

    now = asyncio.run(both())
    assert now["down"] and now["seq"] == 1 and "ইন্টারনেট" in bn(now["say"][0]) and net.down()


def test_the_reason_of_a_failure_is_the_network(monkeypatch):
    from jinn import net
    from jinn.brain import Call
    from jinn.tools import Result

    work = [("", [], [(Call("web_search", {}), Result("failed", ok=False))])]
    monkeypatch.setitem(net.STATE, "now", "up")
    assert net.because(work, "পারিনি।", True) == ""
    monkeypatch.setitem(net.STATE, "now", "no_internet")
    assert "ইন্টারনেট নেই" in net.because(work, "পারিনি।", True) and net.because(work, "ইন্টারনেট নেই, তাই পারিনি।", True) == ""
    assert net.because([("", [], [(Call("move_file", {}), Result("failed", ok=False))])], "পারিনি।", True) == ""
    assert live._why("ClientError") == "No internet"


@pytest.mark.parametrize("said, asks", [("নেট আছে?", True), ("নেটওয়ার্ক ঠিক আছে?", True), ("is the internet working", True), ("নেট এর অবস্থা কেমন", True), ("open network settings", False), ("ওয়াইফাই পাসওয়ার্ড কী", False), ("network", False)])
def test_is_the_net_there(said, asks):
    from jinn import net

    assert bool(net.match(said)) is asks


def test_enter_is_only_a_search_when_the_page_answers(monkeypatch):
    """On YouTube the old page was read before the new results came, and he was told that it had been searched."""
    from jinn import browser

    one, seen = browser.BROWSER, []

    def page(answers_after):
        calls = {"n": 0}

        async def run(code, *_a, **_k):
            if code.startswith("location.href"):
                calls["n"] += 1
                return "new" if answers_after and calls["n"] > answers_after else "old"
            return None

        return run

    async def nothing(*_a, **_k):
        return None

    async def look(*_a, **_k):
        seen.append(1)
        return "page"

    for name in ("_spot", "_call", "key", "_settle", "_quiet"):
        monkeypatch.setattr(one, name, nothing)
    monkeypatch.setattr(one, "look", look)
    monkeypatch.setattr(one, "item", lambda n: (0, {"kind": "field"}))
    monkeypatch.setattr(one, "_loaded", asyncio.Event())
    monkeypatch.setattr(browser.asyncio, "sleep", nothing)
    monkeypatch.setattr(one, "run", page(3))
    asyncio.run(one.type("1", "HOOR", True))
    assert one.answered
    monkeypatch.setattr(one, "run", page(0))
    asyncio.run(one.type("1", "HOOR", True))
    assert not one.answered


@pytest.mark.parametrize("said", ["কনভারসেশন বন্ধ করো", "conversation বন্ধ করো", "close the conversation"])
def test_the_conversation_is_closed_at_once(inside, said):
    found = commands.match(said)
    assert found and found.tool == "visit" and found.values["place"] == "close talk"


# ── Beta 22: the talk holds, and a press is a press ───────────────────────


def test_he_says_himself_when_he_begins_and_ends(monkeypatch):
    """A pause of 0.9 s ended his turn; Google answered half sentences with “হ্যাঁ?” (31 Dec 2026)."""
    said = live.setup("gemini-3.8-live")["setup"]
    assert said["realtimeInputConfig"]["automaticActivityDetection"] == {"disabled": True}
    assert "জিন" in said["inputAudioTranscription"]["customVocabulary"] and len(said["inputAudioTranscription"]["customVocabulary"]) <= 100

    sent = []

    class Google:
        async def send_json(self, x):
            sent.append(x)

        async def close(self):
            pass

    class Page:
        def __aiter__(self):
            return self.rows()

        async def rows(self):
            for do in ("start", "end"):
                yield type("M", (), {"type": aiohttp.WSMsgType.TEXT, "data": json.dumps({"do": do})})
            yield type("M", (), {"type": aiohttp.WSMsgType.TEXT, "data": json.dumps({"do": "after", "turn": "t1", "wish": "click it"})})

    learning = type("L", (), {"recent": lambda self, *a: [{"id": "t1", "answer": "Pressed Personal.", "brain": "local"}], "turn": lambda self, id: next((t for t in self.recent() if t["id"] == id), None)})()
    asyncio.run(live._from_page(Page(), Google(), learning))
    assert [next(iter(x["realtimeInput"])) for x in sent] == ["activityStart", "activityEnd", "text"]
    assert "Pressed Personal" in sent[2]["realtimeInput"]["text"] and "click it" in sent[2]["realtimeInput"]["text"]


@pytest.mark.parametrize("his, there, same", [("পার্সোনাল প্রোফাইলে", "Personal", True), ("সাবস্ক্রাইব", "Subscribe", True), ("নেক্সট", "Next", True), ("ক্যান্সেল", "Cancel", True), ("সাইন ইন", "Sign in", True), ("ফাইল", "Profile", False), ("গান", "main", False), ("ফন্ট", "Find", False), ("save", "Save", False)])
def test_a_name_said_in_bangla_stands_there_in_english(his, there, same):
    from jinn import words

    assert (words.alike(his, there) >= 0.68) is same


def test_his_word_finds_the_profile():
    from jinn import controls, reach

    assert reach.find_on_screen([("main", 50, 10), ("Personal", 10, 10), ("Who's using Brave?", 9, 9)], "পার্সোনাল প্রোফাইল")[0] == "Personal"
    C = controls.Control
    assert controls.rank([C("main", "button", 0, 0, 9, 9), C("Personal", "button", 0, 0, 9, 9)], "পার্সোনাল প্রোফাইলে")[0][1].name == "Personal"


@pytest.mark.parametrize("found, answered, says", [({"done": True}, True, "answered"), ({"done": True, "on": True}, True, "is ON"), ({"unsure": True}, False, "Do NOT press it again"), ({"error": "moved"}, True, None), ({"done": True}, False, None)])
def test_the_program_presses_it_itself(monkeypatch, found, answered, says):
    from jinn import controls, reach

    button = controls.Control("Personal", "switch" if "on" in found else "button", 0, 0, 9, 9, way=[1, 2])

    async def press(*_a):
        return found

    async def answer(*_a):
        return answered

    async def none(*_a):
        return None

    async def nothing(*_a, **_k):
        return False

    monkeypatch.setattr(reach.place, "WINDOWS", False)
    monkeypatch.setattr(reach, "_HOW", {"by": "name", "told": type("T", (), {"window": type("W", (), {"app": "brave"})}), "control": button, "where": "x", "what": "Personal"})
    monkeypatch.setattr(controls, "press", press)
    monkeypatch.setattr(reach, "_answered", answer)
    monkeypatch.setattr(reach, "show_act", nothing)
    monkeypatch.setattr(reach, "_window_now", none)
    monkeypatch.setattr(reach, "_learned", lambda *_a: None)
    said = asyncio.run(reach._press_direct("Personal", "Personal"))
    assert said is None if says is None else says in said.text


def test_a_message_whose_end_is_unknown_is_not_sent_twice():
    from jinn.honest import Once

    once, letter = Once(), {"app": "whatsapp", "to": "Rahim", "text": "I come at five"}
    assert not once.before("send_message", letter)
    once.after("send_message", letter, False, False)
    assert "may have gone out" in once.before("send_message", letter) and not once.before("send_message", {**letter, "to": "Karim"})
    once.after("look_at_screen", {}, True, True)
    assert not once.before("send_message", letter)


def test_proved_needs_the_number_of_a_result(tmp_path):
    from jinn import goal
    from jinn.tools import Result

    one = goal.Goal("open the note", folder=tmp_path)
    one.keep("open_file", {}, Result("opened"))
    asked = []

    async def say(messages, *_a):
        asked.append(messages[-1]["content"])
        return json.dumps({"demands": [{"demand": "open the note", "state": "proved", "why": "it says so"}]})

    assert "no result in the record" in asyncio.run(goal.examine(one, "Done", say))[0] and len(asked) == 2 and "without a number" in asked[1]


def test_one_digit_more_is_a_change():
    from PIL import Image, ImageDraw

    one = Image.new("L", (640, 517), 30)
    two = one.copy()
    ImageDraw.Draw(two).text((600, 90), "7", fill=230, font_size=15)
    assert reach._differ(one, two) and not reach._differ(one, one.copy())


def test_the_thing_beside_it_is_not_the_thing():
    """In the chooser of Brave only the three dots tell a name: “More actions for Personal”. Pressed, they open the wrong menu."""
    from jinn import controls

    rows = [controls.Control("More actions for Personal", "button", 0, 0, 24, 24), controls.Control("Guest mode", "button", 0, 0, 99, 24)]
    told = type("T", (), {"controls": rows, "place": "brave", "web": False})()
    assert controls.pick(told, "পার্সোনাল প্রোফাইলে") is None and controls.pick(told, "Personal") is None
    assert controls.pick(told, "more actions for Personal").name == "More actions for Personal"


@pytest.mark.parametrize("said, left", [("Personal profile in Brave", "Personal profile"), ("the send button in the Claude app", "the send button"), ("Save on the screen", "Save"), ("Sign in", "Sign in"), ("Log in with Google", "Log in with Google"), ("Settings in Firefox", "Settings in Firefox")])
def test_the_program_he_works_in_is_no_part_of_the_name(said, left):
    window = type("W", (), {"program": "Claude" if "Claude" in said else "Brave", "app": "com.anthropic.Claude" if "Claude" in said else "brave-browser"})()
    assert reach._without_place(said, window) == left


def test_a_wish_with_dao_in_it_is_no_yes(tmp_path):
    """“ওটার নাম টেস্ট করে দাও” while a question was open would have been a yes to that question."""
    import shutil
    import subprocess

    if not shutil.which("node"):
        pytest.skip("no node")
    app = (Path(live.__file__).parent / "ui/app.js").read_text("utf-8")
    code = app[app.index("  const wordSet = ") : app.index("  async function askAloud(")]
    cases = {"হ্যাঁ, করো।": True, "দাও": True, "না, থাক।": False, "ওটার নাম টেস্ট করে দাও": None, "ফাইলটার নাম বদলে টেস্ট দাও": None, "না, ওটার নাম টেস্ট দাও": False, "I'm giving you permission": True, "কয়টা বাজে এখন?": None}
    code += "\nconst wordsOf = (t) => t.normalize('NFC').toLowerCase().match(/[\\p{L}\\p{M}\\p{N}]+/gu) || [];\nconsole.log(JSON.stringify(" + json.dumps(list(cases)) + ".map((t) => saidYes(wordsOf(t)))));"
    (tmp_path / "v.js").write_text(code, "utf-8")
    said = subprocess.run(["node", str(tmp_path / "v.js")], capture_output=True, text=True, check=True).stdout
    assert json.loads(said) == list(cases.values())


@pytest.mark.parametrize("said", ["মাইক বাটন", "mic button", "the microphone", "মাইক্রোফোন"])
def test_the_microphone_is_known_by_its_name(said):
    from jinn import controls

    C = controls.Control
    rows = [C("Send message", "button", 0, 0, 9, 9), C("Microphone", "button", 0, 0, 9, 9), C("Subscribe", "button", 0, 0, 9, 9)]
    assert controls.rank(rows, said)[0][1].name == "Microphone"


def test_while_he_talks_nothing_is_studied(monkeypatch, tmp_path):
    """The small brain tried his sentences fifty seconds after his last word; his next click took seventeen seconds."""
    from jinn import proof, study

    done = []

    async def step():
        done.append(1)
        return ""

    monkeypatch.setattr(proof, "step", step)
    monkeypatch.setitem(live.STATE, "open", 1)
    assert study._he_talks()
    monkeypatch.setattr(study, "LAST_USED", [time.monotonic() - 60])

    async def nothing(*_a, **_k):
        return ""

    from jinn import apprentice, insight, mentor, rehearse

    monkeypatch.setattr(apprentice, "step", nothing)
    monkeypatch.setattr(mentor, "step", nothing)
    monkeypatch.setattr(rehearse, "due", lambda: False)
    monkeypatch.setattr(rehearse, "step", nothing)
    monkeypatch.setattr(insight, "waiting", lambda: False)
    asyncio.run(study._for_him({}))
    study.LAST_USED[0] = time.monotonic() - study.QUIET - 5
    asyncio.run(study._for_him({}))
    assert not done  # Live is open still
    monkeypatch.setitem(live.STATE, "open", 0)
    asyncio.run(study._for_him({}))
    assert done


def test_a_line_that_breaks_forgets_nothing(tmp_path, monkeypatch):
    """He told Live the name of his cat, Google broke the line, and ten seconds later Jinn said “you never told me” (31 Dec 2026)."""
    from aiohttp import ClientSession, web
    from aiohttp.test_utils import TestServer

    from jinn import gemini, server
    from jinn.learning import Learning
    from jinn.settings import SETTINGS, Settings

    laid = []

    async def google(request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        laid.append(json.dumps((await ws.receive_json())["setup"], ensure_ascii=False))
        await ws.send_json({"setupComplete": {}})
        if len(laid) == 1:
            await ws.send_json({"sessionResumptionUpdate": {"newHandle": "old"}})
            await ws.send_json({"serverContent": {"inputTranscription": {"text": "ওর নাম মিঠু, আর ও মাছ খায়।"}}})
            await ws.close()  # before a word of an answer
            return ws
        async for _ in ws:
            pass
        return ws

    async def go():
        far = web.Application()
        far.router.add_get("/live", google)
        async with TestServer(far) as away, TestServer(server.create_app(learning=Learning(tmp_path / "learned"))) as house, ClientSession() as http:
            monkeypatch.setattr(live, "URL", str(away.make_url("/live")).replace("http", "ws"))
            monkeypatch.setattr(gemini, "key", lambda: "k")
            monkeypatch.setitem(live.STATE, "model", "gemini-3.8-live")
            monkeypatch.setitem(live.STATE, "handle", "")
            monkeypatch.setattr(SETTINGS, "file", tmp_path / "settings.json")
            Settings(tmp_path / "settings.json").set("live", True)
            async with http.ws_connect(house.make_url("/api/live"), headers={"Origin": f"http://127.0.0.1:{house.port}"}) as page:
                kinds = [(await page.receive_json(timeout=5))["type"] for _ in range(4)]
                assert kinds == ["ready", "he", "again", "ready"]

    asyncio.run(go())
    assert "মিঠু" not in laid[0] and "মিঠু" in laid[1] and '"old"' in laid[1]


def test_closed_twice_is_closed_and_jinn_says_what(monkeypatch):
    from types import SimpleNamespace

    from jinn import arrange, brain, desk
    from jinn.windows import Window

    calc = Window(**{**{f: 0 for f in Window.__dataclass_fields__}, "id": "1", "title": "KCalc", "app": "org.kde.kcalc", "front": True, "small": False})
    assert arrange.choose("Calculator", [calc]) is calc and arrange.choose("ক্যালকুলেটর", [calc]) is calc
    here = [calc]

    class Fake:
        async def windows(self):
            return list(here)

        async def do(self, action, window):
            here.clear()

        async def find(self, name):
            raise desk.ToolError(f"No open window is called {name}")

    async def nothing(*_a, **_k):
        return False

    monkeypatch.setattr(desk, "DESKTOP", Fake())
    monkeypatch.setattr(desk, "show_act", nothing)
    monkeypatch.setattr(desk, "_CLOSED", [])
    monkeypatch.setattr(desk, "_inside", lambda *_: None)
    first = asyncio.run(desk.window_control(None, "close", "Calculator"))
    again = asyncio.run(desk.window_control(None, "close", "Calculator"))
    said = [brain._said_ready(SimpleNamespace(name="window_control", arguments={}), True, r) for r in (first, again)]
    assert "was closed" in first.text and "already" in again.text and again.ok
    assert "বন্ধ করেছি" in said[0] and "আগেই" in said[1]
    with pytest.raises(desk.ToolError):
        asyncio.run(desk.window_control(None, "close", "Gimp"))


def test_how_long_a_pause_may_be(tmp_path):
    """Between two halves of a sentence he may breathe; after a whole one he does not wait."""
    import shutil
    import subprocess

    if not shutil.which("node"):
        pytest.skip("no node")
    app = (Path(live.__file__).parent / "ui/app.js").read_text("utf-8")
    code = app[app.index("  const word = (list) =>") : app.index("  let patience = ")] + app[app.index("  function pauseFor(") : app.index("  // Is it only Jinn's own voice")]
    long = ["আমি কালকে", "ডাউনলোড ফোল্ডারটা", "আমার ছবির ফোল্ডারের মধ্যে", "ওই ফাইলটার", "আমি তো", "জিন, তুমি একটু", "তারপর", "I want to go to"]
    short = ["আর সে কী খায়?", "কত হয়", "ডাউনলোড ফোল্ডারটা খুলে দাও", "খুলে দাও তো।", "ওর নাম কী ছিল", "তোমার কোনটা", "আমি সিলেট যেতে চাই", "open the folder please"]
    code += "\nconsole.log(JSON.stringify([" + json.dumps(long) + ".map((t) => pauseFor(t.normalize('NFC'), 0.9)), " + json.dumps(short) + ".map((t) => pauseFor(t.normalize('NFC'), 0.2))]));"
    (tmp_path / "p.js").write_text(code, "utf-8")
    slow, quick = json.loads(subprocess.run(["node", str(tmp_path / "p.js")], capture_output=True, text=True, check=True).stdout)
    assert min(slow) >= 2.3 and max(quick) <= 0.95


def test_live_may_not_say_that_it_cannot_know_the_weather():
    assert live.amiss("আমি যেখানে যাব, সেখানে এখন ঠান্ডা কেমন?", "আপনি সিলেটে যাওয়ার কথা বলেছিলেন, কিন্তু সেখানকার আবহাওয়া জানার মতো কোনো টুল এখন আমার কাছে নেই।")
    assert live.amiss("সিলেটে ঠান্ডা কেমন?", "দুঃখিত, আমি সেখানকার তাপমাত্রা বা আবহাওয়া জানাতে পারছি না।")
    assert not live.amiss("শুরু থেকে কী কী বললাম, ছোট করে বলো।", "আপনি সিলেটে যেতে চেয়েছিলেন, আর জাফলং নিয়ে কথা হয়েছিল।")
    assert live.amiss("ছোট হও।", "ঠিক আছে।")
    assert not live.amiss("এই ফাইলটা নিয়ে আমরা কী কী করলাম?", "আমরা ফাইলটি তৈরি করে তাতে লেখা যোগ করেছিলাম, তারপর সেটি পড়ে শেষে ডিলিট করে দিয়েছি।")
    assert live.amiss("মিল্ক লিস্টে যোগ করো।", "লিস্টে যোগ করেছি।")


@pytest.mark.parametrize("said, place", [("become normal size", "home"), ("go back to normal size", "home"), ("get big again", "home"), ("return to the full size", "home"), ("be small", "small")])
def test_the_size_in_the_words_of_live(said, place):
    from jinn import direct

    assert direct.match(said)[1] == {"place": place}


def test_right_now_is_no_part_of_the_town():
    from jinn import weather

    assert weather.wanted("what is the weather in sylhet right now")["town"] == "sylhet"


def test_an_echo_goes_up_and_down_with_what_was_played(tmp_path):
    import shutil
    import subprocess

    if not shutil.which("node"):
        pytest.skip("no node")
    app = (Path(live.__file__).parent / "ui/app.js").read_text("utf-8")
    code = app[app.index("  const THIN = 4000") : app.index("  function isOwn(")]
    code += """
    let seed = 7; const chance = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const voice = (n) => { const w = new Float32Array(n); let loud = 0.2; for (let i = 0; i < n; i++) { if (i % 500 === 0) loud = chance() < 0.25 ? 0 : 0.05 + chance() * 0.4; w[i] = loud * (chance() - 0.5); } return w; };
    const was = voice(7600), echo = was.slice(1400, 6600).map((v) => v * 0.2 + (chance() - 0.5) * 0.001), him = voice(5200);
    console.log(JSON.stringify([follows(echo, was), follows(him, was), follows(him.map((v, i) => v + echo[i]), was), follows(him, new Float32Array(7600))]));"""
    (tmp_path / "e.js").write_text(code, "utf-8")
    own, him, both, nothing = json.loads(subprocess.run(["node", str(tmp_path / "e.js")], capture_output=True, text=True, check=True).stdout)
    assert own > 0.93 and him < 0.8 and both < 0.88 and nothing == 0


@pytest.mark.parametrize("silent, learns", [(30, False), (200, True)])
def test_with_live_open_all_day_jinn_still_learns(monkeypatch, tmp_path, silent, learns):
    """“If learning stops while Live is open, how does it learn from its mistakes?” (31 Dec 2026)"""
    from jinn import brain, study

    done = []

    async def reading(_record):
        done.append("online")
        return "x"

    async def lesson(_record):
        done.append("here")
        return "x"

    async def sleep(_seconds):
        raise KeyboardInterrupt

    monkeypatch.setitem(live.STATE, "open", 1)
    monkeypatch.setattr(study, "FOLDER", tmp_path)
    monkeypatch.setattr(study, "LAST_USED", [time.monotonic() - silent])
    monkeypatch.setattr(study, "reading", reading)
    monkeypatch.setattr(study, "lesson", lesson)
    monkeypatch.setattr(study, "_record", lambda: {"exams": [], "read": {}})
    monkeypatch.setattr(study, "_save", lambda _r: None)
    monkeypatch.setattr(study, "heat", lambda: 50)
    monkeypatch.setattr(study, "on_mains", lambda: True)
    monkeypatch.setattr(study.KEEPER, "due", lambda: False)
    monkeypatch.setattr(brain, "nvidia_key", lambda: "k")
    monkeypatch.setattr(brain, "free_memory", lambda: 6.0)
    monkeypatch.setattr(study.asyncio, "sleep", sleep)
    with pytest.raises(KeyboardInterrupt):
        asyncio.run(study.run())
    assert done == (["online"] if learns else [])
