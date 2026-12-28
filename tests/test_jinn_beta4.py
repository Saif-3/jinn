"""What Beta 4 added: instant commands, ears that prefer English, and an honest look back."""

from __future__ import annotations

import asyncio
import json
import time

import numpy as np
import pytest

pytest.importorskip("aiohttp")

from jinn.speech import ears
from jinn import brain, commands, desk, page, play, review, tools
from jinn.learning import Learning, praises, protests
from jinn.tools import TOOLS, Files, Result, ToolError


@pytest.fixture(autouse=True)
def alone(monkeypatch, tmp_path):
    monkeypatch.setattr(tools.SETTINGS, "file", tmp_path / "settings.json")
    monkeypatch.setenv("JINN_BLIND", "1")


@pytest.mark.parametrize(
    "said,tool,value",
    [("Swipe up Swipe up", "browser_go", "next_short"), ("Okay, next shot.", "browser_go", "next_short"), ("দেন swipe up", "browser_go", "next_short"), ("পরের শর্ট দাও", "browser_go", "next_short"),
     ("Can you play the previous shot?", "browser_go", "previous_short"), ("So refresh the page.", "browser_go", "refresh"), ("পেজটা রিফ্রেশ করো", "browser_go", "refresh"), ("scroll down", "scroll_page", "down"),
     ("নিচে স্ক্রল করো", "scroll_page", "down"), ("make it full screen", "browser_go", "full_screen"), ("restart my PC", "power", "restart"), ("ল্যাপটপটা রিস্টার্ট দাও", "power", "restart"),
     ("গানটা থামাও", "media_control", "pause"), ("Next song", "media_control", "next"), ("ভলিউম কমাও", "set_volume", "down"), ("open downloads", "open_folder", "Downloads"), ("Where is the Split View button?", "point_at", "split view"), ("Paste বাটনটা কোথায়?", "point_at", "paste")],
)  # fmt: skip
def test_whole_commands_run_at_once(said, tool, value):
    found = commands.match(said)
    assert found and found.tool == tool and value in found.values.values()
    assert found.tool in TOOLS and TOOLS[found.tool].arguments(found.values)


@pytest.mark.parametrize("said", ["don't restart my pc", "restart my pc after the download", "how do I scroll down in vim?", "Then do it.", "play HOOR", "Close all", "I want to know what swipe up means", "রিস্টার্ট দিও না", ""])
def test_anything_more_goes_to_a_model(said):
    assert commands.match(said) is None


def test_on_shorts_moving_on_means_the_next_one():
    assert commands.match("scroll down").tool == "scroll_page"
    assert commands.match("scroll down", on_shorts=True).values == {"action": "next_short"}
    assert commands.match("Next", on_shorts=True).values == {"action": "next_short"}
    assert commands.match("slave up", on_shorts=True).values == {"action": "next_short"}  # how it was really heard


@pytest.mark.parametrize("said,word", [("H O O R", "hoor"), ("aitch double o are", "hoor"), ("এইচ ও ও আর", "hoor"), ("A.B.C.D.", "abcd"), ("hello there", ""), ("HOOR", "")])
def test_spelled_words(said, word):
    assert commands.spelled(said) == word


def test_every_quick_command_exists_and_restart_asks_first():
    assert desk._power_question(Files(), "reboot")[0] == "Restart the laptop?"
    assert desk._power_question(Files(), "lock") is None
    with pytest.raises(ToolError):
        desk._power("format")


def test_a_website_without_a_subject_is_asked_about():
    assert page.without_subject("Okay I am giving you a task right now Make a website name But it should be like advanced website It should have animations and smooth gestures I want")
    assert page.without_subject("একটা সুন্দর ওয়েবসাইট বানাও")
    assert not page.without_subject("I want to make a blog website")
    assert not page.without_subject("আমার কফি শপের জন্য ওয়েবসাইট বানাও")


# ── Names that were heard a little wrong ──────────────────────────────────


@pytest.mark.parametrize("heard,real", [("abcd", "A B C D"), ("Downloads/emails", "Email"), ("Downloads/nambers", "Numbers"), ("prosthetics", "Prosthetics")])
def test_the_folder_that_sounds_like_it(tmp_path, heard, real):
    for name in ("A B C D", "Prosthetics", "Downloads/Email", "Downloads/Numbers", "Downloads/Pictures old"):
        (tmp_path / name).mkdir(parents=True)
    assert Files(tmp_path).path(heard).name == real


def test_two_that_sound_alike_are_not_guessed(tmp_path):
    for name in ("invoice 1", "invoice 2", ".hidden", "passwords"):
        (tmp_path / name).mkdir()
    with pytest.raises(tools.NotThere) as why:
        Files(tmp_path).path("invoice")
    assert "invoice 1" in str(why.value) and "passwords" not in str(why.value)
    with pytest.raises(ToolError):
        Files(tmp_path).path("password")


# ── English first ─────────────────────────────────────────────────────────


def _ears(monkeypatch, mixed: str, alone: str):
    monkeypatch.setattr(ears, "hear", lambda audio, language="auto": (mixed, "en", 0.0))
    monkeypatch.setattr(ears, "_ask", lambda folder, audio: alone)


SOUND = np.zeros(16000, np.float32)


def test_a_stray_bengali_word_in_english_talk_is_heard_again(monkeypatch):
    _ears(monkeypatch, "Then swipe up", "Then swipe up.")
    assert ears.english_first("দেন swipe up", SOUND, "en") == "Then swipe up."
    _ears(monkeypatch, "So show me the download folder", "Uh so uh")
    assert ears.english_first("I do not want to change anything on the page তো today", SOUND, "en") == "I do not want to change anything on the page today"
    assert ears.english_first("তো show me the download folder", SOUND, "en") == "So show me the download folder"


@pytest.mark.parametrize("text", ["আচ্ছা কোনো file খুলতে হবে না তুমি আমাকে বলো", "ঠিক আছে", "এটা কী জিনিস", "What is the time?"])
def test_real_bengali_and_english_stay(monkeypatch, text):
    _ears(monkeypatch, "wrong", "wrong")
    assert ears.english_first(text, SOUND, "en") == text


def test_bengali_talk_keeps_its_short_words(monkeypatch):
    _ears(monkeypatch, "wrong", "wrong")
    assert ears.english_first("ABCD-তে ঢোকো", SOUND, "bn") == "ABCD-তে ঢোকো"


def test_noise_is_no_yes(monkeypatch):
    monkeypatch.setattr(ears, "_sherpa", lambda folder: object())
    monkeypatch.setattr(ears, "_ask", lambda folder, audio: "Mm-hmm.")
    assert ears.phantom("হ্যাঁ", SOUND, 0.4) and ears.phantom("আমি", SOUND, 0.2)
    monkeypatch.setattr(ears, "_ask", lambda folder, audio: "Yes.")
    assert not ears.phantom("হ্যাঁ", SOUND, 0.5)
    assert not ears.phantom("scroll down", SOUND, 0.2)


# ── Looking at its own work ───────────────────────────────────────────────


def test_complaints_and_praise_are_told_apart():
    for said in ("No, the paste didn't refresh. I still can't hear the song.", "Why same shot playing?", "I don't want to see description, I want you to scroll down", "এটা কাজ করে না", "But nothing's happened, why?"):
        assert protests(said), said
    for said in ("Good, you did it right.", "Great I like it", "দারুণ হয়েছে"):
        assert praises(said) and not protests(said), said
    for said in ("What is open code?", "scroll down", "Open Terminal", "make a website for my shop"):
        assert not protests(said) and not praises(said), said


def test_a_complaint_is_kept_for_the_quiet_hour(tmp_path):
    learning = Learning(tmp_path)
    learning.record("a", "next short", "Scrolled down.", "nvidia", ["scroll_page"])
    learning.record("b", "I don't want to see the description", "Sorry.", "nvidia", [])
    kept = [json.loads(line) for line in (tmp_path / "mistakes.jsonl").read_text().splitlines()]
    assert len(kept) == 1 and kept[0]["id"] == "a" and "description" in kept[0]["complaint"]


def test_it_speaks_about_its_mistakes_from_the_record(tmp_path):
    learning = Learning(tmp_path)
    learning.record("a", "make a website for my shop", "It is made.", "nvidia", ["make_page"])
    learning.record("b", "Good, you did it right", "Thank you.", "nvidia", [])
    text = review.today(learning)
    assert "make_page" in text and "1 that he praised" in text
    for asks in ("What you did wrong, what you did right. Find out and improve yourself", "নিজেকে উন্নত করো", "what did you learn today?"):
        assert review.asked(asks), asks
    assert not review.asked("what is wrong with my code?")
    assert review.is_rule("From now on whenever I want the next short you should press down")


def test_a_lesson_can_be_taken_back(tmp_path):
    learning = Learning(tmp_path)
    learning.teach("next shot", "He means the next short.", turn="x")
    learning.drop("x")
    assert not learning.lessons and not Learning(tmp_path).lessons


# ── Asking first, and songs ───────────────────────────────────────────────


def test_every_step_asks_only_when_he_wants_that(tmp_path):
    asks = lambda: asyncio.run(tools.question_for(TOOLS["open_app"], Files(tmp_path), {"name": "kate"}))  # noqa: E731
    assert asks() is None
    tools.SETTINGS.set("ask", "all")
    assert "kate" in asks()[1]
    assert asyncio.run(tools.question_for(TOOLS["current_time"], Files(tmp_path), {})) is None


def test_its_own_folder_only_after_his_word(tmp_path):
    (tmp_path / "Documents").mkdir()
    files = Files(tmp_path)
    ask = lambda where: asyncio.run(tools.question_for(TOOLS["write_file"], files, {"file": where, "content": "x"}))  # noqa: E731
    assert ask("Documents/Jinn/a.txt")
    tools.SETTINGS.set("own_folder", True)
    assert ask("Documents/Jinn/a.txt") is None and ask("Documents/b.txt")


def test_which_addresses_are_long_videos():
    assert play.video_id("https://www.youtube.com/watch?v=abc&t=3") == "abc" and play.video_id("https://youtu.be/xyz") == "xyz"
    assert not play.video_id("https://www.youtube.com/shorts/abc") and not play.video_id("https://example.com/watch?v=abc")


def test_an_instant_command_needs_no_model(monkeypatch, tmp_path):
    done = []

    async def go(files, action):
        done.append(action)
        return Result("Done")

    monkeypatch.setattr(TOOLS["browser_go"], "run", go)
    monkeypatch.setattr(brain, "nvidia_key", lambda: None)
    said = []

    async def emit(event):
        said.append(event)

    async def ask(*_):
        return False

    mind = brain.Brain(Learning(tmp_path))
    began = time.monotonic()
    asyncio.run(mind.answer("s", "Okay, next shot.", emit, ask))
    assert done == ["next_short"] and said[-1]["model"] == "instant" and time.monotonic() - began < 3
    asyncio.run(mind.answer("s", "restart my laptop", emit, ask))  # he says no
    assert "left it" in "".join(e.get("text", "") for e in said)


def _desk_with(monkeypatch, seen_before, seen_after):
    from types import SimpleNamespace

    from jinn import reach

    looks = iter((seen_before, seen_after))

    async def window():
        return SimpleNamespace(program="Konsole", app="org.kde.konsole", title="bash", id="1")

    async def nothing(*_, **__):
        return None

    async def there(text):
        return next(looks)

    monkeypatch.setattr(reach, "work_window", window)
    monkeypatch.setattr(reach, "press_in", nothing)
    monkeypatch.setattr(reach, "_words_there", there)
    return reach


def test_typing_is_only_claimed_when_it_can_be_seen(monkeypatch):
    reach = _desk_with(monkeypatch, 0, 1)
    assert "can be seen" in asyncio.run(reach.use_keyboard(Files(), text="reboot")).text
    reach = _desk_with(monkeypatch, 1, 1)
    with pytest.raises(ToolError, match="cannot be seen"):
        asyncio.run(reach.use_keyboard(Files(), text="reboot"))


def test_a_short_is_not_claimed_in_a_window_without_one(monkeypatch):
    _desk_with(monkeypatch, 0, 0)
    with pytest.raises(ToolError, match="No short"):
        asyncio.run(desk.browser_go(Files(), "next_short"))


@pytest.mark.parametrize("said,letters", [("Named HWRO", "HWRO"), ("the song H O O R", "HOOR"), ("open the PDF", ""), ("Play it", ""), ("WHAT IS THIS", "")])
def test_spelled_names_are_pointed_out(said, letters):
    assert commands.letters_in(said) == letters


def test_formulas_are_said_in_words():
    from jinn.say import aloud

    assert aloud(r"So \( x = \frac{-b \pm \sqrt{b^2-4ac}}{2a} \).", "en") == "So x equals minus b plus or minus the square root of b squared minus four ac over two a ."
    assert "twenty dollars" in aloud("It costs $20 and a file_name", "en")
