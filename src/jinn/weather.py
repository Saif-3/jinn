"""The weather, at once. Asked "আজকের আবহাওয়া কেমন?" Jinn opened a search page, waited and met a human check
(28 Dec 2026). Open-Meteo (https://open-meteo.com) gives the numbers directly, free for personal use and without a key;
only the name of the town and its place go there."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import aiohttp

from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError

FILE = place.DATA / "weather.json"  # the town he asked for last
_SKY = [
    ((0,), "আকাশ পরিষ্কার", "the sky is clear"), ((1, 2), "হালকা মেঘ আছে", "there are a few clouds"), ((3,), "আকাশ মেঘলা", "it is cloudy"), ((45, 48), "কুয়াশা আছে", "there is fog"),
    ((51, 53, 55, 56, 57), "গুঁড়ি গুঁড়ি বৃষ্টি হচ্ছে", "it drizzles"), ((61, 63, 66, 80, 81), "বৃষ্টি হচ্ছে", "it rains"), ((65, 67, 82), "জোরে বৃষ্টি হচ্ছে", "it rains hard"),
    ((71, 73, 75, 77, 85, 86), "তুষার পড়ছে", "it snows"), ((95, 96, 99), "বজ্রসহ বৃষ্টি হচ্ছে", "there is a thunderstorm"),
]  # fmt: skip
_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_nfc = lambda t: unicodedata.normalize("NFC", t)  # noqa: E731
_ASKS = re.compile(
    _nfc(
        r"(?:(?:what(?:s| is)|hows?|how is|tell me|show me|check)(?: me)? )?(?:the |todays? |tomorrows? |current )*(?:weather|temperature outside|forecast)(?: like| report| forecast)?(?P<day1> today| now| right now| tomorrow)?(?: (?:in|for|at|of) (?P<en>[a-z][a-z .'-]{1,30}?))?(?P<day2> today| now| right now| tomorrow)?"
        r"|(?P<e2>[a-z]{3,20}) weather(?P<day3> today| now| tomorrow)?"
        r"|(?:(?P<day4>আজকের|আজকে|আজ|এখন|এখনকার|আগামীকালের|আগামীকাল|কালকের|কাল) )?(?:(?P<bn>[\u0980-\u09ff]{2,20}?)(?:য়|র|এর|ের|তে)? )?(?:(?P<day5>আজকের|আজকে|আজ|এখন|এখনকার|আগামীকালের|আগামীকাল|কালকের) )?(?:আবহাওয়া|ওয়েদার|weather)(?:টা)?(?: (?P<day6>আজকে|আজ|এখন|কালকে|কাল|আগামীকাল))?(?: (?:কেমন|কেমন আছে|কেমন থাকবে|কেমন হবে|কী|কি|বলো|বলেন|জানাও|দেখাও|কেমন আজকে))?"
    )
)
_NOT_A_TOWN = {"the", "todays", "check", "bad", "good", "about", "আজকের", "আমার", "এখানের", "এখানকার", "বাইরে", "বাইরের", "আমাদের"}


_SMALL_WORDS = {_nfc(w) for w in "আবহাওয়া আবহাওয়ার কেমন কী কি অবস্থা এখন আজ আজকে আজকের কাল কালকে কালকের আগামীকাল আগামীকালের বলো বলবে দেখাও জানাও থাকবে হবে একটু বৃষ্টি নামবে খবর জিন".split()}


def _loose(said: str) -> dict[str, str] | None:
    """The same words in another order: “আজকে আবহাওয়া কেমন ঢাকায়” was left to a brain that had no weather (30 Dec 2026)."""
    row = re.findall(r"[\w\u0980-\u09ff]+", said)
    if not 2 <= len(row) <= 7 or not (_nfc("আবহাওয়া") in said and _nfc("কেমন") in said or _nfc("বৃষ্টি") in said and re.search(_nfc("হবে|নামবে"), said)):
        return None
    left = [w for w in row if w not in _SMALL_WORDS]
    if len(left) > 1:
        return None
    town = re.sub(_nfc(r"(?:য়|তে|ে)$"), "", left[0]) if left else ""
    return {"town": town, "day": "tomorrow" if re.search(_nfc(r"(?<!\S)(?:কাল|আগামী)"), said) else "today"}


def wanted(said: str) -> dict[str, str] | None:
    """The town and the day of a plain question about the weather. An empty town: where he is."""
    said = re.sub(r"\bajker\b|\bajke\b", "আজকের", said)
    said = re.sub(r"\babohaw?a(?:y[ao])?\b", "আবহাওয়া", said)
    said = re.sub(r"\bkemon\b", "কেমন", said)
    if not (found := _ASKS.fullmatch(_nfc(said))):
        return _loose(_nfc(said))
    town = (found["en"] or found["e2"] or found["bn"] or "").strip().removesuffix(" right")  # “in Sylhet right now”
    day = "".join(found[f"day{n}"] or "" for n in range(1, 7))
    if town in _NOT_A_TOWN:
        town = ""
    return {"town": town, "day": "tomorrow" if re.search(_nfc("tomorrow|কাল(?!কের আজ)|আগামী"), said if "tomorrow" in said else day) else "today"}


def here() -> str:
    """The town of his clock, until he names another one."""
    try:
        return json.loads(FILE.read_text("utf-8"))["town"]
    except (OSError, ValueError, KeyError):
        pass
    try:
        zone = str(Path("/etc/localtime").resolve())
    except OSError:
        return ""
    return zone.rsplit("/", 1)[-1].replace("_", " ") if "zoneinfo/" in zone and "UTC" not in zone else ""


async def _json(http: aiohttp.ClientSession, url: str, **ask) -> dict:
    async with http.get(url, params=ask) as reply:
        if reply.status != 200:
            raise ToolError("The weather service does not answer now")
        return await reply.json()


async def weather(files: Files, town: str = "", day: str = "today") -> Result:
    named = town.strip()
    look = named or here()
    if not look:
        raise ToolError("Ask him for which town, then call this again with it")
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as http:
            spot = None
            for name in dict.fromkeys((look, re.sub(_nfc("(?:এর|ের|র|য়)$"), "", _nfc(look)))):  # "ঢাকার": ঢাকা
                language = "bn" if re.search(r"[\u0980-\u09ff]", name) else "en"
                rows = (await _json(http, "https://geocoding-api.open-meteo.com/v1/search", name=name, count=5, language=language)).get("results") or []
                if rows:
                    spot = max(rows, key=lambda r: r.get("population") or 0)
                    break
            if not spot:
                raise ToolError(f"No town called {look} was found")
            told = await _json(
                http, "https://api.open-meteo.com/v1/forecast", latitude=spot["latitude"], longitude=spot["longitude"], timezone="auto", forecast_days=2,
                current="temperature_2m,apparent_temperature,weather_code,relative_humidity_2m,wind_speed_10m", daily="temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
            )  # fmt: skip
    except (aiohttp.ClientError, TimeoutError):
        raise ToolError("The weather service cannot be reached now") from None
    if named:
        try:
            FILE.write_text(json.dumps({"town": named}, ensure_ascii=False), "utf-8")
        except OSError:
            pass
    now, daily = told["current"], told["daily"]
    later = day.strip().lower().startswith("tom") or _nfc("কাল") in _nfc(day)
    n = 1 if later else 0
    sky = lambda code, i: next((row[i] for row in _SKY if int(code) in row[0]), ("", "", "")[0])  # noqa: E731
    high, low, rain = round(daily["temperature_2m_max"][n]), round(daily["temperature_2m_min"][n]), daily["precipitation_probability_max"][n] or 0
    if later:
        bn = f"আগামীকাল {spot['name']}: সর্বোচ্চ {high}, সর্বনিম্ন {low} ডিগ্রি। বৃষ্টির সম্ভাবনা {rain} শতাংশ।"
        en = f"Tomorrow in {spot['name']}: up to {high} degrees, at night {low}. The chance of rain is {rain} percent."
    else:
        warm = round(now["temperature_2m"])
        bn = f"{spot['name']}: এখন {warm} ডিগ্রি, {sky(now['weather_code'], 1)}। আজ সর্বোচ্চ {high}, সর্বনিম্ন {low}, বৃষ্টির সম্ভাবনা {rain} শতাংশ।"
        en = f"In {spot['name']} it is {warm} degrees now and {sky(now['weather_code'], 2)}. Today up to {high}, at night {low}, chance of rain {rain} percent."
    return Result(f"{en} (Open-Meteo)", title="Weather", items=[bn.translate(_BN), en])


TOOLS["weather"] = Tool("weather", "The weather now, today or tomorrow in a town. Quicker and surer than a search", {"town": "the town (optional: where he is)", "day": "today or tomorrow (optional)"}, weather, "Looking at the weather")
