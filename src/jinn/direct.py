"""What he says to his computer every day, understood without a model: tabs, windows, Jinn's own size and settings, the bin.

Out of 350 sentences on the night of 30 Dec 2026 a third went wrong on just these. A model had answered “Switched to the
eighth tab” without doing anything, “small mode” made it speak shorter, and “ask me before everything” was only promised.
"""

from __future__ import annotations

import asyncio
import json
import platform
import re
import shutil
import subprocess
import time
import unicodedata
from pathlib import Path
from urllib.parse import unquote

from . import onscreen
from .self import INSIDE
from .settings import CHOICES, SETTINGS
from .system import machine, place
from .tools import TOOLS, Files, Result, Tool, ToolError
from .windows import DESKTOP

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731

# ── Its own settings, by voice ────────────────────────────────────────────

_NAMES = {
    "ask": "asks before every step (all) or only before what matters (matters)", "eyes": "may read his screen", "live": "talks through Google Live", "live_voice": f"the voice of Live: {', '.join(CHOICES['live_voice'])}",
    "voice_online": "every answer is read aloud by the online voice (off: the voice of this computer)",
    "follow": "learns from what he does on the computer", "share": "online brains may see what is not sensitive", "shell": "free: runs commands without a question except dangerous ones; ask: asks before each that changes something",
    "own_folder": "new files in Documents/Jinn without a question", "browser": "web pages open inside Jinn or in brave", "youtube": "where YouTube opens when he does not say it: ask him each time (ask), his own browser (his), jinn or firefox", "face": "looks who is there when a talk begins",
}  # fmt: skip


async def own_setting(files: Files, name: str, value: str) -> Result:
    """Changes one of Jinn's own settings, and says it only after reading it back."""
    name = name.strip().lower().replace(" ", "_")
    if name not in _NAMES:
        raise ToolError(f"There is no setting “{name}”. There are: " + "; ".join(f"{k} ({v})" for k, v in _NAMES.items()))
    choices, said = CHOICES[name], str(value).strip()
    if isinstance(choices[0], bool):
        wanted: object = said.lower() in ("on", "true", "yes", "1", "allow", "free")
        if not wanted and said.lower() not in ("off", "false", "no", "0", "stop"):
            raise ToolError("Say on or off")
    else:
        wanted = next((c for c in choices if str(c).lower() == said.lower()), None)
        if wanted is None:
            raise ToolError(f"{name} can be: {', '.join(map(str, choices))}")
    before = SETTINGS[name]
    SETTINGS.set(name, wanted)
    if SETTINGS[name] != wanted:
        raise ToolError("The setting was not kept")
    if name == "eyes":
        from .eyes import EYES

        EYES.follow()
    if name == "follow":
        from .follow import FOLLOWER

        FOLLOWER.follow()
    say = {True: "on", False: "off"}.get(wanted, wanted)  # type: ignore[call-overload]
    return Result(f"My setting “{name}” is {say} now ({_NAMES[name]}). Before: { {True: 'on', False: 'off'}.get(before, before)}. I read it back.", title="Setting changed", items=[f"{name}: {say}"], show={"setting": {name: wanted}} | ({"live": SETTINGS["live"]} if name in ("live", "live_voice") else {}))


async def _setting_question(files: Files, name: str, value: str) -> tuple[str, str] | None:
    """What gives Jinn more freedom, or lets more out of the computer, is asked. What makes it more careful is not."""
    opens = {("shell", "free"), ("share", "on"), ("live", "on"), ("follow", "on"), ("ask", "matters"), ("own_folder", "on")}
    low = (name.strip().lower().replace(" ", "_"), {"true": "on", "yes": "on"}.get(str(value).strip().lower(), str(value).strip().lower()))
    his = _nfc(getattr(files, "asked", "") or "").casefold()  # on 31 Dec 2026 it turned Live off while it “checked” something. He had not asked for it
    if low in opens or low[0] in _NAMES and his and not re.search(_nfc(_ITS_WORDS.get(low[0], "")), his):
        return "Change this setting of mine?", f"{low[0]}: {low[1]}\n{_NAMES.get(low[0], '')}"
    return None


_ITS_WORDS = {
    "live": r"live|লাইভ", "live_voice": r"voice|ভয়েস|গলা|কণ্ঠ|gola|kontho", "voice_online": r"voice|ভয়েস|গলা|কণ্ঠ|gola|kontho|online|অনলাইন", "eyes": r"eye|screen|see|চোখ|স্ক্রিন|দেখ|dekh|chokh", "ask": r"ask|permission|question|জিজ্ঞ|পারমিশন|অনুমতি|jigg?es",
    "follow": r"learn|follow|শেখ|শিখ|অনুসরণ|shikh|sikh", "share": r"share|online|শেয়ার|অনলাইন", "shell": r"shell|command|terminal|শেল|কমান্ড|টার্মিনাল", "own_folder": r"folder|file|ফোল্ডার|ফাইল", "browser": r"brows|brave|page|web|ব্রাউজ|ব্রেভ|পেজ|ওয়েব", "youtube": r"you ?tube|video|firefox|ইউটিউব|ভিডিও|ফায়ারফক্স", "face": r"face|camera|who|মুখ|চেহারা|ক্যামেরা",
}  # fmt: skip


# ── Out of the bin again ──────────────────────────────────────────────────


def _bin() -> list[tuple[float, Path, Path]]:
    """When it was thrown away, where it lies now, where it was. The newest first."""
    base = Path.home() / ".local/share/Trash"
    out = []
    for info in (base / "info").glob("*.trashinfo"):
        try:
            told = info.read_text("utf-8")
            was = Path(unquote(re.search(r"^Path=(.+)$", told, re.M)[1]))
            when = time.mktime(time.strptime(re.search(r"^DeletionDate=(\S+)", told, re.M)[1], "%Y-%m-%dT%H:%M:%S"))
            now = base / "files" / info.name.removesuffix(".trashinfo")
            if now.exists():
                out.append((when, now, was))
        except (OSError, TypeError, ValueError):
            continue
    return sorted(out, reverse=True)


_WIN_BIN = r"""$n=%s; $s=New-Object -ComObject Shell.Application; $b=$s.NameSpace(10); $i=@($b.Items()) | Sort-Object { $_.ExtendedProperty('System.Recycle.DateDeleted') } -Descending
$h=if($n){ $i | Where-Object { $_.Name -like "*$n*" } | Select-Object -First 1 } else { $i | Select-Object -First 1 }
if(-not $h){ exit 3 }; $p=Join-Path $h.ExtendedProperty('System.Recycle.DeletedFrom') (Split-Path $h.Name -Leaf); if(Test-Path $p){ exit 4 }; Move-Item $h.Path $p; Write-Output $p"""


def out_of_bin(files: Files, name: str = "") -> Result:
    name = re.sub(r"(?i)\b(?:the|last|deleted|file|folder|it|from|trash|bin|back)\b", "", name).strip()
    if place.WINDOWS:
        done = subprocess.run(machine.shell_words(_WIN_BIN % json.dumps(name)), capture_output=True, text=True, timeout=60, **machine.NO_WINDOW)
        if done.returncode == 4:
            raise ToolError("Something of that name is there already, so nothing was put over it")
        if done.returncode or not done.stdout.strip():
            raise ToolError(f"Nothing in the Recycle Bin is called “{name}”" if name else "The Recycle Bin is empty")
        was = Path(done.stdout.strip().splitlines()[-1])
    else:
        rows = _bin()
        words = [w for w in re.findall(r"[\w\u0980-\u09ff]+", name.casefold()) if len(w) > 1]
        hit = next((r for r in rows if all(w in r[2].name.casefold() for w in words)), None)
        if hit is None:
            raise ToolError((f"Nothing in the Trash is called “{name}”" if name else "The Trash is empty") + (". The newest there: " + ", ".join(r[2].name for r in rows[:5]) if rows else ""))
        _, now, was = hit
        if was.exists():
            raise ToolError(f"“{was.name}” stands at its old place already, so nothing was put over it")
        was.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(now), str(was))
        (now.parent.parent / "info" / f"{now.name}.trashinfo").unlink(missing_ok=True)
    if not was.exists():
        raise ToolError("It did not come back")
    at = files.show(was) if was.is_relative_to(files.home) else str(was)
    return Result(f"“{was.name}” is back from the Trash, at its old place {at}. I looked: it is there.", title="Back from the Trash", items=[at])


# ── His computer, in full ─────────────────────────────────────────────────


def _first(*words: str, seconds: float = 8) -> str:
    try:
        return subprocess.run(words, capture_output=True, text=True, timeout=seconds, **machine.NO_WINDOW).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def computer_info(files: Files) -> Result:
    """All of it at once, read from the system itself: no terminal, no password."""
    memory, disk = machine.memory(), shutil.disk_usage(Path.home())
    size = lambda n: f"{n / 2**30:.1f} GB"  # noqa: E731
    rows = [f"System: {machine.system()}", f"Kernel: {platform.release()}" if not place.WINDOWS else f"Version: {platform.version()}", f"Processor: {machine.processor()}"]
    if place.WINDOWS:
        told = _first(*machine.shell_words("Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name }; '--'; (Get-CimInstance Win32_ComputerSystem | ForEach-Object { $_.Manufacturer + ' ' + $_.Model })"), seconds=20)
        gpu, _, model = told.partition("--")
        rows += [f"Graphics: {', '.join(gpu.split(chr(10))).strip(', ')}", f"Computer: {model.strip()}"]
    else:
        gpus = [m[1] for m in re.finditer(r"(?im)^\S+ (?:VGA compatible controller|3D controller|Display controller): (.+)$", _first("lspci"))]
        rows += [f"Graphics: {', '.join(gpus) or 'unknown'}"]
        try:
            rows.append("Computer: " + " ".join(Path(f"/sys/devices/virtual/dmi/id/{n}").read_text().strip() for n in ("sys_vendor", "product_name")))
        except OSError:
            pass
        import os

        rows.append(f"Desktop: {os.environ.get('XDG_CURRENT_DESKTOP', '?')} ({os.environ.get('XDG_SESSION_TYPE', '?')})")
        if shutil.which("pacman"):
            rows.append(f"Packages: {len(_first('pacman', '-Qq').splitlines())}")
    rows += [f"Memory: {size(memory['total'] - memory['free'])} used of {size(memory['total'])}", f"Disk: {size(disk.free)} free of {size(disk.total)}"]
    if battery := machine.battery():
        rows.append(f"Battery: {battery[0]}% ({battery[1]})")
    if heat := machine.heat():
        rows.append(f"Temperature: {heat} °C")
    up = machine.uptime()
    rows.append(f"On for: {int(up // 3600)} h {int(up % 3600 // 60)} min")
    return Result("\n".join(rows), title="Your computer", items=rows)


# ── The window in front, whichever it is ──────────────────────────────────


async def close_front(files: Files) -> Result:
    """“Close the active window”: what lies open inside Jinn when he looks at Jinn, otherwise the program in front."""
    if INSIDE["small"] is False and onscreen.STATE["open"]:
        return await onscreen.close_view(files)
    mine = [w for w in await DESKTOP.windows() if w.app != "jinn" and not w.small]
    if not mine:
        raise ToolError("No window is open")
    window = next((w for w in mine if w.front), mine[-1])
    await DESKTOP.do("close", window)
    for _ in range(15):
        await asyncio.sleep(0.15)
        if all(w.id != window.id for w in await DESKTOP.windows()):
            return Result(f"{window.program} “{window.title[:70]}” is closed. I looked: it is gone.", title="Closed", items=[f"{window.program}: {window.title[:70]}"])
    return Result(f"{window.program} is still open: it asks something before it closes.", title="It asks something", items=[window.title[:70]], doubt=True)


async def _front_question(files: Files) -> tuple[str, str] | None:
    return None if re.search(_nfc(r"(?i)close|shut|exit|বন্ধ|ক্লোজ"), files.asked) else ("Close the window in front?", "")


# ── Understanding ─────────────────────────────────────────────────────────

_POLITE = r"(?:(?:please|now|just|ok|okay|jinn|hey|can you|could you|will you|and|then|also|জিন|জিনের|এখন|একটু|তুমি|আচ্ছা|শোনো|plz) )*"
_BROWSER = r"(?: (?:in|of|on|from) (?:the |my |this )?(?:open |current )?(?:brave|chrome|edge|firefox|browser|bravebrowser)(?: browser)?)?"
_BN_BROWSER = r"(?:(?:ব্র্যাভ|ব্রেভ|ক্রোম|ফায়ারফক্স|ব্রাউজার)(?:ের|ে)? )?"
_NTH = r"(?:the )?(?P<n>first|second|secon|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|last|next|previous|\d{1,2}(?:st|nd|rd|th)?|(?:tab )?(?:number|no\.?) ?\d{1,2})"
_BN_NTH = r"(?P<n>প্রথম|দ্বিতীয়|তৃতীয়|চতুর্থ|পঞ্চম|ষষ্ঠ|সপ্তম|অষ্টম|নবম|দশম|শেষ|পরের|আগের|[০-৯\d]{1,2}|এক|দুই|তিন|চার|পাঁচ|ছয়|সাত|আট|নয়|দশ|এগারো|এগার|বারো)(?: ?(?:নাম্বার|নম্বর|নং))?"
_NAMED = r"(?P<w>[\w.+#\u0980-\u09ff-]+(?: [\w.+#\u0980-\u09ff-]+){0,3}?)"
_GO = r"(?:switch|go|move|jump|change|get|take me)(?: back)?(?: to)?|open|show(?: me)?|click(?: on)?|select|visit"
_BN_GO = r"(?:এ |তে |টায় |টাতে )?(?:যাও|যান|চলো|আসো|খোলো|খুলো|ওপেন করো|ক্লিক করো|সুইচ করো|দেখাও|নিয়ে যাও)"
_T = r"(?:tabs?|ট্যাব(?:টা|টি|ে|টায়|টাতে)?)"


def _R(pattern: str) -> re.Pattern:
    """The same name for a part may stand several times in one rule; _part() takes the one that fits."""
    count = iter(range(1, 99))
    pattern = re.sub(r"\(\?P<([a-z]+)>", lambda m: f"(?P<{m[1]}_{next(count)}>", pattern)
    return re.compile(_nfc(rf"(?i){_POLITE}(?:{pattern})(?: (?:now|please|for me|ok|okay|করে দাও|তো|এখন))?"))


def _part(m: re.Match, name: str) -> str:
    return next((v for k, v in m.groupdict().items() if v and k.rsplit("_", 1)[0] == name), "")


_TABS = [
    (_R(rf"(?:{_GO}) {_NTH} {_T}{_BROWSER}|{_BN_BROWSER}{_BN_NTH} {_T} ?{_BN_GO}|(?:{_GO}) {_T} (?P<m>(?:number |no\.? ?)?\d{{1,2}}){_BROWSER}"), "go"),
    (_R(rf"close {_NTH} {_T}{_BROWSER}|{_BN_BROWSER}{_BN_NTH} {_T} ?(?:বন্ধ|ক্লোজ|close) কর(?:ো|ুন|ে দাও)|close {_T} (?P<m>(?:number |no\.? ?)?\d{{1,2}}){_BROWSER}"), "close"),
    (_R(rf"close (?:the |this |my )?(?:current |active |open )?tab{_BROWSER}|{_BN_BROWSER}(?:এই |এখনকার |বর্তমান )?{_T} ?(?:বন্ধ|ক্লোজ|close) কর(?:ো|ুন|ে দাও)"), "close"),
    (_R(rf"(?:(?:list|show|tell me|read|get|check|give me|name|count|what are|which are)(?: me)?(?: and number| the list of| the current list of| and list)?(?: all)?(?: of)?(?: the| my)?(?: names? of(?: the| all)?)?(?: currently| current)?(?: open(?:ed)?)? {_T}(?: and their titles?| i have open| that are open| are open| open)?(?: and (?:their )?titles?)?{_BROWSER}|(?:what|which|how many) {_T} (?:are|do i have) open{_BROWSER}|{_BN_BROWSER}(?:কোন কোন |কী কী |কি কি |কয়টা |কতগুলো |সব )?(?:খোলা )?{_T}(?:গুলো|র লিস্ট| কী কী| কি কি)? ?(?:কী কী |কি কি |কয়টা )?(?:খোলা )?(?:আছে|দেখাও|বলো|লিস্ট করো))(?: বলো(?: তো)?)?"), "list"),
    (_R(rf"(?:check |tell me |get |what is |what's |which is )?(?:the )?(?:exact )?(?:title of |name of |number of )?(?:the )?(?:current|active|open)(?: active)? tab(?: number)?(?: and title| title| name)?{_BROWSER}(?: is (?:this|it))?|which tab (?:am i (?:on|in)|is (?:this|open|in front)){_BROWSER}|(?:এখন )?(?:আমি )?কোন ট্যাবে (?:আছি|আছো)|এটা কত (?:নাম্বার|নম্বর) ট্যাব|কত (?:নাম্বার|নম্বর) ট্যাব এটা"), "current"),
    (_R(rf"(?:check |tell me |find(?: out)? |see )?(?:in )?(?:which|what|how many) {_T}(?: number)? (?:is|are|has|have) {_NAMED}(?: is)?(?: open)?(?: in)?{_BROWSER}|(?:check |find(?: out)? )?which {_T} {_NAMED} is(?: open)?(?: in)?{_BROWSER}|find (?:the |all )?{_NAMED} {_T}{_BROWSER}|(?:is |are )(?:there )?(?:any )?{_NAMED} (?:{_T} )?open in (?:a|any|which) tab{_BROWSER}"), "find"),
    (_R(rf"(?:{_GO}) (?:the )?{_NAMED} tab{_BROWSER}|(?:{_GO}) (?:the )?tab (?:named |called |with |of |where )?{_NAMED}{_BROWSER}|{_BN_BROWSER}(?P<x>[\w\u0980-\u09ff]+)(?:ের|এর|র)? ট্যাবে? ?{_BN_GO}"), "go"),
    (_R(rf"close (?:the )?{_NAMED} tab{_BROWSER}|{_BN_BROWSER}(?P<x>[\w\u0980-\u09ff]+)(?:ের|এর|র)? ট্যাব(?:টা)? ?(?:বন্ধ|ক্লোজ|close) কর(?:ো|ে দাও)"), "close"),
]  # fmt: skip
_NOT_A_TAB = re.compile(r"(?i)^(?:new|a|another|all|every|this|that|the|it|private|other|current|active|remaining|my|same)$")
_SMALL = _R(r"(?:(?:become|be|get|go|make (?:yourself|jinn|it)|turn|switch|change|come|set)(?: (?:the )?jinn(?:'?s)?(?: (?:interface|window|screen))?)?(?: (?:to|into|in))?(?: (?:a|the))? ?)?(?:small|smaller|mini)(?: (?:mode|bar|window|size|screen))?|সরল মোডে (?:আসো|যাও|চলে আসো|চলে যাও)|(?:জিনের |নিজেকে |জিনকে |উইন্ডো(?:টা)? )?(?:স্মল|ছোট|small|মিনি)(?: ?(?:মোড|mode|উইন্ডো|বার|স্ক্রিন|সাইজ)(?:ে|টা)?)?(?: (?:আসো|যাও|হও|হয়ে যাও|হয়ে থাকো|করো|কর|করে দাও|চলে যাও|চলে আসো|অন করো))?|(?:chhoto|choto|small|smol)(?: ?mode?)?(?:-?e)? (?:ho|hou|hoye jao|jao|asho|aso|koro)")
_LARGE = _R(r"(?:(?:become|be|get|go|make (?:yourself|jinn|it)|turn|switch|change|come|set|make the jinn interface)(?: (?:the )?jinn(?:'?s)?(?: (?:interface|window|screen))?)?(?: (?:to|into|in))?(?: (?:a|the))? ?)?(?:large|larger|big|bigger|full)(?: (?:mode|window|size|interface))?(?:,? (?:switching )?from small(?: mode)? to (?:large|big|full)(?: mode)?)?|(?:জিনের |নিজেকে |জিনকে |উইন্ডো(?:টা)? )?(?:বড়|ফুল|বিগ|লার্জ|big)(?: ?(?:মোড|mode|উইন্ডো|সাইজ)(?:ে|টা)?)?(?: (?:আসো|যাও|হও|হয়ে যাও|করো|কর|করে দাও|চলে আসো))?|(?:become|be|get|go|make (?:yourself|jinn)|turn|switch|change|come|return)(?: back)?(?: (?:to|into))?(?: (?:a|the|your))? ?(?:normal|usual|full|large|big)(?: (?:size|mode|window|again|view))+|(?:get|grow|become|be) (?:big|large|normal) again|(?:boro|big)(?: ?mode?)?(?:-?e)? (?:ho|hou|hoye jao|asho|aso|koro)")
_BIN = _R(r"(?:(?:bring|get|take|put|pull|restore|recover|undelete)(?: me)?(?: (?:it|that|this|back))*(?: (?:the |my )?(?P<a>.{0,50}?))?(?: back)? (?:from|out of) (?:the )?(?:trash|recycle ?bin|bin)(?: back)?|(?:restore|recover|undelete) (?:the |my )?(?:last |just )?(?:deleted |trashed )(?:file|folder|one)?(?P<b>.{0,40}?)|(?P<c>.{0,40}?) ?(?:ট্র্যাশ|ট্রাশ|রিসাইকেল বিন|trash)(?: থেকে| theke) (?P<d>.{0,40}?) ?(?:ফিরিয়ে|ফেরত|back|বের করে|firiye|ferot)(?: ?(?:আনো|আন|নিয়ে আসো|নিয়ে আসেন|দাও|aso|asho|ano|niye asho|niye aso|dao))?)")
_CLOSE_FRONT = _R(r"(?:close|shut|exit|minimize or close) (?:the |this )?(?:active|current|front|open|top)(?:most)? (?:window|program|app|thing|one)|close (?:this|the) window|close this|(?:এই |সামনের |এখনকার )(?:উইন্ডো|জানালা|প্রোগ্রাম)(?:টা)? (?:বন্ধ|ক্লোজ) কর(?:ো|ে দাও)")
_CLOSE_APP = _R(r"(?:force )?(?:close|quit|exit|shut)(?: down)? (?:the |my )?(?:open )?(?P<app>konsole|console|terminal|jinn terminal|brave|firefox|chrome|edge|dolphin|kate|kwrite|vlc|spotify|calculator|kcalc|gimp|vs ?code|code|obs|libreoffice|okular|gwenview|discord|telegram|whatsapp)(?: (?:window|browser|app|program))?(?: completely| by clicking.{0,60})?|(?P<app>konsole|brave|firefox|chrome|edge|vlc|dolphin|discord|telegram|calculator) ?(?:টা |উইন্ডো )?(?:বন্ধ|ক্লোজ|close) (?:কর(?:ো|ুন|ে দাও|েন)|koro)|(?P<bn>কনসোল|টার্মিনাল|ব্র্যাভ|ব্রেভ|ফায়ারফক্স|ক্রোম|ক্যালকুলেটর|ডলফিন)(?:টা|টি)?(?: উইন্ডো(?:টা)?)? (?:বন্ধ|ক্লোজ|close) কর(?:ো|ুন|ে দাও|েন)")
_APPS = {_nfc(k): v for k, v in {"কনসোল": "konsole", "টার্মিনাল": "konsole", "ব্র্যাভ": "brave", "ব্রেভ": "brave", "ফায়ারফক্স": "firefox", "ক্রোম": "chrome", "ক্যালকুলেটর": "kcalc", "ডলফিন": "dolphin"}.items()}
_VOICES = "|".join(CHOICES["live_voice"]).lower()
_SET = [
    (_R(r"(?:always )?ask(?: me)?(?: first)? before (?:everything|every ?thing|all|every step|anything|each step)(?: you do)?(?: from now on)?|(?:সব (?:কিছুর |কাজের )?আগে|প্রতিবার|সবকিছুর আগে) (?:আমাকে )?(?:জিজ্ঞেস|জিজ্ঞাসা) কর(?:ো|বে|বা|বেন)"), "ask", "all"),
    (_R(r"(?:only )?ask(?: me)? only (?:before|for|when) (?:what |it |things? that )?(?:is |are )?(?:important|matters?|dangerous|serious)(?: things?)?|(?:stop|do not|don'?t) ask(?:ing)?(?: me)? (?:before|for) every(?:thing| step| little thing)|শুধু (?:দরকারি|জরুরি|বিপজ্জনক) (?:কাজে|কিছুতে|কাজের আগে) জিজ্ঞেস কর(?:ো|বে|বা)"), "ask", "matters"),
    (_R(r"(?:turn on|enable|allow|give(?: you)?|use) (?:the )?(?:free|full) (?:shell|terminal|command)(?: access)?|(?:you )?(?:may|can) run (?:all |any )?commands? (?:without asking|freely)|(?:সব |ফুল )?(?:শেল|কমান্ড|টার্মিনাল)(?:ের)? (?:অ্যাক্সেস|পারমিশন|অনুমতি) (?:দিলাম|দাও|চালু করো|অন করো)"), "shell", "free"),
    (_R(r"(?:turn off|disable|stop|take back) (?:the )?(?:free|full) (?:shell|terminal|command)(?: access)?|ask(?: me)? before (?:every|each|any) command|কমান্ড(?:ের)? (?:চালানোর )?আগে জিজ্ঞেস কর(?:ো|বে|বা)"), "shell", "ask"),
]  # fmt: skip
_VOICE = _R(rf"(?:change|switch|set|use|make)(?: (?:your|the))?(?: live)?(?: voice)?(?: (?:to|as|into))?(?: the)? (?P<v>{_VOICES})(?: voice)?(?: (?:for|in) live)?|(?:লাইভের |তোমার )?(?:গলা|ভয়েস|কণ্ঠ)(?:টা)? (?P<u>{_VOICES}) কর(?:ো|ে দাও)")
_MEMORY_PAGE = _R(r"(?:open |show |go to )?(?:me )?(?:the )?settings?(?: and)?(?: open| show)?(?: me)?(?: the| your| my)? (?:memory|memories)(?: (?:page|section|settings?))?|(?:open|show)(?: me)? (?:the )?memory (?:settings?|page|section)|সেটিংস?(?:টা|ে|-এ)? ?(?:খুলে|গিয়ে|থেকে|এর)? ?মেমোরি(?:টা)? ?(?:দেখাও|খোলো|খুলো)")
_COMPUTER = _R(r"(?:(?:show|tell|give|get|read|collect|see|check|find)(?: me)?(?: (?:out|about))? )?(?:all (?:the |of )?|the |full |complete |whole )*(?:info(?:rmation)?|details?|specs?|specifications?|configuration|hardware(?: info(?:rmation)?| configuration)?)(?: (?:about|of|on|for|from))? (?:the |my |this )?(?:laptop|computer|pc|system|machine)|(?:(?:show|tell|give|get|read|check|what (?:is|are))(?: me)?(?: about)? )?(?:the |my |this )*(?:laptop|computer|pc|system|machine)(?:'?s)? (?:full |whole |complete )?(?:info(?:rmation)?|details?|specs?|specifications?|configuration|hardware(?: info(?:rmation)?)?)|(?:আমার |এই )?(?:ল্যাপটপ|কম্পিউটার|পিসি|সিস্টেম)(?:ের|টার)? (?:সব |সম্পূর্ণ |পুরো |হোল |যাবতীয় )?(?:তথ্য|ইনফরমেশন|ইনফরমেশনগুলো|তথ্যগুলো|স্পেসিফিকেশন|কনফিগারেশন|ইনফো)(?:গুলো)? ?(?:দেখাও|বলো|দাও|কালেক্ট করো|জানাও|বের করো)?")
_N8N = _R(r"(?:check(?: if| whether)? |is |see if )?(?:the )?n8n(?: is)?(?: (?:there|installed|running|set ?up|or|on|the|my|this|pc|laptop|computer|here|working|status))+|(?:check|status of) n8n|n8n(?:টা)? (?:কি )?(?:চলছে|আছে|ইনস্টল আছে|চালু আছে)(?: কি(?:না)?)?")
_N8N_START = _R(r"(?:start|run|turn on|launch) (?:the |my |local )?n8n|n8n(?:টা)? (?:চালু করো|চালাও|স্টার্ট করো)")
_N8N_LIST = _R(r"(?:show|list|what|which)(?: me)?(?: are)?(?: all)?(?: the| my)? (?:n8n )?workflows?(?: (?:are |do i have )?in (?:my )?n8n| do i have)?|n8n(?:-?এ|ে)? (?:কী কী|কি কি|কোন কোন) (?:ওয়ার্কফ্লো )?আছে")


_NEW = [
    re.compile(_nfc(r"(?i)^\W*(?:(?P<where>[\w\u0980-\u09ff /.~-]{2,60}?)(?:-?(?:এ|তে|য়|য়|র মধ্যে|এর মধ্যে|er moddhe)| ফোল্ডারে) )?(?P<name>[\w\u0980-\u09ff. -]{1,50}?) (?:নামে|নামের|name)(?: একটা| একটি| ekta)?(?: নতুন| খালি)? (?P<kind>ফাইল|ফোল্ডার|file|folder) (?:বানাও|বানান|তৈরি করো|তৈরি করুন|খোলো|banao|toiri koro)\W*$")),
    re.compile(r"(?i)^\W*(?:please )?(?:create|make) (?:a |an |me a )?(?:new |empty )?(?P<kind>file|folder) (?:called|named|with the name) [“\"']?(?P<name>[\w\u0980-\u09ff. -]{1,50}?)[”\"']?(?: (?:in|inside|on) (?:my |the )?(?P<where>[\w\u0980-\u09ff /.~-]{2,60}?)(?: folder)?)?\W*$"),
]
_PLACES = {_nfc(k): v for k, v in {"ডাউনলোডস": "Downloads", "ডাউনলোড": "Downloads", "ডকুমেন্টস": "Documents", "ডকুমেন্ট": "Documents", "ডেস্কটপ": "Desktop", "পিকচারস": "Pictures", "ভিডিওস": "Videos"}.items()}


_WRITES_IN = re.compile(_nfc(r"(?is)^(?P<a>.{4,120}?ফাইল.{0,24}?)[,;।]? *(?:আর |এবং |তাতে |ওখানে |ভেতরে |ওটাতে )*(?:লেখো|লিখো|লিখে দাও|লিখে রাখো|লেখা থাকবে)(?: ?[:：,-] ?| )(?P<b>.{1,2000})$|^(?P<c>.{4,120}?\bfile\b.{0,90}?)[,;]? *(?:and |then )*(?:write|put|with (?:the )?(?:text|words|content))(?: in it| into it)?(?: ?[:,-] ?| )(?P<d>.{1,2000})$"))


def _new_thing(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """“Make a file called jog in Downloads”. The online brain made a folder of it (30 Dec 2026)."""
    whole, words = _nfc(text).strip(), ""
    if m := _WRITES_IN.match(whole):  # “… and write: X”: a new file with these words in it
        whole, words = (m["a"] or m["c"]).strip(" ,;।"), (m["b"] or m["d"]).strip(" “”\"'")
    text = whole
    said = re.sub(rf"^(?:আমার )?({'|'.join(sorted(_PLACES, key=len, reverse=True))})(?:ে|-?এ|তে)(?= )", r"\1-এ", _nfc(text).strip())
    if len(said) > 160 or "\n" in said or re.search(_nfc(r"(?i)\b(?:with|containing|and|then|that)\b|আর |তারপর|লেখা|যাতে"), said):
        return None  # there is more to it than an empty one
    if not (m := next((m for rule in _NEW if (m := rule.match(said))), None)):
        return None
    name, where = m["name"].strip(" ."), (m["where"] or "").strip()
    where = _PLACES.get(where, where)
    if not name or re.fullmatch(_nfc(r"(?i)(?:এই|ওই|একটা|this|that|the same)"), name):
        return None
    folder = m["kind"].lower() in ("folder", "ফোল্ডার")
    if not folder and not re.search(r"\.\w{1,5}$", name):
        name += ".txt"
    path = f"{where}/{name}" if where else name if folder else f"Documents/{name}"
    if folder and words:
        return None
    return ("create_folder", {"folder": path}, ("ফোল্ডারটা বানিয়েছি।", "The folder is made.")) if folder else ("write_file", {"file": path, "content": words}, (f"ফাইলটা বানিয়েছি: {path}", f"The file is made: {path}"))


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    said = re.sub(r"[.!?।,;:“”\"]+", " ", _nfc(text).replace("’", "'"))
    said = " ".join(said.split()).strip()
    if not said or len(said) > 150:
        return None
    nothing = ("", "")
    if _SMALL.fullmatch(said) and not re.fullmatch(_nfc(r"(?i)(?:small|smaller|mini|ছোট|big|বড়)"), said):
        return "visit", {"place": "small"}, ("ছোট হয়ে গেলাম।", "I am the small bar now.")
    if _LARGE.fullmatch(said) and not re.fullmatch(_nfc(r"(?i)(?:large|larger|big|bigger|full|বড়|ফুল)(?: করো)?"), said) and "screen" not in said.lower():
        return "visit", {"place": "home"}, ("বড় হয়ে গেলাম।", "I am large again.")
    if _MEMORY_PAGE.fullmatch(said):
        return "visit", {"place": "settings: Memory"}, ("সেটিংসের মেমোরি পাতা খুলেছি।", "The memory page of the settings.")
    if made := _new_thing(text):
        return made
    for rule, name, value in _SET:
        if rule.fullmatch(said):
            return "own_setting", {"name": name, "value": value}, nothing
    if m := _VOICE.fullmatch(said):
        return "own_setting", {"name": "live_voice", "value": (_part(m, "v") or _part(m, "u")).capitalize()}, nothing
    if m := _BIN.fullmatch(said):
        return "out_of_bin", {"name": (_part(m, "a") or _part(m, "b") or _part(m, "c") or _part(m, "d")).strip()}, nothing
    if _COMPUTER.fullmatch(said):
        return "computer_info", {}, nothing
    if _N8N.fullmatch(said):
        return "n8n", {"do": "state"}, nothing
    if _N8N_START.fullmatch(said):
        return "n8n", {"do": "start"}, nothing
    if _N8N_LIST.fullmatch(said) and ("n8n" in said.lower() or "workflow" in said.lower()):
        return "n8n", {"do": "list"}, nothing
    if _CLOSE_FRONT.fullmatch(said):
        return "close_front", {}, nothing
    if m := _CLOSE_APP.fullmatch(said):
        app = _APPS.get(_part(m, "bn"), "") if _part(m, "bn") else _part(m, "app").lower()
        return "window_control", {"action": "close", "window": "konsole" if app in ("terminal", "console", "jinn terminal") and not place.WINDOWS else app}, nothing
    from . import mousekeys

    if found := mousekeys.match(text):
        return found
    for rule, do in _TABS:
        if m := rule.fullmatch(said):
            named = _part(m, "w") or _part(m, "x")
            which = _part(m, "n") or _part(m, "m") or named
            if named and (_NOT_A_TAB.match(which) or re.search(r"(?i)\b(?:new|private)\b|নতুন", which)):
                continue
            return "browser_tab", {"which": which, "do": do}, nothing
    return None


_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def say(tool: str, result: Result, bengali: bool, values: dict | None = None) -> str:
    """The spoken sentence, made from what was really found."""
    if not result.ok:
        return ""
    first = result.items[0] if result.items else ""
    short = lambda t: re.sub(r" [-–—] (?:Brave|Google Chrome|Mozilla Firefox|Microsoft\W*Edge)$", "", t)  # noqa: E731
    if tool in ("use_mouse", "where_is_mouse", "use_shortcut", "search_here", "what_is_here", "wake_browser"):
        from . import mousekeys

        return mousekeys.say(tool, result, bengali, values or {})
    if tool == "browser_tab":
        rows = [re.sub(r" ← in front$", "", i) for i in result.items]
        if result.title == "Tabs":
            count = len(rows)
            told = ". ".join(rows[:9])
            return (f"{count}টা ট্যাব: {told}{'। বাকিগুলো কথার ঘরে লেখা আছে' if count > 9 else ''}।" if bengali else f"{count} tab{'s' * (count != 1)}: {told}.") + ("" if count <= 9 or bengali else f" {count - 9} more are written in the conversation.")
        if result.title == "The tab in front":
            return f"সামনে আছে {rows[0]}।" if bengali else f"In front is tab {rows[0]}."
        if result.title == "Closed the tab":
            return f"“{short(first)}” ট্যাবটা বন্ধ করেছি।" if bengali else f"The tab “{short(first)}” is closed."
        if result.doubt:
            return f"কী-গুলো চেপেছি, কিন্তু সামনে দেখছি “{short(first)}”।" if bengali else f"I pressed the keys, but in front I see “{short(first)}”."
        number = re.search(r"\d+", result.title)
        return f"{(number[0].translate(_BN) + ' নম্বর ট্যাব, ') if number else ''}“{short(first)}” এখন সামনে, দেখে নিয়েছি।" if bengali else f"{'Tab ' + number[0] + ', ' if number else ''}“{short(first)}” is in front now. I looked."
    if tool == "own_setting":
        name, _, value = first.partition(": ")
        bn = {"ask": {"all": "এখন থেকে প্রতিটা কাজের আগে জিজ্ঞেস করব।", "matters": "এখন থেকে শুধু জরুরি কাজের আগে জিজ্ঞেস করব।"}, "shell": {"free": "কমান্ড এখন সরাসরি চালাব। শুধু বিপজ্জনকগুলোর আগে জিজ্ঞেস করব।", "ask": "প্রতিটা কমান্ডের আগে জিজ্ঞেস করব।"}}
        en = {"ask": {"all": "From now on I ask before every step.", "matters": "From now on I ask only before what matters."}, "shell": {"free": "I run commands directly now, and ask only before dangerous ones.", "ask": "I ask before every command."}}
        return (bn if bengali else en).get(name, {}).get(value) or (f"সেটিং বদলেছি: {first}।" if bengali else f"Changed: {first}.")
    if tool == "out_of_bin":
        return f"ট্র্যাশ থেকে ফিরিয়ে এনেছি, আগের জায়গাতেই আছে: {first}।" if bengali else f"It is back from the trash, at its old place: {first}."
    if tool == "close_front" or tool == "close_view":
        if result.doubt:
            return "বন্ধ হওয়ার আগে জানালাটা কিছু জিজ্ঞেস করছে।" if bengali else "The window asks something before it closes."
        return f"বন্ধ করেছি: {first}।" if bengali else f"Closed: {first}."
    if tool == "window_control":
        if "asks something" in result.text:
            return "বন্ধ হওয়ার আগে জানালাটা কিছু জিজ্ঞেস করছে, একটু দেখুন।" if bengali else "The window asks something before it closes. Please look."
        if (values or {}).get("action") == "close":
            name = first.split(":")[0]
            return f"{name} বন্ধ করেছি, দেখে নিয়েছি।" if bengali else f"{name} is closed. I looked."
    if tool == "computer_info":
        rows = dict(i.split(": ", 1) for i in result.items if ": " in i)
        if bengali:
            rows = {k: v.replace(" used of ", " ব্যবহার হচ্ছে, মোট ").replace(" free of ", " খালি, মোট ") for k, v in rows.items()}
            return f"আপনার কম্পিউটার: {rows.get('Computer', '')}। প্রসেসর {rows.get('Processor', '')}, মেমোরি {rows.get('Memory', '')}, ডিস্ক {rows.get('Disk', '')}, {rows.get('System', '')}। বাকিটা সামনে লেখা আছে।"
        return f"Your computer: {rows.get('Computer', '')}. Processor {rows.get('Processor', '')}, memory {rows.get('Memory', '')}, disk {rows.get('Disk', '')}, {rows.get('System', '')}. The rest is written in front of you."
    if tool == "n8n":
        flows = [i for i in result.items[1:]] if result.title in ("n8n runs", "n8n is stopped") else result.items
        if result.title == "No n8n":
            return "এই কম্পিউটারে n8n নেই। পোর্ট, Docker আর কমান্ড তিনটাই দেখেছি।" if bengali else "There is no n8n on this computer. I looked at its port, in Docker and for the command."
        if result.title == "n8n is stopped":
            return "n8n আছে, কিন্তু এখন বন্ধ। চালু করব?" if bengali else "n8n is there, but it is stopped. Shall I start it?"
        names = ", ".join(re.sub(r" \((on|off), \w+\)$", "", f) for f in flows)
        if result.title == "Workflows":
            return (f"{len(flows)}টা ওয়ার্কফ্লো আছে: {names}।" if bengali else f"There are {len(flows)} workflows: {names}.") if flows else ("কোনো ওয়ার্কফ্লো নেই।" if bengali else "There is no workflow.")
        return (f"হ্যাঁ, n8n চলছে, {first.split(' · ')[0]} ঠিকানায়।" + (f" ওয়ার্কফ্লো: {names}।" if names else "")) if bengali else (f"Yes, n8n is running at {first.split(' · ')[0]}." + (f" Workflows: {names}." if names else ""))
    return ""


for tool in (
    Tool("own_setting", "Change one of your OWN settings (how you ask, your eyes, Live and its voice, learning from him, free shell). It is read back afterwards. Never only promise such a change", {"name": ", ".join(_NAMES), "value": "on, off, or one of the choices"}, own_setting, "Changing my setting", confirm=_setting_question),
    Tool("out_of_bin", "Bring a file or folder back from the Trash (Recycle Bin) to its old place", {"name": "words of its name; leave out for the one thrown away last (optional)"}, out_of_bin, "Taking it out of the trash"),
    Tool("computer_info", "Everything about this computer at once: model, processor, graphics, memory, disk, system, kernel. Needs no terminal and no password", {}, computer_info, "Reading the computer"),
    Tool("close_front", "Close whatever window or view is in front now", {}, close_front, "Closing it", confirm=_front_question),
):  # fmt: skip
    TOOLS[tool.name] = tool
