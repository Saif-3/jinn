"""Windows side by side: his own sentences of 30 Dec 2026, a desktop that can be measured, and the page inside Jinn."""

import asyncio
import functools
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from jinn import arrange, brain, deeds, desk, learning, live, mousekeys, onscreen, panes, self as own
from jinn.tools import Files, ToolError
from jinn.windows import Desktop, Window

def ran(test):
    @functools.wraps(test)
    def run(*a, **k):
        return asyncio.run(test(*a, **k))

    return run


UI = Path(__file__).parents[1] / "src/jinn/ui"


@pytest.fixture(autouse=True)
def _clean():
    onscreen.told({"small": True, "open": [], "kept": []})
    yield
    onscreen.told({"small": None, "open": [], "kept": []})
    own.INSIDE.update(small=None, open=[])


class Desk:
    """A desktop of 1600 × 900 with real numbers in it. least: windows that cannot be narrower."""

    def __init__(self, *titles, least=None, stuck=()):
        self.rows = [Window(str(i), t, "org.kde.dolphin" if "Dolphin" in t else t.split(" — ")[-1].lower(), False, False, 30 + i * 20, 30 + i * 20, 700, 500) for i, t in enumerate(titles)]
        self.least, self.stuck, self.laid = least or {}, stuck, 0

    async def windows(self):
        return [Window(**vars(w)) for w in self.rows]

    async def area(self):
        return 0.0, 0.0, 1600.0, 900.0

    async def lay(self, places):
        self.laid += 1
        for id_, x, y, w, h in reversed(places):
            one = next(r for r in self.rows if r.id == id_)
            if one.title in self.stuck:
                continue
            one.x, one.y, one.w, one.h, one.small = x, y, max(w, self.least.get(one.title, 0)), h, False
            self.rows.remove(one), self.rows.append(one)
            for r in self.rows:
                r.front = r is one

    async def do(self, how, window):
        one = next(r for r in self.rows if r.id == window.id)
        if how == "front" and one.title not in self.stuck:
            one.small = False
            for r in self.rows:
                r.front = r is one
        elif how == "minimise":
            one.small, one.front = True, False

    find = Desktop.find


def _desk(monkeypatch, *titles, **more):
    d = Desk(*titles, **more)
    for m in (arrange, desk, onscreen):
        monkeypatch.setattr(m, "DESKTOP", d)
    real = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda s, *a: real(0))
    return d


D, P, O, M = (f"{n} — Dolphin" for n in ("Downloads", "Pictures", "Documents", "Music"))


@pytest.mark.parametrize(("said", "windows_", "places", "layout"), [
    ("Arrange the Downloads and Pictures folders side by side on the screen.", "Downloads; Pictures", "", "columns"),
    ("Restore and arrange the Downloads and Documents windows side by side on the desktop using KDE tiling shortcuts.", "Downloads; Documents", "", "columns"),
    ("Arrange the Downloads window on the left side and the Documents window on the right side of the screen side by side.", "Downloads; Documents", "left; right", ""),
    ("Open the Downloads and Pictures folders and arrange them side by side, with Downloads on the left and Pictures on the right.", "Downloads; Pictures", "left; right", ""),
    ("Bring the Downloads window to the front and arrange it side by side with the Pictures window, with Downloads on the left.", "Downloads; Pictures", "left; rest", ""),
    ("Bring the Pictures window to the front and place it on the left side of the screen.", "Pictures", "left", ""), ("Move the Documents folder to the right side of the screen.", "Documents", "right", ""),
    ("ডাউনলোডস আর পিকচারস পাশাপাশি রাখো", "Downloads; Pictures", "", "columns"), ("বামে ডাউনলোডস আর ডানে ডকুমেন্টস রাখো", "Downloads; Documents", "left; right", ""), ("ডাউনলোডস, পিকচারস আর ডকুমেন্টস পাশাপাশি রাখো", "Downloads; Pictures; Documents", "", "columns"),
    ("downloads bame ar documents dane rakho", "Downloads; Documents", "left; right", ""), ("Put Downloads top left, Pictures top right and Brave at the bottom", "Downloads; Pictures; brave", "top left; top right; bottom", ""),
    ("ডাউনলোডস আর পিকচারস এর জায়গা বদলাও", "Downloads; Pictures", "", "swap"), ("open downloads and pictures", "Downloads; Pictures", "", ""), ("উইন্ডোগুলো আগের মতো করে দাও", "", "", "before"), ("sob window pashapashi sajao", "", "", "columns"),
])  # fmt: skip
def test_his_words_for_several_windows(said, windows_, places, layout):
    tool, given, _ = arrange.match(said)
    assert tool == "arrange_windows" and (given.get("windows", ""), given.get("places", ""), given.get("layout", "")) == (windows_, places, layout), given


@pytest.mark.parametrize(("said", "n"), [("৩টা উইন্ডো পাশাপাশি রাখো", "3"), ("4 ta window pashapashi rakho", "4"), ("pashapashi 2 ta window rakho", "2"), ("এই দুইটা পাশাপাশি সাজাও", "2"), ("arrange these three windows side by side", "3")])
def test_only_a_number_is_enough(said, n):
    assert arrange.match(said)[1]["how_many"] == n


@pytest.mark.parametrize(("said", "names"), [
    ("Check the position of the Downloads and Documents windows on the screen.", "Downloads; Documents"), ("Check if the Downloads window is visible on the screen.", "Downloads"), ("Check the position of the Pictures window on the screen.", "Pictures"),
    ("Check if the Pictures window is open in the background.", "Pictures"), ("দুইটা কি পাশাপাশি নাই?", ""), ("জানালাগুলো কোথায় আছে?", ""),
])  # fmt: skip
def test_where_a_window_stands_is_measured(said, names):
    tool, given, _ = arrange.match(said)
    assert (tool, given.get("windows", "")) == ("where_windows", names)


@pytest.mark.parametrize("said", [
    "arrange a meeting with Rahim on the left bank", "sort downloads and pictures", "move the files from downloads to pictures", "Compare Brave and Chrome side by side", "ব্রেভ আর ক্রোমের মধ্যে কোনটা ভালো", "where is my downloads folder", "open brave and search for cats",
    "তুমি পাশাপাশি সাজাতে গিয়ে শুধু ডকুমেন্ট ফোল্ডারটাকেই ডান পাশ আর বাম পাশ করে ফেলেছো।", "delete downloads and pictures", "write two lines about music and pictures", "আমি দেখতে পাচ্ছি যে আমার বাম দিকে কনভারসেশন আছে।", "copy the pictures to documents", "আজকে তিনটা কাজ আছে",
])  # fmt: skip
def test_other_wishes_are_left_alone(said):
    assert arrange.match(said) is None, arrange.match(said)


@pytest.mark.parametrize("n", range(1, 10))
@pytest.mark.parametrize("how", ["", "columns", "rows", "grid", "main"])
@pytest.mark.parametrize("wide", [1280, 1600, 1920, 3440])
def test_the_boxes_fill_the_room_and_never_lie_over_each_other(n, how, wide):
    boxes, _ = arrange.even(n, wide, how)
    assert len(boxes) == n and abs(sum(w * h for _, _, w, h in boxes) - 1) < 0.001
    assert not any(arrange._over(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1 :])


@pytest.mark.parametrize("spots", [["left", "right"], ["left", "middle", "right"], ["top left", "top right", "bottom"], ["left", ""], ["left", "", ""], ["left", "right", "bottom"], ["right", "top left", "bottom left"], ["left", "left"], ["top", "", ""], ["left", "right", "top left"], ["top", "bottom", "left"], ["middle", ""]])
def test_places_that_he_names(spots):
    boxes = arrange.placed(spots)
    assert len(boxes) == len(spots) and not any(arrange._over(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1 :])


@ran
async def test_two_folders_of_one_program_get_two_places(monkeypatch):
    d = _desk(monkeypatch, D, O)
    result = await arrange.arrange_windows(Files(), "Downloads; Documents", "left; right")
    at = {w.title: (w.x, w.w) for w in d.rows}
    assert at == {D: (0, 800), O: (800, 800)}
    assert "মেপে দেখেছি" in arrange.say(result, True) and "Downloads is in the left half" in arrange.say(result, False)


@ran
async def test_what_did_not_move_is_said_and_never_called_done(monkeypatch):
    _desk(monkeypatch, D, O, stuck=(D,))
    with pytest.raises(ToolError, match="not right"):
        await arrange.arrange_windows(Files(), "Downloads; Documents")


@ran
async def test_a_window_that_needs_more_room_gets_it(monkeypatch):
    d = _desk(monkeypatch, D, P, "Studio — studio", least={"Studio — studio": 900})
    result = await arrange.arrange_windows(Files(), "Downloads; Pictures", "Pictures বাঁ দিকে")  # a place that says itself whose it is
    left = {w.title: w.x for w in d.rows}
    assert result.ok and left[P] < left[D]
    result = await arrange.arrange_windows(Files(), "Downloads; Pictures; studio", layout="side by side")
    at = {w.title: (round(w.x), round(w.w)) for w in d.rows}
    assert result.ok and at["Studio — studio"] == (700, 900) and at[D] == (0, 350) and at[P] == (350, 350)


@ran
async def test_four_by_number_in_two_rows_and_back_again(monkeypatch):
    d = _desk(monkeypatch, D, P, O, M)
    before = {w.title: (w.x, w.y, w.w, w.h) for w in d.rows}
    result = await arrange.arrange_windows(Files(), layout="columns", how_many="৪")
    assert "two rows" in result.text and all((w.w, w.h) == (800, 450) for w in d.rows)
    await arrange.arrange_windows(Files(), layout="before")
    assert {w.title: (w.x, w.y, w.w, w.h) for w in d.rows} == before
    with pytest.raises(ToolError, match="Only 4 windows"):
        await arrange.arrange_windows(Files(), how_many="6")


@ran
async def test_they_change_places(monkeypatch):
    d = _desk(monkeypatch, D, P)
    await arrange.arrange_windows(Files(), "Downloads; Pictures")
    await arrange.arrange_windows(Files(), "", layout="swap")
    assert {w.title: w.x for w in d.rows} == {D: 800, P: 0}


@ran
async def test_where_says_what_is_covered(monkeypatch):
    d = _desk(monkeypatch, D, P)
    for w in d.rows:
        w.x, w.y, w.w, w.h = 0, 0, 800, 900
    d.rows[-1].front = True
    result = await arrange.where_windows(Files(), "Downloads; Music")
    said = arrange.say_where(result, False)
    assert "Pictures lies over it" in said and "Music is not open" in said


@ran
async def test_one_window_to_a_side_is_measured_too(monkeypatch):
    d = _desk(monkeypatch, D, P)
    result = await desk.window_control(Files(), "right", "Pictures window")
    assert result.title == "Arranged" and next(w for w in d.rows if w.title == P).x == 800 and next(w for w in d.rows if w.title == D).x == 30
    with pytest.raises(ToolError, match="No window shows the folder Music"):
        await desk.window_control(Files(), "left", "Music")


def test_no_tiling_keys_any_more_unless_he_names_the_keys():
    assert mousekeys._TILES.fullmatch("super+left") and not mousekeys._TILES.fullmatch("super+d")
    assert mousekeys._KEYS_SAID.search("press super left") and not mousekeys._KEYS_SAID.search("arrange them side by side")


# ── Inside Jinn ───────────────────────────────────────────────────────────


def _inside(*folders, dock=()):
    key = lambda i: "folder" if not i else f"folder{i + 1}"  # noqa: E731
    onscreen.told({"small": False, "open": [{"kind": "folder", "key": key(i), "name": f, "place": f} for i, f in enumerate(folders)], "kept": [{"kind": "folder", "key": "folder", "id": f"f{i}", "name": f, "place": f} for i, f in enumerate(dock)], "windows": []})


@ran
async def test_inside_every_folder_has_its_own_window(tmp_path, monkeypatch):
    for n in ("Downloads", "Pictures", "Documents"):
        (tmp_path / n).mkdir()
    _inside("Downloads", dock=("Pictures",))
    result = await arrange.arrange_windows(Files(tmp_path), "Pictures; Downloads; Documents")
    layout = result.show["layout"]
    assert layout["items"] == [{"key": "folder", "name": "Pictures", "id": "f0"}, {"key": "folder", "name": "Downloads"}, {"folder": "Documents", "name": "Documents"}]
    assert len(layout["boxes"]) == 3 and layout["rest"] == "down"
    assert not arrange.stand(layout)
    onscreen.told({"small": False, "open": [{"kind": "folder", "key": k, "name": n, "place": n} for k, n in (("folder", "Downloads"), ("folder2", "Pictures"), ("folder3", "Documents"))], "windows": [{"kind": "folder", "key": k, "x": x, "y": y, "w": 50, "h": h} for k, x, y, h in (("folder2", 0, 0, 100), ("folder", 50, 0, 50), ("folder3", 50, 50, 50))]})
    assert arrange.stand(layout)


def test_a_folder_that_is_not_there_is_not_mistaken_for_another():
    _inside("Pictures")
    assert panes._named("close the downloads")[0] == ""
    _inside("Pictures", "Downloads")
    assert panes._named("ডাউনলোডস বন্ধ করো")[0] == "folder2" and panes._named("close the folder")[0] == "folder"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_page_knows_several_folders_and_files():
    script = f"""global.window = {{ jinn: {{}} }}; global.addEventListener = () => {{}}; global.document = {{ querySelector: () => null }};
    require({json.dumps(str(UI / 'panes.js'))}); const g = window.jinn.paneMath; const room = {{ x: 0, y: 0, w: 1420, h: 716 }};
    console.log(JSON.stringify([2, 3, 4, 5, 6].map((n) => g.grid(room, Array.from({{ length: n }}, (_, i) => 1 + i / 5)).length)));"""
    assert json.loads(subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout) == [2, 3, 4, 5, 6]
    app = (UI / "app.js").read_text("utf-8")
    assert "MANY = 4" in app and "openFolder" in app and "event.show?.layout" in app


# ── Learned from what went wrong ──────────────────────────────────────────


@pytest.mark.parametrize("said", ["তুমি পাশাপাশি সাজাতে গিয়ে শুধু ডকুমেন্ট ফোল্ডারটাকেই ডান পাশ আর বাম পাশ করে ফেলেছো।", "তোমাকে কি সরাতে বলছি?", "এটা কেন করেছো?", "দুইটা কি পাশাপাশি নাই?", "এভাবে না, বামে রাখো", "hoy nai", "bar bar bolte hocche kno"])
def test_he_need_not_say_the_word_wrong(said):
    assert learning.protests(said)


@pytest.mark.parametrize("said", ["কালকে কী করতে বলেছি মনে আছে?", "আমি কী বলেছি?", "কেন আকাশ নীল?", "ওয়াও করে ফেলেছো!", "তোমাকে একটা কাজ করতে বলছি, ফাইলটা খোলো", "শুধু ডাউনলোডস বামে রাখো"])
def test_an_ordinary_sentence_is_no_complaint(said):
    assert not learning.protests(said)


def _done(book, n, tool, at, **given):
    result = type("R", (), {"ok": True, "doubt": False, "title": "", "text": "", "read_locally": False, "private": False})()
    call = type("C", (), {"name": tool, "arguments": given})()
    row = book.add(f"t{n}", "Arrange the Downloads and Documents windows side by side on the screen.", "Done.", [("", [call], [(call, result)])], "m", 3)
    return row


def test_what_he_asks_for_three_times_was_not_done(tmp_path, monkeypatch):
    book, now = deeds.Deeds(tmp_path), [1000.0]
    monkeypatch.setattr(deeds.time, "time", lambda: 1_800_000_000 + now[0])
    for n in range(3):
        _done(book, n, "use_shortcut", now[0], what="window left")
        now[0] += 40
    rows = {r["id"]: r for r in book.rows()}
    assert [rows[f"t{n}"]["good"] for n in range(3)] == [False, False, True] and rows["t0"]["class"] == "he asked again"
    book.objected("শুধু একটাই সরেছে, এভাবে না")
    assert "use_shortcut" in book.spoiled("Arrange the Documents and Downloads windows side by side on the screen", "use_shortcut")
    assert book.spoiled("Arrange the Downloads and Documents windows side by side", "arrange_windows") == ""
    now[0] += 700
    _done(book, 9, "arrange_windows", now[0], windows="Downloads; Documents")
    assert "arrange_windows" in book.spoiled("Arrange the Downloads and Documents windows side by side on the screen", "use_shortcut")


@ran
async def test_no_recording_at_can_you_hear_me():
    from jinn import tools

    files = Files()
    files.asked = "can you hear me?"
    with pytest.raises(ToolError, match="microphone"):
        await tools.run_command(files, "arecord -D plughw:1,0 -d 3 /tmp/test.wav && aplay /tmp/test.wav")
    assert brain._HEARS.fullmatch(brain._nfc("এই আমার কথা কি শুনতে পাচ্ছো?")) and not brain._HEARS.fullmatch("can you hear the difference")


def test_live_does_not_deny_what_was_done(monkeypatch):
    monkeypatch.setattr(live, "did_lately", lambda *_: "18:27 run_command: $ arecord -l")
    wrong = live.amiss("এটা কেন করেছো?", "আমি টার্মিনালে কোনো কোড চালাইনি।")
    assert "arecord" in wrong and "not true" in wrong
    assert "arecord" in live.answer(None)[0]
    monkeypatch.setattr(live, "did_lately", lambda *_: "")
    assert live.amiss("এটা কেন করেছো?", "আমি টার্মিনালে কোনো কোড চালাইনি।") == ""


def test_live_does_the_same_wish_once():
    last, call = {}, lambda i, w: {"toolCall": {"functionCalls": [{"id": i, "args": {"wish": w}}]}}
    assert live.twins(call("a", "Open the Documents folder"), 5, last) == []
    second = call("b", "Open the Documents folder.")
    assert live.twins(second, 5, last) == ["b"] and "toolCall" not in second
    assert live.twins(call("c", "Open the Documents folder"), 9, last) == []  # he has said it again


def test_live_keeps_what_got_no_answer_and_knows_what_he_taught(monkeypatch):
    kept = []
    heard = live.Heard(lambda he, you: kept.append((he, you)))
    heard.hear({"serverContent": {"inputTranscription": {"text": "আমার পরীক্ষা জানুয়ারির দশ তারিখে"}}})
    heard.hear({"serverContent": {"turnComplete": True}})
    assert kept and kept[0][1] == "(no answer)"
    from jinn import memory

    monkeypatch.setattr(memory.MEMORY, "known", lambda online, limit, about="": ["He likes his windows side by side"])
    monkeypatch.setattr(live, "SETTINGS", {"share": True, "live_voice": "Puck"})
    assert "side by side" in live.setup("m")["setup"]["systemInstruction"]["parts"][0]["text"]


def test_old_successes_are_judged_again(tmp_path, monkeypatch):
    book, now = deeds.Deeds(tmp_path), 1_800_000_000
    monkeypatch.setattr(deeds.time, "time", lambda: now + 900)
    for n, (asked, tool, given, at) in enumerate([("Arrange the Downloads and Documents windows side by side", "use_shortcut", {"what": "window left"}, 0), ("Open the terminal window", "open_app", {"name": "konsole"}, 100), ("Close the music folder window", "window_control", {"action": "close"}, 700)]):
        book._write({"id": str(n), "time": now + at, "asked": asked, "answer": "Done.", "steps": [{"tool": tool, "with": given, "ok": True}], "good": True, "class": "", "seconds": 1, "model": ""})
    assert book.look_again([{"kind": "said", "he": "তোমাকে কি এটা বন্ধ করতে বলছি?", "time": now + 730}]) == 2
    assert {r["id"]: r["good"] for r in book.rows()} == {"0": False, "1": True, "2": False}
    assert book.look_again([]) == 0


@pytest.mark.parametrize(("said", "language"), [("window gula sajiye rakho", "bn"), ("downloads bame ar pictures dane rakho", "bn"), ("Arrange the windows side by side", "en"), ("open the ta file", "en")])
def test_bangla_in_latin_letters_is_answered_in_bangla(said, language):
    assert brain.reply_language(said) == language
