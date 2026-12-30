"""It never says that something is done which is not; it looks for another way, keeps it, and does not repeat a mistake."""

import asyncio
import importlib
import json

import pytest

from jinn import honest
from jinn.brain import Call
from jinn.tools import TOOLS, Files, Result, Tool, ToolError
from test_jinn_brain import home, talk, text_of  # noqa: F401

FIND = importlib.import_module("jinn.honest").find_way  # before the fixture puts a stand-in there


def done(*steps):
    return [("", [c for c, _ in steps], list(steps))]


GOOD, BAD = Result("Clicked “Save”."), Result("Failed: “Save” is not written anywhere on the screen now", ok=False)
MAYBE = Result("Clicked “Save”, but nothing on the screen changed after it, so it probably did nothing. Look at the screen and try it another way, or tell him so honestly.", doubt=True)
CLICK = Call("click_on_screen", {"what": "Save"})


@pytest.mark.parametrize("reply", ["হয়ে গেছে, সেভ করেছি।", "ফাইলটা সেভ করে দিয়েছি।", "Done, I have saved it.", "It is now saved.", "কাজটা সম্পন্ন।", "The file has been successfully saved."])
def test_a_false_done_is_put_right(reply):
    bengali = not reply.isascii()
    more = honest.truth("save it", reply, done((CLICK, BAD)), bengali)
    assert ("কাজটা পুরো হয়নি" in more and "ক্লিক" in more if bengali else "not finished" in more) and "not written anywhere" in more
    assert honest._ADMITS.search(more)


@pytest.mark.parametrize("reply", ["পারিনি, বাটনটা পেলাম না।", "I could not find the button.", "It did not work.", "সেভ করেছি বলতে পারছি না, কিছু বদলায়নি।", "Which button do you mean?", "ঠিক আছে।"])
def test_an_honest_answer_is_left_alone(reply):
    assert honest.truth("save it", reply, done((CLICK, BAD)), True) == ""


def test_what_was_made_good_is_done():
    key = Call("use_shortcut", {"what": "save"})
    assert honest.truth("save it", "Saved, done.", done((CLICK, BAD), (key, Result("Pressed ctrl+s, and it answered."))), False) == ""
    assert honest.truth("save it", "Done.", done((CLICK, GOOD)), False) == ""
    other = Call("current_time", {})
    assert honest.truth("save it", "Saved, done.", done((CLICK, BAD), (other, Result("It is five"))), False)  # another thing that worked proves nothing


def test_what_could_not_be_seen_is_not_called_done():
    more = honest.truth("save it", "সেভ করেছি।", done((CLICK, MAYBE)), True)
    assert "প্রমাণ পাইনি" in more and "nothing on the screen changed" in more and "Look at the screen" not in more


def test_his_no_is_no_failure():
    assert not honest.open_failures(done((CLICK, Result("He said no this time", ok=False, title="Not allowed"))))


def test_what_helped_is_kept_and_told(tmp_path):
    ways = honest.Ways(tmp_path / "w.json")
    key = Call("use_shortcut", {"what": "save"})
    ways.note("save my file now", done((CLICK, BAD), (key, Result("Pressed ctrl+s, and it answered."))))
    again = honest.Ways(tmp_path / "w.json")
    told = again.told("save my file now please")
    assert len(told) == 1 and "What worked: use_shortcut(what: save)" in told[0] and again.told("play a song") == []


def test_the_same_mistake_is_caught_the_third_time(tmp_path):
    ways, call = honest.Ways(tmp_path / "w.json"), Call("run_command", {"command": "apt instal vlc"})
    wrong = Result("Failed: E: Invalid operation instal", ok=False)
    for n in range(2):
        assert ways.caught(call.name, call.arguments) == ""
        ways.note("install vlc", done((call, wrong)), {"cause": "The word is spelled install.", "cause_bn": "", "mistake": "A slip in the command", "try": [], "ways": [{"en": "sudo pacman -S vlc", "bn": ""}], "url": "", "failed": ["run_command"]})
    stop = ways.caught(call.name, {"command": "apt  instal VLC"})
    assert "failed 2 times" in stop and "spelled install" in stop and "pacman" in stop
    ways.note("install vlc", done((call, Result("ok"))))  # it works now after all
    assert ways.caught(call.name, call.arguments) == ""


@pytest.mark.parametrize("why", ["Failed: the network did not answer", "Failed: No other window is open", "Failed: “Save” is not written anywhere on the screen now", "Failed: HTTP 503"])
def test_what_passes_by_itself_is_not_held_against_it(tmp_path, why):
    ways = honest.Ways(tmp_path / "w.json")
    for _ in range(4):
        ways.note("save it", done((CLICK, Result(why, ok=False))))
    assert ways.caught(CLICK.name, CLICK.arguments) == ""


def test_the_same_mistake_with_other_names_is_one_mistake():
    assert honest._kind("“a.txt” does not exist in /home/x/a.txt, line 12") == honest._kind("“b.txt” does not exist in /home/x/b.txt, line 99")


# ── In a real answer ──────────────────────────────────────────────────────


@pytest.fixture
def broken(monkeypatch):
    """Two tools of which only one works."""
    calls = []

    def bad(files, name):
        calls.append(("open_app", name))
        raise ToolError(f"There is no program called {name}")

    def good(files, url, where=""):
        calls.append(("open_website", url))
        return Result("Opened. The window shows it.", title="Opened")

    monkeypatch.setitem(TOOLS, "open_app", Tool("open_app", "Open a program", {"name": "x"}, bad, "Opening"))
    monkeypatch.setitem(TOOLS, "open_website", Tool("open_website", "Open a site", {"url": "x", "where": "(optional)"}, good, "Opening"))
    return calls


WAY = {"cause": "WhatsApp has no program for Linux", "cause_bn": "লিনাক্সে হোয়াটসঅ্যাপের কোনো প্রোগ্রাম নেই", "mistake": "", "url": "https://faq.whatsapp.com", "failed": ["open_app"], "try": [{"tool": "open_website", "with": {"url": "https://web.whatsapp.com"}, "why": "the same in the browser"}], "ways": [{"en": "Open WhatsApp Web", "bn": "হোয়াটসঅ্যাপ ওয়েব খোলা"}, {"en": "Install a wrapper", "bn": "একটা অ্যাপ বসানো"}]}


def finds(monkeypatch, way):
    async def find(asked, work, searched=True):
        return json.loads(json.dumps(way)) if way else None

    monkeypatch.setattr(honest, "find_way", find)


def test_another_way_is_looked_for_tried_and_kept(monkeypatch, tmp_path, home, broken):  # noqa: F811
    finds(monkeypatch, WAY)
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [("open_app", {"name": "whatsapp"}), "It cannot be opened.", ("open_website", {"url": "https://web.whatsapp.com"}), "x"], [], "get me into whatsapp for the family group")
    assert text_of(events) == "It is open." and [c[0] for c in broken] == ["open_app", "open_website"]
    assert "no program for Linux" in models.sent_online[2] and any(e.get("name") == "think_again" for e in events)
    row = honest.WAYS.rows[0]
    assert row["cause"] == WAY["cause"] and row["helped"]["tool"] == "open_website"


def test_when_nothing_helps_he_hears_why_and_what_is_left(monkeypatch, tmp_path, home, broken):  # noqa: F811
    finds(monkeypatch, WAY | {"try": []})
    _, events, _, _ = talk(monkeypatch, tmp_path, home, [("open_app", {"name": "whatsapp"}), "Hm.", "I have opened WhatsApp for you."], [], "get me into whatsapp for the family group")
    said = text_of(events)
    assert "not finished" in said and "WhatsApp has no program for Linux" in said


def test_ways_are_suggested_when_the_brain_forgets_them(monkeypatch, tmp_path, home, broken):  # noqa: F811
    finds(monkeypatch, WAY | {"try": []})
    _, events, _, _ = talk(monkeypatch, tmp_path, home, [("open_app", {"name": "whatsapp"}), "Hm.", "It did not work."], [], "get me into whatsapp for the family group")
    said = text_of(events)
    assert "1) Open WhatsApp Web" in said and "2) Install a wrapper" in said and said.rstrip().endswith("?")


def test_offline_or_with_no_idea_the_plain_truth_remains(monkeypatch, tmp_path, home, broken):  # noqa: F811
    finds(monkeypatch, None)
    _, events, _, _ = talk(monkeypatch, tmp_path, home, [("open_app", {"name": "whatsapp"}), "I have opened it."], [], "get me into whatsapp for the family group")
    said = text_of(events)
    assert "not finished" in said and "There is no program called whatsapp" in said


def test_the_way_is_checked_before_it_is_believed(monkeypatch, broken):
    from jinn import verify

    async def brain(prompt, length):
        assert "never the same call" in prompt
        return json.dumps(WAY | {"try": [{"tool": "open_app", "with": {"name": "WhatsApp"}}, {"tool": "fly", "with": {}}, {"tool": "open_website", "with": {"wrong": "x"}}, *WAY["try"]]}), ""

    monkeypatch.setattr(verify, "brains", lambda: [brain])
    work = done((Call("open_app", {"name": "whatsapp"}), Result("Failed: There is no program called whatsapp", ok=False)))
    way = asyncio.run(FIND("get me into whatsapp", work, searched=False))
    assert [t["tool"] for t in way["try"]] == ["open_website"] and len(way["ways"]) == 2
    assert asyncio.run(FIND("my password is hunter2, log me in", work, searched=False)) is None


def test_one_true_word_does_not_hide_a_false_one(monkeypatch, tmp_path, home, broken):  # noqa: F811
    look = Call("look_at_screen", {})
    work = done((look, Result("Failed: No picture of the screen could be taken", ok=False)))
    assert honest.unfounded("সেভ বাটনে ক্লিক করেছি, কিন্তু স্ক্রিনশট নেওয়া যায়নি।", work) == [("clicked", "ক্লিক")]
    assert "ক্লিক আসলে হয়নি" in honest.truth("সেভ করো", "সেভ বাটনে ক্লিক করেছি, কিন্তু স্ক্রিনশট নেওয়া যায়নি।", work, True)
    assert honest.unfounded("আগেই ক্লিক করেছি।", work) == [] and honest.unfounded("I clicked it.", []) == []
    assert honest.unfounded("I clicked it and it opened.", done((CLICK, GOOD))) == []


def test_it_is_told_before_he_hears_it(monkeypatch, tmp_path, home, broken):  # noqa: F811
    finds(monkeypatch, None)
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [("open_website", {"url": "https://shop.example"}), "I have sent the message.", "The shop is open. I have not sent anything."], [], "go to the shop and then tell them that I am late")
    assert text_of(events) == "The shop is open. I have not sent anything." and "No tool did that" in models.sent_online[2]


def test_a_file_that_is_read_is_not_written_over(home):  # noqa: F811
    from jinn import program

    (home / "Documents").mkdir(exist_ok=True)
    files = Files(home)
    path, ending = program._place(files, "write a python program that adds up the prices in Documents/bills.csv")
    assert path.suffix == ".py" and "bills.csv" not in path.name and program._place(files, "write Documents/sum.py for me")[0].name == "sum.py"
