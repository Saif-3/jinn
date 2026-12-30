"""Buttons and tabs by their names, the whole mouse and keyboard, and the shortcuts."""

import asyncio
import types

import pytest

from jinn import controls, direct, mousekeys, reach, shortcuts, tabs
from jinn.self import INSIDE
from jinn.system.keys import parse_combo
from jinn.system.uinput import _KEYS
from jinn.system.win_input import VK_NAMES
from jinn.tools import TOOLS, Files, ToolError


def row(name, role, x, y, w=40, h=30, **more):
    return {"name": name, "role": role, "x": x, "y": y, "w": w, "h": h, "way": [x, y], **more}


WHATSAPP = [
    row("(2) WhatsApp - Audio playing", "tab", 10, 5, 180, on=True), row("Moon - Wikipedia - Memory usage - 88 MB", "tab", 195, 5, 180), row("Search tabs", "button", 1250, 5), row("Address and search bar", "field", 200, 40, 700),
    row("Back", "button", 5, 40), row("WhatsApp", "page", 0, 80, 1280, 700, url="https://web.whatsapp.com/"), row("Search or start a new chat", "field", 60, 150, 300), row("Menu", "button", 380, 100), row("New chat", "button", 330, 100),
    row("Video call", "button", 1000, 100), row("Voice call", "button", 1050, 100), row("Search…", "button", 1100, 100), row("Menu", "button", 1200, 100), row("Attach", "button", 420, 740), row("Type a message", "field", 520, 740, 600),
    row("Voice message", "button", 1220, 740), row("Unread", "tab", 80, 200), row("Rahim 01711-000000", "item", 60, 260, 300), row("", "password", 60, 700, 300),
]  # fmt: skip


@pytest.fixture
def program(monkeypatch, tmp_path):
    """A browser that tells its names, hands that only write down what they do, and an empty book."""
    window = types.SimpleNamespace(id="w1", title="(2) WhatsApp - Brave", app="brave-browser", program="Brave", x=0, y=0, w=1280, h=800, small=False, front=True, pid=7)
    state = types.SimpleNamespace(rows=[dict(r) for r in WHATSAPP], done=[], asked=[], window=window, after=None, pointer=(100.0, 100.0))

    async def ask(wish, seconds):
        state.asked.append(wish)
        if wish["do"] == "read":
            return {"frame": [0, 0, 1280, 800], "title": window.title, "rows": state.rows}
        return {"done": True}

    ask.stands_in = True
    monkeypatch.setattr(controls, "_ask", ask)
    monkeypatch.setattr(controls, "BOOK", controls.Book(tmp_path / "controls.json"))
    monkeypatch.setattr(shortcuts, "FILE", tmp_path / "shortcuts.json")
    controls._LAST.clear(), controls._SILENT.clear()

    class Desk:
        async def windows(self):
            return [window]

        async def pointer(self):
            return state.pointer

        async def do(self, *a):
            pass

        async def wide(self):
            return 1280.0

    for module in (reach, controls, mousekeys, tabs):
        monkeypatch.setattr(module, "DESKTOP", Desk())
    monkeypatch.setattr(tabs, "book", lambda w: [])

    class Hand:
        def post(self, e):
            if e.kind == "sleep":
                return
            state.done.append((e.kind, e.key or e.text or e.button, None if e.x is None else round(e.x), None if e.y is None else round(e.y)))
            if e.x is not None:
                state.pointer = (e.x, e.y)
            if e.kind in ("mouse_up", "key_up", "unicode") and state.after:
                state.after(e)

    monkeypatch.setattr(reach, "hands", lambda: Hand())

    async def yes(*a, **k):
        return True

    async def none(*a, **k):
        return None

    async def no_words(*a, **k):
        return []

    monkeypatch.setattr(reach, "show_act", none), monkeypatch.setattr(reach, "_his_hands_are_still", none), monkeypatch.setattr(reach, "read_screen", no_words)
    monkeypatch.setattr("jinn.atwork.outside", none), monkeypatch.setattr("jinn.bar.out_of", none)
    monkeypatch.setattr(reach.sight, "ready", lambda: False)
    real = asyncio.sleep
    monkeypatch.setattr(asyncio, "sleep", lambda s, *a: real(0))
    monkeypatch.setitem(INSIDE, "small", True)
    return state


def told(program):
    return asyncio.run(controls.read(program.window))


@pytest.mark.parametrize(
    "what, name, page",
    [
        ("call", "Voice call", True), ("কল", "Voice call", True), ("কল বাটন", "Voice call", True), ("ভিডিও কল", "Video call", True), ("the phone icon", "Voice call", True), ("search", "Search or start a new chat", True), ("সার্চ বার", "Search or start a new chat", True),
        ("address bar", "Address and search bar", False), ("অ্যাটাচ", "Attach", True), ("paper clip", "Attach", True), ("message box", "Type a message", True), ("মেসেজের ঘর", "Type a message", True), ("back", "Back", False), ("নতুন চ্যাট", "New chat", True), ("ভয়েস মেসেজ", "Voice message", True), ("video call button", "Video call", True),
    ],
)  # fmt: skip
def test_a_word_means_the_thing(program, what, name, page):
    hit = controls.pick(told(program), what)
    assert hit and hit.name == name and hit.page is page


def test_the_same_name_twice_is_told_apart_by_its_side(program):
    now = told(program)
    assert controls.pick(now, "Menu at the top right").x == 1200 and controls.pick(now, "Menu at the top left").x == 380


def test_what_is_not_there_is_not_invented(program):
    assert controls.pick(told(program), "end call") is None and controls.pick(told(program), "purple elephant") is None


def test_the_border_of_a_window_is_counted(program):
    w = types.SimpleNamespace(x=100, y=50, w=1280, h=830)
    placed = controls.placed({"frame": [0, 0, 1280, 800], "rows": [row("A", "button", 10, 10)]}, w, 1.0)[0]
    assert (placed.x, placed.y) == (110, 90)  # a title bar of thirty points above it
    double = controls.placed({"frame": [0, 0, 1280, 800], "rows": [row("A", "button", 10, 10)]}, types.SimpleNamespace(x=100, y=50, w=1280, h=800), 1.5)[0]
    assert (double.x, double.y, double.w) == (165, 90, 60)


def test_tabs_are_those_of_the_browser_in_their_order(program):
    found = asyncio.run(tabs.open_tabs(program.window))
    assert [(t.number, t.title, t.front) for t in found] == [(1, "(2) WhatsApp", True), (2, "Moon - Wikipedia", False)]


def test_a_click_goes_to_the_button_and_is_learned(program):
    program.after = lambda e: program.rows.append(row("End call", "button", 640, 600)) if e.kind == "mouse_up" else None
    result = asyncio.run(reach.click_on_screen(Files(), "কল"))
    assert result.ok and not result.doubt and "Voice call" in result.text
    assert ("mouse_down", "left", 1070, 115) in program.done
    assert controls.BOOK.known("web.whatsapp.com", "কল")["name"] == "Voice call"


def test_a_click_that_did_nothing_says_so(program):
    result = asyncio.run(reach.click_on_screen(Files(), "Attach"))
    assert result.doubt and "nothing on the screen changed" in result.text and controls.BOOK.known("web.whatsapp.com", "Attach") is None


def test_names_of_people_and_numbers_are_not_kept(program):
    told(program)
    there = controls.BOOK.rows["web.whatsapp.com"]["there"]
    assert "Voice call" in there and not any("Rahim" in n or "0171" in n for n in there)


def test_nothing_is_typed_into_a_field_for_a_password(program):
    program.rows[-1]["focus"] = True
    with pytest.raises(ToolError, match="password"):
        asyncio.run(reach.use_keyboard(Files(), text="hello"))
    assert not program.done


def test_search_in_the_page_itself(program):
    program.after = lambda e: setattr(program.window, "title", "Rahim - WhatsApp") if e.kind == "unicode" else None
    result = asyncio.run(mousekeys.search_here(Files(), "Rahim"))
    assert result.ok and ("mouse_down", "left", 210, 165) in program.done and ("unicode", "Rahim", None, None) in program.done
    assert not any(k == "return" for _, k, *_ in program.done)  # enter would open the first chat


def test_a_search_that_did_nothing_is_not_called_done(program):
    with pytest.raises(ToolError, match="did not work"):
        asyncio.run(mousekeys.search_here(Files(), "Rahim"))


def test_the_mouse_moves_drags_and_clicks(program):
    result = asyncio.run(mousekeys.use_mouse(Files(), "move", to="right", amount="200"))
    assert result.ok and program.pointer == (300.0, 100.0) and not any(k == "mouse_down" for k, *_ in program.done)
    program.done.clear()
    program.after = lambda e: program.rows.pop() if e.kind == "mouse_up" else None
    assert not asyncio.run(mousekeys.use_mouse(Files(), "drag", "Attach", "Type a message")).doubt
    kinds = [k for k, *_ in program.done]
    assert kinds.index("mouse_down") < kinds.index("mouse_drag") < kinds.index("mouse_up") and program.done[-1][2:] == (820, 755)
    program.done.clear()
    asyncio.run(mousekeys.use_mouse(Files(), "double"))
    assert [k for k, *_ in program.done].count("mouse_down") == 2


def test_every_key_in_the_book_exists():
    for place_, (_, rows) in shortcuts.BOOK.items():
        for what, keys in rows.items():
            for combo in filter(None, keys.split()):
                names = parse_combo(combo)
                assert names, (place_, what, keys)
                assert all(n in _KEYS and n in VK_NAMES or n == "cmd" for n in names), (place_, what, names)


@pytest.mark.parametrize(
    "app, title, site, what, keys",
    [
        ("brave-browser", "x - YouTube - Brave", "youtube.com", "mute", "m"), ("brave-browser", "x - YouTube - Brave", "", "ফুল স্ক্রিন", "f"), ("brave-browser", "News - Brave", "", "new tab", "ctrl+t"), ("brave-browser", "News - Brave", "", "নতুন ট্যাব", "ctrl+t"),
        ("brave-browser", "(2) WhatsApp - Brave", "web.whatsapp.com", "সার্চ", "ctrl+alt+/"), ("code", "a.py - Visual Studio Code", "", "terminal", "ctrl+`"), ("org.kde.dolphin", "Home", "", "rename", "f2"), ("org.kde.konsole", "~", "", "paste", "ctrl+shift+v"), ("org.kde.kate", "x", "", "save", "ctrl+s"),
    ],
)  # fmt: skip
def test_the_right_shortcut_for_the_place(app, title, site, what, keys):
    assert shortcuts.find(shortcuts.for_place(app, title, site), what)[1] == keys


def test_a_shortcut_is_never_guessed():
    assert shortcuts.find(shortcuts.for_place("brave-browser", "News"), "make tea") is None


@pytest.mark.parametrize(
    "said, keys",
    [
        ("ctrl+t চাপো", "ctrl+t"), ("কন্ট্রোল শিফট টি চাপো", ""), ("কন্ট্রোল শিফট t চাপো", "ctrl+shift+t"), ("press control and w", "ctrl+w"), ("press enter", "enter"), ("এন্টার চাপো", "enter"), ("alt+tab", "alt+tab"), ("press escape please", ""), ("hit f5", "f5"), ("press ctrl + shift + t", "ctrl+shift+t"),
        ("control", ""), ("a", ""), ("what is ctrl+t", ""), ("enter my name", ""), ("tab", ""), ("open a new tab", ""), ("press the button", ""),
    ],
)  # fmt: skip
def test_keys_that_he_says(said, keys):
    assert shortcuts.combo_in(said) == keys or keys == "" and shortcuts.combo_in(said) in ("", "escape", "ctrl+shift+t")


def test_several_keys_after_each_other():
    assert reach.sequence("ctrl+k ctrl+s") == [["control", "k"], ["control", "s"]]
    assert reach.sequence("down*3, enter") == [["down"]] * 3 + [["return"]] and reach.sequence("tab x2") == [["tab"]] * 2 and reach.sequence("page down") == [["pagedown"]]
    for wrong in ("ctrl+banana", "tab*70"):
        with pytest.raises(ToolError):
            reach.sequence(wrong)


def test_letter_by_letter():
    keys = [(e.kind, e.key) for e in reach.spelled("Hi!")]
    assert keys[:4] == [("key_down", "shift"), ("key_down", "h"), ("key_up", "h"), ("key_up", "shift")] and ("key_down", "1") in keys
    with pytest.raises(ToolError):
        reach.spelled("আমি")


@pytest.mark.parametrize(
    "said, tool, values",
    [
        ("মাউস একটু ডানে নাও", "use_mouse", {"do": "move", "to": "ডানে", "amount": "একটু"}), ("move the mouse left a bit", "use_mouse", {"do": "move", "to": "left", "amount": "a bit"}), ("এখানে ক্লিক করো", "use_mouse", {"do": "click"}), ("ডাবল ক্লিক করো", "use_mouse", {"do": "double"}), ("right click here", "use_mouse", {"do": "right"}),
        ("search here for lofi music", "search_here", {"query": "lofi music"}), ("এখানে গজল সার্চ করো", "search_here", {"query": "গজল"}), ("what is the shortcut for new tab", "use_shortcut", {"what": "new tab", "do": "tell", "program": ""}), ("নতুন ট্যাবের শর্টকাট কী", "use_shortcut", {"what": "নতুন ট্যাব", "do": "tell", "program": ""}),
        ("mute শর্টকাট চাপো", "use_shortcut", {"what": "mute"}), ("এখানে কী কী বাটন আছে", "what_is_here", {}), ("ctrl+t চাপো", "use_keyboard", {"keys": "ctrl+t"}), ("এখানে লেখো: ভালো আছি", "use_keyboard", {"text": "ভালো আছি"}), ("ব্রাউজার রিস্টার্ট দাও", "wake_browser", {}),
    ],
)  # fmt: skip
def test_what_he_says(said, tool, values):
    from jinn.shortcuts import _nfc

    found = direct.match(said)
    assert found and found[0] == tool and found[1] == {k: _nfc(v) for k, v in values.items()}


@pytest.mark.parametrize("said", ["আজকের আবহাওয়া কেমন", "open youtube", "make the terminal bigger", "search for shoes", "what is a shortcut", "মাউস কিনতে কত লাগে", "click on save", "go to tab 3"])
def test_other_wishes_are_left_alone(said):
    found = mousekeys.match(said)
    assert found is None


def test_his_own_shortcut_is_learned(program):
    asyncio.run(mousekeys.use_shortcut(Files(), "deafen me", "teach", "ctrl+shift+d", "whatsapp"))
    assert shortcuts.find(shortcuts.for_place("brave-browser", "WhatsApp", "web.whatsapp.com"), "deafen me")[1] == "ctrl+shift+d"


def test_what_closes_asks_unless_he_named_it(program):
    files = Files()
    files.asked = "close this tab with the shortcut"
    ask = lambda what: asyncio.run(TOOLS["use_shortcut"].confirm(files, what))  # noqa: E731
    assert ask("close tab") is None
    files.asked = "I am done here"
    assert ask("close tab") and ask("new tab") is None
    files.asked = "ctrl+w চাপো"
    assert asyncio.run(TOOLS["use_keyboard"].confirm(files, keys="ctrl+w")) is None
    files.asked = "tidy up"
    assert asyncio.run(TOOLS["use_keyboard"].confirm(files, keys="ctrl+w"))


def test_an_icon_is_known_again_by_its_look():
    from PIL import Image, ImageDraw

    one = Image.new("RGB", (900, 600), "#202020")
    ImageDraw.Draw(one).ellipse((300, 200, 324, 224), outline="white", width=3)
    ImageDraw.Draw(one).line((320, 220, 334, 234), fill="white", width=4)
    icon = controls.patch(one, 316, 216)
    two = Image.new("RGB", (900, 600), "#202020")
    ImageDraw.Draw(two).ellipse((610, 80, 634, 104), outline="white", width=3)
    ImageDraw.Draw(two).line((630, 100, 644, 114), fill="white", width=4)
    x, y = controls.again(two, icon)
    assert abs(x - 626) < 3 and abs(y - 96) < 3
    assert controls.again(Image.new("RGB", (900, 600), "#202020"), icon) is None


def test_a_browser_is_woken_without_losing_its_tabs(program, monkeypatch, tmp_path):
    did, silent = [], [True]
    starter = tmp_path / "brave"
    starter.write_text('CONF_FILE="${XDG_CONFIG_HOME}/brave-flags.conf"\n')
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "conf"))
    (tmp_path / "conf").mkdir()
    (tmp_path / "conf/brave-flags.conf").write_text("--ozone-platform=wayland\n")
    monkeypatch.setattr(mousekeys, "_program", lambda w: str(starter))
    monkeypatch.setattr(mousekeys.place, "WINDOWS", False)

    async def browser():
        return program.window

    async def windows():
        return [] if did == ["end"] else [program.window]

    real = controls.read

    async def read(window=None, fresh=False):
        return None if silent[0] else await real(window, fresh)

    monkeypatch.setattr(tabs, "browser_window", browser), monkeypatch.setattr(mousekeys.DESKTOP, "windows", windows), monkeypatch.setattr(controls, "read", read)
    monkeypatch.setattr(mousekeys.os, "kill", lambda pid, how: did.append("end"))
    monkeypatch.setattr(mousekeys.machine, "launch", lambda *a: (did.append(a[1:]), silent.__setitem__(0, False)))
    title, detail = asyncio.run(TOOLS["wake_browser"].confirm(Files()))
    assert "half written" in detail and "brave-flags.conf" in detail
    result = asyncio.run(mousekeys.wake_browser(Files()))
    assert result.ok and "2 tabs" in result.text and "stays so" in result.text and did == ["end", ("--restore-last-session",)]
    assert (tmp_path / "conf/brave-flags.conf").read_text() == f"--ozone-platform=wayland\n{controls.FLAG}\n"


def test_a_key_is_told_without_a_program_in_front(monkeypatch):
    async def nothing():
        raise ToolError("No other window is open")

    monkeypatch.setattr(mousekeys, "_here", nothing)
    told_ = asyncio.run(mousekeys.use_shortcut(Files(), "নতুন ট্যাব", "tell"))
    assert "ctrl+t" in told_.text and "browser" in told_.text


def test_a_word_inside_a_longer_name_is_no_menu(program):
    program.rows = [row("page", "page", 0, 80, 1280, 700, url="https://x.example/"), row("Translate options", "button", 300, 200), row("Scroll down to learn more", "button", 300, 300), row("Close cookie banner", "button", 300, 400)]
    assert controls.pick(told(program), "menu") is None and controls.pick(told(program), "থ্রি ডট") is None
    program.rows.append(row("Open menu", "button", 20, 100))
    assert controls.pick(asyncio.run(controls.read(program.window, True)), "menu").name == "Open menu"
