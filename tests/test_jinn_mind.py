"""Beta 13: the memory that looks after itself, deeds that need no brain the second time, and learning from what he does."""

import asyncio
import json
import struct
import time

import pytest

from jinn import follow, reflex, tending
from jinn.memory import Memory, _day_in


# ── What was done once needs no brain the second time ─────────────────────


class _Files:
    def __init__(self, known):
        self.known = known

    def path(self, name):
        from pathlib import Path

        path = self.known.get(name) or Path(name)
        if not path.exists():
            raise ValueError(name)
        return path


def test_a_wish_is_known_the_second_time(tmp_path):
    r = reflex.Reflex(tmp_path)
    for d in ("physics", "music", "taxes"):
        (tmp_path / "home" / d).mkdir(parents=True)
    files = _Files({"file 3": tmp_path / "home/physics"})
    assert r.match("Open my physics folder") is None
    assert r.learn("Please open my physics folder", "open_folder", {"folder": "file 3"}, files)
    again = reflex.Reflex(tmp_path)  # also after a new start
    assert again.match("open my physics folder!") == ("open_folder", {"folder": str(tmp_path / "home/physics")})
    assert again.match("open my taxes folder") is None  # one example is no rule
    again.learn("open my music folder", "open_folder", {"folder": str(tmp_path / "home/music")}, files)
    assert again.match("open my taxes folder") == ("open_folder", {"folder": str(tmp_path / "home/taxes")})  # nobody ever said that
    assert again.match("open my secrets folder") is None  # it is not there, so a brain has to look
    again.match("open my physics folder")
    assert again.protest() == "open my physics folder"
    assert again.match("open my physics folder") is None
    (tmp_path / "home/music").rmdir()
    assert again.match("open my music folder") is None  # it was moved away


def test_what_may_not_become_a_habit(tmp_path):
    r = reflex.Reflex(tmp_path)
    for text, tool, args in (
        ("delete my old folder", "trash_file", {"path": "x"}), ("send Rafi a message", "send_message", {"to": "Rafi"}), ("run the update", "run_command", {"command": "x"}),
        ("open it", "open_app", {"name": "kate"}), ("play the latest song", "play_video", {"what": "x"}), ("open the second file", "open_app", {"name": "x"}), ("এটা খোলো তো দেখি", "open_app", {"name": "x"}),
        ("open kate and then kwrite", "open_app", {"name": "kate"}), ("open the site", "open_website", {"url": "link 4"}),
    ):  # fmt: skip
        assert not r.learn(text, tool, args), text
    assert not r.rows
    (tmp_path / "reflex.json").write_text("{ broken")
    assert reflex.Reflex(tmp_path).match("open kate") is None
    (tmp_path / "reflex.json").write_text(json.dumps({"wipe the disk": {"said": "x", "tool": "run_command", "args": {"command": "rm"}, "good": 9, "bad": 0, "time": 1}}))
    assert reflex.Reflex(tmp_path).match("wipe the disk") is None  # also when somebody wrote it into the file


def test_frames_for_programs_and_examples_for_the_small_brain(tmp_path):
    r = reflex.Reflex(tmp_path)
    r.learn("start the program kate", "open_app", {"name": "kate"})
    r.learn("start the program dolphin", "open_app", {"name": "dolphin"})
    assert r.match("start the program okular") == ("open_app", {"name": "okular"})
    assert r.match("start the program okular and delete my files") is None
    assert "open_app(name='kate')" in r.told("could you start program kate for me") and r.told("what is the capital of France") == ""


def test_the_same_thing_said_in_another_way(tmp_path):
    r = reflex.Reflex(tmp_path)
    r.learn("i need my drawing program", "open_app", {"name": "krita"})
    r.learn("ভিডিও কাটার প্রোগ্রামটা চালু করো", "open_app", {"name": "kdenlive"})
    r.learn("put on my sleeping music", "play_video", {"what": "piano"})
    for text, name in (("I need the drawing program now", "krita"), ("open my drawing program please", "krita"), ("ভিডিও কাটার প্রোগ্রাম লাগবে, চালু করো", "kdenlive"), ("please put my sleeping music on", "piano")):
        assert name in str(r.match(text)), text
    for text in ("close my drawing program", "what is my drawing program", "i don't need my drawing program", "delete the drawing program", "the best drawing program", "drawing", "stop my sleeping music", "আমার ভিডিও কাটার প্রোগ্রাম বন্ধ করো", "how do i start the drawing program"):
        assert r.match(text) is None, text
    r.learn("launch the drawing program", "open_app", {"name": "inkscape"})
    assert r.match("show me the drawing program") is None  # two are possible now, so a brain decides


def test_the_brain_learns_and_uses_it(tmp_path, monkeypatch):
    from jinn import brain
    from jinn.tools import Result

    monkeypatch.setattr(brain, "REFLEX", reflex.Reflex(tmp_path))
    call = lambda tool, **a: brain.Call(tool, a)  # noqa: E731
    learn = brain.Brain._learn_from
    learn("start my drawing thing", None, "nemotron", [("", [], [(call("find_files", name="krita"), Result("x")), (call("open_app", name="krita"), Result("open"))])])
    assert brain.REFLEX.match("start my drawing thing") == ("open_app", {"name": "krita"})
    learn("start my sound thing", None, "nemotron", [("", [], [(call("open_app", name="a"), Result("no", ok=False))])])
    learn("start my film thing", None, "nemotron", [("", [], [(call("open_app", name="a"), Result("?", doubt=True))])])
    learn("start both things", None, "nemotron", [("", [], [(call("open_app", name="a"), Result("")), (call("open_app", name="b"), Result(""))])])
    assert len(brain.REFLEX.rows) == 1
    assert brain.demanded("learn from my clicks") == {"follow_work"} and brain.demanded("আমার কাজ দেখে শেখো") == {"follow_work"}
    assert brain.demanded("what am I trying to do?") == {"what_am_i_doing"} and brain.demanded("আমি কী করতে চাচ্ছি?") == {"what_am_i_doing"}


# ── The memory looks after itself ─────────────────────────────────────────


def _keeper(tmp_path, turns):
    talks = tmp_path / "turns.jsonl"
    talks.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in turns))
    return tending.Keeper(Memory(tmp_path / "memory"), talks)


def _said(text, ago=86400, **more):
    return {"id": text[:8], "time": int(time.time() - ago), "question": text, "answer": "ok", "brain": "nvidia", "tools": [], **more}


def test_facts_come_out_of_his_talks_only_with_his_own_words(tmp_path):
    k = _keeper(tmp_path, [_said("My brother Rafi studies in Rajshahi and I miss him"), _said("open the downloads folder"), _said("আমার পরীক্ষা ১২ ফেব্রুয়ারি শুরু"), _said("My salary note is private", here=True), _said("Is my cousin a doctor?")])

    async def ask(system, text, length):
        if system is tending._AGAIN:
            assert "not sure" not in text
            return {"keep": [1, 2, 3, 4, 5]}
        assert "downloads" not in text and "2." in text
        return {"facts": [
            {"line": 1, "quote": "My brother Rafi studies in Rajshahi", "fact": "Saif's brother Rafi studies in Rajshahi", "branch": "People", "also": ["ভাই", "sibling", "রাফি", "university"]},
            {"line": 1, "quote": "Rafi is 22 years old", "fact": "Rafi is 22", "branch": "People", "also": []},  # he never said so
            {"line": 1, "quote": "studies in Rajshahi", "fact": "Rafi has studied 4 years", "branch": "People", "also": []},  # a number out of the air
            {"line": 2, "quote": "আমার পরীক্ষা ১২ ফেব্রুয়ারি", "fact": "Saif's exam begins on 12 February", "branch": "Study and exams", "also": ["পরীক্ষা", "test"]},
            {"line": 99, "quote": "x", "fact": "nonsense from nowhere"}, "rubbish",
        ]}  # fmt: skip

    said = asyncio.run(k.gather(ask))
    facts = {f["fact"]: f for f in k.memory.facts()}
    assert set(facts) == {"Saif's brother Rafi studies in Rajshahi", "Saif's exam begins on 12 February"}, said
    one = facts["Saif's brother Rafi studies in Rajshahi"]
    assert one["source"] == "from a talk" and one["branch"] == "People" and "My brother" in one["proof"] and not one["only_here"]
    assert one["time"] < time.time() - 80000  # the day on which he said it
    assert "Rajshahi" in k.memory.search("আমার ভাই")[0]  # found by a word that stands nowhere in the fact
    assert not k.due() == "gather"  # read once is enough


def test_a_question_or_an_order_tells_nothing_about_him():
    """Out of his real talks of 27 December the first version made four such facts."""
    for quote in ("what s inside my numbers folder", "Okay now tell me what can I improve from myself", "Great I like it", "Tell me what can you do for Game Alistafda", "আমার ফোল্ডারে কী আছে", "Rafi lives in Dhaka", "talk to me with English obviously okay", "I want to make a blog website", "I am helping you", "Teach me how to speak and gesture", "I want to learn more about Sheikh Hasina", "play a song for me", "I am giving you a task right now", "আমার একটা ওয়েবসাইট বানাও", "I don't like your vanilla voice"):
        assert not tending.proved({"quote": quote, "fact": "Saif has a folder"}, quote), quote
    for quote, fact in (("So I got my answer", "Saif got something"), ("আমি আমার display-তে দেখতে পাচ্ছি ১০০০টা note", "Saif has 1000 notes"), ("I can see my folder there", "Saif has a folder")):
        assert not tending.proved({"quote": quote, "fact": fact}, quote), quote
    assert not tending.proved({"quote": "my song Tumi Robe Nirobe", "fact": "His song is Tumi Robe Nirobe"}, "Okay play my song Tumi Robe Nirobe")  # inside an order
    for quote in ("From now on call me Boss at night", "I want to learn Japanese this year", "এখন থেকে আমাকে বাংলায় উত্তর দাও", "I really hate coffee and never drink it", "My brother Rafi studies in Rajshahi", "আমার বোন মিতু ডাক্তারি পড়ে", "ami dhaka te thaki ekhon"):
        assert tending.proved({"quote": quote, "fact": "Saif has a sister Mitu"}, "well, " + quote + " you know"), quote


def test_what_is_typed_for_this_computer_only_does_not_go_online(tmp_path, monkeypatch):
    k, seen = _keeper(tmp_path, [_said("my secret plan is to move to Sylhet", here=True), _said("I live in Dhaka now")]), []

    async def ask(system, text, length):
        seen.append(text)
        return {"facts": []}

    monkeypatch.setattr(tending, "_online", ask)
    monkeypatch.setattr(tending, "SETTINGS", {"share": True})
    asyncio.run(k.step(online=True))
    assert seen and "Dhaka" in seen[0] and "Sylhet" not in seen[0]


def test_an_old_talk_does_not_change_what_is_newer(tmp_path):
    k = _keeper(tmp_path, [])
    k.memory.add("My exam is on 20 February")
    old = _said("my exam is on 12 February", 9 * 86400)
    assert not k._add({"fact": "My exam is on 12 February", "quote": "x"}, old)
    k.memory.add("His phone is a Xiaomi")
    k.memory.remove("phone xiaomi")
    assert not k._add({"fact": "His phone is a Xiaomi", "quote": "x"}, old)  # he wanted that forgotten
    assert [f["fact"] for f in k.memory.facts()] == ["My exam is on 20 February"]


def test_tidying_loses_nothing_and_goes_back_when_it_does_harm(tmp_path, monkeypatch):
    k = _keeper(tmp_path, [])
    m = k.memory
    rows = [("His bike is a red Yamaha", 5), ("Today he is in Chattogram", 30), ("He does not like tea", 3), ("He likes tea with milk and sugar", 2), ("Rafi is his brother", 4), ("Mitu is his cousin", 4)]
    m._save([{"fact": f, "time": int(time.time() - d * 86400), "source": "he said it", "only_here": False} for f, d in rows] + [{"fact": "His red Yamaha bike", "time": int(time.time()), "source": "from a talk", "also": ["মোটরসাইকেল", "motorcycle"], "only_here": False}])
    k.tidy()
    left = [f["fact"] for f in m.facts()]
    assert "Today he is in Chattogram" not in left and sum("Yamaha" in f for f in left) == 1
    assert "He does not like tea" in left and "He likes tea with milk and sugar" in left  # those two are not the same
    assert "motorcycle" in next(f for f in m.facts() if "Yamaha" in f["fact"])["also"]
    assert {r["fact"] for r in m.archive()} >= {"Today he is in Chattogram"} and m.copies()
    assert m.bring_back("Chattogram")
    marks = iter([1.0, 0.5])  # before, and after it got worse
    monkeypatch.setattr(k, "found", lambda rows: next(marks))
    m._save([*m.facts(), {"fact": "His red Yamaha bike", "time": 1, "source": "he said it"}])
    before = m.facts()
    assert "put back" in k.tidy() and m.facts() == before


def test_the_days_have_a_line(tmp_path, monkeypatch):
    k = _keeper(tmp_path, [_said(f"work on the website part {i}", 86400 + i) for i in range(5)])

    async def ask(system, text, length):
        assert "website" in text
        return {"diary": "He worked on his website.", "words": ["ওয়েবসাইট", "site"]}

    k._keep(read=time.time(), read_days=time.time())  # the pieces of the day come first, but not twice in a minute
    assert k.due() == "days"
    asyncio.run(k.day(ask))
    assert k.due() != "days"
    monkeypatch.setattr("jinn.memory.DEFAULT_FOLDER", tmp_path)
    assert "5 talks in 1 pieces" in k.memory.search("গতকাল আমরা কী করেছি?")[0] and "website part" in k.memory.search("what did we do yesterday")[0]
    assert _day_in("on 27 December") and _day_in("২৭ ডিসেম্বর") == _day_in("27 december") and not _day_in("play 3 songs") and not _day_in("১২ মিনিটের টাইমার")


def test_a_broken_answer_changes_nothing(tmp_path):
    k = _keeper(tmp_path, [_said("I moved to Dhaka")])
    for told in ({}, {"facts": "no"}, {"facts": [None, {"line": "x"}, {"line": 1, "quote": None, "fact": None}]}):

        async def ask(system, text, length, told=told):
            return told

        asyncio.run(k.gather(ask))
        assert k.memory.facts() == []


# ── What he does himself ──────────────────────────────────────────────────


def _day(f, day, names):
    for i, (app, title) in enumerate(names):
        f.add(app, title, now=time.time() - day * 86400 + i * 60)


def test_steps_are_kept_without_secrets(tmp_path):
    f = follow.Follower(tmp_path)
    f.loaded = True
    assert f.add("Brave", "(3) Inbox (12) - rafi@example.com - Gmail - Brave")
    assert f.add("Brave", "(4) Inbox (13) - rafi@example.com - Gmail - Brave") is None  # only the counter has changed
    for app, title in (("Brave", "Sign in - Google Accounts"), ("Keepassxc", "Passwords.kdbx"), ("Firefox", "DuckDuckGo (Private Browsing)"), ("Brave", "bKash payment"), ("Brave", "সোনালী ব্যাংক")):
        assert f.add(app, title) is None, title
    assert f.add("Kate", "notes.txt", on="Save")["on"] == "Save"
    assert "on" not in (f.add("Kate", "notes.txt", on="4111 1111 1111 1111") or {})
    text = (tmp_path / "steps.jsonl").read_text()
    assert "4111" not in text and "bKash" not in text and "Private" not in text
    again = follow.Follower(tmp_path)
    again.load()
    assert len(again.steps) == len(f.steps)
    assert again.erase() == len(f.steps) and not (tmp_path / "steps.jsonl").exists()


def test_what_comes_next_is_counted(tmp_path):
    f = follow.Follower(tmp_path)
    f.loaded = True
    way = [("Kate", "report"), ("Brave", "Upload - YouTube"), ("Dolphin", "Videos"), ("Vlc", "film")]
    for day in range(6, 0, -1):
        _day(f, day, way)
    _day(f, 0, way[:2])
    step, share, times = f.next()
    assert (step, share, times) == ("Dolphin", 1.0, 6)
    assert f.routines()[0][1][:3] == ["Kate", "YouTube", "Dolphin"]
    assert follow.Follower(tmp_path / "none").next() == ("", 0.0, 0)


def test_stuck_is_noticed_once(tmp_path):
    f, now = follow.Follower(tmp_path), time.time()
    f.loaded = True
    f.add("Kate", "notes", on="Export")
    assert f.stuck() == ("", "")
    f.clicks.extend((now - 1, 400 + i % 2, 300) for i in range(6))
    assert f.stuck() == ("press", "Export")
    f._offer(), f._offer()
    assert len(f.offers) == 1 and "Export" in f.offers[0]["bn"] and "Export" in f.offers[0]["en"]
    f.add("Kate", "notes", on="Next page")
    assert f.stuck() == ("", "")  # that is pressed many times by its nature
    f.clicks.clear()
    for i in range(8):
        f.add(*(("Kate", "a.txt") if i % 2 else ("Brave", "Table - Docs")), now=now - 60 + i * 5)
    assert f.stuck(now)[0] == "between"


def test_only_the_left_button_of_a_mouse_is_heard():
    m = follow.Mouse()
    for kind, code, value in ((1, 30, 1), (1, 0x110, 1), (1, 0x110, 0), (1, 0x111, 1), (2, 0, 5)):  # the key A, left down, left up, right, a movement
        m.event(struct.pack("llHHi", 0, 0, kind, code, value))
    assert len(m.taken()) == 1 and m.taken() == []


def test_on_off_and_erase_are_never_left_to_a_model():
    for state, ways in {
        "on": ("learn from what I do", "Learn from my clicks", "আমার কাজ দেখে শেখো", "এখন থেকে আমার কাজ দেখে শেখো।", "আমার মাউস ক্লিক দেখে শিখো", "amar kaj dekhe shekho", "follow my work"),
        "off": ("stop learning from my work", "Stop following what I do.", "আমার কাজ দেখা বন্ধ করো", "আমার কাজ দেখে শেখা বন্ধ করো", "don't watch my clicks", "amar kaj dekha bondho koro"),
        "forget": ("forget what I did", "আমার কাজের হিসাব মুছে দাও", "erase everything you learned from my work", "delete my clicks"),
    }.items():
        for text in ways:
            assert (follow.match(text) or ("", {}))[1] == {"state": state}, text
    for text in ("stop", "delete my work folder", "what am I doing", "আমার কাজ শেষ", "open my work", "forget my exam", "I do my work at night", "আমার কাজ করে দাও"):
        assert follow.match(text) is None, text


def test_following_is_off_until_he_wants_it(tmp_path, monkeypatch):
    from jinn.settings import Settings

    s = Settings(tmp_path / "s.json")
    assert s["follow"] is False
    monkeypatch.setattr(follow, "SETTINGS", s)
    f = follow.Follower(tmp_path)
    monkeypatch.setattr(follow, "FOLLOWER", f)
    f.follow()
    assert not f.on and f.told() == ""
    with pytest.raises(follow.ToolError):
        asyncio.run(follow.what_am_i_doing(None))

    async def go():
        monkeypatch.delenv("JINN_FOLLOW", raising=False)
        monkeypatch.setattr(follow, "Mouse", lambda: type("M", (), {"start": lambda s: None, "stop": lambda s: None, "taken": lambda s: []})())
        assert "Never what he types" in (await follow.follow_work(None, "on")).text and f.on
        f.add("Kate", "notes")
        assert "Kate" in f.told()
        await follow.follow_work(None, "off")
        await asyncio.sleep(0)
        assert not f.on and s["follow"] is False

    asyncio.run(go())


# ── What was learned, taken to another computer ───────────────────────────


def _write(folder, name, rows):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows) if name.endswith(".json") else "".join(json.dumps(r) + "\n" for r in rows))


def test_what_was_learned_goes_along_and_overwrites_nothing(tmp_path, monkeypatch):
    from jinn import carry

    one, two = tmp_path / "linux", tmp_path / "windows"
    day = 86400
    for folder, who in ((one, "a"), (two, "b")):
        _write(folder, "knowledge/notes.jsonl", [{"id": "same", "text": "x", "at": [1]}, {"id": who, "text": who, "at": [2]}])
        _write(folder, "learning/lessons.jsonl", [{"id": who, "question": "q", "answer": who}])
        _write(folder, "learning/turns.jsonl", [{"id": who, "time": 5, "question": "private talk", "answer": "a", "brain": "x"}])
        _write(folder, "learning/reflex.json", {f"open {who}": {"said": who, "tool": "open_app", "args": {"name": who}, "good": 1, "bad": 0, "time": 1}})
    _write(one, "knowledge/chooser.jsonl", [{"text": str(i), "tool": "t"} for i in range(5)])
    _write(two, "knowledge/chooser.jsonl", [{"text": "0", "tool": "t"}])
    (one / "knowledge/chooser.npz").write_bytes(b"more"), (two / "knowledge/chooser.npz").write_bytes(b"less")
    _write(one, "knowledge/study.json", {"read": {"p": 1, "q": -1}, "exams": [1, 2]})
    _write(two, "knowledge/study.json", {"read": {"z": 3}, "exams": [9]})
    _write(one, "memory/facts.json", [{"fact": "My exam is on 20 February", "time": 9 * day}, {"fact": "Rafi is his brother", "time": day}, {"fact": "his key is nvapi-abcdefghijklmnopqrst", "time": 1}])
    _write(two, "memory/facts.json", [{"fact": "My exam is on 12 February", "time": 2 * day}, {"fact": "He drinks no tea", "time": day}])
    _write(one, "follow/steps.jsonl", [{"t": 1, "place": "secret place"}])
    (one / "gemini.env").write_text("GEMINI_API_KEY=AIza" + "x" * 35)
    carry.pack(tmp_path / "p.zip", data=one)
    inside = carry._open(tmp_path / "p.zip")
    assert b"nvapi" not in b"".join(inside.values()) and b"AIza" not in b"".join(inside.values())
    assert not any("turns" in n or "follow" in n or "voice" in n or "face" in n for n in inside)
    came = carry.take(tmp_path / "p.zip", data=two)
    ids = [json.loads(x)["id"] for x in (two / "knowledge/notes.jsonl").read_text().splitlines()]
    assert ids == ["same", "b", "a"] and came["knowledge/notes.jsonl"] == 1
    assert (two / "knowledge/chooser.npz").read_bytes() == b"more"
    assert set(json.loads((two / "learning/reflex.json").read_text())) == {"open a", "open b"}
    assert set(json.loads((two / "knowledge/study.json").read_text())["read"]) == {"p", "q", "z"}
    facts = {f["fact"]: f for f in Memory(two / "memory").facts()}
    assert set(facts) == {"My exam is on 20 February", "Rafi is his brother", "He drinks no tea"}
    assert facts["My exam is on 20 February"]["versions"][0]["fact"] == "My exam is on 12 February"
    assert carry.take(tmp_path / "p.zip", data=two) == {}  # a second time nothing comes twice
    assert json.loads((two / "learning/turns.jsonl").read_text())["id"] == "b"
    carry.pack(tmp_path / "t.zip", talks=True, data=one)
    assert carry.take(tmp_path / "t.zip", data=two)["learning/turns.jsonl"] == 1

    import zipfile

    beside = tmp_path / "learned"
    zipfile.ZipFile(tmp_path / "p.zip").extractall(beside)
    monkeypatch.setattr(carry, "HERE", beside)
    monkeypatch.setattr(carry.place, "DATA", tmp_path / "fresh")
    assert "facts" in carry.at_start() and carry.at_start() == ""  # once only
    assert len(Memory(tmp_path / "fresh/memory").facts()) == 2


def test_every_deed_it_may_repeat_has_the_names_it_uses():
    """The first version put the folder under “path”, which open_folder does not know, and so opened the home folder."""
    import jinn.server  # noqa: F401  (all tools are there then)
    from jinn.tools import TOOLS

    for name in reflex.SAFE:
        assert name in TOOLS and not TOOLS[name].confirm, name  # nothing that has to ask him first
    for name, param in reflex.PATHS.items():
        assert param in TOOLS[name].params
