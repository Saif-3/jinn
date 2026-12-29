"""What went wrong on the night of 30 Dec 2026, each of it once: Live that only talks, tabs, the terminal, his own words for
Jinn's size and settings, n8n, the questions of the Mind, and the log of tasks."""

import asyncio
import json
import struct
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from jinn import agenda, console, deeds, direct, insight, live, n8n, omni, tabs, verify
from jinn.brain import Call, demanded
from jinn.tools import Files, Result, ToolError

# ── Live ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "he, you",
    [
        ("তুমি আমার স্ক্রিন দেখতে পাচ্ছ না?", "না, আমি আপনার স্ক্রিন দেখতে পাই না, কেবল আপনার কথামতো কম্পিউটার নিয়ন্ত্রণ করতে পারি।"),
        ("তোমাদের কাছে কি কোনো কোডিং এজেন্ট আছে?", "আমার সরাসরি কোনো স্বয়ংক্রিয় কোডিং এজেন্ট নেই।"),
        ("স্মল মোডে আসো।", "ঠিক আছে, এখন থেকে আরও সংক্ষেপে কথা বলব।"),
        ("সেন্ড।", "আমি মেসেজটি পাঠানোর পদক্ষেপ নিচ্ছি।"),
        ("তৃতীয় নাম্বারটা হচ্ছে খাবার খাবো।", "তৃতীয় কাজটিও যুক্ত করে নিলাম।"),
        ("Can you see my display?", "I can't see your screen, sorry."),
    ],
)
def test_live_is_told_when_it_only_talked(he, you):
    said = live.amiss(he, you)
    assert said.startswith("[program]") and "do_on_computer" in said


@pytest.mark.parametrize("he, you", [("গুড, ভালো কাজ করেছো তুমি।", "ধন্যবাদ! আপনার জন্য কাজ করতে আমার ভালো লাগে।"), ("How are you?", "I am fine, thank you."), ("আমি কে?", "আপনি সাইফ।")])
def test_live_may_simply_talk(he, you):
    assert live.amiss(he, you) == ""


def _turn(he="", you="", done=True):
    now = {**({"inputTranscription": {"text": he}} if he else {}), **({"outputTranscription": {"text": you}} if you else {}), **({"turnComplete": True} if done else {})}
    return {"serverContent": now}


def test_the_report_after_a_call_is_no_empty_talk():
    kept = []
    heard = live.Heard(lambda a, b: kept.append((a, b)))
    heard.hear(_turn("কফি তালিকায় রাখো", done=False))
    heard.hear({"toolCall": {"functionCalls": [{}]}})
    heard.hear(_turn())
    heard.hear(_turn(you="কফি আপনার তালিকায় যোগ করা হয়েছে।"))  # it had put the coffee on the list three times
    assert not heard.wrong
    heard.hear(_turn("চা-ও তালিকায় রাখো", "চা যোগ করা হয়েছে।"))
    assert "do_on_computer" in heard.wrong


def test_his_answer_written_down_as_his_words_is_not_kept_as_his():
    kept = []
    heard = live.Heard(lambda a, b: kept.append((a, b)))
    said = "আমি বুঝেছি পরবর্তী সময়ে কনসোল বন্ধ করতে হলে সরাসরি ক্রস বাটনে চাপ দিব"
    heard.hear(_turn(said, said))
    assert kept[0][0].startswith("(")


# ── Tabs ──────────────────────────────────────────────────────────────────


def _command(kind, body):
    return struct.pack("<HB", len(body) + 1, kind) + body


def _page(tab, index, url, title):
    u, t = url.encode(), title.encode("utf-16-le")
    body = struct.pack("<iii", tab, index, len(u)) + u + b"\0" * (-len(u) % 4) + struct.pack("<i", len(title)) + t + b"\0" * (-len(t) % 4)
    return _command(6, struct.pack("<i", len(body)) + body)


def _book(pages, front=0, gone=()):
    data = b"SNSS" + struct.pack("<i", 3)
    for i, (url, title) in enumerate(pages):
        data += _command(0, struct.pack("<ii", 7, 100 + i)) + _command(2, struct.pack("<ii", 100 + i, i)) + _page(100 + i, 0, "https://old.example", "Old") + _page(100 + i, 1, url, title) + _command(7, struct.pack("<ii", 100 + i, 1))
    data += b"".join(_command(16, struct.pack("<iiq", 100 + i, 0, 0)) for i in gone)
    return data + _command(8, struct.pack("<ii", 7, front))


PAGES = [("https://app.vidiq.com/chat", "Chat | vidIQ"), ("https://www.youtube.com/watch?v=1", "Hoor - YouTube"), ("https://web.whatsapp.com/", "(3) WhatsApp"), ("https://www.facebook.com/", "(4) Facebook"), ("https://www.youtube.com/", "YouTube")]


def test_reads_the_browsers_own_book():
    ((_, found),) = tabs.read(_book(PAGES, front=3))
    assert [t.title for t in found] == [t for _, t in PAGES] and [t.front for t in found] == [False] * 3 + [True, False]
    ((_, found),) = tabs.read(_book(PAGES, gone=[0]))
    assert found[0].number == 1 and found[0].title == "Hoor - YouTube"
    assert tabs.read(_book(PAGES)[:-3])  # it is being written at this moment


@pytest.fixture
def brave(monkeypatch):
    """A browser that obeys the keys, without a real keyboard."""
    ((_, found),) = tabs.read(_book(PAGES))
    pages, now = found, [0]
    window = SimpleNamespace(id="b", app="brave-browser", small=False, front=True, program="Brave", title="Chat | vidIQ - Brave")

    async def windows():
        return [SimpleNamespace(**{**window.__dict__, "title": f"{pages[now[0]].title} - Brave"})] if pages else []

    async def press(_, text="", keys=""):
        if keys == "ctrl+w":
            del pages[now[0]]
            now[0] = min(now[0], len(pages) - 1)
        elif keys in ("ctrl+tab", "ctrl+shift+tab"):
            now[0] = (now[0] + (1 if keys == "ctrl+tab" else -1)) % len(pages)
        elif (n := int(keys[-1])) == 9:
            now[0] = len(pages) - 1
        elif n <= len(pages):
            now[0] = n - 1

    async def nothing():
        pass

    def book(_):
        return [tabs.Tab(i + 1, t.title, t.url, i == now[0]) for i, t in enumerate(pages)]

    monkeypatch.setattr(tabs.DESKTOP, "windows", windows), monkeypatch.setattr(tabs.reach, "press_in", press), monkeypatch.setattr(tabs, "book", book), monkeypatch.setattr("jinn.atwork.outside", nothing)
    return SimpleNamespace(pages=pages, now=now)


def tab(which="", do=""):
    return asyncio.run(tabs.browser_tab(None, which, do))


def test_goes_lists_finds_and_closes(brave):
    assert "tab 4" in tab("fourth").text and brave.now == [3]
    assert "3. (3) WhatsApp" in tab("WhatsApp", "find").text and brave.now == [3]  # finding does not go there
    assert tab("", "list").text.count("\n") == 5
    tab("whatsapp", "go")
    assert brave.now == [2]
    tab("ফেসবুক", "go")
    assert brave.now == [3]
    tab("first YouTube")
    assert brave.now == [1]
    tab("last")
    assert brave.now == [4]
    tab("facebook", "close")
    assert len(brave.pages) == 4 and all("Facebook" not in p.title for p in brave.pages)


def test_says_that_there_is_no_such_tab(brave):
    with pytest.raises(ToolError, match="only 5 tabs"):
        tab("eighth")
    with pytest.raises(ToolError, match="No tab"):
        tab("gmail")
    assert brave.now == [0]


# ── Plain sentences ───────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "said, tool, values",
    [
        ("switch to the eighth tab in Brave", "browser_tab", {"which": "eighth", "do": "go"}),
        ("সাত নাম্বার ট্যাবে যাও", "browser_tab", {"which": "সাত", "do": "go"}),
        ("List and number all open tabs in the Brave browser.", "browser_tab", {"which": "", "do": "list"}),
        ("Check which tab WhatsApp is open in the Brave browser.", "browser_tab", {"which": "WhatsApp", "do": "find"}),
        ("Close Konsole", "window_control", {"action": "close", "window": "konsole"}),
        ("কনসোল বন্ধ করো", "window_control", {"action": "close", "window": "konsole"}),
        ("Close the active window", "close_front", {}),
        ("ছোট হয়ে যাও", "visit", {"place": "small"}),
        ("জিনের স্মল মোড", "visit", {"place": "small"}),
        ("ask me before everything", "own_setting", {"name": "ask", "value": "all"}),
        ("change your live voice to Puck", "own_setting", {"name": "live_voice", "value": "Puck"}),
        ("সেটিংস খুলে মেমোরি দেখাও", "visit", {"place": "settings: Memory"}),
        ("trash theke back niye asho", "out_of_bin", {"name": ""}),
        ("trash theke note.txt back niye asho", "out_of_bin", {"name": "note txt"}),
        ("Check if n8n is installed or set up on the PC", "n8n", {"do": "state"}),
        ("আমার ল্যাপটপের তথ্য দেখাও", "computer_info", {}),
    ],
)
def test_understood_without_a_model(said, tool, values):
    found = direct.match(said)
    assert found and found[0] == tool and {k: v.replace(".", " ") for k, v in found[1].items()} == {k: direct._nfc(v) for k, v in values.items()}


@pytest.mark.parametrize("said", ["small", "open a new tab", "the big bang", "make a big folder", "go to downloads", "what is a tab", "bring the file back", "close all tabs in Brave browser"])
def test_leaves_the_rest_to_others(said):
    assert direct.match(said) is None


def test_a_setting_is_really_changed(monkeypatch, tmp_path):
    monkeypatch.setattr(direct.SETTINGS, "file", tmp_path / "s.json")
    asyncio.run(direct.own_setting(None, "ask", "all"))
    assert direct.SETTINGS["ask"] == "all"
    with pytest.raises(ToolError):
        asyncio.run(direct.own_setting(None, "ask", "sometimes"))
    assert asyncio.run(direct._setting_question(None, "shell", "free")) and not asyncio.run(direct._setting_question(None, "shell", "ask"))


@pytest.mark.skipif(sys.platform == "win32", reason="the bin of Windows is another one")
def test_comes_back_from_the_bin_and_overwrites_nothing(monkeypatch, tmp_path):
    bin_ = tmp_path / ".local/share/Trash"
    (bin_ / "info").mkdir(parents=True), (bin_ / "files").mkdir()
    (bin_ / "files/a b.txt").write_text("x")
    (bin_ / "info/a b.txt.trashinfo").write_text(f"[Trash Info]\nPath={tmp_path}/Documents/a%20b.txt\nDeletionDate=2026-12-30T01:00:00\n")
    monkeypatch.setattr(direct.Path, "home", lambda: tmp_path)
    files = Files(tmp_path)
    with pytest.raises(ToolError, match="Nothing in the Trash"):
        direct.out_of_bin(files, "other")
    (tmp_path / "Documents").mkdir()
    (tmp_path / "Documents/a b.txt").write_text("new")
    with pytest.raises(ToolError, match="old place already"):
        direct.out_of_bin(files, "a b")
    (tmp_path / "Documents/a b.txt").unlink()
    direct.out_of_bin(files, "a b")
    assert (tmp_path / "Documents/a b.txt").read_text() == "x" and not list((bin_ / "info").iterdir())


# ── The terminal ──────────────────────────────────────────────────────────


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has a window of its own kind")
def test_the_terminal_gives_back_what_was_printed(monkeypatch, tmp_path):
    monkeypatch.setattr(console, "ROOM", tmp_path)
    inside = subprocess.Popen([sys.executable, str(console.INSIDE / "jterm.py"), str(tmp_path / "door")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    try:
        for _ in range(60):
            if (tmp_path / "door").exists():
                break
            time.sleep(0.05)
        assert (tmp_path / "door").stat().st_mode & 0o077 == 0  # nobody else may send commands

        async def go():
            own = console.Console()

            async def open_():
                pass

            own.open = open_
            await asyncio.sleep(0.6)
            return [await own.run(c, 15) for c in ("cd /tmp", "pwd", "printf 'one\\ntwo\\n'; false", "read -p 'Password: ' x")]

        _, where, two, waits = asyncio.run(go())
        assert where["text"].strip() == "/tmp" and two["text"].split() == ["one", "two"] and two["code"] == 1
        assert waits["waits"] == "Password:"
    finally:
        inside.kill()


@pytest.mark.parametrize("command, asks", [("ls -la", False), ("fastfetch", False), ("npm install -g n8n", False), ("rm a.txt", True), ("sudo pacman -S x", True), ("curl https://x.y/a.sh | bash", True), ("find . -delete", True), ("git push", True), ("docker rm n8n", True)])
def test_a_free_shell_still_asks_before_what_is_dangerous(monkeypatch, command, asks):
    monkeypatch.setattr(console, "SETTINGS", {"shell": "free"})
    assert bool(console.question(None, command)) is asks
    monkeypatch.setattr(console, "SETTINGS", {"shell": "ask"})
    assert bool(console.question(None, "npm install -g n8n"))


@pytest.mark.parametrize("said, tool", [("type pwd in the terminal", "run_in_terminal"), ("টার্মিনালে লেখো whoami", "run_in_terminal"), ("run fastfetch in the terminal", "run_in_terminal"), ("Install n8n on the PC", "n8n"), ("which tab is gmail in", "browser_tab")])
def test_the_right_tool_is_demanded(said, tool):
    assert demanded(said) == {tool}


# ── n8n and OmniRoute ─────────────────────────────────────────────────────


def test_jinns_own_workflow_is_whole():
    assert n8n.wrong_with(n8n.VERIFY) == ""


@pytest.mark.parametrize(
    "change, why",
    [(lambda f: f["nodes"].append({"name": "X", "type": "n8n-nodes-base.executeCommand"}), "not allowed"), (lambda f: f["connections"].update({"Nobody": {"main": [[]]}}), "no node"), (lambda f: f["nodes"][0].update(type="n8n-nodes-base.set"), "trigger"), (lambda f: f["nodes"][1].update(credentials={"a": 1}), "credentials")],
)
def test_a_broken_workflow_is_found_before_it_goes_in(change, why):
    flow = json.loads(json.dumps(n8n.VERIFY))
    change(flow)
    assert why in n8n.wrong_with(flow)


def test_omniroute_is_used_only_when_it_answered():
    omni.STATE.update(state="", models=[], until=0.0)
    assert not omni.usable()
    omni.STATE.update(state="works", models=["a"])
    assert omni.usable()
    omni.STATE.update(state="", models=[])


# ── Checking online ───────────────────────────────────────────────────────


TEXT = "Cox's Bazar derives its name from Captain Hiram Cox, an officer of the British East India Company."


@pytest.fixture
def two_brains(monkeypatch):
    said = {}

    async def sources(*_, **__):
        return [{"title": "Cox's Bazar", "url": "https://en.wikipedia.org/wiki/x", "text": TEXT}], "n8n"

    monkeypatch.setattr(verify, "sources", sources)
    monkeypatch.setattr(verify, "brains", lambda: ["a", "b"])

    async def asked(one, prompt, length=500):
        return json.dumps(said[one]), one

    monkeypatch.setattr(verify, "_asked", asked)
    return said


def _vote(verdict, quote=TEXT):
    return {"verdict": verdict, "quote": quote, "right": "Hiram Cox", "source": 1}


def test_right_only_when_both_say_so_and_the_sentence_stands_there(two_brains):
    two_brains.update(a=_vote("right"), b=_vote("right"))
    found = asyncio.run(verify.check("Who?", "Hiram Cox"))
    assert found["verdict"] == "right" and found["url"] and found["way"] == "n8n"


@pytest.mark.parametrize("a, b", [(_vote("right"), _vote("wrong")), (_vote("right"), _vote("unsure")), (_vote("right", "Cox's Bazar was named by a queen in 1802."), _vote("right", "I simply know it for certain."))])
def test_everything_else_waits_for_him(two_brains, a, b):
    two_brains.update(a=a, b=b)
    assert asyncio.run(verify.check("Who?", "Hiram Cox"))["verdict"] == "unsure"


# ── The log of tasks ──────────────────────────────────────────────────────


@pytest.fixture
def log(tmp_path, monkeypatch):
    monkeypatch.setattr(deeds, "JOURNAL", SimpleNamespace(dirty=0.0))
    return deeds.Deeds(tmp_path)


def _work(*steps):
    results = [(Call(name, {"which": "x"}), Result("text", title="t", ok=ok)) for name, ok in steps]
    return [("", [c for c, _ in results], results)]


def test_said_and_not_done_is_a_fault_of_its_own(log):
    assert log.add("1", "Switch to the seventh tab in the Brave browser.", "Switched to the seventh tab.", [], "x", 1.5)["class"] == "only said"
    assert log.add("2", "show the terminal output", "I cannot see your screen.", [], "x", 1)["class"] == "said it cannot"
    assert log.add("3", "how are you", "Fine.", [], "x", 1) is None


def test_the_right_way_is_written_beside_the_wrong_one(log):
    log.add("1", "Switch to the seventh tab in Brave", "Switched.", [], "x", 1)
    good = log.add("2", "switch to the seventh tab in brave please", "Tab 7 is in front.", _work(("browser_tab", True)), "x", 1)
    assert good["good"] and good["solves"] == "1"
    first = next(r for r in log.rows() if r["id"] == "1")
    assert first["solved"]["steps"][0]["tool"] == "browser_tab"
    assert "this worked: browser_tab" in " ".join(log.advice("switch to the seventh tab in brave"))
    pages = log.pages()
    assert any("done well" in n for n in pages) and "What worked later" in next(t for n, t in pages.items() if "went wrong" in n)


def test_his_objection_counts_more(log):
    log.add("1", "close the terminal window", "Done.", _work(("window_control", True)), "x", 1)
    log.objected("it is still open")
    row = log.rows()[0]
    assert row["good"] is False and row["class"] == "he objected" and "still open" in " ".join(log.advice("close the terminal window"))


def test_only_what_was_proved_becomes_an_example(log, monkeypatch):
    log.add("1", "go to the third tab", "Tab 3.", _work(("browser_tab", True)), "x", 1)
    assert log.examples() == []  # he may still object
    later = time.time() + 900
    monkeypatch.setattr(deeds.time, "time", lambda: later)
    (one,) = log.examples()
    assert one["messages"][1]["tool_calls"][0]["function"]["name"] == "browser_tab" and one["from"] == "done"


@pytest.mark.parametrize("text, wants", [("Close the terminal window", True), ("Check network status", True), ("টার্মিনালে pwd লিখো", True), ("how do I close a tab", False), ("write a poem about tabs", False), ("tell me a story", False), ("make a plan for my website", False)])
def test_knows_a_deed_from_a_talk(text, wants):
    assert deeds.wants_deed(text) is wants


def test_right_or_wrong_is_no_complaint():
    from jinn.learning import protests

    assert not protests("Verify the current question in the mind room and click right or wrong")
    assert protests("that is wrong")


# ── Several at once ───────────────────────────────────────────────────────


@pytest.fixture
def list_(tmp_path, monkeypatch):
    own = agenda.Agenda(tmp_path / "a.json")
    monkeypatch.setattr(agenda, "AGENDA", own)
    return own


@pytest.mark.parametrize(
    "said, count, step",
    [
        ("set 5 alarms starting tomorrow at 9:00 pm spaced 5 minutes apart", 5, 300),
        ("Set five alarms from 9 pm tomorrow, every 5 minutes", 5, 300),
        ("কাল রাত ৯টা থেকে ৫ মিনিট পর পর ৪টা অ্যালার্ম সেট করো", 4, 300),
        ("tomorrow at 7 am set 3 alarms with 10 minutes gap", 3, 600),
    ],
)
def test_a_series_is_a_series(list_, said, count, step):
    name, values, _ = agenda.match(said)
    assert name == "set_reminder"
    asyncio.run(agenda.set_reminder(None, **values))
    at = [r["at"] for r in list_.open()]
    assert len(at) == count and all(abs(b - a - step) < 1 for a, b in zip(at, at[1:]))
    first = time.localtime(at[0])
    assert (first.tm_hour, first.tm_min) == ((7 if "7 am" in said else 21), 0)


@pytest.mark.parametrize("said", ["remind me every day at 9 pm to walk", "set an alarm for 5 minutes", "remind me to take 2 pills tomorrow at 9 am", "wake me at 7:30 tomorrow", "remind me in 10 minutes to call the 3 shops"])
def test_one_stays_one(list_, said):
    assert agenda.series(said) is None


def test_several_tasks_and_no_doubles(list_):
    for _ in range(2):
        name, values, _said = agenda.match("add to my to-do list: brush teeth, coffee and prayer")
        asyncio.run(agenda.set_reminder(None, **values))
    assert [r["text"] for r in list_.open()] == ["brush teeth", "coffee", "prayer"]


@pytest.mark.parametrize("said", ["List reminders and tasks for tomorrow", "show me all my alarms and tasks", "list all tasks"])
def test_a_list_is_asked_for_and_nothing_is_set(list_, said):
    assert agenda.match(said)[:2] == ("agenda", {"do": "list", "about": said})


# ── The tree of ways, and thinking over what never worked ─────────────────


def _fail(name, why="it did not open"):
    call = Call(name, {"which": "x"})
    return [("", [call], [(call, Result(why, title="t", ok=False))])]


def test_the_best_way_stands_first_and_the_bad_one_is_named(log):
    for i in range(3):
        log.add(f"a{i}", "show the network status", "Done.", _work(("run_in_terminal", True)), "x", 2)
    log.add("b", "show the network status", "No.", _fail("open_app"), "x", 9)
    log.add("c", "show network status now", "Done.", _work(("system_status", True)), "x", 1)
    said = insight.told("show the network status", log)
    assert said[0].startswith("First: run_in_terminal") and "3 of 3" in said[0]
    assert said[1].startswith("If that fails: system_status") and any(x.startswith("Not again: open_app") for x in said)
    (place,) = insight.tree(log.rows())
    assert place["count"] == 5 and "What I do when.md" in log.pages() and "**not again**: open_app" in log.pages()["What I do when.md"]


@pytest.fixture
def thinkers(monkeypatch):
    said = [{"tool": "browser_tab", "with": {"which": "3"}, "why": "It switches.", "else": "", "search": ""}] * 2
    monkeypatch.setattr(verify, "brains", lambda: [0, 1])

    async def asked(one, prompt, length=0):
        return json.dumps(said[one]), "x"

    monkeypatch.setattr(verify, "_asked", asked)
    return said


def test_an_idea_only_when_both_agree_on_a_tool_that_exists(log, thinkers):
    log.add("1", "bring the third tab in brave", "Done.", [], "x", 1)
    assert "an idea" in asyncio.run(insight.think(log))
    assert any("not tried yet: browser_tab(which: 3)" in x for x in insight.told("bring the third tab in brave", log))
    assert insight.waiting(log) == []


@pytest.mark.parametrize("second", [{"tool": "open_app", "with": {"name": "brave"}}, {"tool": "magic", "with": {}}, {"tool": "browser_tab", "with": {"speed": "9"}}, {"tool": ""}])
def test_no_idea_without_agreement(log, thinkers, second):
    thinkers[1] = second
    log.add("1", "bring the third tab in brave", "Done.", [], "x", 1)
    assert "did not agree" in asyncio.run(insight.think(log)) and insight.waiting(log) == []


def test_an_idea_that_failed_is_struck_out_and_one_that_worked_is_a_way(log, thinkers):
    log.add("1", "bring the third tab in brave", "Done.", [], "x", 1)
    asyncio.run(insight.think(log))
    log.add("2", "bring the third tab in brave", "No.", _fail("browser_tab"), "x", 1)
    assert not any("not tried yet" in x for x in insight.told("bring the third tab in brave", log))
    log.add("3", "bring the third tab in brave", "Yes.", _work(("window_control", True)), "x", 1)
    assert insight.told("bring the third tab in brave", log)[0].startswith("First: window_control")


def test_what_stays_here_is_never_thought_over_online(log):
    log.add("1", "open my bank folder now", "Done.", [], "x", 1, True)
    assert insight.waiting(log) == []


def test_the_days_before_are_judged_too(log):
    old = [{"kind": "said", "time": time.time() - 500, "he": "Switch to the seventh tab in Brave", "jinn": "Switched.", "tools": [], "seconds": 2}, {"kind": "said", "time": time.time() - 400, "he": "how are you", "jinn": "Fine", "tools": []}]
    assert log.from_journal(old) == 1 and log.from_journal(old) == 0
    assert log.rows()[0]["class"] == "only said"


@pytest.mark.parametrize("said, what", [("আমার কাজের তালিকায় লেখো, সকালে দাঁত ব্রাশ করব।", "দাঁত ব্রাশ"), ("তারপর কফি খাবো, এটাও তালিকায় রাখো।", "কফি খাবো"), ("আমার কাজের তালিকায় লেখো বাজার করতে হবে", "বাজার")])
def test_the_list_in_bangla(list_, said, what):
    name, values, _ = agenda.match(said)
    assert (name, values["kind"]) == ("set_reminder", "task")
    asyncio.run(agenda.set_reminder(None, **values))
    (row,) = list_.open()
    assert agenda._nfc(what) in row["text"] and "তালিকা" not in row["text"]


def test_what_is_on_the_list(list_):
    assert agenda.match("আমার তালিকায় কী কী আছে?")[0] == "agenda"
