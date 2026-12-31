"""Installing programs for him: from what he needs to a program that is there, works, and is remembered.

He asked for it on 29 Dec 2026: Jinn should understand the task, install things properly, and learn from it for good.

1. understand  “I want to cut videos” is a need, “install GIMP” is a name. A need becomes up to three real programs.
2. look        whether it is there already; then in the computer's own shop: winget on Windows, pacman and Flathub on Linux.
               Never a file from some website: the shops check what they give. The AUR is written by anybody, so it is only
               named to him, never installed.
3. ask         name, maker, where from, version, size. Without his yes nothing is installed. The password is typed into the
               computer's own window and never comes to Jinn.
4. prove       the shop says it is there AND the program is found. Only then Jinn says that it is installed.
5. learn       in one file for good: which need led to which program, what worked, what failed and why, what he refused. The
               next time that is asked first, also without the internet.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import time
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from . import tools
from .system import machine, place
from .tools import TELL, TOOLS, Files, Result, Tool, ToolError

BOOK = place.DATA / "installed.json"
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731

# Needs that come up often: words, then the programs with their names in the shops (winget, pacman, Flathub). Looked up on 29 Dec 2026.
NEEDS: list[tuple[str, list[tuple[str, str, str, str]]]] = [
    (r"(?:edit|cut|make).{0,14}videos?|video edit\w*|ভিডিও (?:কাট|এডিট)\S*", [("Kdenlive", "KDE.Kdenlive", "kdenlive", "org.kde.kdenlive"), ("Shotcut", "Meltytech.Shotcut", "shotcut", "org.shotcut.Shotcut")]),
    (r"(?:edit|retouch).{0,14}(?:photos?|pictures?|images?)|photo ?shop|photo edit\w*|ছবি এডিট\S*", [("GIMP", "GIMP.GIMP.3", "gimp", "org.gimp.GIMP"), ("Krita", "KDE.Krita", "krita", "org.kde.krita")]),
    (r"\b(?:draw|paint)(?:ing)?\b|digital art|ছবি আঁকা\S*", [("Krita", "KDE.Krita", "krita", "org.kde.krita")]),
    (r"(?:record|capture).{0,10}screen|screen record\w*|stream(?:ing)? (?:games?|live)|স্ক্রি?ন রেকর্ড\S*", [("OBS Studio", "OBSProject.OBSStudio", "obs-studio", "com.obsproject.Studio")]),
    (r"(?:edit|cut|record).{0,14}(?:audio|sound|voice)|audio edit\w*|অডিও (?:এডিট|কাট)\S*", [("Audacity", "Audacity.Audacity", "audacity", "org.audacityteam.Audacity")]),
    (r"play (?:any |all )?(?:videos?|films?|movies)|video player|ভিডিও প্লেয়ার|মুভি দেখা\S*", [("VLC", "VideoLAN.VLC", "vlc", "org.videolan.VLC")]),
    (r"(?:write|open|make|edit).{0,14}(?:word|excel|office|docx?|xlsx?|power ?point)\b.{0,12}|office (?:program|suite|software)|অফিস (?:প্রোগ্রাম|সফটওয়্যার)", [("LibreOffice", "TheDocumentFoundation.LibreOffice", "libreoffice-fresh", "org.libreoffice.LibreOffice")]),
    (r"\b(?:3d model(?:l?ing)?|animation) (?:program|software|app)|make 3d|থ্রিডি (?:মডেল|অ্যানিমেশন)\S*", [("Blender", "BlenderFoundation.Blender", "blender", "org.blender.Blender")]),
    (r"(?:code|program(?:ming)?|coding) editor|write code|কোড (?:এডিটর|লেখার)\S*", [("Visual Studio Code", "Microsoft.VisualStudioCode", "code", "com.visualstudio.code")]),
    (r"(?:unzip|unpack|zip|rar|7z).{0,14}(?:files?|program)?|জিপ (?:খোলা|করা)\S*", [("7-Zip", "7zip.7zip", "7zip", "")]),
    (r"(?:download|share).{0,10}torrents?|torrent\w*|টরেন্ট\S*", [("qBittorrent", "qBittorrent.qBittorrent", "qbittorrent", "org.qbittorrent.qBittorrent")]),
    (r"(?:save|store|manage|keep).{0,10}passwords?|password manager|পাসওয়ার্ড ম্যানেজার", [("KeePassXC", "KeePassXCTeam.KeePassXC", "keepassxc", "org.keepassxc.KeePassXC")]),
    (r"(?:control|use|help).{0,14}(?:another|other|remote) (?:computer|pc|laptop)|remote desktop", [("RustDesk", "RustDesk.RustDesk", "", "com.rustdesk.RustDesk")]),
    (r"(?:read|manage).{0,10}(?:e-?books?|epubs?)|ই-?বুক\S*", [("calibre", "calibre.calibre", "calibre", "com.calibre_ebook.calibre")]),
    (r"(?:vector|svg|logo) (?:editor|program|design\w*)|illustrator|লোগো (?:বানানো|ডিজাইন)\S*", [("Inkscape", "Inkscape.Inkscape", "inkscape", "org.inkscape.Inkscape")]),
]  # fmt: skip
_SYSTEM = re.compile(r"(?i)^(?:linux|linux-(?:lts|zen|hardened)|glibc|systemd|pacman|filesystem|base|grub|sudo|bash|coreutils|mesa|nvidia.*|plasma-(?:desktop|workspace)|kwin|sddm|networkmanager|python|openssl|pam|polkit)$")
_FULL = re.compile(r"(?i)\bcrack(?:ed)?\b|\bkey ?gen\b|\bpatch(?:ed)? version\b|\bpirated?\b|\bactivator\b|\bkms ?(?:pico|auto)\b|ক্র্যাক")
_ID = re.compile(r"^[A-Za-z0-9][\w.+@-]{0,120}$")


@dataclass
class Package:
    name: str
    id: str
    shop: str  # winget, pacman, flathub
    version: str = ""
    maker: str = ""
    about: str = ""
    size: str = ""
    there: bool = False


# ── What it has learned ───────────────────────────────────────────────────


def book() -> dict[str, Any]:
    try:
        found = json.loads(BOOK.read_text("utf-8"))
        return found if isinstance(found, dict) and isinstance(found.get("rows"), list) else {"rows": []}
    except (OSError, ValueError):
        return {"rows": []}


def learn(what: str, need: str, pack: Package | None, **more: Any) -> None:
    """what: installed, there, failed, refused, removed."""
    rows = [*book()["rows"], {"time": int(time.time()), "what": what, "need": " ".join(need.split())[:160], **(asdict(pack) if pack else {}), **more}][-600:]
    BOOK.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = BOOK.with_suffix(".new")
    with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
        json.dump({"rows": rows}, out, ensure_ascii=False, indent=1)
    draft.replace(BOOK)


def core(text: str) -> frozenset[str]:
    """What is wanted, without how it is said."""
    from .reflex import core as plain

    fill = "install download program programs software app apps application get need want ইন্সটল ইনস্টল ডাউনলোড সফটওয়্যার প্রোগ্রাম অ্যাপ বসাও বসিয়ে করার জন্য জন্যে for me tool something can".split()
    return frozenset(w for w in plain(text) if w not in {_nfc(f) for f in fill})


def known(need: str) -> tuple[list[dict], list[dict]]:
    """(what worked for this need before, what failed or was refused), the newest first."""
    want = core(need)
    if not want:
        return [], []
    near = [r for r in reversed(book()["rows"]) if (c := core(r["need"])) == want or r.get("name") and core(r["name"]) == want or c and len(c & want) / len(c | want) >= 0.6]
    good = [r for r in near if r["what"] in ("installed", "there")]
    return good, [r for r in near if r["what"] in ("failed", "refused", "removed")]


# ── The shops ─────────────────────────────────────────────────────────────


async def _run(*command: str, seconds: float = 40, tell: str = "") -> tuple[int, str]:
    process = await asyncio.create_subprocess_exec(*command, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, env=os.environ | {"LC_ALL": "C.UTF-8", "LANG": "C.UTF-8"}, **({"creationflags": 0x08000000} if place.WINDOWS else {"start_new_session": True}))
    out, said, last = b"", TELL.get(), 0.0
    try:
        async with asyncio.timeout(seconds):
            while piece := await process.stdout.read(2048):
                out = (out + piece)[-60_000:]
                if tell and said and time.monotonic() - last > 1.5:
                    last = time.monotonic()
                    now = re.findall(r"(\d{1,3})\s?%", piece.decode("utf-8", "replace"))
                    await said(f"{tell}: {now[-1]}%" if now else tell)
            await process.wait()
    except TimeoutError:
        await asyncio.to_thread(machine.end_group, process.pid, True)
        return 124, out.decode("utf-8", "replace") + "\n(it took too long)"
    return process.returncode or 0, out.decode("utf-8", "replace")


def table(out: str) -> list[dict[str, str]]:
    """winget prints a table whose columns stand where their heads stand. Letters that are two wide are counted as such."""
    lines = [line.split("\r")[-1] for line in out.splitlines()]
    ruler = next((i for i, line in enumerate(lines) if re.fullmatch(r"-{10,}\s*", line)), 0)
    if not ruler:
        return []
    heads = [(m.start(), m[0]) for m in re.finditer(r"\S+", lines[ruler - 1])]
    names = ["name", "id", "version", "match", "source"]
    if len(heads) == 4:
        names = ["name", "id", "version", "source"]
    rows = []
    for line in lines[ruler + 1 :]:
        wide = "".join(c + ("\0" if unicodedata.east_asian_width(c) in "WF" else "") for c in line)
        cells = [wide[at : heads[k + 1][0] if k + 1 < len(heads) else None].replace("\0", "").strip() for k, (at, _) in enumerate(heads)]
        row = dict(zip(names, cells))
        if _ID.match(row.get("id", "")) and row.get("name"):
            rows.append(row)
    return rows


async def _winget(name: str, exact: bool = False) -> list[Package]:
    if not shutil.which("winget"):
        raise ToolError("Windows' own shop for programs (winget) is not there. It comes with “App Installer” in the Microsoft Store")
    code, out = await _run("winget", "search", *(("--id", name, "--exact") if exact else ("--query", name)), "--source", "winget", "--accept-source-agreements", "--disable-interactivity", seconds=60)
    return [Package(r["name"], r["id"], "winget", r.get("version", ""), r["id"].split(".")[0]) for r in table(out)][:25]


async def _pacman(name: str, exact: bool = False) -> list[Package]:
    code, out = await _run("pacman", "-Ss", f"^{re.escape(name)}$" if exact else re.escape(name))
    rows = []
    for m in re.finditer(r"(?m)^([\w-]+)/(\S+) (\S+)([^\n]*)\n\s+(.*)$", out):
        rows.append(Package(m[2], m[2], "pacman", m[3], m[1], m[5][:160], there="[installed" in m[4]))
    return rows[:400]


async def _flathub(name: str) -> list[Package]:
    if not shutil.which("flatpak"):
        return []
    code, out = await _run("flatpak", "search", "--columns=name,application,version,description", name)
    return [Package(p[0], p[1], "flathub", p[2], p[1].rsplit(".", 1)[0], p[3][:160]) for line in out.splitlines() if len(p := line.split("\t")) == 4 and _ID.match(p[1])][:20]


def _fit(p: Package, name: str) -> float:
    """How surely is this the program that he named?"""
    want, has, ident = (re.sub(r"[^a-z0-9]+", "", x.casefold()) for x in (name, p.name, p.id.split(".")[-1] if p.shop != "pacman" else p.id))
    if want and want in (has, ident):
        return 3 - 0.001 * len(p.id)
    words = set(re.findall(r"[a-z0-9]+", name.casefold()))
    mine = set(re.findall(r"[a-z0-9]+", f"{p.name} {p.id}".casefold()))
    if words and words <= mine:
        return 2 - 0.02 * len(p.name)
    return 1 - 0.01 * len(p.name) if want and (want in has or want in ident) else 0


async def details(p: Package) -> Package:
    """Maker and size, so that he knows to what he says yes."""
    if p.shop == "winget":
        code, out = await _run("winget", "show", "--id", p.id, "--exact", "--source", "winget", "--accept-source-agreements", "--disable-interactivity", seconds=60)
        p.maker = m[1].strip()[:80] if (m := re.search(r"(?m)^\s*Publisher:\s*(.+)$", out)) else p.maker
        p.about = m[1].strip()[:200] if (m := re.search(r"(?m)^\s*(?:Short )?Description:\s*(.+)$", out)) else p.about
        p.version = m[1].strip()[:40] if (m := re.search(r"(?m)^\s*Version:\s*(.+)$", out)) else p.version
        code, out = await _run("winget", "list", "--id", p.id, "--exact", "--accept-source-agreements", "--disable-interactivity", seconds=60)
        p.there = code == 0 and any(r["id"].casefold() == p.id.casefold() for r in table(out))
    elif p.shop == "pacman":
        code, out = await _run("pacman", "-Si", p.id)
        field = lambda k: m[1].strip() if (m := re.search(rf"(?m)^{k}\s*:\s*(.+)$", out)) else ""  # noqa: E731
        p.version, p.about, p.maker = field("Version") or p.version, field("Description")[:200] or p.about, field("URL")[:90] or p.maker
        code, plan = await _run("pacman", "-Sp", "--print-format", "%n %s", p.id)
        parts = [line.split() for line in plan.splitlines() if re.fullmatch(r"\S+ \d+", line)]
        p.size = f"{sum(int(b) for _, b in parts) / 1e6:.0f} MB to download" + (f", {len(parts)} packages" if len(parts) > 1 else "") if parts else field("Download Size")
        p.there = (await _run("pacman", "-Q", p.id))[0] == 0
    else:
        code, out = await _run("flatpak", "remote-info", "flathub", p.id)
        p.size = m[1].strip() if (m := re.search(r"(?m)^\s*Download:\s*(.+)$", out)) else p.size
        p.there = (await _run("flatpak", "info", p.id))[0] == 0
    return p


async def _in_shops(name: str) -> list[Package]:
    """This name in the shops of this computer, the surest first."""
    if place.WINDOWS:
        rows = await _winget(name)
    else:
        short = re.sub(r"[^\w.+@]+", "-", name.casefold()).strip("-")
        rows = []
        if shutil.which("pacman") and short:  # the very name first: “vlc” is one of ninety that have it in their name
            rows = await _pacman(short, exact=True) or await _pacman(short.replace("-", ""), exact=True) or await _pacman(short)
        rows += await _flathub(name)
    return sorted((r for r in rows if _fit(r, name) > 0), key=lambda r: -_fit(r, name))


async def _ideas(need: str) -> list[str]:
    """Names of programs for a purpose. They are only names: what is not in the shop is never offered."""
    from .branches import _ask
    from .settings import SETTINGS

    if not SETTINGS["share"]:
        return []
    told = await _ask(
        "Somebody wants a program for a purpose. Name up to four well-known, free, trustworthy programs that really do this on " + ("Windows" if place.WINDOWS else "Linux") + ", the best and easiest first, by the plain name under which a package shop has them. No games, nothing cracked, no trial versions. If it is no purpose that a program serves, or only a name that you do not know, give none. Answer with JSON: {\"programs\": [\"…\"]}",
        need, 200, longest=20,
    )  # fmt: skip
    names = told.get("programs") if isinstance(told.get("programs"), list) else []
    return [str(n)[:40] for n in names if re.fullmatch(r"[\w .+-]{2,40}", str(n))][:4]


async def find(what: str) -> list[Package]:
    """Up to three programs, the best first. what: a name, or a need in words."""
    what = " ".join(_nfc(what).split())
    good, bad = known(what)
    out: list[Package] = []
    for r in good[:1]:  # what worked before comes first
        if r.get("id") and r.get("shop"):
            out.append(Package(**{k: r.get(k, "") for k in ("name", "id", "shop", "version", "maker", "about", "size")}))
    named = next((rows for look, rows in NEEDS if re.search(_nfc(look), what, re.I)), [])
    for name, win, pac, flat in named:
        if place.WINDOWS and win:
            out.append(Package(name, win, "winget"))
        elif not place.WINDOWS and pac and shutil.which("pacman"):
            out.append(Package(name, pac, "pacman"))
        elif not place.WINDOWS and flat and shutil.which("flatpak"):
            out.append(Package(name, flat, "flathub"))
    if not out:
        name = re.sub(_nfc(r"(?i)\b(?:install|please|the|program|software|app|application|for me|latest|on my (?:pc|computer|laptop))\b|(?:ইন্সটল|ইনস্টল|সফটওয়্যার|প্রোগ্রাম)\S*|করো|করে দাও|দাও"), " ", what).strip()
        name = " ".join(name.split())
        if not name:
            raise ToolError("Which program, or for what? Ask him")
        rows = await _in_shops(name)
        if not rows or _fit(rows[0], name) < 1.5:  # no such name: perhaps it is a purpose, and a brain knows programs for it
            ideas = [p for one in await _ideas(what) if (p := next((r for r in await _in_shops(one) if _fit(r, one) >= 2.5), None))]
            rows = [*ideas, *(r for r in rows if _fit(r, name) >= 1.5)]
        out = rows[:3]
    avoid = {(r.get("id"), r.get("shop")) for r in bad if r["what"] in ("refused", "failed")} - {(r.get("id"), r.get("shop")) for r in good}
    out = [p for i, p in enumerate(out) if (p.id, p.shop) not in {(q.id, q.shop) for q in out[:i]}]
    return sorted(out, key=lambda p: (p.id, p.shop) in avoid)[:3]


# ── Doing it ──────────────────────────────────────────────────────────────

FOUND: dict[str, Package] = {}  # what was looked up for the question that he is asked now


async def _look_up(what: str) -> Package:
    key = " ".join(what.split()).casefold()
    if key in FOUND:
        return FOUND[key]
    if _FULL.search(what):
        raise ToolError("Cracked programs are not installed: they are the most common way in for viruses. Offer him the free program that does the same")
    rows = await find(what)
    if not rows:
        raise ToolError(f"There is no program for “{what}” in the computer's shops. When it is an agent or a developer's tool: install_from_manual. Else install_by_guide, which looks up the maker's own way, the wiki and forums. Never fetch a file from a website yourself")
    p = await details(rows[0])
    if p.shop == "pacman" and _SYSTEM.search(p.id):
        raise ToolError(f"{p.id} is a part of the system itself. That is updated with the whole system, not alone")
    p.name = p.name or p.id
    FOUND.clear()
    FOUND[key] = p
    return p


async def _question(files: Files, what: str) -> tuple[str, str] | None:
    p = await _look_up(what)
    if p.there:
        return None
    shop = {"winget": "Windows' own shop (winget)", "pacman": "the shop of your Linux (pacman)", "flathub": "Flathub"}[p.shop]
    return f"Install {p.name}?", "\n".join(x for x in (p.about, f"Version {p.version}" if p.version else "", f"Made by: {p.maker}" if p.maker else "", f"From: {shop}, {p.id}", p.size, "Your computer will ask for your password in its own window." if p.shop == "pacman" else "Windows may ask for your permission." if p.shop == "winget" else "") if x)


def refused(what: str) -> None:
    """He said no. That program is not offered first again for this."""
    p = FOUND.pop(" ".join(what.split()).casefold(), None)
    if p:
        learn("refused", what, p, why="he said no")


def _why(out: str, code: int) -> str:
    """The reason in words, from what the shop said."""
    known_ = (
        (r"(?i)not authorized|dismissed|authentication (?:failed|cancel)|request (?:canceled|cancelled)|0x8a150019|1602\b|canceled by the user|cancelled by the user", "you closed the password window or said no there"),
        (r"(?i)404|failed to retrieve some files", "the list of packages on this computer is too old; the system has to be updated first (sudo pacman -Syu)"),
        (r"(?i)could not resolve|failed (?:retrieving|to download)|network|timed? ?out|0x80072ee|no internet", "the internet did not work"),
        (r"(?i)no space left|disk space|0x80070070|not enough (?:free )?(?:disk )?space", "the disk is full"),
        (r"(?i)unable to lock database|db\.lck|another installation|1618\b", "another installation is running now"),
        (r"(?i)conflicting files|exists in filesystem|are in conflict", "it does not go together with something that is installed"),
        (r"(?i)hash (?:does not|mismatch)|invalid or corrupted|signature .{0,30}(?:invalid|unknown)", "the file that came was not the one that the maker had signed, so it was not installed"),
        (r"(?i)no package found|target not found|nothing matches", "the shop no longer has it"),
    )  # fmt: skip
    return next((says for look, says in known_ if re.search(look, out)), f"the shop stopped with code {code}: {' '.join(out.strip().splitlines()[-2:])[:200]}")


async def _is_there(p: Package) -> bool:
    if p.shop == "winget":
        code, out = await _run("winget", "list", "--id", p.id, "--exact", "--accept-source-agreements", "--disable-interactivity", seconds=60)
        return code == 0 and any(r["id"].casefold() == p.id.casefold() for r in table(out))
    return (await _run(*(("pacman", "-Q", p.id) if p.shop == "pacman" else ("flatpak", "info", p.id))))[0] == 0


async def _starts_as(p: Package) -> str:
    """The program in the menu that came with it, or a command; empty when there is none that he could open."""
    if p.shop == "pacman":
        code, out = await _run("pacman", "-Qlq", p.id)
        menu = [line for line in out.splitlines() if re.search(r"/share/applications/[^/]+\.desktop$", line)]
        for one in menu:
            text = Path(one).read_text("utf-8", "replace") if Path(one).is_file() else ""
            if "NoDisplay=true" not in text and (m := re.search(r"(?m)^Name=(.+)$", text)):
                return m[1].strip()
        commands = [Path(line).name for line in out.splitlines() if re.fullmatch(r"/usr/bin/[^/]+", line)]
        return f"the command {commands[0]}" if commands else ""
    if p.shop == "winget":
        apps = await asyncio.to_thread(tools._apps) if hasattr(tools, "_apps") else {}
        want = re.sub(r"[^a-z0-9]+", "", p.name.casefold())
        return next((n for n in apps if want and want in re.sub(r"[^a-z0-9]+", "", str(n).casefold())), "")
    return p.name


async def install_program(files: Files, what: str) -> Result:
    p = await _look_up(what)
    if p.there:
        learn("there", what, p)
        FOUND.clear()
        return Result(f"{p.name} is on this computer already (version {p.version}). Nothing was installed. Offer to open it.", title="Already there", items=[p.name])
    command = {
        "winget": ("winget", "install", "--id", p.id, "--exact", "--source", "winget", "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"),
        "pacman": ("pkexec", "pacman", "-S", "--needed", "--noconfirm", p.id),
        "flathub": ("flatpak", "install", "--user", "-y", "--noninteractive", "flathub", p.id),
    }[p.shop]
    if p.shop == "pacman" and not shutil.which("pkexec"):
        raise ToolError(f"The window for the password (polkit) is missing. He can type it himself: sudo pacman -S {p.id}")
    began = time.monotonic()
    code, out = await _run(*command, seconds=2400, tell=f"Installing {p.name}")
    FOUND.clear()
    there = await _is_there(p)
    if not there:
        why = _why(out, code)
        learn("failed", what, p, why=why)
        raise ToolError(f"{p.name} is NOT installed: {why}. Tell him exactly that, and what he can do about it")
    p.there = True
    start = await _starts_as(p)
    learn("installed", what, p, starts=start, seconds=round(time.monotonic() - began))
    return Result(f"{p.name} {p.version} is installed; the shop and the disk both say so. " + (f"He finds it as “{start}”. Offer to open it." if start else "It has no entry in the menu that I could find; say so.") + " It is remembered, also for the next time he needs something like it.", title="Installed", items=[f"{p.name} {p.version}", f"From {p.shop}: {p.id}", *([f"Opens as: {start}"] if start else [])])


async def find_program(files: Files, need: str) -> Result:
    """What would do it, without installing anything."""
    if _FULL.search(need):
        raise ToolError("Cracked programs are not looked for: they are the most common way in for viruses. Offer the free program that does the same")
    good, bad = known(need)
    rows = [await details(p) for p in await find(need)]
    if not rows:
        return Result("The computer's shops have nothing for that.", title="Nothing found")
    lines = [f"{i}. {p.name} ({p.shop}: {p.id}) {p.version}. {p.about} {p.size}. {'IS INSTALLED ALREADY' if p.there else 'not installed'}" for i, p in enumerate(rows, 1)]
    past = [f"Before, for “{r['need']}”: {r['name']} was {r['what']}" + (f" ({r['why']})" if r.get("why") else "") for r in [*good[:2], *bad[:2]] if r.get("name")]
    return Result("\n".join(lines + past) + "\nTell him the best one in one sentence, and why; if one is there already, that one. Install only when he wants it.", title="Programs for that", items=[f"{p.name}{' (is there)' if p.there else ''}" for p in rows])


def installed_book(files: Files, about: str = "") -> Result:
    rows = [r for r in reversed(book()["rows"]) if r.get("name")]
    if want := core(about):
        rows = [r for r in rows if want & (core(r["need"]) | core(r["name"]))] or rows
    if not rows:
        return Result("Nothing was installed through you yet.", title="Nothing yet")
    day = lambda r: time.strftime("%d %b %Y", time.localtime(r["time"]))  # noqa: E731
    lines = [f"{day(r)}: {r['name']} {r['what']}, for “{r['need']}”" + (f", because {r['why']}" if r.get("why") else "") for r in rows[:25]]
    return Result("What was installed through you, newest first:\n" + "\n".join(lines), title="What I installed", items=lines[:12])


for tool in (
    Tool("install_program", "Install a program on his computer, from the computer's own shop. He may name it, or only say what he wants to do; it finds the right one, asks him, installs it, proves that it is there and remembers it. Never use run_command or a download for that", {"what": "the program's name, or what he needs it for, in his words"}, install_program, "Installing", _question),
    Tool("find_program", "Which program would do what he wants, and is it there already? Installs nothing", {"need": "what he wants to do, or a name"}, find_program, "Looking for a program"),
    Tool("installed_book", "What you installed for him before, when, for what, and what failed", {"about": "a name or a purpose (optional)"}, installed_book, "Looking in the book of programs"),
):  # fmt: skip
    TOOLS[tool.name] = tool
