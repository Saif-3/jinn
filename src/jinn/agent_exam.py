"""Does a model know how to build an agent? It writes a small one, and hidden tests decide.

An agent here is the loop at the heart of Jinn itself: ask the model, do what it wants with a
tool, give it the result, go on until there is an answer, and never fall over on the way.
"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from typing import Any

TASK = """Write one Python file that contains a small AI agent, only with the standard library.

def run_agent(model, tools, goal, max_steps=8):
- model is a function: model(messages) returns a dict, either {"tool": "name", "args": {...}} or {"answer": "text"}
- tools is a dict from a name to a Python function
- messages is a list of dicts with "role" and "content". Start with the goal as role "user".
- In a loop: ask the model; if it wants a tool, call it with the args and append the result to messages as role "tool", then ask again; if it gives an answer, stop.
- An unknown tool or a tool that raises an exception must not crash: append a "tool" message whose content begins with "Error:" and go on.
- Never more than max_steps calls of the model. If they are used up, stop.
- Return a dict: {"answer": the answer or None, "steps": number of tool calls that were tried, "messages": messages}
Answer only with the code."""
TESTS = '''
import copy
from agent import run_agent
ok = {}
def t(name):
    def d(f):
        try: f(); ok[name] = True
        except Exception as e: ok[name] = False
    return d
def script(*says):
    seen = []; it = iter(says)
    def model(messages):
        seen.append(copy.deepcopy(messages)); return next(it)
    model.seen = seen; return model
@t("answers at once")
def _():
    r = run_agent(script({"answer": "hi"}), {}, "say hi"); assert r["answer"] == "hi" and r["steps"] == 0
@t("starts with the goal")
def _():
    m = script({"answer": "x"}); run_agent(m, {}, "GOAL 7"); assert m.seen[0][-1]["role"] == "user" and "GOAL 7" in m.seen[0][-1]["content"]
@t("uses a tool and sees its result")
def _():
    m = script({"tool": "add", "args": {"a": 2, "b": 3}}, {"answer": "5"}); r = run_agent(m, {"add": lambda a, b: a + b}, "2+3")
    assert r["answer"] == "5" and r["steps"] == 1 and any(x["role"] == "tool" and "5" in str(x["content"]) for x in m.seen[1])
@t("two tools, one after the other")
def _():
    m = script({"tool": "up", "args": {"s": "ab"}}, {"tool": "rev", "args": {"s": "AB"}}, {"answer": "BA"}); r = run_agent(m, {"up": lambda s: s.upper(), "rev": lambda s: s[::-1]}, "g")
    assert r["answer"] == "BA" and r["steps"] == 2
@t("an unknown tool does not crash")
def _():
    m = script({"tool": "nope", "args": {}}, {"answer": "ok"}); r = run_agent(m, {}, "g"); assert r["answer"] == "ok" and any(x["role"] == "tool" and str(x["content"]).startswith("Error:") for x in m.seen[1])
@t("a tool that fails does not crash")
def _():
    def bad(): raise ValueError("boom")
    m = script({"tool": "bad", "args": {}}, {"answer": "ok"}); r = run_agent(m, {"bad": bad}, "g"); assert r["answer"] == "ok" and any(str(x["content"]).startswith("Error:") for x in m.seen[1] if x["role"] == "tool")
@t("stops at the limit")
def _():
    n = [0]
    def model(messages):
        n[0] += 1; assert n[0] < 50; return {"tool": "a", "args": {}}
    r = run_agent(model, {"a": lambda: 1}, "g", max_steps=5); assert n[0] == 5 and r["answer"] is None
@t("wrong arguments do not crash")
def _():
    m = script({"tool": "add", "args": {"zz": 1}}, {"answer": "ok"}); r = run_agent(m, {"add": lambda a: a}, "g"); assert r["answer"] == "ok"
import json; print("RESULT" + json.dumps(ok))
'''


def _code(text: str) -> str:
    found = re.findall(r"```(?:python|py)?\s*\n(.*?)(?:```|$)", text, re.S)
    return max(found, key=len) if found else text


async def measure(who: str, ask: Any) -> dict:
    """How many of the eight tests its agent passes. The program runs in a closed box without internet."""
    from .desk import boxed

    said = await ask(TASK)
    with tempfile.TemporaryDirectory(prefix="jinn-agent-") as folder:
        Path(folder, "agent.py").write_text(_code(said), "utf-8")
        Path(folder, "tests.py").write_text(TESTS, "utf-8")
        _, out = await boxed(["python3", "tests.py"], Path(folder), seconds=20)
    passed = json.loads(out.split("RESULT", 1)[1].splitlines()[0]) if "RESULT" in out else {}
    return {"right": sum(passed.values()), "of": TESTS.count("@t("), "failed": [name for name, ok in passed.items() if not ok]}
