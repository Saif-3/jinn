"""Tests never touch the Jinn that is open on this computer: another port, another home, no camera, no notifications."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("JINN_PORT", "8799")
os.environ.setdefault("JINN_HANDS", "no")
os.environ.setdefault("JINN_NOTIFY", "no")
os.environ["JINN_JOURNAL"] = tempfile.mkdtemp(prefix="jinn-journal-")  # never into his own log
os.environ.setdefault("JINN_HOME_DATA", tempfile.mkdtemp(prefix="jinn-test-"))
os.environ.setdefault("JINN_DATA", tempfile.mkdtemp(prefix="jinn-data-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# His own keys stay out of the tests: on 28 Dec 2026 a test reached the real Gemini, because the key lay there by then.
from jinn import gemini  # noqa: E402

gemini.FILE = Path(os.environ["JINN_HOME_DATA"]) / "no-gemini.env"

import pytest  # noqa: E402

from jinn import honest, journal  # noqa: E402


@pytest.fixture(autouse=True)
def own_log(tmp_path_factory, monkeypatch):
    """Each test has a log of its own: what failed in one is no news in the next."""
    monkeypatch.setattr(journal.JOURNAL, "folder", tmp_path_factory.mktemp("journal"))
    monkeypatch.setattr(journal.JOURNAL, "files", [])
    monkeypatch.setattr(journal.JOURNAL, "dirty", 0.0)
    monkeypatch.setattr(honest, "WAYS", honest.Ways(tmp_path_factory.mktemp("ways") / "ways.json"))

    async def nobody(*a, **k):  # no brain is asked for another way, unless the test itself is about it
        return None

    monkeypatch.setattr(honest, "find_way", nobody)
    return journal.JOURNAL


@pytest.fixture(autouse=True)
def _claude_is_never_really_asked(monkeypatch):
    """A question to Claude counts towards somebody's plan."""
    from jinn import claude_link

    monkeypatch.setattr(claude_link, "program", lambda: None)
