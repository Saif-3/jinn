"""Memory that lasts: versions, the archive, contradictions, copies, mending, and finding again."""

from __future__ import annotations

import json
import time

import pytest

from jinn import journal
from jinn.memory import Memory, clash


@pytest.fixture
def memory(tmp_path, monkeypatch):
    monkeypatch.setattr(journal, "JOURNAL", journal.Journal(tmp_path / "journal"))
    return Memory(tmp_path / "data" / "memory")


def test_a_changed_fact_keeps_its_older_version(memory):
    memory.add("My bike's number is Dhaka 12-3456")
    assert "12-3456" in memory.add("My bike's number is Dhaka 77-1111")
    (only,) = memory.facts()
    assert "77-1111" in only["fact"] and "12-3456" in only["versions"][0]["fact"] and only["versions"][0]["until"]
    full, _, _ = memory.search("bike number")
    assert "77-1111" in full and "12-3456" in full


def test_opposites_are_seen_and_other_things_are_left_alone(memory):
    assert clash("Saif wants answers in Bangla always", "Saif never wants answers in Bangla")
    assert clash("আমার প্রিয় রং হলো নীল", "আমার প্রিয় রং হলো সবুজ")
    assert not clash("My bike is blue", "My car is red") and not clash("His sister lives in Dhaka", "His brother lives in Dhaka")
    memory.add("My bike is blue"), memory.add("My car is red")
    assert len(memory.facts()) == 2


def test_forgotten_goes_to_the_archive_and_comes_back_and_forever_is_forever(memory):
    memory.add("The locker code word is mango")
    assert memory.remove("locker code") and not memory.facts() and memory.archive()
    assert "archive" in memory.search("locker mango")[0]
    assert memory.bring_back("locker") and memory.facts() and not memory.archive()
    assert memory.remove("locker code", forever=True) and not memory.archive() and "mango" not in memory.search("locker mango")[0]


def test_a_broken_file_is_mended_from_the_copy(memory):
    memory.add("His cousin Rafi studies in Khulna")
    assert memory.copy()
    memory._file.write_text('[{"fact": "His cou', "utf-8")
    assert [f["fact"] for f in memory.facts()] == ["His cousin Rafi studies in Khulna"] and memory.mended
    assert list(memory.folder.glob("broken-*.json"))


def test_what_fits_the_question_stands_before_the_newest(memory):
    memory.add("His exam roll is for the physics batch of Rajshahi")
    memory.add("From now on open files inside Jinn")
    for i in range(300):
        memory.add(f"Note {i}: thing{i} lies on shelf{i}")
    told = memory.known(True, 20, "what was the physics roll?") if memory.facts()[0].get("only_here") is False else memory.known(False, 20, "what was the physics roll?")
    assert any("physics" in t for t in told) and any("From now on" in t for t in told) and len(told) == 20
    assert len(memory.facts()) == 302


def test_the_check_measures_and_names_what_is_wrong(memory):
    for city in ("Dhaka", "Khulna", "Sylhet", "Bogura"):
        memory.add(f"A friend named {city}boy lives near {city} station")
    memory.copy()
    told = memory.check()
    assert told["facts"] == 4 and told["found"] == told["tried"] == 4 and told["copy_good"] == "yes" and not told["wrong"]
    rows = memory.facts()
    memory._save([*rows, {"fact": "The wifi name is Alpha", "time": 1, "only_here": False}, {"fact": "The wifi name is Beta", "time": 2, "only_here": False}])
    assert any("cannot both be true" in w for w in memory.check()["wrong"])


def test_the_old_file_without_the_new_fields_still_works(memory):
    memory.folder.mkdir(parents=True)
    memory._file.write_text(json.dumps([{"fact": "Saif lives in Chandpur", "time": int(time.time()) - 9000, "only_here": True}]), "utf-8")
    assert memory.known(False, 5) == ["Saif lives in Chandpur"] and "Chandpur" in memory.search("where does Saif live, Chandpur?")[0]


def test_a_moved_date_takes_the_place_of_the_old_one(memory):
    """29 Dec 2026, tried with the real brain: both dates stood side by side."""
    memory.add("Saif's physics exam is on 12 February")
    assert "12 February" in memory.add("Saif's physics exam was moved to 20 February")
    assert len(memory.facts()) == 1 and memory.facts()[0]["versions"]
    assert not clash("His phone has 8 GB of memory", "His laptop has 16 GB of memory") and not clash("Rahim was born in 1999", "Karim was born in 2001")
