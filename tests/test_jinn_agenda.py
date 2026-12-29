"""Alarms, timers, reminders and tasks: the time out of his own sentence, kept over a restart, rung, and taken away."""

import asyncio
import json
import time
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from jinn import agenda
from jinn.tools import ToolError

now, day = datetime(2026, 12, 29, 23, 30), datetime(2026, 12, 29, 15, 0)  # a Tuesday

# fmt: off
TIMES = [
    ("in 10 minutes",now,"29 23:40"),("১০ মিনিট পরে",now,"29 23:40"),("আধা ঘণ্টা পর",day,"29 15:30"),("দেড় ঘণ্টা পরে",day,"29 16:30"),("10 minute pore",day,"29 15:10"),("in half an hour",day,"29 15:30"),("in 1 hour and 20 minutes",day,"29 16:20"),("এক ঘণ্টা ২০ মিনিট পর",day,"29 16:20"),
    ("at 7",now,"30 07:00"),("at 7",day,"29 19:00"),("at 7 am",day,"30 07:00"),("7:30 pm",day,"29 19:30"),("tomorrow at 7",day,"30 07:00"),("tomorrow at 3",day,"30 15:00"),("tomorrow morning",day,"30 08:00"),("কাল সকাল ৭টায়",day,"30 07:00"),("কাল সকাল সাড়ে ৭টায়",day,"30 07:30"),("আজ রাত ১০টায়",day,"29 22:00"),("সন্ধ্যা ৬টায়",day,"29 18:00"),("পৌনে ৮টায়",day,"29 19:45"),("রাত ১২টায়",day,"30 00:00"),("দুপুর ২টায়",now,"30 14:00"),("বিকাল পাঁচটায়",day,"29 17:00"),("ভোর ৫টায়",day,"30 05:00"),
    ("kal sokal 7 tay",day,"30 07:00"),("rat 10 tay",day,"29 22:00"),("on Friday at 9",day,"01 09:00"),("শুক্রবার বিকাল ৪টায়",day,"01 16:00"),("on 5 January at 10 am",day,"05 10:00"),("৫ জানুয়ারি সকাল ১০টায়",day,"05 10:00"),("tonight at 9",day,"29 21:00"),("tonight",day,"29 21:00"),("পরশু দুপুর ১টায়",day,"31 13:00"),("noon",day,"30 12:00"),("quarter past 8 pm",day,"29 20:15"),("tomorrow noon",day,"30 12:00"),("কাল দুপুরে",day,"30 13:00"),("at 19:45",day,"29 19:45"),("today at 5",day,"29 17:00"),
    ("every day at 7 am",day,"30 07:00 daily"),("প্রতিদিন সকাল ৬টায়",day,"30 06:00 daily"),("every monday at 9 am",day,"04 09:00 weekly:0"),("প্রতি শুক্রবার দুপুর ১টায়",day,"01 13:00 weekly:4"),("roj rat 11 tay",day,"29 23:00 daily"),("every monday and thursday at 8 pm",day,"31 20:00 weekly:0,3"),
    ("buy 2 apples",day,"None"),("call Rafi",day,"None"),("৫টা ডিম কিনব",day,"None"),("tomorrow",day,"30 09:00"),("রাত আটটায়",day,"29 20:00"),("সকাল ৯ টা ১৫ মিনিটে",day,"30 09:15"),("at 12",day,"30 12:00")
]
# fmt: on


@pytest.fixture(autouse=True)
def book(tmp_path, monkeypatch):
    monkeypatch.setattr(agenda, "AGENDA", agenda.Agenda(tmp_path / "agenda.json"))
    monkeypatch.setattr(agenda, "_context", lambda files: _none(files))
    return agenda.AGENDA


CONTEXT = agenda._context


async def _none(files):
    return "you spoke of: the website of Rafi"


def say(text):
    """What happens at a sentence, without any model."""
    asked = agenda.match(text)
    assert asked, text
    return asyncio.run({"set_reminder": agenda.set_reminder, "agenda": agenda.agenda}[asked[0]](None, **asked[1]))


@pytest.mark.parametrize("text, at, want", TIMES)
def test_reads_the_time(text, at, want):
    found = agenda.when(text, at)
    assert (found.at.strftime("%d %H:%M") + (f" {found.repeat}" if found.repeat else "") if found.at else "None") == want


@pytest.mark.parametrize(
    "text, kind, about",
    [
        ("set an alarm for 7 am", "alarm", ""),
        ("কাল সকাল ৭টায় অ্যালার্ম দাও", "alarm", ""),
        ("remind me to call mom at 8 pm", "reminder", "call mom"),
        ("আমাকে ১০ মিনিট পরে মনে করিয়ে দিও চা নামাতে হবে", "reminder", "চা নামাতে হবে"),
        ("kal sokal 9 tay mone koriye dio bill dite hobe", "reminder", "bill dite hobe"),
        ("remind me in 20 minutes to check the oven", "reminder", "check the oven"),
        ("add buy milk to my to-do list", "task", "buy milk"),
        ("কাজের তালিকায় থিসিস জমা দেওয়া যোগ করো", "task", "থিসিস জমা দেওয়া"),
        ("set a timer for 5 minutes", "timer", ""),
    ],
)
def test_sets_what_he_said(book, text, kind, about):
    say(text)
    (row,) = book.open()
    assert (row["kind"], row["text"]) == (kind, agenda._nfc(about))
    assert row["at"] is None if kind == "task" else row["at"] > time.time()


@pytest.mark.parametrize("text", ["what is an alarm clock", "how do I set an alarm", "make a timer app", "open the clock app", "I am done", "stop", "write a reminder letter to my client", "play 5 songs", "কাল কী করেছি", "make a to-do website"])
def test_leaves_other_things_alone(text):
    assert agenda.match(text) is None


def test_the_answer_says_the_full_time(book):
    say("কাল সকাল ৭টায় অ্যালার্ম দাও")
    bn, en = agenda.SAID[""]
    assert "আগামীকাল সকাল ৭টা" in bn and "tomorrow at 7:00 AM" in en


def test_asks_when_and_takes_the_answer(book):
    say("remind me to drink water")
    assert "when?" in agenda.SAID[""][1] and not book.open()
    say("in 10 minutes")
    (row,) = book.open()
    assert row["text"] == "drink water"


def test_this_becomes_the_thing_itself(book):
    say("remind me about this tomorrow morning")
    (row,) = book.open()
    assert row["text"] == "the website of Rafi" and row["context"]


def test_context_is_what_he_spoke_of_before(monkeypatch):
    class Desk:
        async def windows(self):
            return [SimpleNamespace(front=True, app="x", program="editor", title="report.docx")]

    monkeypatch.setattr("jinn.windows.DESKTOP", Desk())
    told = asyncio.run(CONTEXT(SimpleNamespace(said="fix the site of Rafi\nremind me of this at 5")))
    assert "fix the site of Rafi" in told and "report.docx" in told


def test_is_kept_over_a_restart_and_told_late(book):
    book.add("reminder", "pay the bill", datetime.now() - timedelta(hours=2))
    again = agenda.Agenda(book.file)  # Jinn was off when it was due
    (row,) = again.beat()
    assert row["late"] and again.open()[0]["state"] == "rings"
    assert not again.beat()  # it begins only once


def test_a_broken_file_loses_nothing(book):
    book.add("task", "one", None), book.add("task", "two", None)
    book.file.write_text("{ half")
    assert [r["text"] for r in book.open()] == ["one"]  # as it was before the last change


def test_done_later_and_repeating(book):
    row = book.add("reminder", "medicine", datetime.now() - timedelta(seconds=5), "daily")
    book.beat()
    assert agenda.match("হয়ে গেছে")[1]["do"] == "done"
    say("okay")
    (again,) = book.open()
    assert again["id"] == row["id"] and again["state"] == "waiting" and again["at"] > time.time() + 20 * 3600
    book.add("alarm", "", datetime.now() - timedelta(seconds=5)), book.beat()
    say("later in 10 minutes")
    alarm = next(r for r in book.open() if r["kind"] == "alarm")
    assert alarm["state"] == "waiting" and 500 < alarm["at"] - time.time() < 610


def test_a_repeating_one_that_comes_later_keeps_its_series(book):
    row = book.add("reminder", "medicine", datetime.now() - timedelta(seconds=5), "daily")
    book.beat(), book.later(row["id"], 5)
    assert sorted(bool(r["repeat"]) for r in book.open()) == [False, True]


def test_takes_away_what_he_names(book):
    say("set an alarm for 7 am"), say("remind me to call mom at 8 pm"), say("add buy milk to my to-do list")
    say("cancel the reminder about mom")
    assert [r["kind"] for r in book.open()] == ["alarm", "task"]
    say("অ্যালার্মটা বাতিল করো")
    assert [r["kind"] for r in book.open()] == ["task"]
    say("I have done buy milk")
    assert not book.open()


def test_asks_which_one_and_takes_none(book):
    say("set an alarm for 7 am"), say("set an alarm for 9 am")
    say("cancel the alarm")
    assert len(book.open()) == 2 and "Which one" in agenda.SAID[""][1]
    say("cancel the 9 am alarm")
    (row,) = book.open()
    assert datetime.fromtimestamp(row["at"]).hour == 7
    say("cancel all alarms")
    assert not book.open()


def test_nothing_to_take_away_is_said():
    with pytest.raises(ToolError):
        asyncio.run(agenda.agenda(None, "remove", "the dentist"))


def test_list(book):
    say("what are my reminders")
    assert "no alarm" in agenda.SAID[""][1]
    say("set an alarm for 7 am"), say("add buy milk to my to-do list"), say("আমার কী কী অ্যালার্ম আছে")
    assert agenda.SAID[""][0].startswith("২টা আছে") and "buy milk" in agenda.SAID[""][0]


def test_the_file_is_only_his(book):
    book.add("task", "x", None)
    assert json.loads(book.file.read_text()) and book.file.stat().st_mode & 0o077 == 0


def test_the_desktop_tells_it_when_no_page_does(book, monkeypatch):
    told = []
    monkeypatch.setattr(agenda.machine, "note", lambda title, text: told.append((title, text)))
    monkeypatch.setattr(agenda.door, "knock", lambda wish: told.append(wish["what"]))
    book.add("reminder", "tea", datetime.now() - timedelta(seconds=30))

    async def go():
        task = asyncio.create_task(book.keep())
        await asyncio.sleep(2.4)
        task.cancel()

    asyncio.run(go())
    assert told == ["front", ("Reminder", "tea")]  # once, and not every second


@pytest.mark.parametrize(
    "text, at, event",
    [
        ("my flight is on Friday at 6 pm, remind me 3 hours before", "01 15:00", "01 18:00"),
        ("১ জানুয়ারি আমার মিটিং আছে সকাল ১০টায়, আগের দিন রাতে মনে করিয়ে দিও", "31 21:00", "01 10:00"),
        ("৩০ মিনিট আগে মনে করিয়ে দিও, আজ রাত ৯টায় ক্লাস আছে", "29 20:30", "29 21:00"),
    ],
)
def test_before_the_thing_itself(text, at, event):
    found = agenda.when(text, day)
    assert (found.at.strftime("%d %H:%M"), found.event.strftime("%d %H:%M")) == (at, event)


@pytest.mark.parametrize(
    "text, kind, about",
    [  # said to the real brain on 29 Dec 2026: it answered “I have set it” and had set nothing
        ("I have to be at the bank at 11 tomorrow, don't let me forget", "reminder", "bank"),
        ("ten minutes from now tell me to turn off the stove", "reminder", "turn off the stove"),
        ("take note I must buy a charger", "task", "buy a charger"),
        ("আমার ঘুম ভাঙাইও ভোর পাঁচটায়", "alarm", ""),
        ("kal bikale rafi ke call korte hobe mone rakhish", "reminder", "rafi"),
        ("আমার একটা কাজ লিখে রাখো, ল্যান্ডিং পেজের হেডার ঠিক করা", "task", "হেডার"),
    ],
)
def test_other_ways_to_say_it(book, text, kind, about):
    say(text)
    (row,) = book.open()
    assert row["kind"] == kind and agenda._nfc(about) in row["text"]


@pytest.mark.parametrize("text", ["tell me about the war in 1971", "tell me when the download is done", "remember that my exam is on 5 May", "what do I have on my desktop", "মনে রেখো আমার জন্মদিন ৫ মে"])
def test_is_no_reminder(text):
    assert agenda.match(text) is None


def test_the_list_of_one_day(book):
    say("remind me tomorrow at 9 am to call Rafi"), say("add buy milk to my to-do list")
    say("what do I have to do tomorrow?")
    assert "Rafi" in agenda.SAID[""][1] and "milk" not in agenda.SAID[""][1]
    say("what do I have to do on Friday" if (datetime.now() + timedelta(days=1)).weekday() != 4 else "what do I have to do on Monday")
    assert agenda.SAID[""][1].startswith("Nothing")
    say("I no longer need the reminder about Rafi")
    assert [r["kind"] for r in book.open()] == ["task"]


def test_a_word_for_taking_away_inside_the_reminder_takes_nothing_away(book):
    say("set an alarm for 7 am")
    for text in ("ten minutes from now tell me to turn off the stove", "remind me to cancel the subscription tomorrow", "I have to be at the bank at 11 tomorrow, don't let me forget"):
        say(text)
    assert len(book.open()) == 4
    say("don't remind me about the subscription anymore"), say("stop the alarm")
    assert sorted(r["kind"] for r in book.open()) == ["reminder", "reminder"]


def test_a_name_is_found_in_the_other_script(book):
    say("remind me tomorrow to call rafi"), say("remind me tomorrow to buy milk"), say("রাফির রিমাইন্ডারটা আর লাগবে না")
    assert [r["text"] for r in book.open()] == ["buy milk"]


def test_the_day_of_the_month():
    assert agenda.when("put the rent on my list, due on the 5th", day).at == datetime(2027, 1, 5, 9)
    assert agenda.when("৫ তারিখে ভাড়া দিতে হবে", day).at == datetime(2027, 1, 5, 9)


def test_finishing_one_thing_does_not_tick_another(book):
    say("tomorrow I am meeting the landlord at 4, ping me half an hour earlier")
    asked = agenda.match("I finished the header of the landing page")  # it had ticked the landlord
    assert asked is None and len(book.open()) == 1
    say("add fix the header of the landing page to my to-do list"), say("I finished the header of the landing page")
    assert [r["text"][:14] for r in book.open()] == ["I am meeting t"]
