"""Whole web pages from the small brain on this laptop.

A 2-billion model cannot write 600 good lines of HTML, but it can decide what a page should
say and how it should feel. So it fills in a plan (Ollama holds it to the form), and this file
turns the plan into a page with the page kit. The plan stays inside the page, so "make it
blue" or "add a section about prices" changes the plan and the page is drawn again.
"""

from __future__ import annotations

import functools
import html
import json
import re
import unicodedata
import zlib
from typing import Any

from . import looks
from .system import hardware

COLOURS = {"red": (22, 50), "orange": (48, 20), "amber": (68, 35), "green": (150, 190), "teal": (190, 150), "sky": (225, 190), "blue": (258, 220), "violet": (295, 330), "pink": (350, 25)}
SCENES = ("aurora", "steam", "flow", "waves", "grid", "stars", "rain")
FEELINGS = {  # display font, its Bengali partner, corners
    "bold": ("Bricolage Grotesque", "Baloo Da 2", 20),
    "calm": ("Instrument Serif", "Noto Serif Bengali", 10),
    "technical": ("Space Grotesk", "Hind Siliguri", 14),
    "playful": ("Fredoka", "Baloo Da 2", 28),
    "classic": ("Fraunces", "Noto Serif Bengali", 6),
}
KINDS = ("list", "steps", "cards", "questions")
# Line drawings of our own on a 100 × 100 sheet.
DRAWINGS = {
    "cup": '<path d="M24 40h44v22a18 18 0 0 1-18 18h-8a18 18 0 0 1-18-18z"/><path d="M68 46h6a9 9 0 0 1 0 18h-6"/><path d="M36 30c-5-6 5-9 0-16M50 30c-5-6 5-9 0-16"/><path d="M18 88h56"/>',
    "cloth": '<path d="M36 14 12 28l8 18 10-5v46h40V41l10 5 8-18-24-14c-3 7-8 10-14 10s-11-3-14-10z"/><path d="M42 40h16M42 52h16"/>',
    "leaf": '<path d="M20 80C16 40 40 16 84 16c0 44-24 68-64 64z"/><path d="M20 80C36 60 50 46 66 34M40 60l-2-18M54 46l-2-14M40 60l18 2"/>',
    "code": '<path d="M34 30 14 50l20 20M66 30l20 20-20 20M56 20 44 80"/>',
    "chart": '<path d="M14 14v72h72"/><path d="M24 68l16-18 14 10 26-34"/><circle cx="40" cy="50" r="3"/><circle cx="54" cy="60" r="3"/><circle cx="80" cy="26" r="3"/>',
    "book": '<path d="M50 26C40 18 26 16 14 18v58c12-2 26 0 36 8 10-8 24-10 36-8V18c-12-2-26 0-36 8zM50 26v58"/><path d="M24 34c6 0 12 1 17 4M24 48c6 0 12 1 17 4M59 38c5-3 11-4 17-4M59 52c5-3 11-4 17-4"/>',
    "camera": '<rect x="12" y="30" width="76" height="50" rx="9"/><path d="M34 30l6-12h20l6 12"/><circle cx="50" cy="55" r="16"/><circle cx="50" cy="55" r="7"/>',
    "heart": '<path d="M50 84C20 64 12 48 14 36c3-18 27-21 36-4 9-17 33-14 36 4 2 12-6 28-36 48z"/><path d="M26 46h12l6-10 8 22 6-12h16"/>',
    "place": '<path d="M50 88C30 64 22 52 22 38a28 28 0 0 1 56 0c0 14-8 26-28 50z"/><circle cx="50" cy="38" r="10"/>',
    "gear": '<circle cx="50" cy="50" r="13"/><circle cx="50" cy="50" r="27"/><path d="M50 12v11M50 77v11M12 50h11M77 50h11M23 23l8 8M69 69l8 8M77 23l-8 8M31 69l-8 8"/>',
    "bag": '<path d="M20 34h60l6 52H14z"/><path d="M34 44V28a16 16 0 0 1 32 0v16"/>',
    "music": '<path d="M36 74V24l44-10v50"/><circle cx="26" cy="74" r="10"/><circle cx="70" cy="64" r="10"/><path d="M36 40l44-10"/>',
    "house": '<path d="M12 48 50 16l38 32"/><path d="M22 42v44h56V42"/><path d="M42 86V62h16v24"/>',
    "phone": '<rect x="28" y="8" width="44" height="84" rx="9"/><path d="M44 18h12M38 34h24M38 46h16M38 58h24"/><circle cx="50" cy="80" r="3"/>',
    "rocket": '<path d="M50 10c16 14 20 34 14 56H36c-6-22-2-42 14-56z"/><circle cx="50" cy="38" r="7"/><path d="M36 52 22 70l16-3M64 52l14 18-16-3M44 74l-3 14M50 74v18M56 74l3 14"/>',
    "shield": '<path d="M50 10 84 22v24c0 22-14 36-34 44-20-8-34-22-34-44V22z"/><path d="M34 50l12 12 22-26"/>',
    "clock": '<circle cx="50" cy="50" r="38"/><path d="M50 26v24l16 10M50 12v6M50 82v6M12 50h6M82 50h6"/>',
    "people": '<circle cx="36" cy="34" r="13"/><path d="M10 82c2-22 14-30 26-30s24 8 26 30"/><circle cx="68" cy="38" r="10"/><path d="M66 56c14-2 23 8 24 26"/>',
    "food": '<path d="M14 54h72a36 30 0 0 1-72 0z"/><path d="M34 90h32"/><path d="M34 42c-5-7 5-10 0-18M50 42c-5-7 5-10 0-18M66 42c-5-7 5-10 0-18"/>',
    "light": '<path d="M36 66c-20-14-14-50 14-50s34 36 14 50v8H36z"/><path d="M40 84h20M44 92h12M42 48l8 8 8-8M50 56v18"/>',
    "drape": '<path d="M30 12c10 8 30 8 40 0"/><path d="M30 12c-4 20 2 34 6 48M70 12c4 20-2 34-6 48"/><path d="M30 14c14 22 30 34 36 46M34 60h32l12 28H22z"/><path d="M38 60l-6 28M50 60v28M62 60l6 28M24 82h52"/>',
    "shoe": '<path d="M12 70V34c8 6 18 6 26-2l12 18c8 10 20 12 32 14 6 1 8 6 8 14H12z"/><path d="M12 78h78M44 42l-8 6M50 50l-8 6M57 56l-7 6"/>',
    "flower": '<circle cx="50" cy="36" r="8"/><path d="M50 28c-10-20 10-20 0 0M58 36c20-10 20 10 0 0M50 44c10 20-10 20 0 0M42 36c-20 10-20-10 0 0"/><path d="M50 58v32M50 78c-14 0-20-8-22-16 12 0 20 4 22 16zM50 72c12 0 18-7 20-14-11 0-18 4-20 14z"/>',
    "ring": '<circle cx="50" cy="62" r="26"/><circle cx="50" cy="62" r="19"/><path d="M38 20h24l8 10-20 16-20-16zM30 30h40M42 20l-4 10 12 16 12-16-4-10"/>',
    "chair": '<path d="M28 12h34v36H28zM24 48h46v12H24z"/><path d="M28 60l-4 28M66 60l4 28M36 60v18M58 60v18M36 22h18M36 32h18"/>',
    "bike": '<circle cx="24" cy="64" r="17"/><circle cx="76" cy="64" r="17"/><path d="M24 64l16-28h26l10 28M40 36l10 28h-26M50 64l16-28M62 26h10M66 36l-4-10M34 30h12"/>',
    "paw": '<path d="M50 48c14 0 24 14 24 26 0 10-10 12-24 12s-24-2-24-12c0-12 10-26 24-26z"/><ellipse cx="22" cy="46" rx="7" ry="10"/><ellipse cx="38" cy="26" rx="7" ry="11"/><ellipse cx="62" cy="26" rx="7" ry="11"/><ellipse cx="78" cy="46" rx="7" ry="10"/>',
    "tooth": '<path d="M50 24c-10-8-28-8-30 10-1 12 4 18 6 28 2 12 3 24 9 24 7 0 6-24 15-24s8 24 15 24c6 0 7-12 9-24 2-10 7-16 6-28-2-18-20-18-30-10z"/><path d="M34 34c2-4 6-5 9-4"/>',
    "cake": '<path d="M16 50h68v34H16zM16 62c8 8 14-6 22 0s14 6 22 0 14 2 24 0"/><path d="M34 50V34M50 50V34M66 50V34M34 26v2M50 26v2M66 26v2M10 84h80"/>',
    "tree": '<path d="M50 90V52M50 70l14-12M50 62L38 52"/><path d="M50 12c14 0 22 10 20 20 10 4 10 22-6 24H36c-16-2-16-20-6-24-2-10 6-20 20-20z"/>',
    "boat": '<path d="M12 62h76c-4 14-14 20-24 20H36c-10 0-20-6-24-20z"/><path d="M48 56V14c16 8 24 22 26 42zM42 56V26C32 34 26 44 24 56z"/><path d="M8 90c8-4 12 4 20 0s12 4 20 0 12 4 20 0 12 4 20 0"/>',
    "pill": '<rect x="14" y="36" width="72" height="28" rx="14" transform="rotate(-38 50 50)"/><path d="M39 28l22 44" transform="rotate(14 50 50)"/><path d="M30 60l12-9"/>',
    "ticket": '<path d="M10 30h80v14a7 7 0 0 0 0 14v14H10V58a7 7 0 0 0 0-14z"/><path d="M62 30v6M62 42v6M62 54v6M62 66v6M22 44h26M22 56h18"/>',
    "star": '<path d="M50 10l12 26 28 4-20 20 5 28-25-14-25 14 5-28-20-20 28-4z"/>',
}  # fmt: skip

_text = {"type": "string"}


def _object(**fields: Any) -> dict[str, Any]:
    return {"type": "object", "properties": fields, "required": list(fields)}


FORM = _object(
    name=_text, headline=_text, intro=_text, button=_text,
    colour={"type": "string", "enum": list(COLOURS)}, mode={"type": "string", "enum": ["dark", "light"]},
    look={"type": "string", "enum": list(looks.LOOKS)}, scene={"type": "string", "enum": list(SCENES)}, feeling={"type": "string", "enum": list(FEELINGS)}, drawing={"type": "string", "enum": list(DRAWINGS)},
    demo_title=_text, demo={"type": "array", "minItems": 3, "maxItems": 4, "items": _object(what=_text, state=_text)},
    words={"type": "array", "minItems": 4, "maxItems": 6, "items": _text},
    sections={"type": "array", "minItems": 3, "maxItems": 4, "items": _object(
        kind={"type": "string", "enum": list(KINDS)}, heading=_text,
        items={"type": "array", "minItems": 3, "maxItems": 4, "items": _object(title=_text, text=_text)})},
    closing=_text, closing_text=_text,
)  # fmt: skip

ASK = """You plan web pages. Fill in the plan for the page he asks for, all of it in {language}.
name: the name he gave, or a fitting short one. headline: 3 to 7 words about this very thing, that a person would really say; never "Welcome", "Discover" or "Elevate". intro: one warm, concrete sentence. button: 2 or 3 words.
look: the kind of design. product: software, apps and companies that make them. editorial: blogs, writers, news, law, books. table: restaurants, cafés, food. shop: things to buy. folio: one person's work. care: health, schools, charity. poster: music, events, sport, games. scene: anything else.
colour, scene, feeling, drawing: what fits the subject (tea or food: steam; code: grid; music: waves; night or space: stars; health: aurora). mode: dark for technology, night and food; light for shops, schools and health.
demo_title and demo: a small live window that shows the thing at work, such as orders arriving, lessons being ticked off or messages being answered. what: 2 to 5 words. state: 1 or 2 words.
words: names of what it offers, for a moving band.
sections: 3 or 4, each of another kind. list: what it offers. steps: how it goes, in order. cards: what makes it special. questions: what people ask, with answers. heading: 2 to 6 words. title: 1 to 4 words. text: one short, concrete sentence.
closing and closing_text: the last invitation.
Good headlines for other subjects: "Bread that wakes the street", "Shoes that forgive long walks", "রাত জেগে পড়ার দিন শেষ". Never use these examples themselves. Weak: "Authentic experience awaits", "Why choose us", "Quality you can trust". Say what one sees, hears, smells or saves.
Promise nothing he did not tell you: no "free", "offline", "guarantee", delivery times or awards.
If he speaks of Jinn: that is the AI assistant he builds for his own laptop, not a spirit.
Never make up prices, addresses, telephone numbers, opening hours, reviews or numbers of customers. Where one belongs, write it as [price], [address], [phone] or [hours]."""
CHANGE = """This is the plan of his web page. He wants it changed. Give the whole plan again with exactly that change, and leave everything else word for word as it is."""

_DIGITS = "0-9০-৯"
_FACTS = (  # what he did not say himself is a gap for him to fill, never an invention
    (re.compile(rf"(?:[৳$€£₹]\s?[{_DIGITS}][{_DIGITS},.]*|[{_DIGITS}][{_DIGITS},.]*\s?(?:টাকা|taka|tk\b|bdt|usd|dollars?|euros?|৳|\$))", re.I), "[price]"),
    (re.compile(rf"\+?[{_DIGITS}][{_DIGITS} -]{{8,}}[{_DIGITS}]"), "[phone]"),
    (re.compile(rf"[{_DIGITS}]{{1,2}}(?:[:.][{_DIGITS}]{{2}})?\s?(?:am|pm|টা)\b(?:\s?(?:-|–|to|থেকে)\s?[^.,।]{{0,12}}[{_DIGITS}]{{1,2}}(?:[:.][{_DIGITS}]{{2}})?\s?(?:am|pm|টা)?)?", re.I), "[hours]"),
    (re.compile(rf"[{_DIGITS}][{_DIGITS},.]*\s?(?:\+|%|k\b|percent|শতাংশ|জন\b|হাজার|লাখ)", re.I), "[number]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
)  # fmt: skip


def _honest(value: Any, said: str) -> Any:
    if isinstance(value, dict):
        return {k: _honest(v, said) for k, v in value.items()}
    if isinstance(value, list):
        return [_honest(v, said) for v in value]
    if isinstance(value, str):
        for pattern, gap in _FACTS:
            value = pattern.sub(lambda m: m[0] if m[0].strip() in said else gap, value)
        return re.sub(r"\s+", " ", re.sub(r"[*_#`]+", "", value)).strip()
    return value


def honest_html(page: str, said: str) -> str:
    """The same rule for a page that was written freely: only its visible words are looked at."""
    said = unicodedata.normalize("NFC", said)

    def words(found: re.Match) -> str:
        text = found[1]
        if re.fullmatch(rf"\s*[{_DIGITS}][{_DIGITS},.]*\s*", text) and text.strip() not in said and "data-count" not in page[max(0, found.start() - 80) : found.start() + 1]:
            return ">[price]<"
        return f">{_honest(text, said) if text.strip() and any(p.search(text) for p, _ in _FACTS) else text}<"

    kept: list[str] = []

    def keep(found: re.Match) -> str:
        kept.append(found[0])
        return f"\x00{len(kept) - 1}\x00"

    page = re.sub(r"(?is)<(style|script)\b.*?</\1>|<!--.*?-->", keep, page)
    page = re.sub(r">([^<]+)<", words, page)
    page = re.sub(r'(?i)href="(?:tel|mailto):[^"]*"', lambda m: m[0] if re.sub(r"\D", "", m[0])[-8:] in re.sub(r"\D", "", said) and "tel" in m[0] else 'href="#"', page)
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m[1])], page)


def look_over(page: str) -> list[str]:
    """What a strict designer would say about a page built on the kit."""
    say = []
    body = re.sub(r"(?is)<(style|script)\b.*?</\1>", "", page)
    text = lambda x: " ".join(re.sub(r"<[^>]+>", " ", x).split())  # noqa: E731
    title = text((re.search(r"(?is)<h1\b.*?</h1>", body) or [""])[0])
    name = text((re.search(r'(?is)<a class="brand".*?</a>', body) or [""])[0])
    if len(title.split()) < 3 or title.casefold() == name.casefold():
        say.append("The h1 is only a name. Make it a line of 3 to 7 words about what is special here.")
    if len(re.findall(r"<svg\b", body)) < 1 or not re.search(r"(?is)<svg\b(?:(?!</svg>).){350,}</svg>", body):
        say.append("Nothing is drawn. Draw one large, detailed inline SVG of the subject itself (10 or more shapes, stroke or fill var(--accent)), inside <div data-draw> or class float, and give it room.")
    parts = [x for x in ("bento", "steps", "pin", "details", "menu") if f'class="{x}' in body or f"<{x}" in body]
    if len(parts) < 3:
        say.append(f"It is short and flat: only {', '.join(parts) or 'plain text'}. Tell a longer story with at least three different parts out of .menu, .steps, .bento with tiles of different sizes, .pin and details.")
    if "<canvas" not in body:
        say.append("The first screen has no moving scene behind it (canvas data-scene).")
    if "fonts.googleapis" not in page:
        say.append("Load the display font from Google Fonts with a <link>, otherwise a plain system font is shown.")
    if re.search(r"(?i)\b(welcome to|elevate|seamless|unlock|discover the)\b|place an order", body):
        say.append("Some words could stand on any page. Say what only this one can say.")
    if "[" not in text(body) and re.search(r"(?i)price|menu|contact|address|মূল্য|ঠিকানা", body):
        say.append("Show [price], [address], [phone] or [hours] where he has to fill something in.")
    return say


def tidy(plan: dict[str, Any], said: str, request: str = "") -> dict[str, Any]:
    """The plan without invented facts, repeated sections or half-empty places."""
    plan = _honest(plan, unicodedata.normalize("NFC", said))
    sections, seen = [], set()
    for part in plan.get("sections", []):
        items = [x for x in part.get("items", []) if x.get("title")]
        names = {x["title"].casefold() for x in items}
        if part.get("kind") not in KINDS or not items or names <= seen:
            continue
        seen |= names
        if part["kind"] in {x["kind"] for x in sections}:  # every section looks different
            part["kind"] = next((k for k in ("cards", "list", "steps") if k not in {x["kind"] for x in sections}), "list")
        sections.append(part | {"items": items[:4]})
    plan["sections"] = sections[:4]
    rows = plan["demo"]
    if len({x["what"] for x in rows}) < len(rows):  # the same line three times shows nothing
        names = [*dict.fromkeys(plan["words"]), *(x["title"] for part in sections for x in part["items"])]
        for x, name in zip(rows, names):
            x["what"] = name
    request = request or said  # said is the whole conversation; an earlier page in it must not decide about this one
    plan["look"] = looks.choose(f"{request} {plan['name']}", plan.get("look", ""))
    subject = _means(f"{plan['name']} {request} {plan['headline']} {plan['intro']}", plan["drawing"])[0]
    plan["drawing"] = subject
    plan["scene"] = _FITS.get(subject, plan["scene"])
    plan["name"] = re.sub(r"(?i)[\s:|-]*\b(?:landing|home|web)?[ -]?(?:page|site|website|landing)$", "", plan["name"]).strip() or plan["name"]
    return plan


def _drawing(name: str, size: str, extra: str = "") -> str:
    return (
        f'<div data-draw {extra}><svg class="line" viewBox="0 0 100 100" style="width:{size}" fill="none" stroke="var(--accent)" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{DRAWINGS.get(name, DRAWINGS["star"])}</svg></div>'
    )


# Moving pictures, drawn by us: an idea shown at work instead of a stock photo. 400 × 300.
def _moving(kind: str, name: str) -> str:
    icon = lambda x, y, size: f'<g transform="translate({x - size / 2} {y - size / 2}) scale({size / 100})" stroke-width="{2.4 * 100 / size:.1f}">{DRAWINGS.get(name, DRAWINGS["star"])}</g>'  # noqa: E731
    if kind == "orbit":
        rings = "".join(
            f'<g transform="rotate({a} 200 150)"><path id="o{a}{name}" d="M50 150a150 {b} 0 1 0 300 0a150 {b} 0 1 0-300 0" class="faint"/>'
            f'<circle r="{r}" class="full"><animateMotion dur="{d}s" repeatCount="indefinite" path="M50 150a150 {b} 0 1 0 300 0a150 {b} 0 1 0-300 0"/></circle></g>'
            for a, b, r, d in ((-24, 58, 7, 9), (18, 82, 5, 13), (64, 46, 9, 17))
        )
        body = rings + '<circle cx="200" cy="150" r="52" class="plate"/>' + icon(200, 150, 62)
    elif kind == "bars":
        bars = "".join(f'<rect x="{42 + i * 36}" y="60" width="20" height="190" rx="10" class="beam" style="--d:{i * -0.37:.2f}s;--h:{(37 * (i + 2) ** 2 % 55 + 35) / 100}"/>' for i in range(9))
        body = bars + '<path d="M30 262h340" class="faint"/>'
    elif kind == "net":
        dots = [(70, 70), (330, 60), (60, 230), (340, 236), (200, 36), (200, 268)]
        lines = "".join(f'<path d="M200 150 {x} {y}" class="faint"/><circle r="5" class="full"><animateMotion dur="{2.6 + i * 0.5}s" begin="{-i * 0.7}s" repeatCount="indefinite" path="M{x} {y}L200 150"/></circle><circle cx="{x}" cy="{y}" r="15" class="plate"/><circle cx="{x}" cy="{y}" r="5" class="full"/>' for i, (x, y) in enumerate(dots))
        body = lines + '<circle cx="200" cy="150" r="46" class="plate"/>' + icon(200, 150, 54)
    elif kind == "layers":
        body = "".join(f'<path d="M200 {76 + i * 44} 340 {136 + i * 44} 200 {196 + i * 44} 60 {136 + i * 44}z" class="plate rise" style="--d:{i * -0.8}s"/>' for i in (2, 1, 0)) + f'<g class="rise">{icon(200, 132, 54)}</g>'
    elif kind == "pulse":
        body = "".join(f'<circle cx="200" cy="150" r="130" class="ring" style="--d:{-i * 1.1:.1f}s"/>' for i in range(4)) + '<circle cx="200" cy="150" r="50" class="plate"/>' + icon(200, 150, 60)
    elif kind == "route":
        way = "M40 236C90 90 150 260 200 160S310 40 356 92"
        body = f'<path d="{way}" class="faint" stroke-dasharray="2 12"/><path d="{way}" class="trace" pathLength="1"/><circle cx="40" cy="236" r="9" class="full"/><circle cx="356" cy="92" r="34" class="plate"/>{icon(356, 92, 40)}<circle r="8" class="full"><animateMotion dur="5s" repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines=".6 0 .3 1" path="{way}"/></circle>'
    else:  # ticks
        body = "".join(
            f'<g class="tick" style="--d:{i * 0.9}s"><rect x="60" y="{48 + i * 56}" width="280" height="42" rx="14" class="plate"/><path d="M80 {69 + i * 56}l7 8 13-16" class="mark"/><path d="M122 {69 + i * 56}h{(150, 190, 120, 170)[i]}" class="faint thick"/></g>'
            for i in range(4)
        )
    return f'<svg class="moving" viewBox="0 0 400 300" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>'


_FIGURES = ("orbit", "layers", "net", "pulse", "route", "bars", "ticks")
_MEANS = (  # what a card or a step is about decides its picture; the small brain guesses this badly
    ("clock", "clock|time|fast|quick|minute|wait|hour|সময়|দ্রুত|মিনিট", "pulse"), ("place", "deliver|location|map|place|street|near|address|ঠিকানা|ডেলিভারি|কোথায়|পৌঁছ|এলাকা", "route"),
    ("cup", r"tea|\bcha\b|chai|coffee|cup|drink|brew|চা(?![\u0980-\u09ff])|কফি|কাপ(?!ড)", "pulse"), ("food", "food|cook|kitchen|meal|dish|rice|recipe|biryani|snack|খাবার|রান্না|বিরিয়ানি|ভাত|নাস্তা", "pulse"),
    ("drape", "saree|sari|kantha|jamdani|shawl|scarf|silk|শাড়ি|জামদানি|কাঁথা|ওড়না", "layers"), ("cloth", "cloth|dress|shirt|fashion|wear|fabric|tailor|boutique|কাপড়|জামা|পাঞ্জাবি|পোশাক|ড্রেস|ফ্যাশন|বুটিক|পরা", "layers"),
    ("shoe", "shoe|sneaker|boot|sandal|walk|run(?:ning)?\\b|জুতা|স্যান্ডেল", "route"), ("flower", "flower|florist|bouquet|petal|rose|ফুল", "pulse"), ("ring", "jewel|ring\\b|gold\\b|necklace|earring|গয়না|আংটি|স্বর্ণ", "orbit"), ("chair", "furniture|chair|table\\b|sofa|wood|carpent|ফার্নিচার|চেয়ার|আসবাব", "layers"),
    ("bike", "bike|bicycle|cycl|motor|scooter|সাইকেল|বাইক", "route"), ("paw", "pet\\b|pets|dog|cat\\b|cats|vet\\b|animal|kitten|puppy|বিড়াল|কুকুর|পোষা|প্রাণী", "pulse"), ("tooth", "tooth|teeth|dent|smile|দাঁত|ডেন্টাল", "pulse"), ("pill", "medicine|vaccin|pharma|fever|allerg|infection|treat|ওষুধ|টিকা|জ্বর|ফার্মেসি", "pulse"),
    ("cake", "cake|bak(?:e|ery|ing)|pastry|birthday|cookie|sweet|dessert|কেক|বেকারি|মিষ্টি|জন্মদিন|পিঠা", "pulse"), ("tree", "tree|forest|wood(?:s|land)|camp|tent|field|গাছ|ক্যাম্প|মাঠ", "layers"), ("boat", "river|sea\\b|boat|ferry|fish|delta|ship\\b|water|নদী|নৌকা|সাগর|মাছ|লঞ্চঘাট", "route"), ("ticket", "ticket|event|festival|টিকেট|টিকিট|উৎসব|মেলা", "ticks"), ("leaf", "fresh|leaf|natur|organic|garden|green|plant|তাজা|পাতা|প্রকৃতি", "layers"), ("shield", "safe|secur|privat|trust|guarantee|নিরাপদ|বিশ্বাস|গোপন", "layers"),
    ("chart", "invoice|bill|money|account|grow|report|track|progress|analy|result|data|অগ্রগতি|ফলাফল|হিসাব|রিপোর্ট", "bars"), ("people", "team|people|friend|communit|together|family|customer|মানুষ|বন্ধু|পরিবার|আড্ডা|দল", "net"),
    ("book", "school|college|academy|coaching|tuition|learn|lesson|course|read|study|teach|book|class|স্কুল|কলেজ|একাডেমি|কোচিং|মাদ্রাসা|শেখ|শিখ|পড়|ক্লাস|কোর্স|বই", "ticks"), ("code", r"code|develop|software|\bapi\b|program|deploy|কোড|সফটওয়্যার|প্রোগ্রাম", "net"),
    ("camera", "photo|camera|film|video|shoot|ছবি|ক্যামেরা|ভিডিও", "orbit"), ("music", "music|song|sound|listen|গান|সুর|শোন", "bars"), ("bag", "shop|order|buy|cart|bag|price|sell|store|অর্ডার|কিন|দোকান|কেনা|দাম", "ticks"),
    ("heart", "health|care|love|doctor|patient|warm|hospital|clinic|nurse|newborn|baby|স্বাস্থ্য|যত্ন|ভালোবাস|ডাক্তার", "pulse"), ("phone", "call|phone|app|message|contact|কল|ফোন|অ্যাপ|মেসেজ|যোগাযোগ", "net"),
    ("house", "home|house|room|cozy|comfort|stay|ঘর|বাড়ি|বাসা", "layers"), ("rocket", "launch|start|begin|speed|space|শুরু|লঞ্চ", "route"), ("light", "idea|smart|design|creativ|think|plan|আইডিয়া|বুদ্ধি|ডিজাইন|পরিকল্পনা", "orbit"),
    ("gear", "setup|set up|custom|tool|machine|automat|repair|সেটআপ|মেশিন|মেরামত", "orbit"),
)  # fmt: skip


_FITS = {"cloth": "waves", "drape": "waves", "flower": "aurora", "cake": "steam", "boat": "waves", "cup": "steam", "food": "steam", "code": "grid", "chart": "grid", "phone": "grid", "music": "waves", "bag": "waves", "camera": "flow", "light": "flow", "heart": "aurora", "leaf": "aurora", "book": "stars", "rocket": "stars"}


@functools.lru_cache(maxsize=1)
def _meanings() -> list[tuple[str, re.Pattern[str], str]]:
    """English words count only from their beginning ("ring", not "during"); Bengali ones carry their endings."""
    found = []
    for name, words, figure in _MEANS:
        ways, depth = [""], 0
        for c in unicodedata.normalize("NFC", words):
            depth += (c == "(") - (c == ")")
            if c == "|" and not depth:
                ways.append("")
            else:
                ways[-1] += c
        found.append((name, re.compile("|".join(rf"\b(?:{w})" if w.isascii() else w for w in ways)), figure))
    return found


def _means(words: str, else_: str = "star") -> tuple[str, str]:
    said = unicodedata.normalize("NFC", words).lower()
    found = [(m.start(), n, name, figure) for n, (name, pattern, figure) in enumerate(_meanings()) if (m := pattern.search(said))]
    return min(found)[2:] if found else (else_, "")


def _section(part: dict[str, Any], n: int, seed: int, subject: str) -> str:
    e = html.escape
    items = part["items"]
    head = f'<div class="head"><h2 data-words>{e(part["heading"])}</h2></div>'
    kind = part["kind"]
    if kind == "list":
        rows = "".join(f'<li><span>{e(x["title"])}</span><i></i><small>{e(x["text"])}</small></li>' for x in items)
        body = f'{head}<ul class="menu" data-each>{rows}</ul>'
    elif kind == "steps":  # the picture stays while the story passes
        used: list[str] = []
        shows = ""
        for x in items:
            drawing, figure = _means(f"{x['title']} {x['text']}", subject)
            figure = next(f for f in (figure, *_FIGURES[seed % 7 :], *_FIGURES) if f and f not in used)
            used.append(figure)
            shows += f"<figure>{_moving(figure, drawing)}</figure>"
        rows = "".join(f'<div><h3>{e(x["title"])}</h3><p class="lead">{e(x["text"])}</p></div>' for x in items)
        body = f'{head}<div class="pin"><div class="stay">{shows}</div><div class="go">{rows}</div></div>'
    elif kind == "questions":
        rows = "".join(f'<details{" open" if i == 0 else ""}><summary>{e(x["title"])}</summary><p>{e(x["text"])}</p></details>' for i, x in enumerate(items))
        body = f'<div class="beside">{head}<div data-in>{rows}</div></div>'
    else:
        shapes = {3: ("wide", "", "full"), 4: ("wide", "", "", "wide") if seed % 2 else ("half", "half", "", "wide")}.get(len(items), ("half", "half"))
        tiles, used = "", []
        for x, shape in zip(items, shapes):
            drawing, figure = _means(f"{x['title']} {x['text']}", subject)
            if shape in ("wide", "full"):
                figure = next(f for f in (figure, *_FIGURES[(seed + 3) % 7 :], *_FIGURES) if f and f not in used)
                used.append(figure)
                art = f'<div class="show">{_moving(figure, drawing)}</div>'
            else:
                art = _drawing(drawing, "7.5rem", 'class="art"')
            tiles += f'<article class="tile {shape}{" beside-art" if shape in ("wide", "full") else ""}">{art}<div><h3>{e(x["title"])}</h3><p>{e(x["text"])}</p></div></article>'
        body = f'{head}<div class="bento" data-each>{tiles}</div>'
    return f'<section id="part-{n}"{" class=tint" if n % 2 else ""}><div class="wrap">{body}</div></section>'


def _in_look(look: str, plan: dict[str, Any], language: str, seed: int) -> str:
    e = html.escape
    hue, hue2 = COLOURS.get(plan["colour"], COLOURS["blue"])
    address, fonts = looks.fonts_of(look, seed)
    kept = json.dumps(plan | {"language": language}, ensure_ascii=False).replace("<", "\\u003c")
    inside = looks.body(look, plan, seed, moving=_moving, drawing=lambda name: DRAWINGS.get(name, DRAWINGS["star"]), means=_means, figures=_FIGURES)
    return f"""<!doctype html>
<html lang="{language}" data-mode="{plan['mode']}" data-look="{look}" style="--hue:{hue};--hue2:{hue2};{fonts}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(plan['name'])}</title>
<meta name="description" content="{e(plan['intro'])}">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{address.replace("&", "&amp;")}">
<!--jinn-look:{look}-->
<script type="application/json" id="jinn-page">{kept}</script>
</head>
<body>
{inside}
</body>
</html>
"""


def build(plan: dict[str, Any], language: str = "en") -> str:
    """One finished page. The same plan always gives the same page."""
    e = html.escape
    seed = zlib.crc32(plan["name"].encode())
    subject = plan["drawing"]
    look = plan.get("look", "scene")
    if look in looks.FONTS and plan["sections"]:
        return _in_look(look, plan, language, seed)
    hue, hue2 = COLOURS.get(plan["colour"], COLOURS["blue"])
    font, bengali, corner = FEELINGS.get(plan["feeling"], FEELINGS["bold"])
    parts = plan["sections"]
    brand = f'<a class="brand" href="#"><svg class="line" viewBox="0 0 100 100" fill="none" stroke="var(--accent)" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{DRAWINGS[subject]}</svg>{e(plan["name"])}</a>'
    links = "".join(f'<a href="#part-{i}">{e(p["heading"] if len(p["heading"]) < 24 else p["items"][0]["title"])}</a>' for i, p in enumerate(parts[:3]))
    rows = "".join(f'<div class="row"><span>{e(x["what"])}</span><span>{e(x["state"])}</span></div>' for x in plan["demo"])
    window = f'<div class="window" data-in="grow" data-tilt><header>{e(plan["demo_title"])}</header><div class="body" data-live="1400">{rows}</div></div>'
    window = f'<div class="stage" data-drift="0.06">{_moving(("orbit", "pulse", "net")[seed % 3], subject)}{window}</div>'
    words = plan["headline"].split()
    at = max(range(len(words)), key=lambda i: len(words[i])) if words else 0
    headline = " ".join(f'<span class="accent">{e(w)}</span>' if i == at else e(w) for i, w in enumerate(words))
    says = (
        f'<div class="words"><h1 data-words>{headline}</h1><p class="lead" data-in>{e(plan["intro"])}</p>'
        f'<div class="actions" data-in><a class="btn" href="#part-0">{e(plan["button"])}</a></div></div>'
    )
    split = seed % 3 != 0
    back = _drawing(subject, "min(44rem, 80vw)", 'class="back"')
    hero = (
        f'<section class="hero split"><canvas data-scene="{plan["scene"]}"></canvas><div class="wrap">{says}{window}</div></section>' if split
        else f'<section class="hero low"><canvas data-scene="{plan["scene"]}"></canvas>{back}<div class="wrap">{says}</div></section>'
    )  # fmt: skip
    demo = "" if split else f'<section><div class="wrap narrow">{window}</div></section>'
    band = "".join(f"<span>{e(w)}</span>" for w in plan["words"])
    middle = "".join(_section(p, i, seed, subject) for i, p in enumerate(parts))
    fonts = "&".join(f"family={f.replace(' ', '+')}:wght@400;500;600" if f != "Instrument Serif" else "family=Instrument+Serif" for f in (font, bengali, "Inter"))
    kept = json.dumps(plan | {"language": language}, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html>
<html lang="{language}" data-mode="{plan['mode']}" style="--hue:{hue};--hue2:{hue2};--chroma:{0.15 if hue < 100 else 0.17};--radius:{corner}px;--display:'{font}','{bengali}',sans-serif">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(plan['name'])}</title>
<meta name="description" content="{e(plan['intro'])}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fonts}&display=swap">
<!--jinn-kit-->
<script type="application/json" id="jinn-page">{kept}</script>
</head>
<body>
<header class="nav"><div class="wrap">{brand}{links}<a class="btn" href="#end">{e(plan['button'])}</a></div></header>
<main>
{hero}
<div class="band"><div>{band * 2}</div></div>
{demo}
{middle}
<section id="end"><div class="wrap"><div class="call" data-in="grow"><h2>{e(plan['closing'])}</h2><p class="lead">{e(plan['closing_text'])}</p><a class="btn" href="#">{e(plan['button'])}</a></div></div></section>
</main>
<footer class="foot"><div class="wrap"><span>{e(plan['name'])}</span><span>[address] · [phone]</span></div></footer>
</body>
</html>
"""


def plan_in(page: str) -> dict[str, Any] | None:
    found = re.search(r'<script type="application/json" id="jinn-page">(.*?)</script>', page, re.S)
    try:
        return json.loads(found[1]) if found else None
    except ValueError:
        return None


def ours(path: Any) -> bool:
    """Whether a page was drawn from a plan, so that the plan can be changed."""
    return bool(path and path.exists() and plan_in(path.read_text("utf-8")))


def gaps(plan: dict[str, Any]) -> list[str]:
    own = {"shop": ["[photo]", "[price]"], "folio": ["[photo]", "[email]"], "table": ["[price]", "[hours]"], "care": ["[hours]"]}.get(plan.get("look", ""), [])
    return list(dict.fromkeys([*re.findall(r"\[[^\]\n]{2,24}\]", json.dumps(plan, ensure_ascii=False).replace("[{", "").replace("}]", "")), *own, "[address]", "[phone]"]))


# ── The two tools of the brain on this laptop ─────────────────────────────


def _slips(plan: dict[str, Any]) -> int:
    """Words that slipped into another script, which both models do now and then in Bengali."""
    text = json.dumps(plan, ensure_ascii=False)
    count = len(re.findall(r"[\u0980-\u09ff][A-Za-z\u0900-\u0963]|[A-Za-z\u0900-\u0963][\u0980-\u09ff]|[\u3040-\u9fff\u0400-\u04ff]+", text))
    bengali = re.search(r"[\u0980-\u09ff]", plan["headline"])
    if bengali:
        count += len(re.findall(r"(?<![A-Za-z\[])[a-z]{4,}(?![A-Za-z\]])", " ".join(re.findall(r'"([^"]*[\u0980-\u09ff][^"]*)"', text))))
    return count + (2 if bengali and re.search(r"[a-z]{3}|[\u0900-\u0963]", plan["headline"]) else 0)


async def _fill(messages: list[dict[str, str]]) -> dict[str, Any]:
    """The local brain fills in the plan. Ollama does not let it leave the form."""
    import aiohttp

    from jinn import brain
    from jinn.memory import ONLY_HERE
    from jinn.tools import ToolError

    if not ONLY_HERE.get() and (key := brain.nvidia_key()):
        try:
            plans = []
            for _ in range(3):
                plans.append(await _fill_online(messages, key))
                if not _slips(plans[-1]):
                    break
            return min(plans, key=_slips)
        except (aiohttp.ClientError, TimeoutError, KeyError, ValueError, TypeError):
            pass  # the brain on this laptop does it then
    model = await brain.fitting(brain.MODEL)
    payload = {
        "model": model, "messages": messages, "format": FORM, "stream": False, "think": False, "keep_alive": hardware.keep(),
        "options": brain.how(brain.MODEL) | {"num_predict": 1900, "temperature": 0.6, "repeat_penalty": 1.08},
    }  # fmt: skip
    for _ in range(2):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=400, sock_connect=5)) as http:
                async with http.post(f"{brain.OLLAMA}/api/chat", json=payload) as resp:
                    answer = await resp.json()
            return json.loads(answer["message"]["content"])
        except (KeyError, ValueError):
            continue  # it ran out of room in the middle of the plan: once more
        except (aiohttp.ClientError, TimeoutError):
            break
    raise ToolError("The brain on this laptop could not finish the plan for the page. Try again")


async def _fill_online(messages: list[dict[str, str]], key: str) -> dict[str, Any]:
    import aiohttp

    from jinn import brain

    payload = {
        "model": brain.ONLINE_MODEL, "messages": messages, "temperature": 0.7, "max_tokens": 4000, "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {"type": "json_schema", "json_schema": {"name": "page", "schema": FORM}},
    }  # fmt: skip
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60, sock_connect=6)) as http:
        for _ in range(2):  # once more with the other one, when the large one is not there
            async with http.post(f"{brain.NVIDIA}/chat/completions", json=payload | {"model": brain.large()}, headers={"Authorization": f"Bearer {key}"}) as resp:
                if resp.status == 200:
                    text = (await resp.json())["choices"][0]["message"]["content"]
                    break
                if not brain.gone(brain.large(), resp.status):
                    raise ValueError(resp.status)
        else:
            raise ValueError("no online brain")
    plan = json.loads(text[text.index("{") : text.rindex("}") + 1])
    # A server that ignores the form is caught here, not in the middle of drawing the page.
    allowed = {"colour": COLOURS, "mode": ("dark", "light"), "scene": SCENES, "feeling": FEELINGS, "drawing": DRAWINGS}
    if set(FORM["required"]) - set(plan) or any(plan[k] not in v for k, v in allowed.items()):
        raise ValueError("not the form")
    return plan


def _language(text: str) -> str:
    asked = re.search(r"(?i)\b(?:in|into) (bangla|bengali|english)\b|(বাংলা(?:য়|তে)|ইংরেজিতে|ইংলিশে)", unicodedata.normalize("NFC", text))
    if asked:
        return "bn" if re.search(r"(?i)bang|beng|বাংলা", asked[0]) else "en"
    return "bn" if len(re.findall(r"[\u0980-\u09ff]+", text)) > len(re.findall(r"[A-Za-z]+", text)) else "en"


def _place(files: Any, request: str, name: str) -> Any:
    from jinn.tools import _FOLDER_WORDS

    said = unicodedata.normalize("NFC", request)
    # "I edit videos" names no folder; "in my Videos folder" does.
    folder = next((f for word, f in _FOLDER_WORDS.items() if re.search(rf"{word}স? ?ফোল্ডার|{word}স?ে(?![\u0980-\u09ff])|(?i:\b{f}\b (?:folder|e\b|ফোল্ডার))|(?i:\b(?:in|into|to|on|inside) (?:my |the )?{f}\b)", said)), "Documents/Jinn")
    folder = "Documents/Jinn" if folder == "Documents" else folder
    slug = re.sub(r"[^\w\u0980-\u09ff]+", "-", name.lower()).strip("-")[:40] or "page"
    for n in range(1, 100):
        path = files.path(f"{folder}/{slug}{'' if n == 1 else f'-{n}'}/index.html", must_exist=False)
        if not path.parent.exists():
            return path
    return path


def _question(files: Any, request: str) -> tuple[str, str] | None:
    from jinn.tools import in_own_folder

    if in_own_folder(files, _place(files, request, "page")):
        return None
    return "Make this web page?", f"A new page in Documents/Jinn, or the folder you named.\n\n{request[:400]}"


async def make_page(files: Any, request: str) -> Any:
    from jinn import desk, keep, tools

    language = _language(request)
    prompt = ASK.format(language="natural, spoken Bengali in Bengali script" if language == "bn" else "plain English")
    plan = tidy(await _fill([{"role": "system", "content": prompt}, {"role": "user", "content": request}]), files.said or request, request)
    path = _place(files, request, plan["name"])
    keep.save(path, tools.with_kit(build(plan, language)))
    files.mine.add(path)
    files.page = path
    shown = await desk.open_file(files, str(path))
    return _told(files, path, plan, "Made", shown.text)


async def change_page(files: Any, change: str) -> Any:
    from jinn import desk, keep, tools

    path = files.page
    plan = plan_in(path.read_text("utf-8")) if path and path.exists() else None
    if plan is None:
        raise tools.ToolError("There is no page of this conversation that can be changed this way. Use edit_file")
    language = plan.pop("language", "en")
    before = json.dumps(plan, ensure_ascii=False)
    new = _quick(plan, change)
    if new is None:
        look, subject = plan.get("look", "scene"), plan["drawing"]
        new = tidy(await _fill([{"role": "system", "content": CHANGE}, {"role": "user", "content": f"The plan:\n{before}\n\nHe says: {change}"}]), f"{files.said}\n{change}\n{before}")
        new |= {"look": looks.asked(change) or look, "drawing": subject}  # it stays the design it was, unless he wants another
    keep.save(path, tools.with_kit(build(new, language)), over=True, room=desk.UNDO)
    shown = await desk.open_file(files, str(path))
    return _told(files, path, new, "Changed", shown.text)


_NAMES = {
    "red": "লাল", "orange": "কমলা", "amber": "হলুদ|সোনালি|yellow|golden?", "green": "সবুজ", "teal": "ফিরোজা|turquoise", "sky": "আকাশি|cyan|light blue",
    "blue": "নীল", "violet": "বেগুনি|purple", "pink": "গোলাপি",
}  # fmt: skip


def _quick(plan: dict[str, Any], change: str) -> dict[str, Any] | None:
    """A new colour or dark and light need no thinking."""
    said = unicodedata.normalize("NFC", change).lower()
    if len(said.split()) > 14:
        return None
    new = dict(plan)
    for name in sorted(COLOURS, key=lambda c: c != "sky"):
        if re.search(rf"\b{name}\b|{_NAMES[name]}", said):
            new["colour"] = name
            break
    if re.search(r"\bdark\b|ডার্ক|অন্ধকার|কালো", said):
        new["mode"] = "dark"
    elif re.search(r"\b(?:light|white|bright)\b(?! blue)|লাইট|সাদা|উজ্জ্বল", said):
        new["mode"] = "light"
    if look := looks.asked(change):
        new["look"] = look
    for scene in SCENES:
        if re.search(rf"\b{scene}\b", said):
            new["scene"] = scene
    return new if new != plan else None


def _told(files: Any, path: Any, plan: dict[str, Any], did: str, shown: str) -> Any:
    from jinn.tools import Result

    empty = ", ".join(gaps(plan))
    text = f"{did} the page {files.show(path)}. {shown} He still has to fill in: {empty}."
    return Result(text, f"{did} the page [{files.handle(path)}]. To fill in: {empty}.", did, [files.show(path), f"To fill in: {empty}"])


WANTS_PAGE = re.compile(
    unicodedata.normalize("NFC", r"(?i)\b(?:make|create|build|design|develop|code|write|bana\w*)\b.{0,60}\b(?:web ?sites?|web ?pages?|landing ?pages?|portfolio|home ?page)\b|\b(?:web ?site|web ?page|landing ?page|portfolio)\b.{0,40}\b(?:bana\w*|banaw|toiri)\b|(?:ওয়েব ?সাইট|ওয়েব ?পেজ|ল্যান্ডিং ?পেজ|পোর্টফোলিও|হোম ?পেজ|website|web ?page|landing ?page|portfolio).{0,60}(?:বানা(?!নো|য়েছ|ইছ)|তৈরি(?! করা| করেছ)|ডিজাইন কর|ডেভেলপ|বানিয়ে|\b(?:create|design) (?:kor|koro|kore|করো|কর))")
)
WANTS_CHANGE = re.compile(
    unicodedata.normalize("NFC", r"(?i)\b(?:change|make it|make the|add|remove|replace|colou?r|bigger|darker|lighter|dark|light|section|headline|page|also|instead|fix)\b|বদল|পরিবর্তন|যোগ কর|বাদ দা|রঙ|রং|কালার|ডার্ক|লাইট|সেকশন|হেডলাইন|পেজ")
)

# A sentence that begins with looking for something, opening, closing or asking wants no new page and no change of one:
# "Find the website created by Freya and open it" drew eight new websites on 29 Dec 2026.
LOOKS_FIRST = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)^(?:(?:please|now|just|jinn|hey|ok(?:ay)?|can you|could you|i said|i want you to|and|then)[, ]+)*"
        r"(?:find|bring|open|show|display|pull up|get me|take me|go to|close|hide|exit|shut|minimi[sz]e|maximi[sz]e|refresh|reload|scroll|check|inspect|look|see|view|read|search|save|remember|extract|copy|move|download|delete|play|tell|explain|compare|test|verify|"
        r"who|whose|what|which|where|why|how|when|is|are|was|were|did|does|do you|have you)\b"
        r"|(?:remove|take away|get rid of|clear)\b.{0,30}\b(?:web ?page|web ?site|page|site|it|this|that)\b(?: (?:from|off) .{0,20})?\W*$",
    )
)
_ANOTHER = re.compile(r"(?i)\b(?:make|build|create|design|write) (?:me )?(?:a|an|another|one more|new)\b")


def wants_page(text: str) -> bool:
    """He asks for a new website, now, and for a kind that is drawn from a plan."""
    text = unicodedata.normalize("NFC", text).strip()
    return bool(WANTS_PAGE.search(text)) and not FREE.search(text) and not LOOKS_FIRST.match(text)


def wants_change(text: str, path: Any) -> bool:
    """He says what should be different on the page of this conversation."""
    text = unicodedata.normalize("NFC", text).strip()
    return len(text) < 200 and bool(WANTS_CHANGE.search(text)) and not LOOKS_FIRST.match(text) and not re.search(r"\?\s*$", text) and ours(path)


def _add_tools() -> None:
    from jinn.tools import TOOLS, Tool

    for tool in (
        Tool("make_page", "Design and build a NEW web page. Only when he asks for a new one. To find, bring, open or show one that exists use show_page", {"request": "everything he said about the page"}, make_page, "Designing the page", _question),
        Tool("change_page", "Change the web page made in this conversation", {"change": "what he wants changed"}, change_page, "Changing the page"),
    ):
        TOOLS[tool.name] = tool


FREE = re.compile(r"(?i)\b(?:game|calculator|dashboard|to-?do|tool|app|react|vue|next\.?js|tailwind|quiz|editor|clock|timer|plain html|from scratch|form)\b|গেম|ক্যালকুলেটর|ড্যাশবোর্ড|অ্যাপ|কুইজ")
_add_tools()

# "Make a website" says nothing about what it is for, so one short question comes first.
ASK_SUBJECT = ("কী নিয়ে ওয়েবসাইট হবে, আর নামটা কী? যেমন দোকান, পোর্টফোলিও, রেস্টুরেন্ট বা ব্লগ।", "What is the website about, and what is it called? For example a shop, a portfolio, a restaurant or a blog.")
_EMPTY_WORDS = set(
    unicodedata.normalize(
        "NFC",
        "make create build design write a an the my me i want you to for of with and or but it its that this should be have has like as well also please can could will would right now okay ok am is are giving give task new one just now then "
        "website websites web site page pages landing home name named advanced modern professional beautiful nice good great best cool amazing animation animations animated smooth gesture gestures effect effects responsive full complete proper high quality premium level simple small big "
        "jinn need lets let us in on by some very really more most look looking style html css file kind type ekta "
        "আমার আমাকে আমি একটা একটি তুমি তোমার আপনি জন্য ওয়েবসাইট ওয়েব সাইট পেজ পেইজ ল্যান্ডিং বানাও বানিয়ে বানাবা বানাতে বানান তৈরি করো কর করে করতে দাও দেন দিন চাই লাগবে সুন্দর ভালো আধুনিক প্রফেশনাল অ্যাডভান্সড নতুন এখন প্লিজ খুব মতো থাকবে অ্যানিমেশন হবে যেন এমন আর এবং ও সহ একদম",
    ).split()
)


def without_subject(text: str, said_before: str = "") -> bool:
    """Whether nothing in his words says what the page is about."""
    words = re.findall(r"[\w\u0980-\u09ff]+", unicodedata.normalize("NFC", text).casefold())
    return not [w for w in words if w not in _EMPTY_WORDS and len(w) > 1]
