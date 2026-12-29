"""Installing: the right program, only with his yes, proved afterwards, and remembered for good."""

import asyncio

import pytest

from jinn import installer
from jinn.tools import ToolError, question_for, spoken_question, use

WINGET = """
Name                 Id                    Version   Match           Source
----------------------------------------------------------------------------
GIMP                 GIMP.GIMP.3           3.2.8     Moniker: gimp   winget
GIMP Nightly         GIMP.GIMP.Nightly     3.3.1                     winget
PhotoGIMP 照片        Diolinux.PhotoGIMP    3.0                       winget
"""


@pytest.fixture
def shop(tmp_path, monkeypatch):
    """A computer with pacman, whose shop has a few programs. What is run is written down."""
    async def none(need):
        return state["ideas"]

    monkeypatch.setattr(installer, "_ideas", none)
    state = {"ideas": [], "has": set(), "ran": [], "answer": (0, "done"), "works": True}
    know = {"kdenlive": "A video editor", "gimp": "GNU Image Manipulation Program", "gimp-plugin-gmic": "Plugin", "vlc": "Player", "linux": "The kernel"}

    async def run(*command, seconds=40, tell=""):
        state["ran"].append(command)
        name = command[-1]
        if command[:2] == ("pacman", "-Ss"):
            look = name.strip("^$").replace("\\", "")
            rows = [n for n in know if (n == look if name.startswith("^") else look in n)]
            return (0 if rows else 1), "".join(f"extra/{n} 1.0-1{' [installed]' if n in state['has'] else ''}\n    {know[n]}\n" for n in rows)
        if command[:2] == ("pacman", "-Si"):
            return 0, f"Name            : {name}\nVersion         : 1.0-1\nDescription     : {know.get(name, '')}\nURL             : https://{name}.org\nDownload Size   : 9 MiB\n"
        if command[:2] == ("pacman", "-Sp"):
            return 0, f"{name} 9000000\nlibx 1000000\n"
        if command[:2] == ("pacman", "-Q"):
            return (0 if name in state["has"] else 1), ""
        if command[:2] == ("pacman", "-Qlq"):
            return 0, f"/usr/bin/{name}\n"
        if command[0] == "pkexec":
            if state["works"]:
                state["has"].add(name)
            return state["answer"]
        raise AssertionError(command)

    monkeypatch.setattr(installer, "_run", run)
    monkeypatch.setattr(installer, "BOOK", tmp_path / "installed.json")
    monkeypatch.setattr(installer.place, "WINDOWS", False)
    monkeypatch.setattr(installer.shutil, "which", lambda n: f"/usr/bin/{n}" if n in ("pacman", "pkexec") else None)
    installer.FOUND.clear()
    return state


def _do(what, yes=True):
    async def go():
        tool, values = installer.TOOLS["install_program"], {"what": what}
        question = await question_for(tool, None, values)
        said = spoken_question("install_program", values, True) if question else ""
        if question and not yes:
            installer.refused(what)
            return question, said, None
        return question, said, await use(tool, None, values)

    return asyncio.run(go())


def test_a_need_becomes_a_program_and_is_remembered(shop):
    question, said, told = _do("I want to edit videos")
    assert question[0] == "Install Kdenlive?" and "10 MB to download, 2 packages" in question[1] and "password" in question[1] and said == "Kdenlive ইনস্টল করব?"
    assert ("pkexec", "pacman", "-S", "--needed", "--noconfirm", "kdenlive") in shop["ran"]
    assert "is installed" in told.text and "the command kdenlive" in told.text
    row = installer.book()["rows"][-1]
    assert (row["what"], row["id"], row["need"]) == ("installed", "kdenlive", "I want to edit videos")
    question, _, told = _do("ভিডিও কাটার প্রোগ্রাম")
    assert question is None and "already" in told.text and sum(c[0] == "pkexec" for c in shop["ran"]) == 1  # not a second time
    assert "Kdenlive installed, for “I want to edit videos”" in installer.installed_book(None).text


def test_nothing_without_his_yes_and_a_no_is_learned(shop):
    question, _, told = _do("cut videos", yes=False)
    assert told is None and not any(c[0] == "pkexec" for c in shop["ran"]) and installer.book()["rows"][-1]["what"] == "refused"
    good, bad = installer.known("cut videos")
    assert not good and bad[0]["id"] == "kdenlive"
    assert [p.id for p in asyncio.run(installer.find("cut videos"))][-1] == "kdenlive"  # offered last from now on


def test_it_is_only_installed_when_it_is_there(shop):
    shop["works"] = False  # the shop says “done”, and nothing is there
    with pytest.raises(ToolError, match="NOT installed"):
        _do("vlc")
    shop["answer"] = (126, "Error executing command as another user: Request dismissed")
    with pytest.raises(ToolError, match="closed the password window"):
        _do("vlc")
    assert installer.book()["rows"][-1]["why"].startswith("you closed") and installer.book()["rows"][-1]["what"] == "failed"


def test_what_is_not_installed(shop):
    for what in ("cracked photoshop", "photoshop with keygen", "KMSpico"):
        with pytest.raises(ToolError, match="Cracked"):
            _do(what)
    with pytest.raises(ToolError, match="part of the system"):
        _do("linux")
    with pytest.raises(ToolError, match="no program"):
        _do("frobnicator pro")
    assert not any(c[0] == "pkexec" for c in shop["ran"])


def test_a_name_finds_the_program_itself_and_not_its_plugin(shop):
    assert [p.id for p in asyncio.run(installer.find("install gimp please"))][0] == "gimp"


def test_a_brain_may_name_programs_but_only_the_shop_counts(shop):
    shop["ideas"] = ["Wunderplayer", "VLC"]
    assert [p.id for p in asyncio.run(installer.find("something that shows old tapes"))] == ["vlc"]
    assert [p.id for p in asyncio.run(installer.find("VLC"))] == ["vlc"]


def test_the_table_of_winget():
    rows = installer.table(WINGET)
    assert [r["id"] for r in rows] == ["GIMP.GIMP.3", "GIMP.GIMP.Nightly", "Diolinux.PhotoGIMP"] and rows[0]["version"] == "3.2.8"
    pack = [installer.Package(r["name"], r["id"], "winget") for r in rows]
    assert max(pack, key=lambda p: installer._fit(p, "gimp")).id == "GIMP.GIMP.3"
    assert installer.table("No package found matching input criteria.") == []


def test_reasons_are_given_in_words():
    for out, word in (("error: failed retrieving file 'x' : The requested URL returned error: 404", "too old"), ("error: could not resolve host", "internet"), ("error: unable to lock database", "another installation"), ("Installer hash does not match", "signed"), ("not enough free disk space", "full"), ("strange", "code 7")):
        assert word in installer._why(out, 7)


def test_he_says_it_in_many_ways():
    from jinn.brain import demanded

    for text in ("install VLC", "please install a video editor for me", "ভিডিও এডিটর ইনস্টল করো", "vlc install kore dao", "OBS ইন্সটল করে দাও"):
        assert demanded(text) == {"install_program"}, text
    for text in ("install the repair", "how do I install python?", "is VLC installed?", "মেরামতটা ইনস্টল করো"):
        assert demanded(text) != {"install_program"}, text
    assert demanded("I need a program to edit photos") == {"find_program"} and demanded("what did you install for me") == {"installed_book"}
