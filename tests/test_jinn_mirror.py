"""Jinn reads its own code, all of it, and any other project; and Edith's work outlives a restart."""

import asyncio
import json
import re
from pathlib import Path

import pytest

from jinn import brain, coder, desk, journal, mirror
from jinn.tools import Files, Result, ToolError

ROOT = mirror.own_root()


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(coder, "KEPT", tmp_path / "kept")
    monkeypatch.setitem(coder.STATE, "work", None)
    monkeypatch.setattr(mirror, "NOTES_FILE", tmp_path / "mirror.json")
    monkeypatch.setattr(journal, "JOURNAL", journal.Journal(tmp_path / "log"))

    async def shown(files, file):
        return Result(f"open: {file}", show={"look": {"name": Path(file).name}})

    monkeypatch.setattr(desk, "open_file", shown)
    shop = tmp_path / "home/Projects/shop"
    (shop / "src").mkdir(parents=True)
    (shop / "tests").mkdir()
    (shop / "src/money.py").write_text('"""Sums of money, in cents."""\n\n\ndef total(prices):\n    """All prices together."""\n    return sum(prices)\n')
    (shop / "src/shop.py").write_text("import money\n\n\nclass Shop:\n    def bill(self, prices):\n        return money.total(prices)\n")
    (shop / "tests/test_money.py").write_text("from money import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n")
    (shop / "page.js").write_text("/* The page of the shop. */\nconst draw = (x) => {\n  return total(x);\n};\n\nfunction total(a) {\n  return a;\n}\n")
    (shop / ".env").write_text("TOKEN=secret\n")
    return tmp_path / "home"


def _run(files, *args, **kw):
    return asyncio.run(mirror.read_code(files, *args, **kw))


def test_every_file_of_its_own_code_is_read_and_has_its_place():
    found = mirror.known(ROOT)
    here = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.suffix in (".py", ".js", ".css") and not any(x in coder._SKIP or x.startswith(".") for x in p.relative_to(ROOT).parts)}
    assert here - set(found["files"]) == set()  # none is left out
    assert not [n for n, f in found["files"].items() if f.get("wrong")]
    for name in ("src/jinn/brain.py", "src/jinn/ui/panes.js", "src/jinn/mirror.py"):
        assert found["files"][name]["lines"] == len((ROOT / name).read_text("utf-8").splitlines())
    assert found["files"]["src/jinn/ui/app.js"]["area"] == "Page" and found["files"]["src/jinn/guard.py"]["why"] == "the builders' own table"
    assert [x["name"] for x in found["files"]["src/jinn/panes.py"]["names"]].count("windows_inside") == 1
    assert "src/jinn/brain.py" in found["files"]["src/jinn/guard.py"]["by"]
    paper = mirror.report(found)
    assert all(f"**{n}**" in paper for n in found["files"]) and "How it was built" in paper


@pytest.mark.skipif(not (ROOT / "docs/ARCHITECTURE.md").is_file(), reason="the papers are not here")
def test_every_module_stands_in_the_table_of_the_builders():
    book = (ROOT / "docs/ARCHITECTURE.md").read_text("utf-8")
    named = set(re.findall(r"`([\w./-]+)`", book))
    missing = [p.name for p in (ROOT / "src/jinn").glob("*.py") if p.name not in named and not p.name.startswith("__")]
    missing += [p.name for p in (ROOT / "src/jinn/ui").glob("*.js") if p.name not in named and "ui/" not in named]
    assert not missing, f"write into docs/ARCHITECTURE.md what these are for: {missing}"


def test_a_project_of_his_is_sorted_explained_and_searched(home):
    files = Files(home)
    result = _run(files, "map", where="Projects/shop")
    assert "4 files" in result.text and result.read_locally and "secret" not in result.text and "TOKEN" not in result.text
    paper = next((home / "Documents/Jinn/Reports").glob("shop - code map*.md")).read_text()
    assert "Sums of money, in cents." in paper and "money.py" in paper and "## Languages" in paper
    told = _run(files, "explain", "total", "Projects/shop").text
    assert "return sum(prices)" in told and "Called from: shop.py:Shop.bill" in told and "money.py" in told
    assert "src/shop.py:6" in _run(files, "find", r"money\.total", "Projects/shop").text
    with pytest.raises(ToolError):
        _run(files, "find", "nowhere to be seen", "Projects/shop")
    assert "shop.py" in _run(files, "read", "src/money.py", "Projects/shop").text  # who uses it


def test_its_own_code_is_explained_from_the_real_lines(home):
    files = Files(home)
    result = _run(files, "explain", "keep.save")
    assert result.public and "def save(path: Path" in result.text and "Raises ToolError in plain words" in result.text
    assert "panes.py" in _run(files, "explain", "how windows are moved").text
    assert "Freefall" in _run(files, "history").text
    asked = Files(home)
    asked.asked = "এডিথ, জিনের নিজের সোর্স কোড পড়ে ক্লাসিফাই করো"
    result = _run(asked, "map", where="reads-displays-complete")  # a brain had named a folder that he never said
    assert result.title == "Read the code of Jinn" and "নিজের পুরো কোড পড়েছি" in mirror.say(result, True) and "my own code" in mirror.say(result, False)


@pytest.mark.parametrize(("said", "tool"), [
    ("tomar nijer source code ta pore analyse koro", "read_code"), ("জিনের পুরো সোর্স কোড পড়ে ক্লাসিফাই করো", "read_code"), ("Read your own source code and classify it", "read_code"), ("Edith, read Jinn's source code and make a report", "read_code"), ("তোমার নিজের কোডটা বিশ্লেষণ করো", "read_code"),
    ("how does your code read alarms?", None), ("fix the bug in your code", None), ("read the code of my shop project", None), ("আমার কোডটা পড়ো", None), ("read the news", None),
])  # fmt: skip
def test_what_he_says_about_its_code(said, tool):
    found = mirror.match(said)
    assert (found[0] if found else None) == tool, said


def test_a_question_about_its_inside_goes_to_the_code_and_not_to_a_guess():
    for said in ("How does your source code find a window?", "তোমাকে কীভাবে বানানো হয়েছে?", "tomake kivabe banano hoyeche", "how were you built?", "নিজের কোডে অ্যালার্ম কোথায় আছে?"):
        assert brain.demanded(said) == {"read_code"}, said
    assert brain.demanded("what is the capital of France") != {"read_code"}


def test_what_it_learns_from_its_code_rests_on_a_real_line(home):
    async def teacher(prompt):
        name = re.search(r"File: (\S+)", prompt)[1]
        line = next(x for x in (ROOT / name).read_text("utf-8").split("\n") if len(x.strip()) > 40)
        return json.dumps([{"says": "This is how the file begins, and why it is so is told there.", "quote": line.strip()}, {"says": "Something that nobody can find in the file at all.", "quote": "this line does not stand in the file anywhere"}])

    first = asyncio.run(mirror.study(teacher))
    assert "1 things about how it is built" in first
    kept = json.loads(mirror.NOTES_FILE.read_text())["files"]
    (name, one), = kept.items()
    assert one["notes"][0]["quote"] in " ".join((ROOT / name).read_text("utf-8").split("\n")[one["notes"][0]["line"] - 1].split())
    asyncio.run(mirror.study(teacher))
    assert len(json.loads(mirror.NOTES_FILE.read_text())["files"]) == 2  # the next file, not the same again
    for _ in range(mirror.A_DAY):
        last = asyncio.run(mirror.study(teacher))
    assert last == "nothing of its own code to study now"  # so many a day and no more


# ── Edith ─────────────────────────────────────────────────────────────────


def _says(*answers):
    left = list(answers)

    async def ask(messages, step):
        return left.pop(0) if left else "<done>nothing more</done>"

    return ask


def test_what_edith_found_out_is_a_file_of_his(home, monkeypatch):
    async def go():
        monkeypatch.setattr(coder, "online", _says('<read path="src/money.py"/>', "<done>The shop has two parts: money.py adds up, shop.py writes the bill.</done>"))
        await coder.code_project(Files(home), "Read it and classify the files", "Projects/shop", "ask")
        await coder.STATE["task"]

    asyncio.run(go())
    paper = Path(coder.STATE["work"].paper)
    assert paper.parent == home / "Documents/Jinn/Reports" and "money.py adds up" in paper.read_text() and "src/money.py" in paper.read_text()
    assert coder.STATE["work"].shown()["paper"] == str(paper) and journal.JOURNAL.files[-1]["path"] == str(paper)


def test_edith_never_changes_jinn_itself_and_never_takes_another_folder_for_it(home, monkeypatch):
    async def go(task):
        monkeypatch.setattr(coder, "online", _says("<done>read</done>"))
        await coder.code_project(Files(home), task, "Projects/shop", "do")
        coder.STATE["task"].cancel()
        await asyncio.gather(coder.STATE["task"], return_exceptions=True)
        return coder.STATE["work"]

    work = asyncio.run(go("Read Jinn's own source code and classify it"))
    assert work.root == ROOT and work.mode == "plan"
    work.close()


def test_a_restart_in_the_middle_loses_nothing(home, monkeypatch):
    async def go():
        async def ask(messages, step):
            if step == 0:
                return '<write path="notes.md">half of the work\n</write>'
            await asyncio.sleep(60)  # here the computer is switched off

        monkeypatch.setattr(coder, "online", ask)
        await coder.code_project(Files(home), "write notes about the shop", "Projects/shop", "do")
        for _ in range(100):
            await asyncio.sleep(0.05)
            if list((coder.KEPT / "work").glob("*.json")):
                break
        paper = next((coder.KEPT / "work").glob("*.json")).read_text()
        coder.STATE["task"].cancel()
        await asyncio.gather(coder.STATE["task"], return_exceptions=True)
        next((coder.KEPT / "work").glob("*.json")).write_text(paper)  # as it stood when the power went

    asyncio.run(go())
    coder.STATE["work"] = None
    coder.wake()
    work = coder.STATE["work"]
    assert work.state == "stopped" and "closed in the middle" in work.said and (work.copy / "notes.md").read_text() == "half of the work\n" and [c["path"] for c in work.changes()] == ["notes.md"]
    assert coder.match("Edith, go on")[1] == {"do": "continue"} and coder.match("এডিথ চালিয়ে যাও")[1] == {"do": "continue"} and coder.match("go on") is None

    async def again():
        work._ask = _says("<done>finished now</done>", "<done>finished now</done>", "<done>finished now</done>")
        await coder.code_control(Files(home), "continue")
        await coder.STATE["task"]

    asyncio.run(again())
    assert work.state == "done" and "finished now" in work.said
    work.close()
    assert not list((coder.KEPT / "work").iterdir())
