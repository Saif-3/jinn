"""Teaching in his own words, asking Claude over his own account, typing and copying."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import pytest

from jinn import brain, claude_link, judge, school

UI = Path(judge.__file__).parent / "ui"


@pytest.mark.parametrize("text, yes", [
    ("ami bolte chai je eta downloads folder khulbe", True), ("eta thik na", True), ("kemon acho", True), ("sob mash e 28 din ache, tai uttor ta holo 12 ta mash", True), ("prothom ta shothik, ditiyo ta bhul", True), ("Open the downloads folder and show the newest file", False),
    ("The answer is 12, because May has 31 days", False), ("আমি বাংলায় লিখছি", False), ("", False),
])
def test_banglish_is_recognised(text, yes):
    assert judge.typed_bangla(text) is yes


def test_what_he_teaches_in_banglish_is_kept_in_both_scripts(monkeypatch):
    async def teacher(prompt, words, **_):
        assert "ami bujhate chai" in prompt
        return "“আমি বোঝাতে চাই এটা ডাউনলোড ফোল্ডার খুলবে”"

    monkeypatch.setattr(school, "ask_teacher", teacher)
    monkeypatch.setattr(brain, "nvidia_key", lambda: "k")
    both, bangla = asyncio.run(judge.in_script("ami bujhate chai eta downloads folder khulbe"))
    assert bangla == "আমি বোঝাতে চাই এটা ডাউনলোড ফোল্ডার খুলবে" and both.startswith("ami bujhate chai") and bangla in both
    assert asyncio.run(judge.in_script("It opens the folder")) == ("It opens the folder", "")


def test_nothing_is_lost_when_no_brain_answers(monkeypatch):
    async def none(*_, **__):
        raise brain.BrainError("busy")

    monkeypatch.setattr(school, "ask_teacher", none)
    monkeypatch.setattr(school, "ask_pupil", none)
    both, _ = asyncio.run(judge.in_script("ami bolte chai eta thik na"))
    assert both.startswith("ami bolte chai eta thik na")


@pytest.fixture
def claude(monkeypatch, tmp_path):
    """A stand-in for Claude Code that writes down how it was called."""
    log, script = tmp_path / "log.jsonl", tmp_path / "claude.py"
    script.write_text(f"""import json, os, sys
given = "" if sys.argv[1] == "auth" else sys.stdin.read()
open({str(log)!r}, "a").write(json.dumps([sys.argv[1:], given, [k for k in os.environ if k.startswith("ANTHROPIC_")]]) + "\\n")
print(json.dumps({{"loggedIn": True, "subscriptionType": "pro"}}) if sys.argv[1] == "auth" else json.dumps({{"is_error": "limit" in given, "result": "You have reached your limit" if "limit" in given else "It is 12."}}))
""")
    real = asyncio.create_subprocess_exec
    monkeypatch.setattr(claude_link, "program", lambda: "claude")
    monkeypatch.setattr(claude_link.asyncio, "create_subprocess_exec", lambda first, *rest, **more: real(sys.executable, str(script), *rest, **more))
    monkeypatch.setitem(claude_link._KNOWN, "at", 0.0)
    monkeypatch.setitem(claude_link._KNOWN, "signed", False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "never")
    return lambda: [json.loads(line) for line in log.read_text().splitlines()]


def test_claude_gets_one_card_and_no_tools(claude):
    assert asyncio.run(claude_link.ask("How many months has a year?")) == "It is 12."
    words, given, keys = claude()[-1]
    assert given == "How many months has a year?" and keys == []  # never over a key that would be billed
    assert words[words.index("--tools") + 1] == "" and "--strict-mcp-config" in words and words[words.index("--setting-sources") + 1] == "" and "--no-session-persistence" in words


def test_claude_says_why_it_cannot(claude):
    with pytest.raises(ValueError, match="reached your limit"):
        asyncio.run(claude_link.ask("limit"))


def test_a_secret_is_never_sent_to_claude(claude):
    with pytest.raises(ValueError, match="not sent"):
        asyncio.run(claude_link.ask("My OTP is 482913, what is it for?"))


def test_an_answer_of_claude_lies_on_the_card(claude, monkeypatch):
    cards = [{"id": "a1", "time": 1, "kind": "answer", "question": "How many months has a year?", "answers": []}]
    monkeypatch.setattr(judge, "_cards", lambda: cards)
    monkeypatch.setattr(judge, "_save", lambda new: None)
    monkeypatch.setattr(school, "tell", lambda *_, **__: None)
    assert asyncio.run(judge.claude_answers("a1")) == "It is 12." and cards[0]["idea"] == "It is 12." and not cards[0].get("done")


def test_no_key_handler_swallows_letters():
    """`box.onkeydown = (e) => e.key === "Enter" && go()` gives false for every letter, and then the browser throws the letter away."""
    for file in UI.glob("*.js"):
        for found in re.finditer(r"onkeydown\s*[=:]\s*\(?\w*\)?\s*=>\s*(.)(\w*)", file.read_text("utf-8")):
            assert found[1] == "{" or found[1] + found[2] == "void", f"{file.name}: {found[0]}"
