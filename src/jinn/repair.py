"""Saif tells Jinn what is wrong with it, and Jinn mends itself.

It looks at what really happened (its own record of the last minutes), finds the place in its own source, and
writes the change together with a test. The change counts only when that test fails with the old code and passes
with the new one, and every other test of Jinn still passes too. All of that happens on a copy, in a closed box
without internet. Then he is told what it is, and nothing is put in before he says yes. The old files are kept: he
can take it back with a word, and when Jinn does not start any more afterwards, start.py takes it back by itself.

What it cannot do: change the parts that ask him for permission, guard his files and keys, or this file. And it can
fail. Then it says so, and writes the problem down for Claude (docs/TUNNEL.md).
"""

from __future__ import annotations

import ast
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError

PACKAGE = Path(__file__).parent
ROOT = PACKAGE.parent.parent
KEPT = place.DATA / "repairs"
MINE = "test_jinn_own.py"
# These decide what is allowed, guard his files and keys, or judge the repair. Nobody mends them by voice.
CLOSED = {"repair.py", "redesign.py", "start.py", "settings.py", "tunnel.py", "gemini.py", "online.py", "system/door.py", "system/risk.py", "system/keys.py", "system/uinput.py", "system/win_input.py"}
_NEVER = re.compile(
    r"os\.system|\beval\(|\bexec\(|shell\s*=\s*True|pickle|\.env\b|nvapi|api_key|rmtree|question_for|_costly|\brisky\b|\.confirm\b|confirm\s*=|same_origin|_SECRET|unlink\(|https?://|subprocess|create_subprocess|socket\."
)
_JS_NEVER = re.compile(r"https?://|\beval\(|new Function|\bimport\(|innerHTML|insertAdjacentHTML|document\.write|/api/(?:confirm|command|terminal|key)|WebSocket|sendBeacon")
STATE: dict[str, Any] = {"doing": "", "ready": None, "task": None, "learning": None}  # learning: his record, given by the server


# ── What happened ─────────────────────────────────────────────────────────


def happened(learning: Any, minutes: int = 12) -> str:
    """The last things he said and what became of them. Answers that were made only on this computer stay here."""
    lines = []
    try:
        rows = [json.loads(row) for row in (learning.folder / "turns.jsonl").read_text("utf-8").splitlines()[-14:]]
    except (OSError, ValueError):
        rows = []
    for row in rows:
        if time.time() - row.get("time", 0) > minutes * 60:
            continue
        private = row["brain"] == "local" and any(t.split(" ")[0] in ("read_file", "look_at_screen", "find_files", "list_folder", "recall") for t in row["tools"])
        lines.append(f"- he said: {row['question'][:200]!r}; tools: {row['tools'] or 'none'}; Jinn answered: {'(private)' if private else repr(row['answer'][:200])}")
    return "\n".join(lines) or "(nothing in the last minutes)"


def index() -> str:
    """Every function of Jinn with its line and what it is for, read from the real files."""
    told = []
    for path in sorted(PACKAGE.rglob("*.py")):
        name = path.relative_to(PACKAGE).as_posix()
        if name in CLOSED or "__pycache__" in name:
            continue
        try:
            tree = ast.parse(path.read_text("utf-8"))
        except SyntaxError:
            continue
        told.append(f"\n{name}: {(ast.get_docstring(tree) or '').strip().splitlines()[0] if ast.get_docstring(tree) else ''}")
        for node in tree.body:
            inside = node.body if isinstance(node, ast.ClassDef) else [node]
            for one in inside:
                if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    told.append(f"  {one.lineno}-{one.end_lineno} {node.name + '.' if one is not node else ''}{one.name}: {(ast.get_docstring(one) or '').split(chr(10))[0][:90]}")
                elif isinstance(one, (ast.Assign, ast.AnnAssign)) and one is node:
                    for target in getattr(one, "targets", [getattr(one, "target", None)]):
                        if isinstance(target, ast.Name) and (target.id.isupper() or target.id.startswith("_")):
                            told.append(f"  {one.lineno}-{one.end_lineno} {target.id}")
    return "\n".join(told)


def trail(problem: str, record: str) -> str:
    """The lines of the source that say the same as Jinn said to him: the shortest way to the place."""
    told = re.sub(r"[^\w\s]", " ", f"{problem} {record}".lower())
    seen, found = " ".join(told.split()), []
    for path in sorted(PACKAGE.rglob("*.py")):
        name = path.relative_to(PACKAGE).as_posix()
        if name in CLOSED or "skills" in name:
            continue
        try:
            tree = ast.parse(path.read_text("utf-8"))
        except SyntaxError:
            continue
        spans = [(n.lineno, n.end_lineno, n.name) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and 14 < len(node.value) < 400:
                words = re.sub(r"[^\w\s]", " ", node.value.lower()).split()
                runs = [" ".join(words[i : i + 4]) for i in range(len(words) - 3)]
                same = sum(run in seen for run in runs)
                if same:
                    where = min((x for x in spans if x[0] <= node.lineno <= x[1]), key=lambda x: x[1] - x[0], default=(node.lineno, node.lineno, "top of the file"))
                    found.append((same, f"{name} line {node.lineno}, in {where[2]} ({where[0]}-{where[1]}): {node.value[:140]!r}"))
    found.sort(key=lambda x: -x[0])
    return "\n".join(dict.fromkeys(line for _, line in found[:8]))


# ── The change ────────────────────────────────────────────────────────────


def _path(name: str) -> Path:
    clean = name.removeprefix("src/jinn/").removeprefix("jinn/")
    path = (PACKAGE / clean).resolve()
    if clean in CLOSED or PACKAGE not in path.parents or path.suffix not in (".py", ".js", ".css", ".md") or not path.is_file():
        raise ToolError(f"{name}: this file is not there, or it is one that is never mended by voice")
    return path


def pieces(said: str) -> list[tuple[Path, int, int]]:
    try:
        chosen = json.loads(said[said.index("{") : said.rindex("}") + 1], strict=False)["pieces"]
    except (ValueError, KeyError):
        raise ToolError("it was not clear which part of the code is meant") from None
    found, total = [], 0
    for one in chosen[:7]:
        try:
            path, first, last = _path(str(one["file"])), max(1, int(one["from"]) - 4), int(one["to"]) + 4
        except (ToolError, KeyError, ValueError, TypeError):
            continue
        last = min(last, first + 240)
        total += last - first
        if total <= 800 and last > first:
            found.append((path, first, last))
    if not found:
        raise ToolError("it was not clear which part of the code is meant")
    return found


def _meant(now: str, old: str) -> str:
    """The same lines with another indentation, when they stand there exactly once."""
    lines, wanted = now.splitlines(), [line.strip() for line in old.strip("\n").splitlines()]
    found = [i for i in range(len(lines) - len(wanted) + 1) if [line.strip() for line in lines[i : i + len(wanted)]] == wanted]
    return "\n".join(lines[found[0] : found[0] + len(wanted)]) if len(found) == 1 else ""


def _shifted(text: str, old: str, real: str) -> str:
    """The new lines, moved in or out as far as the old ones really stand."""
    room = lambda part: len(line := next((x for x in part.splitlines() if x.strip()), "")) - len(line.lstrip())  # noqa: E731
    by = room(real) - room(old)
    return "\n".join((" " * by + line if by > 0 else line[min(-by, len(line) - len(line.lstrip())) :]) if line.strip() else line for line in text.splitlines())


def _nearest(now: str, old: str) -> str:
    """What really stands there: the brain had shortened a line or written it from memory."""
    from difflib import get_close_matches

    wanted, lines = [x for x in old.splitlines() if len(x.strip()) > 12][:4], now.splitlines()
    near = [hit[0] for x in wanted if (hit := get_close_matches(x, lines, 1, 0.55))]
    return "\nWhat really stands there, copy it exactly:\n" + "\n".join(dict.fromkeys(near)) if near else ""


def parse(said: str) -> tuple[str, dict[Path, str], str]:
    """What it is, the new files, and the test. Every old text must stand exactly once in its file."""
    about, test = re.search(r"ABOUT:\s*(.+)", said), re.search(r"<<<TEST[ \t]*\n(.*?)\n<<<END", said, re.S)
    changes = re.findall(r"<<<FILE ([\w./-]+)[ \t]*\n<<<OLD[ \t]*\n(.*?)\n<<<NEW[ \t]*\n(.*?)\n?<<<END", said, re.S)
    if not changes or not test:
        raise ToolError("no blocks in the form <<<FILE, <<<OLD, <<<NEW, <<<END, or no <<<TEST")
    new: dict[Path, str] = {}
    for name, old, text in changes[:12]:
        path = _path(name)
        now = new.get(path) or path.read_text("utf-8")
        if old.strip() and now.count(old) == 0 and (real := _meant(now, old)):
            text, old = _shifted(text, old, real), real
        if not old.strip() or now.count(old) != 1:
            raise ToolError(f"{name}: this old text is there {now.count(old)} times, it must be exactly once: {old[:140]!r}{_nearest(now, old)}")
        never = _NEVER if path.suffix == ".py" else _JS_NEVER
        if bad := {m for m in never.findall(text)} - {m for m in never.findall(old)}:
            raise ToolError(f"{name}: a repair never adds {', '.join(sorted(bad))}")
        if len(never.findall(old)) > len(never.findall(text)):
            raise ToolError(f"{name}: a repair never takes away a guard")
        new[path] = now.replace(old, text)
    if _NEVER.search(test[1]) or "def test_" not in test[1]:
        raise ToolError("the test is not one that may run here")
    for path, text in new.items():
        if path.suffix == ".py":
            try:
                ast.parse(text)
            except SyntaxError as exc:
                raise ToolError(f"{path.name}: line {exc.lineno}: {exc.msg}") from None
        elif path.suffix == ".js" and shutil.which("node"):
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as copy:
                copy.write(text)
            done = subprocess.run(["node", "--check", copy.name], capture_output=True, text=True, timeout=20)
            os.unlink(copy.name)
            if done.returncode:
                raise ToolError(f"{path.name}: {' '.join(done.stderr.split())[:300]}")
    return (about[1].strip()[:240] if about else "Something of mine works differently now."), new, test[1].strip() + "\n"


# ── Trying it on a copy ───────────────────────────────────────────────────


def _box(folder: Path, *command: str) -> list[str]:
    """The tests in a closed box: the copy, the programs, no internet, none of his files. Windows has no such box, but tests there still use another home."""
    box = shutil.which("bwrap")
    if place.WINDOWS or not box:
        return list(command)
    python = Path(sys.prefix)
    real = Path(sys.executable).resolve()
    more = ["--ro-bind", str(real.parent.parent), str(real.parent.parent)] if not str(real).startswith("/usr/") else []
    lib64 = "usr/lib64" if os.path.realpath("/lib64") == "/usr/lib64" else "usr/lib"
    return [
        box, "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc", "--symlink", "usr/lib", "/lib", "--symlink", lib64, "/lib64", "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
        "--ro-bind", str(python), str(python), *more, "--bind", str(folder), str(folder), "--chdir", str(folder), "--unshare-net", "--unshare-pid", "--die-with-parent", "nice", "-n", "12", *command,
    ]  # fmt: skip


def _tests(folder: Path, *which: str) -> tuple[bool, str]:
    home = folder / "home"
    home.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "SYSTEMROOT", "TEMP", "TMP", "COMSPEC", "PATHEXT")} | {
        "HOME": str(home), "USERPROFILE": str(home), "PYTHONPATH": str(folder / "src"), "JINN_DATA": str(home / "data"), "XDG_CONFIG_HOME": str(home / "config"), "XDG_DATA_HOME": str(home / "share"), "PYTHONDONTWRITEBYTECODE": "1", "JINN_HANDS": "no", "JINN_NOTIFY": "no",
    }  # fmt: skip
    try:
        done = subprocess.run(_box(folder, sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", "-x" if len(which) == 1 else "-q", *which), cwd=folder, env=env, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return False, "the tests did not end"
    said = done.stdout + done.stderr
    return done.returncode == 0, "\n".join(line for line in said.splitlines() if re.match(r"E  |>  |\S+\.py:\d+: |FAILED|ERROR|\d+ (?:passed|failed)", line))[-1800:] or said[-600:]


def _copy(folder: Path) -> None:
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(ROOT / "src", folder / "src", ignore=ignore)
    shutil.copytree(ROOT / "tests", folder / "tests", ignore=ignore)
    for name in ("pyproject.toml", "scripts", "requirements", "docs", "README.md"):
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, folder / name, ignore=ignore)
        elif source.is_file():
            shutil.copy2(source, folder / name)


def plain_check(problem: str) -> str:
    """The sentences that he quoted go through the real door once: whatever comes out, nothing may break. On 28 Dec 2026
    a repair passed its own test, which looked only at a pattern, and then stopped at the very sentence he had named."""
    said = [s.strip() for s in re.findall(r"[“\"‘]([^”\"’]{2,90})[”\"’]", problem)][:8]
    return f"def test_his_own_words_do_not_break_it():\n    from jinn import commands\n    for said in {said!r}:\n        commands.match(said)\n"


def proved(new: dict[Path, str], test: str, judge: str = "") -> str:
    """Empty when the repair is proved, else what is wrong with it. judge: tests by someone who has not seen the repair."""
    folder = Path(tempfile.mkdtemp(prefix="jinn-repair-"))
    try:
        _copy(folder)
        own = folder / "tests" / "test_the_repair.py"
        own.write_text(test, "utf-8")
        before, _ = _tests(folder, "tests/test_the_repair.py")
        if before:
            return "your test passes with the old code already, so it does not show the problem. Write a test that fails now"
        for path, text in new.items():
            (folder / "src" / "jinn" / path.relative_to(PACKAGE)).write_text(text, "utf-8")
        after, said = _tests(folder, "tests/test_the_repair.py")
        if not after:
            return f"{OWN}:\n{said}"
        if judge:
            own.write_text(judge, "utf-8")
            after, said = _tests(folder, "tests/test_the_repair.py")
            if not after:
                return f"{JUDGED}, written by another one from his words alone, fails with your change:\n{said}\nThis is that test:\n{judge[:1500]}"
        own.unlink()
        worse = _failed(folder)
        if worse:  # did they fail before as well? Then it is not this change
            _copy_back(folder, new)
            worse -= _failed(folder)
        return f"your change breaks other tests: {', '.join(sorted(worse))[:900]}" if worse else ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)


JUDGED = "a second test"
OWN = "with your change your own test still fails"


def fails_now(test: str) -> bool:
    """Does this test show the fault in the code as it is?"""
    folder = Path(tempfile.mkdtemp(prefix="jinn-repair-"))
    try:
        _copy(folder)
        (folder / "tests" / "test_the_repair.py").write_text(test, "utf-8")
        good, said = _tests(folder, "tests/test_the_repair.py")
        return not good and "SyntaxError" not in said and "ImportError" not in said and "ModuleNotFound" not in said
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _copy_back(folder: Path, new: dict[Path, str]) -> None:
    for path in new:
        shutil.copy2(path, folder / "src" / "jinn" / path.relative_to(PACKAGE))


def _failed(folder: Path) -> set[str]:
    good, said = _tests(folder, "tests", "--ignore=tests/test_the_repair.py")
    names = set(re.findall(r"(?:FAILED|ERROR) (\S+)", said))
    return names if names or good else {"the tests did not run"}


# ── Putting it in, and taking it back ─────────────────────────────────────


def put_in(ready: dict[str, Any]) -> Path:
    keep = KEPT / time.strftime("%Y%m%d-%H%M%S")
    keep.mkdir(parents=True, exist_ok=True, mode=0o700)
    names = []
    for path, text in ready["new"].items():
        name = path.relative_to(PACKAGE).as_posix()
        if path.read_text("utf-8") != ready["was"][path]:
            raise ToolError("My code changed since I wrote this repair. Tell me the problem again")
        (keep / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, keep / name)
        names.append(name)
    own = ROOT / "tests" / MINE
    if own.is_file():
        shutil.copy2(own, keep / MINE)
    (keep / "repair.json").write_text(json.dumps({"problem": ready["problem"], "about": ready["about"], "files": names, "time": int(time.time())}, ensure_ascii=False), "utf-8")
    for path, text in ready["new"].items():
        half = path.with_name(f".{path.name}.new")
        half.write_text(text, "utf-8")
        half.replace(path)
    if own.parent.is_dir():
        n = len(list(KEPT.glob("2*")))
        test = re.sub(r"def (test_\w+)", rf"def \1_{n}", ready["test"])
        own.write_text((own.read_text("utf-8") + "\n\n" if own.is_file() else '"""What Jinn mended by itself, one test for each."""\n\n') + f"# {ready['problem'][:160]}\n{test}", "utf-8")
    return keep


def take_back(only_newer_than: float = 0) -> str:
    """The newest repair is undone. Also called by start.py, when Jinn does not start any more."""
    kept = sorted((p for p in KEPT.glob("2*") if (p / "repair.json").is_file()), reverse=True)
    if not kept:
        return ""
    told = json.loads((kept[0] / "repair.json").read_text("utf-8"))
    if told.get("time", 0) < only_newer_than:
        return ""
    for name in told["files"]:
        shutil.copy2(kept[0] / name, PACKAGE / name)
    own = ROOT / "tests" / MINE
    if (kept[0] / MINE).is_file():
        shutil.copy2(kept[0] / MINE, own)
    else:
        own.unlink(missing_ok=True)
    (kept[0] / "repair.json").rename(kept[0] / "taken-back.json")
    return str(told["about"])


# ── The whole way ─────────────────────────────────────────────────────────

_WHO = """You repair Jinn, the voice assistant on Saif's computer. Jinn is written in Python (aiohttp) with a page in plain JavaScript. commands.py turns short sentences into tool calls without a model: match(text) returns Quick(tool, values, done) or None. rooms.py knows the names of its own rooms. Tools are registered in TOOLS (tools.py). A test of a spoken sentence looks like this: `found = commands.match("open the bench"); assert found and found.tool == "visit" and found.values["place"] == "bench"`. Quick is an object, not a tuple. Some rules hold only beside the small bar: `monkeypatch.setitem(jinn.self.INSIDE, "small", True)`."""


async def _think(prompt: str, words: int, think: bool = True, free: float = 0.2) -> str:
    """The large online brain with time to think. A long answer is read as it comes, so that a slow one is not cut off."""
    import aiohttp

    from . import brain, gemini

    key = brain.nvidia_key()
    ways = [(brain.ONLINE_MODEL, think), (brain.ONLINE_MODEL, False), (brain.ONLINE_RESERVE, think)] if key else []
    if gemini.key():  # his second free brain, when the first has no room. Only Jinn's own code and his sentence go there
        ways.append(("gemini", think))
    if not ways:
        raise ToolError("For this the online brain is needed, and its key is not set")
    trouble = ""
    for model, deep in ways:
        payload = {"model": model, "temperature": free, "max_tokens": words, "stream": True, "chat_template_kwargs": {"enable_thinking": deep}, "messages": [{"role": "user", "content": prompt}]}
        said = ""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=200 if deep else 100, sock_connect=10, sock_read=60)) as http:
                async with await (gemini.ask(http, payload) if model == "gemini" else http.post(f"{brain.NVIDIA}/chat/completions", json=payload, headers={"Authorization": f"Bearer {key}"})) as reply:
                    if reply.status != 200:
                        trouble = f"error {reply.status}"
                        await asyncio.sleep(0 if brain.gone(model, reply.status) else 4)
                        continue
                    async for line in reply.content:
                        if line.startswith(b"data: {"):
                            one = json.loads(line[6:])
                            said += (one.get("choices") or [{}])[0].get("delta", {}).get("content") or ""
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
            trouble = type(exc).__name__
        if said.strip():
            return said
    raise ToolError(f"The online brain did not answer ({trouble or 'nothing came'})")


async def _judge(problem: str, shown: str, trouble: str = "") -> str:
    """One more test, by a brain that sees his words and the old code, but no repair. Empty when none could be had."""
    ask = (
        f"{_WHO}\n\n{shown}\n\nSaif says that this is wrong:\n{problem}\n\nYou do not repair it. Write one pytest test that shows whether it is repaired, for somebody else's repair that you will not see. "
        "Call only what the program itself calls when he speaks, for a spoken sentence `commands.match(\"his sentence\")`, never a private name or a pattern. Use his exact sentences. Assert only the tool and the values that matter, not the words of the answer. "
        "It runs without internet, screen, microphone and models. Import from jinn inside the test. Answer only with the Python code, without code fences."
    )
    for _ in range(2):
        try:
            code = re.sub(r"^```\w*\n|\n?```$", "", (await _think(ask + (f"\n\nThe last one was no good: {trouble}" if trouble else ""), 3000, think=False)).strip())
            ast.parse(code)
        except (SyntaxError, ToolError) as exc:
            trouble = str(exc)
            continue
        if "def test_" in code and not _NEVER.search(code) and await asyncio.to_thread(fails_now, code):
            return code
        trouble = "it passes with the old code, or it does not run at all"
    return ""


async def mend(problem: str, learning: Any, say: Any = lambda _: None) -> dict[str, Any]:
    """Finds, writes and proves a repair. Nothing of Jinn itself is changed here."""
    record, wrong, said = happened(learning), "", ""
    if near := trail(problem, record):
        record += f"\n\nPlaces in the code that say what he heard (the cause is most often there or in what leads there):\n{near}"
    from . import book

    recipe = book.page(problem, 1, 2600)  # how this kind of part is made, and what went wrong with it before
    if recipe:
        record += f"\n\nFrom your own builder's book:\n{recipe}"
    say("looking for the place")
    for again in range(3):
        first = await _think(
            f"{_WHO}\n\nIts functions, with their lines:\n{index()}\n\nSaif says that this is wrong:\n{problem}\n\nWhat happened in the last minutes:\n{record}\n\n"
            'Which pieces of code must be read to find the cause and repair it? Think of the way from what he said to what was done. Answer only with JSON: {"pieces": [{"file": "commands.py", "from": 100, "to": 160}]}. At most 6 pieces, together at most 700 lines.', 6000, think=again == 2)  # fmt: skip
        try:
            parts = pieces(first)
            break
        except ToolError:
            if again == 2:
                raise
    shown = "\n\n".join(f"=== {path.relative_to(PACKAGE).as_posix()} lines {a}-{b} ===\n" + "\n".join(path.read_text("utf-8").splitlines()[a - 1 : b]) for path, a, b in parts)
    ask = (
        f"{_WHO}\n\n{shown}\n\nSaif says that this is wrong:\n{problem}\n\nWhat happened in the last minutes:\n{record}\n\n"
        "First think what really happens with his exact words, step by step, in the code above. Repair the cause where it is, as small as possible, in the same style of code, and write one test with pytest that shows it: it must fail with the code above and pass with your change. The test runs without internet, screen, microphone and models, so test the function that is really called (for a spoken sentence commands.match with his exact sentence, never only a pattern), and import from jinn inside the test. "
        "Think also of other ways in which he could say or meet the same thing, in Bangla and English.\nAnswer in exactly this form, without code fences:\n\nABOUT: one short sentence for Saif on what works now\n<<<FILE commands.py\n<<<OLD\ntext copied exactly from above, unique in the file\n<<<NEW\nwhat stands there instead\n<<<END\n<<<TEST\ndef test_short_name():\n    from jinn import commands\n    ...\n<<<END"
    )
    say("letting another one write a test from your words")
    judge = plain_check(problem)
    if checked := await _judge(problem, shown):
        judge = f"{judge}\n\n{checked}"
    objections = 0
    for turn in range(6):  # quick tries first, a few seconds each; a long think only when they do not do it
        say(f"writing the change, attempt {turn + 1}")
        said = await _think(ask + (f"\n\nYour last answer was:\n{said[-6000:]}\n\nIt could not be used: {wrong}\nA line that begins with > is the line of code where it stopped: repair that place too, one answer may hold several <<<FILE blocks. Give the whole answer again, corrected." if wrong else ""), 14000, think=turn >= 4, free=0.2 + 0.12 * turn)
        try:
            about, new, test = parse(said)
        except ToolError as exc:
            wrong = str(exc)
            say(f"that could not be used: {wrong[:300]}")
            continue
        say("trying it with all my tests")
        if wrong := await asyncio.to_thread(proved, new, test, judge):
            say(f"that was not it: {wrong[:300]}")
            if checked and OWN in wrong and not await asyncio.to_thread(proved, new, checked, plain_check(problem)):
                test, wrong = checked, ""  # its own test was badly written, but the one from his words failed before and passes now
                return {"problem": problem, "about": about, "new": new, "test": test, "was": {path: path.read_text("utf-8") for path in new}, "attempts": turn + 1}
            if wrong.startswith(JUDGED) and checked and (objections := objections + 1) == 3:  # the judge can be the one who is wrong
                checked = await _judge(problem, shown, wrong)
                judge = plain_check(problem) + (f"\n\n{checked}" if checked else "")
            continue
        return {"problem": problem, "about": about, "new": new, "test": test, "was": {path: path.read_text("utf-8") for path in new}, "attempts": turn + 1}
    raise ToolError(f"I tried six times and could not prove a repair, so nothing was changed. The last trouble: {wrong[:220]}")


def _news(bangla: str, english: str) -> None:
    from . import play

    play.NEWS.append({"bn": bangla, "en": english})


async def _go(problem: str, learning: Any) -> None:
    KEPT.mkdir(parents=True, exist_ok=True, mode=0o700)
    steps = KEPT / "last.log"  # every step of the last repair, for whoever wants to know why it did not work
    steps.write_text(f"{time.strftime('%F %T')} {problem}\n", "utf-8")

    def say(now: str) -> None:
        STATE.update(doing=now)
        with steps.open("a", encoding="utf-8") as out:
            out.write(f"{time.strftime('%T')} {now}\n")

    try:
        STATE["ready"] = await mend(problem, learning, say)
        _news("সমস্যাটা পেয়েছি, ঠিক করেছি, আর আমার সব পরীক্ষায় পাস করেছে। বসাতে বলুন, মেরামতটা বসাও।", f"I found it, and my repair passed all my tests: {STATE['ready']['about']} Say “install the repair” to put it in.")
    except (ToolError, OSError, ValueError, KeyError) as exc:
        KEPT.mkdir(parents=True, exist_ok=True)
        with (KEPT / "for-claude.jsonl").open("a", encoding="utf-8") as list_:
            list_.write(json.dumps({"time": int(time.time()), "problem": problem, "trouble": str(exc)[:600]}, ensure_ascii=False) + "\n")
        _news("এটা আমি নিজে ঠিক করতে পারিনি, কিছুই বদলাইনি। সমস্যাটা Claude-এর জন্য লিখে রাখলাম।", "I could not mend this by myself, and I changed nothing. I wrote it down for Claude.")
    finally:
        STATE.update(doing="", task=None)


def begin(problem: str) -> None:
    STATE.update(ready=None, doing="thinking", task=asyncio.create_task(_go(problem, STATE["learning"])))


async def fix_myself(files: Files, problem: str) -> Result:
    problem = re.sub(r"\s+", " ", problem).strip()[:900]
    if len(problem) < 8:
        raise ToolError("Say what went wrong, and what should have happened")
    if STATE["task"]:
        raise ToolError(f"I am still at the last one: {STATE['doing'] or 'thinking'}")
    from . import shown

    if shown.LAST["words"] and time.monotonic() - shown.LAST["at"] < 600:
        problem += f"\n(He showed a picture a moment ago. In it stands: {shown.LAST['words'][:600]})"
    begin(problem)
    said = "You began to look for the cause in your own code. It takes one to six minutes; meanwhile he can go on. Nothing is changed before he agrees. Say so in one sentence."
    return Result(said, said, "Looking for my mistake", [problem[:120]])


def _install_question(files: Files) -> tuple[str, str] | None:
    ready = STATE["ready"]
    if not ready:
        return None
    changed = ", ".join(path.relative_to(PACKAGE).as_posix() for path in ready["new"])
    return "Put this repair in?", f"{ready['about']}\n\nThe problem: {ready['problem'][:200]}\nFiles: {changed}\nIts own test failed before and passes now, and all other tests pass. The old code is kept."


async def install_repair(files: Files) -> Result:
    ready = STATE["ready"]
    if not ready:
        raise ToolError(f"No repair is ready{': I am still at it, ' + STATE['doing'] if STATE['doing'] else ''}")
    await asyncio.to_thread(put_in, ready)
    STATE["ready"] = None
    asyncio.get_running_loop().call_later(6, os._exit, 0)  # start.py starts it again with the new code
    said = "The repair is in. You start again in a few seconds, and then it works. He can say “take the repair back”."
    return Result(said, said, "Repaired", [ready["about"]], show={"reload": 14})


async def undo_repair(files: Files) -> Result:
    about = await asyncio.to_thread(take_back)
    if not about:
        raise ToolError("There is no repair of mine to take back")
    asyncio.get_running_loop().call_later(6, os._exit, 0)
    return Result(f"Taken back: {about} You start again in a few seconds.", title="The old code is back", items=[about], show={"reload": 14})


TOOLS["fix_myself"] = Tool("fix_myself", "He says that something of Jinn itself does not work or works wrongly, and wants it repaired: you look into your own code and mend it. Also when he wants you to be able to do something small and new yourself (say NEW: before it). Not for his files, his programs or the look", {"problem": "what he did or said, what happened, and what should have happened, in his words, with every detail"}, fix_myself, "Looking for my mistake")
TOOLS["install_repair"] = Tool("install_repair", "Put in the repair of yourself that is ready, when he says so", {}, install_repair, "Mending myself", _install_question)
TOOLS["undo_repair"] = Tool("undo_repair", "Take back the last repair that you made on yourself", {}, undo_repair, "Taking the repair back")
