"""The small Jinn: it goes where he says, steps out of the way of a click, and is not in the picture of the screen."""

import asyncio

import pytest

from jinn import bar, reach, self as own
from jinn.system import door
from jinn.tools import Files, ToolError


@pytest.fixture
def small(monkeypatch):
    knocks = []
    monkeypatch.setitem(own.INSIDE, "small", True)
    monkeypatch.setattr(door, "knock", lambda wish: knocks.append(wish) or True)
    return knocks


@pytest.mark.parametrize(("said", "where"), [
    ("নিচের ডান কোণায় যাও", "bottom right"), ("niche dan konay jao", "bottom right"), ("Go to the top left corner", "top left"), ("উপরে বাম পাশে থাকো", "top left"), ("move to the bottom right", "bottom right"), ("ডান পাশে সরে যাও", "right"), ("bame sore jao", "left"),
    ("jinn, go to the left side", "left"), ("stay at the bottom", "bottom"), ("get out of my way", "aside"), ("সামনে থেকে সরো", "aside"), ("samne theke sore jao", "aside"), ("সরে দাঁড়াও", "aside"), ("you are in the way", "aside"),
    ("ডট হয়ে যাও", "dot"), ("become a dot", "dot"), ("একদম ছোট হয়ে যাও", "dot"), ("ekdom choto hoye jao", "dot"), ("become the bar again", "bar"), ("বার হয়ে যাও", "bar"),
])  # fmt: skip
def test_where_he_sends_it(small, said, where):
    tool, values, _ = bar.match(said)
    assert (tool, values["where"]) == ("small_window", where)
    result = asyncio.run(bar.small_window(Files(), **values))
    assert small == [{"what": "park", "to": where}] and bar.say(result, True) and bar.say(result, False)


@pytest.mark.parametrize("said", ["scroll down", "go down", "নিচে যাও", "what is on the left?", "open the top file", "বামে কী আছে?", "turn right at the corner of the street and then stop", "close the window", "ডান হাত দেখাও", "right", "up"])
def test_what_means_the_page_or_something_else(small, said):
    assert bar.match(said) is None


def test_only_while_it_is_small(monkeypatch):
    monkeypatch.setitem(own.INSIDE, "small", False)
    assert bar.match("get out of my way") is None
    with pytest.raises(ToolError, match="fills the screen"):
        asyncio.run(bar.small_window(Files(), "left"))


def test_it_is_not_in_the_picture_and_comes_back_even_after_a_fault(small, monkeypatch, tmp_path):
    seen = []

    async def picture(shot, only_front):
        seen.append(list(small))
        if len(seen) == 2:
            raise ToolError("no picture")

    monkeypatch.setattr(reach, "_picture", picture)
    asyncio.run(reach._shoot(tmp_path / "a.png", False))
    assert seen[0] == [{"what": "veil", "on": True}] and small[-1] == {"what": "veil", "on": False}
    with pytest.raises(ToolError):
        asyncio.run(reach._shoot(tmp_path / "a.png", False))
    assert small[-1] == {"what": "veil", "on": False}
    small.clear()
    asyncio.run(reach._shoot(tmp_path / "a.png", True))  # only his window in front: the bar is never in that
    assert small == []


def test_the_nearest_place_after_he_dragged_it():
    assert bar.nearest(100, 100, 1920, 1080) == "top left" and bar.nearest(960, 20, 1920, 1080) == "top" and bar.nearest(1900, 1060, 1920, 1080) == "bottom right" and bar.nearest(1900, 540, 1920, 1080) == "right"
    assert bar.nearest(960, 500, 1920, 1080) == "top" and bar.nearest(960, 1000, 1920, 1080) == "bottom"


def test_dragged_by_hand_it_settles_at_the_nearest_corner(small, monkeypatch):
    from types import SimpleNamespace

    from jinn.windows import DESKTOP

    places = iter([(300, 200), (1300, 420), (1480, 430), (1480, 430), (1480, 430), (1480, 430)])

    async def windows():
        x, y = next(places)
        return [SimpleNamespace(app="jinn", title="Jinn bar", x=x, y=y, w=420, h=640)]

    monkeypatch.setattr(DESKTOP, "windows", windows)
    assert asyncio.run(bar.settle([70, 596, 280, 44], [1920, 1080])) == "bottom right"
    assert small == [{"what": "park", "to": "bottom right"}]
