"""Everyday wishes that need no brain.

On 31 December 2026 more than a hundred wishes were tried on his own laptop without the internet. Nearly all were understood, but the
small brain needed 10 to 30 seconds for things as plain as “ইউটিউব খোলো” or “স্ক্রিনশট নাও”. Those stand here now and are done at once,
online and offline alike. What asks for his yes (a message, a program, a command) still asks for it: the tool does that, not the brain.
Only whole, plain sentences: whatever is said beyond them goes to a brain as before."""

from __future__ import annotations

import re

from .tools import Result
from .words import _nfc

Wish = tuple[str, dict[str, str], tuple[str, str]]
_DOIT = r"(?:করো|কর|করে দাও|দাও|করুন|koro|kor|kore dao|dao)"
_OPEN = r"(?:খোলো|খুলো|খোল|খুলে দাও|চালু করো|ওপেন করো|kholo|khulo|open koro|open kor|open|চালাও|chalao)"


def _R(pattern: str) -> re.Pattern[str]:
    return re.compile(_nfc(rf"(?i)(?:(?:please|jinn|now|জিন|আচ্ছা|এখন|একটু|can you|could you) )*(?:{pattern})(?: (?:please|now|for me|এখন|তো))?"))


_SITES = {
    "https://www.youtube.com/": r"you ?tube|ইউ ?টিউব|ইউটিউব", "https://www.facebook.com/": r"face ?book|ফেসবুক|fb", "https://www.instagram.com/": r"insta(?:gram)?|ইনস্টাগ্রাম|ইনস্টা", "https://github.com/": r"git ?hub|গিটহাব",
    "https://www.google.com/": r"google|গুগল", "https://chatgpt.com/": r"chat ?gpt|চ্যাটজিপিটি|চ্যাট জিপিটি", "https://claude.ai/": r"claude ?ai|ক্লড এআই", "https://gemini.google.com/": r"gemini(?: website)?|জেমিনাই", "https://maps.google.com/": r"(?:google )?maps?|গুগল ম্যাপস?|ম্যাপস",
    "https://drive.google.com/": r"(?:google )?drive|গুগল ড্রাইভ", "https://translate.google.com/": r"(?:google )?translate|গুগল ট্রান্সলেট", "https://www.netflix.com/": r"netflix|নেটফ্লিক্স", "https://x.com/": r"twitter|টুইটার", "https://www.linkedin.com/": r"linked ?in|লিংকডইন",
    "https://www.reddit.com/": r"reddit|রেডিট", "https://bn.wikipedia.org/": r"উইকিপিডিয়া", "https://en.wikipedia.org/": r"wikipedia",
}  # fmt: skip
_SITE = {url: _R(rf"(?:open|show(?: me)?|go to|launch|start) (?:the )?(?:{name})(?: website| site)?|(?:{name})(?:টা|ta)? ?{_OPEN}") for url, name in _SITES.items()}
_SHOT = _R(rf"(?:take|make|grab|get)(?: me)?(?: a| the| one)? ?(?:screen ?shot|picture of (?:the|my) screen)|screen ?shot(?: (?:nao|neo|tolo|dao|koro))?|(?:একটা |ekta )?(?:স্ক্রিন ?শট|স্ক্রিনের ছবি)(?:টা)? ?(?:নাও|নিও|তোলো|তুলো|তুলে দাও|{_DOIT})")
_MUSIC = _R(r"(?:(?:একটা|একটু|কিছু|ekta|kichu) )(?P<bn>[\w\u0980-\u09ff ]{0,30}?(?:গান|সংগীত|সঙ্গীত|গজল|মিউজিক|নজরুলগীতি|লালনগীতি|gan|music)) (?:চালাও|বাজাও|ছাড়ো|শোনাও|দাও|chalao|bajao|charo|shonao)|(?:play|put on)(?: me)? (?:some|a|any|an) (?P<en>[\w -]{0,30}?(?:music|song|songs))")
_TERMINAL = _R(r"(?:run|execute|type) (?P<a>[a-z][\w./-]*(?: [-\w./=:@~]+){0,6}) (?:in|on) (?:the |a |my )?(?:terminal|konsole|shell)|(?:টার্মিনালে|terminal ?e) (?P<b>[a-z][\w./-]*(?: [-\w./=:@~]+){0,6}) (?:চালাও|রান করো|chalao|run koro)")
_KERNEL = _R(r"(?:(?:check|show|tell|what(?: is|'s)|which|get)(?: me)? )?(?:the |my |our )?(?:linux |system |os )*(?:kernel(?: version)?|(?:linux|os|system|windows) version)(?: (?:am i|do i|is|of|on)[\w ]{0,25})?|(?:আমার )?(?:কার্নেল|লিনাক্স|উইন্ডোজ|সিস্টেম)(?:ের)? ?(?:ভার্সন|সংস্করণ)(?:টা)? ?(?:কী|কি|কত|দেখাও|বলো)?")
_INSTALL = _R(rf"install (?:the |a )?(?P<a>[a-z][\w+.-]*(?: [\w+.-]+){{0,2}})|(?P<b>[\w\u0980-\u09ff+.-]+(?: [\w\u0980-\u09ff+.-]+){{0,2}}?)(?:টা)? (?:ইনস্টল|ইন্সটল|install) {_DOIT}")
_NOT_A_NAME = re.compile(_nfc(r"(?i)\b(?:it|this|that|one|again|something|anything|program|programs|app|apps|software|updates?|for|to|and|all)\b|^(?:এটা|ওটা|একটা|আবার|কিছু|প্রোগ্রাম|সফটওয়্যার)"))
_WROTE = r"(?:লেখো|লিখো|বলো|মেসেজ (?:দাও|পাঠাও|করো)|পাঠাও|জানাও|lekho|bolo|message dao|pathao)"
_MESSAGE = [
    re.compile(_nfc(rf"(?i)^\W*(?P<to>[\w\u0980-\u09ff .]{{2,30}}?)(?:কে|-?ke) (?:হোয়াটস ?অ্যাপে?|হোয়াটসএ্যাপে?|whats ?app(?:-?e|এ)?)(?: একটা)?(?: এ)? {_WROTE}[ :,-]+(?P<text>.{{2,400}})$")),
    re.compile(_nfc(rf"(?i)^\W*(?:হোয়াটস ?অ্যাপে?|whats ?app(?:-?e|এ)?) (?P<to>[\w\u0980-\u09ff .]{{2,30}}?)(?:কে|-?ke) {_WROTE}[ :,-]+(?P<text>.{{2,400}})$")),
    re.compile(r"(?i)^\W*(?:please )?(?:send|write)(?: a)? whats ?app(?: message)? to (?P<to>[\w\u0980-\u09ff .]{2,30}?)(?: ?[:,] ?| saying(?: that)? | that )(?P<text>.{2,400})$"),
    re.compile(r"(?i)^\W*(?:please )?whats ?app (?P<to>[\w\u0980-\u09ff.]{2,20}) (?:saying |that )(?P<text>.{2,400})$"),
]
_PEOPLE = re.compile(_nfc(r"(?i)^(?:him|her|them|everyone|all|তাকে|ওকে|ও|তা|সবাই|সবা)$"))
_SIDE = _R(r"(?P<a>[\w\u0980-\u09ff .]{2,28}?) (?:আর|এবং|ও|ar) (?P<b>[\w\u0980-\u09ff .]{2,28}?)(?:টা|কে|টাকে)? (?:পাশাপাশি|পাশা-পাশি|pashapashi|side by side)(?: (?:রাখো|দেখাও|করো|বসাও|খোলো|rakho|dekhao|koro))?")
_NAMES = {_nfc(k): v for k, v in {"ব্রেভ": "Brave", "ব্র্যাভ": "Brave", "ফাইল ম্যানেজার": "Dolphin", "ফাইলস": "Dolphin", "ডলফিন": "Dolphin", "টার্মিনাল": "Konsole", "কনসোল": "Konsole", "ফায়ারফক্স": "Firefox", "ক্রোম": "Chrome", "ক্যালকুলেটর": "KCalc", "কেট": "Kate", "ভিএলসি": "VLC", "স্পটিফাই": "Spotify", "জিম্প": "GIMP", "ভিএস কোড": "Code", "টেলিগ্রাম": "Telegram", "ডিসকর্ড": "Discord", "ওবিএস": "OBS"}.items()}
_FOLDERS = {"Downloads": r"downloads?|ডাউনলোডস?", "Documents": r"documents?|ডকুমেন্টস?", "Pictures": r"pictures?|পিকচারস?", "Videos": r"videos?|ভিডিওস?", "Music": r"music|মিউজিক", "Desktop": r"desktop|ডেস্কটপ"}
_IN = {folder: _R(rf"(?:what(?: is|'s| do i have) (?:in|inside)|list|show me what is in) (?:my |the )?(?:{name})(?: folder)?|(?:আমার )?(?:{name})(?:ে|এ|-এ)?(?: ?ফোল্ডারে?)? ?(?:কী কী|কি কি|কী|কি) (?:আছে|রাখা আছে)") for folder, name in _FOLDERS.items()}


_LOOK_UP = _R(
    r"(?:search|google|look up|find)(?: for)? (?P<a>.{2,90}?) (?:in|on|with|using) (?:my |the )?(?:browser|brave|chrome|firefox|google)"
    r"|(?:ব্রাউজারে|গুগলে|ব্রেভে|browser ?e|google ?e) (?P<b>.{2,90}?) (?:লিখে )?(?:সার্চ|খোঁজ|search) ?(?:করো|দাও|koro|dao)?|(?:ব্রাউজারে|গুগলে) (?:সার্চ করো|খোঁজো) (?P<c>.{2,90})"
)


_RAIN = _R(r"(?:will it|is it going to|does it look like it will) rain(?: (?P<d1>today|tomorrow|tonight))?(?: (?:in|at) (?P<t1>[a-z][a-z ]{2,24}?))?(?: (?P<d2>today|tomorrow|tonight))?|(?:(?P<d3>আজকে?|কালকে?|আগামীকাল) )?(?:কি )?(?:(?P<t2>[\u0980-\u09ff]{2,20}?)(?:তে|য়|ে) )?(?P<d4>আজকে?|কালকে?|আগামীকাল)? ?(?:কি )?বৃষ্টি (?:হবে|নামবে|আসবে)(?: কি(?: ?না)?)?")


_THIS = r"(?:(?:this|the|that|my|current|active|front|open) )*(?:window|program|app)"
_THIS_BN = r"(?:(?:এই|সামনের|এখনকার|খোলা) )?(?:উইন্ডো|জানালা|window)(?:টা|টাকে|ta)?"
_WINDOW = {
    "hide": _R(rf"(?:minimi[sz]e|hide) {_THIS}|{_THIS_BN} (?:মিনিমাইজ|minimize) {_DOIT}|{_THIS_BN} (?:নামাও|নামিয়ে (?:রাখো|দাও)|লুকাও)"),
    "maximise": _R(rf"(?:maximi[sz]e|enlarge) {_THIS}|make {_THIS} (?:full ?screen|bigger|large|as large as possible)|{_THIS_BN} (?:ম্যাক্সিমাইজ|বড়|maximize) {_DOIT}"),
}
_NEWS = _R(r"(?:(?:what(?: is|'s| are)|tell me|show me|give me|read(?: me)?|any) )?(?:the )?(?:latest |today'?s? |newest |current |breaking )*(?:news|headlines)(?: (?:today|now))?(?: (?:about|on|of|from|in) (?:the )?(?P<a>[\w\u0980-\u09ff -]{2,50}?))?(?: today| now)?|(?:আজকের |আজকে |সর্বশেষ |নতুন |তাজা |এখনকার )*(?:খবর|সংবাদ)(?:গুলো|টা)? ?(?:কী|কি|বলো|শোনাও|দেখাও|পড়ো|পড়ে শোনাও|জানাও)?|(?P<b>[\w\u0980-\u09ff ]{2,40}?)(?:ের|র|এর)? (?:আজকের |সর্বশেষ |নতুন |তাজা )*(?:খবর|সংবাদ)(?:গুলো|টা)? ?(?:কী|কি|বলো|শোনাও|দেখাও|জানাও)")


def _named(name: str) -> str:
    return _NAMES.get(_nfc(name.strip()), name.strip())


def match(text: str) -> Wish | None:
    whole = " ".join(_nfc(text).split())
    if len(whole) > 480:
        return None
    for rule in _MESSAGE:
        if (m := rule.match(whole)) and not _PEOPLE.match(m["to"].strip()):
            return "send_message", {"app": "whatsapp", "to": _named(m["to"]), "text": m["text"].strip(" “”\"")}, ("", "")
    said = " ".join(re.sub(r"[!?।,;“”\"]+|\.(?=\s|$)", " ", whole).split())
    if not said or len(said) > 120:
        return None
    for url, rule in _SITE.items():
        if rule.fullmatch(said):
            return "open_website", {"url": url}, ("খুলেছি।", "It is open.")
    if _SHOT.fullmatch(said):
        return "take_screenshot", {}, ("স্ক্রিনশট নিয়েছি, Pictures-এ আছে।", "The screenshot is taken; it is in Pictures.")
    if m := _LOOK_UP.fullmatch(said):
        return "search_in_browser", {"query": (m["a"] or m["b"] or m["c"]).strip()}, ("ব্রাউজারে খুঁজে সামনে রেখেছি।", "The results are in front of you, in your browser.")
    if m := _MUSIC.fullmatch(said):
        return "play_video", {"what": (m["bn"] or m["en"]).strip()}, ("চালাচ্ছি।", "Playing it.")
    if m := _TERMINAL.fullmatch(said):
        return "run_in_terminal", {"command": m["a"] or m["b"]}, ("", "")
    if _KERNEL.fullmatch(said):
        return "computer_info", {}, ("", "")
    if (m := _INSTALL.fullmatch(said)) and not _NOT_A_NAME.search(name := m["a"] or m["b"]):
        return "install_program", {"what": _named(name)}, ("", "")
    if m := _SIDE.fullmatch(said):
        return "arrange_windows", {"windows": f"{_named(m['a'])}; {_named(m['b'])}", "places": "left; right", "layout": "columns"}, ("", "")
    if m := _RAIN.fullmatch(said):
        when = " ".join(m[g] or "" for g in ("d1", "d2", "d3", "d4"))
        return "weather", {k: v for k, v in (("town", (m["t1"] or m["t2"] or "").strip()), ("day", "tomorrow" if re.search(_nfc(r"(?i)tomorrow|কাল|kal"), when) else "today")) if v}, ("", "")
    for action, rule in _WINDOW.items():
        if rule.fullmatch(said):
            return "window_control", {"action": action}, (("নামিয়ে রেখেছি।", "It is down.") if action == "hide" else ("বড় করেছি।", "It fills the screen."))
    if m := _NEWS.fullmatch(said):
        about = next((g.strip() for g in m.groupdict().values() if g), "")
        if not re.search(_nfc(r"(?i)\b(?:it|this|that|my|me|you|your)\b|আমার|তোমার|এটা|ওটা"), about):
            bengali = bool(re.search(r"[\u0980-\u09ff]", said))
            return "web_search", {"query": f"{about} খবর".strip() if bengali else f"{about} news".strip()}, ("", "")
    for folder, rule in _IN.items():
        if rule.fullmatch(said):
            return "list_folder", {"folder": folder}, ("", "")
    return None


def say(tool: str, result: Result, bengali: bool, values: dict[str, str], asked: str = "") -> str:
    """What stands in the folder, what the terminal answered: said out of the result itself."""
    if not result.ok:
        return ""
    if tool == "list_folder":
        names, where = [re.sub(r"^\d+\. ", "", i.split(" · ")[0]).rstrip("/").rsplit("/", 1)[-1].strip() for i in result.items if i.strip()], values.get("folder", "")
        if names in ([], ["Nothing found"]):
            return f"{where} খালি।" if bengali else f"{where} is empty."
        some, more = ", ".join(names[:5]), f"{len(names) - 5}{'+' if 'There are more.' in result.text else ''}" if len(names) > 5 else ""
        return f"{where}-এ আছে: {some}{f', আর আরও {more}টা' if more else ''}।" if bengali else f"In {where}: {some}{f', and {more} more' if more else ''}."
    if tool == "web_search" and result.title.startswith("Headlines"):
        rows = [i.rsplit(" · ", 1) for i in result.items[:4] if " · " in i]
        told = " ".join(f"{str(n).translate(str.maketrans('1234', '১২৩৪'))}. {title} ({paper.split(',')[0]})।" if bengali else f"{n}. {title} ({paper.split(',')[0]})." for n, (title, paper) in enumerate(rows, 1))
        return f"সবচেয়ে নতুন খবর: {told} কোনটা নিয়ে বিস্তারিত বলব?" if bengali else f"The newest: {told} Which one shall I tell you more about?"
    if tool == "computer_info" and _KERNEL.fullmatch(" ".join(re.sub(r"[?!।.]+", " ", _nfc(asked)).split())):
        rows = dict(i.split(": ", 1) for i in result.items if ": " in i)
        return f"সিস্টেম {rows.get('System', '?')}, কার্নেল {rows.get('Kernel', '?')}।" if bengali else f"The system is {rows.get('System', '?')}, the kernel {rows.get('Kernel', '?')}."
    if tool == "run_in_terminal" and result.items:
        if result.title in ("It waits for you", "It is running"):
            return ("টার্মিনালে চালিয়েছি, এখন ওখানে আপনার লেখার অপেক্ষা করছে।" if bengali else "It runs in the terminal and waits for you there.") if result.title == "It waits for you" else ("টার্মিনালে চলছে, এখনো শেষ হয়নি।" if bengali else "It is running in the terminal and has not ended yet.")
        if failed := re.search(r"It ended with error (-?\d+)", result.text):
            return f"চালিয়েছি, কিন্তু error {failed[1]} দিয়ে শেষ হয়েছে। টার্মিনালে লেখা আছে কেন।" if bengali else f"I ran it, and it ended with error {failed[1]}. The terminal says why."
        return "চালিয়েছি, ঠিকঠাক শেষ হয়েছে। টার্মিনালে দেখুন।" if bengali else "It ran and ended well. See the terminal."
    if tool == "install_program" and result.items:
        name = result.items[0]
        return (f"{name} আগে থেকেই আছে, নতুন করে কিছু ইনস্টল করিনি। খুলব?" if bengali else f"{name} is here already, so nothing was installed. Shall I open it?") if result.title == "Already there" else (f"{name} ইনস্টল হয়েছে।" if bengali else f"{name} is installed.") if "is installed;" in result.text else ""
    if tool == "send_message":
        return f"{values.get('to', '')}-কে পাঠিয়েছি।" if bengali else f"It is sent to {values.get('to', '')}."
    return ""
