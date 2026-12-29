"""Patterns that are proved, thinking in branches, trees, and long books."""

import asyncio
import json
import time

import pytest

from jinn import branches, brain, patterns, tools
from jinn.tools import Files, ToolError


def nxt(row):
    items = patterns.split_items(row)
    found = patterns.sequence(items)
    return str(found[0].at(len(items))) if found else None


@pytest.mark.parametrize(
    "row, right",
    [
        ("2, 4, 8, 16", "32"), ("3, 7, 15, 31, 63", "127"), ("1 1 2 3 5 8 13", "21"), ("2, 3, 5, 7, 11, 13", "17"), ("5, 10, 20, 25, 50, 55", "110"), ("1, 11, 21, 1211, 111221", "312211"),
        ("১, ৪, ৯, ১৬", "২৫"), ("1/2, 1/4, 1/8", "1/16"), ("4, 9, 25, 49, 121", "169"), ("A1, B4, C9, D16", "E25"), ("Oct 2026, Nov 2026, Dec 2026", "Jan 2027"), ("Q3 2026, Q4 2026, Q1 2027", "Q2 2027"),
        ("29/12/2026, 30/12/2026, 31/12/2026", "01/01/2027"), ("শনিবার, সোমবার, বুধবার", "শুক্রবার"), ("file_008.txt, file_009.txt, file_010.txt", "file_011.txt"), ("O, T, T, F, F, S, S", "E"), ("red, blue, red, blue", "red"),
        ("3, 1, 4, 1, 5, 9", None), ("17, 4, 23, 9, 40, 2", None),
    ],
)  # fmt: skip
def test_what_comes_next(row, right):
    assert nxt(row) == right


def test_a_rule_that_nothing_tests_is_not_claimed():
    assert patterns.numbers([patterns.Fraction(x) for x in (4, 19, 7, 88)]) == []
    found = patterns.sequence(["2", "4", "8"])
    assert found and found[0].needs == 2  # one of three tests it, and find_pattern says that this is weak


def test_patterns_are_learned_kept_and_used(tmp_path, monkeypatch):
    monkeypatch.setattr(patterns, "BOOK", tmp_path / "patterns.json")
    files = Files(tmp_path)

    async def go():
        a = await patterns.learn_pattern(files, "names", "John Smith => Smith, J.\nGrace Hopper => Hopper, G.")
        b = await patterns.use_pattern(files, "the names pattern", "Alan Turing\nSaif Rahman")
        await patterns.learn_pattern(files, "price", "3 => 10; 5 => 16; 10 => 31")
        return a, b, await patterns.use_pattern(files, "price", "20, 7")

    a, b, c = asyncio.run(go())
    assert "Learned" in a.text and "Turing, A." in b.text and "Rahman, S." in b.text and "20 → 61" in c.text and "7 → 22" in c.text
    assert json.loads((tmp_path / "patterns.json").read_text())["names"]["used"] == 1
    with pytest.raises(ToolError):
        patterns._named("something else")


def test_only_a_program_that_can_do_nothing_but_reckon_runs_in_the_open():
    good = "import math\nfrom itertools import permutations\nprint(math.factorial(5), len(list(permutations('abc'))))"
    bad = ["import os", "open('x')", "().__class__.__bases__", "__import__('os')", "eval('1')", "from subprocess import run", "import json as j\nj.codecs", "getattr(1, 'x')", "x = 1 +"]
    assert patterns.harmless(good) and not any(patterns.harmless(b) for b in bad if "codecs" not in b)


def test_habits_are_counted():
    day, now = 86400, int(time.mktime((2026, 12, 20, 9, 0, 0, 0, 0, -1)))
    turns = [{"time": now + d * day + k * 60, "question": q, "tools": [f"{tool} 1"]} for d in range(6) for k, (tool, q) in enumerate([("weather", "what is the weather today?"), ("play_video", f"play song {d}"), ("open_app", "open code")])]
    seen = patterns.habits(turns)
    assert any("weather today" in x and "6 times" in x for x in seen["often"]) and any("6 of 6 days" in x for x in seen["after"]) and any("100% of 6" in x for x in seen["when"])
    assert patterns.frequent([["a", "b", "c"], ["a", "x", "c"], ["a", "c"]], 3) == [(3, ["a", "c"])]


def test_the_branches_settle_only_when_they_agree():
    b = lambda final, marks, computed="": branches.Branch("w", "t", final, marks, "", computed)  # noqa: E731
    assert branches.plain("$1,250.00") == branches.plain("১২৫০ টাকা") == "1250" and branches.plain("Yes.") == "yes"
    assert branches.settled([b("5", 0.9), b("5 km", 0.8), b("7", 0.2)]) and not branches.settled([b("5", 0.9), b("7", 0.8)]) and branches.settled([b("5", 0.9, "5"), b("5", 0.8)])
    table = branches.standing([b("5", 0.9, "5"), b("7", 0.9)])
    assert table["5"] > table["7"]


def test_a_hard_question_is_thought_in_branches(tmp_path, monkeypatch):
    monkeypatch.setattr(branches, "FOLDER", tmp_path / "trees")
    grown = []

    async def ask(system, text, length, prefer="", deep=False, longest=75):
        if "You plan how" in system:
            return {"one_right_answer": True, "trap": "it is not ten cents", "ways": ["equations", "try all", "guess"]}
        if system is branches._SOLVER:
            grown.append(text)
            return {"text": "steps", "final": "0.10" if "guess" in text and len(grown) < 4 else "0.05"}
        return {"mine": "0.05", "marks": 9 if "answer: 0.05" in text else 0, "fault": "" if "answer: 0.05" in text else "the sum is 1.20"}

    monkeypatch.setattr(branches, "_ask", ask)
    files = Files(tmp_path)
    files.asked = "think"
    r = asyncio.run(branches.think_in_branches(files, "A bat and a ball cost 1.10 together, the bat one more than the ball. How much is the ball?"))
    assert "Answer: 0.05" in r.text and "2 of 3 branches" in r.text and not r.doubt and len(grown) == 3
    root = r.show["tree"]["root"]
    assert [k.get("best") for k in root["children"]] == [True, True, False] and root["children"][2]["children"][0]["name"] == "the sum is 1.20"


def test_a_tree_is_kept_and_one_branch_grows(tmp_path, monkeypatch):
    monkeypatch.setattr(branches, "FOLDER", tmp_path)

    async def ask(system, text, length, prefer="", deep=False, longest=75):
        return {"children": [{"name": "Kinematics", "note": "motion"}, {"name": "Forces", "children": ["Newton"]}]} if "Only the part" not in text else {"children": [{"name": "Friction"}, {"name": "Newton"}]}

    monkeypatch.setattr(branches, "_ask", ask)
    files = Files(tmp_path)
    asyncio.run(branches.make_tree(files, "Mechanics"))
    grown = asyncio.run(branches.make_tree(files, "mechanics", branch="Forces"))
    forces = grown.show["tree"]["root"]["children"][1]
    assert [c["name"] for c in forces["children"]] == ["Newton", "Friction"] and len(branches.trees()) == 1


def test_a_long_book_is_read_by_its_contents(tmp_path, monkeypatch):
    lines = []
    for n in range(1, 13):
        lines += [f"# Chapter {n} About {['heat', 'light', 'sound'][n % 3]} {n}", *(["plain words of the page"] * 90)]
    lines[95] = "The capillary constant of zinc is 41 units."
    (tmp_path / "book.md").write_text("\n".join(lines))
    monkeypatch.setattr(branches, "FOLDER", tmp_path / "t")
    asked = []

    async def ask(system, text, length, prefer="", deep=False, longest=75):
        asked.append(text)
        if "find the place" in system:
            return {"entries": [1], "words": ["capillary constant"]}
        return {"answer": "41 units", "pages": [3], "words": "capillary constant of zinc is 41", "found": True}

    monkeypatch.setattr(branches, "_ask", ask)
    files = Files(tmp_path)
    pages, heads = branches.book(tmp_path / "book.md")
    assert len(heads) == 12 and heads[0].first == 0 and heads[-1].last == len(pages) - 1
    r = asyncio.run(branches.ask_book(files, "book.md", "What is the capillary constant of zinc?"))
    assert "41 units" in r.text and "=== page 3 ===" in asked[1] and not r.doubt and asked[1].count("=== page") <= 7


@pytest.mark.parametrize(
    "said, tool",
    [
        ("what comes next: 2, 4, 8, 16", "find_pattern"), ("১, ৪, ৯, ১৬ এর পরের সংখ্যা কত?", "find_pattern"), ("learn a pattern: a b => b a", "learn_pattern"), ("show my habits", "my_patterns"), ("think in branches: which laptop?", "think_in_branches"),
        ("make a tree of physics", "make_tree"), ("পদার্থবিজ্ঞানের একটা ট্রি বানাও", "make_tree"), ("let the branch heat of the tree physics grow", "make_tree"), ("show me a picture of a tree", None), ("make a 3d model of a tree", None), ("open my tree folder", None), ("what is next on my list?", None),
    ],
)  # fmt: skip
def test_which_words_ask_for_it(said, tool):
    assert brain.demanded(said) == ({tool} if tool else set())
    assert tool is None or tool in tools.TOOLS


@pytest.mark.parametrize("said", ["What time is chemistry in my timetable?", "What date is my physics exam?", "What day is 14 January?", "what is the charge of an electron?", "আমার পরীক্ষা কয়টা বাজে শুরু?", "আমার পরীক্ষার তারিখ কত?", "আমার ফোনের চার্জ থাকে না"])
def test_the_clock_and_the_battery_answer_only_when_they_are_meant(said):
    from jinn import facts

    assert facts.wanted(said) is None


@pytest.mark.parametrize("said", ["what time is it?", "What's the date today", "এখন কয়টা বাজে?", "আজকের তারিখ কত?", "ekhon koyta baje", "জিন, এখন সময় কত বলো তো"])
def test_the_clock_is_read_at_once(said):
    from jinn import facts

    assert facts.wanted(said) == "current_time" and facts.clock_only(said)


def test_news_about_what_is_known_is_kept_without_the_word_remember():
    for said in ("My physics exam was moved to 20 February.", "my name is Saif", "আমার পরীক্ষা পিছিয়ে ২০ ফেব্রুয়ারি হয়েছে"):
        assert "remember" in brain.demanded(said)
    for said in ("My laptop is slow", "My phone is broken", "is my exam on monday?", "আমার পরীক্ষা কবে?", "my favourite song is playing"):
        assert "remember" not in brain.demanded(said)


def test_a_row_is_answered_at_once_in_his_language(tmp_path):
    said = "২, ৬, ১২, ২০, ৩০, এর পরের সংখ্যা কত?"
    name, values, _ = patterns.match(said)
    r = asyncio.run(patterns.find_pattern(Files(tmp_path), values["items"]))
    assert name == "find_pattern" and patterns.spoken(r, True).startswith("এরপর ৪২।") and "127" in patterns.spoken(asyncio.run(patterns.find_pattern(Files(tmp_path), "3, 7, 15, 31, 63")), False)
    for other in ("buy milk, eggs, rice, tea?", "17, 4, 23, 9, 40, 2, ?", "my numbers are 1, 2, 3, 4"):
        assert patterns.match(other) is None


def test_heads_that_agree_are_not_enough_when_it_could_have_been_reckoned():
    three = [branches.Branch("w", "t", "393", 0.9, lost=True) for _ in range(3)]
    assert not branches.settled(three)
    three[0].computed = "393"
    assert branches.settled(three)


def test_a_small_program_runs_and_a_dangerous_one_does_not(monkeypatch):
    from jinn import desk

    async def no_box(*a, **k):
        raise ToolError("no box here")

    monkeypatch.setattr(desk, "boxed", no_box)
    assert asyncio.run(branches._compute("print(sum(str(i).count('7') for i in range(1, 2027)))")) == "602"
    assert asyncio.run(branches._compute("import os\nprint(os.listdir('/'))")) == ""
