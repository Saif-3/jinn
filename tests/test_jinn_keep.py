"""Saving: whole or not at all, looked at again, and never over something of his."""

import errno
import os
import threading
from pathlib import Path

import pytest

from jinn import desk, journal, keep, tools
from jinn.tools import Files, ToolError


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(desk, "UNDO", tmp_path / "undo")
    monkeypatch.setattr(keep, "UNDO", tmp_path / "undo")
    room = tmp_path / "home"
    (room / "Documents").mkdir(parents=True)
    return room


def _drafts(folder: Path) -> list[str]:
    return [p.name for p in folder.rglob("*.jinn")]


def test_what_is_saved_is_there_byte_for_byte(home):
    text = "প্রথম লাইন\r\nsecond\nতৃতীয় 😀\n" * 4000
    path = home / "Documents/new folder/নোট.txt"
    assert keep.save(path, text) == len(text.encode()) and path.read_bytes() == text.encode()
    with pytest.raises(ToolError, match="already exists"):
        keep.save(path, "other")
    assert path.read_bytes() == text.encode() and not _drafts(home)
    keep.save(path, b"\x00\x01", over=True)
    assert path.read_bytes() == b"\x00\x01" and keep.versions(path)[0]["file"].read_bytes() == text.encode()


@pytest.mark.parametrize(("number", "says"), [(errno.ENOSPC, "the disk is full"), (errno.EACCES, "may not be written"), (errno.EROFS, "only be read")])
def test_when_it_cannot_be_saved_the_old_one_stays_and_the_reason_is_told(home, monkeypatch, number, says):
    path = home / "Documents/a.txt"
    keep.save(path, "the good old text")
    monkeypatch.setattr(keep, "_through", lambda handle: (_ for _ in ()).throw(OSError(number, os.strerror(number))))
    with pytest.raises(ToolError, match=says):
        keep.save(path, "new", over=True)
    with pytest.raises(ToolError, match=says):
        keep.save(home / "Documents/b.txt", "new")
    assert path.read_text() == "the good old text" and not (home / "Documents/b.txt").exists() and not _drafts(home)


def test_a_disk_that_gives_back_something_else_is_noticed(home, monkeypatch):
    path, real = home / "Documents/c.txt", Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: real(self)[:-1] if self.suffix == ".jinn" else real(self))
    with pytest.raises(ToolError, match="not what was written"):
        keep.save(path, "hello")
    assert not path.exists()


def test_two_at_once_never_swallow_each_other(home):
    path, won, lost = home / "Documents/same.txt", [], []

    def one(n):
        try:
            keep.save(path, f"writer {n}\n" * 5000)
            won.append(n)
        except ToolError:
            lost.append(n)

    every = [threading.Thread(target=one, args=(n,)) for n in range(12)]
    [t.start() for t in every], [t.join() for t in every]
    assert len(won) == 1 and len(lost) == 11 and path.read_text() == f"writer {won[0]}\n" * 5000 and not _drafts(home)


@pytest.mark.parametrize("name", ["a:b.txt", "what?.md", "con.txt", "NUL", "end. ", "x" * 300 + ".txt", 'say "hi".txt'])
def test_a_name_that_one_of_his_laptops_cannot_keep_is_not_taken(home, name):
    with pytest.raises(ToolError):
        keep.save(home / "Documents" / name, "x")


def test_a_change_leaves_line_ends_and_the_way_of_writing_as_they_were(home):
    files = Files(home)
    for name, data, code, after in (("w.txt", b"one\r\ntwo\r\n", "utf-8", b"one\r\n2\r\n"), ("u.txt", b"one\ntwo\n", "utf-8", b"one\n2\n"), ("b.txt", b"\xef\xbb\xbfone\r\ntwo\r\n", "utf-8", b"\xef\xbb\xbfone\r\n2\r\n")):
        path = home / "Documents" / name
        path.write_bytes(data)
        desk.edit_file(files, f"Documents/{name}", "2", "two")
        assert path.read_bytes() == after, (name, code)
    wide = home / "Documents/16.txt"
    wide.write_bytes("এক\r\nদুই\r\n".encode("utf-16"))
    desk.edit_file(files, "Documents/16.txt", "২", "দুই")
    assert wide.read_bytes().decode("utf-16") == "এক\r\n২\r\n"
    with pytest.raises(ToolError, match="Nothing would change"):
        desk.edit_file(files, "Documents/w.txt", "2", "2")


def test_an_empty_file_is_not_called_finished(home):
    files = Files(home)
    assert "EMPTY" in tools.write_file(files, "Documents/e.txt", "").text
    told = tools.write_file(files, "Documents/f.txt", "abc").text
    assert "read back" in told and "EMPTY" not in told


def test_what_jinn_made_is_found_again(home, tmp_path, monkeypatch):
    monkeypatch.setattr(journal, "JOURNAL", journal.Journal(tmp_path / "log"))
    files = Files(home)
    for name in ("plan.md", "budget.csv"):
        keep.save(home / "Documents" / name, "x")
        journal.JOURNAL.file(home / "Documents" / name, "made", "make my trip plan" if name == "plan.md" else "a table of money")
    found = journal.made_files(files)
    assert [i.split(" · ")[0] for i in found.items] == ["budget.csv", "plan.md"] and str(home / "Documents") in found.items[0]
    assert journal.made_files(files, "trip").items[0].startswith("plan.md")
    (home / "Documents/plan.md").unlink()
    assert "no longer there" in journal.made_files(files, "trip").items[0]
    for said in ("tumi ki ki file banaiso", "তুমি কী কী ফাইল বানিয়েছ?", "show me the files you made", "What files did you create today?"):
        assert journal.match(said)[0] == "made_files", said
    for said in ("kothay save korla", "Where did you save it?", "ফাইলটা কোথায় রাখলে?"):
        assert journal.match(said)[0] == "where_is", said
