"""LU: works alone, keeps its tasks over a restart, asks for what it may not do, and learns only what proves itself."""

import asyncio
import json
import time
from datetime import datetime, timedelta

import pytest

from jinn import goal, lu, play, server  # noqa: F401
from jinn.tools import TOOLS, Files, Result

PROVED = {"demands": [{"demand": "all", "state": "proved", "by": [1], "why": "seen"}]}


@pytest.fixture(autouse=True)
def own(tmp_path, monkeypatch):
    monkeypatch.setattr(lu, "ROOT", tmp_path / "lu")
    monkeypatch.setattr(play, "NEWS", [])
    monkeypatch.setattr(lu, "SETTINGS", {"lu_brain": "here", "share": True})
    (tmp_path / "home/Documents").mkdir(parents=True)
    return Files(tmp_path / "home")


def brain(monkeypatch, *answers):
    left, seen = list(answers), []

    async def say(messages, deep, role):
        seen.append((messages[0]["content"], messages[1]["content"], role))
        return json.dumps(left.pop(0), ensure_ascii=False)

    monkeypatch.setattr(lu, "_here", say)
    return seen


def do(tool, **given):
    return {"do": [{"tool": tool, "with": given}]}


def test_works_alone_writes_only_into_its_own_folder_and_tells_him(own, monkeypatch):
    brain(monkeypatch, do("write_file", file="../../secret/list.txt", content="one"), {"done": "The list is ready."}, PROVED)
    lu.add("make a list of my files")
    assert asyncio.run(lu.turn(own)) == "done"
    assert (own.home / "Documents/Jinn/LU/list.txt").read_text().strip() == "one" and not (own.home / "secret").exists()
    (task,) = lu.tasks()
    assert task["state"] == "done" and task["said"] == "The list is ready." and "has finished" in play.NEWS[0]["en"]
    assert asyncio.run(lu.turn(own)) == ""  # and not a second time


def test_what_it_may_not_do_waits_for_his_yes(own, monkeypatch):
    done = []

    async def trash(files, file):
        done.append(file)
        return Result("In the trash")

    monkeypatch.setattr(TOOLS["trash_file"], "run", trash)
    monkeypatch.setattr(TOOLS["trash_file"], "confirm", None)
    brain(monkeypatch, do("trash_file", file="old.iso"), {"done": "It waits for your yes."}, PROVED)
    lu.add("remove the old iso from downloads")
    asyncio.run(lu.turn(own))
    assert not done and lu.tasks()[0]["wants"] == [{"tool": "trash_file", "with": {"file": "old.iso"}}]
    assert "Not done yet, it waits for your yes: trash file old.iso" in lu.tasks()[0]["said"]
    asyncio.run(lu.lu(own, "yes"))
    assert done == ["old.iso"] and lu.tasks()[0]["wants"] == []


def test_the_brain_here_sees_what_it_read(own, monkeypatch):
    (own.home / "Documents/notes.txt").write_text("Order more pens")
    seen = brain(monkeypatch, do("read_file", file="Documents/notes.txt"), do("write_file", file="Documents/todo.txt", content="Order more pens"), do("read_file", file="Documents/todo.txt"), {"done": "Written."}, PROVED)
    lu.add("write my to-do list out of the notes")
    asyncio.run(lu.turn(own))
    assert "Order more pens" in seen[1][1] and "Documents/Jinn/LU/todo.txt" in seen[2][1] and lu.tasks()[0]["state"] == "done"


def test_a_rule_comes_out_of_a_fault_is_used_and_goes_when_it_does_not_help(own, monkeypatch):
    rule = "List the folder first and take the exact names out of the list before reading a file."
    brain(monkeypatch, do("read_file", file="nothing.txt"), {"done": "There is none."}, PROVED, {"rule": rule, "because": "guessed a name"})
    lu.add("read the notes of the physics folder")
    asyncio.run(lu.turn(own))
    assert lu.tasks()[0]["learned"] == rule and lu.rules()[0]["rule"] == rule
    seen = brain(monkeypatch, do("list_folder", folder="Documents"), {"done": "Read."}, PROVED)
    lu.add("read the notes of the chemistry folder")
    asyncio.run(lu.turn(own))
    assert rule in seen[0][0] and lu.rules()[0]["good"] == 1
    for _ in range(4):
        lu._proved([lu.rules()[0]["id"]] if lu.rules() else [], False)
    assert lu.rules() == []


def test_a_smooth_run_teaches_nothing_new(own, monkeypatch):
    seen = brain(monkeypatch, do("list_folder", folder="Documents"), {"done": "Two files are in it."}, PROVED)
    lu.add("what is in my documents")
    asyncio.run(lu.turn(own))
    assert len(seen) == 3 and lu.rules() == []


def test_comes_again_at_its_hour_and_is_there_after_a_restart(own, monkeypatch):
    brain(monkeypatch, do("list_folder", folder="Documents"), {"done": "News."}, PROVED)
    row = lu.add("collect the news", datetime.now() - timedelta(minutes=1), "day")
    asyncio.run(lu.turn(own))
    (task,) = lu.tasks()
    assert task["state"] == "waiting" and task["last"] == "done" and 86000 - 200 < task["at"] - row["at"] < 86800 and task["at"] > time.time()


def test_the_same_twice_is_one(own):
    assert lu.add("collect the news")["id"] == lu.add("collect  the news")["id"] and len(lu.tasks()) == 1


@pytest.mark.parametrize(
    "said, do_, what",
    [
        ("LU, find the best free video editors and write a comparison", "task", "find the best free video editors and write a comparison"),
        ("এলইউ, আমার ডাউনলোডসে কী আছে তার একটা তালিকা বানাও", "task", ""), ("LU stop", "stop", ""), ("LU, do it", "yes", ""), ("LU কী করছ", "list", ""), ("LU কী করছ?", "list", ""), ("LU, what did you find?", "list", ""),
        ("open Locally Uncensored", "open program", ""), ("Locally Uncensored open koro", "open program", ""), ("install Locally Uncensored", "install program", ""), ("Locally Uncensored ইনস্টল করো", "install program", ""), ("LU use llama3.1:8b", "model", "llama3.1:8b"),
    ],
)  # fmt: skip
def test_what_he_says_to_it(said, do_, what):
    name, values, _ = lu.match(said)
    assert name == "lu" and values["do"] == do_ and (not what or values["what"] == what)


@pytest.mark.parametrize("said", ["lunch time", "open the terminal", "Lucy is my friend", "what is a local agent"])
def test_others_are_not_meant(said):
    assert lu.match(said) is None


def test_a_time_in_the_sentence(own):
    _, values, _ = lu.match("LU, every day at 9 pm collect news about cricket")
    asyncio.run(lu.lu(own, **values))
    (task,) = lu.tasks()
    assert task["repeat"] and datetime.fromtimestamp(task["at"]).hour == 21 and "cricket" in task["wish"]


def test_the_file_of_its_makers_and_its_fingerprint():
    a, b = "a" * 64, "b" * 64
    html = f'<a href="/x/releases/download/v3.1.9/App_3.1.9_amd64.AppImage.tar.gz">..</a> sha256:{a} 90 MB <a href="/x/releases/download/v3.1.9/App_3.1.9_amd64.AppImage">.. sha256:{b} sha256:{b} 128 MB <a href="/x/releases/download/v3.1.9/App_3.1.9_amd64.AppImage.sig">sha256:{a}'
    one = lu._read_release(html, "_amd64.AppImage")
    assert one["sha256"] == b and one["size"] == 128_000_000 and one["url"].startswith("https://github.com/PurpleDoubleD/locally-uncensored/releases/download/v3.1.9/")
    with pytest.raises(lu.ToolError):
        lu._read_release(html.replace("sha256", "md5"), "_amd64.AppImage")


def test_a_brain_cannot_give_it_a_task_or_an_hour_that_he_did_not_name(own):
    own.asked = "LU কী করছ?"
    assert asyncio.run(lu.lu(own, "task", "report what you do", "every day at 9 pm")).title == "LU" and lu.tasks() == []
    own.asked = "let LU look for video editors"
    asyncio.run(lu.lu(own, "task", "look for video editors", "every day at 9 pm"))
    assert lu.tasks()[0]["repeat"] == ""
