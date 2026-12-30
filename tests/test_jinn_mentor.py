"""Claude as the master, and the background browsers: off until he wants it, never more than allowed, nothing private."""

import asyncio
import json
import time

import pytest
from test_jinn_brain import home, talk, text_of  # noqa: F401

from jinn import claude_link, mentor, quiet
from jinn.brain import Call
from jinn.deeds import Deeds
from jinn.tools import Result, ToolError


@pytest.fixture(autouse=True)
def alone(monkeypatch, tmp_path):
    monkeypatch.setattr(mentor, "FILE", tmp_path / "mentor.json")
    monkeypatch.setattr(mentor, "PAGE", tmp_path / "mentor.md")
    monkeypatch.setattr(quiet, "HOSTS", tmp_path / "readers.json")


def master(monkeypatch, signed=True, says="yes", most=20):
    asked = []

    async def ask(question, system="", seconds=0):
        asked.append(question)
        return says

    async def state(fresh=False):
        return {"signed": signed}

    monkeypatch.setattr(claude_link, "ask", ask)
    monkeypatch.setattr(claude_link, "state", state)
    monkeypatch.setattr(mentor, "SETTINGS", {"share": True, "mentor_a_day": most})
    mentor.STATE.update(offer=None, steps=[], lesson=None, stuck=[])
    return asked


FAILED = [("", [], [(Call("open_app", {"name": "x"}), Result("Failed: there is no program x", ok=False))])]
WAY = {"cause": "It is a website, not a program.", "explain_bn": "এটা প্রোগ্রাম না, ওয়েবসাইট। তাই সাইট হিসেবে খুলতে হবে", "explain": "It is a website, so open it as one", "steps": [{"tool": "open_website", "with": {"url": "https://x.org"}}], "kind": "opening something that only lives on the web",
       "rule": "When he wants something that only exists as a website, open it with open_website and not as a program.", "rule_bn": "আপনি সাইট চাইলে আমি সাইট হিসেবে খুলব", "same": [{"said": f"open {n}", "steps": [{"tool": "open_website", "with": {"url": f"https://{n}.com"}}]} for n in ("aaa", "bbb", "ccc")], "unlike": ["open Kate"]}  # fmt: skip


def test_without_his_yes_nothing_goes_out(monkeypatch):
    asked = master(monkeypatch)
    said = asyncio.run(mentor.offer("open x", FAILED, None, True))
    assert "ওস্তাদকে" in said and not asked
    assert mentor.match("হ্যাঁ, করো")[1] == {"question": "stuck"} and mentor.match("ok") and not asked
    assert mentor.match("open the browser") is None and mentor.match("হ্যাঁ") is None  # he went on to something else, so a later yes means another thing


@pytest.mark.parametrize("why", ["Failed: wrong password", "he said no this time"])
def test_not_offered_where_only_he_can_help(monkeypatch, why):
    master(monkeypatch)
    assert asyncio.run(mentor.offer("open x", [("", [], [(Call("open_app", {}), Result(why, ok=False))])], None, True)) == ""
    master(monkeypatch, signed=False)
    assert asyncio.run(mentor.offer("open x", FAILED, None, True)) == ""


def test_its_own_ways_come_first(monkeypatch):
    master(monkeypatch)
    assert asyncio.run(mentor.offer("open x", FAILED, {"cause": "c"}, True, others=True)) == ""
    assert "Claude" in asyncio.run(mentor.offer("open x", FAILED, {"cause": "c"}, True, others=True))


def test_never_more_than_allowed_and_nothing_secret(monkeypatch):
    asked = master(monkeypatch, most=5)
    for _ in range(5):
        asyncio.run(mentor._ask("my key is nvapi-abcdefghijklmnopqrstuvwxyz0123456789ABCD", "x"))
    with pytest.raises(ToolError, match="more is not allowed"):
        asyncio.run(mentor._ask("again"))
    assert len(asked) == 5 and mentor.used() == 5 and "abcdefghijklmnop" not in asked[0] and asyncio.run(mentor.offer("open x", FAILED, None, True)) == ""


def test_the_way_is_shown_done_by_jinn_measured_and_learned(monkeypatch, tmp_path, home):  # noqa: F811
    from jinn import apprentice
    from jinn.tools import TOOLS, Tool

    opened, passed = [], []

    def go(files, url):
        opened.append(url)
        return Result("It is open", title="Opened x.org")

    monkeypatch.setitem(TOOLS, "open_website", Tool("open_website", "Open a site", {"url": "the site"}, go, "Opening"))
    asked = master(monkeypatch, says=json.dumps(WAY))
    monkeypatch.setattr(apprentice, "FILE", tmp_path / "taught.json")

    async def examine(lesson):
        passed.append(lesson)
        return lesson | {"exam": {"with": 3, "without": 0, "of": 3, "time": 1}}

    async def points(lesson, of=""):
        return []

    monkeypatch.setattr(apprentice, "examine", examine)
    monkeypatch.setattr(apprentice, "_points", points)
    asyncio.run(mentor.offer("open x", FAILED, None, True))
    _, events, _, _ = talk(monkeypatch, tmp_path, home, [], [], "হ্যাঁ, জিজ্ঞেস করো")
    said = text_of(events)
    assert opened == ["https://x.org"] and "ওস্তাদ বললেন" in said and "এবার হয়েছে" in said and len(asked) == 1 and "there is no program x" in asked[0]
    if not passed:  # the talk of the test ended before the quiet work after it
        mentor.STATE["lesson"] = {"told": WAY, "wish": "open x", "tried": [{"tool": "open_app", "with": {"name": "x"}, "ok": False}], "steps": WAY["steps"]}
        assert "learned from the master" in asyncio.run(mentor.learned())
    assert apprentice.lessons()[0]["by"] == "Claude" and "open x" in mentor.touched()


def test_when_the_masters_way_fails_too_it_says_so(monkeypatch, tmp_path, home):  # noqa: F811
    from jinn.tools import TOOLS, Tool

    monkeypatch.setitem(TOOLS, "open_website", Tool("open_website", "Open a site", {"url": "the site"}, lambda files, url: Result("Failed: the site does not answer", ok=False), "Opening"))
    master(monkeypatch, says=json.dumps(WAY))
    asyncio.run(mentor.offer("open x", FAILED, None, False))
    _, events, _, _ = talk(monkeypatch, tmp_path, home, [], [], "yes, ask")
    assert "not done yet" in text_of(events) and "does not answer" in text_of(events) and mentor.STATE["lesson"]


def test_where_it_helped_is_no_material_for_a_training(monkeypatch, tmp_path):
    book = Deeds(tmp_path / "deeds.jsonl")
    for asked in ("open the downloads folder", "open the pictures folder"):
        book._write({"id": asked, "time": time.time() - 5000, "asked": asked, "good": True, "class": "", "answer": "", "steps": [{"tool": "open_folder", "with": {"folder": "x"}, "ok": True}]})
    master(monkeypatch)
    asyncio.run(mentor._ask("help", "open the pictures folder"))
    assert [e["messages"][0]["content"] for e in book.examples()] == ["open the downloads folder"]


def test_the_days_become_a_page_and_a_plan(monkeypatch):
    rows = [{"asked": f"wish {i}", "time": time.time() - 60, "good": False, "class": "only said", "steps": [], "his": ""} for i in range(4)]
    monkeypatch.setattr(mentor, "_wrong", lambda days=3: rows)
    learn = [{"kind": WAY["kind"], "what_bn": "সাইট চেনা", "how_bn": "নতুন নাম দিয়ে", "rule": WAY["rule"], "same": WAY["same"]}]
    asked = master(monkeypatch, says=json.dumps({"causes": [{"cause": "It speaks before it acts.", "cause_bn": "কাজের আগে কথা বলে", "where": "brain.py", "fix_bn": "আগে কাজ", "lines": [1, 2]}], "learn": learn}))
    from jinn.tools import Files

    result = asyncio.run(mentor.ask_master(Files(), "days"))
    assert "কাজের আগে কথা বলে" in mentor.PAGE.read_text("utf-8") and "সাইট চেনা" in result.text and len(mentor._load()["learn"]) == 1 and len(asked) == 1


@pytest.mark.parametrize(("said", "what"), [("Ask the master why the tab did not close", "Ask"), ("ওস্তাদকে জিজ্ঞেস করো এটা কেন হলো না", "ওস্তাদকে"), ("claude ke jigges koro eta ki", "claude"), ("ওস্তাদকে তোমার ভুলগুলো দেখাও", "days"), ("show the master your mistakes", "days"), ("Open Claude", ""), ("ask me later", ""), ("ok", "")])
def test_his_word_for_it(said, what):
    mentor.STATE["offer"] = None
    got = mentor.match(said)
    assert got[1]["question"].startswith(what) if what else got is None


def test_the_reader_that_could_read_a_site_begins_there(monkeypatch):
    monkeypatch.setattr(quiet, "there", lambda: ["blood", "obscura"])

    async def blood(what, url, *a):
        return "Just a moment… checking your browser"

    async def obscura(what, url, *a):
        return "word " * 200

    monkeypatch.setattr(quiet, "_blood", blood)
    monkeypatch.setattr(quiet, "_obscura", obscura)
    assert quiet.order("a.org") == ["blood", "obscura"]
    assert asyncio.run(quiet.fetch("https://a.org/x")).startswith("word") and quiet.order("a.org") == ["obscura", "blood"] and quiet.order("b.org") == ["blood", "obscura"]


def test_blood_browser_only_after_his_word_and_only_the_right_file(monkeypatch):
    from jinn.tools import Files

    assert quiet.match("install blood browser")[1] == {"do": "install"} and quiet.match("open the browser") is None
    assert "never" in quiet._question(Files())[1] or "closed box" in quiet._question(Files())[1]
    monkeypatch.setitem(quiet._FILES, quiet._kind(), "another")

    class Reply:
        status, content_length = 200, 3

        def __init__(self):
            self.content, self.left = self, [b"abc", b""]

        async def read(self, n=0):
            return self.left.pop(0) if self.left else b""

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a): ...

    class Http(Reply):
        def get(self, url):
            return Reply()

    monkeypatch.setattr(quiet.aiohttp, "ClientSession", lambda **k: Http())
    with pytest.raises(ToolError, match="fingerprint"):
        asyncio.run(quiet.install())
    assert not quiet.BLOOD.exists()
