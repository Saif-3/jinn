"""The small window shows what is really written, tried and wrong."""

import asyncio

import pytest

from jinn import craft, panes, scribe
from jinn.tools import TELL, Files, ToolError

GOOD = '''<name>adder</name><about>Adds</about>
```python
OPTIONS = {}


def add(a, b):
    return a + b


def main(inputs, out, options):
    return str(add(2, 3))


def check():
    assert add(1, 1) == 2
    assert add(2, 3) == 5
    assert add(0, 0) == 0
```'''
BAD = GOOD.replace("return a + b", "return a + c")


def test_only_the_program_is_shown():
    assert scribe.code_in("<think>```python\nno\n```</think>Here:\n```python\na = 1\nb") == "a = 1\nb"
    assert scribe.code_in("```py\na = 1\n```\nand more") == "a = 1" and scribe.code_in("only talk") == "" and scribe.code_in("```python\na = 1\n``") == "a = 1"


@pytest.mark.parametrize("error, line", [("Traceback\n  line 3, in main\n  line 6, in add\nNameError: name 'c' is not defined", 6), ("it cannot be read by Python: line 2: invalid syntax", 2), ("main asks for options['x'], but", 0), ("line 900", 0)])
def test_the_line_at_which_it_stopped(error, line):
    assert scribe.line_of(error, "\n" * 8) == line


def watch(answers):
    """Everything the page gets to see while a program is made."""
    news, left = [], list(answers)

    async def tell(title, **more):
        if "code" in more:
            news.append(more["code"])

    async def brain(talk, tries):
        answer = left.pop(0)
        for i in range(0, len(answer), 50):
            await scribe.pen().piece(answer[i : i + 50])
        return answer

    async def go(tmp):
        TELL.set(tell)
        return await craft.make("add two and three", [], Files(tmp), tmp / "made", brain)

    return news, go


@pytest.fixture
def quick(monkeypatch, tmp_path):
    monkeypatch.setattr(craft, "FOLDER", tmp_path / "tools", raising=False)
    monkeypatch.setattr(scribe, "EVERY", 0)

    async def fine(*a, **k):
        return ""

    async def run(code, kind, *a, **k):
        if "a + c" in code:
            return False, "Traceback:\n  line 5, in add\nNameError: name 'c' is not defined"
        return True, "5"

    monkeypatch.setattr(craft, "_judge", fine), monkeypatch.setattr(craft, "run", run), monkeypatch.setattr(craft, "_learn", lambda *a: None), monkeypatch.setattr(craft, "_keep", lambda *a, **k: "adder"), monkeypatch.setattr(craft, "near", lambda *a: [])
    return tmp_path


def built(news):
    text = ""
    for n in news:
        if "text" in n:
            text = text[: n["at"]] + n["text"]
    return text


def test_a_mistake_and_then_the_end(quick):
    news, go = watch([BAD, GOOD])
    asyncio.run(go(quick))
    states = [n["state"] for n in news]
    assert states.index("writing") < states.index("checking") < states.index("wrong") < len(states) - 1 and states[-1] == "done"
    wrong = next(n for n in news if n["state"] == "wrong")
    assert wrong["line"] == 5 and "never given" in wrong["plain"] and wrong["plain_bn"] and "NameError" in wrong["error"]
    assert "return a + b" in built(news) and news[-1]["said"] == "5" and news[-1]["try"] == 2 and len({n["id"] for n in news}) == 1


def test_a_failure_is_shown_as_one(quick):
    news, go = watch([BAD] * 9)
    with pytest.raises(ToolError):
        asyncio.run(go(quick))
    assert news[-1]["state"] == "failed" and "c" in news[-1]["error"] and not any(n["state"] == "done" for n in news)


def test_nobody_looks_and_nothing_is_sent(quick):
    TELL.set(None)
    assert scribe.begin("x") is scribe.NOBODY


@pytest.mark.parametrize("said, do", [("কোডের জানালাটা সরাও", "down"), ("move the code window away", "down"), ("close the code window", "close")])
def test_he_puts_it_away_by_word(said, do, monkeypatch):
    monkeypatch.setitem(panes.INSIDE, "small", False)
    monkeypatch.setitem(panes.onscreen.STATE, "open", [{"kind": "scribe", "name": "Code"}])
    monkeypatch.setitem(panes.onscreen.STATE, "docked", [])
    found = panes.match(said)
    assert found and found[0] == "windows_inside" and found[1]["do"].startswith(do) and found[1]["window"] == "scribe"
