"""The days as a map: every talk stands in it, a whole day can be told, and threads tie the days together."""

import asyncio
import json
import time

import pytest

from jinn import brain, daybook, journal
from jinn.memory import Memory

NOON = time.mktime((*time.localtime()[:3], 12, 0, 0, 0, 0, -1))


def _day(back, *blocks):
    """blocks: (hour, [questions]). One talk a minute."""
    return [{"id": f"{back}{h}{i}", "time": NOON - back * 86400 + (h - 12) * 3600 + i * 60, "question": q, "answer": "Done." if "fail" not in q else "I could not do it.", "brain": "nvidia", "tools": ["open_folder"] if "folder" in q else ["web_search"] if "search" in q else []} for h, qs in blocks for i, q in enumerate(qs)]


@pytest.fixture
def book(tmp_path, monkeypatch):
    monkeypatch.setattr("jinn.memory.DEFAULT_FOLDER", tmp_path)
    monkeypatch.setattr(journal, "JOURNAL", journal.Journal(tmp_path / "log"))
    rows = [*_day(1, (9, ["open the downloads folder", "sort the invoices by month", "invoice of March is missing"]), (15, [f"make the portfolio website {x}" for x in ("darker", "with my photo", "shorter", "faster")]), (22, ["search for flights to Chittagong", "the bus will fail tomorrow"])),
            *_day(2, (11, ["the portfolio website needs a contact page", "add my email there"])), *_day(3, (20, ["play my song", "louder"]))]
    (tmp_path / "turns.jsonl").write_text("".join(json.dumps(r) + "\n" for r in sorted(rows, key=lambda r: r["time"])) + "broken line\n")
    return Memory(tmp_path / "memory").book


def test_every_talk_stands_in_exactly_one_piece(book):
    day = daybook.day_of(NOON - 86400)
    parts = book.pieces(day)
    assert [p["talks"] for p in parts] == [3, 4, 2] and parts[2]["failed"] == 1
    said = book.whole(day)
    assert "9 talks in 3 pieces" in said and "09:00-09:02" in said and "invoice" in said and "portfolio" in said and "Chittagong" in said
    assert (c := book.check())["talks"] == c["in_pieces"] == 13 and c["days"] == 3


def test_a_long_run_of_talks_is_cut_where_the_subject_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(journal, "JOURNAL", journal.Journal(tmp_path / "log"))
    rows = [{"id": str(i), "time": NOON - 86400 + i * 60, "question": f"{'the garden needs tomato plants' if i < 25 else 'python program reads csv table'} number {i}", "answer": "ok", "tools": []} for i in range(50)]
    (tmp_path / "turns.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    parts = daybook.Daybook(tmp_path, tmp_path / "turns.jsonl").pieces(daybook.day_of(NOON - 86400))
    assert [p["talks"] for p in parts] == [25, 25]


def test_a_brain_gives_them_names_and_threads_but_no_number_of_its_own(book):
    async def ask(system, text, length):
        assert "PIECE 1" in text and "invoice" in text
        return {"1": {"title": "Sorting the invoices by month", "title_bn": "মাস ধরে ইনভয়েস সাজানো", "line": "He sorted his invoices; the one of March was missing.", "open": "March invoice missing", "subject": "Invoices", "words": ["ইনভয়েস", "bill", "হিসাব"]},
                "2": {"title": "Making the portfolio website darker", "line": "The portfolio website became darker and shorter.", "open": "", "subject": "Portfolio website", "words": ["পোর্টফোলিও", "ওয়েবসাইট"]},
                "3": {"title": "Flights to Chittagong for 4500 taka", "line": "He looked for flights that cost 4500 taka.", "subject": "Travel", "words": []}}  # nobody spoke of 4500

    told = asyncio.run(book.read(ask))
    assert "Sorting the invoices" in told and "Flights" not in told
    day = daybook.day_of(NOON - 86400)
    said = book.whole(day)
    assert "March invoice missing" in said and "Chittagong" in said  # the piece without a name is told in his own words
    assert "ইনভয়েস সাজানো" in book.whole(day, bengali=True)
    assert book.near("হিসাব কোথায় গেল")[0][2]["title"].startswith("Sorting")  # by a word that he never said that day

    async def older(system, text, length):
        assert "portfolio website" in system  # the thread that exists is offered again
        return {"1": {"title": "A contact page for the portfolio website", "line": "He wanted a contact page with his email.", "subject": "portfolio website", "words": []}}

    while asyncio.run(book.read(older)):
        if len(book.subjects().get("portfolio website", [])) == 2:
            break
    assert len(book.subjects()["portfolio website"]) == 2


@pytest.mark.parametrize(("said", "back"), [
    ("গতকাল আমরা কী কী করেছিলাম?", {1}), ("gotokal ki ki korsilam", {1}), ("what did we do yesterday?", {1}), ("tar ager din ki korechilam?", {2}), ("porshu ki korsilam amra", {2}), ("পরশু কী কী করেছি বলো", {2}), ("tell me everything we did the day before yesterday", {2}),
    ("kalke ki korlam", {1}), ("কালকে কী করেছিলাম?", {1}), ("3 din age ki korechilam", {3}), ("what did we talk about 2 days ago?", {2}), ("last night what did I ask you?", {1}), ("what did we do in the last 3 days?", {1, 2, 3}),
    ("কালকে কী করব?", set()), ("kalke ki korbo?", set()), ("what will we do tomorrow?", set()), ("open yesterday's file", set()), ("play a song", set()), ("আজকের আবহাওয়া কেমন?", set()),
])  # fmt: skip
def test_which_days_he_means(said, back):
    assert daybook.asks_day(said) == {daybook.day_of(NOON - b * 86400) for b in back}, said


def test_asked_for_a_day_the_brain_gets_all_of_it(book, monkeypatch):
    memory = Memory(book.folder)
    text = memory.search("গতকাল আমরা কী কী করেছিলাম?")[1]
    assert "9 talks in 3 pieces" in text and all(w in text for w in ("invoice", "portfolio", "Chittagong"))
    two = memory.search("what did we do in the last 2 days?")[1]
    assert "9 talks in 3 pieces" in two and "2 talks in 1 pieces" in two
    near = memory.search("what did I say about the invoice yesterday?")[1]
    assert "Closest to his words" in near and "“invoice of March is missing”" in near
    assert "nothing was talked" in memory.search("what did we do 9 days ago?")[1]
    late = book.lately()
    assert late.startswith("Yesterday: 09:00") and "The day before yesterday: 11:00" in late


def test_the_brain_knows_the_last_days_in_every_talk(book, monkeypatch, tmp_path):
    from test_jinn_brain import talk

    monkeypatch.setattr(brain, "MEMORY", Memory(book.folder))
    (tmp_path / "home2").mkdir()
    models, *_ = talk(monkeypatch, tmp_path, tmp_path / "home2", ["Hello."], [], "hello there my friend")
    sent = json.dumps(models.sent_online[-1], ensure_ascii=False) if hasattr(models, "sent_online") else ""
    assert "What you two did lately" in sent and "Yesterday: 09:00" in sent
