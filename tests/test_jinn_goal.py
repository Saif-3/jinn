"""The mind for whole tasks (goal.py), with a made brain: every answer of it is written down here."""

import asyncio
import json

import pytest

from jinn import goal, server  # noqa: F401  (the server brings every tool)
from jinn.tools import TOOLS, Result


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(goal, "FOLDER", tmp_path / "goals")
    monkeypatch.setitem(goal.STATE, "goal", None)


PROVED = {"demands": [{"demand": "all", "state": "proved", "by": [1], "why": "seen"}], "false": ""}


def run(wish, answers, results=None, language="en", old=None):
    """What the brain says one after the other; what the tools give; and all that was seen on the way."""
    seen = {"events": [], "used": [], "asked": [], "together": 0}
    answers, now = list(answers), [0]

    async def say(messages, deep, role):
        seen["asked"].append((role, messages[1]["content"], deep))
        role = role.removeprefix("other ")
        one = next((a for a in answers if a[0] == role), None)
        assert one, f"nothing prepared for the {role}"
        answers.remove(one)
        return one[1] if isinstance(one[1], str) else json.dumps(one[1], ensure_ascii=False)

    async def use(name, given):
        now[0] += 1
        seen["together"] = max(seen["together"], now[0])
        await asyncio.sleep(0.01)
        now[0] -= 1
        seen["used"].append((name, given))
        found = (results or {}).get(name, "fine")
        found = found.pop(0) if isinstance(found, list) else found
        return found if isinstance(found, Result) else Result(found, title=name)

    async def emit(event):
        seen["events"].append(event)

    one = old or goal.Goal(wish, language)
    seen["said"], seen["goal"] = asyncio.run(goal.pursue(one, use, say, emit)), one
    return seen


def do(*calls, **more):
    return "worker", {"do": [{"tool": t, "with": w} for t, w in calls], **more}


DONE = ("worker", {"done": "All three are in the note.", "do": []})


def test_looks_plans_does_and_is_examined():
    seen = run(
        "find the largest files and write them into a note",
        [
            do(("find_files", {"name": "a"}), ("list_folder", {"folder": "Downloads"}), plan=[{"step": "Look", "state": "now"}, {"step": "Write", "state": "open"}], say="I look at your downloads."),
            do(("write_file", {"file": "note.txt", "content": "x"}), facts=["the largest is film.mkv"]),
            DONE, ("examiner", PROVED),
        ],
    )  # fmt: skip
    assert seen["said"] == "All three are in the note." and seen["goal"].state == "done"
    assert seen["together"] == 2  # the two that only look went side by side
    assert "the largest is film.mkv" in seen["asked"][2][1] and seen["asked"][0][2] and not seen["asked"][1][2]  # it thinks deeply once, at the beginning
    assert [p["state"] for p in seen["goal"].plan] == ["done", "done"]
    assert any(e.get("say") == "I look at your downloads." for e in seen["events"])


def test_done_is_not_believed_without_proof():
    missing = {"demands": [{"demand": "open the note", "state": "missing", "why": "no such step"}]}
    seen = run("write it and open it", [do(("write_file", {"file": "a", "content": "b"})), DONE, ("examiner", missing), do(("open_file", {"file": "a"})), DONE, ("examiner", PROVED)])
    assert [n for n, _ in seen["used"]] == ["write_file", "open_file"] and seen["goal"].state == "done"
    assert "open the note" in seen["asked"][3][1]


def test_an_examiner_that_cannot_be_understood_proves_nothing_and_the_end_is_honest():
    seen = run("write it", [do(("write_file", {"file": "a", "content": "b"})), *[DONE, ("examiner", "hm"), ("examiner", "well")] * 2, DONE])
    assert seen["goal"].state in ("partly", "done") and seen["goal"].exams == [[], []]


def test_only_one_change_at_a_time_and_looking_comes_first():
    seen = run("tidy", [do(("write_file", {"file": "a", "content": "1"}), ("write_file", {"file": "b", "content": "2"}), ("list_folder", {"folder": "x"})), do(("write_file", {"file": "a", "content": "1"}), ("write_file", {"file": "b", "content": "2"})), DONE, ("examiner", PROVED)])
    assert [n for n, _ in seen["used"]] == ["list_folder", "write_file"]


def test_circles_are_seen_named_and_in_the_end_left():
    same = do(("open_file", {"file": "a"}))
    seen = run("open it", [same] * 12, {"open_file": Result("not there", ok=False)})
    assert seen["goal"].state == "failed" and "again and again" in seen["said"] and len(seen["used"]) <= 7
    assert any("go in circles" in text for _, text, _ in seen["asked"])


def _row(tool, ok=True, out="x", **given):
    return {"tool": tool, "with": given, "ok": ok, "out": out}


def test_what_is_no_circle():
    assert not goal.stuck([_row("read_file", file=str(i)) for i in range(10)])
    assert not goal.stuck([_row("run_code", out="1 failed"), _row("edit_file", a="1"), _row("run_code", out="1 failed"), _row("edit_file", a="2"), _row("run_code", out="passed")])
    assert "take turns" in goal.stuck([_row("a"), _row("b")] * 3)


def test_asks_only_him_and_goes_on_with_his_answer():
    seen = run("write to Rafi", [("worker", {"ask": "Which Rafi, from school or from work?"})])
    one = seen["goal"]
    assert one.state == "asks"
    assert goal.about("the one from school") == "answer"
    one.notes.append("the one from school")
    seen = run("", [do(("recall", {"query": "Rafi"})), DONE, ("examiner", PROVED)], old=one)
    assert "the one from school" in seen["asked"][0][1] and one.state == "done"


def test_a_long_result_is_kept_whole_and_shown_in_part():
    seen = run("read it", [do(("read_file", {"file": "a"})), do(("look_back", {"n": 1, "start": 5000})), DONE, ("examiner", PROVED)], {"read_file": "a" * 5000 + "SECRET PLACE" + "b" * 5000})
    assert "SECRET PLACE" not in seen["asked"][1][1] and "look_back with n=1" in seen["asked"][1][1] and "SECRET PLACE" in seen["asked"][2][1]


def test_what_must_stay_here_is_not_shown_to_the_online_brain():
    seen = run("read it", [do(("read_file", {"file": "a"})), DONE, ("examiner", PROVED)], {"read_file": Result("the private words", "It was read; its content stays on the laptop.")})
    assert not any("the private words" in text for _, text, _ in seen["asked"])


def test_a_scout_reads_much_and_brings_back_little():
    seen = run("compare", [do(("scout", {"question": "What does the guide say?"})), ("scout", {"do": [{"tool": "read_file", "with": {"file": "guide"}}, {"tool": "write_file", "with": {}}]}), ("scout", {"done": "It says 42 (guide)."}), DONE, ("examiner", PROVED)], {"read_file": "long " * 400})
    assert [n for n, _ in seen["used"]] == ["read_file"]  # and it cannot change anything
    last = seen["asked"][3][1]
    assert "It says 42" in last and "long long" not in last


def test_unknown_tools_and_values_are_told_and_not_run():
    seen = run("x", [do(("magic", {}), ("read_file", {"path": "a"})), do(("read_file", {"path": "a"})), DONE, ("examiner", PROVED)])
    assert not seen["used"] and "takes no path" in seen["asked"][2][1]


def test_is_taken_up_after_a_restart():
    one = goal.Goal("find and write")
    one.plan, one.log = [{"step": "Look", "state": "done", "proof": ""}, {"step": "Write", "state": "now", "proof": ""}], [{"n": 1, **_row("list_folder"), "title": ""}]
    one.save()
    back = goal.current()
    assert back.state == "paused" and back.wish == "find and write" and len(back.log) == 1
    assert goal.about("go on") == "go on" and goal.about("চালিয়ে যাও") == "go on" and goal.about("not that, the other folder") == "add" and goal.about("what time is it") == ""


def test_stopping_keeps_it():
    async def go():
        one = goal.Goal("long work")

        async def slow(*_):
            await asyncio.sleep(9)

        async def emit(_):
            pass

        task = asyncio.create_task(goal.pursue(one, slow, slow, emit))
        await asyncio.sleep(0.05)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        return one

    assert asyncio.run(go()).state == "paused" and goal.current().wish == "long work"


def test_what_worked_once_is_shown_the_next_time():
    run("find the big files in downloads and write a note", [do(("find_files", {"name": "big"})), DONE, ("examiner", PROVED)])
    assert "find_files(name: big)" in goal.before("find big files in downloads, write a note") and goal.before("send a mail to Rafi") == ""


@pytest.mark.parametrize(
    "said",
    [
        "Find the three largest files in Downloads, write their names into a note and open the note",
        "আমার ডাউনলোডস দেখো, সব পিডিএফ খুঁজে বের করো, তারপর একটা লিস্ট বানিয়ে সেভ করো",
        "amar downloads dekho, boro file gula khuje ber koro, tarpor ekta note e likhe rakho",
        "Open my physics folder, read chapter 7 and tell me what it is about", "plan it and do it: a page for my shop",
    ],
)  # fmt: skip
def test_a_task_of_several_steps(said):
    assert goal.wanted(said)


@pytest.mark.parametrize("said", ["open youtube and play a song", "কাল সকাল ৭টায় অ্যালার্ম দাও", "switch to the third tab", "add to my list: milk, eggs and bread", "Write a poem about the sea, the moon and the wind", "how do I open a file, read it and close it in Python", "go to downloads"])
def test_a_simple_wish_is_none(said):
    assert not goal.wanted(said)


def test_the_loop_offers_no_tool_that_does_not_exist():
    assert goal.READS <= set(TOOLS) and "work_it_out" in TOOLS


def test_what_is_not_there_is_a_finding_and_no_failure():
    look = do(("find_files", {"name": "contract"}))
    other = do(("list_folder", {"folder": "Documents"}))
    seen = run("find the contract and tell me its date", [look, other, look, other, look, ("worker", {"done": "There is no contract of 2019 in Documents."}), ("examiner", PROVED)], {"find_files": "nothing", "list_folder": "notes.txt"})
    assert seen["goal"].state == "done" and "is not there" in seen["asked"][5][1]


def test_done_true_is_no_answer():
    seen = run("write it", [do(("write_file", {"file": "a", "content": "b"})), ("worker", {"done": True}), DONE, ("examiner", PROVED)])
    assert seen["said"] == DONE[1]["done"] and "has to be the answer itself" in seen["asked"][2][1]


def test_counts_exactly(tmp_path):
    from jinn.tools import Files

    (tmp_path / "log.md").write_text("only said\nfine\nOnly said, only said\n")
    told = asyncio.run(goal.count_in(Files(tmp_path), "log.md", "only said"))
    assert "stands 3 times" in told.text and "in 2 of 3 lines" in told.text
