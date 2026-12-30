"""Reading pages in the background, with two small browsers instead of one, and learning which page wants which.

30 Dec 2026, Saif: “Blood-browser name github repo khujo … amader jinn er moddhe kmne dewa jai, improve way te”.

Blood Browser (MIT, github.com/context-dot-dev/blood-browser, by Context.dev) is a whole browser in one file, written from nothing in
Blood, without Chromium. It runs the JavaScript of a page and gives back clean Markdown, links or tables. Measured on version
0.1.13: a page of github.com in 0.45 seconds, a small page whose text comes later by JavaScript in 0.03. Obscura, which Jinn has
used for this until now, stays.

What is made better here than starting it simply:
- **It is not trusted with anything.** Its makers write that nobody has examined its security yet. On Linux it lives in the closed
  box: no home folder, no other program, an empty /tmp, and it may not call addresses inside his own network. It never gets a cookie,
  a password or a page on which he is signed in; those stay in his real browser. Windows has no such box: that is said before.
- **One version, looked at.** The file comes from npm, where the makers put it, and only the one whose fingerprint stands below. It
  does not renew itself.
- **Two are better than one.** When one gives nothing or almost nothing, the other one tries, and which one could read a site is
  remembered for the next time.
"""

from __future__ import annotations

import asyncio
import base64
import csv
import hashlib
import io
import json
import os
import platform
import re
import shutil
import tarfile
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import aiohttp

from .system import machine, place
from .tools import TOOLS, Files, Result, Tool, ToolError, _check_url

ROOM = place.DATA / "tools/blood"
BLOOD = ROOM / ("blood-browser.exe" if place.WINDOWS else "blood-browser")
OBSCURA = place.DATA / "tools/obscura/obscura"
HOSTS = place.DATA / "tools/readers.json"
VERSION = "0.1.13"
_FILES = {  # the fingerprints that npm gives for this version, taken on 30 Dec 2026
    "linux-x64": "VYKQN9Mn5NKwpbu9vf9mS+K9FNoQjH669bJVp9Fr+D5dNeSLVE8ae3XZcu6bhQnNfn5dvcgy/OACTDrkEq4CsA==",
    "win32-x64": "lqMaoEYwZTk/bXLk1xeW0vtqcLogss1s8cktuEmoDeKoCUt63qapCuLp8CKMkqxtOahyDoVZwQxhs0i1ulMMZw==",
    "linux-arm64": "L7Jk9eLVJGSadAmdM+HoxIB3hqL9oKzBqC1LZggtv8MfzzXbQNOCs/MRQitNMreh7t6OI9bGJ8/vaXbf5c9Yhg==",
}  # fmt: skip


def _kind() -> str:
    return f"{'win32' if place.WINDOWS else 'linux'}-{'arm64' if platform.machine().lower() in ('aarch64', 'arm64') else 'x64'}"


def there() -> list[str]:
    return [name for name, file in (("blood", BLOOD), ("obscura", OBSCURA)) if file.is_file()]


async def install() -> str:
    """One file from npm, only when its fingerprint is the one that was looked at."""
    kind = _kind()
    if kind not in _FILES:
        raise ToolError("There is no Blood Browser for this kind of computer")
    url = f"https://registry.npmjs.org/@context-dot-dev/blood-browser-{kind}/-/blood-browser-{kind}-{VERSION}.tgz"
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300), trust_env=True) as http, http.get(url) as reply:
        if reply.status != 200:
            raise ToolError(f"npm answered {reply.status}")
        body = await reply.content.read(80_000_000) if (reply.content_length or 0) < 60_000_000 else b""
        while more := await reply.content.read(1 << 20):
            body += more
            if len(body) > 80_000_000:
                raise ToolError("The file is larger than it should be")
    if base64.b64encode(hashlib.sha512(body).digest()).decode() != _FILES[kind]:
        raise ToolError("The file is not the one that was examined (its fingerprint differs), so it was thrown away")

    def lay() -> None:
        ROOM.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as pack:
            for one in pack:
                name = Path(one.name).name
                if one.isfile() and (name == BLOOD.name or name in ("LICENSE", "NOTICES.txt")) and (given := pack.extractfile(one)):
                    draft = ROOM / f"{name}.new"
                    draft.write_bytes(given.read())
                    if name == BLOOD.name:
                        draft.chmod(0o755)
                    draft.replace(ROOM / name)

    await asyncio.to_thread(lay)
    said = await _blood("version", None, 15)
    if VERSION not in said:
        await asyncio.to_thread(shutil.rmtree, ROOM, True)
        raise ToolError("It does not start on this computer (it needs a processor with AVX2), so it was taken away again")
    return said.strip()


def _box() -> list[str]:
    """The closed box: programs of the system to read, the internet, and nothing of his."""
    if place.WINDOWS or not (box := shutil.which("bwrap")):
        return []
    lent = [x for p in ("/etc/resolv.conf", "/run/systemd/resolve", "/etc/hosts", "/etc/nsswitch.conf", "/etc/ssl", "/etc/pki", "/etc/ca-certificates", "/etc/fonts") for x in ("--ro-bind-try", p, p)]
    lib64 = "usr/lib64" if os.path.realpath("/lib64") == "/usr/lib64" else "usr/lib"
    return [box, "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", lib64, "/lib64", "--symlink", "usr/bin", "/bin", *lent, "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--ro-bind", str(BLOOD), "/blood",
            "--unshare-all", "--share-net", "--die-with-parent", "--new-session", "--clearenv", "--setenv", "HOME", "/tmp", "--setenv", "LANG", "C.UTF-8", "--chdir", "/tmp"]  # fmt: skip


async def _blood(what: str, url: str | None, seconds: float = 30, *more: str) -> str:
    box = _box()
    if not box and not place.WINDOWS:
        raise ToolError("Blood Browser runs only in the closed box, and that needs the program bubblewrap")
    words = [*(box + ["/blood"] if box else [str(BLOOD)]), what, *(["--block-private-networks", "--timeout", str(int(seconds * 1000) - 2000), *more, url] if url else [])]
    env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "TEMP", "TMP", "LOCALAPPDATA", "PATH")} | {"BLOOD_BROWSER_NO_UPDATE_NOTIFIER": "1"}
    process = await asyncio.create_subprocess_exec(*words, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env=env, **machine.NO_WINDOW)
    try:
        data, _ = await asyncio.wait_for(process.communicate(), seconds)
    except (asyncio.TimeoutError, asyncio.CancelledError) as gone:
        process.kill()
        await process.wait()
        if isinstance(gone, asyncio.CancelledError):
            raise
        return ""
    return data[:6_000_000].decode("utf-8", "replace") if process.returncode == 0 else ""


async def _obscura(what: str, url: str, seconds: float = 35) -> str:
    process = await asyncio.create_subprocess_exec(
        str(OBSCURA), "fetch", url, "--dump", "html" if what == "html" else "markdown", "--quiet", "--timeout", "20",
        stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, **machine.NO_WINDOW,
    )  # fmt: skip
    try:
        data, _ = await asyncio.wait_for(process.communicate(), seconds)
    except (asyncio.TimeoutError, asyncio.CancelledError) as gone:
        process.kill()
        await process.wait()
        if isinstance(gone, asyncio.CancelledError):
            raise
        return ""
    return data.decode("utf-8", "replace") if process.returncode == 0 else ""


def plain(text: str) -> str:
    """Pictures and empty room away: only what can be read."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", text)).strip()


def _known() -> dict[str, dict[str, int]]:
    try:
        found = json.loads(HOSTS.read_text("utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def order(host: str) -> list[str]:
    """Who begins: the one that could read this site before; else the quicker one."""
    seen = _known().get(host, {})
    return sorted(there(), key=lambda who: (-seen.get(who, 0), who != "blood"))


def _remember(host: str, who: str, well: bool) -> None:
    rows = _known()
    mine = rows.setdefault(host, {})
    mine[who] = max(-3, min(3, mine.get(who, 0) + (1 if well else -1)))
    HOSTS.parent.mkdir(parents=True, exist_ok=True)
    draft = HOSTS.with_suffix(f".{os.getpid()}.new")
    draft.write_text(json.dumps(dict(list(rows.items())[-1500:])), "utf-8")
    draft.replace(HOSTS)


_WALL = re.compile(r"(?i)enable javascript|checking your browser|are you (?:a )?(?:human|robot)|verify you are human|access denied|just a moment|unusual traffic")


async def fetch(url: str, what: str = "markdown") -> str:
    """The page, by the one who can read it. Empty when nobody can. A page that asks for a human is left alone."""
    host, best = urlsplit(url).hostname or "", ""
    for who in order(host):
        said = await (_blood if who == "blood" else _obscura)(what, url)
        size = len(plain(said)) if what == "markdown" else len(said)
        well = size >= (400 if what == "markdown" else 2000) and not (size < 1500 and _WALL.search(said))
        await asyncio.to_thread(_remember, host, who, well)
        if well:
            return said
        best = max(best, said, key=len)
    return "" if _WALL.search(best) and len(best) < 1500 else best


# ── Tools ─────────────────────────────────────────────────────────────────


async def page_tables(files: Files, url: str, save: str = "") -> Result:
    """The tables of a page as rows, not as a picture of them."""
    url = _check_url(url)
    if "blood" not in there():
        raise ToolError("Reading tables out of a page needs Blood Browser. He can say: install Blood Browser")
    from .reach import DATA, _public_host

    await _public_host(url)
    try:
        found = json.loads(await _blood("tables", url) or "[]")
    except ValueError:
        found = []
    tables = [[[" ".join(str(c or "").split()) for c in row] for row in t if isinstance(row, list)] for t in found if isinstance(t, list)]
    tables = sorted((t for t in tables if len(t) > 1 and max(map(len, t)) > 1), key=lambda t: -len(t) * max(map(len, t)))[:6]
    if not tables:
        raise ToolError("There is no table on this page that can be read")
    kept = ""
    if save:
        room = files.home / "Documents/Jinn/Made"
        room.mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^\w\u0980-\u09ff -]+", "", save.removesuffix(".csv")).strip()[:60] or "table"
        path, n = room / f"{name}.csv", 2
        while path.exists():
            path, n = room / f"{name}-{n}.csv", n + 1
        out = io.StringIO()
        # A cell that begins like a formula stays text: a page may not write formulas into his table program.
        csv.writer(out).writerows([[f"'{c}" if re.match(r"[=@+]|-(?![\d.])", c) else c for c in row] for row in tables[0]])
        path.write_text("\ufeff" + out.getvalue(), "utf-8")
        files.mine.add(path)
        kept = f" The largest one is saved as {files.show(path)}."
    text = "\n\n".join("\n".join(" | ".join(row) for row in t[:40]) for t in tables)[:6500]
    return Result(f"{url}{kept}\n{DATA}\n{text}", title=f"{len(tables)} table{'s' if len(tables) > 1 else ''} on {urlsplit(url).hostname}", items=[" | ".join(r)[:90] for r in tables[0][:6]])


def _question(files: Files, do: str = "install") -> tuple[str, str] | None:
    if do != "install":
        return None
    box = "It has no closed box on Windows, so a page made by an attacker could do harm through it; its makers say themselves that its security was never examined." if place.WINDOWS else "It runs in a closed box without your files."
    return "Install Blood Browser for reading pages in the background?", f"One file of 26 to 38 MB from npm, version {VERSION}, only with the fingerprint that was examined. {box} It never gets your sign-ins. Free, MIT licence."


async def quiet_browser(files: Files, do: str = "install") -> Result:
    if do == "remove":
        await asyncio.to_thread(shutil.rmtree, ROOM, True)
        return Result("Blood Browser is gone. Pages are read with what was there before.", title="Removed")
    if do == "state":
        rows = _known()
        wins = {who: sum(r.get(who, 0) > 0 for r in rows.values()) for who in ("blood", "obscura")}
        return Result(f"There: {', '.join(there()) or 'none, pages are read without their JavaScript'}. Sites that each could read so far: Blood Browser {wins['blood']}, Obscura {wins['obscura']}.", title="Background browsers")
    if BLOOD.is_file():
        return Result("Blood Browser is installed already.", title="Already there")
    await install()
    return Result(f"Blood Browser {VERSION} is installed and starts. From now on pages that need JavaScript are read with it in the background.", title="Installed Blood Browser")


TOOLS["quiet_browser"] = Tool("quiet_browser", "Blood Browser, a small browser that reads pages in the background: install it, remove it, or tell the state", {"do": "install, remove or state"}, quiet_browser, "The background browser", confirm=_question)
TOOLS["page_tables"] = Tool("page_tables", "Read the tables of a web page as rows (prices, results, lists), and save the largest one as a CSV file for Excel when he wants that", {"url": "the page", "save": "a name for the CSV file, only when he wants a file (optional)"}, page_tables, "Reading the tables")


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    if len(text) < 90 and re.search(r"(?i)\bblood ?-?browser\b|ব্লাড ব্রাউজার", text):
        if re.search(r"(?i)\b(?:install|add|get|boshao|bosao|install koro)\b|ইনস্টল|বসাও|লাগাও", text):
            return "quiet_browser", {"do": "install"}, ("", "")
        if re.search(r"(?i)\b(?:remove|uninstall|delete|muche)\b|মুছ|সরাও|আনইনস্টল", text):
            return "quiet_browser", {"do": "remove"}, ("", "")
    return None


def note(_: Any = None) -> str:
    return ", ".join(there())
