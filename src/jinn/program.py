"""Programs from the small brain on this laptop: write, try, read the mistake, correct.

Asked for a tool call with a whole program inside it, a small model loses its way in the
quotes. So it writes plain code, and this file saves it, runs it in the closed box and gives
the mistake back, up to three times. What worked is kept as an example for the next time.
"""

from __future__ import annotations

import asyncio
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import aiohttp

from .system import hardware, machine, place

_KINDS = (  # words he uses, ending
    (r"\bhtml\b|web ?page|web ?site|\bgame\b|calculator|dashboard|\bto-?do\b|\btimer\b|\bquiz\b|\bui\b|ওয়েব|গেম|ক্যালকুলেটর|কুইজ|টাইমার", ".html"),
    (r"\b(?:javascript|node(?:\.?js)?)\b|জাভাস্ক্রিপ্ট|জাভা স্ক্রিপ্ট", ".js"), (r"\b(?:bash|shell)\b|শেল স্ক্রিপ্ট|ব্যাশ", ".sh"), (r"\btypescript\b", ".ts"), (r"\bjava\b", ".java"),
    (r"\bc\+\+|\bcpp\b", ".cpp"), (r"\brust\b", ".rs"), (r"\b(?:golang|go program)\b", ".go"), (r"\bsql\b", ".sql"), (r"\bphp\b", ".php"), (r"\bdocker ?file\b", ".dockerfile"),
    (r"\bdocker[- ]compose\b|\bgithub actions?\b|\byaml\b|\bkubernetes\b", ".yml"), (r"\bcss\b", ".css"), (r"\bpython\b|পাইথন|\bprogram\b|\bscript\b|প্রোগ্রাম|স্ক্রিপ্ট", ".py"),
)  # fmt: skip
_MAKES = r"write|make|create|build|code|develop|generate|bana\w*|লেখো|লিখ|বানা|তৈরি|ডেভেলপ"
_THING = r"program|script|\bapp\b|\bgame\b|calculator|dashboard|to-?do|timer|quiz|html|\bfile\b|\.(?:py|js|sh|html|css|sql|cpp|java|go|rs|php|ts|yml)\b|docker|github actions?|প্রোগ্রাম|স্ক্রিপ্ট|গেম|ক্যালকুলেটর|অ্যাপ|কুইজ|টাইমার"
_WANTS = re.compile(unicodedata.normalize("NFC", rf"(?i)(?:\b(?:{_MAKES.split('|লেখো')[0]})\b|লেখো|লিখ|বানা|তৈরি|ডেভেলপ)"))
_IS = re.compile(unicodedata.normalize("NFC", rf"(?i){_THING}"))
_LANGUAGE = re.compile(unicodedata.normalize("NFC", "|".join(pattern for pattern, _ in _KINDS)), re.I)


def wanted(text: str) -> bool:
    """He asks for something that has to be written as code and kept as a file."""
    return bool(_WANTS.search(text) and _IS.search(text) and _LANGUAGE.search(text))


def _ending(text: str) -> str:
    if named := re.search(r"\w\.(py|js|mjs|sh|html|css|sql|cpp|java|go|rs|php|ts|yml|yaml)\b", text):
        return "." + named[1]
    return next((end for pattern, end in _KINDS if re.search(unicodedata.normalize("NFC", pattern), text, re.I)), ".py")


_RULES = {
    ".html": """One complete HTML file. The looks are finished already: in <head> put the line <!--jinn-app--> and write no <style> at all, only classes and at most a short style attribute.
<html lang="en" data-mode="dark" style="--hue:200"> (choose the hue for the subject), then <body><main class="app"> … </main><script> … </script></body>. main can be .app (narrow), .app.medium or .app.wide.
Classes: header with h1 and small · .screen (large display, .big for a clock) · .keys (grid of buttons, style="--cols:4"; .wide for a double key) · button, button.main (the important one), button.mark (operators), button.quiet · .row, .row.spread, .grow · label with input, select or textarea inside · .list with li, .grow and .done · canvas or .board for games (set width and height in HTML) · .cells (square buttons, style="--cols:3") · .grid of .card with .number · .meter with an inner div of a width in % · .status, .good, .bad. For drawing on a canvas take colours with getComputedStyle(document.documentElement).getPropertyValue("--accent").
Fill rows of .keys completely. Every control must really work, also with the keyboard; games need a start button, a score and a way to play again. Handle wrong input. No other libraries.""",
    ".py": "Python 3, standard library only. Type hints, small functions, a main() under if __name__ == \"__main__\". Files and options come from the command line (argparse). When it is started without arguments it must show that it works with a small built-in example and end by itself; never wait for input() without a default.",
    ".js": "Modern JavaScript for Node, no packages. Small functions, const, ===. When started it shows with a few printed examples that it works, and ends by itself.",
    ".sh": "Bash with set -euo pipefail and quoted variables. When started without arguments it shows a harmless example. Never delete anything.",
}
_GAME = """The page, the board, the score, the start and play-again button, the keyboard and the looks are finished. You write only JavaScript: three comment lines, the variables, and one call Game({...}) with the rules. No HTML, no canvas, no document, no addEventListener, no setInterval, no own score text or start button.
Game takes: cols, rows (10 to 24), speed (ticks each second), and the functions
start(g): set everything back. key(g, name): one key was pressed; name is "Up", "Down", "Left", "Right", "Space" or a letter. tick(g): one step of the game. draw(g): draw everything again; the board is already empty. click(g, x, y): a click on a cell (optional).
g has g.cols, g.rows, g.score (a number, add to it), g.speed, g.random(n) from 0 to n-1, g.inside(x, y), g.over("why it ended") as a function, g.cell(x, y, colour), g.dot(x, y, colour), g.box(x, y, wide, high, colour). Colours: "accent", "second", "good", "bad", "gold", "ink", "soft".
An example, a basket that catches fruit:
```
// title: Catch the fruit
// hint: Do not let one fall
// hue: 200
let basket, fruit;
const drop = (g) => { fruit = { x: g.random(g.cols), y: 0 }; };
Game({
  cols: 14, rows: 16, speed: 7,
  start(g) { basket = 6; drop(g); },
  key(g, name) {
    if (name === "Left" && basket > 0) basket--;
    if (name === "Right" && basket < g.cols - 3) basket++;
  },
  tick(g) {
    fruit.y++;
    if (fruit.y === g.rows - 1) {
      if (fruit.x < basket || fruit.x > basket + 2) return g.over("It fell");
      g.score++;
      drop(g);
    }
  },
  draw(g) {
    g.box(basket, g.rows - 1, 3, 1, "accent");
    g.dot(fruit.x, fruit.y, "gold");
  },
});
```
Write the game he asks for in exactly this form, with its own rules, title, hint and hue. Fair and playable: something moves by itself from the first tick, in a direction kept in a variable that key() changes; no turning straight back; nothing new on an occupied cell."""
_PLAYS = re.compile(unicodedata.normalize("NFC", r"(?i)\bgames?\b|গেম"))
_NO_BOARD = re.compile(r"(?i)quiz|word|hangman|memory|card|tic|chess|ludo|rock|guess|math|3d|কুইজ|দাবা|লুডু")


def _game_page(rules: str) -> str:
    """The finished page around the rules of a game."""
    import html

    about = {k.lower(): v.strip() for k, v in re.findall(r"(?mi)^\s*//\s*(title|hint|hue):\s*(.+)$", rules)}
    title, hint = html.escape(about.get("title", "Game")[:60]), html.escape(about.get("hint", "")[:90])
    hue = (re.search(r"\d+", about.get("hue", "")) or ["200"])[0]
    rules = rules.replace("</script", "<\\/script")
    return f'''<!doctype html>
<html lang="en" data-mode="dark" style="--hue:{hue}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><!--jinn-game--></head>
<body><main class="app"><header><h1>{title}</h1><small>{hint}</small></header></main>
<script>
{rules}</script>
</body></html>
'''


def _mistake_in_game(rules: str) -> str:
    if not re.search(r"\bGame\(\{", rules):
        return "There is no call Game({ ... }). Write the rules exactly in that form."
    if own := re.search(r"document\.|addEventListener|setInterval|requestAnimationFrame|getContext", rules):
        return f"“{own[0]}” is not allowed: the page does that already. Use only the functions of g."
    if missing := [name for name in ("start", "tick", "draw") if not re.search(rf"\b{name}\b\s*[(:,]", rules)]:
        return f"The rules have no {', '.join(missing)}(g)."
    return ""


def _rules(ending: str, request: str) -> str:
    if ending == ".html" and _PLAYS.search(request) and not _NO_BOARD.search(request):
        return _GAME
    return _RULES.get(ending, f"The file ends in {ending}. Follow the usual good style of it.")


_ASK = """You are an experienced programmer. Write the whole program he asks for.
{rules}
Think of the edge cases, then write simple, complete, working code: no placeholders, no "add more here".{examples}
Answer with one code block only, starting with ``` and ending with ```, and nothing else."""


async def _write(messages: list[dict[str, str]]) -> str:
    from jinn import brain
    from jinn.memory import ONLY_HERE
    from jinn.tools import ToolError

    from jinn import scribe

    pen = scribe.pen()
    if not ONLY_HERE.get() and (key := brain.nvidia_key()):
        for _ in range(2):  # once more with the other one, when the large one is not there
            payload = {"model": brain.large(), "messages": messages, "temperature": 0.2, "max_tokens": 9000, "chat_template_kwargs": {"enable_thinking": False}, "stream": True}
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=150, sock_connect=6)) as http:
                    async with http.post(f"{brain.NVIDIA}/chat/completions", json=payload, headers={"Authorization": f"Bearer {key}"}) as resp:
                        said = ""
                        if resp.status == 200 and "event-stream" not in resp.headers.get("Content-Type", "event-stream"):
                            said = (await resp.json())["choices"][0]["message"]["content"] or ""
                        elif resp.status == 200:
                            async for line in resp.content:  # letter by letter, so that he can watch it
                                if line.startswith(b"data: {") and (choices := json.loads(line[6:]).get("choices")):
                                    piece = choices[0].get("delta", {}).get("content") or ""
                                    said += piece
                                    await pen.piece(piece)
                        if said:
                            return said
                        if not brain.gone(payload["model"], resp.status):
                            break
            except (aiohttp.ClientError, TimeoutError, KeyError, ValueError, TypeError):
                break  # the brain on this laptop does it then
    model = await brain.fitting(brain.MODEL)
    payload = {"model": model, "messages": messages, "stream": True, "think": False, "keep_alive": hardware.keep(), "options": brain.how(brain.MODEL) | {"num_predict": 3600, "num_ctx": 8192, "temperature": 0.2}}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=600, sock_connect=5)) as http:
            async with http.post(f"{brain.OLLAMA}/api/chat", json=payload) as resp:
                said = ""
                async for line in resp.content:
                    if line.strip():
                        piece = json.loads(line).get("message", {}).get("content") or ""
                        said += piece
                        await pen.piece(piece)
                if not said:
                    raise ValueError
                return said
    except (aiohttp.ClientError, TimeoutError, KeyError, ValueError):
        raise ToolError("The brain on this laptop could not finish the program. Try again, or ask for a smaller one") from None


def _code(answer: str) -> str:
    blocks = re.findall(r"```[\w+-]*[ \t]*\n(.*?)(?:```|\Z)", answer, re.S)
    return max(blocks, key=len, default=answer).strip() + "\n"


def _mistake_in_page(page: str) -> str:
    """Its scripts are read by Node, and every id they use has to exist."""
    import shutil
    import subprocess
    import tempfile

    scripts = [s for kind, s in re.findall(r"(?is)<script\b([^>]*)>(.*?)</script>", page) if s.strip() and "json" not in kind and "data-kit" not in kind]
    if "</html>" not in page.lower():
        return "The file stops in the middle. Write it shorter, and complete."
    if shutil.which("node"):
        for script in scripts:
            with tempfile.TemporaryDirectory(prefix="jinn-") as folder:
                written = Path(folder) / ("page.mjs" if "import " in script else "page.js")
                written.write_text(script, "utf-8")
                done = subprocess.run(["node", "--check", str(written)], capture_output=True, text=True, encoding="utf-8", timeout=15, **machine.NO_WINDOW)
            if done.returncode:
                return re.sub(r"/\S*/", "", done.stderr.strip())[:400]
    used = {name for script in scripts for name in re.findall(r"getElementById\(\s*['\"]([\w-]+)['\"]", script)}
    missing = [name for name in used if not re.search(rf"id=[\"']{re.escape(name)}[\"']", page) and f".id = '{name}'" not in page and f'.id = "{name}"' not in page]
    calls = set(re.findall(r"on\w+=[\"']\s*(\w+)\(", page)) - {"if", "return"}
    unknown = [name for name in calls if not re.search(rf"function\s+{name}\b|\b{name}\s*=", "\n".join(scripts))]
    if missing or unknown:
        return "; ".join([f"the script uses the id “{x}”, which is not in the page" for x in missing] + [f"the function {x}() does not exist" for x in unknown])
    return ""


def window_python() -> str:
    """The Python that has Qt. On Linux that is the system's own, on Windows everything is in one."""
    return "/usr/bin/python3" if not place.WINDOWS and Path("/usr/bin/python3").exists() else str(place.python_of("window"))


async def _open_quietly(path: Path) -> str:
    """The page is opened unseen and without internet, its buttons are pressed; its first mistake comes back."""
    import asyncio
    import os

    process = await asyncio.create_subprocess_exec(
        window_python(), str(Path(__file__).with_name("try_page.py")), str(path), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env=os.environ | {"QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": ""}, **machine.NO_WINDOW,
    )
    try:
        out, _ = await asyncio.wait_for(process.communicate(), 20)
    except asyncio.TimeoutError:
        process.kill()
        return ""
    said = out.decode("utf-8", "replace").strip()
    return f"When the page is opened and its buttons are pressed: {said.splitlines()[0]}" if process.returncode == 1 and said else ""


def _name(request: str, ending: str) -> str:
    for word, latin in {"স্নেক": "snake", "সাপ": "snake", "লুডু": "ludo", "দাবা": "chess", "গেম": "game", "ক্যালকুলেটর": "calculator", "কুইজ": "quiz", "টাইমার": "timer", "ঘড়ি": "clock", "হিসাব": "accounts", "ড্যাশবোর্ড": "dashboard", "টিক ট্যাক": "tic-tac"}.items():
        request = request.replace(unicodedata.normalize("NFC", word), f" {latin} ")
    words = [w for w in re.findall(r"[A-Za-z]{3,}", request.lower()) if w not in "the and for with that make write create build program script python javascript html file page web one app please called code which run test want need small simple bash shell save documents from into using use can you jinn".split()]
    return "-".join(words[:3]) or {".html": "page"}.get(ending, "program")


_WRITTEN = {".py", ".js", ".sh", ".html", ".htm", ".css", ".sql", ".cpp", ".c", ".h", ".java", ".go", ".rs", ".php", ".ts", ".yml", ".yaml", ".rb", ".kt", ".cs", ".bat", ".ps1", ".toml", ".ini"}


def _place(files: Any, request: str) -> tuple[Path, str]:
    from jinn.brain import _NAMED_FILE

    ending = _ending(request)
    # “A program that adds up Documents/bills.csv”: that is what it reads, not where it is written (30 Dec 2026).
    if (named := _NAMED_FILE.search(request)) and Path(named[0]).suffix.lower() in _WRITTEN:
        path = files.path(named[0], must_exist=False)
        return path, path.suffix or ending
    if bare := re.search(r"\b[\w-]+\.(?:py|js|sh|html|css|sql|cpp|java|go|rs|php|ts|yml)\b", request):
        return files.path(f"Documents/Jinn/{bare[0]}", must_exist=False), ending
    name = _name(request, ending)
    for n in range(1, 100):
        path = files.path(f"Documents/Jinn/{name}{'' if n == 1 else f'-{n}'}/{'index' if ending == '.html' else name.replace('-', '_')}{'' if ending == '.dockerfile' else ending}", must_exist=False)
        if ending == ".dockerfile":
            path = path.with_name("Dockerfile")
        if not path.exists():
            break
    return path, ending


def _question(files: Any, request: str) -> tuple[str, str] | None:
    from jinn.tools import in_own_folder

    if in_own_folder(files, _place(files, request)[0]):
        return None
    return "Write and try this program?", f"{files.show(_place(files, request)[0])}\n\n{request[:400]}\n\nIt is tried in a closed box without internet."


async def write_program(files: Any, request: str) -> Any:
    from jinn.knowledge import Net
    from jinn.tools import ToolError

    path, ending = _place(files, request)
    if path.exists() and path not in files.mine:
        raise ToolError("A file with that name already exists. Say another name")
    worked = Net("worked")
    near = [n for n in await worked.near(request, 1, 0.8) if n.get("ending") == ending]
    examples = f"\n\nA program of yours that worked for something similar:\n```\n{near[0]['code'][:1500]}\n```" if near else ""
    if ending == ".py":  # what it has built and proven itself is better than what it writes in a hurry
        from jinn import scratch

        examples += await asyncio.to_thread(scratch.help_for, request)
    messages = [{"role": "system", "content": _ASK.format(rules=_rules(ending, request), examples=examples)}, {"role": "user", "content": request}]
    return await _until_it_works(files, path, ending, messages, request)


async def change_program(files: Any, change: str) -> Any:
    from jinn import tools

    path = files.program
    if not path or not path.exists():
        raise tools.ToolError("There is no program of this conversation to change")
    ending = path.suffix or ".dockerfile"
    old = tools.without_kit(path.read_text("utf-8"))
    if "jinn-game" in old:
        old = old.split("<script>", 1)[1].split("</script>", 1)[0].strip() + "\n"
    if len(old) > 14000:
        raise tools.ToolError("That program is too long for the brain on this laptop. The online brain can change it")
    messages = [{"role": "system", "content": _ASK.format(rules=_GAME if re.search(r"\bGame\(\{", old) else _rules(ending, ""), examples="")}, {"role": "user", "content": f"This is the program:\n```\n{old}```\nChange it: {change}\nKeep everything else. Write the whole program again."}]
    return await _until_it_works(files, path, ending, messages, "")


async def _until_it_works(files: Any, path: Path, ending: str, messages: list[dict[str, str]], request: str) -> Any:
    from jinn import scribe

    pen = scribe.begin(path.name, {".py": "python", ".js": "js", ".html": "html", ".sh": "sh"}.get(ending, ending.strip(".")))
    try:
        return await _tried(files, path, ending, messages, request, pen)
    except Exception as exc:
        await pen.failed(str(exc) or type(exc).__name__)
        raise


async def _tried(files: Any, path: Path, ending: str, messages: list[dict[str, str]], request: str, pen: Any) -> Any:
    from jinn import desk, keep, tools
    from jinn.knowledge import Net
    from jinn.tools import Result

    files.program = path
    tries, out, problem = 0, "", "?"
    while problem and tries < 3:
        tries += 1
        await pen.again()
        answer = await _write(messages)
        code = _code(answer)
        await pen.whole(code)
        await pen.stage("checking", "Checking it")
        game = messages[0]["content"].count("one call Game({...})") > 0
        wrong = _mistake_in_game(code) if game else ""
        page = _game_page(code) if game else code
        keep.save(path, tools.with_kit(page) if ending == ".html" else code, over=True, room=desk.UNDO)
        files.mine.add(path)
        problem, out = tools.check_code(path) if ending != ".html" else wrong or _mistake_in_page(page), ""
        if not problem and ending == ".html":
            problem = await _open_quietly(path)
        if not problem and ending in desk._RUNNERS:
            await pen.stage("running", "Trying it in a closed box")
            exit_code, out = await desk.boxed([*desk._RUNNERS[ending], path.name], path.parent, "")
            out = out.strip()[-1500:]
            problem = out[-900:] or f"exit code {exit_code}" if exit_code else ""
        if problem:
            await pen.wrong("It was tried", problem)
            messages = [*messages[:2], {"role": "assistant", "content": f"```\n{code[:7000]}```"}, {"role": "user", "content": f"It does not work yet:\n{problem}\nFind the cause and write the whole corrected program again, in one code block."}]
    if not problem and request and ending != ".html":
        await Net("worked").add(request[:400], ending=ending, code=code[:3000])
    await (pen.failed(problem) if problem else pen.done(out, path.name))
    shown = files.show(path)
    opened = ""
    if ending == ".html":
        files.page = path
        opened = (await desk.open_file(files, str(path))).text
    state = f"It still has this mistake after {tries} tries: {problem[:300]}" if problem else (f"It was tried and it works{f' (after {tries} tries)' if tries > 1 else ''}. It printed:\n{out[:700]}" if out else "Its code was checked. " + opened)
    return Result(f"Wrote {shown}. {state}", f"Wrote [{files.handle(path)}]. {state.replace(shown, 'the file')}", "Written, but not right yet" if problem else "Written and tried", [shown, *out.splitlines()[:12], *([f"Mistake: {problem[:200]}"] if problem else [])])


def say(result: Any, bengali: bool) -> str:
    """What he hears. The small brain would need ten seconds more and might add things."""
    shown, *rest = result.items
    name = shown.split("/", 1)[-1]
    if "not right" in result.title:
        return f"প্রোগ্রামটা {name}-এ লিখেছি, কিন্তু তিনবার চেষ্টার পরও একটা ভুল আছে। ভুলটা স্ক্রিনে দেখানো আছে। অনলাইন ব্রেইন দিয়ে ঠিক করতে বলতে পারেন।" if bengali else f"I wrote it to {name}, but after three tries it still has a mistake; you see it on the screen. The online brain may solve it."
    if rest:
        return f"প্রোগ্রামটা লিখেছি, চালিয়েও দেখেছি, কাজ করছে। আছে {name}-এ। ফলাফল:\n```\n" + "\n".join(rest) + "\n```" if bengali else f"It is written, and I ran it: it works. It is in {name}. It printed:\n```\n" + "\n".join(rest) + "\n```"
    return f"হয়ে গেছে, {name}-এ আছে। কোডটা পরীক্ষা করেছি; নিজে একবার ব্যবহার করে দেখুন সব ঠিক আছে কিনা।" if bengali else f"Done: it is in {name}. I checked the code; please try it once yourself and tell me what to change."


def _add_tool() -> None:
    from jinn.tools import TOOLS, Tool

    TOOLS["write_program"] = Tool("write_program", "Write a whole program, script, game or web app as a file, try it and correct it", {"request": "everything he said about it"}, write_program, "Writing the program", _question)
    TOOLS["change_program"] = Tool("change_program", "Change the program made in this conversation, and try it", {"change": "what he wants changed"}, change_program, "Changing the program")


_add_tool()
