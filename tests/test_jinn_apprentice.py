"""What he taught once is understood for the whole kind of work (30 Dec 2026)."""

import asyncio
import json
import time

import numpy as np
import pytest

from jinn import apprentice, brain, honest, knowledge, verify, words
from jinn.tools import Result
from test_jinn_brain import home, talk, text_of  # noqa: F401

STEP = lambda tool, **w: {"tool": tool, "with": w, "ok": True}  # noqa: E731


def row(he, steps=(), good=None, his="", ago=60):
    return {"time": int(time.time()) - ago, "he": he, "steps": list(steps), "good": good, "class": "he objected" if good is False else "", "his": his, "home": None}


EVENING = [
    row("Arrange the Downloads and Documents windows side by side.", [STEP("use_shortcut", what="window left"), STEP("use_shortcut", what="window right")], False, "শুধু ডকুমেন্টস দুই পাশে গেছে", 300),
    row("Downloads on the left and Documents on the right side.", [STEP("arrange_windows", windows="Downloads; Documents", places="left; right")], True, ago=200),
]
OLD = 3 * 86400  # a piece of work from three days ago teaches too
BOOK = [{**r, "asked": r["he"], "time": r["time"] - OLD} for r in EVENING]
SAME = [{"said": f"put {a} and {b} side by side", "steps": [{"tool": "arrange_windows", "with": {"windows": f"{a}; {b}", "places": "left; right"}}]} for a, b in (("Kate", "Gimp"), ("Brave", "Edith"), ("Music", "Pictures"), ("VLC", "Konsole"))]
MADE = {"kind": "two windows side by side", "rule": "When he wants windows side by side, call arrange_windows once with all names.", "rule_bn": "আপনি পাশাপাশি চাইলে আমি arrange_windows দিয়ে সাজাব", "why": "shortcuts move one window", "steps": [{"tool": "arrange_windows", "with": {"windows": "<names>", "places": "left; right"}}], "same": SAME, "unlike": ["sort the files"]}


@pytest.fixture(autouse=True)
def alone(monkeypatch, tmp_path):
    monkeypatch.setattr(apprentice, "FILE", tmp_path / "taught.json")
    apprentice.STATE.update(used=([], 0.0), tried={})

    async def embed(texts, question=False):
        return np.array([[1.0, 0.0] if "side" in t or "পাশ" in t else [0.0, 1.0] for t in texts], np.float32)

    monkeypatch.setattr(knowledge, "embed", embed)


def brains(monkeypatch, made=MADE, with_lesson=True):
    asked = []

    async def answer(brain, ask, most=0, **_):
        asked.append(ask)
        if "true record" in ask:
            return json.dumps(made), "One"
        good = with_lesson if "he has taught" in ask else False
        return json.dumps([{"n": i, "steps": s["steps"] if good else [{"tool": "use_shortcut", "with": {"what": "window left"}}]} for i, s in enumerate(SAME, 1)]), "Two"

    async def _one(*_): ...
    async def _two(*_): ...
    monkeypatch.setattr(verify, "brains", lambda: [_one, _two])
    monkeypatch.setattr(verify, "_asked", answer)
    return asked


def test_a_lesson_needs_a_mistake_and_then_a_success():
    assert apprentice.ripe(EVENING) == ([0], 1)
    assert apprentice.ripe(EVENING[:1]) is None and apprentice.ripe(EVENING[1:]) is None
    assert apprentice.ripe([*EVENING, row("না, হয়নি, ভুল করেছো")]) is None  # he was not content after all


def test_the_whole_kind_is_learned_and_not_the_example(monkeypatch):
    brains(monkeypatch)
    monkeypatch.setattr(apprentice.DEEDS, "rows", lambda days=60: BOOK)
    monkeypatch.setattr(apprentice.JOURNAL, "events", lambda hours=0: [])
    said = asyncio.run(apprentice.step())
    assert "4 of 4" in said and "without it 0" in said
    found = asyncio.run(apprentice.like("have Telegram and Spotify side by side", {"arrange_windows"}))
    assert found and found[0][0] >= apprentice.SURE and "arrange_windows" in apprentice.told(found, False)[0]
    assert apprentice.goes_wrong(found, "use_shortcut") and not apprentice.goes_wrong(found, "arrange_windows")
    assert apprentice.told(asyncio.run(apprentice.like("what is the weather", {"weather"})), False) == []
    apprentice.STATE["tried"] = {}
    assert asyncio.run(apprentice.step()) == ""  # one piece of work teaches once, also after a new start


def test_a_lesson_that_does_not_help_is_not_kept(monkeypatch):
    brains(monkeypatch, with_lesson=False)
    monkeypatch.setattr(apprentice.DEEDS, "rows", lambda days=60: BOOK)
    monkeypatch.setattr(apprentice.JOURNAL, "events", lambda hours=0: [])
    assert "did not pass" in asyncio.run(apprentice.step()) and apprentice.lessons() == []


def test_nothing_is_learned_that_the_record_does_not_show(monkeypatch):
    brains(monkeypatch, MADE | {"steps": [{"tool": "close_front", "with": {}}]})
    assert asyncio.run(apprentice.make(EVENING)) is None
    gaps = [{"said": "ekta note likho ...", "steps": SAME[0]["steps"]}, {"said": "open it", "steps": [{"tool": "arrange_windows", "with": {"windows": "<names>"}}]}]
    brains(monkeypatch, MADE | {"same": gaps * 3})
    assert asyncio.run(apprentice.make(EVENING)) is None


def test_he_hears_how_it_was_understood_and_his_no_weighs(monkeypatch):
    brains(monkeypatch)
    monkeypatch.setattr(apprentice, "record", lambda *_: EVENING)
    lesson = asyncio.run(apprentice.from_his_word("এভাবে পাশাপাশি রাখবে, শিখে নাও"))
    assert "arrange_windows" not in apprentice.say(lesson, True) and "ঠিক বুঝেছি?" in apprentice.say(lesson, True)
    apprentice.told(asyncio.run(apprentice.like("side by side please", {"arrange_windows"})), True)
    apprentice.counted(False)
    assert apprentice.lessons()[0]["bad"] == 2 and asyncio.run(apprentice.like("side by side please")) == []


def test_said_and_not_done():
    assert honest.idle("Done. The note is saved in Documents/Notes.", []) and honest.idle("দুটো পাশাপাশি বসিয়ে দিচ্ছি।", []) and honest.idle("ভিএলসি ডান দিকে আর কেরাইট বাঁ দিকেই রাখলাম।", []) and not honest.idle("বুঝেছি। আমি আপনার সাথে আছি।", []) and honest.idle("আপনার CV খুঁজে পাইনি।", [])
    assert not honest.idle("আগে ফাইলটা সেভ করেছি।", []) and not honest.idle("Which one do you want me to open?", [])
    found = [(None, "", [(type("Call", (), {"name": "find_files"})(), Result("Documents/cv.docx"))])]
    assert honest.unfounded("খুলেছি।", found) == [("opened", "খোলা")] and honest.unfounded("cv.docx পেয়েছি।", found) == []
    assert not honest.idle("Done.", [(None, "", [(object(), Result("ok"))])])
    assert honest.wants("ekta note likho, kal chuti", None) and not honest.wants("তুমি কেমন আছো", None) and not honest.wants("hi", [("talk", 0.9)])


def test_bangla_in_a_neighbours_letters_comes_back():
    assert words.own_letters({"w": "ਡੈਸਕਟਪ; x"}, "ডেস্কটপ এবং x রাখো") == {"w": "ডেস্কটপ; x"}
    assert words.own_letters("डेस्कटॉप", "मुझे डेस्कटॉप") == "डेस्कटॉप" and words.bones("রিপোর্ট") == words.bones("report")



def test_what_was_only_said_is_really_done(monkeypatch, tmp_path, home):  # noqa: F811
    note = {"file": "Documents/Notes/2026-12-30 car.md", "content": "new tyres"}
    _, events, _, _ = talk(monkeypatch, tmp_path, home, ["Done. The note is saved in Documents/Notes.", ("write_file", note), "The note is in Documents/Notes."], [], "write me a note that the car needs new tyres")
    assert (home / note["file"]).read_text().strip() == "new tyres" and "Done. The note is saved in Documents/Notes." not in text_of(events)


def test_and_when_it_still_only_says_so_he_is_told(monkeypatch, tmp_path, home):  # noqa: F811
    _, events, _, _ = talk(monkeypatch, tmp_path, home, ["Done. The note is saved.", "Done. The note is saved."], [], "write me a note that the car needs new tyres")
    assert "nothing was done just now" in text_of(events)


def test_the_small_brain_only_fills_in_the_form(monkeypatch, tmp_path, home):  # noqa: F811
    async def fill(text, name, model, extra):
        extra["filled"] = True
        return brain.Call(name, {"file": "Documents/Notes/car.md", "content": "new tyres"})

    monkeypatch.setattr(brain, "_fill", fill)
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [], ["write_file"], "write me a note that the car needs new tyres", offline=True)
    assert (home / "Documents/Notes/car.md").exists() and text_of(events).startswith("Done") and len(models.sent_local) == 1
