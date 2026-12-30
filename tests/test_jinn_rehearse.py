"""Learning from his own wishes: one brain says them in other ways, another one understands them, and an exam counts."""

import asyncio
import json
import time

import pytest

from jinn import rehearse, school, study, verify


class Book:
    def __init__(self, *rows):
        self._rows = [{"id": str(i), "time": int(time.time()) - 60, "answer": "", "class": "", "seconds": 1, "model": "", **r} for i, r in enumerate(rows)]

    def rows(self, days=60):
        return self._rows


def _good(asked, tool, **given):
    return {"asked": asked, "good": True, "steps": [{"tool": tool, "with": given, "ok": True}]}


@pytest.fixture(autouse=True)
def _place(tmp_path, monkeypatch):
    monkeypatch.setattr(rehearse, "FOLDER", tmp_path)
    monkeypatch.setattr(school, "FOLDER", tmp_path)


def test_only_what_ended_well_with_one_deed_and_is_not_private():
    book = Book(_good("Open the Downloads folder", "open_folder", folder="Downloads"), _good("Open the Downloads folder", "open_folder", folder="Downloads"),
                {"asked": "make it quiet here", "good": False, "steps": [], "solved": {"steps": [{"tool": "set_volume", "with": {"level": "10"}, "ok": True}]}},
                {"asked": "do two things at once", "good": True, "steps": [{"tool": "open_app", "with": {}, "ok": True}, {"tool": "open_folder", "with": {}, "ok": True}]},
                _good("my password is hunter22 keep it", "remember", fact="x"), {"asked": "nothing worked", "good": False, "steps": []})  # fmt: skip
    rows = rehearse.his(deeds=book)
    assert [(r["asked"], r["times"], r["hard"]) for r in rows][:2] == [("make it quiet here", 1, True), ("Open the Downloads folder", 2, False)] and all("password" not in r["asked"] for r in rows)


def _brains(monkeypatch, says, finds):
    async def one(prompt, n):
        return await two(prompt, n)

    async def two(prompt, n):
        if "eight other ways" in prompt:
            return json.dumps(says), "Gemini"
        lines = [line.split(". ", 1) for line in prompt.splitlines() if line[:1].isdigit() and ". " in line]
        assert "what he wanted was" not in prompt  # the second one never sees the answer
        return json.dumps([{"n": int(n), **finds(text)} for n, text in lines]), "Nemotron"

    monkeypatch.setattr(verify, "brains", lambda: [two, one])

    kept = []

    async def add(text, **about):
        kept.append((text, about["tool"]))
        return {}

    monkeypatch.setattr(school.WAYS, "add", add)
    return kept


def test_kept_only_where_both_brains_agree(monkeypatch):
    book = Book(_good("Mute my computer completely for the night", "set_volume", level="mute"))
    kept = _brains(monkeypatch, {"same": ["raat er jonno shob awaz off", "make everything silent till morning", "কম্পিউটার একদম চুপ করিয়ে দাও"], "else": ["make a silent film"]},
                   lambda t: {"tool": "set_volume", "with": {"level": "mute"}} if "silent till" in t or "চুপ" in t else {"tool": "", "with": {}})  # fmt: skip
    said = asyncio.run(rehearse.step(book))
    assert "2 new ways" in said and len(kept) == 2 and all(t == "set_volume" for _, t in kept)
    rows = [json.loads(line) for line in (rehearse.FOLDER / "phrases.jsonl").read_text("utf-8").splitlines()]
    assert {r["text"] for r in rows} == {"make everything silent till morning", rehearse._nfc("কম্পিউটার একদম চুপ করিয়ে দাও")}
    for _ in range(2):
        asyncio.run(rehearse.step(book))
    assert asyncio.run(rehearse.step(book)) == "nothing to rehearse"
    assert rehearse.shown()["wishes"] == 1


def test_wrong_values_are_not_agreement():
    assert not rehearse._values({"folder": "Downloads"}, {"folder": "Pictures"}) and rehearse._values({"folder": "Downloads"}, {"folder": "downloads folder"}) and rehearse._values({}, {})


def test_the_exam_counts_what_needs_no_large_brain(monkeypatch):
    from jinn import chooser

    async def pick(text, count=3):
        return [("set_volume", 0.9)] if "loud" in text else []

    monkeypatch.setattr(chooser, "pick", pick)
    rows = [_good(f"ডাউনলোডস আর {n} পাশাপাশি রাখো", "arrange_windows", windows="x") for n in ("পিকচারস", "ডকুমেন্টস", "মিউজিক")]
    rows += [_good(f"the {n} room is too loud for me", "set_volume", level="30") for n in ("first", "second", "third")] + [_good(f"tell the {n} neighbour something nice", "play_video", what="x") for n in ("first", "second", "third")]
    told = asyncio.run(rehearse.exam(Book(*rows)))
    assert (told["of"], told["quick"], told["layer"], told["right"]) == (9, 3, 3, 6) and not rehearse.due()


def test_learning_goes_on_when_jinn_is_shut():
    import inspect

    from jinn import settings, start

    assert settings.CHOICES["learn_closed"] == (True, False)
    assert "--closed" in inspect.getsource(start._learn_on) and "JINN_STUDY" in inspect.getsource(start._learn_on)
    assert "light" in inspect.signature(study.run).parameters


def test_his_things_come_before_the_school_books(monkeypatch):
    from jinn import insight

    monkeypatch.setattr(rehearse, "due", lambda: False)
    monkeypatch.setattr(insight, "waiting", lambda: [1])

    async def think():
        return "an idea"

    monkeypatch.setattr(insight, "think", think)
    assert "an idea" in asyncio.run(study._for_him({}))


def test_what_to_read_next_comes_from_what_he_does(monkeypatch):
    monkeypatch.setattr(rehearse, "interests", lambda: ["arrange dolphin windows"] * 6)
    monkeypatch.setattr(study, "SETTINGS", {"share": True})

    async def think(prompt, *a, **k):
        assert "dolphin" in prompt
        return '```json\n[{"where": "wikipedia", "query": "Dolphin (file manager)"}, {"where": "github", "query": "kwin scripts tiling"}]```'

    monkeypatch.setattr(study, "think", think)
    record = {"read": {}}
    asyncio.run(study._his_wish(record))
    assert [study._where(w) for w in record["wishes"]] == ["wikipedia:Dolphin (file manager)", "github:kwin scripts tiling"]
