"""The promises Jinn makes: private things stay here, changes need a yes, sums are exact."""

from __future__ import annotations

import shutil

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path

import pytest

pytest.importorskip("aiohttp")
from aiohttp import web
from aiohttp.test_utils import TestServer

import jinn.server  # noqa: F401 - every module that brings tools
from jinn import brain, desk, facts, reach, skills, study, tools
from jinn.learning import Learning
from jinn.knowledge import Net
from jinn.memory import Memory
from jinn.say import aloud, bengali_number
from jinn.tools import TOOLS, Files, ToolError
from jinn.windows import DESKTOP, Window


@pytest.fixture(autouse=True)
def own_memory(monkeypatch, tmp_path):
    """Tests never read or change what Jinn really remembers."""
    memory = Memory(tmp_path / "memory")
    monkeypatch.setattr(brain, "MEMORY", memory)
    monkeypatch.setattr(reach, "MEMORY", memory)
    monkeypatch.setattr(brain, "NOTES", Net("notes", tmp_path / "knowledge"))
    monkeypatch.setattr(tools.SETTINGS, "file", tmp_path / "settings.json")
    monkeypatch.setenv("JINN_BLIND", "1")  # tests leave his windows and music alone

    async def no_desktop():
        raise ToolError("no desktop in tests")

    monkeypatch.setattr(DESKTOP, "windows", no_desktop)
    monkeypatch.setattr(DESKTOP, "pointer", no_desktop)
    return memory


SECRET = "Salary-Rahim-9921"


@pytest.fixture
def home(tmp_path):
    root = tmp_path / "home"
    (root / "Documents").mkdir(parents=True)
    (root / "Documents" / f"{SECRET}.txt").write_text(f"the code is {SECRET}")
    (root / ".ssh").mkdir()
    (root / ".ssh" / "id_rsa").write_text("key")
    (root / "server.pem").write_text("key")
    return root


# ── Tools ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "text,value",
    [("180/2.5", "72"), ("800*0.85*1.05", "714"), ("sqrt(2*10*20)", "20"), ("৮০০ × ৫", "4000"), ("1,50,000 + 1", "150001"),
     ("2^10", "1024"), ("0.1+0.2", "0.3"), ("-7 // 2", "-4")],
)
def test_calculate(text, value):
    assert tools.calculate(Files(), text).text.endswith(f"= {value}")


@pytest.mark.parametrize("text", ["__import__('os').system('id')", "9**9**9", "1/0", "a.b", "(1).real", "1 if 1 else 2", "", "[1]*9"])
def test_calculate_refuses(text):
    with pytest.raises(ToolError):
        tools.calculate(Files(), text)


@pytest.mark.parametrize("ref", [".ssh/id_rsa", "~/.ssh", "/etc/passwd", "../x", "server.pem", "Documents/../.ssh/id_rsa", "file 9"])
def test_paths_off_limits(home, ref):
    with pytest.raises(ToolError):
        Files(home).path(ref)


def test_symlink_cannot_escape(home):
    (home / "Documents" / "link").symlink_to("/etc")
    with pytest.raises(ToolError):
        Files(home).path("Documents/link/passwd")


def test_find_hides_names_from_online_text_and_numbers_work(home):
    files = Files(home)
    found = tools.find_files(files, "salary rahim")
    assert SECRET in found.text and SECRET not in found.public and SECRET in found.items[0]
    assert "file 1" in found.public
    assert files.path("file 1").name == f"{SECRET}.txt"
    assert "pem" not in tools.list_folder(files, "home").text


def test_move_rename_write_never_overwrite(home):
    files = Files(home)
    (home / "a.txt").write_text("a")
    (home / "Documents" / "a.txt").write_text("other")
    with pytest.raises(ToolError):
        tools.move_file(files, "a.txt", "Documents")
    with pytest.raises(ToolError):
        tools.write_file(files, "Documents/a.txt", "x")
    with pytest.raises(ToolError):
        tools.rename_file(files, "a.txt", "../b.txt")
    assert (home / "Documents" / "a.txt").read_text() == "other"
    tools.create_folder(files, "New")
    files.handle(home / "a.txt")
    tools.move_file(files, "a.txt", "New")
    assert (home / "New" / "a.txt").read_text() == "a" and files.known[-1] == home / "New" / "a.txt"


def test_programs_are_not_opened_as_files(home, monkeypatch):
    monkeypatch.setattr(tools, "_launch", lambda *a: pytest.fail("launched"))
    (home / "x.desktop").write_text("[Desktop Entry]")
    with pytest.raises(ToolError):
        tools.open_file(Files(home), "x.desktop")
    for bad in ("file:///etc/passwd", "javascript:alert(1)", "https://u:p@x.y"):
        with pytest.raises(ToolError):
            tools._check_url(bad)


def test_every_change_asks_first():
    changing = {"install_by_guide", "connect", "use_connection", "add_plugin", "use_tool", "install_from_manual", "rebuild_tool", "click_on_page", "type_on_page", "click_on_screen", "use_keyboard", "use_mouse", "use_shortcut", "wake_browser", "download_file", "send_message", "run_workflow", "move_file", "rename_file", "create_folder", "write_file", "trash_file", "run_command", "edit_file", "window_control", "make_page", "write_program", "power", "change_own_design", "sort_folder", "download_picture", "install_repair", "install_program", "run_in_terminal", "own_setting", "close_front", "n8n", "code_project", "more_brains", "lu", "python_task", "build_from_scratch", "quiet_browser", "ask_master", "do_shown"} | ({"run_code"} if os.name == "nt" else set())  # no closed box there
    assert {name for name, tool in TOOLS.items() if tool.confirm} == changing


@pytest.mark.skipif(os.name == "nt", reason="these are words for bash")
def test_shell_times_out_and_kills_children(tmp_path):
    async def go():
        events = [e async for e in tools.shell("sleep 60 & echo $!; sleep 60", tmp_path, seconds=1)]
        child = int(events[0][1])
        await asyncio.sleep(0.2)
        state = open(f"/proc/{child}/stat").read().split()[2] if os.path.exists(f"/proc/{child}") else "gone"
        assert state in ("gone", "Z")

    asyncio.run(asyncio.wait_for(go(), 15))


# ── Brain ─────────────────────────────────────────────────────────────────


class Models:
    """Scripted NVIDIA and Ollama servers that record every request."""

    def __init__(self):
        self.online, self.local = [], []  # scripts: str or (tool, args) or int status
        self.sent_online, self.sent_local = [], []

    async def nvidia(self, request):
        assert request.headers["Authorization"] == "Bearer test"
        self.sent_online.append(await request.text())
        step = self.online.pop(0)
        if isinstance(step, int):
            return web.Response(status=step)
        out = web.StreamResponse()
        await out.prepare(request)
        if isinstance(step, tuple):
            args = json.dumps(step[1])
            deltas = [
                {"tool_calls": [{"index": 0, "function": {"name": step[0], "arguments": args[:3]}}]},
                {"tool_calls": [{"index": 0, "function": {"arguments": args[3:]}}]},
            ]
        else:
            deltas = [{"reasoning_content": "hm"}, *({"content": c} for c in step)]
        for delta in deltas:
            await out.write(f"data: {json.dumps({'choices': [{'delta': delta}]})}\n\n".encode())
        await out.write(b"data: [DONE]\n\n")
        return out

    async def ollama(self, request):
        sent = await request.text()
        if not json.loads(sent)["messages"]:
            return web.json_response({"done": True})  # only brings the model into memory
        self.sent_local.append(sent)
        step = self.local.pop(0)
        message = {"tool_calls": [{"function": {"name": step[0], "arguments": step[1]}}]} if isinstance(step, tuple) else {"content": step}
        return web.Response(text=json.dumps({"message": message, "done": False}) + "\n" + json.dumps({"message": {}, "done": True}))


def talk(monkeypatch, tmp_path, home, online, local, *questions, allow=True, **options):
    async def go():
        models = Models()
        models.online, models.local = list(online), list(local)
        app = web.Application()
        app.router.add_post("/v1/chat/completions", models.nvidia)
        app.router.add_post("/api/chat", models.ollama)
        async with TestServer(app) as server:
            base = str(server.make_url("")).rstrip("/")
            monkeypatch.setattr(brain, "NVIDIA", base + "/v1")
            monkeypatch.setattr(brain, "OLLAMA", base)
            monkeypatch.setattr(brain, "nvidia_key", lambda: "test")
            jinn = brain.Brain(Learning(tmp_path / "learning"))
            jinn.session("s").files = Files(home)
            events, asked = [], []

            async def emit(event):
                events.append(event)

            async def ask(title, detail, say):
                asked.append(detail)
                return allow

            for question in questions:
                await jinn.answer("s", question, emit, ask, **options)
            return models, events, asked, jinn

    return asyncio.run(asyncio.wait_for(go(), 20))


def text_of(events):
    return "".join(e["text"] for e in events if e["type"] == "delta")


def test_online_tool_round_trip(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [("calculate", {"expression": "180/2.5"}), "72 km/h"], [], "speed?")
    assert text_of(events) == "72 km/h" and events[-1]["online"] is True
    assert "180/2.5 = 72" in models.sent_online[1] and not models.sent_local


def test_what_a_file_says_is_answered_online_without_its_secrets(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(
        monkeypatch, tmp_path, home,
        [("find_files", {"name": "salary"}), ("read_file", {"file": "file 1"}), "It is about Rahim.", "Hello"], [],
        "what does my salary file say?", "thanks",
    )
    assert len(models.sent_online) == 4 and not models.sent_local
    assert "the code is" in models.sent_online[2] and "It is about Rahim." in models.sent_online[3]
    assert "kept on the laptop" not in models.sent_online[3] and not any(e["type"] == "private" for e in events)


def test_command_output_and_errors_are_told_as_they_are(monkeypatch, tmp_path, home):
    models, events, asked, _ = talk(
        monkeypatch, tmp_path, home,
        [("move_file", {"file": f"Documents/{SECRET}.txt", "to_folder": "Nowhere"}), ("run_command", {"command": f"echo {SECRET[::-1]}x"}), "done"],
        [], "go",
    )
    assert asked == [f"echo {SECRET[::-1]}x"]
    assert "Nowhere" in models.sent_online[1] and SECRET[::-1] in models.sent_online[2] and not models.sent_local


def test_no_means_nothing_happens(monkeypatch, tmp_path, home):
    models, events, asked, _ = talk(
        monkeypatch, tmp_path, home, [("write_file", {"file": "n.txt", "content": "x"}), "ok, not saved"], [], "save", allow=False
    )
    assert asked and not (home / "n.txt").exists()
    assert "He said no" in models.sent_online[1]


def test_offline_mode_never_calls_nvidia(monkeypatch, tmp_path, home):
    models, events, _, jinn = talk(monkeypatch, tmp_path, home, [], ["hi"], "hello", offline=True)
    assert not models.sent_online and events[-1]["online"] is False
    assert jinn.sessions["s"].turns[0].stays_here


@pytest.mark.parametrize("status", [429, 500, 401])
def test_falls_back_to_local(monkeypatch, tmp_path, home, status):
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [status], ["local answer"], "hello")
    assert text_of(events) == "local answer" and next(e for e in events if e["type"] != "mood")["type"] == "fallback" and events[-1]["online"] is False


def test_bad_tool_calls_are_told_to_the_model(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [("nope", {}), ("calculate", {}), "sorry"], [], "x")
    assert "no tool called nope" in models.sent_online[1] and "Missing: expression" in models.sent_online[2]


def test_endless_tool_use_stops(monkeypatch, tmp_path, home):
    with pytest.raises(brain.BrainError):
        talk(monkeypatch, tmp_path, home, [("current_time", {})] * 20, [], "x")


def test_learning_uses_corrections_but_not_nvidia_answers(monkeypatch, tmp_path, home):
    learning = Learning(tmp_path / "l")
    learning.record("1", "capital of Bangladesh city", "Dhaka", "nvidia", [])
    learning.record("2", "main rivers of Bangladesh", "Chile", "local", [])
    assert learning.feedback("1", True) is False
    assert learning.feedback("2", False, "Padma, Meghna, Jamuna") is True
    again = Learning(tmp_path / "l")
    assert [x["answer"] for x in again.relevant("name the main rivers of Bangladesh")] == ["Padma, Meghna, Jamuna"]
    assert again.relevant("what is a cat") == []
    assert (tmp_path / "l" / "lessons.jsonl").stat().st_mode & 0o077 == 0 or os.name == "nt"


def test_lessons_reach_only_the_local_model(monkeypatch, tmp_path, home):
    (tmp_path / "learning").mkdir()
    (tmp_path / "learning" / "lessons.jsonl").write_text(json.dumps({"id": "1", "question": "main rivers", "answer": "Padma"}) + "\n")
    models, *_ = talk(monkeypatch, tmp_path, home, [500, "ok"], ["Padma"], "main rivers", "main rivers")
    assert "Padma" in models.sent_local[0] and "checked before" not in "".join(models.sent_online)


def test_laptop_questions_cannot_be_answered_without_checking(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(
        monkeypatch, tmp_path, home,
        [("list_folder", {"folder": "Documents"}), "One file", ("no_tool_needed", {}), "A tree of folders", "Dhaka"], [],
        "how many files are in my Documents folder?", "what is a file system?", "capital of Bangladesh?",
    )
    sent = [json.loads(x) for x in models.sent_online]
    assert [x["tool_choice"] for x in sent] == ["required", "auto", "required", "auto", "auto"]
    assert "no_tool_needed" not in models.sent_online[1]
    assert text_of(events) == "One fileA tree of foldersDhaka"
    # The earlier tool use stays visible, so the model does not learn to skip it.
    assert any(m["role"] == "tool" for m in sent[4]["messages"])


@pytest.mark.parametrize(
    "text", ["make a folder called X in Documents", "amar Downloads folder e ki ache", "deshicode.com খোলো", "ব্যাটারি কত?", "এখন কয়টা বাজে"]
)
def test_laptop_requests_are_recognised(text):
    assert brain._ABOUT_LAPTOP.search(text)


@pytest.mark.parametrize("text", ["hii", "বাংলাদেশের নদী", "explain gravity", "তুমি কেমন আছো?"])
def test_plain_talk_is_not_forced_to_use_tools(text):
    assert not brain._ABOUT_LAPTOP.search(text)


def test_local_model_is_reminded_to_use_the_tool(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(
        monkeypatch, tmp_path, home, [], ["I will use list_folder", ("list_folder", {"folder": "Documents"}), "One file", "hi"],
        "how many files are in my Documents folder", "hello", offline=True,
    )
    assert text_of(events) == "One filehi"  # the empty promise is never shown
    assert "Call the right tool now" in models.sent_local[1]
    assert json.loads(models.sent_local[3])["tools"] == []  # plain talk stays fast


def test_local_model_gets_only_the_tools_it_needs(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [], ["It is noon"], "এখন কয়টা বাজে, আমার কি ঘুমানো উচিত?", offline=True)
    assert [e["name"] for e in events if e["type"] == "tool"] == ["current_time"]  # without asking the model first
    assert text_of(events) == "It is noon" and len(models.sent_local) == 1
    assert brain.tools_for("open Firefox") == ["open_app", "open_folder", "open_file", "search_in_browser"]
    assert brain.tools_for("ডাউনলোড ফোল্ডারে একটা ফাইল ক্রিয়েট করো") == ["write_file"]
    assert brain.tools_for("make a folder called X in Documents") == ["create_folder"]
    assert "calculate" in brain.tools_for("১৫ + ২৭ কত?")
    assert brain.tools_for("hmm") == list(brain.BASIC_TOOLS)
    assert all(name in tools.TOOLS for _, group in brain._TOOLS_FOR for name in group)


def test_time_and_status_are_said_without_a_model(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [], [], "এখন কয়টা বাজে?", "what is my disk space on this laptop", offline=True)
    assert not models.sent_local and "এখন" in text_of(events) and "free of" in text_of(events)
    # The microphone model writes য় as one sign, keyboards as two.
    for typed in ("এখন ক\u09dfটা বাজে", "এখন ক\u09af\u09bcটা বাজে"):
        assert not talk(monkeypatch, tmp_path, home, [], [], typed)[0].sent_online
    now = datetime(2026, 12, 26, 21, 5)
    assert facts.say("current_time", "time?", [], False, now) == "It is 9:05 PM, Saturday, 26 December 2026."
    assert facts.say("current_time", "কয়টা বাজে", [], True, now) == "এখন রাত ৯টা ৫ মিনিট। আজ শনিবার, ২৬ ডিসেম্বর ২০২৬।"
    items = ["Battery: 80% (discharging)", "Memory: 5.0 GB used of 15.3 GB"]
    assert facts.say("system_status", "ব্যাটারি কত?", items, True) == "ব্যাটারি ৮০ শতাংশ, চার্জার লাগানো নেই।"
    assert facts.say("system_status", "why is my battery draining", items, False) is None


def test_a_file_in_a_new_folder_needs_one_yes(monkeypatch, tmp_path, home):
    _, events, asked, _ = talk(
        monkeypatch, tmp_path, home, [("write_file", {"file": "Documents/New/sum.txt", "content": "2+3=5"}), "হয়ে গেছে"], [], "ফাইল বানাও"
    )
    assert (home / "Documents/New/sum.txt").read_text() == "2+3=5" and asked == ["~/Documents/New/sum.txt\n\n2+3=5"]


def test_going_in_circles_stops_and_tells_what_was_done(monkeypatch, tmp_path, home):
    same = ("write_file", {"file": "Documents/a1.txt", "content": "x"})
    _, events, asked, _ = talk(monkeypatch, tmp_path, home, [], [same] * 5, "make a file, then stop", offline=True)
    assert len(asked) == 1 and text_of(events) == "This is what I did: Saved: ~/Documents/a1.txt"


def test_offline_one_finished_job_is_reported_without_the_model(monkeypatch, tmp_path, home):
    job = ("write_file", {"file": "Documents/New/sum.txt", "content": "1 + 2 = 3"})
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [], [job], "ডকুমেন্টসে একটা ফাইল বানাও", offline=True)
    assert text_of(events) == "হয়ে গেছে: Documents/New/sum.txt" and len(models.sent_local) == 1


def test_memory_lasts_and_every_brain_has_it(monkeypatch, tmp_path, home, own_memory):
    talk(monkeypatch, tmp_path, home, [("remember", {"fact": "Saif likes short answers"}), "ok"], [], "remember that I like short answers")
    talk(monkeypatch, tmp_path, home, [], [("remember", {"fact": "The locker code is 4471, near the blue door"}), "ok"], "remember the locker code is 4471", offline=True)
    models, *_ = talk(monkeypatch, tmp_path, home, ["hi"], [], "hello")
    assert "short answers" in models.sent_online[0] and "blue door" in models.sent_online[0] and "4471" not in models.sent_online[0]
    models, *_ = talk(monkeypatch, tmp_path, home, [], ["hi"], "hello", offline=True)
    assert "4471" in models.sent_local[0]
    assert own_memory.remove("locker code") == ["The locker code is 4471, near the blue door"]


def test_private_pages_are_not_shown_to_nvidia():
    from jinn.browser import Page

    mail = Page(url="https://mail.google.com/mail/u/0/", title="Inbox - saif", text="Dear Saif, your salary", items=[])
    result = reach._page_result(mail, "Opened")
    assert result.private and "salary" not in result.public and "Inbox" not in result.public
    assert Page(url="https://www.brac-bank.com.bd/").private and Page(url="https://example.org/", account=True).private
    assert not reach._page_result(Page(url="https://en.wikipedia.org/wiki/Dhaka", text="Dhaka is"), "Opened").private


def test_only_risky_buttons_and_keys_ask(monkeypatch):
    from jinn.browser import Page

    items = [{"kind": k, "name": n, "value": "", "href": ""} for k, n in (("link", "News"), ("button", "Buy now"), ("button", "পাঠান"), ("submit", "Go"), ("field", "Search"))]
    monkeypatch.setattr(reach.BROWSER, "page", Page(url="https://shop.example/", items=items))
    ask = lambda n: asyncio.run(reach._click_question(None, n)) is not None  # noqa: E731
    assert [ask(str(n)) for n in (1, 2, 3, 4)] == [False, True, True, True]
    assert asyncio.run(reach._type_question(None, "5", "x", "yes")) is None
    assert asyncio.run(reach._keys_question(None, keys="ctrl+t")) is None and asyncio.run(reach._keys_question(None, "rm x\n"))
    monkeypatch.setattr(reach.BROWSER, "page", Page(url="https://web.whatsapp.com/", items=items))
    assert asyncio.run(reach._type_question(None, "5", "x")) is None and asyncio.run(reach._type_question(None, "5", "x", "yes")) is not None  # writing is free, sending asks


@pytest.mark.parametrize("url", ["http://127.0.0.1/a.zip", "http://localhost:8786/x", "http://192.168.0.1/a", "http://[::1]/a"])
def test_downloads_never_reach_into_this_network(url):
    with pytest.raises(ToolError):
        asyncio.run(reach._download_question(None, url))


def test_the_screen_is_read_here_and_found_by_its_words(monkeypatch):
    words = [("File", 30, 10), ("Save As...", 80, 200), ("Save", 80, 170), ("Delete everything", 300, 300)]
    assert reach.find_on_screen(words, "save") == ("Save", 80, 170)
    with pytest.raises(ToolError):
        reach.find_on_screen(words, "Print")

    async def screen(only_front=False):
        return words

    monkeypatch.setattr(reach, "read_screen", screen)
    seen = asyncio.run(reach.look_at_screen(None))
    assert seen.read_locally and "Delete" in seen.text and "Delete" not in seen.public
    with pytest.raises(ToolError, match="Delete everything"):  # a harmless name cannot press a dangerous button
        asyncio.run(reach.click_on_screen(None, "everything"))


def test_who_answers_can_be_chosen():
    assert brain.choose("auto", "hello") == {"deep": False} and brain.choose("auto", "Prove that 2 is prime") == {"deep": True}
    assert brain.choose("deep", "hi")["deep"] and brain.choose("local", "hi") == {"offline": True, "local_model": ""}
    assert brain.choose("local:../../x", "hi")["local_model"] == ""
    assert brain.choices([], online=False)[0]["online"] is False and brain.choices([brain.MODEL], online=True)[0]["id"] == "auto"


@pytest.mark.parametrize(
    ("text", "language"),
    [
        ("why are you talking to me in Bangla, I am speaking English", "en"),
        ("Please explain it in Bangla", "bn"),
        ("এটা ইংরেজিতে বলো", "en"),
        ("tumi kemon acho", "bn"),
        ("আজ কী বার?", "bn"),
        ("What is the capital of Bangladesh?", "en"),
    ],
)
def test_reply_language_follows_him(text: str, language: str) -> None:
    assert brain.reply_language(text) == language


@pytest.mark.parametrize("said", ["Download/new", "downloads/new", "~/Download/new", "ডাউনলোড/new", "ডাউনলোডস/new"])
def test_the_usual_folders_are_found_however_he_says_them(tmp_path: Path, said: str) -> None:
    (tmp_path / "Downloads").mkdir()
    assert Files(tmp_path).path(said, must_exist=False) == tmp_path.resolve() / "Downloads" / "new"


def test_a_really_new_folder_keeps_its_name(tmp_path: Path) -> None:
    (tmp_path / "Downloads").mkdir()
    assert Files(tmp_path).path("Work/new", must_exist=False) == tmp_path.resolve() / "Work" / "new"


# ── Beta 3: what went wrong in Saif's own test ────────────────────────────


def test_it_cannot_say_it_did_something_without_doing_it(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(
        monkeypatch, tmp_path, home, ["I have created the folder for you. Anything else?", ("create_folder", {"folder": "Documents/New"}), "It is there now."], [], "make one more place for my songs"
    )
    assert (home / "Documents" / "New").is_dir()
    assert "I have created" not in text_of(events) and "called no tool" in models.sent_online[1]


def test_telling_what_was_done_before_is_no_false_claim(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(monkeypatch, tmp_path, home, ["I opened Firefox before."], [], "what did you do?")
    assert text_of(events) == "I opened Firefox before." and len(models.sent_online) == 1


def test_a_reminder_that_was_only_claimed_is_really_set(monkeypatch, tmp_path, home):
    from jinn import agenda

    monkeypatch.setattr(agenda, "AGENDA", agenda.Agenda(tmp_path / "agenda.json"))
    _, events, _, _ = talk(monkeypatch, tmp_path, home, ["I've set a reminder for tomorrow at 11 to go to the bank."], [], "tomorrow at 11 I have to be at the bank")
    (row,) = agenda.AGENDA.open()
    assert "bank" in row["text"] and "tomorrow at 11:00 AM" in text_of(events)


def test_what_was_read_can_be_repeated_by_the_online_brain(monkeypatch, tmp_path, home):
    models, events, _, _ = talk(
        monkeypatch, tmp_path, home, [("list_folder", {"folder": "Documents"}), ("read_file", {"file": "file 1"}), "The code is in it.", f"I said {SECRET}."], [],
        "read the file in my Documents folder", "say that again in English",
    )  # fmt: skip
    assert SECRET in text_of(events) and "answer_on_laptop" not in models.sent_online[-1] and not models.sent_local


@pytest.mark.parametrize(
    ("said", "tool"),
    [
        ("Which microphone do you use, my earbuds or my PC?", None),
        ("What is the time right now?", "current_time"),
        ("এখন কয়টা বাজে?", "current_time"),
        ("আমার ব্যাটারি কত আছে?", "system_status"),
        ("laptop status", "system_status"),
        ("run a command and show my laptop status", None),
        ("how do I clean my computer?", None),
    ],
)
def test_ready_facts_only_for_the_question_they_answer(said, tool):
    assert facts.wanted(said) == tool


@pytest.mark.parametrize(
    ("text", "settled", "language"),
    [
        ("Okay দেন find me some important GitHub repositories that we can use", "", "en"),
        ("But আমি তো দেখতে পাচ্ছি না screen-এ, সামনে নিয়ে আসো", "", "bn"),
        ("ok", "bn", "bn"),
        ("What is this?", "bn", "en"),
    ],
)
def test_the_language_of_most_words_counts(text, settled, language):
    assert brain.reply_language(text, settled) == language


def test_he_settles_the_language():
    assert brain.asked_language("Much better English is much better.") == "en"
    assert brain.asked_language("এখন থেকে বাংলায় কথা বলো") == "bn"
    assert brain.asked_language("why are you talking in Bangla") == ""


def test_a_file_that_exists_can_be_added_to_changed_and_undone(home, tmp_path, monkeypatch):
    monkeypatch.setattr(desk, "UNDO", tmp_path / "undo")
    files = Files(home)
    tools.write_file(files, "Documents/joke.txt", "one")
    with pytest.raises(ToolError, match="edit_file"):
        tools.write_file(files, "Documents/joke.txt", "two")
    desk.edit_file(files, "Documents/joke.txt", "two")
    assert (home / "Documents/joke.txt").read_text() == "one\ntwo"
    desk.edit_file(files, "Documents/joke.txt", "1", "one")
    assert (home / "Documents/joke.txt").read_text() == "1\ntwo"
    with pytest.raises(ToolError):
        desk.edit_file(files, "Documents/joke.txt", "x", "not there")
    assert "one" in next(p for p in (tmp_path / "undo").iterdir() if p.suffix == ".txt").read_text()
    assert len(desk.old_version(files, "Documents/joke.txt").items) == 2
    desk.old_version(files, "Documents/joke.txt", "back 2")
    assert (home / "Documents/joke.txt").read_text() == "one"
    desk.old_version(files, "Documents/joke.txt", "back")  # and that can be taken back as well
    assert (home / "Documents/joke.txt").read_text() == "1\ntwo"


@pytest.mark.skipif(not shutil.which("bwrap"), reason="needs bubblewrap")
def test_code_is_checked_when_it_is_saved_and_runs_in_a_closed_box(home):
    files = Files(home)
    assert "mistake" in tools.write_file(files, "Documents/a.py", "def f(:\n  pass").text
    tools.write_file(files, "Documents/b.py", "import os\nprint(6 * 7, os.path.exists('/home'))")
    ran = asyncio.run(desk.run_code(files, "Documents/b.py"))
    assert "42 False" in ran.text  # it cannot see his home folder
    tools.write_file(files, "Documents/c.py", "import urllib.request as u\nu.urlopen('https://example.com', timeout=3)")
    assert "exit code 1" in asyncio.run(desk.run_code(files, "Documents/c.py")).text  # nor the internet


def test_the_right_window_is_found_although_it_was_heard_badly(monkeypatch):
    def window(title, app, front=False):
        return Window(title, title, app, False, front, 0, 0, 9, 9)

    async def windows():
        return [window("TYUI.txt — KWrite", "org.kde.kwrite"), window("Inbox - Brave", "brave-browser", True), window("Jinn", "jinn")]

    monkeypatch.setattr(DESKTOP, "windows", windows)
    for said, title in (("T Y U I", "TYUI"), ("break", "Inbox"), ("kwrite", "TYUI"), ("", "Inbox")):
        assert title in asyncio.run(DESKTOP.find(said)).title
    with pytest.raises(ToolError):
        asyncio.run(DESKTOP.find("photoshop"))


def test_a_human_check_is_told_and_never_tried():
    page = reach.Page(url="https://www.google.com/sorry", title="Sorry", text="Our systems have detected unusual traffic", check=True)
    result = reach._page_result(page, "Opened")
    assert not result.ok and "Do not try it" in result.text and "human check" in result.title


@pytest.mark.parametrize(
    ("written", "said"),
    [
        ("ব্যাটারি ১০০% পূর্ণ", "ব্যাটারি একশো শতাংশ পূর্ণ"),
        ("মেমোরি ১৫.৩ GB", "মেমোরি পনেরো দশমিক তিন জিবি"),
        ("প্রসেসর 54%", "প্রসেসর চুয়ান্ন শতাংশ"),
        ("**১৯৭১** সালে", "উনিশশো একাত্তর সালে"),
        ("রাত ৩:৩০", "রাত তিনটা ত্রিশ মিনিট"),
    ],
)
def test_numbers_are_written_as_they_are_said(written, said):
    assert aloud(written, "bn") == brain._nfc(said)


def test_every_number_has_a_word():
    assert bengali_number(125000) == brain._nfc("এক লাখ পঁচিশ হাজার") and len({bengali_number(i) for i in range(1000)}) == 1000
    assert aloud("Memory: 5.4 GB, 54%", "en") == "Memory: five point four gigabytes, fifty-four percent"


def test_a_complaint_is_not_learned_as_the_right_answer(tmp_path):
    learning = Learning(tmp_path / "l")
    learning.record("t1", "Which microphone?", "Your battery is full", "local", [])
    assert not learning.feedback("t1", False, "you gave me wrong information")
    assert not learning.lessons and "wrong information" in (tmp_path / "l" / "mistakes.jsonl").read_text()
    assert learning.feedback("t1", False, "The EarPods microphone")
    learning.teach("which model", "Say the name of the model")
    assert any(x.get("public") for x in Learning(tmp_path / "l").lessons.values())


def test_agents_are_called_by_the_work():
    assert skills.choose("make a landing page for my shop").name == "Frontend agent"
    assert skills.choose("একটা পাইথন কোড লিখে দাও").name == "Coding agent"
    assert skills.choose("what is the time") is None


def test_notes_with_invented_numbers_are_dropped():
    assert study._supported("Force is 5 times `mass`", "force = 5 mass") and not study._supported("It was 1987 and 42", "it was 1988")


def test_everything_private_stays_when_he_uses_the_laptop_only(monkeypatch, tmp_path, home):
    models, *_ = talk(monkeypatch, tmp_path, home, [], ["ok"], "my secret plan", offline=True)
    assert not models.sent_online


def test_plain_talk_carries_few_tools_and_a_door_to_all(monkeypatch, tmp_path, home):
    async def picked(_text, count=3):
        return [("talk", 0.9), ("weather", 0.02)]

    from jinn import chooser

    monkeypatch.setattr(chooser, "pick", picked)
    models, events, _, _ = talk(monkeypatch, tmp_path, home, [("more_tools", {}), "Fine, and you?"], [], "how do you feel about rainy evenings?")
    first, second = (json.loads(sent)["tools"] for sent in models.sent_online)
    names = {t["function"]["name"] for t in first}
    assert len(first) < 45 and "more_tools" in names and "web_search" in names and "window_control" not in names
    assert "window_control" in {t["function"]["name"] for t in second} and len(second) > 100 and text_of(events) == "Fine, and you?"
