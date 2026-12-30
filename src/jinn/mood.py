"""How he feels, out of his own words, and how the eye of Jinn answers to it.

Only plain rules over the words he just said, on this computer, in no time: nothing about it is kept, and nobody is told how he felt.
It knows seven things: glad (praise, thanks, it worked), hurt (Jinn itself did something wrong), care (he is sad, ill, tired or under
pressure), wow (he is surprised), laugh (a joke), night (he goes to sleep) and hello. A word is turned round by a “not” beside it:
“ভালো হয়নি” is no praise and “খারাপ না” is no blame. Words inside a wish for work (“write a sad poem”, “find the song Happy”) are
not his own feeling and do not count.
"""

from __future__ import annotations

import re
import unicodedata

_NOT = r"(?:\s*(?:হয়নি|হয়\s*নাই|হয়\s*না|লাগেনি|লাগে\s*না|লাগছে\s*না|লাগতেছে\s*না|নেই|নাই|না(?=\W|$)|নয়|not\b))"


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _rule(pattern: str) -> re.Pattern[str]:
    return re.compile(_nfc(pattern), re.IGNORECASE)


# He asks for something to be made, found or played: the feeling is in the thing and not in him.
_WORK = _rule(
    r"\b(?:write|draw|paint|make|create|find|search|play|open|read|translate|poem|song|story|movie|image|picture)\b|লেখ|লিখ|আঁক|বানা|তৈরি|খুঁজ|খোঁজ|সার্চ|চালা|চালাও|বাজা|প্লে|গান|কবিতা|গল্প|মুভি|সিনেমা|ছবি|অনুবাদ|মানে কী|অর্থ"
)
_JINN = r"(?:তুমি|তুই|তোমা\S*|তোর|জিন\S*|you|your|jinn|tumi|tomar)"
_GOOD = r"(?:খুব\s*সুন্দর\S*|সুন্দর\s*(?:হয়েছে|হইছে|হয়ছে|লাগ\S*|করেছ\S*|করছ\S*)|দারুণ|দারুন|অসাধারণ|চমৎকার|সাবাশ|শাবাশ|জোস|জটিল|ফাটাফাটি|সেরা|ভালো\s*(?:হয়েছে|হইছে|হয়ছে|করেছ\S*|করছ\S*|কাজ|লাগ\S*)|ভালোবাসি|গুড\s*জব|ওয়েল\s*ডান|পারফেক্ট|great|awesome|amazing|perfect|excellent|brilliant|beautiful|wonderful|well\s+done|good\s+(?:job|work|boy|one)|nice(?:\s+(?:work|job|one))?|love\s+(?:it|you|this)|darun|joss|osadharon|khub\s+(?:valo|bhalo|sundor)|sabash)"
_THANKS = r"(?:ধন্যবাদ|থ্যাংক\S*|থ্যাঙ্ক\S*|শুকরিয়া|thank(?:s|\s+you)|thx|dhonnobad)"
_WORKED = r"(?:কাজ\s*(?:হয়েছে|হইছে|করেছে|করছে\s+এখন)|হয়ে\s*গেছে|পেরেছি|পাস\s*করেছি|it\s+work(?:s|ed)|i\s+did\s+it|i\s+(?:passed|won|got\s+(?:it|the\s+job)))"
_BAD = r"(?:ভুল\s*(?:করছ\S*|করেছ\S*|বল\S*|হয়েছে|হইছে|হচ্ছে)|ভুলভাল|ফালতু|বাজে|গাধা|বোকা|বলদ|ছাগল|খারাপ\s*(?:করেছ\S*|করছ\S*|হয়েছে|হইছে)|পচা|কিছুই\s*(?:পার\S*|হয়\S*|বোঝ\S*|বুঝ\S*)|বুঝ(?:ো|তেছো|ছো|তে\s*পার\S*)\s*না|বোঝো\s*না|কাজ\s*(?:করে|করছে|করতেছে|হচ্ছে|হয়)\s*(?:না|নি|নাই)|পারো?\s*না|(?:that|this|it|you)(?:'?s|'?re|\s+is|\s+are|\s+was|\s+were)\s+(?:all\s+)?wrong|^\W*wrong\W*$|wrong\s+answer|useless|stupid|dumb|idiot|terrible|horrible|awful|bad\s+(?:job|work|answer|boy)|not\s+what\s+i|you\s+(?:failed|don'?t\s+understand|never)|disappoint\S*|faltu|baje|gadha|vul\s+(?:korcho|korso|bolcho))"
_SAD = r"(?:মন\s*(?:খারাপ|ভালো\s*(?:নেই|নাই|না)|ভাঙ\S*)|কষ্ট\s*(?:পাচ্ছি|লাগছে|হচ্ছে|পাইছি|পেয়েছি|লাগতেছে)|কান্না|একা\s*লাগ\S*|দুঃখ|হতাশ|টেনশন|দুশ্চিন্তা|ভয়\s*(?:লাগ\S*|পাচ্ছি|করছে)|চাপে\s*আছি|অসুস্থ|জ্বর|মাথা\s*ব্যথা|মাথাব্যথা|ব্যথা\s*(?:করছে|করতেছে|লাগছে)|ক্লান্ত|টায়ার্ড|শরীর\s*(?:খারাপ|ভালো\s*(?:না|নেই|নাই))|ভালো\s*লাগছে\s*না|ভালো\s*লাগতেছে\s*না|ফেল\s*করেছি|মারা\s*গেছ\S*|হারিয়ে\s*ফেলেছি|ঘুম\s*(?:আসছে|আসে|আসতেছে)\s*না|\bi(?:'?m|\s+am|\s+feel|\s+have|'ve)\b[^.?!]{0,24}\b(?:sad|upset|tired|exhausted|sick|ill|lonely|alone|depressed|anxious|stressed|worried|scared|afraid|unhappy|headache|fever|heartbroken|lost)\b|\bfeeling\s+(?:down|low|sad|bad|sick|tired)\b|(?:passed\s+away|\bdied\b)|i\s+failed|mon\s+kharap|kosto\s+(?:pacchi|lagche)|tension\s+(?:hocche|lagche))"
_WOW = r"(?:বাহ+|ওয়াও|ওরে\s*বাবা|বাপ\s*রে|সত্যি\s*(?:নাকি|\?)|তাই\s*নাকি|কীভাবে\s*করলে|কেমনে\s*করলা|\bwow+\b|\bwhoa+\b|\breally\?|no\s+way|oh\s+my\s+god|omg|incredible|unbelievable|\bbah+\b)"
_LAUGH = r"(?:হাহা+|হাঃ|হিহি+|হেহে+|মজা\s*(?:পাইছি|পেয়েছি|পেলাম|লাগ\S*)|কৌতুক|জোক|ha(?:ha)+|he(?:he)+|lol|lmao|joke|funny|😂|🤣|😄|😆)"
_NIGHT = r"(?:শুভ\s*রাত্রি|গুড\s*নাইট|ঘুমাতে\s*(?:যাই|যাচ্ছি|গেলাম)|ঘুমাই\s*(?:এখন|তাহলে)|ঘুমাবো\s*এখন|good\s*night|going\s+to\s+(?:bed|sleep))"
_HELLO = r"^\W*(?:হ্যালো|হাই|আসসালামু\s*আলাইকুম\S*|সালাম|শুভ\s*(?:সকাল|সন্ধ্যা|দুপুর)|কেমন\s*আছ\S*|hello|hi|hey|good\s+(?:morning|evening|afternoon)|kemon\s+acho|salam)(?=\W|$)"

GOOD, THANKS, WORKED, BAD, SAD, WOW, LAUGH, NIGHT, HELLO = (_rule(p) for p in (_GOOD, _THANKS, _WORKED, _BAD, _SAD, _WOW, _LAUGH, _NIGHT, _HELLO))
_GOOD_NOT, _BAD_NOT, _TO_JINN = _rule(f"(?:{_GOOD}|ভালো|ঠিক|সুন্দর){_NOT}|(?:not|isn'?t|wasn'?t)\\s+(?:\\S+\\s+)?(?:{_GOOD}|good\\b)"), _rule(rf"(?:খারাপ|ভুল|বাজে){_NOT}|not\s+(?:\S+\s+)?(?:bad|wrong)"), _rule(_JINN)
_FACE = {"❤": "glad", "😍": "glad", "🥰": "glad", "👍": "glad", "😊": "glad", "😢": "care", "😭": "care", "😔": "care", "😞": "care", "😡": "hurt", "😠": "hurt", "👎": "hurt", "😮": "wow", "😲": "wow"}


def read(text: str) -> tuple[str, float] | None:
    """The feeling in these words and how strong it is (0.5 to 1), or None."""
    text = re.sub(_nfc(r"(?:কয়|ক|কত|[০-৯0-9]|এক|দুই|তিন|চার|পাঁচ|ছয়|সাত|আট|নয়|দশ|এগারো|বারো)\s*(?:টা|টায়|টার)?\s*(?:বাজে|baje)|কত\s*বাজে"), " ", _nfc(text or "")).strip()  # “কয়টা বাজে” is the clock
    if not text or len(text) > 1500:
        return None
    strong = min(1.0, 0.7 + 0.1 * len(re.findall(r"!|খুব|অনেক|একদম|very|so\b|really", text)))
    if SAD.search(text) and not (_WORK.search(text) and not re.search(_nfc(r"(?i)আমার|আমি|\bmy\b|\bi\b"), text)):
        return "care", strong
    asks_for = bool(_WORK.search(text)) and not _TO_JINN.search(text)
    if _GOOD_NOT.search(text):
        return "hurt", strong
    if _BAD_NOT.search(text):
        return "glad", 0.6
    if BAD.search(text) and not asks_for:
        return "hurt", strong
    if NIGHT.search(text):
        return "night", 0.8
    if THANKS.search(text) or WORKED.search(text) or GOOD.search(text) and not asks_for:
        return "glad", strong
    if LAUGH.search(text):
        return "laugh", strong
    if WOW.search(text) and not asks_for:
        return "wow", strong
    if HELLO.search(text):
        return "hello", 0.7
    return next(((mood, 0.8) for face, mood in _FACE.items() if face in text), None)


_HINTS = {
    "care": "He sounds sad, ill, tired or under pressure. First one short warm sentence of your own that names what he told you, then help. No jokes, no list, and do not talk it away. If it is about his body or it sounds serious, say gently that a person near him or a doctor should know.",
    "hurt": "He is not content with you. Say plainly in one sentence what went wrong if you know it, without excuses and without a long apology, and then put it right or ask the one thing you need.",
    "glad": "He is content. One short glad sentence is enough; do not list what else you can do.",
    "wow": "He is surprised. Tell him shortly how it is done if he may want to know it.",
    "laugh": "He is in a light mood: you may be light too, in one sentence.",
    "night": "He is going to sleep: a short good night, nothing else.",
}


def hint(text: str) -> str:
    """One line for the brain, so that its answer fits how he feels."""
    felt = read(text)
    return _HINTS.get(felt[0], "") if felt else ""
