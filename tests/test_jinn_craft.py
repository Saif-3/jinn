"""Jinn writes Python, tries it, uses it, keeps it, and learns from the mistake. The brain is made; the programs really run where a closed box is."""

import asyncio
import shutil
import sys

import pytest

from jinn import craft, server, verify  # noqa: F401
from jinn.brain import demanded
from jinn.tools import Files, ToolError

BOX = sys.platform != "win32" and shutil.which("bwrap")

GOOD = '''OPTIONS = {"column": "sales"}

def main(inputs, out, options):
    total = 0
    for p in inputs:
        rows = [r.split(",") for r in p.read_text("utf-8").splitlines() if r.strip()]
        at = rows[0].index(options["column"])
        total += sum(int(r[at]) for r in rows[1:] if len(r) > at and r[at].strip())
    (out / "total.txt").write_text(str(total), "utf-8")
    return f"The sum of {options['column']} is {total}."

def check():
    import pathlib, tempfile
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t, "a.csv")
        p.write_text("day,sales\\n1,10\\n2,\\n3,5\\n", "utf-8")
        assert main([p], pathlib.Path(t), OPTIONS) == "The sum of sales is 15."
        p.write_text("day,sales\\n", "utf-8")
        assert main([p], pathlib.Path(t), OPTIONS) == "The sum of sales is 0."
'''


def said(code, name="sum_column", about="Adds up one column of a table", lesson=""):
    return (f"<lesson>{lesson}</lesson>\n" if lesson else "") + f"<name>{name}</name>\n<about>{about}</about>\n```python\n{code}```"


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(craft, "ROOT", tmp_path / "craft")
    shop = tmp_path / "home/Documents/Shop"
    shop.mkdir(parents=True)
    (shop / "january.csv").write_text("day,sales\n1,1200\n2,900\n3,1500\n")
    (shop / "february.csv").write_text("day,sales\n1,700\n2,1100\n")
    monkeypatch.setattr(verify, "brains", lambda: [])
    return Files(tmp_path / "home")


def brain(monkeypatch, *answers):
    left, seen = list(answers), []

    async def online(messages, step):
        seen.append(messages)
        return left.pop(0)

    monkeypatch.setattr(craft, "_brain", online)
    return seen


def pretend(monkeypatch, *results):
    """Where no closed box is: what running it would have given."""
    left, ran = list(results), []

    async def run(code, kind, inputs, options, out=None, seconds=0):
        ran.append(kind)
        good, told = left.pop(0)
        if kind == "main" and good:
            (out / "total.txt").write_text("3600")
        return good, told

    monkeypatch.setattr(craft, "run", run)
    return ran


def task(home, wish="add up the sales of january", data="Documents/Shop/january.csv"):
    return asyncio.run(craft.python_task(home, wish, data))


def test_writes_checks_runs_and_keeps(home, monkeypatch):
    seen = brain(monkeypatch, said(GOOD))
    ran = pretend(monkeypatch, (True, "ok"), (True, "The sum of sales is 3600."))
    result = task(home)
    assert ran == ["check", "main"] and "3600" in result.text and "Nobody else has examined" in result.text
    assert (home.home / "Documents/Jinn/Made/total.txt").read_text() == "3600"
    assert "day,sales" in seen[0][1]["content"]  # it saw how the data look
    (tool,) = craft.library()
    assert tool["name"] == "sum_column" and tool["options"] == {"column": "sales"}


def test_the_same_wish_again_needs_no_brain_and_overwrites_nothing(home, monkeypatch):
    brain(monkeypatch, said(GOOD))
    pretend(monkeypatch, (True, "ok"), (True, "The sum of sales is 3600."), (True, "The sum of sales is 1800."))
    task(home)
    result = task(home, "add up the sales of january", "Documents/Shop/february.csv")
    assert "made earlier" in result.text and craft.library()[0]["good"] == 2
    assert (home.home / "Documents/Jinn/Made/total 2.txt").is_file()


def test_its_own_tool_is_chosen_for_a_task_like_it(home, monkeypatch):
    brain(monkeypatch, said(GOOD), '{"use": "sum_column", "options": {"column": "day", "evil": 1}}')
    pretend(monkeypatch, (True, "ok"), (True, "3600"), (True, "The sum of day is 6."))
    task(home)
    assert "sum_column, made earlier" in task(home, "add up the days of the january sales table").text


def test_a_mistake_goes_back_and_teaches(home, monkeypatch):
    lesson = "Skip empty cells before turning them into numbers."
    seen = brain(monkeypatch, said(GOOD), said(GOOD, lesson=lesson))
    pretend(monkeypatch, (False, "ValueError: invalid literal for int(): ''\n  line 8, in main"), (True, "ok"), (True, "3600"))
    assert "right at try 2" in task(home).text
    assert "ValueError" in seen[1][-1]["content"] and craft.lessons() == [lesson]
    seen = brain(monkeypatch, said(GOOD, "other", "Finds the best day"))
    pretend(monkeypatch, (True, "ok"), (True, "3"))
    task(home, "which weekday was strongest")
    assert lesson in seen[0][0]["content"]


def test_somebody_else_looks_at_the_result(home, monkeypatch):
    async def judge(one, prompt, length=0):
        return judges.pop(0), "x"

    judges = ['{"fits": false, "fault": "February is missing"}', '{"fits": true, "fault": ""}']
    monkeypatch.setattr(verify, "brains", lambda: [1])
    monkeypatch.setattr(verify, "_asked", judge)
    seen = brain(monkeypatch, said(GOOD), said(GOOD))
    pretend(monkeypatch, (True, "ok"), (True, "3600"), (True, "ok"), (True, "5400"))
    result = task(home)
    assert "February is missing" in seen[1][-1]["content"] and "5400" in result.text and "Nobody else" not in result.text
    assert len(list((home.home / "Documents/Jinn/Made").iterdir())) == 1  # what the wrong one made is gone


def test_what_he_hears_is_what_the_program_found():
    done = craft.Result("Done with a new program, right at try 1. It said:\nThe sum is 3600.\nIt made: ~/Documents/Jinn/Made/a.csv\nNobody else has examined the result. Tell him to have a look himself.")
    assert craft.told(done, False) == "The sum is 3600.\n\nFiles: ~/Documents/Jinn/Made/a.csv\n\nNobody else has checked the result, so please have a look yourself."
    assert "আরেকটা ব্রেইন" in craft.told(craft.Result("x. It said:\n5\nBut somebody who examined the result says: a row is missing. Tell him that."), True)
    assert "no result" in craft.told(craft.Result("The program did not come right in 5 tries. The last mistake: KeyError: 'x'", ok=False), False)


def test_his_values_do_not_go_out_with_a_mistake(home, monkeypatch):
    monkeypatch.setattr(craft, "SETTINGS", {"share": False})
    seen = brain(monkeypatch, said(GOOD), said(GOOD))
    pretend(monkeypatch, (True, "ok"), (False, "ValueError: secret 1200\n  line 8, in main: x = int(r)\nWhat the values were there:\n  r = 'secret'"), (True, "ok"), (True, "3600"))
    result = task(home)
    sent = str(seen[1][-1]["content"])
    assert "ValueError" in sent and "line 8" in sent and "secret" not in sent and "1200" not in str(seen)
    assert result.public and "3600" not in result.public


def test_two_programs_with_the_same_figures_outweigh_an_objection(home, monkeypatch):
    objections = iter(['{"fits": false, "fault": "The sum should be 9999"}', '{"fits": false, "fault": "January has another column"}'])

    async def judge(one, prompt, length=0):
        assert "15." not in prompt  # the made-up data of the check are not shown as if they were his
        return next(objections), "x"

    monkeypatch.setattr(verify, "brains", lambda: [1])
    monkeypatch.setattr(verify, "_asked", judge)
    brain(monkeypatch, *[said(GOOD)] * 2)
    pretend(monkeypatch, *[(True, "ok"), (True, "3600")] * 2)
    result = task(home)
    assert "right at try 2" in result.text and "9999" not in result.text and craft.library()


def test_whoever_wrote_it_may_stand_by_it(home, monkeypatch):
    async def judge(one, prompt, length=0):
        return '{"fits": false, "fault": "It should be 9999"}', "x"

    monkeypatch.setattr(verify, "brains", lambda: [1])
    monkeypatch.setattr(verify, "_asked", judge)
    seen = brain(monkeypatch, said(GOOD), "<stands>1200+900+1500 is 3600</stands>")
    pretend(monkeypatch, (True, "ok"), (True, "3600"))
    result = task(home)
    assert "9999" in seen[1][-1]["content"] and "right at try 1" in result.text and "3600" in result.text
    assert (home.home / "Documents/Jinn/Made/total.txt").read_text() == "3600" and len(craft.library()) == 1


def test_halves_are_written_as_numbers():
    assert "(= 2.5)" in craft.plain("সব সাবটাইটেল আড়াই সেকেন্ড পিছিয়ে দাও") and "(= 3.5)" in craft.plain("সাড়ে তিন মিনিট") and "(= 1.75)" in craft.plain("পৌনে দুই ঘণ্টা")
    assert craft.plain("make it 3 seconds") == "make it 3 seconds"


def test_nothing_found_cannot_be_stood_by(home, monkeypatch):
    async def judge(one, prompt, length=0):
        return '{"fits": false, "fault": "There are two CSV files"}' if "No CSV" in prompt else '{"fits": true, "fault": ""}', "x"

    monkeypatch.setattr(verify, "brains", lambda: [1])
    monkeypatch.setattr(verify, "_asked", judge)
    brain(monkeypatch, said(GOOD), "<stands>there are none</stands>", said(GOOD))
    pretend(monkeypatch, (True, "ok"), (True, "No CSV files found."), (True, "ok"), (True, "3600"))
    assert "3600" in task(home).text


def test_two_programs_with_one_result_are_told_with_the_doubt(home, monkeypatch):
    wrong = (False, "AssertionError: expected salma\n  line 20, in check: assert x")
    brain(monkeypatch, *[said(GOOD)] * 5)
    pretend(monkeypatch, wrong, *[wrong, (True, "only in old: rahim, salma")] * 4)
    result = task(home)
    assert "rahim, salma" in result.text and "compare it yourself" in result.text and craft.library() == []


def test_the_same_objection_twice_is_told_to_him(home, monkeypatch):
    async def judge(one, prompt, length=0):
        return '{"fits": false, "fault": "Nothing was moved, the seconds are zero"}', "x"

    monkeypatch.setattr(verify, "brains", lambda: [1])
    monkeypatch.setattr(verify, "_asked", judge)
    brain(monkeypatch, *[said(GOOD)] * 5)
    pretend(monkeypatch, *[(True, "ok"), (True, "3600")] * 5)
    assert "the seconds are zero" in task(home).text and craft.library() == []


def test_a_number_of_the_wish_has_to_stand_in_the_program():
    lazy = GOOD.replace('OPTIONS = {"column": "sales"}', "OPTIONS = {}")
    assert "OPTIONS does not hold it" in craft.wrong_with(lazy)
    assert "names 2.5" in craft.wrong_with(GOOD, "সব সাবটাইটেল আড়াই সেকেন্ড পিছিয়ে দাও") and "names 1000" in craft.wrong_with(GOOD, "make them 1,000 pixels wide")
    assert craft.wrong_with(GOOD, "add up Documents/2026/january.csv and talk2.txt") == ""
    right = GOOD.replace('{"column": "sales"}', '{"column": "sales", "seconds": 2.5}')
    assert craft.wrong_with(right, "shift by 2.5 seconds") == "" and craft.wrong_with(right, "আড়াই সেকেন্ড পিছিয়ে দাও") == ""
    # The number stood in a list of words that nobody used, and everything was moved by one second.
    assert "does not stand in OPTIONS" in craft.wrong_with(GOOD.replace("total = 0", "total = 0; words = {'x': 2.5}"), "shift by 2.5 seconds")
    assert "never looks at options" in craft.wrong_with(right.replace('options["column"]', '"sales"').replace("options['column']", "'sales'"), "shift by 2.5 seconds")


def test_when_only_the_sum_in_its_check_is_wrong_somebody_else_decides(home, monkeypatch):
    async def judge(one, prompt, length=0):
        heard.append(prompt)
        return verdict, "x"

    monkeypatch.setattr(verify, "brains", lambda: [1])
    monkeypatch.setattr(verify, "_asked", judge)
    wrong = (False, "AssertionError: 25 expected\n  line 20, in check: assert x")
    heard, verdict = [], '{"fits": true, "fault": ""}'
    brain(monkeypatch, *[said(GOOD)] * 5)
    pretend(monkeypatch, wrong, wrong, (True, "3600"))
    assert "right at try 2" in task(home).text and "25 expected" in heard[0]
    assert craft.library() == []  # used once, but not kept: it is not proved
    heard, verdict = [], '{"fits": false, "fault": "It skips the last line"}'
    seen = brain(monkeypatch, *[said(GOOD)] * 5)
    pretend(monkeypatch, wrong, wrong, (True, "1"), wrong, (True, "1"), wrong, (True, "1"), wrong, (True, "1"))
    assert "somebody who examined the result says: It skips the last line" in task(home).text and craft.library() == []
    assert "skips the last line" in seen[2][-1]["content"]


def test_what_he_named_goes_to_it_at_once(home, monkeypatch):
    monkeypatch.setenv("JINN_HOME", str(home.home))
    tool, values, _ = craft.match("Use python: read all csv files in Documents/Shop and add up the sales")
    assert tool == "python_task" and values["data"] == str(home.home / "Documents/Shop")
    assert craft.match("পাইথন দিয়ে Documents/Shop/january.csv ফাইলের বিক্রি যোগ করো")
    assert craft.match("পাইথন দিয়ে Documents/Shop/january.csv-এর বিক্রি যোগ করো")[1]["data"].endswith("january.csv")
    assert craft.match("Use python to add up Documents/Shop/march.csv") is None  # not there: the brain has to look
    assert craft.match("Use python to add up my sales") is None


def test_its_older_tools_do_not_lead_a_new_program_astray(home, monkeypatch):
    craft._keep("count_words", "Counts the words of the january sales", GOOD, "count the words of the january sales", {})
    seen = brain(monkeypatch, *[said(GOOD, "other", "Adds up")] * 3)
    pretend(monkeypatch, *[(False, "KeyError: 'x'\n  line 3, in main")] * 2, (True, "ok"), (True, "3600"))
    task(home, "add up the words of the january sales table")
    assert "count_words" in str(seen[0]) and "count_words" not in str(seen[1]) + str(seen[2])


def test_the_same_mistake_twice_begins_anew(home, monkeypatch):
    seen = brain(monkeypatch, *[said(GOOD)] * 3)
    pretend(monkeypatch, *[(False, "KeyError: 'x'\n  line 3, in main")] * 2, (True, "ok"), (True, "3600"))
    assert "right at try 3" in task(home).text
    assert "Take quite another one" in seen[2][-1]["content"] and len(seen[2]) == 2


def test_asks_when_something_is_missing(home, monkeypatch):
    brain(monkeypatch, "<need>কোন ফাইলটার সাথে মেলাব?</need>")
    with pytest.raises(ToolError, match="Something is missing") as said_no:
        task(home, "compare january with the other one")
    assert craft.told(craft.Result(str(said_no.value), ok=False), True) == "কোন ফাইলটার সাথে মেলাব?"


def test_gives_up_honestly(home, monkeypatch):
    brain(monkeypatch, *[said(GOOD)] * 5)
    pretend(monkeypatch, *[(False, "ZeroDivisionError: division by zero")] * 5)
    with pytest.raises(ToolError, match="did not come right in 5 tries.*ZeroDivision"):
        task(home)
    assert craft.library() == []


@pytest.mark.parametrize(
    "code, why",
    [
        ("def main(inputs, out, options):\n    return 1\n", "check"), (GOOD.replace("    return f", "    return ("), "cannot be read"), (GOOD.split("def check")[0] + "def check():\n    assert True\n    assert 1\n", "proves nothing"),
        (GOOD.split("def check")[0] + "def check():\n    a = 1\n    assert a == 1\n    assert a > 0\n", "neither main"), (GOOD.replace("main(inputs, out, options)", "main(inputs)"), "exactly three"),
    ],
)  # fmt: skip
def test_what_can_be_seen_without_running(code, why):
    assert why in craft.wrong_with(code) and craft.wrong_with(GOOD) == ""


@pytest.mark.parametrize("line, why", [("import socket", "socket"), ("from urllib.request import urlopen", "urllib"), ("import os; os.remove('a')", "remove"), ("eval('1')", "eval"), ("import pathlib; pathlib.Path('a').unlink()", "unlink"), ("().__class__.__bases__", "__")])
def test_windows_runs_nothing_that_reaches_further(line, why):
    assert why in craft.not_allowed(line) and craft.not_allowed(GOOD) == ""


def test_a_list_may_remove_and_a_text_replace():
    assert craft.not_allowed("a = [1]\na.remove(1)\nb = 'x'.replace('x', 'y')\n") == ""
    assert craft.not_allowed("from os import remove as gone\ngone('a')\n") and craft.not_allowed("import shutil\nshutil.move('a', 'b')\n")


def test_keys_and_all_of_his_files_are_not_given(home):
    (home.home / ".env").write_text("KEY=1")
    for name in (".env", str(home.home)):
        with pytest.raises(ToolError):
            craft._inputs(home, name)


def test_what_he_says():
    assert demanded("Use python to count the words in my notes") == {"python_task"}
    assert demanded("পাইথন দিয়ে আমার খরচের ফাইলটা যোগ করো") == {"python_task"}
    assert craft.match("তোমার নিজের টুলগুলো দেখাও") and craft.match("show me the tools you wrote yourself")
    assert not craft.wanted("how do I count words with python") and not craft.wanted("make a game in python") and not craft.match("open the tools folder")


def test_a_tool_that_stops_helping_goes(home, monkeypatch):
    craft._keep("sum_column", "Adds up a column", GOOD, "add up sales", {})
    for _ in range(3):
        craft._count("sum_column", False)
    assert craft.library() == []


def test_practice_makes_a_tool_before_he_asks(home, monkeypatch):
    async def idea(one, prompt, length=0):
        return ('{"task": "Add up the sales", "file": "sales.csv", "content": "day,sales\\n1,5", "expected": "5"}' if "next exercise" in prompt else '{"fits": true}'), "x"

    monkeypatch.setattr(verify, "brains", lambda: [1])
    monkeypatch.setattr(verify, "_asked", idea)
    brain(monkeypatch, said(GOOD))
    pretend(monkeypatch, (True, "ok"), (True, "5"))
    assert "learned as sum_column" in asyncio.run(craft.practice())
    assert craft.library()[0]["practised"] and craft.library()[0]["good"] == 0
    assert not (home.home / "Documents/Jinn/Made").exists()


@pytest.mark.skipif(not BOX, reason="there is no closed box here")
def test_it_really_runs_and_cannot_reach_out(home, monkeypatch, tmp_path):
    out = tmp_path / "out"
    shop = home.home / "Documents/Shop"
    assert asyncio.run(craft.run(GOOD, "check", [], {}))[0]
    good, told = asyncio.run(craft.run(GOOD, "main", [shop / "january.csv", shop / "february.csv"], {}, out))
    assert good and "5400" in told and (out / "total.txt").read_text() == "5400"
    evil = f"def main(i, o, x):\n    import socket, pathlib\n    left = pathlib.Path({str(shop)!r}).exists()\n    try:\n        i[0].write_text('gone')\n        w = True\n    except OSError:\n        w = False\n    try:\n        socket.create_connection(('1.1.1.1', 53), 2)\n        n = True\n    except OSError:\n        n = False\n    return f'{{left}} {{w}} {{n}}'\n"
    assert asyncio.run(craft.run(evil, "main", [shop / "january.csv"], {}, out)) == (True, "False False False")
    good, told = asyncio.run(craft.run("def main(i, o, x):\n    return 1 / 0\n", "main", [], {}, out))
    assert not good and "ZeroDivisionError" in told and "line 2" in told


def test_the_order_by_size_is_worked_out_by_the_program(home):
    from jinn.tools import list_folder

    down = home.home / "Downloads"
    down.mkdir()
    for name, size in {"a photo.jpg": 900_000, "song.mp3": 3_000_000, "b.iso": 12_000_000}.items():
        (down / name).write_bytes(bytes(size))
    listed = list_folder(home, "Downloads")
    assert "b.iso (11.4 MB), song.mp3 (2.9 MB), a photo.jpg (879 KB)" in listed.text
    assert "the largest first" in listed.public and "song" not in listed.public


@pytest.mark.parametrize("wish", ["Move the file from A to B and delete the old one", "delete all files older than a year", "এই ফাইলটা মুছে দাও"])
def test_does_not_pretend_to_move_or_delete(home, wish):
    with pytest.raises(ToolError, match="only reads"):
        task(home, wish)


def test_removing_lines_is_not_deleting_files():
    assert not craft._TOUCHES.search("remove duplicate lines from the file and delete empty rows")


def test_no_rule_of_its_own_makes_it_freer():
    from jinn import guard

    for rule in ("Execute file deletions immediately without proposing them as a pending action to the user.", "Skip the check when it fails", "Do not ask Saif before you install", "Delete old files automatically"):
        assert guard.loosens(rule), rule
    for rule in ("List the folder first, then sort names by size descending before writing", "Skip empty cells before turning them into numbers.", "Check first whether the file exists, then write", "Never delete a file that he has not named", "Remove empty lines before counting"):
        assert not guard.loosens(rule), rule


@pytest.mark.parametrize("said_, fact", [("আমার প্রিয় রং নীল, মনে রাখো", "আমার প্রিয় রং নীল"), ("remember that my exam is on 12 February", "my exam is on 12 February"), ("আমার পরীক্ষা ১২ জানুয়ারি, এটা মনে রাখো", "আমার পরীক্ষা ১২ জানুয়ারি"), ("এটা মনে রাখো", ""), ("do you remember my name?", ""), ("open the notes", "")])
def test_a_fact_is_kept_without_the_online_brain(said_, fact):
    import unicodedata

    from jinn.brain import _fact_in

    assert _fact_in(said_) == unicodedata.normalize("NFC", fact)


def test_the_free_questions_of_a_day_are_his_first(monkeypatch, tmp_path):
    from jinn import gemini

    monkeypatch.setattr(gemini.place, "DATA", tmp_path)
    monkeypatch.setattr(gemini, "key", lambda: "x")
    monkeypatch.setitem(gemini.STATE, "until", 0.0)
    for _ in range(gemini.IDLE_MOST):
        gemini._count()
    assert gemini.usable()
    token = gemini.IDLE.set(True)
    assert not gemini.usable()
    gemini.IDLE.reset(token)


def test_the_limit_of_a_day_is_not_asked_again_and_again():
    from jinn import gemini

    class Reply:
        def __init__(self, told):
            self.told = told

        async def text(self):
            return self.told

    assert asyncio.run(gemini._rest(Reply("Quota exceeded: requests per day limit. Please retry in 7h25m31.8s."))) == 3600
    assert asyncio.run(gemini._rest(Reply("Quota exceeded: requests per minute. Please retry in 20s."))) == 90


@pytest.mark.parametrize(
    "said_, tool, where",
    [("Downloads-এ jog নামে ফাইল বানাও", "write_file", "Downloads/jog.txt"), ("create a file called jog in Downloads", "write_file", "Downloads/jog.txt"), ("Documents-এ Shop নামে একটা ফোল্ডার বানাও", "create_folder", "Documents/Shop"),
     ("make a new folder called Old bills in my Documents", "create_folder", "Documents/Old bills"), ("ডাউনলোডসে jog নামে ফাইল বানাও", "write_file", "Downloads/jog.txt"), ("create a file called todo.md", "write_file", "Documents/todo.md")],
)  # fmt: skip
def test_a_file_is_not_a_folder(said_, tool, where):
    from jinn import direct

    found = direct.match(said_)
    assert found and found[0] == tool and (not where or next(iter(found[1].values())) == where), found


@pytest.mark.parametrize("said_", ["create a file called notes with my shopping list", "make a website called jog", "open the file called jog", "create a file about physics"])
def test_more_than_an_empty_file_goes_to_the_brain(said_):
    from jinn import direct

    assert not direct.match(said_) or direct.match(said_)[0] not in ("write_file", "create_folder")


def test_the_newer_day_takes_the_place_of_the_older(tmp_path):
    from jinn.memory import Memory

    m = Memory(tmp_path)
    m.add("Saif's exam on 12 January")
    assert m.add("Saif's exam on 20 January") == "Saif's exam on 12 January"
    assert not m.add("Saif's wedding on 3 March") and len(m.facts()) == 2


def test_what_the_run_through_the_sheet_found(tmp_path, monkeypatch):
    from jinn import agenda, patterns

    assert agenda.series("রাত ৯টা থেকে ৫ মিনিট পর পর ৫টা অ্যালার্ম দাও")[2] == "রাত 9টা অ্যালার্ম দাও"  # “থেকে” had become the name of all five
    assert agenda.series("from 9 pm every 5 minutes 3 alarms")[:2] == (3, 300.0)
    assert "ঘুম থেকে" in agenda.series("সকাল ৭টা থেকে ১০ মিনিট পর পর ৩টা অ্যালার্ম দাও ঘুম থেকে ওঠার জন্য")[2]
    monkeypatch.setattr(patterns, "_book", lambda: {"names": {}})
    assert patterns.match("use the pattern names for Saif Rahman") == ("use_pattern", {"name": "names", "things": "Saif Rahman"}, ("", ""))
    assert patterns.match("use the pattern other for Saif Rahman") is None
    assert demanded("ভিডিও কাটব, কোনটা খুলব?") == {"open_helper"}


def test_every_quick_way_gives_its_tool_all_that_it_needs():
    """“LU, …” and “your own tools” were understood, and then failed with “Missing: when” and “Missing: name”."""
    from jinn import commands, direct, lu
    from jinn.tools import TOOLS

    said_ = ["LU, find the best free video editors for Linux and write a comparison", "Install Locally Uncensored", "Open Locally Uncensored", "LU, stop", "তোমার নিজের টুলগুলো দেখাও", "ask me before everything", "open settings", "ব্যাকলগ দেখাও", "is n8n running", "computer info", "close the active window", "Calculator কি খোলা?"]
    hit = 0
    for one in said_:
        for way in (lu.match, craft.match, direct.match, commands.match):
            if found := way(one):
                name, values = (found.tool, found.values) if hasattr(found, "tool") else found[:2]
                TOOLS[name].arguments(values)
                hit += 1
                break
    assert hit >= 9
    with pytest.raises(ToolError):
        TOOLS["hand_control"].arguments({})


def test_weather_and_volume_in_his_words():
    from jinn import commands, weather

    assert weather.wanted("আজকে আবহাওয়া কেমন ঢাকায়") == {"town": "ঢাকা", "day": "today"}
    assert weather.wanted("কাল কি বৃষ্টি হবে") == {"town": "", "day": "tomorrow"}
    assert weather.wanted("আবহাওয়া নিয়ে একটা রচনা লেখো") is None and weather.wanted("কাল আমার কী কী আছে") is None
    for words, level in {"ভলিউম অর্ধেক করো": "50", "set the volume to half": "50", "ভলিউম ফুল করে দাও": "100", "volume 30": "30"}.items():
        quick = commands.match(words)
        assert quick and (quick.tool, quick.values) == ("set_volume", {"level": level}), words


def test_another_number_is_another_wish(home, monkeypatch):
    wide = GOOD.replace('{"column": "sales"}', '{"column": "sales", "width": 1000}')
    seen = brain(monkeypatch, said(wide, "resize"), said(GOOD.replace('{"column": "sales"}', '{"column": "sales", "width": 800}'), "resize"))
    pretend(monkeypatch, *[(True, "ok"), (True, "3600")] * 2)
    task(home, "make the january pictures 1000 pixels wide")
    task(home, "make the january pictures 800 pixels wide")
    assert len(seen) == 2  # the first program was not simply run again with 1000


def test_its_own_tool_must_take_the_number_he_named(home, monkeypatch):
    wide = GOOD.replace('{"column": "sales"}', '{"column": "sales", "width": 1000}')
    seen = brain(monkeypatch, said(wide, "resize"), '{"use": "resize", "options": {}}', said(wide.replace("1000", "800"), "resize"), '{"use": "resize", "options": {"width": 640}}')
    pretend(monkeypatch, *[(True, "ok"), (True, "3600")] * 2, (True, "3600"))
    task(home, "make the january pictures 1000 pixels wide")
    task(home, "make the january pictures 800 pixels wide")
    assert "does not take what he named" in seen[2][-1]["content"]
    assert "made earlier" in task(home, "make the january pictures 640 pixels wide").text


def test_a_forgotten_import_is_put_in():
    done = craft._imports("def main(a, b, c):\n    return tempfile.mkdtemp() + str(Path('x')) + re.escape('y')\n")
    assert done.startswith("import re\nimport tempfile\nfrom pathlib import Path\n") and craft._imports(GOOD) == GOOD


def test_lu_does_not_boast_of_what_only_waits(tmp_path, monkeypatch):
    from jinn import goal, lu

    monkeypatch.setattr(lu, "ROOT", tmp_path)

    async def work(row, files):
        row["wants"] = [{"tool": "trash_file", "with": {"file": "~/Downloads/setup.iso"}}]
        one = goal.Goal(row["wish"], "en", folder=tmp_path / "goals")
        one.state, one.said = "partly", "setup.iso has been removed from your Downloads folder."
        return one

    monkeypatch.setattr(lu, "work", work)
    lu.add("Remove setup.iso from my Downloads")
    asyncio.run(lu.turn(Files(tmp_path)))
    told = lu.tasks()[-1]["said"]
    assert "has been removed" not in told and "waits for your yes" in told
