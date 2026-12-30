"""Beta 6: one act one picture, the search that shows where it looks, cards, hands that throw, and the school of the models."""

import asyncio
import json
import math
import re
from pathlib import Path

import pytest

pytest.importorskip("aiohttp")
from aiohttp.test_utils import TestClient, TestServer

from jinn import brain, commands, hands, school, space, tools
from jinn.tools import TOOLS, Files, ToolError
from jinn import server as jinn_app

UI = Path(tools.__file__).with_name("ui")


@pytest.fixture
def home(tmp_path, monkeypatch):
    for name, text in {"Documents/report.txt": "a", "Documents/Old/report 2025.txt": "bb", "Pictures/cat.txt": "c", "Music/song.txt": "d", ".hidden/report.txt": "x", "Documents/passwords report.txt": "secret"}.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    monkeypatch.setenv("JINN_HOME", str(tmp_path))
    return tmp_path


# ── One act, one picture ──────────────────────────────────────────────────


def _acts() -> dict[str, str]:
    text = (UI / "acts.js").read_text()
    body = text[text.index("const ACTS = {") : text.index("/** Draw one act into a pen")]
    names = list(re.finditer(r"(?m)^    (\w+)\(g, t(?:, e)?(?:, k)?\) \{", body))
    return {m[1]: body[m.end() : names[i + 1].start() if i + 1 < len(names) else None] for i, m in enumerate(names)}


def test_every_tool_has_its_own_picture():
    acts = _acts()
    assert set(TOOLS) <= set(acts), sorted(set(TOOLS) - set(acts))
    bodies = [re.sub(r"\s+", "", b) for b in acts.values()]
    assert len(set(bodies)) == len(bodies)


def test_pictures_do_not_depend_on_chance():
    assert "Math.random" not in "".join(_acts().values())  # the same act always looks the same


def test_his_words_are_shown_but_never_a_secret():
    assert space.showable("Buy milk and eggs") == "Buy milk and eggs"
    assert space.showable("কাল মিটিং আছে") == "কাল মিটিং আছে"
    for secret in ("my password is hunter2", "018273 is the code", "OTP 5521", "sk-abcdefghijklmnopqrstuvwxyz0123", "পাসওয়ার্ড হলো আম", "12345678"):
        assert space.showable(secret) == ""


def test_an_act_tells_only_what_its_picture_needs():
    assert space.acting("set_volume", {"level": "40"}) == {"level": 0.4}
    assert space.acting("set_volume", {"level": "mute"}) == {"level": 0.0}
    assert space.acting("window_control", {"action": "Close", "window": "secret.txt"}) == {"how": "close"}
    assert space.acting("use_keyboard", {"text": "hello world"}) == {"count": 11, "words": "hello world"}
    assert space.acting("read_file", {"file": "Documents/a.txt"}) == {"about": "Documents/a.txt"}
    assert space.acting("open_app", "nonsense") == {}


# ── The search ────────────────────────────────────────────────────────────


def test_the_search_leaves_a_true_trace_and_cards(home):
    files = Files()
    found = tools.find_files(files, "report")
    seen = {name: (count, hits) for name, count, hits in files.trace}
    assert seen["Documents"][1] == 1 and seen["Documents/Old"] == (1, 1) and seen["Music"] == (1, 0)
    assert not any("hidden" in name for name in seen)
    assert [c["name"] for c in found.cards] == ["report.txt", "report 2025.txt"]
    assert found.cards[1]["folder"] == "Documents/Old" and found.cards[0]["n"] == 1
    assert "report" not in found.public  # the names stay here


def test_the_page_hears_of_folders_while_it_looks(home):
    files, told = Files(), []

    async def emit(event):
        told.append(event)

    async def go():
        call = brain.Call("find_files", {"name": "report"})
        return await brain.Brain()._use(call, files, emit, None)

    result = asyncio.run(go())
    assert result.ok and [e["type"] for e in told] == ["tool", "scan", "result"]
    assert told[1]["end"] is True and ["Documents", 1, 1] in told[1]["folders"] or any(f[0] == "Documents" for f in told[1]["folders"])
    assert told[2]["cards"][0]["name"] == "report.txt"


def test_a_long_search_is_thinned_but_keeps_every_hit():
    files, told = Files(), []
    files.trace.extend((f"A/{i}", 3, int(i in (7, 311))) for i in range(400))

    async def emit(event):
        told.append(event)

    asyncio.run(brain.Brain._shown("x", files, emit, end=True))
    names = [f[0] for f in told[0]["folders"]]
    assert len(names) < 70 and {"A/7", "A/311"} <= set(names)


def test_folders_for_his_space(home):
    shown = {f["name"]: f for f in space.folders(home)}
    assert set(shown) == {"Documents", "Pictures", "Music"}
    assert shown["Documents"]["files"] == 1 and shown["Documents"]["folders"] == [{"name": "Old", "files": 1}]  # the secret one is not counted


# ── Cards, over the server ────────────────────────────────────────────────


def _server(work):
    async def go():
        async with TestClient(TestServer(jinn_app.create_app())) as client:
            return await work(client)

    return asyncio.run(go())


def test_a_card_laid_on_the_orb_is_this_file(home, monkeypatch):
    opened = []

    async def open_file(files, file, where=""):
        opened.append(files.path(file).name)

    monkeypatch.setattr(brain.desk, "open_file", open_file)

    async def work(client):
        got = await (await client.post("/api/file", json={"session": "s", "folder": "Documents"})).json()
        assert {c["name"] for c in got["cards"]} == {"report.txt", "Old"}
        number = next(c["n"] for c in got["cards"] if c["name"] == "report.txt")
        assert (await client.post("/api/file", json={"session": "s", "n": number, "do": "open"})).status == 200
        assert (await client.post("/api/file", json={"session": "s", "n": number, "do": "keep"})).status == 200
        files = client.server.app[jinn_app._STATE].brain.session("s").files
        assert files.held.name == "report.txt"
        assert (await client.post("/api/file", json={"session": "s", "n": number, "do": "drop"})).status == 200 and files.held is None
        assert (await client.post("/api/file", json={"session": "s", "n": 99, "do": "open"})).status == 404
        assert (await client.post("/api/file", json={"session": "s", "n": number, "do": "delete"})).status == 400
        assert (await client.post("/api/file", json={"session": "s", "folder": "../.."})).status == 404
        return True

    assert _server(work) and opened == ["report.txt"]


def test_letters_are_served_and_school_can_be_asked(home):
    async def work(client):
        font = await client.get("/ui/anek-bangla.woff2")
        assert font.status == 200 and font.content_type == "font/woff2" and (await font.read())[:4] == b"wOF2"
        told = await (await client.get("/api/school?after=0")).json()
        assert told["studying"] is False
        assert (await client.get("/api/note?n=999999")).status == 404
        return True

    assert _server(work)


# ── The workbench ─────────────────────────────────────────────────────────


def test_only_a_drawing_reaches_the_workbench():
    good = {"name": "Wheel", "shape": "disc", "size": [10, 10, 2], "at": [0, 0, 0], "apart": [0, 0, 40], "color": "#aabbcc"}
    made = space.checked({"name": "Watch", "parts": [good] * 4 + [{"name": "bad", "shape": "script", "size": [1, 1, 1]}, {"name": "nan", "shape": "slab", "size": ["x", 1, 1]}]}, "watch")
    assert len(made["parts"]) == 4
    huge = space.checked({"parts": [good | {"size": [1e9, 5, 5], "color": "url(x)"}] * 4}, "watch")["parts"][0]
    assert huge["size"][0] == 260 and huge["color"] == "#8fa3c2"
    with pytest.raises(ToolError):
        space.checked({"parts": [good]}, "watch")


def test_the_phone_needs_no_brain():
    result = asyncio.run(space.take_apart(Files(), "আমার মোবাইল"))
    assert result.show == {"view": "bench"}


# ── Hands ─────────────────────────────────────────────────────────────────

OPEN = [(0.5, 0.9), (0.42, 0.82), (0.36, 0.74), (0.31, 0.67), (0.27, 0.61), (0.44, 0.62), (0.42, 0.48), (0.41, 0.4), (0.4, 0.32), (0.5, 0.6), (0.5, 0.45), (0.5, 0.36), (0.5, 0.28), (0.56, 0.62), (0.57, 0.48), (0.58, 0.4), (0.59, 0.33), (0.62, 0.66), (0.64, 0.55), (0.66, 0.49), (0.67, 0.43)]


def _moved(dx=0.0, dy=0.0, joints=OPEN):
    return [(x + dx, y + dy) for x, y in joints]


def _awake():
    g, now = hands.Gestures(), 100.0
    for _ in range(24):
        now += 1 / 30
        g.see([_moved(-0.2)], now)
    assert g.awake
    return g, now


def test_an_open_hand_thrown_sideways_is_a_throw_and_slow_moving_is_not():
    g, now = _awake()
    acts = []
    for i in range(1, 9):
        now += 1 / 30
        acts += g.see([_moved(-0.2 + i * 0.055)], now)
    assert [a.kind for a in acts] == ["swipe"] and acts[0].by == 1  # once, and its way back is none
    for i in range(1, 9):
        now += 1 / 30
        assert not [a for a in g.see([_moved(0.24 - i * 0.055)], now) if a.kind == "swipe"]
    g, now = _awake()
    for i in range(60):
        now += 1 / 30
        assert not g.see([_moved(-0.2 + i * 0.007)], now)


def test_the_telephone_sign_calls_once():
    call = list(OPEN)
    for tip, mid in ((8, 6), (12, 10), (16, 14)):
        root = call[tip - 3]
        call[mid], call[mid + 1], call[tip] = (root[0], root[1] - 0.05), (root[0], root[1] + 0.02), (root[0], root[1] + 0.09)
    call[4] = (0.2, 0.62)
    assert hands.pose(call, 0.75) == "call"
    g, now = _awake()
    acts = []
    for _ in range(60):
        now += 1 / 30
        acts += g.see([_moved(-0.2, joints=call)], now)
    assert [a.kind for a in acts] == ["call"]


def test_the_pointer_flows_between_two_pictures():
    """Thirty pictures a second from the camera become steps no larger than a third of the picture's own."""
    glide = hands._Glide(lambda x, y: None)
    now, places, truth = 10.0, [], []
    for i in range(60):
        x = 300 + 600 * math.sin(i / 14)
        glide.aim(x, 200, now)
        for _ in range(4):
            now += 1 / 120
            places.append(glide.step(now, 1 / 120)[0])
            truth.append(300 + 600 * math.sin((now - 10.0) * 30 / 14))
    steps = [abs(b - a) for a, b in zip(places[20:], places[21:])]
    raw = max(abs(600 * math.sin((i + 1) / 14) - 600 * math.sin(i / 14)) for i in range(60))
    assert max(steps) < raw * 0.45
    assert max(abs(a - b) for a, b in zip(places[40:], truth[40:])) < 75  # and it does not hang behind


def test_a_throw_is_for_the_room_alone_when_it_has_something_to_throw(monkeypatch):
    pressed = []
    monkeypatch.setattr(hands.Hands, "_post", lambda self, event: pressed.append(event.key))
    mine = hands.Hands()
    mine.page = True
    mine._do(hands.Act("swipe", by=1))
    assert pressed == [] and mine.event[1:] == ["swipe", 1]
    mine.page = False
    mine._do(hands.Act("flick", by=1))
    assert pressed == ["pagedown", "pagedown"]


def test_of_is_off_when_he_speaks_of_his_hands():
    for said in ("hand gesture of", "Handsetter off", "turn of hand control"):
        assert commands.match(said).values == {"state": "off"}, said


# ── The school of the models ──────────────────────────────────────────────


@pytest.fixture
def classroom(tmp_path, monkeypatch):
    monkeypatch.setattr(school, "FOLDER", tmp_path)
    monkeypatch.setattr(school, "WAYS", school.Net("ways", tmp_path))
    school.EVENTS.clear()

    async def embed(texts, question=False):
        import numpy as np

        rows = np.zeros((len(texts), 256), np.float32)
        for row, text in zip(rows, texts):
            for word in re.findall(r"\w+", text.lower()):
                row[hash(word) % 256] += 1
        return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-6)

    monkeypatch.setattr("jinn.knowledge.embed", embed)

    async def ready(who):
        return True

    async def teacher(prompt, words=0, system=""):
        return "When he names a song, play it."

    monkeypatch.setattr(school, "pupil_ready", ready)
    monkeypatch.setattr(school, "ask_teacher", teacher)
    return tmp_path


def _pupils(monkeypatch, knows, learns):
    """knows: who takes the right tool by itself. learns: who takes it after a lesson."""

    async def ollama(messages, offered, model, long=False, quick=False):
        who = next(w for w, m in school.PUPILS.items() if m == model)
        taught = "What was right" in messages[-1]["content"]
        yield brain.Call("play_video" if who in (learns if taught else knows) else "open_app", {})

    monkeypatch.setattr(brain, "_ollama", ollama)


ROW = {"tool": "play_video", "wish": "Play Despacito for me", "second": "Put on some Tagore songs", "args": {"query": "Despacito"}}


def test_the_one_who_knows_teaches_the_other(classroom, monkeypatch):
    _pupils(monkeypatch, knows={"qwen"}, learns={"gemma", "qwen"})
    book = school.record()
    asyncio.run(school.tool_lesson([ROW], book))
    assert book["by"] == {"qwen>gemma": [1, 1]}
    school.WAYS.load()
    assert [n["teacher"] for n in school.WAYS.notes] == ["qwen"] and "play_video" in school.WAYS.notes[0]["text"]
    told = school.EVENTS[-1]
    assert (told["from"], told["to"], told["ok"], told["kept"]) == ("qwen", "gemma", True, True)
    pair = json.loads((classroom / "train.jsonl").read_text().splitlines()[0])
    assert json.loads(pair["assistant"])["tool"] == "play_video"


def test_a_lesson_that_does_not_help_is_thrown_away(classroom, monkeypatch):
    _pupils(monkeypatch, knows=set(), learns={"qwen"})
    book = school.record()
    asyncio.run(school.tool_lesson([ROW], book))
    assert book["by"] == {"nemotron>gemma": [1, 0], "nemotron>qwen": [1, 1]}  # nobody here knew it, so the large one taught
    school.WAYS.load()
    assert [n["pupil"] for n in school.WAYS.notes] == ["qwen"]


def test_what_is_in_the_exam_is_never_studied(classroom):
    school._save("wishes.json", [{"wish": f"w{i}", "tool": "x"} for i in range(20)])
    exam, study = ({w["wish"] for w in school.wishes(exam=e)} for e in (True, False))
    assert len(exam) == 5 and not exam & study


def test_bangla_numbers_are_numbers():
    assert school.number("ধাপ ১: ৫+৭\n#### ১২") == 12 and school.number("উত্তর ৩.৫ টাকা") == 3.5 and school.number("জানি না") is None


def test_nothing_of_his_is_in_the_school():
    text = Path(school.__file__).read_text()
    assert not re.search(r"\b(MEMORY|Learning|DEFAULT_FOLDER|turns\.jsonl|VOICES)\b", text)


def test_a_file_moves_over_the_map_as_what_it_is(tmp_path):
    from jinn import space
    from jinn.tools import Files

    (tmp_path / "Documents" / "Old").mkdir(parents=True)
    (tmp_path / "Videos").mkdir()
    (tmp_path / "Documents" / "Old" / "plan.pdf").write_bytes(b"%PDF-")
    files = Files(home=tmp_path)
    assert space.moving("download_file", {"url": "https://x.org/a/Notes.PDF?v=2"}, files) == {"kind": "pdf", "at": "Downloads"}
    assert space.moving("download_file", {"url": "https://x.org/"}, files)["kind"] == "file"
    assert space.moving("write_file", {"file": "Documents/new/page.html"}, files) == {"kind": "html", "file": "page.html", "at": "Documents/new"}
    assert space.moving("move_file", {"file": "Documents/Old/plan.pdf", "to_folder": "Videos"}, files) == {"kind": "pdf", "file": "plan.pdf", "at": "Documents/Old", "to": "Videos"}
    assert space.moving("trash_file", {"file": "Documents/none.pdf"}, files) == {}
    assert space.moving("trash_file", {"file": "../../etc/passwd"}, files) == {}
    assert space.moving("run_command", {"command": "ls"}, files) == {}
    assert space.moving("list_folder", {"folder": "Documents/Old"}, files) == {"at": "Documents/Old"}
    assert space.moving("list_folder", {"folder": "~"}, files) == {}


def test_a_card_shows_the_real_words_and_a_page_runs_nothing(tmp_path):
    import zipfile

    from jinn import space
    from jinn.tools import Files, ToolError, card

    files = Files(home=tmp_path)
    (tmp_path / "a.txt").write_text("hello\n" * 9000)
    (tmp_path / "p.html").write_text("<script>1</script>")
    (tmp_path / "x.zip").write_bytes(b"PK")
    with zipfile.ZipFile(tmp_path / "d.docx", "w") as packed:
        packed.writestr("word/document.xml", "<w:p><w:t>One &amp; two</w:t></w:p><w:p><w:t>Three</w:t></w:p>")
    n = {name: card(files, tmp_path / name)["n"] for name in ("a.txt", "p.html", "x.zip", "d.docx")}
    assert [card(files, tmp_path / name)["face"] for name in n] == ["text", "text", "", "text"]
    assert len(space.first_lines(files, n["a.txt"])) == 700 and len(space.first_lines(files, n["a.txt"], True)) == 40_000
    assert space.first_lines(files, n["d.docx"]) == "One & two\nThree"
    assert space.whole(files, n["p.html"])[1] == "text/html"
    for what in (lambda: space.whole(files, n["x.zip"]), lambda: space.first_lines(files, n["x.zip"]), lambda: space.thumbnail(files, n["a.txt"])):
        with pytest.raises(ToolError):
            what()


def test_jinn_changes_its_own_design_only_when_it_fits(tmp_path, monkeypatch):
    from jinn import redesign, skills
    from jinn.tools import ToolError

    ui = tmp_path / "ui"
    ui.mkdir()
    (ui / "a.js").write_text('  const COLOR = "#7cd8ff";\n  function glow(x) { // the light\n    return x;\n  }\n')
    (ui / "s.css").write_text("#a { color: red; }")
    monkeypatch.setattr(redesign, "UI", ui)
    monkeypatch.setattr(redesign, "KEPT", tmp_path / "looks")
    assert "2 glow: the light" in redesign.index()
    assert redesign.pieces({"pieces": [{"file": "a.js", "from": 1, "to": 3}, {"file": "../x.js", "from": 1, "to": 3}]}) == [("a.js", 1, 3)]
    new = redesign.tried([{"file": "a.js", "old": "#7cd8ff", "new": "#ff0000"}])
    assert "#7cd8ff" in (ui / "a.js").read_text()  # tried, not written
    redesign.write(new, "red")
    assert "#ff0000" in (ui / "a.js").read_text()
    assert redesign.back() == "red" and "#7cd8ff" in (ui / "a.js").read_text()
    for wrong in ([{"file": "a.js", "old": "x", "new": "y"}], [{"file": "a.js", "old": "return x;", "new": "return (x;"}], [{"file": "a.js", "old": "return x;", "new": 'fetch("https://e.com")'}], [{"file": "../b.py", "old": "a", "new": "b"}], [{"file": "s.css", "old": "red; }", "new": "red;"}], []):
        with pytest.raises(ToolError):
            redesign.tried(wrong)
    with pytest.raises(ToolError):
        redesign.back()
    monkeypatch.undo()
    assert "city.js" in redesign.index() and "KINDS" in redesign.index()
    assert skills.choose("change your own design please").name == "Own design"
    assert skills.choose("make me a website with a nice design").name != "Own design"


def test_folders_open_inside_jinn_unless_he_names_the_file_manager(tmp_path):
    from jinn import commands, desk
    from jinn.tools import Files

    (tmp_path / "Downloads").mkdir()
    (tmp_path / "Downloads" / "a.txt").write_text("a")
    for said in ("Show me my downloads folder", "open my downloads", "go to downloads", "show me my download folders", "open downloads in jinn"):
        quick = commands.match(said)
        assert quick and quick.tool == "open_folder" and quick.values == {"folder": "Downloads"}, said
    assert commands.match("open downloads in dolphin").values == {"folder": "Downloads", "where": "file manager"}
    for said in ("ডাউনলোড ফোল্ডারে যাও", "ডাউনলোডস দেখাও", "আমার ডাউনলোড ফোল্ডারটা খোলো"):
        quick = commands.match(said)
        assert quick and quick.values == {"folder": "Downloads"}, said
    assert commands.match("হোম ফোল্ডার খোলো").values == {"folder": "home"}
    result = asyncio.run(desk.open_folder(Files(home=tmp_path), "Downloads"))
    assert result.show == {"folder": "Downloads"} and "1 things" in result.text and "a.txt" not in result.text


def test_the_study_steps_aside_at_once(monkeypatch):
    from jinn import study

    async def go():
        async def long():
            await asyncio.sleep(30)

        async def come():
            await asyncio.sleep(0.2)
            study.LAST_USED[0] += 1

        asyncio.ensure_future(come())
        with pytest.raises(study._HeIsHere):
            await study._unless_he_comes(long(), True)
        async def short():
            return "done"
        assert await study._unless_he_comes(short(), True) == "done"

    asyncio.run(asyncio.wait_for(go(), 5))


def test_the_report_counts_only_what_happened(tmp_path, monkeypatch):
    from jinn import school, study

    monkeypatch.setattr(study, "FOLDER", tmp_path)
    monkeypatch.setattr(school, "FOLDER", tmp_path)
    monkeypatch.setattr(study.NOTES, "load", lambda: None)
    monkeypatch.setattr(study.NOTES, "notes", [{"time": 1798327808, "field": "ai"}, {"time": 1798327900, "field": "ai"}])
    school.tell("A taught B: x. It passed.", kept=True)
    school.tell("A taught B: y. It did not help.", kept=False)
    school.tell("only words")
    told = study.report()
    assert sum(d["passed"] for d in told["days"]) == 1 and sum(d["failed"] for d in told["days"]) == 1
    assert next(d for d in told["days"] if d["notes"])["fields"] == {"ai": 2}


def test_open_models_are_chosen_by_kind_and_by_how_they_are_built(tmp_path, monkeypatch):
    import struct

    from jinn import space, things
    from jinn.tools import Files, ToolError

    kinds = ["car_(automobile)", "laptop_computer", "guitar", "motor", "clock", "scarf"]
    assert [things.kind_of(t, kinds) for t in ("a car", "Laptop", "guitars", "car engine", "my old clock", "the heart", "car f")] == ["car_(automobile)", "laptop_computer", "guitar", "motor", "clock", "", ""]

    def head(told):
        text = json.dumps(told).encode()
        return b"glTF" + struct.pack("<III", 2, 20 + len(text), len(text)) + b"JSON" + text

    mesh = lambda n: {"meshes": [{"primitives": [{"attributes": {"POSITION": 0}}] * n}], "accessors": [{"count": 900}]}
    assert things.weigh(head(mesh(30)))[0] > things.weigh(head(mesh(3)))[0] > 0
    assert things.weigh(head(mesh(5) | {"images": [{"uri": "https://e.com/x.png"}]}))[0] == 0
    assert things.weigh(b"nonsense" * 9) == (0, 0)
    monkeypatch.setattr(things, "FOLDER", tmp_path)
    for name in ("../../etc/passwd", "a" * 32):
        with pytest.raises(ToolError):
            things.model(name)
    (tmp_path / "engine.stl").write_text("solid x")
    shown = asyncio.run(space.take_apart(Files(home=tmp_path), "engine.stl")).show
    assert shown["view"] == "bench" and shown["thing"]["kind"] == "stl"


def test_a_thing_goes_to_the_bench_without_asking_a_model():
    from jinn import commands

    for said, thing in (("Take a car apart.", "car"), ("show me a 3d model of a guitar", "guitar"), ("show me a laptop in 3D", "laptop"), ("show me how a watch is built", "watch"), ("একটা গাড়ি খুলে দেখাও", "car"), ("ল্যাপটপের থ্রিডি মডেল দেখাও", "laptop")):
        quick = commands.match(said)
        assert quick and quick.tool == "take_apart" and quick.values == {"thing": thing}, said
    for said in ("take it apart", "show me this file in 3d", "take the folder apart"):
        assert (quick := commands.match(said)) is None or quick.tool != "take_apart", said
