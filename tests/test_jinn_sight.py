"""What may be seen online and what may not, eyes that find things without words, and pictures that he shows."""

from __future__ import annotations

import asyncio
import base64
import io
import time
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw

from jinn import brain, gemini, guard, reach, shown, sight
from jinn.settings import SETTINGS
from jinn.tools import ToolError


@pytest.mark.parametrize("text", [
    "Your OTP is 482913", "482913 is your bKash verification code", "Password: hunter2x", "PIN: 4821", "CVV 123", "Card 4111 1111 1111 1111 valid thru",
    "Account No: 1234 5678 9012", "NID 1234567890123", "api_key=abcdef1234567890", "nvapi-abcdefghijklmnop1234", "recovery phrase: apple river stone cloud table lamp",
    "-----BEGIN OPENSSH PRIVATE KEY-----", "The locker code is 4471",
])
def test_secrets_are_covered_and_the_rest_goes(text):
    """29 Dec 2026: nothing is refused any more. Only the secret itself is taken out before it goes online."""
    said = guard.clean(f"The form is open. {text}")
    assert guard.why(text) and guard.may_go(text) and "The form is open." in said
    assert not any(n in said for n in ("482913", "hunter2x", "4821", "123", "4111", "5678", "abcdef", "apple", "4471"))


@pytest.mark.parametrize("text", ["File Edit View  Save As  Sign in  Create account", "error: expected ';' at line 118", "Order 2024-11-02, 3 items", "Password reset is possible in the settings", "Available balance BDT 12,300", "error code 12345", "আপনার ব্যালেন্স ৫০০ টাকা", "The bank of the river", "Total 1234567 rows in 0.3 s", "আজকের আবহাওয়া"])
def test_ordinary_words_may_go(text):
    assert guard.why(text) == ""


@pytest.mark.parametrize("place", ["KeePassXC", "Contents of Documents/.env", "$ cat ~/.ssh/config", "Bitwarden"])
def test_places_that_hold_only_secrets_stay_here(place):
    assert guard.why("hello", place) and not guard.may_go("hello", place)


@pytest.mark.parametrize("place", ["Brave: bKash | Login", "Firefox: (3) WhatsApp", "Gmail - Inbox", "Islami Bank iBanking", "New Incognito tab"])
def test_no_ordinary_window_is_private(place):
    """Eight times on 29 Dec 2026 Jinn would not press Compose, because “Gmail” stood in the name of the window."""
    assert guard.why("hello", place) == "" and guard.may_go("hello", place)


def test_he_can_close_the_door(monkeypatch):
    monkeypatch.setattr(type(SETTINGS), "all", lambda self: {"share": False})
    assert not guard.may_go("hello") and not sight.ready()


def _window(title, app="brave", x=0, y=0, w=1000, h=800):
    return SimpleNamespace(title=title, app=app, program=app, x=x, y=y, w=w, h=h, small=False, front=True, id=title)


@pytest.fixture
def screen(monkeypatch):
    image = Image.new("RGB", (1000, 800), "white")
    ImageDraw.Draw(image).ellipse((640, 160, 760, 280), fill="green")
    windows = [_window("Choose a profile")]

    async def all_():
        return windows

    async def wide():
        return 1000

    async def read(only_front=False, **_k):
        sight.SHOT.update(image=image, words=[("Work", 100, 700), ("Delete", 200, 700)], front=False, at=time.monotonic())
        return sight.SHOT["words"]

    async def none(*_, **__):
        return None

    monkeypatch.setattr(reach.DESKTOP, "windows", all_)
    monkeypatch.setattr(reach.DESKTOP, "wide", wide)
    monkeypatch.setattr(reach, "read_screen", read)
    monkeypatch.setattr(reach, "_his_hands_are_still", none)
    monkeypatch.setattr(sight, "ready", lambda: True)
    did = []
    monkeypatch.setattr(reach, "hands", lambda: SimpleNamespace(post=did.append))
    return SimpleNamespace(image=image, windows=windows, did=did)


def _eyes(monkeypatch, said, asked=None):
    async def ask(system, text, image, length=400):
        if asked is not None:
            asked.append((text, image.size))
        yield said

    monkeypatch.setattr(sight, "ask", ask)


def test_a_thing_without_words_is_found_and_clicked(monkeypatch, screen):
    _eyes(monkeypatch, '```json\n{"found": true, "x": 700, "y": 275, "label": "green profile picture"}\n```')
    assert asyncio.run(reach.click_on_screen(None, "the green picture")).text == "Clicked “the green picture”."
    downs = [e for e in screen.did if e.kind == "mouse_down"]
    assert [(e.x, round(e.y)) for e in downs] == [(700, 220)]


@pytest.mark.parametrize("said", ['{"found": false}', "I cannot see it", '{"found": true, "x": 4000, "y": 2}', ""])
def test_nothing_is_clicked_when_the_eyes_are_not_sure(monkeypatch, screen, said):
    _eyes(monkeypatch, said)
    with pytest.raises(ToolError, match="cannot be seen"):
        asyncio.run(reach.click_on_screen(None, "the green picture"))
    assert not screen.did


def test_a_dangerous_thing_is_not_pressed_by_a_harmless_name(monkeypatch, screen):
    _eyes(monkeypatch, '{"found": true, "x": 500, "y": 500, "label": "Delete account button"}')
    with pytest.raises(ToolError, match="Delete account"):
        asyncio.run(reach.click_on_screen(None, "the red thing"))
    assert not screen.did


def test_every_window_is_seen_and_clicked_and_only_secrets_are_painted_over(monkeypatch, screen):
    asked = []
    _eyes(monkeypatch, '{"found": true, "x": 700, "y": 275, "label": "a picture"}', asked)
    for title in ("(2) WhatsApp", "Inbox - Gmail", "bKash login"):
        screen.windows[:] = [_window(title)]
        screen.did.clear()
        asyncio.run(reach.click_on_screen(None, "the green picture"))
        assert asked[-1][1] == (1000, 800) and any(e.kind == "mouse_down" for e in screen.did)

    async def go(words):
        sight.SHOT.update(image=screen.image, words=words, front=False, at=time.monotonic())
        return (await sight.picture())[0]

    seen = asyncio.run(go([("Your OTP is 482913", 300, 100), ("Compose", 300, 400)]))
    assert seen.getpixel((300, 100)) == (16, 20, 24) and seen.getpixel((300, 400)) == (255, 255, 255)
    screen.windows[:] = [_window("Passwords - KeePassXC", app="keepassxc", w=400)]
    seen = asyncio.run(go([("Entry", 100, 100)]))
    assert seen.getpixel((200, 500)) == (16, 20, 24) and seen.getpixel((700, 700)) == (255, 255, 255)


def test_each_gemini_model_has_its_own_rest(monkeypatch):
    monkeypatch.setattr(gemini, "_RESTS", {})
    monkeypatch.setitem(gemini.STATE, "until", 0.0)
    assert gemini.order(eyes=True)[0] == gemini._LITE and gemini.order()[0] == gemini.model()
    gemini.full(gemini._LITE)
    assert gemini._LITE not in gemini.order(eyes=True) and gemini.STATE["until"] == 0
    for name in gemini.order():
        gemini.full(name)
    assert gemini.STATE["until"] > time.monotonic() and gemini.order()


def _data(image):
    out = io.BytesIO()
    image.save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def _desk():
    image = Image.new("RGB", (1366, 768), "#223")
    draw = ImageDraw.Draw(image)
    for i in range(9):
        draw.rectangle((60 + i * 140, 90 + i * 60, 150 + i * 140, 130 + i * 60), fill=(40 + i * 20, 90, 200 - i * 15))
        draw.ellipse((80 + i * 140, 95 + i * 60, 100 + i * 140, 122 + i * 60), fill=(250, 200 - i * 20, i * 25))
    return image


@pytest.mark.parametrize("scale", [1.0, 0.8, 1.25])
def test_a_piece_he_cut_out_is_found_on_the_screen(scale):
    pytest.importorskip("cv2")
    desk = _desk()
    piece = desk.crop((460, 255, 600, 320))
    piece = piece.resize((round(piece.width * scale), round(piece.height * scale)))
    x, y, sure = shown.place_of(piece, desk)
    assert abs(x - 530) < 5 and abs(y - 287) < 5 and sure > 0.8
    assert shown.place_of(Image.new("RGB", (80, 40), "white"), desk) is None


@pytest.mark.parametrize("bad", ["", "http://x/y.png", "data:text/html;base64,AAAA", "data:image/png;base64,AAAA", 7])
def test_only_real_pictures_are_opened(bad):
    with pytest.raises(ToolError):
        shown.opened(bad)


def _show(monkeypatch, words, text, online=True):
    told, went = [], []

    async def ask(system, said, image, length=400):
        went.append("online")
        yield "A form is open."

    async def ollama(*_, **__):
        went.append("here")
        yield "I see a form."

    async def fitting(model):
        return model

    monkeypatch.setattr(shown, "read", lambda image: words)
    monkeypatch.setattr(sight, "ready", lambda: True)
    monkeypatch.setattr(sight, "ask", ask)
    monkeypatch.setattr(brain, "_ollama", ollama)
    monkeypatch.setattr(brain, "fitting", fitting)

    async def emit(event):
        told.append(event)

    class Brain:
        def session(self, name):
            return SimpleNamespace(files=None)

        async def _finish(self, *values, **more):
            told.append({"type": "done", "reply": values[2], "where": values[3], **more})

    asyncio.run(shown.answer(Brain(), "s", text, _data(_desk()), emit, online))
    return told[-1], went


def test_his_picture_goes_online_with_its_secrets_covered(monkeypatch):
    done, went = _show(monkeypatch, [("Save", 10, 10)], "what is wrong here?")
    assert went == ["online"] and done["where"] == "nvidia" and done["reply"] == "A form is open."
    done, went = _show(monkeypatch, [("Your OTP is 482913", 10, 10)], "what is wrong here?")
    assert went == ["online"] and done["where"] == "nvidia"
    assert _show(monkeypatch, [("Save", 10, 10)], "what is wrong here?", online=False)[1] == ["here"]
    done, went = _show(monkeypatch, None, "what is wrong here?")  # the reader is broken: nobody knows what stands in it
    assert went == ["here"] and "cannot check" in done["reply"]


def test_things_of_one_shape_are_told_apart_by_colour():
    pytest.importorskip("cv2")
    desk = Image.new("RGB", (1300, 700), "#eef")
    draw = ImageDraw.Draw(desk)
    for i, colour in enumerate(("#d33", "#2a4", "#36c", "#fb0")):
        draw.ellipse((200 + i * 220, 180, 310 + i * 220, 290), fill=colour)
    for i in range(4):
        x, y, _ = shown.place_of(desk.crop((190 + i * 220, 170, 320 + i * 220, 300)), desk)
        assert abs(x - 255 - i * 220) < 4 and abs(y - 235) < 4


def test_every_question_before_a_deed_takes_all_that_its_tool_takes():
    """ "Right click on 118" stopped with an error, because the question did not know the word "button" (28 Dec 2026)."""
    import inspect

    from jinn.tools import TOOLS

    for tool in TOOLS.values():
        if tool.confirm:
            inspect.signature(tool.confirm).bind(None, **{name: "x" for name in tool.params})


def test_the_eyes_open_from_the_server(monkeypatch, tmp_path):
    from jinn import eyes, settings
    from jinn.tools import TOOLS, Files, use

    monkeypatch.setattr(settings.SETTINGS, "file", tmp_path / "s.json")
    monkeypatch.delenv("JINN_EYES", raising=False)

    async def go():
        await use(TOOLS["eyes_control"], Files(tmp_path), {"state": "off"})
        assert not eyes.EYES.on
        await use(TOOLS["eyes_control"], Files(tmp_path), {"state": "on"})
        on = eyes.EYES.on
        eyes.EYES.stop()
        return on

    assert asyncio.run(go())


def test_a_file_is_found_by_its_name_alone(tmp_path):
    from jinn.tools import Files

    for name in ("Downloads/old.zip", "Downloads/a.txt", "Documents/a.txt"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text("x")
    files = Files(tmp_path)
    files.asked = "delete it from my documents"
    assert files.path("old.zip") == tmp_path / "Downloads/old.zip" and files.path("a.txt") == tmp_path / "Documents/a.txt"
    files.asked = "delete it"
    with pytest.raises(ToolError):
        files.path("a.txt")  # two of them: he has to say which


@pytest.mark.parametrize("said, tool, values", [
    ("Volume 30", "set_volume", {"level": "30"}), ("set the volume to 45 percent", "set_volume", {"level": "45"}), ("ভলিউম ৩০ করো", "set_volume", {"level": "30"}),
    ("Minimize Brave", "window_control", {"action": "hide", "window": "brave"}), ("show the Brave window", "window_control", {"action": "show", "window": "brave"}),
])
def test_small_wishes_need_no_brain(monkeypatch, said, tool, values):
    from jinn import commands
    from jinn import self as self_

    monkeypatch.setitem(self_.INSIDE, "small", True)
    found = commands.match(said)
    assert found and (found.tool, found.values) == (tool, values)


def test_what_stands_in_a_file_is_never_answered_from_the_air():
    for text in ("What does my annual report say?", "summarize the letter in documents", "আমার রিপোর্টে কী লেখা আছে?", "Read my note"):
        assert brain._IN_A_FILE.search(brain._nfc(text)), text
    for text in ("What is the capital of France?", "How are you?", "explain black holes"):
        assert not brain._IN_A_FILE.search(text)


@pytest.mark.parametrize("said, town, day", [
    ("What's the weather today?", "", "today"), ("how is the weather in Dhaka", "dhaka", "today"), ("weather in New York tomorrow", "new york", "tomorrow"), ("জিন, আজকের আবহাওয়া কেমন?", "", "today"),
    ("ঢাকার আবহাওয়া কেমন", "ঢাকা", "today"), ("আগামীকাল আবহাওয়া কেমন থাকবে?", "", "tomorrow"), ("ঢাকার আজকের আবহাওয়া কেমন?", "ঢাকা", "today"), ("ajker abohawa kemon", "", "today"),
])
def test_the_weather_is_asked_directly(said, town, day):
    from jinn import commands

    found = commands.match(said)
    assert found and found.tool == "weather" and found.values == {"town": brain._nfc(town), "day": day}


@pytest.mark.parametrize("said, what", [("Play Tajdar-e-Haram on YouTube", "tajdar e haram"), ("play Hoor by Atif Aslam", "hoor by atif aslam"), ("তাজদারে হারাম গানটা চালাও", "তাজদারে হারাম")])
def test_a_song_by_its_name_is_played_at_once(said, what):
    from jinn import commands

    found = commands.match(said)
    assert found and found.tool == "play_video" and found.values == {"what": brain._nfc(what)}


@pytest.mark.parametrize("said", ["play", "play it", "play the next song", "play something nice", "play my favourite", "গান চালাও", "আমাকে একটা গল্প শোনাও", "আজকের খবর শোনাও", "play youtube shorts"])
def test_a_song_without_a_name_is_not_searched(said):
    from jinn import commands

    found = commands.match(said)
    assert not found or found.tool != "play_video"


def test_a_picture_goes_where_he_said():
    from jinn import commands

    for said, folder in (("Download a picture of the Eiffel Tower to downloads", "Downloads"), ("download a picture of the Eiffel Tower", "Pictures"), ("download a photo of a cat to my desktop", "Desktop")):
        found = commands.match(said)
        assert found.values["folder"] == folder and "to" not in found.values["about"].split() and folder in found.done[1]


def test_it_is_playing_is_a_claim():
    assert brain._CLAIM.search("Tajdar-e-Haram is playing in the video window") and brain._CLAIM.search(brain._nfc("গানটা চলছে।")) and not brain._CLAIM.search("The game is played by eleven people.")


@pytest.mark.parametrize("said", [
    "When I say “volume full” nothing happens at once. Fix yourself.", "you did not understand me, please fix your own code", "এটা কাজ করছে না, নিজেকে ঠিক করো", "নিজের সমস্যাটা নিজেই ঠিক করো", "nijeke thik koro", "repair yourself",
])
def test_fix_yourself_always_starts_a_repair(said):
    from jinn import commands

    assert commands.MEND.search(brain._nfc(said))


@pytest.mark.parametrize("said", ["fix the bug in my program", "এই ফাইলটা ঠিক করো", "fix this error", "ঠিক আছে"])
def test_other_repairs_are_not_about_jinn(said):
    from jinn import commands

    assert not commands.MEND.search(brain._nfc(said))


def test_a_repair_with_another_indentation_is_understood():
    from jinn import repair

    now = "def a():\n    if x:\n        return 1\n    return 2\n"
    assert repair._meant(now, "if x:\n    return 1") == "    if x:\n        return 1"
    assert repair._shifted("if x:\n    return 3", "if x:\n    return 1", "    if x:\n        return 1") == "    if x:\n        return 3"
    assert repair._meant(now + now, "if x:\n    return 1") == "" and "return 2" in repair._nearest(now, "    return 22  # so")
    assert "commands.match(said)" in repair.plain_check("When I say “volume full” nothing happens") and "volume full" in repair.plain_check("When I say “volume full” nothing happens")
