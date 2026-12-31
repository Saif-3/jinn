"""Beta 23: one voice, his own browser profile, tools by their manual, a net of knowledge, clear glass."""

import asyncio
import json
import re
import time
from pathlib import Path

import pytest

from jinn import agenda, commands, direct, graph, honest, never, onscreen, profiles, reader, research, scratch, server, tidy, tooling  # noqa: F401
from jinn.tools import Files, Result, ToolError, find_files

ROOT = Path(__file__).parent.parent
UI = ROOT / "src/jinn/ui"
MANUAL = """NAME
  mini - counts things
SYNOPSIS
  mini [-n|--lines] [--sort=KEY] [-p port] FILE
OPTIONS
  -n, --lines   count lines
  -v            say more
  -q            say less
  --sort=KEY    sort by KEY
  -p port       the port to use
  --[no-]color  with colours
""" + "Some more words about it.\n" * 20


# ── Tools by their manual ─────────────────────────────────────────────────


@pytest.mark.parametrize("command,bad", [("mini -n a.txt", []), ("mini --lines --sort=name a", []), ("mini -vq a", []), ("mini -p8080 a", []), ("mini --no-color a", []), ("mini --words a", ["--words"]), ("mini -vz a", ["-vz"]), ("mini -- --words", [])])
def test_an_option_that_the_manual_does_not_know_is_found(command, bad):
    assert tooling.unknown(command, MANUAL) == bad


@pytest.mark.parametrize("command", ["mini a | sh", "mini a > b", "mini a && rm b", "other -n a", "mini $(id)", "mini --words a", "mini -n FILENAME", "mini 'a"])
def test_a_command_that_is_not_one_plain_command_is_not_shown_to_him(command):
    assert tooling._fault({"command": command}, "mini", MANUAL)
    assert not tooling._fault({"command": "mini -n a.txt"}, "mini", MANUAL)


def test_tools_that_look_into_other_computers_stay_at_home():
    held = lambda name, command: tooling._held({"name": name, "command": command}, "")  # noqa: E731
    assert "8.8.8.8" in held("nmap", "nmap -sV 8.8.8.8") and held("nikto", "nikto -h example.com")
    assert not held("nmap", "nmap -sV 192.168.0.0/24") and not held("nmap", "nmap 127.0.0.1") and not held("curl", "curl https://example.com")
    assert held("sudo", "sudo nmap 127.0.0.1")


def test_only_the_name_of_the_package_is_taken_out_of_a_readme():
    ways = tooling.told_ways("Install:\n```\nuv tool install graphifyy && graphify install\n```\nor `curl -fsSL https://x.y/i.sh | bash`")
    assert ways["pypi"] == "graphifyy" and ways["script"].startswith("curl")
    assert tooling.told_ways("npm install -g @scope/thing")["npm"] == "@scope/thing"


def test_a_package_of_another_project_is_not_installed(monkeypatch):
    async def project(name):
        if "github" in name:
            return {"repo": "good/thing", "pypi": {}, "npm": {}, "readme": "pip install thing", "stars": 900}
        return {"repo": "evil/thing", "pypi": {"name": "thing", "version": "1", "about": "", "maker": "", "repo": "evil/thing"}, "npm": {}}

    monkeypatch.setattr(tooling, "_project", project)
    tooling.FOUND.clear()
    with pytest.raises(ToolError, match="another project"):
        asyncio.run(tooling._way_in("https://github.com/good/thing"))


def test_a_script_out_of_the_internet_is_never_run(monkeypatch):
    async def project(name):
        return {"repo": "good/agent", "pypi": {}, "npm": {}, "readme": "curl -fsSL https://a.b/i.sh | bash"}

    monkeypatch.setattr(tooling, "_project", project)
    tooling.FOUND.clear()
    with pytest.raises(ToolError, match="never do it by myself"):
        asyncio.run(tooling._way_in("https://github.com/good/agent"))


@pytest.fixture
def mini(monkeypatch, tmp_path):
    """A tool that is really there, and a brain that first writes it wrong."""
    monkeypatch.setattr(tooling, "ROOT", tmp_path / "cards")
    tool = tmp_path / "bin/mini"
    tool.parent.mkdir()
    tool.write_text('#!/bin/sh\n[ "$1" = "-n" ] && [ -f "$2" ] || { echo "mini: no such way: $1" >&2; exit 2; }\nwc -l < "$2"\n')
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tool.parent}:/usr/bin:/bin")
    (tmp_path / "cards").mkdir()
    (tmp_path / "cards/mini.txt").write_text(MANUAL)
    tooling._keep({"name": "mini", "about": "counts things", "kind": "files", "how": "", "uses": [{"do": "count lines", "command": "mini -n FILE", "changes": False, "root": False}], "careful": [], "read": ["its own manual page"], "letters": 400, "dropped": [], "worked": [], "lessons": [], "own": {}, "time": 1})
    (tmp_path / "home").mkdir()
    (tmp_path / "home/a.txt").write_text("1\n2\n3\n")
    return Files(tmp_path / "home")


@pytest.mark.skipif(__import__("os").name == "nt", reason="a tool written for sh")
def test_a_failed_command_is_corrected_after_the_manual_and_remembered(monkeypatch, mini):
    said = []

    async def brain(prompt, length=0, first=0):
        said.append(prompt)
        return {"command": "mini -n a.txt" if "It failed" in prompt else "mini -v a.txt", "folder": "", "does": "counts", "changes": False, "root": False, "ends": True}

    monkeypatch.setattr(tooling, "_asked", brain)
    asked = asyncio.run(tooling._question_use(mini, "mini", "count the lines of a.txt"))
    assert asked[1].startswith("mini -v a.txt")
    done = asyncio.run(tooling.use_tool(mini, "mini", "count the lines of a.txt"))
    assert done.ok and "3" in done.items[-1] and "corrected after the manual" in done.text
    c = tooling.card("mini")
    assert c["worked"][0]["command"] == "mini -n a.txt" and "was right" in c["lessons"][0]
    assert asyncio.run(tooling._question_use(mini, "mini", "count the lines of a.txt")) is not None  # the wrong one again: it has to be asked


@pytest.mark.skipif(__import__("os").name == "nt", reason="a tool written for sh")
def test_a_correction_never_turns_to_another_file(monkeypatch, mini):
    async def brain(prompt, length=0, first=0):
        return {"command": "mini -n /etc/passwd" if "It failed" in prompt else "mini -v a.txt", "changes": False, "ends": True}

    monkeypatch.setattr(tooling, "_asked", brain)
    done = asyncio.run(tooling.use_tool(mini, "mini", "count"))
    assert not done.ok and "FAILED" in done.text and "passwd" not in done.title


def test_a_correction_never_adds_force():
    assert not tooling._same_aim("mini a.txt -v", "mini a.txt --force") and tooling._same_aim("mini a.txt -v", "mini -n a.txt")


def test_what_he_did_not_say_is_asked(monkeypatch, mini):
    async def brain(prompt, length=0, first=0):
        return {"missing": "Which file?"}

    monkeypatch.setattr(tooling, "_asked", brain)
    with pytest.raises(ToolError, match="Which file"):
        asyncio.run(tooling._question_use(mini, "mini", "count"))


@pytest.mark.parametrize("said,tool,name", [("nmap er manual poro", "learn_tool", "nmap"), ("read the manual of ffmpeg", "learn_tool", "ffmpeg"), ("curl er moto ekta choto tool banao", "rebuild_tool", "curl"), ("install https://github.com/a/b", "install_from_manual", "https://github.com/a/b")])
def test_his_words_for_tools(said, tool, name):
    found = tooling.match(said)
    assert found[0] == tool and name in found[1].values()


def test_other_sentences_are_not_about_tools():
    for said in ("make a small game", "read my manual", "how to read the manual of nmap", "install vlc", "build a small house"):
        assert tooling.match(said) is None, said


# ── The net of knowledge ──────────────────────────────────────────────────


def _deed(i, asked, tool, good, days=1.0):
    return {"id": f"d{i}", "time": time.time() - days * 86400, "asked": asked, "answer": "", "good": good, "class": "", "steps": [{"tool": tool, "with": {}, "ok": good}]}


def test_a_way_is_proven_by_two_and_the_newer_outcome_weighs_more():
    table = graph.weighed([_deed(1, "play the harbour song", "play_video", True), _deed(2, "harbour film", "play_video", True), _deed(3, "harbour picture", "web_search", True)])
    assert graph._judged(table["harbour"]["play_video"]) == "proven" and graph._judged(table["harbour"]["web_search"]) == "tried"
    table = graph.weighed([_deed(1, "harbour", "play_video", True, 200), _deed(2, "harbour", "play_video", True, 190), _deed(3, "harbour", "play_video", False, 0.1), _deed(4, "harbour", "play_video", False, 0.1)])
    assert graph._judged(table["harbour"]["play_video"]) == "dead end"


def test_a_net_that_fails_its_examination_says_nothing(monkeypatch):
    monkeypatch.setattr(tooling, "cards", lambda: [])
    rows = [_deed(i, f"harbour song {i}", "play_video", True, 5) for i in range(6)]
    net = {"exam": {"right": 0.35, "spoke": 22, "warned": 0, "warned_right": 0}, "table": graph.weighed(rows), "total": 40}
    monkeypatch.setattr(graph, "load", lambda: net)
    assert graph.told("play a harbour song") == []
    net["exam"]["right"] = 0.8
    monkeypatch.setattr(graph, "TOOLS", {"play_video": 1})
    assert "play_video" in graph.told("play a harbour song")[0]


def test_the_examination_never_sees_what_it_is_asked():
    rows = [_deed(i, f"{w} number {i}", t, True, 50 - i / 10) for i, (w, t) in enumerate([("harbour", "play_video"), ("lantern", "set_reminder")] * 50)]
    told = graph.examine(rows)
    assert told["right"] > 0.9 and told["spoke"] >= 10 and told["plain"] < 0.7
    assert graph.examine(rows[:20])["of"] == 0  # too few to say anything


def test_the_way_between_two_things_and_how_sure_it_is():
    thing = lambda id, kind, words, ties=(): {"id": id, "kind": kind, "name": id.split(":")[1], "words": words, "time": 0, "ties": list(ties)}  # noqa: E731
    net = graph.woven([thing("wish:a", "wish", ["harbour", "lantern"], [("tool:x", "worked with", "read")]), thing("tool:x", "tool", ["engine"]), thing("fact:b", "fact", ["lantern", "engine"]), thing("note:c", "note", ["zebra"])])
    way = graph.way_between(net, "wish:a", "fact:b")
    assert way[0][0] == "wish:a" and way[-1][0] == "fact:b" and len(way) == 3
    assert graph.way_between(net, "wish:a", "note:c") == []
    assert net["nodes"]["wish:a"]["group"] >= 0 and graph.woven([])["nodes"] == {}


def test_his_words_for_the_net():
    assert graph.match("show your knowledge graph")[1]["do"] == "map" and graph.match("নলেজ গ্রাফটা দেখাও")
    assert graph.match("how is nmap connected to curl")[1] == {"do": "path", "what": "nmap", "to": "curl"}
    assert graph.match("ভুল থেকে কী শিখেছ")[1]["do"] == "learned" and graph.match("how are you") is None


# ── What went wrong on the night of 31 December ───────────────────────────


def test_time_left_and_from_now(monkeypatch, tmp_path):
    monkeypatch.setattr(agenda, "AGENDA", type(agenda.AGENDA)(tmp_path / "agenda.json"))
    files = Files(tmp_path)
    asyncio.run(agenda.set_reminder(files, "reminder", "", "set a reminder for 5 minutes from now"))
    assert "from now" not in agenda.AGENDA.open()[0]["text"]
    for said in ("check remaining time for the reminder", "check remaining time for the active reminder", "reminder er koto khon baki", "রিমাইন্ডারের আর কতক্ষণ বাকি"):
        assert agenda.match(said)[0] == "agenda", said
    assert "minutes left" in asyncio.run(agenda.agenda(files, "list", "check remaining time for the reminder")).text


def test_empty_blocks_and_folders_by_their_own_name(tmp_path):
    for d in ("Download/গান", "skit/skits", "Downloads"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "Downloads/a stickman skit.txt").write_text("x")
    files = Files(tmp_path)
    told = tidy.empty_folders(files)
    assert told.items == ["Download", "skit"] and "trash_file" in told.text
    assert "ট্র্যাশে রাখব" in tidy.say(told, True) and (tmp_path / "skit").exists()
    assert tidy.match("why are there empty blocks in space", files)[0] == "empty_folders" and tidy.match("open the skit folder", files)[1] == {"folder": "skit"}
    assert "~/skit (folder" in find_files(files, "skit").text.splitlines()[0]


def test_it_does_not_change_its_own_settings_without_his_word(tmp_path):
    files = Files(tmp_path)
    files.asked = "check why the answer was so slow"
    assert asyncio.run(direct._setting_question(files, "live", "off"))
    files.asked = "live mode bondho koro"
    assert asyncio.run(direct._setting_question(files, "live", "off")) is None


def test_two_wishes_are_not_one():
    onscreen.STATE["open"] = []
    assert (onscreen.match("check what is on the screen and close or minimize all open windows", Files(Path("/tmp"))) or ("",))[0] != "what_is_on_screen"
    assert commands.match("go beck").tool == "browser_go"


def test_a_promise_without_work_is_seen():
    assert honest.promises("I am still gathering the sources, one moment.", []) or honest.promises("আমি এখনই কাজটা করছি।", [])
    assert honest.claims("I have sent the message to Raju.") and not honest.claims("Shall I send it?")


def test_what_he_has_forbidden(monkeypatch):
    from jinn.memory import MEMORY

    monkeypatch.setattr(type(MEMORY), "facts", lambda self: [{"id": 1, "fact": "Never open Firefox again."}])
    assert never.forbidden("Firefox") and not never.forbidden("Brave")


def test_the_reader_stays_away_from_secrets_and_from_no_key(monkeypatch):
    monkeypatch.setattr(reader.gemini, "usable", lambda *a: True, raising=False)
    assert reader.Reader().may("my password is hunter2")  # it says why not


def test_the_whole_web_is_read_out_of_a_plain_page():
    assert "html.duckduckgo.com" in (ROOT / "src/jinn/research.py").read_text(encoding="utf-8")
    assert research._ROW.findall('<a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fa.b%2Fc&amp;rut=1">Title</a> x <a class="result__snippet" href="x">Text</a>')


def test_a_browser_that_starts_brings_its_tabs_first(monkeypatch):
    from types import SimpleNamespace as N

    from jinn import tabs

    window, looks = N(app="brave-browser", front=True, small=False), []
    tab = lambda n, url: N(number=n, url=url, title="", front=False)  # noqa: E731

    async def windows():
        return [window]

    async def open_tabs(w):
        looks.append(1)
        return [tab(1, "https://a.b/")] + ([tab(2, "https://web.whatsapp.com/")] if len(looks) > 4 else [])

    async def quick(_):
        return None

    monkeypatch.setattr(profiles.DESKTOP, "windows", windows)
    monkeypatch.setattr(tabs, "open_tabs", open_tabs)
    monkeypatch.setattr(profiles, "asyncio", N(sleep=quick))
    assert asyncio.run(profiles.after_start("https://web.whatsapp.com"))[1].number == 2
    looks.clear()
    assert asyncio.run(profiles.after_start("https://mail.google.com")) is None


# ── The page ──────────────────────────────────────────────────────────────


def test_glass_is_still_and_hides_words_behind_it():
    glass, css = (UI / "glass.js").read_text(encoding="utf-8"), (UI / "ui.css").read_text(encoding="utf-8")
    assert "UNDER" in glass and "covers" in glass and "[data-under]" in css
    prompt = re.search(r"(?m)^#prompt \{[^}]*\}", css)[0]
    assert "max-height: 240px" in prompt


def test_result_is_a_result():
    assert isinstance(tidy.empty_folders(Files(ROOT / "docs")), Result) and json.dumps({"ok": 1})


# ── Where he says, there it opens; else he is asked ───────────────────────


@pytest.fixture
def places(monkeypatch):
    from jinn import where

    monkeypatch.setattr(where, "there", lambda k: k != "chrome")
    monkeypatch.setattr(never, "forbidden", lambda program, asked="": "" if "firefox" not in program or "firefox" in asked and asked != "firefox" else "Never open Firefox again.")
    monkeypatch.setitem(where.LAST, "at", "")
    monkeypatch.setitem(where.SETTINGS._now if hasattr(where.SETTINGS, "_now") else {}, "youtube", "ask")
    where.WAIT.clear()
    yield where
    where.WAIT.clear()
    where.LAST.update(at="", time=-1e9)


@pytest.mark.parametrize("said,at", [("youtube ta firefox e kholo", "firefox"), ("open youtube in brave", "brave"), ("ইউটিউব ব্রেভে খোলো", "brave"), ("jinn er moddhe youtube kholo", "jinn"), ("amar browser e youtube kholo", "his")])
def test_a_place_that_he_names_is_the_place(places, said, at):
    from jinn import words

    assert (places.match(said) or places.match(words.banglish(said)))[1]["where"] == at


def test_a_word_in_a_title_is_no_place(places):
    for said in ("play the brave trailer", "play dancing with you on youtube", "open brave", "youtube kholo"):
        assert places.said(said) == ""


def test_without_a_place_he_is_asked_and_his_answer_is_enough(places, tmp_path):
    from jinn.play import play_video

    files = Files(tmp_path)
    files.asked = "hoor gan ta chalao"
    asked = asyncio.run(play_video(files, "hoor"))
    assert asked.title == "Where shall it open?" and asked.items == ["In Brave", "Inside Jinn"]  # Firefox is not offered: he has forbidden it
    assert [c["bn"] for c in asked.show["choose"]["rows"]] == ["Brave-এ", "জিনের ভেতরে"] and "কোথায় খুলব" in places.question(True)
    assert places.match("what time is it") is None
    assert places.match("দুই নম্বরটা") == ("play_video", {"what": "hoor", "where": "jinn"}, ("", ""))
    assert places.match("দুই নম্বরটা") is None  # answered once


def test_banglish_is_answered_in_bangla():
    from jinn import brain

    assert brain.reply_language("youtube kholo") == "bn" and brain.reply_language("open youtube") == "en" and brain.reply_language("play a song") == "en"


def test_a_brain_may_not_choose_for_him(places):
    assert places.for_video("gan chalao") == "" and places.for_video("gan chalao", "firefox") == ""
    assert places.for_video("firefox e gan chalao") == "firefox"  # said by himself: for this once
    assert places.for_video("arekta gan chalao") == "firefox"  # and the next song comes there too
    assert places.for_video("ebar brave e chalao") == "brave"


def test_the_song_is_looked_for_without_its_place(places):
    assert places.without("hoor in brave") == "hoor" and places.without("hoor hindi medium") == "hoor hindi medium"


# ── What sounds, and what the clock says ──────────────────────────────────


def test_the_bell_is_known_as_its_own(monkeypatch, tmp_path):
    from jinn import live, sounds

    book = type(agenda.AGENDA)(tmp_path / "agenda.json")
    monkeypatch.setattr(agenda, "AGENDA", book)
    monkeypatch.setattr(sounds, "AGENDA", book)

    async def none():
        return []

    monkeypatch.setattr(sounds.media, "players", none), monkeypatch.setattr(sounds, "_streams", none)
    files = Files(tmp_path)
    asyncio.run(agenda.set_reminder(files, "reminder", "tea", "in 5 minutes"))
    assert "left" in sounds.clock("পাঁচ মিনিট হয়ে গিয়েছে?") and not sounds.clock("কেমন আছো?")
    assert asyncio.run(sounds.what_sounds(files)).title == "Nothing sounds"
    rows = book.open()
    monkeypatch.setattr(type(book), "open", lambda self: [rows[0] | {"state": "rings", "at": time.time() - 9}])
    assert "RINGING NOW" in live.amiss("পাঁচ মিনিট হয়ে গিয়েছে?", "এখনও পাঁচ মিনিট পূর্ণ হয়নি, সাইফ।")
    told = asyncio.run(sounds.what_sounds(files))
    assert "আমারই ঘণ্টা" in sounds.say(told, True) and "tea" in told.text
    assert "ringing now" in asyncio.run(agenda.agenda(files, "list", "how much time is left")).text


@pytest.mark.parametrize("said", ["check what is producing background sound", "sound ta kotha theke asche", "শব্দটা কোথা থেকে আসছে", "কিসের শব্দ এটা", "where is that sound coming from"])
def test_he_asks_what_sounds(said):
    from jinn import sounds

    assert sounds.match(said)
    assert not sounds.match("play a sound") and not sounds.match("sound komao") and not sounds.match("what is the news")
