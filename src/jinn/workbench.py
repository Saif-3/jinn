"""What lies on the workbench and which part he has in his hand, told to the brain by the page.

On 28 Dec 2026 he held a part of a car, a line drew itself from it to its name, and he asked
"What is this part?". Jinn read the screen, found no words about it, and said that it could not
see it. The page always knows the part, whether Jinn's eyes are on or off. Open 3D models often
call a part "Object 12", so a small drawing of the model with that part lit up goes along. It is
drawn from the open model and is no picture of his screen; of his own files nothing goes online.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_PART = re.compile(
    _nfc(
        r"(?i)\b(?:what|which|who|tell|explain|describe|name|identify|know|how|why)\b.{0,60}\b(?:this|that|it|part|parts|piece|thing|object|holding|hold|held|pointed|pointing|selected|chosen|clicked|marked|picked)\b"
        r"|\b(?:part|piece|thing|object)\b.{0,40}\b(?:holding|hold|pointed|pointing|selected|chose|chosen|clicked|marked|picked)\b.{0,50}\b(?:about|explain|what|is|name)\b"
        r"|(?:এটা|এইটা|ওটা|এই (?:পার্ট|অংশ|জিনিস)|পার্ট(?:টা)?|অংশ(?:টা)?|জিনিস(?:টা)?|(?:ধর|পয়েন্ট|সিলেক্ট|ক্লিক|মার্ক)\S* (?:কর|আছ|রেখ)\S*).{0,60}(?:কী|কি|নাম|কাজ|সম্পর্কে|বল|বুঝ|ব্যাখ্যা)"
    )
)
_OTHER = re.compile(r"(?i)\b(?:download|open|find|sort|play|file|folder|volume|song|video|email|time|weather|hand (?:control|gestures?)|gestures?)\b")
HANDS_HERE = (
    "On the workbench his hands work like this. One hand: point at a part, pinch thumb and index finger and hold to pull it out; let go to leave it there. "
    "Both hands pinched: pull them apart to come closer, move them together to turn the whole thing, twist them like a steering wheel to roll it. "
    "One hand holds a part and the other pinches too: apart makes the part larger, twisting turns it. "
    "One hand points and the other pinches: a steady click. Both hands open and pulled apart quickly: it comes apart; pushed together: it is put together."
)


def _line(value: Any, most: int) -> str:
    return re.sub(r"[\s“”\"{}<>\[\]]+", " ", str(value)).strip()[:most] if isinstance(value, (str, int, float)) else ""


def checked(told: Any) -> dict | None:
    """Only the few things that are expected, short and plain."""
    if not isinstance(told, dict) or not (thing := _line(told.get("thing"), 90)):
        return None
    out: dict = {"thing": thing, "own": told.get("own") is True, "count": min(999, int(told["count"])) if isinstance(told.get("count"), int) else 0, "apart": told.get("apart") is True}
    out["names"] = [n for n in (_line(x, 40) for x in (told.get("names") if isinstance(told.get("names"), list) else [])[:24]) if n]
    if isinstance(part := told.get("part"), dict) and (name := _line(part.get("name"), 60)):
        out["part"] = {"name": name, "about": _line(part.get("about"), 400), "place": _line(part.get("place"), 120), "size": _line(part.get("size"), 60), "color": _line(part.get("color"), 40)}
    picture = told.get("picture")
    if isinstance(picture, str) and len(picture) < 700_000 and re.fullmatch(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+", picture):
        out["picture"] = picture
    return out


def nameless(name: str) -> bool:
    return bool(re.fullmatch(r"(?i)(?:part|object|mesh|group|node|body|solid|polySurface|cube|cylinder|sphere|plane|geometry|shape)?[\W\d_]*", name))


def asks_about_part(text: str) -> bool:
    return len(text) < 260 and bool(_PART.search(_nfc(text))) and not _OTHER.search(text)


def _part(bench: dict) -> str:
    part = bench["part"]
    said = [f"its name in the file is “{part['name']}”" + (", which means nothing" if nameless(part["name"]) else "")]
    said += [part[k] for k in ("place", "size", "color", "about") if part[k]]
    return "; ".join(said)


def told(bench: dict, for_online: bool = False) -> str:
    """One bracket behind his question."""
    if for_online and bench["own"]:
        return "(A 3D model of his own lies on the workbench in front of him.)"
    text = f"(On the 3D workbench in front of him lies “{bench['thing']}” with {bench['count']} parts{', taken apart' if bench['apart'] else ''}."
    if "part" in bench:
        text += f" He holds one part, a line on the screen points at it: {_part(bench)}. “This”, “it”, “the part I hold” or “what I pointed at” means that part. Never say that you cannot see it."
    return f"{text} {HANDS_HERE})"


def question(bench: dict, text: str, language: str, online: bool) -> list[dict]:
    """For the eye of the model: the picture, what is known, and what he asks."""
    speak = "everyday spoken Bengali in Bengali script, calling him আপনি" if language == "bn" else "English"
    system = (
        "You are Jinn, Saif's assistant, standing beside him at a 3D workbench. The picture shows a drawing of the model twice. Left: the whole thing, with the one part he holds glowing amber and the rest pale. "
        "Right: that part alone, larger. Work out what the part really is from its shape, its place and the kind of thing it belongs to. Names from the file are often meaningless; never repeat a name like Object 12. "
        f"Answer what he asks in {speak}, two to four short spoken sentences without markdown: what it is called, what it does, and one interesting thing about how it works together with its neighbours. "
        "If the shape does not settle it, say “it looks like” and why. Never say that you cannot see it."
    )
    known_ = f"The thing: {bench['thing']}, {bench['count']} parts. The part he holds: {_part(bench)}." + (f" Other names in the file: {', '.join(bench['names'])}." if bench["names"] else "")
    words = f"{known_}\n\nHe asks: {text}"
    picture = bench.get("picture")
    if not picture:
        return [{"role": "system", "content": system}, {"role": "user", "content": words}]
    if online:
        return [{"role": "system", "content": system}, {"role": "user", "content": [{"type": "text", "text": words}, {"type": "image_url", "image_url": {"url": picture}}]}]
    return [{"role": "system", "content": system}, {"role": "user", "content": words, "images": [picture.split(",", 1)[1]]}]


def known(bench: dict, bengali: bool) -> str:
    """Without any model: only what the page itself knows."""
    part = bench["part"]
    name = "" if nameless(part["name"]) else part["name"]
    if bengali:
        return f"আপনি {bench['thing']}-এর একটা অংশ ধরে আছেন{f', নাম {name}' if name else ''}। অনলাইন ব্রেইন এখন ব্যস্ত, তাই বিস্তারিত একটু পরে আবার জিজ্ঞেস করুন।"
    where = f" It sits {part['place']}." if part["place"] else ""
    return f"You are holding {f'the {name}' if name else 'a part'} of the {bench['thing']}.{where} The online brain is busy, so ask me again in a moment for more."
