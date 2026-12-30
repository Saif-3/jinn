"""Building from nothing: the map, the shortest way, and that nothing counts which was not examined."""

import ast
import asyncio
import json
import re
import types

import pytest

from jinn import craft, ground, scratch, verify
from jinn.tools import Files, ToolError

P = ground.PARTS


def examine(code: str, part) -> str:
    """The same as in the box, for code that comes from these tests."""
    space = types.ModuleType("solution").__dict__
    try:
        exec(compile(code + "\n\ndef check():\n" + "\n".join("    " + x for x in part.check.splitlines()), part.id, "exec"), space)  # noqa: S102
        space["check"]()
    except Exception as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}" or "failed"
    return ""


@pytest.fixture(autouse=True)
def alone(monkeypatch, tmp_path):
    monkeypatch.setattr(scratch, "ROOT", tmp_path / "scratch")
    monkeypatch.setattr(craft, "ROOT", tmp_path / "craft")

    async def run(code, kind, inputs, options, out=None, seconds=9, beside=None, trusted=False):
        space = types.ModuleType("solution").__dict__
        try:
            exec(compile(code, "x", "exec"), space)  # noqa: S102
            space["check"]()
        except Exception as exc:  # noqa: BLE001
            return False, f"{type(exc).__name__}: {exc}"
        return True, "ok"

    monkeypatch.setattr(craft, "run", run)


def test_the_map_holds_together():
    kinds = json.loads(scratch._LIST.read_text("utf-8"))["kinds"]
    assert len(kinds) == 31 and len(P) >= 45
    assert set(kinds) == {k for p in P.values() for k in p.kinds} and set(kinds) - {"Uncategorized"} == set(scratch._CALLED)
    for p in P.values():
        ast.parse(p.check)
        assert p.check.count("assert") >= 2 and re.search(r"(?m)^(?:def|class) \w", p.spec) and all(n in P for n in p.needs), p.id
    order = scratch.way(list(P), set())
    assert len(order) == len(P) and all(order.index(n) < order.index(i) for i in order for n in P[i].needs)


@pytest.mark.parametrize("id", sorted(P))
def test_an_examination_that_nonsense_passes_is_none(id):
    names = re.findall(r"^(def|class) (\w+)", P[id].spec, re.M)
    stub = "\n".join(f"def {n}(*a, **k):\n    return None" if w == "def" else f"class {n}:\n    def __init__(self, *a, **k): pass\n    def __getattr__(self, n): return lambda *a, **k: None" for w, n in names)
    assert examine(stub, P[id])


def test_the_way_is_the_shortest():
    assert scratch.way(["sql"], {"tokens", "heap"}) == ["b_tree", "expressions", "sql"] or scratch.way(["sql"], {"tokens"}) == ["expressions", "b_tree", "sql"]
    assert scratch.way(["git_objects"], {"sha1", "diff"}) == ["git_objects"] and scratch.way(["git_objects"], {"git_objects"}) == []
    assert scratch.opens("tokens") >= 5 and scratch.opens("bot_brain") == 0


@pytest.mark.parametrize(("said", "tool"), [
    ("Build a database from scratch", "build_from_scratch"), ("শূন্য থেকে একটা সার্চ ইঞ্জিন বানাও", "build_from_scratch"), ("ekta git scratch theke banao", "build_from_scratch"), ("স্ক্র্যাচ থেকে নিউরাল নেটওয়ার্ক তৈরি করো", "build_from_scratch"),
    ("কী কী বানাতে শিখেছ?", "built_from_nothing"), ("What have you learned to build from scratch?", "built_from_nothing"),
    ("open the browser", ""), ("make a website about cats", ""), ("how do I build a database from scratch?", ""), ("make a cake from scratch", ""),
])  # fmt: skip
def test_what_he_means(said, tool):
    got = scratch.match(said)
    assert (got[0] if got else "") == tool


GOOD = '''
class Heap:
    def __init__(self, items=()):
        self._a = list(items)
        for i in range(len(self._a) // 2 - 1, -1, -1):
            self._down(i)
    def __len__(self): return len(self._a)
    def peek(self): return self._a[0]
    def push(self, x):
        a = self._a; a.append(x); i = len(a) - 1
        while i and a[i] < a[(i - 1) // 2]:
            a[i], a[(i - 1) // 2] = a[(i - 1) // 2], a[i]; i = (i - 1) // 2
    def pop(self):
        a = self._a; top = a[0]; last = a.pop()
        if a: a[0] = last; self._down(0)
        return top
    def _down(self, i):
        a, n = self._a, len(self._a)
        while (c := 2 * i + 1) < n:
            if c + 1 < n and a[c + 1] < a[c]: c += 1
            if not a[c] < a[i]: return
            a[i], a[c] = a[c], a[i]; i = c
'''
BAD = GOOD.replace("if c + 1 < n and a[c + 1] < a[c]: c += 1", "pass")


def brains(monkeypatch, *codes):
    asked, left = [], list(codes)

    async def answer(one, prompt, length=0):
        asked.append(prompt)
        if "THE PART" in prompt:
            return f"```python\n{left.pop(0) if left else BAD}```", "One"
        return "Compare both children before going down the tree of a heap.", "Two"

    monkeypatch.setattr(verify, "_asked", answer)
    monkeypatch.setattr(verify, "brains", lambda: [object(), object()])

    async def none(part):
        return ""

    monkeypatch.setattr(scratch, "_idea_of", none)
    return asked


def test_a_mistake_goes_back_and_is_learned_from(monkeypatch):
    asked = brains(monkeypatch, "import heapq\nclass Heap: pass", BAD, '"""A heap."""\nfrom __future__ import annotations\n' + GOOD)
    row = asyncio.run(scratch.build("heap"))
    compile(scratch.code_of("heap"), "part_heap", "exec")
    assert row["proven"] and row["tries"] == 3 and scratch.proven() == {"heap"} and "class Heap" in scratch.code_of("heap")
    asked = [a for a in asked if "THE PART" in a]
    assert "It imports heapq" in asked[1] and "The examination says" in asked[2] and "Somebody else looked at it" in asked[2] and craft.lessons() == ["Compare both children before going down the tree of a heap."]


def test_what_does_not_pass_is_not_kept(monkeypatch):
    brains(monkeypatch)
    row = asyncio.run(scratch.build("heap"))
    assert not row["proven"] and row["fails"] == 1 and row["hint"] and scratch.proven() == set() and scratch.help_for("a priority queue heap") == ""
    assert scratch.next_part() != "heap"  # not at once again
    with pytest.raises(ToolError, match="not proven yet"):
        asyncio.run(scratch.build("shortest_path"))


def test_what_is_proven_is_used_when_he_wants_a_program(monkeypatch):
    brains(monkeypatch, GOOD)
    asyncio.run(scratch.build("heap"))
    assert "class Heap" in scratch.help_for("write a program with a priority queue") and scratch.help_for("write a poem") == ""
    shown = scratch.standing(Files())
    assert "1 of 45" in shown.text and shown.show["tree"]["root"]["children"]


def test_an_idea_with_a_worthless_examination_is_dropped(monkeypatch):
    brains(monkeypatch, GOOD)
    asyncio.run(scratch.build("heap"))
    for needs, check in ((["heap"], "assert 1\nassert 2\nassert 3\nassert 4"), (["heap", "tokens"], "assert 1\nassert 2\nassert 3\nassert 4\nassert 5")):
        async def answer(one, prompt, length=0, needs=needs, check=check):
            return json.dumps({"id": "x", "name": "X", "spec": "def x(a)\nGives a", "check": check, "needs": needs}), "One"

        monkeypatch.setattr(verify, "_asked", answer)
        assert "worth nothing" in asyncio.run(scratch.idea()) and "x" not in scratch.parts()


def test_proven_parts_and_lessons_go_to_the_other_computer(monkeypatch, tmp_path):
    from jinn import carry

    brains(monkeypatch, GOOD)
    monkeypatch.setattr(scratch, "ROOT", tmp_path / "one/scratch")
    asyncio.run(scratch.build("heap"))
    (tmp_path / "one/learning").mkdir()
    (tmp_path / "one/learning/taught.json").write_text(json.dumps([{"id": "a", "rule": "notes go into Notes", "steps": []}]), "utf-8")
    carry.pack(tmp_path / "x.zip", data=tmp_path / "one")
    came = carry.take(tmp_path / "x.zip", data=tmp_path / "two")
    assert came["parts built from nothing"] == 1 and came["learning/taught.json"] == 1 and (tmp_path / "two/scratch/parts/part_heap.py").read_text("utf-8") == scratch.code_of("heap")
    assert "parts built from nothing" not in carry.take(tmp_path / "x.zip", data=tmp_path / "two")
