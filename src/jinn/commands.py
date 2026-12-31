"""Short commands that need no model: "scroll down", "next short", "refresh the page".

The idea, that a whole and exact command runs at once on the laptop while everything else
goes to a model, comes from OpenSky (app/commands.js, shortcuts.js and phrases.json,
MIT licence, see LICENSES/opensky.txt). As there, only a complete sentence counts. A command
inside a longer request is never picked out, because the rest of it could mean the opposite.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


@dataclass
class Quick:
    tool: str
    values: dict[str, str] = field(default_factory=dict)
    done: tuple[str, str] = ("", "")  # what to say afterwards, in Bengali and in English; empty: nothing


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


# Politeness, his name for Jinn and the small words around a command.
_BEFORE = re.compile(
    _nfc(
        r"^(?:(?:i ?a?m asking you(?: to| for)?|i (?:just )?(?:said|told you)(?: to)?|i am telling you(?: to)?|hey|hi|ok|okay|okey|alright|then|and|now|so|good|please|just|again|jinn|jin|jean|gene|can you|could you|will you|you should|i want you to|i want to|let's|"
        r"আচ্ছা|ওকে|ঠিক আছে|এখন|তাহলে|দেন|এবার|তারপর|জিন|প্লিজ|একটু|আবার|তুমি) )+"
    )
)
_AFTER = re.compile(_nfc(r"(?: (?:please|now|again|for me|then|okay|ok|jinn|একটু|প্লিজ|তো|এখন|আবার|দেখি))+$"))

# What the ears write instead of "short" and "reel" was seen in his own recordings.
_SHORT = r"(?:shorts?|shots?|short videos?|reels?|rails?|real|videos?|one)"
_SHORT_BN = r"(?:শর্টস?|শট|রিলস?|রিল|ভিডিও|short|shorts|reel|video)"
_DO_BN = r"(?: ?(?:করো|কর|করেন|করুন|দাও|দেন|দিন|দেখাও|চালাও|আনো|যাও|নাও))?"
_PC = r"(?:my |the |this )?(?:pc|laptop|computer|machine|system)"
_PC_BN = r"(?:আমার )?(?:পিসি|ল্যাপটপ|কম্পিউটার|মেশিন|pc|laptop|computer)(?:টা|টাকে|কে)?"

_GO = {  # browser_go: action -> phrases
    "next_short": [
        rf"(?:(?:scroll|swipe|go|move|skip)(?: up| down)? )?(?:to )?(?:the )?next {_SHORT}", rf"(?:show|play|open|give)(?: me)? (?:the )?next {_SHORT}", "swipe up", "swap up", "sweep up",
        rf"(?:পরের|নেক্সট|next) {_SHORT_BN}(?:টা|ে|এ)?{_DO_BN}", rf"(?:সোয়াইপ|swipe) (?:আপ|up){_DO_BN}",
    ],
    "previous_short": [
        rf"(?:(?:scroll|swipe|go|move)(?: up| down| back)? )?(?:to )?(?:the )?(?:previous|last|earlier) {_SHORT}", rf"(?:show|play|open|give)(?: me)? (?:the )?previous {_SHORT}", "swipe down", "swap down",
        rf"(?:আগের|previous) {_SHORT_BN}(?:টা|ে|এ)?{_DO_BN}", rf"(?:সোয়াইপ|swipe) (?:ডাউন|down){_DO_BN}",
    ],
    "refresh": [r"(?:refresh|reload)(?: (?:the|this|that))?(?: (?:page|website|site|tab|browser|video|it))?", rf"(?:পেজ|পেইজ|page|ওয়েবসাইট|ট্যাব)?(?:টা)? ?(?:রিফ্রেশ|রিলোড|refresh|reload){_DO_BN}"],
    "back": [r"go b[ae]c?k(?: (?:to )?(?:the )?(?:previous|last) page)?", r"previous page", rf"(?:আগের (?:পেজে|পেইজে|page-?এ)|পেছনে|পিছনে|ব্যাকে?){_DO_BN}"],
    "forward": [r"go forward", r"next page"],
    "top": [r"(?:scroll|go) (?:up )?to the (?:very )?top(?: of the page)?", rf"(?:একদম|সবার) (?:উপরে|ওপরে|উপরে){_DO_BN}"],
    "bottom": [r"(?:scroll|go) (?:down )?to the (?:very )?(?:bottom|end)(?: of the page)?", rf"(?:একদম|সবার) (?:নিচে|নীচে|শেষে){_DO_BN}"],
    "new_tab": [r"(?:open (?:up )?)?(?:a |another )?new tab", r"(?:নতুন|new) (?:ট্যাব|tab)(?: (?:খোলো|খুলো|ওপেন করো|নাও))?"],
    "close_tab": [r"close (?:the |this |that )?tab", rf"(?:এই )?(?:ট্যাব|tab)(?:টা)? (?:বন্ধ|ক্লোজ|close){_DO_BN}"],
    "full_screen": [r"(?:make (?:it|the video|this) )?full ?screen(?: (?:it|mode|the video))?", r"go full ?screen", rf"(?:ফুল ?স্ক্রি?ন|full ?screen){_DO_BN}"],
    "exit_full_screen": [r"(?:exit|leave|close|stop) (?:the )?full ?screen(?: mode)?"],
}
_SCROLL = {
    "down": [r"(?:keep )?scroll(?:ing)?(?: down)?(?: (?:a (?:little|bit)|more|some more))*(?: on (?:the|this) (?:page|search results?))?(?: smoothly)?", rf"(?:নিচে|নীচে|নিচের দিকে) (?:স্ক্রল|scroll|নামো|নামাও){_DO_BN}", rf"(?:স্ক্রল|scroll)(?: (?:ডাউন|down))?{_DO_BN}"],
    "up": [r"(?:keep )?scroll(?:ing)? up(?: (?:a (?:little|bit)|more|some more))*", rf"(?:উপরে|ওপরে|উপরের দিকে) (?:স্ক্রল|scroll|ওঠো|ওঠাও){_DO_BN}", rf"(?:স্ক্রল|scroll) (?:আপ|up){_DO_BN}"],
}
_MEDIA = {
    "pause": [r"(?:pause|stop)(?: (?:it|the|this))?(?: (?:song|music|video|playback))", "pause", "pause it", r"(?:গান|ভিডিও|মিউজিক)(?:টা)? (?:থামাও|বন্ধ করো|থামান|পজ করো|pause করো)"],
    "play": [r"(?:play|resume|continue)(?: (?:it|the|this))?(?: (?:song|music|video|playback))?", "play it", r"(?:গান|ভিডিও|মিউজিক)(?:টা)? (?:আবার )?(?:চালাও|ছাড়ো|প্লে করো)"],
    "next": [r"(?:play )?(?:the )?next(?: (?:song|music|track))?", rf"(?:পরের|নেক্সট|next) (?:গান|song)(?:টা)?{_DO_BN}"],
    "previous": [r"(?:play )?(?:the )?previous(?: (?:song|music|track))?", rf"(?:আগের|previous) (?:গান|song)(?:টা)?{_DO_BN}"],
}
_VOLUME = {
    "up": [r"(?:turn (?:it |the volume )?up|volume up|louder|increase (?:the )?volume)", r"(?:ভলিউম|সাউন্ড|আওয়াজ|volume)(?:টা)? (?:বাড়াও|বাড়িয়ে দাও|বাড়ান)"],
    "down": [r"(?:turn (?:it |the volume )?down|volume down|quieter|(?:decrease|lower) (?:the )?volume)", r"(?:ভলিউম|সাউন্ড|আওয়াজ|volume)(?:টা)? (?:কমাও|কমিয়ে দাও|কমান)"],
    "mute": [r"mute(?: (?:it|the (?:laptop|sound|volume)))?", r"(?:সাউন্ড|আওয়াজ|ভলিউম)(?:টা)? (?:মিউট করো|বন্ধ করো)"],
    "unmute": [r"unmute(?: (?:it|the (?:laptop|sound|volume)))?"],
}
# "… fix yourself": however long the sentence is, this starts the repair. Left to the brain it sometimes only said so (28 Dec 2026).
MEND = re.compile(_nfc(r"(?i)\b(?:fix|repair|mend|correct|debug)\b(?: \w+){0,3}? (?:your ?self\b(?! a\b)|your (?:own )?(?:\w+ )?(?:code|faults?|mistakes?|problems?|bugs?|errors?)\b)|(?:নিজেকে|নিজে নিজে|নিজেই|নিজের (?:\S+ )?(?:কোড|সমস্যা|ভুল|দোষ|বাগ)\S*)(?: নিজে(?:ই)?)? ?(?:ঠিক|মেরামত|ফিক্স|রিপেয়ার)|\bnije(?:ke|i| nije|r \w+(?: ta)?) (?:thik|fix|repair|meramot)"))
_LOUD_WORD = re.compile(_nfc(r"(?:(?:set|put|turn|make) )?(?:the |my )?(?:volume|sound)(?: to| at| up to| down to)? (?:half|full|maximum|max)|half (?:the )?volume|full volume|(?:ভলিউম|সাউন্ড|আওয়াজ|volume)(?:টা)? (?:অর্ধেক|ফুল|পুরো|সর্বোচ্চ)(?: ?(?:করো|কর|করে দাও|করে দেও|দাও|এ দাও))?"))  # “half” was only said to be done (30 Dec 2026)
_LOUD = re.compile(_nfc(r"(?:(?:set|put|turn|make) )?(?:the |my )?(?:volume|sound)(?: to| at| up to| down to)? (\d{1,3})(?: ?(?:percent|%))?|(?:ভলিউম|সাউন্ড|আওয়াজ)(?:টা)? (\d{1,3})(?: ?(?:পারসেন্ট|শতাংশ|%|এ|তে))*(?: ?(?:করো|কর|দাও|রাখো|নাও))?"))
_WINDOW = re.compile(_nfc(r"(minimi[sz]e|hide|maximi[sz]e|show|bring up) (?:the |my )?(brave|firefox|chrome|edge|vs ?code|code|kate|konsole|terminal|dolphin|files|spotify|vlc|obs|kdenlive|gimp|discord|steam|notepad|explorer|word|excel|powerpoint|settings)(?: (?:window|browser|app))?|(ব্রেভ|ফায়ারফক্স|ক্রোম)(?:টা)? (?:মিনিমাইজ|লুকাও)(?: ?(?:করো|কর))?"))
_POWER = {
    "restart": [rf"(?:restart|reboot|re start|re boot){f'(?: {_PC})'}", "reboot", rf"{_PC_BN} (?:রিস্টার্ট|রিবুট|restart|reboot)(?: ?(?:করো|কর|দাও|দেন|করেন))?", r"(?:রিস্টার্ট|রিবুট|restart|reboot) (?:করো|দাও)"],
    "shut_down": [rf"(?:shut ?down|turn off|power off|switch off) {_PC}", "shut ?down", rf"{_PC_BN} (?:বন্ধ করো|অফ করো|শাটডাউন (?:করো|দাও)|off করো|shut ?down করো)"],
    "restart_jinn": [r"(?:restart|reboot|re start) (?:jinn|yourself|your self|the app|this app|jinn (?:app|application))(?: (?:application|app))?(?: without restarting the (?:laptop|computer|pc))?", r"(?:জিন(?:কে|টা)?|নিজেকে|jinn(?: ?ke)?) (?:রিস্টার্ট|রিবুট|restart|আবার চালু)(?: ?(?:করো|কর|দাও|koro|kor|dao))?"],
    "close_jinn": [r"(?:close|quit|exit|turn off|shut ?down) (?:jinn|yourself)(?: (?:app|application|completely))?", r"(?:তুমি )?(?:জিন(?:কে)?|নিজেকে) (?:পুরো(?:পুরি)? )?বন্ধ (?:করো|কর|হও|হয়ে যাও)"],
    "sleep": [rf"(?:sleep|suspend|put) {_PC}(?: to sleep| in sleep)?", rf"{_PC_BN} (?:ঘুম পাড়াও|স্লিপ করো|sleep করো|স্লিপে দাও)"],
    "lock": [rf"lock (?:{_PC}|(?:my |the )?screen)", r"(?:স্ক্রি?ন|ল্যাপটপ|পিসি)(?:টা)? লক করো"],
}
_PLACES = r"downloads?|documents?|desktop|pictures|videos|music"
_FOLDER = re.compile(rf"(?:please )?(?:open|show|go to|go into|take me to|show me|bring me)(?: up)?(?: (?:my|the|all my))? ({_PLACES}|home)(?: (?:folders?|files|directory))?(?: (?:in|with|inside)(?: (jinn|dolphin|the file manager))?)?")
_BENCH = re.compile(r"(?:please |can you |could you |i want to |i wanna |let me |let us |lets |now )*(?:(?:take|pull|open|tear|tare|tier|break|rip|cut) (?:a |an |the |my |one |e |uh )?(.{2,30}?) apart|(?:take|pull|tear|tare|tier|break|rip|cut) apart (?:a |an |the |my |one |e |uh )?(.{2,30}?)|(?:dismantle|disassemble|deconstruct) (?:a |an |the |my |one |e |uh )?(.{2,30}?)|(?:show|give|bring|get|open)(?: me)? (?:a |an |the |my |one |e |uh )?(.{2,30}?) (?:that |which |so |so that |and )?(?:i|we) (?:can|could|want to|may) (?:take|pull|tear|tare|break|open)(?: it)? (?:apart|up)|(?:see|look|show me)(?: what is| whats)? (?:the )?inside(?: of)? (?:a |an |the |my |one |e |uh )?(.{2,30}?)|(?:show|give|open|make|build|bring|get|lay)(?: me)? (?:a |an |the )?(?:3d|3 d|three d|three dimensional)(?: model| view| drawing)?(?: of)? (?:a |an |the |my |one |e |uh )?(.{2,30}?)|(?:show|open|give)(?: me)? (?:a |an |the |my |one |e |uh )?(.{2,30}?) (?:in|as) (?:3d|3 d|three d)|(?:show|tell) me how (?:a |an |the )?(.{2,30}?) is (?:built|made)(?: inside)?)(?: (?:on|in) (?:the |my )?(?:work ?)?bench)?")
_A = r"(?:an? |the |my |one |some |new |another )*"
_DRAW_3D = re.compile(rf"(?:please |can you |could you |i want you to |i want |i need |now )*(?:(?:draw|make|create|build|design|generate|give|show|bring|put|find|get|load)(?: me)? {_A}(?:3d|3 d|three d|tree d|3 the|three dimensional)(?: (?:model|picture|drawing|object|thing|version|shape))?(?: (?:of|for))? {_A}(.{{2,40}}?)|(?:draw|make|create|build|design|generate|give|show|bring|put|find|get|load)(?: me)? {_A}(.{{2,40}}?) (?:(?:in|as) (?:a )?)?(?:3d|3 d|three d|tree d)(?: (?:model|drawing|object))?|(?:put|bring|lay|place|get|show)(?: me)? {_A}(.{{2,40}}?) (?:on|onto|to|in) (?:the |my |your )?(?:work ?)?bench|{_A}3d (?:model|drawing) of {_A}(.{{2,40}}?))(?: (?:for me|please|on the (?:work ?)?bench))*")
_FROM_PICTURE = re.compile(_nfc(r"\b(?:make|create|build|turn|convert|generate)\b.{0,40}\b(?:3d|3 d|three d)\b.{0,30}\b(?:from|out of|of) (?:a |an |this |that |my |the )?(?:picture|photo|image)|\b(?:turn|convert|make) (?:a |an |this |that |my |the )?(?:picture|photo|image)\b.{0,24}\b(?:3d|3 d|three d)\b|(?:ছবি|ফটো|পিকচার|photo|picture)(?:টা)?(?: থেকে|কে)? ?(?:একটা )?(?:থ্রিডি|থ্রি ডি|3d|৩ডি)"))
# He asked for this on 28 Dec 2026, and the answer was the list of loaded kernel modules.
_ONLINE = re.compile(
    _nfc(
        r"(?:please |can you |could you )?(?:check|test|see|tell me|look)?(?: if| whether| that)? ?(?:is |has |does |did )?(?:my |the |your )?(?:n ?v ?i? ?dia|nvda|n video|online|nemotron)(?:'?s)? ?(?:api|a p i|brain|key|model|server|connection|api key)?(?: is| are| has)?(?: still)? ?(?:running|working|works?|ok|okay|alive|online|expired?|gone|valid|connected|fine)?(?: or not| now| properly| today)*"
        r"|(?:এনভিডিয়া|এনভিডিআ|nvidia|অনলাইন)(?:র|-র|-এর|ের)? ?(?:এপিআই|api|ব্রেইন|ব্রেন|কী|কি|key)?(?:টা)? ?(?:চেক করো|চেক কর|চেক করে দেখো|ঠিক আছে(?: কি না| কি)?|কাজ করছে(?: কি না| কি)?|কাজ করে(?: কি)?|চলছে(?: কি না| কি)?|এক্সপায়ার(?:ড)?(?: হয়েছে| হয়ে গেছে)?(?: কি না| কি)?)(?: দেখো)?"
    )
)
_ONLINE_DEAD = re.compile(_nfc(r"\b(?:nvidia|nvda|n vidia)\b.{0,40}\b(?:expired?|expiring|ran out|run out|not working|dead|invalid)\b|(?:এনভিডিয়া|এনভিডিআ|nvidia|এনভিডিআর|এনভিডিয়ার).{0,40}(?:এক্সপায়ার|মেয়াদ|কাজ করছে না|শেষ হয়ে)"))
_ONLINE_SURE = re.compile(_nfc(r"\b(?:api|key|brain|server|connection|a p i)\b|এপিআই|ব্রেই?ন|কী|key"), re.I)
_THING_BN = {"car": "গাড়ি|কার", "laptop": "ল্যাপটপ", "phone": "ফোন|মোবাইল", "engine": "ইঞ্জিন", "watch": "ঘড়ি|হাতঘড়ি", "camera": "ক্যামেরা", "house": "বাড়ি|ঘর|বাসা", "airplane": "প্লেন|বিমান|উড়োজাহাজ", "motorcycle": "মোটরসাইকেল|বাইক", "bicycle": "সাইকেল", "guitar": "গিটার", "television": "টিভি", "truck": "ট্রাক", "helicopter": "হেলিকপ্টার", "drone": "ড্রোন", "computer": "কম্পিউটার", "heart": "হার্ট|হৃদপিণ্ড", "chair": "চেয়ার", "fan": "ফ্যান", "ship": "জাহাজ", "robot": "রোবট"}
_BENCH_BN = re.compile(_nfc(rf"(?:একটা |আমাকে |একটি )*({'|'.join(_THING_BN.values())})(?:টা|টাকে|কে|র|ের|এর)? ?(?:একটা )?(?:পার্টস |অংশ |অংশগুলো |ভেতরটা |থ্রিডি |থ্রি ডি |3 ?d |মডেল |model |আলাদা করে |খুলে )+(?:দেখাও|দাও|ফেলো|বানাও|করো)"))
_PLACE_BN = {"downloads": r"ডাউনলোডস?|downloads?", "documents": r"ডকুমেন্টস?|documents?", "desktop": r"ডেস্কটপ|desktop", "pictures": r"পিকচারস?|ছবির|pictures?", "videos": r"ভিডিওস?|ভিডিওর|videos?", "music": r"মিউজিক|গানের|music", "home": r"হোম|home"}
_FOLDER_BN = re.compile(_nfc(rf"(?:আমার |আমাকে |চলো )*({'|'.join(_PLACE_BN.values())}) ?(?:ফোল্ডার|folder|ফোল্ডারস)?(?:টা|টাতে|টায়|তে|এ|ে|গুলো)? ?(?:এ |তে )?(?:যাও|চলো|খোলো|খুলো|খুলে দাও|দেখাও|ওপেন করো|ওপেন কর|open করো|(?:নিয়ে|niye) (?:যাও|চলো|যান|আসো))"))
_WHERE = re.compile(
    _nfc(r"(?:where (?:is|s)|show me(?: with a ring)? where|point (?:at|to)|show me) (?:the |my )?(.{2,30}?) (?:button|menu|icon|link|option)(?: is)?(?: on (?:the|my) screen)?|(.{2,30}?) (?:বাটন|বোতাম|মেনু|আইকন)(?:টা)? (?:কোথায়|দেখাও|কই)")
)
_SKIP = re.compile(_nfc(rf"skip (?:the |this )?(?:ads?|adds?|advert(?:isement)?s?)|(?:অ্যাড|এড|বিজ্ঞাপন|ad)(?:টা)? (?:স্কিপ|বাদ|skip){_DO_BN}"))
_CLICK = re.compile(_nfc(r"(?:click|press|tap)(?: on)?(?: the)? (.{2,40}?)(?: (?:button|link|icon|menu|tab|option))?|(.{2,40}?)(?: (?:বাটন|বোতাম|লিংক|মেনু))?(?:টা|টায়|এ|ে|তে)? (?:ক্লিক করো|ক্লিক করেন|ক্লিক দাও|চাপ দাও|চাপো|click করো)"))
_VAGUE = re.compile(_nfc(r"\b(?:it|this|that|there|here|first|second|third|last|enter|escape|space|key|number|video|result|and|then|thumb)\b|এটা|এইটা|ওটা|ওখান|এখান|প্রথম|দ্বিতীয়|তারপর"))
_HANDS = {
    "on": [r"(?:turn|switch) on (?:the )?(?:hands?(?: control| gestures?)?|gestures?(?: control)?)", r"(?:start|enable|use|open) (?:the )?(?:hands? (?:control|gestures?|mode)|gestures?(?: control)?)", r"(?:hands?|gestures?)(?: control| gestures?)? on", r"(?:হাত|হ্যান্ড|হ্যান্ডস|hands?)(?: ?কন্ট্রোল)?(?:টা)? (?:চালু|অন|on) ?(?:করো|কর|দাও|করেন|হও)?", r"(?:হাতের ইশারা|হ্যান্ড জেসচার|হ্যান্ড কন্ট্রোল|জেসচার|hand gestures?|hand control)(?:টা)? (?:চালু|অন|on) ?(?:করো|কর|দাও|করেন)?"],
    "off": [r"(?:turn|switch) (?:off|of) (?:the )?(?:hands?(?: control| gestures?)?|gestures?(?: control)?|camera)", r"(?:stop|disable|close) (?:the )?(?:hands? (?:control|gestures?|mode)|gestures?(?: control)?|camera)", r"(?:hands?|gestures?|hand ?setter)(?: control| gestures?)? (?:off|of)", r"(?:হাতের ইশারা|হ্যান্ড জেসচার|হ্যান্ড কন্ট্রোল|জেসচার|ক্যামেরা|hand gestures?|hand control|camera)(?:টা)? (?:বন্ধ|অফ|off) ?(?:করো|কর|দাও|করেন)?"],
}
_PICK = re.compile(r"(?:choose|select|pick|click|press|tap|open|go to|double click|right click)(?: on)?(?: the)? ((?:profile|account|user|tab|person) .{1,30}|.{1,30} (?:profile|account|tab))|(?:choose|select|pick|right click|double click)(?: on)?(?: the)? (.{1,40}?)(?: (?:button|link|icon|menu|tab|option))?")
_PROGRAMS = r"brave|chrome|chromium|firefox|edge|telegram|spotify|vs ?code|visual studio code|obs(?: studio)?|discord|zoom|vlc|gimp|blender|kdenlive|obsidian|steam|dolphin|konsole|notepad|excel|word|powerpoint|excel"
_OPEN = re.compile(_nfc(rf"(?:open|start|launch|run|show|bring up)(?: up)?(?: my| the)? ({_PROGRAMS})(?: browser| app)?(?: (?:from|on|in) (?:my |the )?(?:screen|desktop|laptop|computer|pc))?|(?:আমার )?({_PROGRAMS}|ব্রেভ|ক্রোম|ফায়ারফক্স|টেলিগ্রাম)(?: ?(?:ব্রাউজার|অ্যাপ))?(?:টা)? (?:খোলো|খুলো|খুলে দাও|ওপেন করো|ওপেন কর|open করো|চালু করো)"))
_NAME_BN = {"ব্রেভ": "brave", "ক্রোম": "chrome", "ফায়ারফক্স": "firefox", "টেলিগ্রাম": "telegram"}
_NEW_TAB = re.compile(_nfc(r"(?:(?:make|open|create|take|get)(?: me)? (?:a |one )?new tab|new tab(?: open)?|(?:একটা )?(?:নতুন|new) (?:একটা )?(?:ট্যাব|tab)(?:টা)?(?: ?(?:খোলো|খুলো|খুলে|ওপেন করো|নাও))?)(?: and| then| আর| here| in brave| এখানে)*(?: (?:search(?: for)?|look up|google|find)(?: for)? (.{2,60}?)|(?: এখানে)? (.{2,60}?)(?: লিখে)? (?:সার্চ|খোঁজ|search)(?: ?(?:করো|কর|দাও))?)?(?: (?:here|there|in it|on it))?"))
_INSTALL = re.compile(_nfc(r"(?:install|put in|apply|use|take)(?: the| your| that| this)? (?:repair|fix)|(?:মেরামত|রিপেয়ার|ফিক্স|repair|fix)(?:টা|টি)? ?(?:বসাও|বসিয়ে দাও|লাগাও|ইনস্টল করো|install করো|দিয়ে দাও)"))
_UNREPAIR = re.compile(_nfc(r"(?:take|put|bring) (?:the |your )?(?:repair|fix) back|undo (?:the |your )?(?:repair|fix)|(?:মেরামত|রিপেয়ার|ফিক্স)(?:টা|টি)? ?(?:ফেরত নাও|ফিরিয়ে নাও|বাতিল করো|আনডু করো)"))
_APP = {"calculator": [r"open (?:the )?calculator", "ক্যালকুলেটর (?:খোলো|খুলুন|ওপেন করো)"], "terminal": [r"open (?:the |my )?terminal", "টার্মিনাল (?:খোলো|খুলুন|ওপেন করো)"]}

_SAID = {
    "next_short": ("পরেরটা।", "Next one."), "previous_short": ("আগেরটা।", "The one before."), "refresh": ("পেজ আবার লোড করেছি।", "Reloaded."), "back": ("আগের পেজে এসেছি।", "Back."),
    "forward": ("পরের পেজ।", "Forward."), "top": ("একদম উপরে।", "At the top."), "bottom": ("একদম নিচে।", "At the bottom."), "new_tab": ("নতুন ট্যাব।", "New tab."), "close_tab": ("ট্যাব বন্ধ।", "Tab closed."),
    "full_screen": ("ফুল স্ক্রিন।", "Full screen."), "exit_full_screen": ("ফুল স্ক্রিন বন্ধ।", "Out of full screen."),
}  # fmt: skip


OFTEN = [*(english for _, english in _SAID.values()), "Scrolled.", "Paused.", "Playing.", "Done.", "Open.", "Clicked.", "All right, I left it."]  # spoken so often that the voice prepares them


def _any(patterns: list[str]) -> re.Pattern[str]:
    return re.compile("|".join(f"(?:{_nfc(p)})" for p in patterns))


_TABLE: list[tuple[re.Pattern[str], str, dict[str, str], tuple[str, str]]] = [
    *((_any(p), "browser_go", {"action": name}, _SAID[name]) for name, p in _GO.items()),
    *((_any(p), "scroll_page", {"direction": name}, ("", "")) for name, p in _SCROLL.items()),
    *((_any(p), "media_control", {"action": name}, ("", "")) for name, p in _MEDIA.items()),
    *((_any(p), "set_volume", {"level": name}, ("", "")) for name, p in _VOLUME.items()),
    *((_any(p), "hand_control", {"state": name}, ("ক্যামেরা চালু। খোলা হাতটা আধা সেকেন্ড দেখান।", "The camera is on. Hold up an open hand for half a second.") if name == "on" else ("হাতের ইশারা আর ক্যামেরা বন্ধ।", "Hand control and the camera are off.")) for name, p in _HANDS.items()),
    *((_any(p), "power", {"action": name}, ("", "")) for name, p in _POWER.items()),
    *((_any(p), "open_app", {"name": name}, ("খুলেছি।", "Open.")) for name, p in _APP.items()),
]


def plain(text: str) -> str:
    """The bare command: no signs, no politeness, and said twice counts once."""
    text = re.sub(r"[^\w\s\u0980-\u09ff]+", " ", _nfc(text).casefold().replace("’", "'").replace("'", ""))
    text = " ".join(text.split())
    before = None
    while before != text:
        before, text = text, _AFTER.sub("", _BEFORE.sub("", text)).strip()
    half = len(text) // 2
    if len(text) > 6 and text[:half] == text[half + 1 :] and text[half : half + 1] == " ":
        text = text[:half]
    return text


_TOP = {"download": "Downloads", "document": "Documents", "picture": "Pictures", "video": "Videos", "music": "Music", "desktop": "Desktop"}
_SORT = re.compile(r"(?i)(?:sort|short|organi[sz]e|tidy|arrange|clean)(?: up| out)?(?: (?:all|the|my|files|things|everything|in|inside|of))* ?(downloads?|documents?|pictures?|videos?|music|desktop)?(?: folders?)?(?: (?:up|for me|by kind|by type|properly|now))*")
_SORT_BN = re.compile(_nfc(r"(?:আমার )?(?:ডাউনলোডস?|downloads?|ডকুমেন্টস?|documents?|পিকচারস?|pictures?|ছবির|ভিডিওস?|videos?|ডেস্কটপ|desktop)(?:[ -]?(?:ফোল্ডার|folder))?(?:টা|এর|-টা|ের)?(?: (?:ফাইল|file)(?:গুলো|গুলা|s)?)? ?(?:একটু )?(?:সর্ট|sort|সাজায়?ে?|সাজিয়ে|গুছিয়ে|গোছায়?ে?|গোছাও|সাজাও|অর্গানাইজ|organi[sz]e)(?: (?:করো|কর|করে|দাও|দেও|রাখো|দে|দিও))*"))
_PICTURE = re.compile(r"(?i)download (?:me )?(?:any|an?|some|one|the)? ?(?:nice |random |free )?(?:images?|pictures?|photos?|pics?)(?: of (.{2,40}?))?(?: (?:on|in|into|to|for) (?:my |the )?(?:(downloads?|desktop)|pictures?|me|laptop|computer)(?: folder)?)?")
_PLAY = re.compile(_nfc(r"(?:play|put on)(?: me)? (?:the (?:song|video) )?(.{3,60}?)(?: (?:song|video))?(?: (?:on|from|in) you ?tube)?|(?:ইউটিউবে |youtube-?এ )?(.{3,50}?) ?(?:গানটা|গান|ভিডিওটা)? ?(?:চালাও|বাজাও|ছাড়ো|শোনাও|প্লে করো)(?: ইউটিউবে)?|you ?tube e (.{3,50}?) (?:chalao|bajao|chharo|play koro)"))
_NO_NAME = re.compile(_nfc(r"\b(?:it|this|that|next|previous|last|first|second|third|shorts?|games?|something|anything|some|any|my|favou?rites?|playlist|again|music|songs?|video|and|then|from|file)\b|এটা|ওটা|আবার|পরের|আগের|কিছু|একটা|আমার|^(?:গান|ভিডিও|মিউজিক)$|তারপর|আলো|ফ্যান|গল্প|খবর|পড়ে|লাইভ|হাত|কোড|ট্রেনিং"))
_PICTURE_OF = re.compile(r"(?i)(?:yes )?(?:download|save|get)(?: me)?(?: an?| the| some| one)? (.{2,40}?) (?:images?|pictures?|photos?|pics?|wallpapers?)(?: (?:to|in|into|on|for) (?:my |the )?(downloads?|pictures?|desktop)(?: folder)?)?")
_PAGE_PICTURE = re.compile(r"(?i)(?:download|save|get)(?: me)?(?: the| that| this)? ?(first|second|third|fourth|fifth|last|next|1st|2nd|3rd|[1-9])?(?: one)? ?(?:image|picture|photo|pic)(?: (?:you (?:can )?see|(?:from|on|in) (?:the |this |that )?(?:page|screen|web|browser|results?)|here|there))+|(?:download|save) (?:the |that )(first|second|third|last)(?: one| image| picture| photo)")
_UNSORT = re.compile(_nfc(r"(?i)undo (?:the |that |last )?sort(?:ing)?|(?:put|bring) (?:the |my )?files back(?: where they were)?|সাজানোটা (?:ফেরত|আগের মতো).*|আগের মতো করে দাও"))
_MAIL = re.compile(_nfc(r"(?i)(?:read|open|check|show)(?: me)?(?: my| the)? ?(?:e ?-?mails?|gmail|inbox|mail)(?: for me| please)?|(?:আমার )?(?:ইমেইল|ই-মেইল|মেইল|জিমেইল|email|gmail|mail)(?:টা|গুলো)? ?(?:পড়ো|পড়ে শোনাও|খোলো|দেখাও|চেক করো|ওপেন করো)"))


def match(text: str, on_shorts: bool = False) -> Quick | None:
    """The command he gave, or None when it is anything more than one."""
    if len(text) > 90:
        return None
    said = plain(text)
    if not said:
        return None
    from . import rooms

    if rooms.sent_away(text):
        return Quick("visit", {"place": "away"}, rooms.ROOMS["away"][1:3])
    if found := rooms.match(said):
        return Quick(*found)
    if folder := rooms.pictures_wanted(said):
        return Quick("show_pictures", {"folder": folder}, ("এই যে, একটা একটা করে দেখুন। হাত বা তীর চিহ্ন দিয়ে পরেরটায় যান।", "Here they are, one by one. Swipe, or say next."))
    if on_shorts:  # there, every way of moving on means the next short
        if any(_match(_SCROLL["down"], said)) or re.fullmatch(r"(?:s[lw]\w{1,3}|save|say) (?:up|pop)", said) or said in ("next", "next one", "skip", "পরেরটা", "next টা"):
            return Quick("browser_go", {"action": "next_short"}, _SAID["next_short"])
        if any(_match(_SCROLL["up"], said)) or said in ("previous", "previous one", "back", "আগেরটা"):
            return Quick("browser_go", {"action": "previous_short"}, _SAID["previous_short"])
    for pattern, tool, values, done in _TABLE:
        if pattern.fullmatch(said):
            return Quick(tool, dict(values), done)
    from .self import INSIDE

    if _INSTALL.fullmatch(said):
        return Quick("install_repair", {}, ("বসিয়েছি। কয়েক সেকেন্ডে নতুন করে শুরু হচ্ছি।", "It is in. I start again in a few seconds."))
    if _UNREPAIR.fullmatch(said):
        return Quick("undo_repair", {}, ("আগের কোড ফিরিয়ে এনেছি। কয়েক সেকেন্ডে শুরু হচ্ছি।", "The old code is back. I start again in a few seconds."))
    if found := _NEW_TAB.fullmatch(said):
        if what := (found[1] or found[2] or "").strip():
            return Quick("search_in_browser", {"query": what}, ("সার্চ করেছি, ফল সামনে।", "Here are the results."))
        return Quick("browser_go", {"action": "new_tab"}, _SAID["new_tab"])
    from . import weather

    if found := weather.wanted(said):
        return Quick("weather", found, ("", ""))
    if (found := _PLAY.fullmatch(said)) and not _NO_NAME.search(what := (found[1] or found[2] or found[3]).strip()) and (" " in what or "youtube" in said or _nfc("ইউটিউব") in said):
        return Quick("play_video", {"what": what}, ("চালাচ্ছি।", "Here it comes."))
    if found := _LOUD_WORD.fullmatch(said):
        return Quick("set_volume", {"level": "50" if re.search(_nfc(r"অর্ধেক|half"), said) else "100"}, ("", ""))
    if found := _LOUD.fullmatch(said):
        return Quick("set_volume", {"level": str(min(100, int(found[1] or found[2])))}, ("", ""))  # int() reads Bangla digits too
    if INSIDE["small"] and (found := _WINDOW.fullmatch(said)) and not _VAGUE.search(name := (found[2] or found[3]).strip()):
        way = {"minimi": "hide", "hide": "hide", "maximi": "maximise", "show": "show", "bring": "show"}[next(k for k in ("minimi", "hide", "maximi", "show", "bring") if (found[1] or "minimise").startswith(k))]
        return Quick("window_control", {"action": way, "window": _NAME_BN.get(name, name)}, ("হয়ে গেছে।", "Done."))
    if found := _OPEN.fullmatch(said):
        name = found[1] or found[2]
        return Quick("open_app", {"name": _NAME_BN.get(name, name)}, ("খুলেছি।", "It is open."))
    if INSIDE["small"] and (found := _PICK.fullmatch(said)):  # beside the small bar he means what is written on his desktop
        what = (found[1] or found[2]).strip()
        if not _VAGUE.search(what):
            how = "right" if said.startswith("right") else "double" if said.startswith("double") else ""
            return Quick("click_on_screen", {"what": what} | ({"button": how} if how else {}), ("ক্লিক করেছি।", "Clicked."))
    if len(said) < 110 and _ONLINE_DEAD.search(said):
        return Quick("check_online_brain", {}, ("", ""))
    if _ONLINE.fullmatch(said) and _ONLINE_SURE.search(said) and re.search(_nfc(r"check|test|running|work|expire|ok|valid|alive|connected|gone|fine|চেক|ঠিক|কাজ|চল|এক্সপ"), said):
        return Quick("check_online_brain", {}, ("", ""))
    if found := _WHERE.fullmatch(said):
        return Quick("point_at", {"what": found[1] or found[2]}, ("নীল গোল দাগের ভেতরে দেখুন।", "There, inside the blue ring."))
    if _SKIP.fullmatch(said):
        return Quick("click_on_screen", {"what": "Skip"}, ("বিজ্ঞাপনটা বাদ দিয়েছি।", "Skipped."))
    if (found := _CLICK.fullmatch(said)) and not _VAGUE.search(found[1] or found[2]):
        return Quick("click_on_screen", {"what": found[1] or found[2]}, ("ক্লিক করেছি।", "Clicked."))
    if _FROM_PICTURE.search(said):
        return Quick("picture_to_3d", {}, ("ছবিটা দিন, কীভাবে বানাব সেটা বেছে নিন।", "Give me the picture and choose how it is built."))
    if (found := _BENCH.fullmatch(said)) and not re.search(rf"\b(?:it|this|that|them|everything|all|files?|folders?|page|website|{_PLACES}|home)\b", thing := next(filter(None, found.groups()))):
        return Quick("take_apart", {"thing": thing}, ("ওয়ার্কবেঞ্চে রেখেছি। হাত, মাউস বা কথা দিয়ে খুলে দেখুন।", "It is on the workbench. Take it apart with your hand, the mouse or your voice."))
    if (found := _DRAW_3D.fullmatch(said)) and not re.search(r"\b(?:it|this|that|them|picture|photo|image|website|page|game|file)\b", thing := next(filter(None, found.groups()))):
        return Quick("take_apart", {"thing": thing}, ("ওয়ার্কবেঞ্চে রেখেছি। হাত, মাউস বা কথা দিয়ে খুলে দেখুন।", "It is on the workbench. Take it apart with your hand, the mouse or your voice."))
    if found := _BENCH_BN.search(said):
        return Quick("take_apart", {"thing": next(name for name, rule in _THING_BN.items() if re.fullmatch(_nfc(rule), found[1]))}, ("ওয়ার্কবেঞ্চে রেখেছি। হাত, মাউস বা কথা দিয়ে খুলে দেখুন।", "It is on the workbench."))
    if found := _PAGE_PICTURE.fullmatch(said):
        return Quick("save_picture_on_page", {"which": found[1] or found[2] or "first"}, ("ছবিটা Downloads ফোল্ডারে রেখেছি।", "The picture is in your Downloads folder."))
    if (found := _PICTURE_OF.fullmatch(said)) and not re.search(r"\b(?:that|this|page|screen|see)\b", found[1]):
        folder = {"d": "Downloads", "p": "Pictures"}.get((found[2] or "")[:1], "Downloads")
        return Quick("download_picture", {"about": found[1].strip(), "folder": "Desktop" if (found[2] or "").startswith("desk") else folder}, ("ছবিটা নামিয়ে রেখেছি।", "The picture is downloaded."))
    if found := _PICTURE.fullmatch(said):
        folder = {"dow": "Downloads", "des": "Desktop"}.get((found[2] or "")[:3], "Pictures")
        return Quick("download_picture", {"about": (found[1] or "").strip(), "folder": folder}, (f"ছবিটা {folder} ফোল্ডারে রেখেছি।", f"The picture is in your {folder} folder."))
    if found := _SORT.fullmatch(said):
        return Quick("sort_folder", {"folder": _TOP.get((found[1] or "downloads").lower().rstrip("s"), "Downloads")}, ("", ""))
    if found := _SORT_BN.fullmatch(said):
        name = next((name for name, rule in _PLACE_BN.items() if name != "home" and re.search(_nfc(rule), found[0])), "downloads")
        return Quick("sort_folder", {"folder": name.capitalize()}, ("", ""))
    if _UNSORT.fullmatch(said):
        return Quick("undo_sorting", {}, ("সব আগের জায়গায় ফিরিয়ে দিয়েছি।", "Everything is back where it was."))
    if _MAIL.fullmatch(said):
        return Quick("open_website", {"address": "https://mail.google.com"}, ("জিমেইল খুলেছি। সাইন ইন চাইলে ওখানেই একবার করে নিন, তারপর বলুন কোনটা পড়ব।", "Gmail is open. If it asks, sign in there once, then tell me which one to read."))
    if found := _FOLDER.fullmatch(said):
        name = found[1].capitalize()
        outside = {"where": "file manager"} if found[2] and found[2] != "jinn" else {}
        return Quick("open_folder", {"folder": {"Download": "Downloads", "Document": "Documents", "Home": "home"}.get(name, name)} | outside, ("সামনে খুলে দিয়েছি।", "Here it is."))
    if found := _FOLDER_BN.fullmatch(said):
        name = next(name for name, rule in _PLACE_BN.items() if re.fullmatch(_nfc(rule), found[1]))
        return Quick("open_folder", {"folder": name if name == "home" else name.capitalize()}, ("এই যে, সামনে খুলে দিয়েছি।", "Here it is."))
    return None


def after(quick: Quick, result, bengali: bool) -> str:
    """What to say when the words depend on what happened."""
    if not result.ok:
        return "ঠিক আছে, করলাম না।" if bengali else "All right, I left it."
    if quick.tool == "check_online_brain":
        from .online import SAYS

        return SAYS[result.items[0]][bengali]
    if quick.tool == "scroll_page":
        return "নিচে নামলাম।" if quick.values["direction"] == "down" and bengali else "উপরে গেলাম।" if bengali else "Scrolled."
    if quick.tool == "set_volume":
        level = result.items[0] if result.items else ""
        return (f"ভলিউম {level}।" if bengali else f"Volume {level}.") if quick.values["level"] in ("up", "down") else ("ঠিক আছে।" if bengali else "Done.")
    if quick.tool == "weather":
        return result.items[not bengali]
    if quick.tool == "power":
        says = {"restart": ("কয়েক সেকেন্ডে রিস্টার্ট হচ্ছে।", "Restarting in a few seconds."), "shut_down": ("কয়েক সেকেন্ডে বন্ধ হচ্ছে।", "Turning off in a few seconds."), "sleep": ("ঘুমাতে যাচ্ছে।", "Going to sleep."), "lock": ("লক করেছি।", "Locked."), "restart_jinn": ("কয়েক সেকেন্ডে নিজেকে বন্ধ করে আবার চালু করছি। কম্পিউটার চালুই থাকবে।", "I close and open again in a few seconds. The computer stays on."), "close_jinn": ("কয়েক সেকেন্ডে বন্ধ হচ্ছি। কম্পিউটার চালুই থাকবে।", "I close in a few seconds. The computer stays on.")}
        return says[quick.values["action"]][not bengali]
    if quick.tool == "media_control":
        says = {"pause": ("থামিয়েছি।", "Paused."), "play": ("চলছে।", "Playing."), "next": ("পরেরটা চলছে।", "The next one."), "previous": ("আগেরটা চলছে।", "The one before.")}
        return says[quick.values["action"]][not bengali]
    return "হয়ে গেছে।" if bengali else "Done."


def _match(patterns: list[str], said: str):
    return (re.fullmatch(_nfc(p), said) for p in patterns)


# ── "HOOR", spelled out ───────────────────────────────────────────────────

_LETTER_NAMES = {
    "a": "a", "ay": "a", "eh": "a", "এ": "a", "b": "b", "bee": "b", "be": "b", "বি": "b", "c": "c", "see": "c", "sea": "c", "সি": "c", "d": "d", "dee": "d", "ডি": "d", "e": "e", "ee": "e", "ই": "e", "f": "f", "ef": "f", "এফ": "f",
    "g": "g", "gee": "g", "জি": "g", "h": "h", "aitch": "h", "edge": "h", "age": "h", "এইচ": "h", "i": "i", "eye": "i", "আই": "i", "j": "j", "jay": "j", "জে": "j", "k": "k", "kay": "k", "okay": "k", "কে": "k", "l": "l", "el": "l", "এল": "l",
    "m": "m", "em": "m", "এম": "m", "n": "n", "en": "n", "an": "n", "এন": "n", "o": "o", "oh": "o", "ও": "o", "p": "p", "pee": "p", "পি": "p", "q": "q", "cue": "q", "queue": "q", "কিউ": "q", "r": "r", "are": "r", "ar": "r", "আর": "r",
    "s": "s", "es": "s", "এস": "s", "t": "t", "tee": "t", "tea": "t", "টি": "t", "u": "u", "you": "u", "ইউ": "u", "v": "v", "vee": "v", "ভি": "v", "w": "w", "double you": "w", "double u": "w", "ডাবলিউ": "w", "x": "x", "ex": "x", "এক্স": "x", "y": "y", "why": "y", "ওয়াই": "y", "z": "z", "zed": "z", "zee": "z", "জেড": "z",
}  # fmt: skip
_LETTER_NAMES = {_nfc(name): letter for name, letter in _LETTER_NAMES.items()}


def spelled(words: str) -> str:
    """The word somebody spelled, or nothing if these are not only letters. "double o" is two of them."""
    text = re.sub(r"\bdouble (?=[a-z\u0980-\u09ff]\b|[a-z]{2,3}\b)(?!you\b|u\b)", "double-", _nfc(words).casefold().replace("double you", "w").replace("double u", "w"))
    parts = [p for p in re.split(r"[\s.,\-–]+(?<!double-)", text) if p]
    letters = ""
    for part in parts:
        twice = part.startswith("double-")
        letter = _LETTER_NAMES.get(part.removeprefix("double-"), "")
        if not letter:
            return ""
        letters += letter * (2 if twice else 1)
    return letters if len(letters) >= 3 else ""


def letters_in(text: str) -> str:
    """The part of a spoken sentence that looks spelled: "H O O R", or "HWRO", which no dictionary has."""
    if found := re.search(r"\b[A-Za-z](?:[ .,-]+[A-Za-z]\b){2,}", text):
        return re.sub(r"[^A-Za-z]", "", found[0]).upper()
    found = re.search(r"\b[A-Z]{3,7}\b", text)
    return found[0] if found and not text.isupper() and found[0] not in _SHORTENED else ""


_SHORTENED = set("USA UK PDF CPU GPU RAM USB URL HTML CSS SQL API KDE GPT BBC CNN FIFA NASA WIFI HDMI SSD PC TV OK CEO AI ML SIM ATM GPS VPN DVD MP3 JSON HTTP HTTPS BTS EDM RGB CNC ID PIN".split())
