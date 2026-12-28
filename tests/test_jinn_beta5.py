"""Beta 5: numbers in words, coughs, hands, the eyes, and what the record says."""

import asyncio
import json
import math

import numpy as np
import pytest

from jinn.speech import ears
from jinn import commands, eyes, hands, looks, page, review, say, tools
from jinn.hands import Gestures, pose


# ── English numbers ───────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "written, spoken",
    [
        ("It is 4:18 PM.", "It is four eighteen P M."),
        ("It is 9:05 AM, 27 December 2026.", "It is nine oh five A M, the twenty-seventh of December, twenty twenty-six."),
        ("265.7 GB free", "two hundred sixty-five point seven gigabytes free"),
        ("It costs $12.50 now.", "It costs twelve dollars and fifty cents now."),
        ("1,234 files", "one thousand two hundred thirty-four files"),
        ("Call 01712345678", "Call zero one seven one two three four five six seven eight"),
        ("the 3rd of 21", "the third of twenty-one"),
        ("10-15 days", "ten to fifteen days"),
        ("since 2009", "since two thousand nine"),
        ("Python 3.14.10", "Python three point fourteen point ten"),
        ("20% of 50 is 10.", "twenty percent of fifty is ten."),
    ],
)
def test_english_numbers_are_words(written, spoken):
    assert say.aloud(written, "en") == spoken


def test_no_figure_is_left_for_the_voice_to_guess():
    for text in ("x = -3.5 and y = 2/3", "16GB, 5x, 3D, MP3", "0.5", "1.", "v2.0.1", "100,000,000", "24/7"):
        assert not any(c.isdigit() for c in say.aloud(text, "en")), text


# ── Coughs ────────────────────────────────────────────────────────────────
def test_a_cough_is_silenced_and_doubt_is_told(monkeypatch):
    sound = np.ones(16000 * 4, np.float32) * 0.1
    parts = [{"start": 16000, "end": 20000}, {"start": 40000, "end": 44000}]
    monkeypatch.setattr(ears, "kind_of_sound", lambda a: (0.01, 0.9))
    clean, left = ears.without_coughs(sound, parts)
    assert left == "nothing" and clean[17000] == 0 and clean[30000] != 0 and sound[17000] != 0
    monkeypatch.setattr(ears, "kind_of_sound", lambda a: (0.02, 0.05))
    assert ears.without_coughs(sound, parts)[1] == "doubt"
    monkeypatch.setattr(ears, "kind_of_sound", lambda a: (0.9, 0.5))
    assert ears.without_coughs(sound, parts) == (sound, "talk") or ears.without_coughs(sound, parts)[1] == "talk"


def test_a_long_sentence_is_never_taken_for_a_cough(monkeypatch):
    monkeypatch.setattr(ears, "kind_of_sound", lambda a: pytest.fail("not asked"))
    assert ears.without_coughs(np.zeros(16000 * 5, np.float32), [{"start": 0, "end": 16000 * 3}])[1] == "talk"


# ── Hands ─────────────────────────────────────────────────────────────────
def hand(shape: str, x: float = 0.5, y: float = 0.6) -> list:
    """A drawn hand, 0.75 as tall as wide: which fingers stand, and where the thumb is."""
    up = {"open": "1111", "point": "1000", "two": "1100", "three": "1110", "fist": "0000", "pinch": "1111", "pinch2": "1111"}[shape]
    p = [(0.0, 0.0)] * 21
    p[1], p[2], p[3], p[4] = (-0.04, -0.03), (-0.07, -0.07), (-0.10, -0.11), (-0.13, -0.14)
    for finger, stands in enumerate(up):
        base, across = 5 + finger * 4, -0.05 + finger * 0.033
        p[base] = (across, -0.18)
        reach = (-0.26, -0.31, -0.36) if stands == "1" else (-0.22, -0.17, -0.13)
        for joint, height in enumerate(reach, 1):
            p[base + joint] = (across * 1.1, height)
    if shape == "fist":
        p[4] = (-0.02, -0.15)
    if shape.startswith("pinch"):
        tip = 8 if shape == "pinch" else 12
        p[tip - 1], p[tip], p[4] = (-0.10, -0.28), (-0.12, -0.24), (-0.125, -0.235)
    return [(x + a, y + b / 0.75) for a, b in p]


def show(g: Gestures, clock: list, shape: str, seconds: float, x=0.5, y=0.6, to=None, other=None) -> list:
    acts = []
    count = max(1, round(seconds * 25))
    for i in range(count):
        clock[0] += 0.04
        at = (x, y) if to is None else (x + (to[0] - x) * i / count, y + (to[1] - y) * i / count)
        acts += g.see([] if shape == "none" else [hand(shape, *at)] + ([other(i / count)] if other else []), clock[0])
    return acts


@pytest.mark.parametrize("shape", ["open", "point", "two", "three", "fist", "pinch", "pinch2"])
def test_poses(shape):
    assert pose(hand(shape), 0.75) == shape


def awake():
    g, clock = Gestures(), [100.0]
    show(g, clock, "open", 0.9)
    assert g.awake
    return g, clock


def test_nothing_happens_before_an_open_hand():
    g, clock = Gestures(), [0.0]
    assert show(g, clock, "point", 2, to=(0.7, 0.5)) == [] and show(g, clock, "pinch", 1) == [] and not g.awake


def test_an_open_hand_rests_and_a_finger_moves():
    g, clock = awake()
    assert show(g, clock, "open", 1, to=(0.7, 0.7)) == []
    moves = show(g, clock, "point", 1, 0.4, to=(0.6, 0.6))
    assert {a.kind for a in moves} == {"move"} and moves[-1].x > moves[0].x and all(0 <= a.x <= 1 and 0 <= a.y <= 1 for a in moves)


def test_a_short_pinch_clicks_where_the_pointer_was():
    g, clock = awake()
    last = show(g, clock, "point", 1)[-1]
    acts = show(g, clock, "pinch", 0.2) + show(g, clock, "point", 0.3)
    clicks = [a for a in acts if a.kind != "move"]
    assert [a.kind for a in clicks] == ["click"] and math.hypot(clicks[0].x - last.x, clicks[0].y - last.y) < 0.02


def test_holding_drags_and_a_lost_hand_lets_go():
    g, clock = awake()
    show(g, clock, "point", 0.5)
    kinds = [a.kind for a in show(g, clock, "pinch", 1, to=(0.65, 0.6))]
    assert kinds.count("down") == 1 and "up" not in kinds
    assert [a.kind for a in show(g, clock, "none", 0.2)] == ["up"]


def test_middle_finger_is_the_right_button():
    g, clock = awake()
    show(g, clock, "point", 0.5)
    assert [a.kind for a in show(g, clock, "pinch2", 0.2) + show(g, clock, "point", 0.3) if a.kind != "move"] == ["right"]


def test_two_fingers_scroll_three_enlarge():
    g, clock = awake()
    up = show(g, clock, "two", 1, 0.5, 0.7, to=(0.5, 0.5))
    assert up and {a.kind for a in up} == {"scroll"} and sum(a.by for a in up) > 3
    show(g, clock, "open", 0.5)
    down = show(g, clock, "three", 1, 0.5, 0.5, to=(0.5, 0.75))
    assert down and {a.kind for a in down} == {"zoom"} and sum(a.by for a in down) < -1


def test_two_pinched_hands_apart_make_it_larger_and_never_click():
    g, clock = awake()
    acts = show(g, clock, "pinch", 1, 0.4, 0.6, to=(0.25, 0.6), other=lambda t: hand("pinch", 0.6 + 0.2 * t, 0.6))
    acts += show(g, clock, "open", 0.5)
    assert {a.kind for a in acts} == {"zoom"} and sum(a.by for a in acts) > 4


def test_a_fist_or_no_hand_puts_it_to_sleep():
    g, clock = awake()
    show(g, clock, "fist", 1.4)
    assert not g.awake
    g, clock = awake()
    show(g, clock, "none", 3.4)
    assert not g.awake


def test_a_gesture_never_says_yes(monkeypatch):
    h = hands.Hands()
    posted = []
    monkeypatch.setattr("jinn.reach.hands", lambda: type("M", (), {"size": (1920, 1080), "post": staticmethod(posted.append)}))
    assert not h.clicked()
    h._do(hands.Act("click", 0.5, 0.5))
    assert h.clicked() and [e.kind for e in posted] == ["mouse_move", "mouse_down", "mouse_up"]
    posted.clear()
    h._do(hands.Act("zoom", by=-2))
    assert [e.kind for e in posted] == ["key_down", "scroll", "scroll", "key_up"] and posted[1].dy == -1


# ── Commands ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize(
    "said, tool, value",
    [
        ("Click on Save", "click_on_screen", "save"), ("click the Subscribe button", "click_on_screen", "subscribe"), ("Skip the ad", "click_on_screen", "Skip"), ("skip ads", "click_on_screen", "Skip"),
        ("Turn on hand control", "hand_control", "on"), ("hand gestures off", "hand_control", "off"), ("turn off the camera", "hand_control", "off"), ("হ্যান্ড জেসচার চালু করো", "hand_control", "on"), ("ক্যামেরা বন্ধ করো", "hand_control", "off"),
    ],
)  # fmt: skip
def test_new_commands(said, tool, value):
    quick = commands.match(said)
    assert quick and quick.tool == tool and value in quick.values.values()


@pytest.mark.parametrize("said", ["click on it", "click the first video", "press enter", "click on save and then close it", "how do I turn on hand control?", "I hurt my hand"])
def test_not_commands(said):
    assert commands.match(said) is None


# ── The eyes ──────────────────────────────────────────────────────────────
@pytest.mark.parametrize("said", ["What is this?", "what does this error mean", "What's on my screen?", "explain this", "এটা কী?", "স্ক্রিনে কী আছে"])
def test_he_points_at_his_screen(said):
    assert eyes.about_this(said)


@pytest.mark.parametrize("said", ["What is this world coming to, in your opinion?", "What is the capital of France?", "Make this page blue", "এটা বানাও"])
def test_he_does_not(said):
    assert not eyes.about_this(said)


def test_the_eyes_do_not_read_private_windows(monkeypatch):
    read = []

    class Window:
        id, title, app, program, front = "1", "Inbox - Private Browsing", "firefox", "Firefox", True

    async def windows():
        return [Window]

    async def reading(only_front=False):
        read.append(1)
        return [("Hello", 1.0, 1.0)]

    monkeypatch.setattr(eyes, "EVERY", 0)
    monkeypatch.setattr(eyes.DESKTOP, "windows", windows)
    monkeypatch.setattr(eyes.reach, "read_screen", reading)

    async def look(title):
        Window.title = title
        e = eyes.Eyes()
        e.start()
        await asyncio.sleep(0.05)
        seen = dict(e.seen)
        e.stop()
        assert not e.seen
        return seen

    assert asyncio.run(look("Inbox - Private Browsing")) == {} and not read
    assert asyncio.run(look("notes.txt"))["words"] and len(read) == 1  # and the same window is not read again at once


# ── The record ────────────────────────────────────────────────────────────
def test_train_yourself_is_a_look_at_its_own_work():
    assert review.asked("Train yourself") and review.asked("improve yourself") and not review.asked("train to Dhaka")


# ── Web pages: another subject, another design ────────────────────────────
@pytest.mark.parametrize(
    "said, look",
    [
        ("landing page for my software Relay", "product"), ("a landing page for a coffee app", "product"), ("make it like Linear, for my tea shop", "product"), ("website for my tea stall", "table"), ("আমার বুটিকের ওয়েবসাইট", "shop"),
        ("portfolio for an app developer", "folio"), ("children clinic site", "care"), ("আমার কোচিং সেন্টারের ওয়েবসাইট", "care"), ("rock festival website", "poster"), ("a blog of long stories", "editorial"), ("a page for my wedding", "scene"),
    ],
)  # fmt: skip
def test_the_subject_decides_the_design(said, look):
    assert looks.choose(said, "") == look


def test_every_look_is_whole_and_unlike_the_others():
    from test_jinn_making import PLAN

    seen = set()
    for look in looks.FONTS:
        plan = page.tidy(json.loads(json.dumps(PLAN)), "a page") | {"look": look}
        whole = tools.with_kit(page.build(plan))
        assert "jinn-look:" not in whole and whole.count("<h1") == 1 and whole.count("<style data-kit>") == 1 and "&lt;b&gt;" in whole and "<b>& sugar" not in whole
        assert f"<!--jinn-look:{look}-->" in tools.without_kit(whole) and tools.with_kit(tools.without_kit(whole)) == whole
        assert page.plan_in(whole)["look"] == look
        body = whole[whole.index("<body>") :]
        seen.add(tuple(__import__("re").findall(r'<section[^>]*class="(\w+)', body)[:1]))
    assert len(seen) == len(looks.FONTS)


def test_a_new_colour_keeps_the_design_and_a_named_style_changes_it():
    start = {"look": "table", "colour": "green", "mode": "light", "scene": "steam"}
    assert page._quick(start, "make it blue")["look"] == "table"
    assert page._quick(start, "make it like a magazine")["look"] == "editorial"


def test_a_word_inside_another_word_draws_nothing():
    assert page._means("during the whole day", "x")[0] != "ring" and page._means("gold ring", "x")[0] == "ring"


def test_what_he_refused_is_not_written_down_as_done(tmp_path):
    from jinn.brain import Brain, Call, Session
    from jinn.learning import Learning
    from jinn.tools import Result

    async def emit(event):
        pass

    b = Brain(Learning(tmp_path / "l"))
    work = [("", [], [(Call("power", {}), Result("no", title="Not allowed", ok=False)), (Call("open_app", {}), Result("yes")), (Call("edit_file", {}), Result("no", ok=False))])]
    asyncio.run(b._finish(Session(), "restart", "All right, I left it.", "local", "instant", ["power"], work, True, emit, 0.0, {}))
    row = json.loads((tmp_path / "l" / "turns.jsonl").read_text().splitlines()[-1])
    assert row["tools"] == ["power (he said no, so it was not done)", "open_app", "edit_file (failed)"]


def test_the_window_draws_its_own_background():
    """KDE's styles paint behind a clear window, which left a dark box under the small bar."""
    from pathlib import Path

    source = (Path(page.__file__).with_name("desktop.py")).read_text("utf-8")
    assert source.index('setStyle("Fusion")') < source.index("QApplication(sys.argv[:1])") and "WA_NoSystemBackground" in source


def test_edit_videos_names_no_folder(tmp_path):
    files = tools.Files()
    assert "Documents/Jinn" in page._place(files, "Make a portfolio website, I edit videos", "zz").as_posix()
    assert "/Videos/" in page._place(files, "make a site in my Videos folder", "zz").as_posix()


def test_the_pointer_stays_with_its_hand_and_either_hand_may_lead():
    from jinn.hands import Gestures

    g, now = Gestures(), 100.0
    right = lambda x, shape="point": hand(shape, x, 0.6)  # noqa: E731

    def show(hands, sides, frames):
        nonlocal now
        acts = []
        for _ in range(frames):
            now += 0.04
            acts += g.see(hands, now, 0.75, sides)
        return acts

    show([right(0.65, "open")], ["Right"], 20)
    assert g.awake and g.side == "Right"
    show([right(0.65)], ["Right"], 12)
    # The finder names them in the other order and even swaps the names: the same hand leads.
    moves = show([hand("open", 0.25), right(0.65)], ["Left", "Right"], 15) + show([right(0.65), hand("open", 0.25)], ["Left", "Right"], 15)
    xs = [a.x for a in moves if a.kind == "move"]
    assert xs and max(xs) - min(xs) < 0.05
    # It loses the leading hand for a moment: the pointer stands still and does not spring to the other one.
    assert show([hand("open", 0.25)], ["Left"], 8) == []
    back = [a.x for a in show([right(0.65), hand("open", 0.25)], ["Right", "Left"], 6) if a.kind == "move"]
    assert back and abs(back[-1] - xs[-1]) < 0.05
    # He rests the right one and points with the left: that one leads now.
    show([right(0.65, "open"), hand("point", 0.25)], ["Right", "Left"], 25)
    assert g.side == "Left"
    assert [a for a in show([right(0.65, "open"), hand("point", 0.25)], ["Right", "Left"], 5) if a.kind == "move"]
    # One hand found twice is one hand.
    show([hand("point", 0.25), hand("point", 0.255)], ["Left", "Right"], 5)
    assert g.other == ""


def test_the_training_moves_the_measure_to_his_hand(tmp_path, monkeypatch):
    from jinn import hands as h

    monkeypatch.setattr(h, "FILE", tmp_path / "hands.json")
    monkeypatch.setattr(h, "MINE", dict(h.USUAL))
    # His tips stay a little apart when he pinches: at first that is only pointing.
    p = hand("pinch", 0.5, 0.6)
    palm = max(h._far(p[0], p[9], 0.75), 1.25 * h._far(p[5], p[17], 0.75))
    p[4] = (p[8][0] - 0.31 * palm, p[8][1])
    assert h.pose(p, 0.75) != "pinch"
    h.learn({"pinch": 0.36, "throw": 9, "straight": "x", "other": 1})
    assert h.pose(p, 0.75) == "pinch" and h.MINE == {"pinch": 0.36, "straight": 1.13, "throw": 0.28}
    monkeypatch.setattr(h, "MINE", dict(h.USUAL))
    h.remember()
    assert h.MINE["pinch"] == 0.36  # it is still there after a new start
    assert h.learn(None) == h.USUAL
    # A softer throw counts once it is learned.
    def throw(far):
        g, now, acts = h.Gestures(), 50.0, []
        for i in range(30):
            now += 0.033
            acts += g.see([hand("open", 0.3, 0.6)], now)
        for i in range(9):
            now += 0.033
            acts += g.see([hand("open", 0.3 + far * min(1, i / 7), 0.6)], now)
        return [a.kind for a in acts]
    assert "swipe" not in throw(0.2)
    h.learn({"throw": 0.16})
    assert "swipe" in throw(0.2)


def test_throwing_again_and_again_turns_only_one_way():
    g, clock = awake()
    acts = []
    for _ in range(3):  # throw, and bring the hand back to its place, as anyone does
        acts += show(g, clock, "open", 0.24, 0.68, 0.6, to=(0.3, 0.6))
        acts += show(g, clock, "open", 0.2, 0.3, 0.6)
        acts += show(g, clock, "open", 0.3, 0.3, 0.6, to=(0.68, 0.6))
        acts += show(g, clock, "open", 0.2, 0.68, 0.6)
    assert [(a.kind, a.by) for a in acts if a.kind in ("swipe", "flick")] == [("swipe", -1)] * 3
