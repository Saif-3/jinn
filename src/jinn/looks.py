"""Ways a web page can be built, chosen by what it is for.

A page kit with one skeleton makes every site the same site in another colour. So each look
here is a design of its own: what comes first, how loud the title is against the text, how
wide the lines are, which fonts, where colour is allowed, and what never appears. A shop
shows its goods first, a clinic the way to an appointment, a tool the tool itself.

    product    software and tools      quiet and exact, in the manner of Linear and Vercel
    editorial  reading                 a paper: serif, columns, rules, almost no colour
    table      eating and drinking     a coloured room and the menu card on the table
    shop       things to buy           the goods first, on plates of many tints
    folio      one person's work       a name as large as the window, then the list of work
    care       health, school, help    round, calm, and the way to get in touch at the top
    poster     music, events, games    blocks of full colour and letters that fill the window
    scene      everything else         the moving scene of page.py
"""

from __future__ import annotations

import html
import itertools
import re
import unicodedata
from typing import Any, Callable

# display font, text font, small technical font, the Bengali partner of the title and of the text
FONTS: dict[str, list[tuple[str, str, str, str, str]]] = {
    "product": [("Geist:wght@400;500;600", "Geist:wght@400;500;600", "Geist Mono:wght@400;500", "Anek Bangla:wght@400;500;600", "Noto Sans Bengali:wght@400;500;600"), ("Inter Tight:wght@400;500;600", "Inter:wght@400;500;600", "JetBrains Mono:wght@400;500", "Anek Bangla:wght@400;500;600", "Noto Sans Bengali:wght@400;500;600")],
    "editorial": [("Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400", "Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400", "Public Sans:wght@400;600", "Tiro Bangla", "Noto Serif Bengali:wght@400;500"), ("Playfair Display:ital,wght@0,400;0,600;1,400", "Source Serif 4:wght@400;600", "Libre Franklin:wght@400;600", "Noto Serif Bengali:wght@500;600", "Noto Serif Bengali:wght@400;500")],
    "table": [("Gloock", "Figtree:wght@400;500;600", "Figtree:wght@400;500;600", "Tiro Bangla", "Hind Siliguri:wght@400;500;600"), ("Chonburi", "Karla:wght@400;500;600", "Karla:wght@400;500;600", "Galada", "Hind Siliguri:wght@400;500;600"), ("Bagel Fat One", "Outfit:wght@400;500;600", "Outfit:wght@400;500;600", "Baloo Da 2:wght@700;800", "Baloo Da 2:wght@400;500;600")],
    "shop": [("Instrument Sans:wght@400;500;600", "Instrument Sans:wght@400;500;600", "Instrument Sans:wght@400;500;600", "Anek Bangla:wght@500;600", "Anek Bangla:wght@400;500;600"), ("Bodoni Moda:opsz,wght@6..96,400;6..96,500", "Jost:wght@400;500", "Jost:wght@400;500", "Noto Serif Bengali:wght@400;500", "Hind Siliguri:wght@400;500;600")],
    "folio": [("Familjen Grotesk:wght@400;500;600", "Familjen Grotesk:wght@400;500;600", "DM Mono:wght@400;500", "Anek Bangla:wght@500;600", "Anek Bangla:wght@400;500;600"), ("Syne:wght@600;700;800", "Hanken Grotesk:wght@400;500;600", "DM Mono:wght@400;500", "Anek Bangla:wght@600;700", "Anek Bangla:wght@400;500;600")],
    "care": [("Plus Jakarta Sans:wght@500;600;700", "Plus Jakarta Sans:wght@400;500;600", "Plus Jakarta Sans:wght@400;500;600", "Hind Siliguri:wght@600;700", "Hind Siliguri:wght@400;500;600"), ("Nunito:wght@600;700;800", "Nunito Sans:wght@400;600", "Nunito Sans:wght@400;600", "Baloo Da 2:wght@600;700", "Hind Siliguri:wght@400;500;600")],
    "poster": [("Anton", "Archivo:wght@400;500;600", "Archivo:wght@400;500;600", "Baloo Da 2:wght@700;800", "Hind Siliguri:wght@400;500;600"), ("Unbounded:wght@700;800;900", "Work Sans:wght@400;500;600", "Work Sans:wght@400;500;600", "Baloo Da 2:wght@700;800", "Hind Siliguri:wght@400;500;600")],
}  # fmt: skip

LOOKS = (*FONTS, "scene")

# What a request is about decides its look; his own words about style come before that.
_STYLE = (
    ("product", r"linear|vercel|stripe|notion|raycast|supabase|saas\b|minimal(?:ist)? tech", r""),
    ("editorial", r"magazine|newspaper|editorial|medium\.com|substack", r"ম্যাগাজিন|পত্রিকা"),
    ("poster", r"poster|brutalis|loud", r"পোস্টার"),
    ("folio", r"swiss|awwwards", r""),
)
_SURE = (  # "a landing page for a coffee app" is about an app, not about coffee
    ("folio", r"portfolio|resume\b|cv\b", r"পোর্টফোলিও"),
    ("product", r"apps?\b|software|saas\b|platform|chatbot", r"অ্যাপ|সফটওয়্যার|প্ল্যাটফর্ম"),
)
_ABOUT = (
    ("folio", r"portfolio|resume|cv\b|freelanc|photographer|videographer|illustrator|designer|my work|personal (?:site|website|page)|about me", r"পোর্টফোলিও|ফটোগ্রাফার|ডিজাইনার|আমার কাজ"),
    ("table", r"restaurant|cafe|café|coffee|tea\b|cha\b|chai|bakery|pizza|burger|biryani|kitchen|sweets?|juice|food|menu|dessert", r"রেস্টুরেন্ট|রেস্তোরাঁ|ক্যাফে|কফি|চায়ের|চা(?![\u0980-\u09ff])|বেকারি|বিরিয়ানি|খাবার|মিষ্টি|হোটেল|পিঠা"),
    ("care", r"clinic|hospital|doctor|dentist|dental|health|therap|yoga|pharmacy|school|college|university|academy|coaching|tuition|kindergarten|charity|ngo\b|foundation|volunteer|day ?care|pet|vet", r"ক্লিনিক|হাসপাতাল|ডাক্তার|ডেন্টাল|স্বাস্থ্য|ফার্মেসি|স্কুল|কলেজ|একাডেমি|কোচিং|মাদ্রাসা|ফাউন্ডেশন|সেবা"),
    ("poster", r"concert|festival|event|band|dj\b|party|gaming|esport|tournament|music|club|gym|fitness|sport|football|cricket|game", r"কনসার্ট|উৎসব|মেলা|অনুষ্ঠান|গেম|জিম|ফুটবল|ক্রিকেট|গানের"),
    ("shop", r"shop|store|boutique|fashion|cloth|dress|saree|sari|jewel|shoe|furniture|e-?commerce|sell|gift|cosmetic|perfume|watch(?:es)?\b|flower|florist|plants?\b|bike|bicycle", r"দোকান|শপ|বুটিক|ফ্যাশন|কাপড়|জামা|শাড়ি|গয়না|জুতা|ফার্নিচার|ফুলের|গাছের"),
    ("product", r"software|apps?\b|ai\b|start-?up|platform|api\b|developer|cloud|security|cyber|dashboard|analytics|crm\b|hosting|database|automation|tool\b|agency|it\b compan|fintech|crypto|jinn", r"সফটওয়্যার|অ্যাপ|স্টার্টআপ|প্ল্যাটফর্ম|এআই|আইটি|টেক"),
    ("editorial", r"blog|journal|news|writer|author|poet|book|library|history|museum|essay|law|lawyer|research", r"ব্লগ|খবর|সংবাদ|লেখক|কবি|কবিতা|বই|লাইব্রেরি|ইতিহাস|জাদুঘর|উকিল|আইন|গবেষণা"),
)  # fmt: skip


def _found(table: tuple, said: str) -> str:
    said = unicodedata.normalize("NFC", said).casefold()
    found = []
    for name, english, bengali in table:
        pattern = rf"\b(?:{english})" + (f"|{unicodedata.normalize('NFC', bengali)}" if bengali else "")
        if m := re.search(pattern, said):
            found.append((m.start(), name))
    return min(found)[1] if found else ""


def asked(said: str) -> str:
    """The look he names himself: "like Linear", "as a magazine"."""
    return _found(_STYLE, said)


def choose(said: str, guess: str = "") -> str:
    """The look for what he asked. guess: what the model proposed, used when his words do not say."""
    return asked(said) or _found(_SURE, said) or _found(_ABOUT, said) or (guess if guess in LOOKS else "scene")


def fonts_of(look: str, seed: int) -> tuple[str, str]:
    """The Google Fonts address, and the font variables for <html>."""
    display, text, mono, display_bn, text_bn = FONTS[look][seed % len(FONTS[look])]
    name = lambda f: f.split(":")[0]  # noqa: E731
    families = "&".join(f"family={f.replace(' ', '+')}" for f in dict.fromkeys((display, text, mono, display_bn, text_bn)))
    return (
        f"https://fonts.googleapis.com/css2?{families}&display=swap",
        f"--display:'{name(display)}','{name(display_bn)}',sans-serif;--text:'{name(text)}','{name(text_bn)}',system-ui,sans-serif;--mono:'{name(mono)}','{name(text_bn)}',monospace",
    )


class Parts:
    """The plan as small pieces of HTML, so that every look only has to arrange them."""

    def __init__(self, plan: dict[str, Any], seed: int, moving: Callable[[str, str], str], drawing: Callable[[str], str], means: Callable[[str, str], tuple[str, str]], figures: tuple[str, ...]):
        e = html.escape
        self.plan, self.seed, self.moving, self.drawing = plan, seed, moving, drawing
        self.name, self.headline, self.intro, self.button = (e(plan[k]) for k in ("name", "headline", "intro", "button"))
        self.closing, self.closing_text = e(plan["closing"]), e(plan["closing_text"])
        self.subject = plan["drawing"]
        self.words = [e(w) for w in plan["words"]]
        self.demo = [(e(x["what"]), e(x["state"])) for x in plan["demo"]]
        self.demo_title = e(plan["demo_title"])
        self.sections = []
        used: list[str] = []
        for n, part in enumerate(plan["sections"]):
            items = []
            for x in part["items"]:
                picture, figure = means(x["title"], "")  # what it is called says more than what is said about it
                picture, figure = (picture, figure) if picture else means(x["text"], self.subject)
                figure = next((f for f in (figure, *figures[(seed + n) % len(figures) :], *figures) if f and f not in used), figures[len(used) % len(figures)])
                used.append(figure)
                items.append({"title": e(x["title"]), "text": e(x["text"]), "picture": picture, "figure": figure})
            self.sections.append({"n": n, "id": f"part-{n}", "kind": part["kind"], "heading": e(part["heading"]), "items": items})

    def art(self, name: str = "") -> str:
        return f'<svg class="art" viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{self.drawing(name or self.subject)}</svg>'

    def links(self, most: int = 3) -> str:
        return "".join(f'<a href="#{s["id"]}">{s["heading"] if len(html.unescape(s["heading"])) < 24 else s["items"][0]["title"]}</a>' for s in self.sections[:most])

    def questions(self, s: dict) -> str:
        return "".join(f'<details{" open" if i == 0 else ""}><summary>{x["title"]}</summary><p>{x["text"]}</p></details>' for i, x in enumerate(s["items"]))


def body(look: str, plan: dict[str, Any], seed: int, **tools: Any) -> str:
    return {"product": _product, "editorial": _editorial, "table": _table, "shop": _shop, "folio": _folio, "care": _care, "poster": _poster}[look](Parts(plan, seed, **tools))


# ── product ───────────────────────────────────────────────────────────────
def _product(p: Parts) -> str:
    more = [x["title"] for s in p.sections[1:] for x in s["items"]][: max(0, 7 - len(p.demo))]
    side = "".join(f'<li{" class=on" if i == 0 else ""}>{w}</li>' for i, w in enumerate(p.words[:6]))
    rows = "".join(f'<div class="line"><i></i><span>{a}</span><em>{b}</em></div>' for a, b in [*p.demo, *((m, "") for m in more)])
    first = p.sections[0]["items"][0] if p.sections else {"title": p.name, "text": p.intro, "figure": "net", "picture": p.subject}
    frame = f"""<div class="frame" data-in="rise"><aside><b>{p.name}</b><ul>{side}</ul></aside>
<div class="list"><header>{p.demo_title}</header><div data-live="1700">{rows}</div></div>
<div class="detail"><small>{p.demo[0][0]}</small><h3>{first["title"]}</h3><p>{first["text"]}</p>{p.moving(first["figure"], p.subject)}</div></div>"""
    out = []
    for s in p.sections:
        head = f'<h2>{s["heading"]}</h2>'
        if s["kind"] == "cards":
            cells = "".join(f'<article>{p.moving(x["figure"], x["picture"])}<p><b>{x["title"]}.</b> {x["text"]}</p></article>' for x in s["items"])
            inner = f'{head}<div class="cells n{len(s["items"])}">{cells}</div>'
        elif s["kind"] == "steps":
            tabs = "".join(f'<li><button type="button" aria-pressed="{str(i == 0).lower()}"><b>{x["title"]}</b><span>{x["text"]}</span></button></li>' for i, x in enumerate(s["items"]))
            views = "".join(f'<figure{" class=on" if i == 0 else ""}>{p.moving(x["figure"], x["picture"])}</figure>' for i, x in enumerate(s["items"]))
            inner = f'{head}<div class="turns" data-turns><ol>{tabs}</ol><div class="view">{views}</div></div>'
        elif s["kind"] == "questions":
            inner = f'<div class="two">{head}<div>{p.questions(s)}</div></div>'
        else:
            lines = "".join(f'<li><b>{x["title"]}</b><span>{x["text"]}</span></li>' for x in s["items"])
            inner = f'<div class="two">{head}<ul class="spec">{lines}</ul></div>'
        out.append(f'<section id="{s["id"]}"><div class="wrap">{inner}</div></section>')
    return f"""<header class="nav"><div class="wrap"><a class="brand" href="#">{p.art()}{p.name}</a><nav>{p.links()}</nav><a class="btn small" href="#end">{p.button}</a></div></header>
<main><section class="hero"><div class="wrap"><h1>{p.headline}</h1><p class="lead">{p.intro}</p><div class="actions"><a class="btn" href="#end">{p.button}</a><a class="text" href="#part-0">{p.sections[0]["heading"] if p.sections else ""}</a></div></div><div class="wrap">{frame}</div></section>
{"".join(out)}
<section id="end" class="end"><div class="wrap"><h2>{p.closing}</h2><p class="lead">{p.closing_text}</p><a class="btn" href="#">{p.button}</a></div></section></main>
<footer><div class="wrap"><span class="brand">{p.art()}{p.name}</span><div>{p.links(4)}</div><div><span>[email]</span><span>[address]</span></div></div></footer>"""


# ── editorial ─────────────────────────────────────────────────────────────
def _editorial(p: Parts) -> str:
    out = []
    for s in p.sections:
        if s["kind"] == "questions":
            inner = "".join(f'<div class="qa"><h3>{x["title"]}</h3><p>{x["text"]}</p></div>' for x in s["items"])
            block = f'<h2>{s["heading"]}</h2><div class="qas">{inner}</div>'
        elif s["kind"] == "cards":
            lead, *rest = s["items"]
            others = "".join(f'<article><h3>{x["title"]}</h3><p>{x["text"]}</p></article>' for x in rest)
            block = f'<h2>{s["heading"]}</h2><div class="front"><article class="lead-story"><figure>{p.art(lead["picture"])}</figure><h3>{lead["title"]}</h3><p>{lead["text"]}</p></article><div>{others}</div></div>'
        elif s["kind"] == "steps":
            block = f'<h2>{s["heading"]}</h2><ol class="chapters">' + "".join(f'<li><h3>{x["title"]}</h3><p>{x["text"]}</p></li>' for x in s["items"]) + "</ol>"
        else:
            block = f'<h2>{s["heading"]}</h2><ul class="contents">' + "".join(f'<li><a href="#end"><b>{x["title"]}</b><span>{x["text"]}</span></a></li>' for x in s["items"]) + "</ul>"
        out.append(f'<section id="{s["id"]}" class="{s["kind"]}"><div class="wrap">{block}</div></section>')
    return f"""<header class="mast"><div class="wrap"><a class="title" href="#">{p.name}</a><nav>{p.links(4)}<a href="#end">{p.button}</a></nav></div></header>
<main><section class="opening"><div class="wrap"><h1>{p.headline}</h1><figure data-draw>{p.art()}</figure><p class="lead">{p.intro}</p></div></section>
{"".join(out)}
<section id="end" class="colophon"><div class="wrap"><h2>{p.closing}</h2><p>{p.closing_text}</p><a class="btn" href="#">{p.button}</a></div></section></main>
<footer><div class="wrap"><span>{p.name}</span><span>[address]</span><span>[email]</span></div></footer>"""


# ── table: food and drink ─────────────────────────────────────────────────
def _table(p: Parts) -> str:
    dishes = next((s for s in p.sections if s["kind"] == "list"), p.sections[0])
    card = "".join(f'<li><div><b>{x["title"]}</b><i></i><em>[price]</em></div><span>{x["text"]}</span></li>' for x in dishes["items"])
    out = []
    for s in p.sections:
        if s is dishes:
            continue
        if s["kind"] == "questions":
            block = f'<div class="ask"><h2>{s["heading"]}</h2><div>{p.questions(s)}</div></div>'
        elif s["kind"] == "steps":
            block = f'<h2>{s["heading"]}</h2><ol class="way">' + "".join(f'<li>{p.art(x["picture"])}<h3>{x["title"]}</h3><p>{x["text"]}</p></li>' for x in s["items"]) + "</ol>"
        else:
            block = f'<h2>{s["heading"]}</h2><div class="plates">' + "".join(f'<article>{p.art(x["picture"])}<h3>{x["title"]}</h3><p>{x["text"]}</p></article>' for x in s["items"]) + "</div>"
        out.append(f'<section id="{s["id"]}" class="{s["kind"]}"><div class="wrap">{block}</div></section>')
    return f"""<header class="nav"><div class="wrap"><nav>{p.links(2)}</nav><a class="brand" href="#">{p.name}</a><a class="btn" href="#end">{p.button}</a></div></header>
<main><section class="room"><canvas data-scene="steam"></canvas><div class="wrap"><h1>{p.headline}</h1><div class="under"><p class="lead">{p.intro}</p><div data-draw>{p.art()}</div></div></div></section>
<section id="{dishes["id"]}" class="card-on-table"><div class="wrap"><div class="card"><h2>{dishes["heading"]}</h2><ul>{card}</ul></div><dl><div><dt>{p.art("clock")}</dt><dd>[hours]</dd></div><div><dt>{p.art("place")}</dt><dd>[address]</dd></div><div><dt>{p.art("phone")}</dt><dd>[phone]</dd></div></dl></div></section>
{"".join(out)}
<section id="end" class="last"><div class="wrap"><h2>{p.closing}</h2><p class="lead">{p.closing_text}</p><a class="btn" href="#">{p.button}</a></div></section></main>
<footer><div class="wrap"><span class="brand">{p.name}</span><span>[address]</span><span>[phone]</span><span>[hours]</span></div></footer>"""


# ── shop ──────────────────────────────────────────────────────────────────
def _shop(p: Parts) -> str:
    goods = next((s for s in p.sections if s["kind"] == "list"), p.sections[0])
    shelf = "".join(f'<li><a href="#end"><figure style="--t:{i}">{p.art(p.subject)}<small>[photo]</small></figure><div><b>{x["title"]}</b><em>[price]</em></div><span>{x["text"]}</span></a></li>' for i, x in enumerate(goods["items"]))
    out = []
    for s in p.sections:
        if s is goods:
            continue
        if s["kind"] == "questions":
            block = f'<div class="ask"><h2>{s["heading"]}</h2><div>{p.questions(s)}</div></div>'
        elif s["kind"] == "steps":
            block = f'<h2>{s["heading"]}</h2><ol class="row-of">' + "".join(f'<li><h3>{x["title"]}</h3><p>{x["text"]}</p></li>' for x in s["items"]) + "</ol>"
        else:
            lead, *rest = s["items"]
            block = f'<div class="look"><figure>{p.moving(lead["figure"], p.subject)}</figure><div><h2>{s["heading"]}</h2>' + "".join(f'<article><h3>{x["title"]}</h3><p>{x["text"]}</p></article>' for x in s["items"]) + "</div></div>"
        out.append(f'<section id="{s["id"]}" class="{s["kind"]}"><div class="wrap">{block}</div></section>')
    kinds = "".join(f"<a href='#{goods['id']}'>{w}</a>" for w in p.words)
    return f"""<header class="nav"><div class="wrap"><a class="brand" href="#">{p.name}</a><nav>{p.links()}</nav><a class="bag" href="#end" aria-label="{p.button}">{p.art("bag")}</a></div></header>
<main><section class="window-front"><div class="plate"><div data-draw>{p.art()}</div></div><div class="say"><h1>{p.headline}</h1><p class="lead">{p.intro}</p><a class="btn" href="#{goods["id"]}">{p.button}</a></div></section>
<div class="kinds"><div class="wrap">{kinds}</div></div>
<section id="{goods["id"]}" class="goods"><div class="wrap"><h2>{goods["heading"]}</h2><ul class="shelf n{len(goods["items"])}">{shelf}</ul></div></section>
{"".join(out)}
<section id="end" class="last"><div class="wrap"><h2>{p.closing}</h2><p class="lead">{p.closing_text}</p><a class="btn" href="#">{p.button}</a></div></section></main>
<footer><div class="wrap"><span class="brand">{p.name}</span><nav>{p.links(4)}</nav><span>[address]</span><span>[phone]</span></div></footer>"""


# ── folio: one person's work ──────────────────────────────────────────────
def _folio(p: Parts) -> str:
    out = []
    for s in p.sections:
        if s["kind"] == "cards":
            block = f'<h2>{s["heading"]}</h2><div class="pieces">' + "".join(f'<article><figure>{p.art(x["picture"])}<small>[photo]</small></figure><h3>{x["title"]}</h3><p>{x["text"]}</p></article>' for x in s["items"]) + "</div>"
        elif s["kind"] == "questions":
            block = f'<div class="aside"><h2>{s["heading"]}</h2><div>{p.questions(s)}</div></div>'
        elif s["kind"] == "steps":
            block = f'<div class="aside"><h2>{s["heading"]}</h2><ol>' + "".join(f'<li><h3>{x["title"]}</h3><p>{x["text"]}</p></li>' for x in s["items"]) + "</ol></div>"
        else:
            block = f'<h2>{s["heading"]}</h2><ul class="index">' + "".join(f'<li><a href="#end"><b>{x["title"]}</b><span>{x["text"]}</span>{p.art(x["picture"])}</a></li>' for x in s["items"]) + "</ul>"
        out.append(f'<section id="{s["id"]}" class="{s["kind"]}"><div class="wrap">{block}</div></section>')
    return f"""<header class="nav"><div class="wrap"><a href="#">{p.name}</a><nav>{p.links()}<a href="#end">{p.button}</a></nav></div></header>
<main><section class="name"><div class="wrap"><h1 data-fill>{p.name}</h1><div class="who"><p class="says">{p.headline}</p><p class="lead">{p.intro}</p></div></div></section>
{"".join(out)}
<section id="end" class="write"><div class="wrap"><p>{p.closing_text}</p><a href="#"><h2>{p.closing}</h2></a><div><span>[email]</span><span>[phone]</span></div></div></section></main>"""


# ── care: health, schools, help ───────────────────────────────────────────
def _care(p: Parts) -> str:
    rows = "".join(f"<li><span>{a}</span><em>{b}</em></li>" for a, b in p.demo)
    out = []
    for s in p.sections:
        if s["kind"] == "questions":
            block = f'<div class="ask"><h2>{s["heading"]}</h2><div>{p.questions(s)}</div></div>'
        elif s["kind"] == "steps":
            block = f'<h2>{s["heading"]}</h2><ol class="path n{len(s["items"])}">' + "".join(f'<li><h3>{x["title"]}</h3><p>{x["text"]}</p></li>' for x in s["items"]) + "</ol>"
        elif s["kind"] == "cards":
            block = f'<div class="with-picture"><figure>{p.moving(s["items"][0]["figure"], p.subject)}</figure><div><h2>{s["heading"]}</h2><ul>' + "".join(f'<li>{p.art(x["picture"])}<div><h3>{x["title"]}</h3><p>{x["text"]}</p></div></li>' for x in s["items"]) + "</ul></div></div>"
        else:
            block = f'<h2>{s["heading"]}</h2><ul class="help">' + "".join(f'<li>{p.art(x["picture"])}<h3>{x["title"]}</h3><p>{x["text"]}</p></li>' for x in s["items"]) + "</ul>"
        out.append(f'<section id="{s["id"]}" class="{s["kind"]}"><div class="wrap">{block}</div></section>')
    return f"""<header class="nav"><div class="wrap"><a class="brand" href="#">{p.art()}{p.name}</a><nav>{p.links()}</nav><a class="call-us" href="#end">{p.art("phone")}[phone]</a></div></header>
<main><section class="welcome"><div class="wrap"><div><h1>{p.headline}</h1><p class="lead">{p.intro}</p><a class="btn" href="#end">{p.button}</a></div><div class="today"><h3>{p.demo_title}</h3><ul data-live="2200">{rows}</ul><a class="btn" href="#end">{p.button}</a></div></div></section>
{"".join(out)}
<section id="end" class="reach"><div class="wrap"><div class="panel"><div><h2>{p.closing}</h2><p class="lead">{p.closing_text}</p></div><dl><div><dt>{p.art("phone")}</dt><dd>[phone]</dd></div><div><dt>{p.art("place")}</dt><dd>[address]</dd></div><div><dt>{p.art("clock")}</dt><dd>[hours]</dd></div></dl></div></div></section></main>
<footer><div class="wrap"><span>{p.name}</span><span>[address]</span></div></footer>"""


# ── poster: music, events, games ──────────────────────────────────────────
def _lines(text: str) -> list[str]:
    """Two or three lines of nearly the same length, so that each fills the width without shouting over the others."""
    words = text.split()
    best = [text]
    for cuts in itertools.chain(itertools.combinations(range(1, len(words)), 1), itertools.combinations(range(1, len(words)), 2)):
        lines = [" ".join(words[a:b]) for a, b in zip((0, *cuts), (*cuts, len(words)))]
        uneven = lambda ls: (max(map(len, ls)) - min(map(len, ls))) / max(map(len, ls)) + abs(max(map(len, ls)) - 11) / 14  # noqa: E731
        if uneven(lines) < uneven(best):
            best = lines
    return best


def _poster(p: Parts) -> str:
    out = []
    for s in p.sections:
        if s["kind"] == "questions":
            block = f'<h2>{s["heading"]}</h2><div class="asks">{p.questions(s)}</div>'
        elif s["kind"] == "steps":
            block = f'<h2>{s["heading"]}</h2><ol>' + "".join(f'<li><h3>{x["title"]}</h3><p>{x["text"]}</p></li>' for x in s["items"]) + "</ol>"
        elif s["kind"] == "cards":
            block = f'<h2>{s["heading"]}</h2><div class="stickers">' + "".join(f'<article>{p.art(x["picture"])}<h3>{x["title"]}</h3><p>{x["text"]}</p></article>' for x in s["items"]) + "</div>"
        else:
            block = f'<h2>{s["heading"]}</h2><ul class="bill">' + "".join(f'<li><b>{x["title"]}</b><span>{x["text"]}</span></li>' for x in s["items"]) + "</ul>"
        out.append(f'<section id="{s["id"]}" class="{s["kind"]} block-{s["n"] % 3}"><div class="wrap">{block}</div></section>')
    shout = "".join(f"<span data-fill>{html.escape(line)}</span>" for line in _lines(html.unescape(p.headline)))
    band = "".join(f"<span>{w}</span>" for w in p.words)
    return f"""<header class="nav"><div class="wrap"><a class="brand" href="#">{p.name}</a><nav>{p.links()}</nav></div></header>
<main><section class="shout"><div class="wrap"><h1>{shout}</h1><div class="foot-of"><p class="lead">{p.intro}</p><a class="btn" href="#end">{p.button}</a><div class="turning">{p.art()}</div></div></div></section>
<div class="band"><div>{band * 2}</div></div>
{"".join(out)}
<section id="end" class="last"><div class="wrap"><h2><span data-fill>{p.closing}</span></h2><p class="lead">{p.closing_text}</p><a class="btn" href="#">{p.button}</a></div></section></main>
<footer><div class="wrap"><span>{p.name}</span><span>[address]</span><span>[phone]</span></div></footer>"""
