"""Edith, the coding agent: works on a copy, tries the project's own tests, puts in only what he accepts, and can take it back."""

import asyncio
import shutil

import pytest

from jinn import coder
from jinn.tools import Files, ToolError

BOX = shutil.which("bwrap") is not None


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(coder, "KEPT", tmp_path / "kept")
    monkeypatch.setitem(coder.STATE, "work", None)
    root = tmp_path / "Projects" / "shop"
    (root / "tests").mkdir(parents=True)
    (root / "shop.py").write_text("def total(prices):\n    return sum(prices[1:])\n\n\ndef names():\n    return ['a']\n")
    (root / "tests/test_shop.py").write_text("from shop import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n")
    (root / ".env").write_text("TOKEN=secret\n")
    return tmp_path


@pytest.fixture
def no_box(monkeypatch):
    """Where the closed box is missing, the tests of the project are played: right when the mistake is mended."""

    async def run(work, root, command, seconds=90):
        good = "sum(prices)" in (work / "shop.py").read_text() if (work / "shop.py").exists() else True
        return (0, "1 passed in 0.01s") if good else (1, "FAILED tests/test_shop.py::test_total\n1 failed in 0.01s")

    monkeypatch.setattr(coder, "run_in", run)


def says(*answers):
    left = list(answers)

    async def ask(messages, step):
        return left.pop(0) if left else "<done>nothing more</done>"

    return ask


def work(home, *answers, task="total() leaves out the first price", mode="do"):
    one = coder.Work(home / "Projects" / "shop", task, mode, ask=says(*answers))
    asyncio.run(one.go())
    return one


EDIT = '<edit path="shop.py"><old>    return sum(prices[1:])</old><new>    return sum(prices)</new></edit>'


def test_mends_on_a_copy_and_the_project_stays_as_it_is(home, no_box):
    one = work(home, '<plan>\n- [ ] mend it\n</plan>\n<read path="shop.py"/>', EDIT, "<done>total counts every price now</done>")
    assert one.state == "done" and one.good_before is False and one.good_after is True
    assert "prices[1:]" in (home / "Projects/shop/shop.py").read_text()  # not touched yet
    assert [c["path"] for c in one.changes()] == ["shop.py"]
    one.close()


def test_puts_in_and_takes_back(home, no_box):
    one = work(home, EDIT, "<done>done</done>")
    assert one.put_in()["in"] == ["shop.py"]
    assert "sum(prices)" in (home / "Projects/shop/shop.py").read_text()
    assert coder.take_back()["back"] == ["shop.py"]
    assert "prices[1:]" in (home / "Projects/shop/shop.py").read_text()


def test_what_he_changed_meanwhile_is_not_overwritten(home, no_box):
    one = work(home, EDIT, "<done>done</done>")
    (home / "Projects/shop/shop.py").write_text("# he was here\n")
    told = one.put_in()
    assert told["not"] == ["shop.py"] and (home / "Projects/shop/shop.py").read_text() == "# he was here\n"


def test_a_refused_piece_stays_out(home, no_box):
    one = work(home, EDIT + '<edit path="shop.py"><old>    return [\'a\']</old><new>    return [\'b\']</new></edit>', "<done>done</done>")
    assert len(coder.pieces(one.old("shop.py"), (one.copy / "shop.py").read_text())) in (1, 2)
    text = coder.compose("a\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk\nl\n", "A\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk\nL\n", {0})
    assert text.startswith("a\n") and text.endswith("L\n")
    one.close()


def test_done_is_not_believed_while_the_tests_fail(home, no_box):
    one = work(home, '<write path="notes.md">hello</write>', "<done>all good</done>", EDIT, "<done>now it is</done>")
    assert one.state == "done" and one.good_after is True
    one.close()


def test_keys_are_neither_copied_nor_read(home, no_box):
    one = work(home, '<read path=".env"/>', EDIT, "<done>x</done>")
    assert not (one.copy / ".env").exists() and "secret" not in str(one.talk)
    assert "not read" in str(one.talk)
    one.close()


@pytest.mark.parametrize("path", ["../../outside.txt", "/tmp/outside.txt", ".env", "node_modules/x.js"])
def test_nothing_outside_the_copy_is_written(home, no_box, path):
    one = work(home, f'<write path="{path}">x</write>', EDIT, "<done>x</done>")
    assert [c["path"] for c in one.changes()] == ["shop.py"] and not (home / "outside.txt").exists()
    one.close()


def test_only_looking_changes_nothing(home, no_box):
    one = work(home, EDIT, "<run>echo hi</run>", "<done>total sums the prices, but leaves out the first one</done>", mode="ask")
    assert one.state == "done" and not one.changes() and "first" in one.said
    one.close()


def test_a_question_waits_for_him(home, no_box):
    one = work(home, "<ask>Which currency?</ask>")
    assert one.state == "asks" and one.question == "Which currency?"
    one.close()


def test_going_in_circles_is_ended(home, no_box):
    one = work(home, *['<edit path="shop.py"><old>not there at all</old><new>x</new></edit>'] * 14)
    assert one.state == "failed" and "circles" in one.said
    one.close()


def test_edits_find_their_place_also_when_the_depth_is_wrong():
    text, wrong = coder.put("class A:\n    def f(self):\n        return 1\n", "def f(self):\n    return 1", "def f(self):\n    return 2")
    assert not wrong and text == "class A:\n    def f(self):\n        return 2\n"
    assert "2 times" in coder.put("a\na\n", "a", "b")[1]


def test_what_he_says_reaches_edith():
    assert coder.wanted("Edith, fix the bug in my shop project")
    assert coder.wanted("এডিথ, আমার shop প্রজেক্টে টেস্ট যোগ করো")
    assert not coder.wanted("open the project folder") and not coder.wanted("what is a project")


def test_which_project(home):
    files = Files(home)
    assert coder._project(files, "shop") == home / "Projects" / "shop"
    with pytest.raises(ToolError):
        coder._project(files, "nowhere")


def test_a_new_project_gets_its_folder(home, monkeypatch):
    files = Files(home)
    monkeypatch.setattr(coder, "online", says('<write path="main.py">print(1)</write>', "<done>made</done>", "<done>made, not tried</done>"))

    async def go():
        result = await coder.code_project(files, "Make a new small calculator project from scratch", "calc")
        await coder.STATE["task"]
        return result

    assert asyncio.run(go()).ok
    one = coder.STATE["work"]
    assert one.state == "done" and [c["path"] for c in one.changes()] == ["main.py"]
    assert (home / "Documents/Jinn/calc").is_dir() and not list((home / "Documents/Jinn/calc").iterdir())
    one.close()


@pytest.mark.skipif(not BOX, reason="there is no closed box here")
def test_the_box_has_no_internet_and_none_of_his_files(home):
    async def go():
        root = home / "Projects" / "shop"
        copy = home / "copy"
        shutil.copytree(root, copy)
        return await coder.run_in(copy, root, f"ls {home} 2>&1; python3 -c \"import socket; socket.create_connection(('1.1.1.1', 53), 2)\" 2>&1 | tail -1; ls")

    code, out = asyncio.run(go())
    assert "Projects" not in out and "shop.py" in out and ("unreachable" in out.lower() or "Error" in out)


@pytest.mark.parametrize(
    "inside, given",
    [
        ("<old>\na = 1\n</old>\n<new>\na = 2\n</new>", {}), ("<old>a = 1</old><new>a = 2", {}), ("<old>a = 1<new>a = 2</new>", {}), ("<search>a = 1</search><replace>a = 2</replace>", {}),
        ("<<<<<<< SEARCH\na = 1\n=======\na = 2\n>>>>>>> REPLACE", {}), ("", {"old": "a = 1", "new": "a = 2"}), ("-a = 1\n+a = 2\n", {}), ("<old>\na = 1\n</new>\n<a = 2\n", {}), ("<old>a = 1\n</old><new>a = 2\n</old>", {}),
    ],
)  # fmt: skip
def test_an_edit_is_understood_however_it_is_written(inside, given):
    assert coder.pairs_in(inside, given) == [("a = 1", "a = 2")]


def test_several_changes_in_one_edit_and_none_at_all():
    assert coder.pairs_in("<old>a</old><new>b</new><old>c</old><new>d</new>", {}) == [("a", "b"), ("c", "d")]
    assert coder.pairs_in("just change it", {}) == []


def test_the_projects_own_folder_before_the_name_is_taken_off(home):
    one = coder.Work(home / "Projects" / "shop", "x")
    assert one._path("shop/shop.py") == one.copy.resolve() / "shop.py"
    one.close()


def test_other_names_for_run():
    assert coder.acts("<bash>ls</bash>") == [("run", {}, "ls")]


def test_an_answer_counts_also_when_it_wants_to_run_something_after_it(home, monkeypatch):
    said = "The function total takes pairs of price and count, multiplies each and adds them up; for an empty list it is 0."
    monkeypatch.setattr(coder, "online", says('<read path="shop.py"/>', said + "<bash>pytest</bash>"))
    one = coder.Work(home / "Projects" / "shop", "How does total work?", "ask")
    asyncio.run(one.go())
    assert one.state == "done" and one.said == said
    one.close()


def test_every_line_keeps_its_depth_when_the_brain_wrote_them_all_alike():
    text = "def find(stock, name):\n    for item in stock:\n        if item == name:\n            return item\n    return stock[0]\n"
    out, wrong = coder.put(text, "    if item == name:\n        return item\n    return stock[0]", "    if item == name:\n        return item\n    return None")
    assert not wrong and out == text.replace("stock[0]", "None")


def test_tags_that_were_never_closed_or_with_the_wrong_word():
    said = '<write path="a.css">a { b: c }\n</style>\n<write path="b.js">let x = "<b>";\n</script>\n<run>ls</write>\n<done>made'
    assert coder.acts(said) == [("write", {"path": "a.css"}, "a { b: c }"), ("write", {"path": "b.js"}, 'let x = "<b>";'), ("run", {}, "ls"), ("done", {}, "made")]
    assert coder.acts('<write path="a.html"><html>\n<body></body>\n</html></write>') == [("write", {"path": "a.html"}, "<html>\n<body></body>\n</html>")]
    assert coder.acts('<write path="a.py">x = 1\ny =')[0][1]["cut"] == "yes"
    assert coder.acts('<read path="a.py"/><read path="b.py">')[1] == ("read", {"path": "b.py"}, "")


def test_a_remark_is_no_file(home):
    one = coder.Work(home / "Projects" / "shop", "x")
    assert not one._change("write", {"path": "new.js"}, "Written (overwrites previous)")[1] and not (one.copy / "new.js").exists()
    one.close()


def test_an_answer_before_the_file_was_read_does_not_count(home, monkeypatch):
    monkeypatch.setattr(coder, "online", says('<read path="shop.py"/><done>It sums the prices, I believe.</done>', "<done>It multiplies price and count.</done>"))
    one = coder.Work(home / "Projects" / "shop", "How does total work?", "ask")
    asyncio.run(one.go())
    assert one.said == "It multiplies price and count."
    one.close()
