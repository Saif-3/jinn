"""What stands on his screen: known, not guessed. The sentences are his own of 29 Dec 2026."""

import asyncio
import os

import pytest

from jinn import brain, onscreen, page, tools
from jinn import self as own


@pytest.fixture
def files(tmp_path, monkeypatch):
    monkeypatch.setenv("JINN_HOME", str(tmp_path))
    monkeypatch.setenv("JINN_BLIND", "1")
    for i, (name, title) in enumerate([("animated-blog", "Animated Blog"), ("freya", "Freya Studio"), ("nodi-cafe", "নদী ক্যাফে"), ("freya-2", "Freya Modern Trends"), ("my-blog", "My Blog")]):
        at = tmp_path / "Documents" / "Jinn" / name / "index.html"
        at.parent.mkdir(parents=True)
        at.write_text(f"<!doctype html><title>{title}</title>", "utf-8")
        os.utime(at, (1000 + i, 1000 + i))
    yield tools.Files(tmp_path)
    onscreen.told(None)
    onscreen.STATE["at"] = 0.0


def lie(*things, small=False, **more):
    onscreen.told({"small": small, "open": [dict(zip(("kind", "name", "place", "url"), t)) for t in things], **more})


@pytest.mark.parametrize(("said", "folder"), [
    ("Find the website created by Freya and open it on the screen.", "freya-2"), ("Bring the website created by Freya to the screen.", "freya-2"), ("Open the website created by Freya in the web browser.", "freya-2"),
    ("Open the website created by Freya in a new tab.", "freya-2"), ("Find the newly created website by Freya using modern design trends and bring it to the front of the screen.", "freya-2"),
    ("Bring the newly created website with modern design trends to the front of the screen.", "my-blog"), ("Refresh the animated blog website page.", "animated-blog"), ("Find the updated animated blog website and bring it to the front of the screen.", "animated-blog"),
    ("Refresh and bring the animated blog website to the front of the screen.", "animated-blog"), ("Find and bring the animated blog website window to the front on the screen so Jinn can see it.", "animated-blog"), ("Show the website you made", "my-blog"),
    ("open the nodi cafe website", "nodi-cafe"), ("নতুন ওয়েবসাইটটা সামনে আনো", "my-blog"),
])  # fmt: skip
def test_a_website_that_exists_is_opened_and_never_made_again(files, said, folder):
    found = onscreen.match(said, files)
    assert found and found[0] == "show_page", said
    assert onscreen.wants_old(said.rstrip("."), files).parent.name == folder
    assert not page.wants_page(said)


@pytest.mark.parametrize("said", ["Open the website of BBC", "open youtube.com", "show me the page about Python", "Make a website for my shop", "আমার দোকানের জন্য একটা ওয়েবসাইট বানাও", "open the blog website of Prothom Alo and read it", "Open Downloads", "go to the next page"])
def test_other_wishes_go_their_own_way(files, said):
    assert (onscreen.match(said, files) or [""])[0] != "show_page", said


@pytest.mark.parametrize("said", [
    "Save a task in records for Freya to build an animated blog website.", "Inspect the code of the animated blog website to fix the missing styling and animations.", "Close the currently open webpage.", "Refresh the animated blog website page.",
    "who is page builder?", "Search online for modern web design skills and trends, and update Freya's memory and skills with these new findings.", "close that web page and bring the new one", "Check the animated blog website for animations and verify if they are working properly.",
])  # fmt: skip
def test_no_page_is_drawn_or_changed_for_a_wish_that_is_not_that(files, said, monkeypatch):
    monkeypatch.setattr(page, "ours", lambda path: True)
    assert not page.wants_page(said) and not page.wants_change(said, "x"), said


def test_real_wishes_still_make_and_change(monkeypatch):
    monkeypatch.setattr(page, "ours", lambda path: True)
    assert page.wants_page("Build a landing page for a tea stall") and page.wants_page("Can you make me a website for my shop") and page.wants_page("আমার দোকানের জন্য একটা ওয়েবসাইট বানাও")
    assert page.wants_change("make it green", "x") and page.wants_change("রঙটা নীল করো", "x") and page.wants_change("remove the second section", "x")


@pytest.mark.parametrize("said", ["Check which webpage is currently open and displayed on the screen.", "Check which webpage or application is currently open and displayed on the screen.", "what is open now", "which window is open?", "এখন কোন উইন্ডো খোলা আছে?", "এখন কী খোলা আছে"])
def test_he_asks_what_is_open(files, said):
    assert onscreen.match(said, files) == ("what_is_on_screen", {}, ("", "")), said


@pytest.mark.parametrize("said", ["what are the opening hours of the shop", "which file is open source", "what does open mean", "what is the capital of France"])
def test_not_every_what_is_about_the_screen(files, said):
    assert onscreen.match(said, files) is None, said


def test_the_answer_names_what_lies_open_and_nothing_else(files):
    lie(("file", "index.html", "Documents/Jinn/freya-2/index.html"), ("folder", "Downloads", "Downloads"))
    what = asyncio.run(onscreen.now())
    assert "Freya Modern Trends" in onscreen.say(what, False) and "Downloads" in onscreen.say(what, False)
    assert "Freya Modern Trends" in onscreen.say(what, True) and "সামনে" in onscreen.say(what, True)
    lie()
    assert "Nothing else is open" in onscreen.say(asyncio.run(onscreen.now()), False)


def test_nothing_is_called_open_before_it_was_seen(files):
    shown = asyncio.run(onscreen.show_page(files, "the website created by Freya")).show
    lie()
    assert "does not stand on his screen" in asyncio.run(onscreen.seen(shown, 0.3))

    async def comes():
        lie()
        asyncio.get_running_loop().call_later(0.2, lie, ("file", "Freya", "Documents/Jinn/freya-2/index.html"))
        return await onscreen.seen(shown, 2)

    assert asyncio.run(comes()) == ""
    onscreen.told(None)
    assert asyncio.run(onscreen.seen(shown, 0.2)) == ""  # no window of Jinn's own tells anything: then nothing is claimed about it


def test_closing_is_checked_too(files):
    lie(("file", "Freya", "Documents/Jinn/freya-2/index.html"), ("folder", "Downloads", "Downloads"))
    assert onscreen.match("Close the currently open webpage.", files)[0] == "close_view"
    result = asyncio.run(onscreen.close_view(files, "the currently open webpage"))
    assert result.show == {"shut": "file"} and result.items == ["Freya Modern Trends"]
    assert "still stands" in asyncio.run(onscreen.seen(result.show, 0.3))
    lie(("folder", "Downloads", "Downloads"))
    with pytest.raises(tools.ToolError, match="not open inside"):
        asyncio.run(onscreen.close_view(files, "web page"))
    assert asyncio.run(onscreen.close_view(files, "downloads")).show == {"shut": "folder"}


def test_what_lies_open_is_known_by_its_name(files):
    lie(("file", "bank statement.pdf", "Documents/bank statement.pdf"), ("folder", "Downloads", "Downloads"))
    assert "bank statement.pdf" in own.where_he_is() and "Downloads" in own.where_he_is()
    assert "bank statement" in asyncio.run(onscreen.what_is_on_screen(files)).text


def test_only_pages_of_jinn_may_move(files, tmp_path):
    strange = tmp_path / "Downloads" / "x.html"
    strange.parent.mkdir()
    strange.write_text("<title>x</title>")
    made = tmp_path / "Documents" / "Jinn" / "freya" / "index.html"
    assert tools.card(files, made)["made"] and tools.card(files, made)["title"] == "Freya Studio"
    assert "made" not in tools.card(files, strange)


def test_the_brain_brings_the_old_page_without_a_model(files, monkeypatch):
    said = []

    async def go():
        mind = brain.Brain()
        mind.session("t").files.home = files.home

        async def emit(event):
            said.append(event)
            if event.get("show", {}).get("look") if isinstance(event.get("show"), dict) else False:
                lie(("file", "x", "Documents/Jinn/freya-2/index.html"))

        async def ask(*_):
            raise AssertionError("nothing to ask")

        lie()
        await mind.answer("t", "Find the website created by Freya and open it on the screen.", emit, ask)

    asyncio.run(go())
    told = "".join(e.get("text", "") for e in said if e["type"] == "delta")
    assert "Freya Modern Trends" in told and "in front of you now" in told
    assert [e["name"] for e in said if e["type"] == "tool"] == ["show_page"]


def test_a_button_of_its_own_window_is_pressed_and_heard_back(files):
    lie(buttons=["Newest", "Kind", "bKash wallet"])
    assert "Newest" in own.where_he_is()
    with pytest.raises(tools.ToolError, match="no button"):  # “Hide the camera” pressed “Put together” and said Done
        onscreen.press_button(files, "Hide the camera")
    show = onscreen.press_button(files, "Kind").show

    async def press(ok):
        lie(buttons=["Newest", "Kind"])
        import time

        asyncio.get_running_loop().call_later(0.1, lambda: lie(pressed={"name": "Kind", "ok": ok, "at": time.time() * 1000}))
        return await onscreen.seen(show)

    assert asyncio.run(press(True)) == ""
    assert "There is no button" in asyncio.run(press(False))
    lie(small=True)
    with pytest.raises(tools.ToolError, match="small bar"):
        onscreen.press_button(files, "Kind")
