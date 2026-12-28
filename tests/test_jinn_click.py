"""He says where, and Jinn clicks there: the right one of two, and it looks whether anything came of it."""

import asyncio
from types import SimpleNamespace

import pytest
from PIL import Image, ImageDraw

from jinn import reach, sight
from jinn.tools import ToolError

WORDS = [("Save", 900.0, 40.0), ("Save", 100.0, 700.0), ("Files", 100.0, 40.0), ("Save as", 500.0, 400.0)]


@pytest.mark.parametrize(("said", "at"), [("Save at the top right", (900, 40)), ("save on the bottom left of the screen", (100, 700)), ("নিচের বাম কোণার Save", (100, 700)), ("উপরে ডান পাশে Save", (900, 40)), ("Files", (100, 40))])
def test_the_one_he_means_of_two(monkeypatch, said, at):
    monkeypatch.setattr(reach, "_screen", (1000, 800))
    assert reach.find_on_screen(WORDS, said)[1:] == at


def test_nothing_there_is_said(monkeypatch):
    monkeypatch.setattr(reach, "_screen", (1000, 800))
    with pytest.raises(ToolError):
        reach.find_on_screen(WORDS, "Files at the bottom right")


@pytest.mark.parametrize("moves", [True, False])
def test_it_looks_whether_the_click_did_something(monkeypatch, moves):
    image = Image.new("RGB", (1000, 800), "#223344")

    async def words(only_front=False):
        sight.SHOT.update(image=image, words=WORDS, front=False, at=0)
        return WORDS

    async def shot(path, only_front):
        after = image.copy()
        if moves:
            ImageDraw.Draw(after).rectangle((300, 200, 600, 500), fill="white")
        after.save(path)

    async def none(*_, **__):
        return None

    did = []
    monkeypatch.setattr(reach, "read_screen", words)
    monkeypatch.setattr(reach, "_picture", shot)
    monkeypatch.setattr(reach, "work_window", none)
    monkeypatch.setattr(reach, "show_act", none)
    monkeypatch.setattr(reach, "_his_hands_are_still", none)
    monkeypatch.setattr(reach, "hands", lambda: SimpleNamespace(post=did.append))
    result = asyncio.run(reach.click_on_screen(None, "Files"))
    assert [e.kind for e in did if e.kind.startswith("mouse_")][-2:] == ["mouse_down", "mouse_up"]
    assert result.doubt is not moves and ("nothing on the screen changed" in result.text) is not moves


def test_a_small_button_on_a_large_screen_gets_a_second_look(monkeypatch):
    image, asked = Image.new("RGB", (3840, 2160)), []

    async def picture():
        return image, (0, 0)

    async def ask(system, text, part, length=400):
        asked.append(part.size)
        yield '{"found": true, "x": 500, "y": 500, "label": "gear"}' if len(asked) == 1 else '{"found": true, "x": 600, "y": 400, "label": "gear"}'

    monkeypatch.setattr(sight, "picture", picture)
    monkeypatch.setattr(sight, "ask", ask)
    label, x, y = asyncio.run(sight.find("the gear"))
    assert asked == [(3840, 2160), (760, 520)] and (round(x), round(y)) == (1540 + 456, 820 + 208)
