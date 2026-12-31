"""Jinn knows its own rooms: every view, page and switch of its window by name, in three ways of speaking.

"Go to the bench", "মাইন্ডে যাও", "space ta kholo", "go home", "turn your eyes off". What he says as a
whole sentence is carried out at once, without a model; inside a longer request the brain has the same
two tools. The page does what "show" tells it (ui/app.js, visit).
"""

from __future__ import annotations

import asyncio
import re
import unicodedata

from .settings import SETTINGS
from .space import _PICTURES
from .tools import TOOLS, Files, Result, Tool, ToolError, card

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731

# place: its names, what Jinn says when it is open (Bangla, English), what it is for (told to the brain)
ROOMS: dict[str, tuple[str, str, str, str]] = {
    "home": (r"home(?: ?screen| ?page)?|main (?:screen|page|room|view)|(?:the )?orb|start(?: screen| page)?|room|front page|হোম(?: ?স্ক্রি?ন| ?পেজ)?|হোমে|হোম ?পেজে|শুরুতে|আগের জায়গায়|মেইন (?:স্ক্রি?নে?|পেজে?)", "এই যে, হোমে ফিরলাম।", "Home again.", "the Orb alone, nothing else open"),
    "space": (r"space|(?:my |your )?(?:folders?|files) (?:map|view|room)|city|স্পেস(?:টা|ে|-এ)?|আমার স্পেস(?:টা|ে|-এ)?", "এটা আপনার স্পেস। ফোল্ডার আর খোলা উইন্ডো।", "Your space: folders and open windows.", "his folders as houses on water, and his open windows"),
    "plans": (r"(?:my |the |all my )?(?:plans?|planner|to-?do (?:place|room|space)|task (?:space|room|place))|(?:আমার )?(?:পরিকল্পনা|প্ল্যান|কাজের (?:জায়গা|ঘাট|স্পেস))(?:টা|গুলো|য়|তে|ে)?", "এই যে আপনার পরিকল্পনা, ধরন অনুযায়ী আলাদা।", "Your plans, each kind in its own place.", "his timers, alarms, reminders and tasks as lanterns, each kind on its own raft; there he changes them"),
    "learn": (r"(?:the |your |my )?(?:learning (?:room|page)|learn(?:ing)?|class ?room|study room)|(?:শেখার|পড়ার) ?(?:ঘর|রুম|পাতা|পেজ)(?:টা|ে)?", "এই যে শেখার পাতা।", "Here is the learning page.", "his lessons, what is due to be repeated, and what to learn next"),
    "desk": (r"(?:the |your |my )?(?:desk|chats|chat (?:window|room|app|mode|page|view|interface)|chat)|(?:claude|chat ?gpt) (?:mode|view|interface)|(?:চ্যাট|চ্যাটের) ?(?:ঘর|রুম|উইন্ডো|জানালা|পেজ)?(?:টা|ে)?|(?:চ্যাট|ডেস্ক)(?:টা|ে)?", "এই যে ডেস্ক।", "Here is the desk.", "the plain window with all chats and every place of Jinn beside them"),
    "mind": (r"(?:your )?(?:mind|brain|knowledge|notes|head|judge(?: page| room)?)|মাইন্ড(?:টা|ে|-এ)?|ব্রেই?ন(?:টা|ে|-এ)?|(?:তোমার )?(?:মাথা(?:টা|য়)?|মন(?:টা|ে)?)|জাজ(?:ের পেজে?)?", "এটা আমার মাইন্ড। বাঁয়ে আপনার বিচারের অপেক্ষায় থাকা প্রশ্নগুলো।", "My mind. On the left are the questions that wait for you.", "what Jinn knows, the questions he judges, what the models teach each other"),
    "bench": (r"(?:work ?)?bench|(?:the |a )?(?:bent|benz|bends?|banch|bunch|bain|vench|bains|bands?|bank|beanch|benches)|work ?shop|(?:3d|three d) (?:view|room|table|place)|(?:ওয়ার্ক ?)?বেঞ্চ(?:টা|ে|-এ)?|ওয়ার্কশপ(?:ে|টা)?", "এই যে ওয়ার্কবেঞ্চ।", "The workbench.", "3D things that can be taken apart by hand"),
    "talk": (r"(?:the |our )?(?:conversation|talk|history|messages)(?: page| panel| window)?|chat panel|কথোপকথন(?:টা)?|আলাপ(?:টা)?|কনভারসেশন(?:টা|ের প্যানেল)?|কথাবার্তা(?:টা|র প্যানেল)?", "কথাবার্তা বাঁয়ে খুলেছি।", "The conversation is on the left.", "everything that was said"),
    "terminal": (r"(?:your |the )?(?:inner |own )?terminal(?: panel)?|command line|টার্মিনাল(?:টা|ে)?", "টার্মিনাল খুলেছি।", "The terminal.", "commands that he types himself"),
    "report": (r"(?:the |your )?(?:learning |progress )?report|রিপোর্ট(?:টা|ে)?", "এই যে রিপোর্ট।", "Here is the report.", "what Jinn learned, day by day"),
    "manual": (r"(?:the |your )?(?:manual|help(?: page)?|guide|instructions?)|ম্যানুয়াল(?:টা|ে)?|হেল্প(?:টা)?|গাইড(?:টা)?", "এই যে ম্যানুয়াল।", "Here is the manual.", "how everything is used"),
    "settings": (r"(?:the |your )?settings?|options|preferences|সেটিংস?(?:টা|ে|-এ)?", "সেটিংস খুলেছি।", "The settings.", "all switches"),
    "models": (r"(?:the )?(?:models?|downloads?) (?:page|set ?up|settings?|list)|model downloads?|মডেল(?:ের)? (?:পেজ|সেটিংস?|লিস্ট|ডাউনলোড)(?:ে|টা)?", "মডেলের পেজ খুলেছি।", "The models: what is there, and what can be downloaded.", "local models and parts, with download buttons"),
    "voice": (r"voice settings?|ভয়েস সেটিংস?(?:টা|ে)?", "ভয়েসের সেটিংস।", "The voice settings.", "which voice speaks"),
    "words": (r"(?:my |own )words(?: list| page)?|word list|(?:আমার )?শব্দের (?:লিস্ট|তালিকা|পেজ)(?:ে|টা)?", "আপনার শব্দগুলো।", "Your own words.", "words he taught: when he says this he means that"),
    "hands": (r"(?:teach me |learn |practi[sc]e )?(?:the |my )?(?:hand )?(?:signs?|gestures?)(?: list| page| guide| lessons?| teacher| manual)?|hand (?:lessons?|teacher|guide|manual)|(?:hand )?(?:gestures?|signs?|hand)(?: control)? (?:training|practice|trainer)(?: (?:section|page))?(?: (?:shuru|chalu) (?:koro|kor|koren))?|হাতের (?:ইশারা|জেসচার)(?:র)? ?(?:ট্রেনিং|শেখাও|শিখাও|শিখব|শিখবো)|হাতের (?:ইশারার )?(?:লিস্ট|গাইড|ম্যানুয়াল|শিক্ষা|পাঠ|ট্রেনিং)(?:ে|টা)?|(?:ইশারা|জেসচার) (?:শেখাও|শিখাও|শিখব|শিখবো)", "হাতের ইশারা এক এক করে শেখাচ্ছি।", "I teach you the signs of the hand, one after the other.", "teaches hand signs live in front of the camera"),
    "face": (r"(?:my )?face (?:teaching|lessons?|setup|set up|learning|page)|(?:learn|teach you) my face|আমার (?:ফেস|মুখ|চেহারা)(?:টা)? (?:শেখো|চেনো|চিনে নাও|চিনে রাখো|শিখে নাও)", "ক্যামেরায় নিজেকে দেখুন, আমি বলে দিচ্ছি।", "Look at yourself in the picture, I tell you what to do.", "learns his face, with a picture so that he can place himself"),
    "web": (r"(?:the |your )?(?:web|internet|browser)(?: page| room| view| window)?|(?:ইন্টারনেট|ব্রাউজার|ওয়েব)(?:টা|ে)?", "ব্রাউজার আমার ভেতরেই খুলেছি।", "The web, here inside.", "a browser inside Jinn's own window"),
    "calendar": (r"(?:the |my )?(?:calendar|timer|clock)|ক্যালেন্ডার(?:টা)?|টাইমার(?:টা)?|ঘড়ি(?:টা)?", "এই যে ক্যালেন্ডার।", "The calendar.", "days and a timer"),
    "tray": (r"(?:the |your |all (?:the |your )?)?(?:tray|views?(?: (?:tray|menu))?|(?:main |view )?menu)|(?:ট্রে|মেনু|ভিউজ|ভিউস|ভিউজের মেনু)(?:টা)?", "এই যে ভিউজ, এখান থেকে সব খোলা যায়।", "Here are the Views. Everything opens from here.", "the Views menu at the bottom left: Space, Mind, Plans, Bench, Web and Work, and below them Report, Manual, Trees, Log and Terminal"),
    "small": (r"(?:the |a )?(?:small|mini|little) (?:bar|window|mode|size|one)|(?:a )?small|(?:be|become|make yourself|get) small|ছোট (?:বার|উইন্ডো|মোড)(?:ে|টা)?|ছোট (?:হও|হয়ে যাও|হয়ে থাকো)", "ছোট হয়ে গেলাম।", "I am the small bar now.", "only a small bar over his other programs"),
    "outside": (r"(?:my |the )?(?:own )?(?:desktop|main screen|outside)(?: of (?:you|jinn))?|out(?: of (?:you|jinn|here|your (?:window|screen|interface)|jinn'?s? (?:window|screen|interface)))?|(?:জিনের |তোমার )?(?:স্ক্রি?নের |ইন্টারফেসের |ভেতর থেকে )?বাইরে|(?:আমার )?(?:মেইন |মেন )?ডেস্কটপ(?:ে|টা)?", "বাইরে এলাম। এখন আপনার ডেস্কটপে কাজ করব।", "I am outside now. We work on your desktop.", "you become the small bar and work with him on his own desktop, outside your window"),
    "away": (r"(?:to )?(?:the )?task ?bar|minimi[sz]ed?(?: mode)?|away|টাস্ক ?বারে", "টাস্কবারে নেমে গেলাম। ডাকলেই আসব।", "I am down in the taskbar. Call me and I come.", "your window goes down into the taskbar, as minimise does"),
}
# What lies in the Views menu and is no room of its own. Said by name it is opened too (31 Dec 2026: “there is no work view”, while the word Work stood on the screen).
TILES: dict[str, tuple[str, str, str, str]] = {
    "work": (r"work(?: (?:menu|room|tools))?|ওয়ার্ক(?:টা|ে)?|কাজের (?:ঘর|মেনু)(?:ে|টা)?", "এই যে ওয়ার্ক: Edith, LU আর রিসার্চ।", "Work: Edith, LU and Research.", "the page Work of the Views menu: Edith, LU, Research"),
    "code": (r"edith|এডিথ|ইডিথ", "Edith-এর ঘর।", "Edith's room.", "Edith, the coding agent"),
    "lu": (r"lu|এলইউ|এল ইউ|লু", "LU-এর ঘর।", "LU's room.", "LU, which works alone in the background"),
    "research": (r"research|রিসার্চ|গবেষণা", "রিসার্চ।", "Research.", "questions answered with sources"),
    "trees": (r"trees?|ট্রি|গাছ", "ট্রি।", "The trees.", "ideas as branches"),
    "log": (r"log|লগ", "লগ।", "The log.", "what went right and wrong"),
}
_KIND = r"(?:(?: or)? (?:views?|pages?|menu|buttons?|options?|icons?|tiles?|tab|section|apps?|application|panel|screen|room|part|বাটন|বোতাম|অপশন|আইকন|মেনু|পেজ)(?:টা|টি|ে|এ|টায়|টাতে)?)*"
_WHERE_ = r"(?: (?:visible|shown|written|that is|which is))*(?: (?:in|inside|within|on|at|of|from)(?: (?:the|your|my))?(?: (?:jinn'?s?(?: (?:app|window|screen|application|interface|folder))?|window|screen|app|menu|views?(?: menu)?|tray|display|(?:bottom|lower) left(?: (?:corner|side|tray))?|interface|bottom|left))+)*(?: in)?"
_GO = r"(?:open(?: up)?|show(?: me)?|go to|go into|navigate to|switch to|take me to|bring up|move to|enter|visit|view|launch)"
_PRESS = r"(?:click|press|tap|hit|select|choose|push)(?: (?:on|the))*"
_PRESS_BN = r"(?:ক্লিক|চাপ|প্রেস|ট্যাপ|সিলেক্ট|click|press|tap)(?: ?(?:করো|কর|করুন|দাও|দেও|দিও|koro|dao))?"
_OWN_ONLY = {"space", "plans", "mind", "bench", "tray", "work"}  # words for a thing of Jinn's; “home”, “web” or “settings” can stand on every page


def place_of(name: str) -> str:
    """The view of Jinn's own window that goes by this name, however it is called round it; empty when there is none."""
    said = re.sub(r"\s+", " ", re.sub(r"[“”\"'.?!।,]", " ", _nfc(name).lower())).strip()
    said = re.sub(r"^(?:the|your|my|jinn'?s?) ", "", re.sub(_nfc(rf"{_KIND}{_WHERE_}$"), "", said).strip() or said)
    return next((n for n, (names, *_) in (ROOMS | TILES).items() if n not in ("small", "outside", "away") and re.fullmatch(_nfc(names), said)), "")


def _own(said: str) -> str:
    """“Click the Views button and navigate to the space view”: one place, or the last of two, or nothing."""
    from .onscreen import STATE

    said = re.sub(r" to see (?:what|its|the contents?).*$", "", said)
    parts, where = re.split(r" (?:and then|and|then) ", said), ""
    if len(parts) == 1 and re.fullmatch(_nfc(rf"(?:{_IN}(?:{TILES['work'][0]})|(?:{TILES['work'][0]}){_IN_BN})"), said):
        return "work"
    for part in parts:
        en = re.fullmatch(_nfc(rf"(?:(?P<go>{_GO})|(?P<press>{_PRESS}))(?: (?:the|your|my|jinn'?s?))* (?P<name>[\w' ]{{2,24}}?)(?P<kind>{_KIND}(?: folder)?)(?P<at>{_WHERE_})"), part)
        bn = None if en else re.fullmatch(_nfc(rf"(?:(?:তোমার|জিনের|এখন|ওই|এই) )*(?P<name>[\w\u0980-\u09ff ]{{2,24}}?)(?:টা|তে|এ|ে|-এ)?(?P<kind>{_KIND}) {_PRESS_BN}"), part)
        found = en or bn
        name = place_of(found["name"]) if found else ""
        if not name:
            return ""
        presses, mine = bool(bn or en and en["press"]), "jinn" in part or "জিন" in part
        if "folder" in found["kind"] and name != "tray":  # “the Views folder” is no folder of his, “the web folder” may be one
            return ""
        if not mine and (presses and name not in _OWN_ONLY or name in ("home", "web", "settings", "log", "trees", "code", "research") and not re.search(r"\bview\b", found["kind"])):
            return ""  # that word stands in other programs too
        if presses and not mine and (STATE["hidden"] or STATE.get("away")):  # he works in another program now
            return ""
        where = name
    return where


_IN = r"(?:(?:please|now|just|jinn|can you|could you) )*(?:(?:go|come|move|switch|jump|get|take me|bring me|let me go)(?: back)?(?: in)?(?: ?to)?|open(?: up)?|show(?: me)?|start|see|display|visit)(?: (?:your|my|the|our))? "
_IN_BN = r"(?: ?(?:এ|তে|এর ভেতরে|এর মধ্যে))? ?(?:যাও|চলো|চল|খোলো|খুলো|খোল|খুলে দাও|দেখাও|দেখি|ওপেন করো|ওপেন কর|open করো|নিয়ে যাও|নিয়ে চলো|আসো|ফিরে (?:যাও|আসো|চলো)|ফিরো|চালু করো)"
_OUT = r"(?:close|leave|hide|exit|quit|shut)(?: (?:your|my|the|this))? "
_OUT_BN = r" ?(?:বন্ধ করো|বন্ধ কর|বন্ধ করে দাও|লুকাও|ক্লোজ করো|close করো|সরাও|থেকে বের হও)"
_TEACH = re.compile(_nfc(r"(?:please |can you )*(?:teach|show|train|help) me (?:the |how to use |how to do |with )?(?:the |my )?(?:hands?|hand (?:signs?|gestures?|control)|gestures?|signs?)(?: gestures?| signs?)?(?: live)?"))
_RULES = [
    (name, re.compile(_nfc(rf"(?:{_IN}(?:{names})(?: (?:page|view|panel|screen|room))?(?: again| now| please)?|(?:আমাকে |আমার |তোমার |জিন |এখন |চলো )*(?:{names})(?:-?(?:টা|তে|এ|ে))?{_IN_BN}|(?:{names}))")), re.compile(_nfc(rf"(?:{_OUT}(?:{names})(?: (?:page|view|panel|screen))?|(?:{names})(?:-?(?:টা|এ|ে))?{_OUT_BN})")))
    for name, (names, *_) in ROOMS.items()
]
_ALONE_NOT = {"small", "outside", "away", "calendar", "web", "models", "face"}  # "small" or "clock" by itself says too little
_MINIMISE = re.compile(_nfc(r"(?:please |now )*(?:minimi[sz]e|put (?:down|away)|hide) (?:yourself|jinn(?:'?s? (?:window|screen))?|gene|your(?: own)? window)(?: now| please)?|(?:please )?go (?:down )?(?:in)?to (?:the )?task ?bar|(?:জিন(?:কে|ের উইন্ডো)?|নিজেকে|তুমি)(?:টা)? ?(?:মিনিমাইজ|minimi[sz]e|লুকাও|লুকিয়ে|নামিয়ে)(?: ?(?:করো|কর|হও|হয়ে যাও|দাও|রাখো|ফেলো))*"))
_COME = re.compile(_nfc(r"(?:come|get) (?:back )?(?:in|inside|back)(?:to (?:your|jinn'?s?) (?:window|screen))?|(?:open|show|bring) (?:yourself|jinn(?:'?s? (?:window|screen|interface))?)(?: (?:up|back|to the front))?|জিন(?:ের)? (?:ভেতরে|ভিতরে) (?:আসো|যাও|চলো)|ভেতরে (?:আসো|যাও|চলো)|জিন(?:ের স্ক্রি?ন|ের উইন্ডো)?(?:টা)? (?:খোলো|দেখাও|সামনে আনো)"))
_BACK = re.compile(_nfc(r"(?:go )?back (?:to )?(?:home|the orb)|(?:close|hide|clear) everything|সব (?:বন্ধ|ক্লোজ) করো|(?:এখান থেকে )?বের হও"))
_NOT_FOLDER = re.compile(_nfc(r"folder|ফোল্ডার|files|ফাইল"))

_SENSES = {
    "eyes": (r"(?:your |the |my )?(?:eyes?|screen (?:reading|eyes?|vision)|vision)|(?:তোমার )?(?:চোখ|আই|আইজ)(?:টা|গুলো|দুটো)?", ("চোখ খুলেছি। এখন আপনার স্ক্রিন পড়তে পারি।", "My eyes are open. I read the window you work in."), ("চোখ বন্ধ। স্ক্রিন আর দেখছি না।", "My eyes are closed. I do not look at your screen.")),
}
_ON = r"(?:turn|switch) on|open|start|enable|use"
_OFF = r"(?:turn|switch) (?:off|of)|close|stop|disable|shut"
_ON_BN, _OFF_BN = r"খোলো|খুলো|চালু করো|চালু কর|অন করো|অন কর|মেলো", r"বন্ধ করো|বন্ধ কর|অফ করো|অফ কর|বোজো"


def sent_away(said: str) -> bool:
    """“Minimise Jinn”: asked with his whole words, because the name is left out of a plain sentence."""
    return bool(_MINIMISE.fullmatch(re.sub(r"[-–.!?।,]", " ", _nfc(said).lower()).strip()))


def match(said: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    """The plain sentence (commands.plain) as one of these two tools, or None."""
    said = re.sub(r"[-–]", " ", said)
    if _MINIMISE.fullmatch(said):
        return "visit", {"place": "away"}, ROOMS["away"][1:3]
    if _COME.fullmatch(said):
        return "visit", {"place": "home"}, ("ভেতরে এলাম।", "I am back inside.")
    if _BACK.fullmatch(said):
        return "visit", {"place": "home"}, ROOMS["home"][1:3]
    for name, (names, on, off) in _SENSES.items():
        for words, words_bn, state, done in ((_ON, _ON_BN, "on", on), (_OFF, _OFF_BN, "off", off)):
            if re.fullmatch(_nfc(rf"(?:{words}) (?:{names})|(?:turn|switch) (?:{names}) {'off?' if state == 'off' else 'on'}|(?:{names}) (?:{state}|{words_bn})"), said):
                return "eyes_control", {"state": state}, done
            # "Screen on", "see on", "স্ক্রিন অন": his short words for the same eyes (28 Dec 2026).
            if re.fullmatch(_nfc(rf"(?:(?:turn|switch) )?(?:the |my |your )?(?:screen|see|sea|sight|look|স্ক্রি?ন|স্ক্রীন|সি|দেখা)(?:টা)? (?:{state}{'|of' if state == 'off' else ''}|{'অন|চালু' if state == 'on' else 'অফ|বন্ধ'})(?: ?(?:করো|কর|দাও))?|(?:turn|switch) {state} (?:the |my )?(?:screen|sight)|(?:চোখ|আই) {'অন|চোখ চালু' if state == 'on' else 'অফ'}"), said):
                return "eyes_control", {"state": state}, done
    if found := _LIVE.fullmatch(said):
        off = any(x and x.startswith(("of", "stop", "close", _nfc("অফ"), _nfc("বন্ধ"))) for x in found.groups())
        return "live_talk", {"state": "off" if off else "on"}, ("লাইভ বন্ধ। আপনার গলা এখন ল্যাপটপেই থাকে।", "Live is off.") if off else ("লাইভ চালু। এখন সাথে সাথে কথা বলব। আপনার গলা এতে Google-এ যায়।", "Live is on. Your voice goes to Google while it is on.")
    if own := _own(said):
        return "visit", {"place": own}, (ROOMS | TILES)[own][1:3]
    if _TEACH.fullmatch(said):
        return "visit", {"place": "hands"}, ROOMS["hands"][1:3]
    if _NOT_FOLDER.search(said) and not re.search(_nfc(r"space|স্পেস"), said):
        return None
    for name, goes, leaves in _RULES:
        if leaves.fullmatch(said):
            return "visit", {"place": f"close {name}"}, ("ঠিক আছে।", "Closed.")
        if goes.fullmatch(said) and not (name in _ALONE_NOT and re.fullmatch(_nfc(ROOMS[name][0]), said)):
            return "visit", {"place": name}, ROOMS[name][1:3]
    return None


def visit(files: Files, place: str) -> Result:
    said, _, part = place.strip().partition(":")
    said, part = said.strip().lower(), part.strip()
    closes = bool(re.match(r"close|leave|hide", said))
    said = re.sub(r"^(?:close|leave|hide|open|go to|show)\s+", "", said)
    name = said if said in ROOMS or said in TILES else next((n for n, (names, *_) in ROOMS.items() if re.fullmatch(_nfc(names), _nfc(said))), "") or place_of(said)
    if not name:
        raise ToolError(f"There is no such place. Say one of: {', '.join([*ROOMS, *TILES])}")
    return Result(f"{'Closed' if closes else 'Opened'} “{name}” in Jinn's own window: {(ROOMS | TILES)[name][3]}. He sees it.", title="Closed" if closes else "Here it is", items=[name], show={"visit": name, "close": closes, **({"section": part} if part and not closes else {})})


async def eyes_control(files: Files, state: str = "on") -> Result:
    """async, because the eyes live in the server's own loop: called from a thread they could not be opened (28 Dec 2026)."""
    from .eyes import EYES

    on = state.strip().lower() not in ("off", "stop", "no", "close", "closed", "false")
    SETTINGS.set("eyes", on)
    EYES.follow()
    return Result("Your eyes are on: you see the window he works in." if on else "Your eyes are off: you do not look at his screen.", title="Eyes on" if on else "Eyes off", show={"eyes": on})


def live_talk(files: Files, state: str = "on") -> Result:
    """Talking through Gemini Live: said aloud, because it is what makes a talk quick."""
    on = state.strip().lower() not in ("off", "stop", "no", "close", "false")
    if on:
        from . import gemini

        if not gemini.key():
            raise ToolError("Live needs a free Gemini key first: Settings, Your AI, Google Gemini")
    SETTINGS.set("live", on)
    said = "Live is on: from now on you talk through Google's Gemini Live, his voice goes there while it is on." if on else "Live is off: his voice stays on this computer."
    return Result(said, title="Live on" if on else "Live off", show={"live": on})


_LIVE = re.compile(_nfc(r"(?:(?:turn|switch) (on|off|of) (?:the )?live(?: (?:mode|talk|voice))?|(?:turn |switch )?live(?: (?:mode|talk|voice))? (on|off|of)|(?:start|open) live(?: (?:mode|talk))?|(stop|close) live(?: (?:mode|talk))?|(?:লাইভ|live)(?: ?মোড)?(?:টা)? (?:(অন|চালু|on)|(অফ|বন্ধ|off))(?: ?(?:করো|কর|দাও|হও))?)"))


async def show_pictures(files: Files, folder: str = "Pictures") -> Result:
    """The pictures and films of one folder, one after the other, large."""
    path = files.path(folder or "Pictures")
    if not path.is_dir() and folder and files.path("Pictures").is_dir():
        path = files._nearly(files.path("Pictures") / folder)
    if not path.is_dir():
        raise ToolError("That is not a folder")

    def look() -> list:
        kinds = _PICTURES | {".mp4", ".webm", ".mkv", ".mov"}
        return sorted((p for p in path.iterdir() if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in kinds), key=lambda p: -p.stat().st_mtime)[:400]

    found = await asyncio.to_thread(look)
    if not found:
        raise ToolError(f"There are no pictures in {files.show(path)}")
    text = f"{len(found)} pictures lie one after the other in front of him, the newest first. He goes on with “next”, a swipe of his open hand or the arrow keys. Do not describe or list them."
    return Result(text, text, "Pictures", [files.show(path)], show={"gallery": [card(files, p) for p in found]})


_ONE_BY_ONE = re.compile(_nfc(r"one by one|one after (?:the other|another)|one at a time|slide ?show|একটা একটা|এক এক|একটার পর একটা|একে একে|ওয়ান বাই ওয়ান|ekta ekta|ek ek"))
_LOOKS = re.compile(_nfc(r"\b(?:show|play|go through|flip|browse|see|view|open|look)\b|দেখাও|দেখি|দেখব|দেখতে|চালাও|dekhao|dekhi"))
_PICTURE_WORDS = [
    ("Pictures/Screenshots", r"screen ?shots?|স্ক্রি?ন ?শট"), ("Pictures/Wallpapers", r"wall ?papers?|ওয়ালপেপার"), ("Downloads", r"downloads?\b.{0,20}(?:pictures?|photos?|images?)|ডাউনলোড.{0,20}(?:ছবি|ফটো)"),
    ("Pictures", r"\b(?:pictures?|photos?|images?)\b|ছবি|ফটো|পিকচার|chobi"),
]


def pictures_wanted(said: str) -> str | None:
    """“Go to pictures, screenshots, and show me them one by one”: the folder, or None."""
    if len(said.split()) > 18 or not _ONE_BY_ONE.search(said) or not _LOOKS.search(said):
        return None
    return next((folder for folder, words in _PICTURE_WORDS if re.search(_nfc(words), said)), None)


for tool in (
    Tool("visit", "Go to, open or close a part of Jinn's own window: " + "; ".join(f"{name} ({about[3]})" for name, about in (ROOMS | TILES).items()) + ". These are parts of Jinn itself, never folders of his and never websites", {"place": f"one of {', '.join([*ROOMS, *TILES])}; with “close” before it to close that part"}, visit, "Going there"),
    Tool("eyes_control", "Turn your own eyes on or off: whether you read his screen", {"state": "on or off"}, eyes_control, "Eyes"),
    Tool("live_talk", "Turn talking through Gemini Live on or off: quick talk, but his voice goes to Google", {"state": "on or off"}, live_talk, "Live"),
    Tool("show_pictures", "Show the pictures of a folder one by one, large, in front of him", {"folder": "folder under home, for example Pictures/Screenshots"}, show_pictures, "Laying out the pictures"),
    Tool("picture_to_3d", "He wants a 3D thing made from a picture or photo: opens the place where he picks the picture and how it is built", {"file": "the picture, for example file 2, if he named one (optional)"}, lambda files, file="": Result("The place for that is open on the workbench. He picks the picture and the way himself.", title="From a picture", show={"sculpt": card(files, files.path(file)) if file.strip() else True}), "From a picture to a thing"),
):  # fmt: skip
    TOOLS[tool.name] = tool
