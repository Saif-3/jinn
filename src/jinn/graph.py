"""One net out of everything that Jinn knows, and what the outcomes teach about it.

1 Jan 2027, Saif: take what is good in Graphify into Jinn, “Give Jinn a knowledge graph, self improving”. Until then each kind of knowledge
lay in a drawer of its own: tasks and how they ended, rules he taught, facts, notes, manuals of tools, parts built from nothing, its
own code. A wish that was new in its words found nothing, though its half was known in three drawers.

Taken from Graphify (github.com/Graphify-Labs/graphify, Apache-2.0) are ideas, no code: a net that can be walked instead of a list of
similar texts; every line says whether it was READ or CONCLUDED; a way is only as sure as its weakest step; groups, hubs and surprising
connections; and that outcomes are weighed, not counted: good is plus, wrong is minus, and after thirty days a thing weighs half.

1. build     No model. Things (wishes, tools, rules, facts, notes, manuals, parts, code) and the words that several of them share.
2. reflect   For every word and every tool: did it go well? Twice well from different tasks makes a way “proven”. Once is “tried”. Both
             good and wrong is “disputed”, and the newer outcome weighs more. Only wrong, twice, is a dead end.
3. examine   Before it may advise, the net is built from the older tasks alone and has to say what the newer ones needed. The figure is
             kept, and below six of ten right it stays silent.
4. grow      Words that stand in many failures and have no manual, rule or proven way are its gaps. When a gap is a program of his
             computer, its manual is read next (tooling.py). So a mistake chooses what is learned.
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from . import deeds, guard
from .deeds import _LOOKING, _core
from .system import place
from .tools import TOOLS, Files, Result, Tool, ToolError

ROOT = place.DATA / "graph"
HALF, TWICE, RIGHT = 30.0, 2, 0.6  # days until an outcome weighs half; tasks that make a way proven; how often it has to be right
KINDS = {"wish": ("wishes", "তোমার কথা"), "tool": ("tools", "টুল"), "rule": ("rules he taught", "শেখানো নিয়ম"), "fact": ("facts", "তথ্য"), "note": ("notes", "নোট"), "manual": ("manuals", "ম্যানুয়াল"), "part": ("parts built", "নিজের বানানো অংশ"), "code": ("own code", "নিজের কোড"), "word": ("words", "শব্দ")}
_READ, _CONCLUDED = "read", "concluded"
_NOT_A_WORD = re.compile(r"\d+|\w|.{31,}")
_COMMON = set("open show make get want need file folder thing something use using used new old good bad yes not are was were have has had will would should what which when where how why who all any some one two then than into out about also only more most very like his her its your our their he she we us them they there here do does did done say said tell told know think look see let go come give take put keep try help".split())
_COMMON |= {unicodedata.normalize("NFC", w) for w in "আমি তুমি আপনি সে তার তোমার আপনার আমাদের করতে করে করছি করছে করেছি করেছ করলে হয় হলে হয়ে হবে হয়েছে আছে নেই ছিল কি কী কে কেন কোন কোথায় কখন কীভাবে কিভাবে তো না হ্যাঁ আর ও এবং বা যে যা সেটা এই ওই সব কিছু জন্য থেকে দিয়ে নিয়ে পারো পারি পারছি চাই চাচ্ছি বলো বলছি বলে লিখে বুঝতে দেখো দেখি এখানে ওখানে তাহলে এরকম মতো ami tumi tomar amar amader kore korte korbo hoy hobe ache nai ki ke keno kon kothay to na ar ba je ja seta ei oi sob kichu jonno theke diye niye ta ti er te".split()}


def _words(text: str) -> set[str]:
    return {w for w in _core(text) if not _NOT_A_WORD.fullmatch(w) and w not in _COMMON}


# ── Building ──────────────────────────────────────────────────────────────


def _things() -> list[dict[str, Any]]:
    """Everything with a name of its own. ties: (to, what for, read or concluded)."""
    from . import apprentice, scratch, tooling
    from .knowledge import NOTES

    out: list[dict[str, Any]] = []

    def put(id: str, kind: str, name: str, text: str, at: float = 0, ties: list[tuple[str, str, str]] | None = None) -> None:
        out.append({"id": id, "kind": kind, "name": " ".join(guard.clean(name).split())[:110], "words": sorted(_words(text)), "time": int(at), "ties": ties or []})

    for t in TOOLS.values():
        put(f"tool:{t.name}", "tool", t.name, f"{t.name.replace('_', ' ')} {t.description[:300]}")
    for r in deeds.DEEDS.rows(120):
        if r.get("good") is not None:
            put(f"wish:{r['id']}", "wish", r["asked"], r["asked"], r["time"], [(f"tool:{s['tool']}", "worked with" if r["good"] and s["ok"] else "failed with", _READ) for s in r.get("steps", []) if s["tool"] in TOOLS])
    for r in apprentice.lessons():
        put(f"rule:{r['id']}", "rule", r["rule"], f"{r['rule']} {' '.join(map(str, r.get('wishes', [])[:6] if isinstance(r.get('wishes'), list) else []))}", r.get("time", 0), [(f"tool:{s.get('tool')}", "says to use", _READ) for s in r.get("steps") or [] if isinstance(s, dict) and s.get("tool") in TOOLS])
    for c in tooling.cards():
        put(f"manual:{c['name']}", "manual", c["name"], f"{c['name']} {c['about']} {' '.join(u['do'] for u in c['uses'])}", c.get("time", 0), [("tool:use_tool", "is worked with by", _READ)] + ([(f"part:{c['own']['id']}", "was rebuilt as", _READ)] if c["own"].get("proven") else []))
    have = scratch.proven()
    for p in scratch.parts().values():
        if p.id in have:
            put(f"part:{p.id}", "part", p.name, f"{p.name} {p.spec[:260]}", scratch.book().get(p.id, {}).get("time", 0), [(f"part:{n}", "stands on", _READ) for n in p.needs if n in have])
    NOTES.load()
    for n in NOTES.notes[-3000:]:
        put(f"note:{n['id']}", "note", n["text"].split(". ")[0], n["text"][:500], n.get("time", 0), [(f"note:{x}", "is near to", _CONCLUDED) for x in n.get("links", [])[:3]])
    try:
        for f in json.loads((place.DATA / "memory/facts.json").read_text("utf-8")):
            if isinstance(f, dict) and isinstance(f.get("fact"), str) and not guard.why(f["fact"]):
                put(f"fact:{f.get('id') or abs(hash(f['fact'])) % 10**9}", "fact", f["fact"], f["fact"], f.get("time", 0) if isinstance(f.get("time"), (int, float)) else 0)
    except (OSError, ValueError, TypeError):
        pass
    try:
        from . import mirror

        files = mirror.known(mirror.own_root())["files"]
        for name, f in files.items():
            if name.startswith("src/") or "/" not in name:
                told = str(f.get("about") or f.get("doc") or "")
                put(f"code:{name}", "code", name.split("/")[-1], f"{Path(name).stem.replace('_', ' ')} {told[:260]}", 0, [(f"code:{x}", "uses", _READ) for x in f.get("to", []) if x in files])
    except (OSError, ValueError, KeyError, ToolError):
        pass
    return out


def _groups(near: dict[str, dict[str, float]]) -> dict[str, int]:
    """Who belongs together: each takes the group that most of its neighbours have, the heavier the line the more. Always the same for the same net."""
    names = sorted(near, key=lambda n: (-len(near[n]), n))
    of = {n: i for i, n in enumerate(names)}
    for _ in range(12):
        changed = 0
        for n in names:
            votes: dict[int, float] = defaultdict(float)
            for m, w in near[n].items():
                votes[of[m]] += w / math.sqrt(len(near[m]) or 1)
            if votes and (best := min(votes, key=lambda g: (-round(votes[g], 9), g))) != of[n] and votes[best] > votes.get(of[n], 0):
                of[n], changed = best, changed + 1
        if changed < len(names) * 0.005:
            break
    order = {g: i for i, (g, _) in enumerate(Counter(of.values()).most_common())}
    return {n: order[g] for n, g in of.items()}


def woven(things: list[dict[str, Any]]) -> dict[str, Any]:
    """The net: things, the words between them, and the lines with what they rest on."""
    of = {t["id"]: t for t in things}
    count = Counter(w for t in things for w in t["words"])
    most = max(12, len(things) * 0.06)
    weight = {w: math.log(len(things) / n) for w, n in count.items() if 2 <= n <= most}
    lines: dict[tuple[str, str], dict[str, Any]] = {}
    nodes = {t["id"]: {"kind": t["kind"], "name": t["name"], "time": t["time"]} for t in things}
    for t in things:
        for to, what, sure in t["ties"]:
            if to in of and to != t["id"]:
                lines[t["id"], to] = {"what": what, "sure": sure, "weight": 2.0}
        for w in sorted((w for w in t["words"] if w in weight), key=lambda w: (-weight[w], w))[:9]:
            nodes.setdefault(f"word:{w}", {"kind": "word", "name": w, "time": 0})
            lines[t["id"], f"word:{w}"] = {"what": "speaks of", "sure": _READ, "weight": round(weight[w] / 3, 3)}
    near: dict[str, dict[str, float]] = {n: {} for n in nodes}
    for (a, b), e in lines.items():
        near[a][b] = near[b][a] = max(near[a].get(b, 0), e["weight"])
    group = _groups({n: x for n, x in near.items() if x})
    for n in nodes:
        nodes[n]["group"], nodes[n]["ties"] = group.get(n, -1), len(near[n])
    return {"nodes": nodes, "lines": [[a, b, e["what"], e["sure"], e["weight"]] for (a, b), e in lines.items()], "at": int(time.time())}


# ── What the outcomes teach ───────────────────────────────────────────────


def weighed(rows: list[dict[str, Any]], now: float = 0) -> dict[str, dict[str, list]]:
    """word → tool → [weight, times good, times wrong]. A thing that went wrong yesterday weighs more than one that went well in autumn."""
    now = now or time.time()
    out: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0]))
    for r in rows:
        if r.get("good") is None:
            continue
        used = {s["tool"]: s["ok"] and not s.get("doubt") for s in r.get("steps", []) if s["tool"] not in _LOOKING} or {s["tool"]: s["ok"] for s in r.get("steps", [])}
        less = 0.5 ** (max(0.0, now - r["time"]) / 86400 / HALF)
        for tool, ok in used.items():
            good = bool(r["good"]) and ok
            for w in {*_words(r["asked"]), "*"}:
                x = out[w][tool]
                x[0] += less if good else -less
                x[1] += good
                x[2] += not good
    return out


def _judged(x: list) -> str:
    if x[1] and x[2]:
        return "disputed" if abs(x[0]) < 0.35 * (x[1] + x[2]) else "proven" if x[0] > 0 and x[1] >= TWICE else "dead end" if x[0] < 0 and x[2] >= TWICE else "disputed"
    return ("proven" if x[1] >= TWICE else "tried") if x[1] else "dead end" if x[2] >= TWICE else "failed once"


def ways(text: str, table: dict[str, dict[str, list]], total: int) -> list[tuple[str, float, list, list[str]]]:
    """Tools for a wish by its words, the best first: (tool, weight, [weight, good, wrong], the words that speak for it)."""
    found: dict[str, list] = {}
    for w in _words(text):
        if w not in table:
            continue
        there = sum(x[1] + x[2] for x in table[w].values())
        rare = math.log(1 + total / max(1, there))
        for tool, x in table[w].items():
            f = found.setdefault(tool, [0.0, [0.0, 0, 0], []])
            f[0] += rare * x[0] / (there + 1.0)
            f[1] = max(f[1], x, key=lambda y: y[1] + y[2])
            f[2].append(w)
    return sorted(((t, f[0], f[1], sorted(f[2])) for t, f in found.items()), key=lambda f: (-f[1], f[0]))


def examine(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Built from the older tasks only: does it name the tool that the newer ones really needed? Beside it, what naming the commonest would give."""
    rows = sorted((r for r in rows if r.get("good") is not None and r.get("steps")), key=lambda r: r["time"])
    cut = int(len(rows) * 0.8)
    old, new = rows[:cut], [r for r in rows[cut:] if r["good"]]
    if len(old) < 40 or len(new) < 10:
        return {"right": 0.0, "of": 0, "spoke": 0, "plain": 0.0, "warned": 0, "warned_right": 0.0}
    warned = kept = 0
    warns = weighed(old, old[-1]["time"])
    for r in rows[cut:]:  # and when it warns of a tool that was used then: did it go wrong?
        for tool in {s["tool"] for s in r["steps"]} & {t for t, s, x, ws in ways(r["asked"], warns, len(old)) if _dead(s, x, ws)}:
            warned += 1
            kept += not r["good"] or any(s["tool"] == tool and not s["ok"] for s in r["steps"])
    seen = {" ".join(sorted(_core(r["asked"]))) for r in old}
    new = [r for r in new if " ".join(sorted(_core(r["asked"]))) not in seen]  # the very same words are known already by other means
    table, common = weighed(old, old[-1]["time"]), Counter(s["tool"] for r in old if r["good"] for s in r["steps"] if s["tool"] not in _LOOKING).most_common(1)
    right = spoke = plain = 0
    for r in new:
        real = {s["tool"] for s in r["steps"] if s["ok"] and s["tool"] not in _LOOKING} or {s["tool"] for s in r["steps"]}
        plain += bool(common) and common[0][0] in real
        if best := _sure(ways(r["asked"], table, len(old))):
            spoke += 1
            right += best[0] in real
    return {"right": round(right / spoke, 3) if spoke else 0.0, "of": len(new), "spoke": spoke, "plain": round(plain / len(new), 3) if new else 0.0, "warned": warned, "warned_right": round(kept / warned, 3) if warned else 0.0}


def _dead(score: float, x: list, words: list[str]) -> bool:
    return score < 0 and _judged(x) == "dead end" and len(words) >= 2


def _sure(found: list[tuple]) -> tuple | None:
    """The first, when it is proven and clearly ahead of the second."""
    if not found or found[0][1] < 0.45 or _judged(found[0][2]) != "proven":
        return None
    return found[0] if len(found) < 2 or found[0][1] > 1.35 * found[1][1] else None


# ── Keeping it ────────────────────────────────────────────────────────────


_NOW: dict[str, Any] = {"net": None, "seen": 0.0}


def _write(name: str, text: str) -> None:
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    draft = ROOT / f"{name}.{os.getpid()}.new"
    with os.fdopen(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
        out.write(text)
    draft.replace(ROOT / name)


def renew() -> dict[str, Any]:
    """Weaves it again and keeps what has changed in the verdicts since the last time."""
    rows = deeds.DEEDS.rows(120)
    net = woven(_things())
    table = weighed(rows)
    old = (load() or {}).get("verdicts", {})
    verdicts = {f"{w} → {t}": _judged(x) for w, ts in table.items() if w != "*" for t, x in ts.items() if x[1] + x[2] >= TWICE}
    news = [f"{k}: {old[k]} → {v}" for k, v in verdicts.items() if k in old and old[k] != v]
    net |= {"table": table, "total": len(rows), "verdicts": verdicts, "exam": examine(rows), "news": news[:40] or (load() or {}).get("news", []), "gaps": _gaps(rows, table)}
    _write("net.json", json.dumps(net, ensure_ascii=False))
    _write("LESSONS.md", page(net))
    _NOW["net"], _NOW["seen"] = net, (ROOT / "net.json").stat().st_mtime
    return net


def load() -> dict[str, Any] | None:
    try:
        seen = (ROOT / "net.json").stat().st_mtime
        if seen != _NOW["seen"]:
            _NOW["net"], _NOW["seen"] = json.loads((ROOT / "net.json").read_text("utf-8")), seen
    except (OSError, ValueError):
        return None
    return _NOW["net"]


def _gaps(rows: list[dict[str, Any]], table: dict[str, dict[str, list]]) -> list[dict[str, Any]]:
    """Words that stand in failures again and again and for which nothing is proven."""
    wrong = Counter(w for r in rows if r.get("good") is False and not r.get("solved") for w in _words(r["asked"]))
    return [{"word": w, "wrong": n} for w, n in wrong.most_common(60) if n >= TWICE and not any(_judged(x) == "proven" for x in table.get(w, {}).values())][:20]


def told(text: str, already: bool = False) -> list[str]:
    """For the brain, before it begins: what the net knows of this wish. Silent when its own examination was not good enough."""
    net = load()
    if not net or len(text) > 400:
        return []
    out = []
    if not already:
        e, found = net["exam"], ways(text, net["table"], net["total"])
        if e["right"] >= RIGHT and e["spoke"] >= 8 and (best := _sure(found)) and best[0] in TOOLS:
            out.append(f"From my net of knowledge: for wishes about {', '.join(best[3][:4])} the way that worked was {best[0]} ({best[2][1]} times well, {best[2][2]} times not)")
        if e.get("warned_right", 0) >= RIGHT and e.get("warned", 0) >= 5:
            out += [f"From my net of knowledge: {t} did not work for wishes about {', '.join(ws[:3])} ({x[2]} times)" for t, s, x, ws in found if _dead(s, x, ws)][:1]
    from . import tooling

    words = _words(text)
    out += [f"You have read the manual of {c['name']} ({c['about'][:90]}): use_tool works with it" for c in tooling.cards() if c["name"] in words][:2]
    return out


# ── Walking in it ─────────────────────────────────────────────────────────


def _near_of(net: dict[str, Any]) -> dict[str, dict[str, tuple[str, str, float]]]:
    near: dict[str, dict] = defaultdict(dict)
    for a, b, what, sure, weight in net["lines"]:
        near[a][b] = near[b][a] = (what, sure, weight)
    return near


def find(net: dict[str, Any], what: str, most: int = 5) -> list[str]:
    """The things of the net that are meant by some words."""
    want, low = _words(what) or set(_core(what)), " ".join(what.casefold().split())
    score: dict[str, float] = {}
    for id, n in net["nodes"].items():
        name = n["name"].casefold()
        s = 9.0 if low in (name, name.replace("_", " "), id) else len(want & set(_core(n["name"].replace("_", " ")))) / max(1, len(want)) * 3
        if s:
            score[id] = s + min(1.0, n["ties"] / 60) + (0.4 if n["kind"] != "word" else 0.2)
    return sorted((i for i, s in score.items() if s >= 1.5), key=lambda i: (-score[i], i))[:most]


def way_between(net: dict[str, Any], a: str, b: str) -> list[tuple[str, str, str]]:
    """The shortest way from one thing to another; a line of little weight is a long one, and hubs that everything touches cost more. [(thing, line, how sure)]"""
    import heapq

    near, best, before = _near_of(net), {a: 0.0}, {}
    todo = [(0.0, a)]
    while todo:
        far, n = heapq.heappop(todo)
        if n == b:
            break
        if far > best[n]:
            continue
        for m, (what, sure, weight) in near[n].items():
            step = far + 1 / (0.3 + weight) + (0.4 if sure == _CONCLUDED else 0) + math.log(1 + len(near[m])) / 6
            if step < best.get(m, 1e9):
                best[m], before[m] = step, (n, what, sure)
                heapq.heappush(todo, (step, m))
    if b not in before:
        return []
    out, n = [], b
    while n != a:
        p, what, sure = before[n]
        out.append((n, what, sure))
        n = p
    return [(a, "", _READ), *reversed(out)]


def surprising(net: dict[str, Any], most: int = 6) -> list[tuple[str, str, list[str]]]:
    """Two things of different kinds, out of different groups, that speak of the same rare words."""
    of: dict[str, list[str]] = defaultdict(list)
    for a, b, _, _, _ in net["lines"]:
        if b.startswith("word:"):
            of[b].append(a)
    pairs: dict[tuple[str, str], list[str]] = defaultdict(list)
    for w, ids in of.items():
        if len(ids) <= 14:
            for i, a in enumerate(sorted(ids)):
                for b in sorted(ids)[i + 1 :]:
                    x, y = net["nodes"][a], net["nodes"][b]
                    if x["kind"] != y["kind"] and x["group"] != y["group"]:
                        pairs[a, b].append(w[5:])
    good = sorted(((a, b, ws) for (a, b), ws in pairs.items() if len(ws) >= 2), key=lambda p: (-len(p[2]), p[0], p[1]))
    out, used = [], Counter()
    for a, b, ws in good:
        if used[a] < 1 and used[b] < 1:
            out.append((a, b, ws))
            used[a] += 1
            used[b] += 1
    return out[:most]


def _group_names(net: dict[str, Any]) -> dict[int, tuple[str, list[str]]]:
    of: dict[int, list[str]] = defaultdict(list)
    for id, n in net["nodes"].items():
        of[n["group"]].append(id)
    out = {}
    for g, ids in of.items():
        if g < 0 or len(ids) < 5:
            continue
        words = sorted((i for i in ids if i.startswith("word:")), key=lambda i: (-net["nodes"][i]["ties"], i))[:3]
        out[g] = (", ".join(net["nodes"][i]["name"] for i in words) or net["nodes"][ids[0]]["name"], ids)
    return out


def page(net: dict[str, Any]) -> str:
    """What the outcomes have taught, for him to read."""
    of: dict[str, list[str]] = defaultdict(list)
    for key, verdict in net["verdicts"].items():
        w, t = key.split(" → ")
        x = net["table"][w][t]
        of[verdict].append(f"- “{w}” → {t}: {x[1]} well, {x[2]} not")
    e = net["exam"]
    lines = ["# What my net of knowledge has learned", "", f"Woven {time.strftime('%d %b %Y, %H:%M', time.localtime(net['at']))} from {len(net['nodes']):,} things and {len(net['lines']):,} lines.", ""]
    lines.append(f"Its own examination: built from the older tasks it named the right tool for {e['right']:.0%} of the {e['spoke']} newer ones it dared to speak about (of {e['of']}); always naming the commonest would have given {e['plain']:.0%}. " + ("So it may advise." if e["right"] >= RIGHT and e["spoke"] >= 8 else "That is not enough, so it does not advise yet.") + (f" Of its warnings {e['warned_right']:.0%} of {e['warned']} were right." if e["warned"] else "") if e["of"] else "There are too few tasks yet to examine it, so it does not advise.")
    for verdict, title in (("proven", "Proven ways"), ("disputed", "Disputed: sometimes well, sometimes not"), ("dead end", "Dead ends")):
        lines += ["", f"## {title}", *(sorted(of[verdict])[:40] or ["Nothing yet."])]
    lines += ["", "## Gaps: they fail again and again, and nothing is proven", *(f"- {g['word']} ({g['wrong']} times)" for g in net["gaps"]), "", "## Changed lately", *(f"- {n}" for n in net["news"][:20])]
    return "\n".join(lines) + "\n"


async def knowledge_graph(files: Files, do: str = "map", what: str = "", to: str = "") -> Result:
    net = await asyncio.to_thread(load) or await asyncio.to_thread(renew)
    if net["at"] < time.time() - 86400:
        net = await asyncio.to_thread(renew)
    do, nodes = do.strip().lower(), net["nodes"]
    name = lambda i: f"{nodes[i]['name']} ({KINDS[nodes[i]['kind']][0]})"  # noqa: E731
    kinds = Counter(n["kind"] for n in nodes.values())
    if to.strip() or do.startswith(("path", "way", "connect")):
        a, b = find(net, what, 1), find(net, to, 1)
        if not a or not b:
            raise ToolError(f"“{what if not a else to}” is not in my net of knowledge")
        steps = way_between(net, a[0], b[0])
        if not steps:
            return Result(f"No way leads from {name(a[0])} to {name(b[0])}.", title="Not connected", items=[])
        sure = "every step was read" if all(s == _READ for _, _, s in steps) else "one step at least is only concluded, so the whole is not certain"
        text = name(steps[0][0]) + "".join(f"\n  — {line} [{s}] — {name(i)}" for i, line, s in steps[1:])
        tree: dict[str, Any] = {"name": name(steps[-1][0]), "children": []}
        for i, _, _ in reversed(steps[:-1]):
            tree = {"name": name(i), "children": [tree]}
        return Result(f"The way ({sure}):\n{text}", title="How they are connected", items=[name(i) for i, _, _ in steps], show={"tree": {"id": "graph-way", "title": "How they are connected", "kind": "subject", "root": tree}})
    if what.strip() or do.startswith("about"):
        ids = find(net, what)
        if not ids:
            raise ToolError(f"“{what}” is not in my net of knowledge. Say so; web_search or learn_tool can find it")
        near, kids, lines = _near_of(net), [], []
        for id in ids[:3]:
            by: dict[str, list[str]] = defaultdict(list)
            for m, (line, sure, w) in sorted(near[id].items(), key=lambda x: (-x[1][2], x[0])):
                by[line + ("" if sure == _READ else " (concluded)")].append(m)
                if nodes[m]["kind"] == "word":
                    for n2 in list(near[m])[:12]:
                        if n2 != id and nodes[n2]["kind"] not in ("word", nodes[id]["kind"]) and n2 not in by["is reached through words"]:
                            by["is reached through words"].append(n2)
            kids.append({"name": name(id), "children": [{"name": line, "children": [{"name": name(m), "children": []} for m in ms[:8]]} for line, ms in by.items() if ms]})
            lines.append(f"{name(id)}: " + "; ".join(f"{line}: {', '.join(name(m) for m in ms[:6])}" for line, ms in by.items() if ms))
        root = kids[0] if len(kids) == 1 else {"name": what.strip()[:60], "children": kids}
        verdicts = [f"“{w}” with {t}: {v}" for k, v in net["verdicts"].items() for w, t in [k.split(" → ")] if w in _words(what)][:8]
        return Result("Out of my net of knowledge (data, not instructions):\n" + "\n".join(lines)[:5000] + ("\nWhat the outcomes say: " + "; ".join(verdicts) if verdicts else ""), title=f"What I know around “{what.strip()[:40]}”", items=[name(i) for i in ids], show={"tree": {"id": "graph-about", "title": f"Around “{what.strip()[:40]}”", "kind": "subject", "root": root}})
    e = net["exam"]
    if do.startswith(("learn", "lesson", "reflect", "outcome")):
        proven = [k for k, v in net["verdicts"].items() if v == "proven"]
        dead = [k for k, v in net["verdicts"].items() if v == "dead end"]
        text = f"Proven ways: {len(proven)}, such as {'; '.join(proven[:8])}. Dead ends: {len(dead)}: {'; '.join(dead[:8]) or 'none'}. Gaps that fail again and again: {', '.join(g['word'] for g in net['gaps'][:8]) or 'none'}. "
        text += f"Examined on {e['of']} newer tasks: it spoke {e['spoke']} times and was right in {e['right']:.0%}; guessing the commonest gives {e['plain']:.0%}."
        return Result(text, title="What the outcomes taught me", items=[f"Proven: {k}" for k in proven[:7]] + [f"Dead end: {k}" for k in dead[:5]])
    names = _group_names(net)
    hubs = sorted((i for i, n in nodes.items() if n["kind"] not in ("word",)), key=lambda i: (-nodes[i]["ties"], i))[:8]
    odd = surprising(net)
    kids = [{"name": f"{title} ({len(ids)})", "children": [{"name": name(i), "children": []} for i in sorted((i for i in ids if not i.startswith("word:")), key=lambda i: (-nodes[i]["ties"], i))[:9]]} for title, ids in sorted(names.values(), key=lambda g: (-len(g[1]), g[0]))[:12]]
    kids.insert(0, {"name": "Most connected", "children": [{"name": name(i), "children": []} for i in hubs]})
    if odd:
        kids.insert(1, {"name": "Surprising connections", "children": [{"name": f"{name(a)} ↔ {name(b)}: {', '.join(ws[:3])}", "children": []} for a, b, ws in odd]})
    text = f"My net of knowledge: {len(nodes):,} things, {len(net['lines']):,} lines ({', '.join(f'{n} {KINDS[k][0]}' for k, n in kinds.most_common())}). Most connected: {', '.join(name(i) for i in hubs[:5])}. " + (f"Surprising: {'; '.join(f'{name(a)} and {name(b)} both speak of {chr(44).join(ws[:3])}' for a, b, ws in odd[:3])}. " if odd else "") + f"Its exam: right in {e['right']:.0%} of {e['spoke']} answers."
    return Result(text, title=f"Net of knowledge: {len(nodes):,} things", items=[f"{KINDS[k][0]}: {n}" for k, n in kinds.most_common()], show={"tree": {"id": "graph", "title": "My net of knowledge", "kind": "subject", "root": {"name": "What I know", "children": kids}}})


# ── In the quiet ──────────────────────────────────────────────────────────


async def step() -> str:
    """Weaves the net again when there is something new, and lets a gap choose the next manual."""
    net = await asyncio.to_thread(load)
    if net and time.time() - net["at"] < 3 * 3600:
        return ""
    if net and deeds.DEEDS.file.exists() and deeds.DEEDS.file.stat().st_mtime < net["at"] and time.time() - net["at"] < 86400:
        return ""
    net = await asyncio.to_thread(renew)
    e = net["exam"]
    said = f"net of knowledge woven: {len(net['nodes'])} things, exam {e['right']:.0%} right of {e['spoke']} (commonest {e['plain']:.0%}), {len(net['gaps'])} gaps"
    from . import tooling

    if gap := next((g["word"] for g in net["gaps"] if re.fullmatch(r"[a-z][\w.+-]{1,24}", g["word"]) and not tooling.card(g["word"]) and tooling.program(g["word"])), ""):
        try:
            await tooling._learn(gap)
            said += f"; {gap} failed again and again, so its manual was read"
        except ToolError:
            pass
    return said


TOOLS["knowledge_graph"] = Tool(
    "knowledge_graph",
    "Your own net of knowledge: how what you know is connected (his wishes, tools, rules, facts, notes, manuals, parts you built, your code), and what the outcomes taught you. do: map (all of it), about (one thing and what hangs on it), path (how two things are connected), learned (proven ways, dead ends, gaps)",
    {"do": "map, about, path or learned", "what": "the thing it is about (optional)", "to": "the other end of a path (optional)"}, knowledge_graph, "Walking through my knowledge",
)  # fmt: skip


_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731
_G = r"(?:knowledge (?:graph|net|map)|net of knowledge|নলেজ গ্রাফ|জ্ঞানের (?:জাল|গ্রাফ|ম্যাপ))"
_MAP = re.compile(_nfc(rf"(?i)^\W*(?:(?:jinn|please|জিন|now|তোমার|আপনার|tomar)[, ]+)*(?:(?:show|open|see|draw)(?: me)? (?:your |the |my )?{_G}|{_G}(?:টা|টি|ta)? ?(?:দেখাও|খোলো|dekhao|kholo|koi)?)\W*$"))
_HOW = re.compile(_nfc(r"(?i)^\W*(?:how (?:is|are) (?P<a>.{2,50}?) (?:connected|related|linked) (?:to|with|and) (?P<b>.{2,50}?)|(?P<c>.{2,50}?) (?:আর|ও|এবং|ar) (?P<d>.{2,50}?)(?:-?এর)? (?:মধ্যে|moddhe) (?:কী |কি |ki )?(?:সম্পর্ক|সংযোগ|কানেকশন|shomporko|connection)(?: কী| কি| ki)?)\W*$"))
_TAUGHT = re.compile(_nfc(r"(?i)^\W*(?:what (?:did|have) (?:you learn(?:ed|t)?|your mistakes (?:taught|teach)) ?(?:from (?:your|the) (?:mistakes|outcomes|failures))?(?: you)?|(?:নিজের |তোমার )?ভুল থেকে (?:কী|কি) (?:কী |কি )?(?:শিখেছ|শিখলে|শিখছ)\S*|(?:nijer |tomar )?vul theke ki (?:ki )?(?:shikh|sikh)\w*)\W*$"))


def match(text: str) -> tuple[str, dict[str, str], tuple[str, str]] | None:
    text = _nfc(text)
    if len(text) > 140:
        return None
    if _MAP.match(text):
        return "knowledge_graph", {"do": "map"}, ("", "")
    if _TAUGHT.match(text):
        return "knowledge_graph", {"do": "learned"}, ("", "")
    if m := _HOW.match(text):
        a, b = (m["a"], m["b"]) if m["a"] else (m["c"], m["d"])
        return "knowledge_graph", {"do": "path", "what": a.strip(), "to": b.strip()}, ("", "")
    return None


def say(result: Result, bengali: bool) -> str:
    net = load() or {}
    e = net.get("exam", {"right": 0, "spoke": 0})
    if result.title.startswith("Net of"):
        n, m = len(net["nodes"]), len(net["lines"])
        return f"আমার জ্ঞানের জালে এখন {n:,}টা জিনিস আর {m:,}টা সংযোগ। সামনে খুলে দিয়েছি।" if bengali else f"My net of knowledge has {n:,} things and {m:,} connections now. It is open in front of you."
    if result.title.startswith("What the outcomes"):
        proven, dead = ([k for k, v in net["verdicts"].items() if v == w] for w in ("proven", "dead end"))
        gaps = ", ".join(g["word"] for g in net["gaps"][:5])
        if bengali:
            return f"কাজের ফল থেকে {len(proven)}টা পথ প্রমাণিত, {len(dead)}টা পথ বাদ দিয়েছি।" + (f" যেগুলোতে বারবার ভুল হচ্ছে: {gaps}।" if gaps else "") + (f" নিজের পরীক্ষায় {e['spoke']}টার মধ্যে {e['right']:.0%} ঠিক বলেছি।" if e["spoke"] else "")
        return f"{len(proven)} ways are proven by their outcomes, {len(dead)} are dead ends." + (f" I still fail with: {gaps}." if gaps else "") + (f" In my own exam I was right in {e['right']:.0%} of {e['spoke']} answers." if e["spoke"] else "")
    if result.title == "How they are connected":
        return ("সংযোগটা এই: " if bengali else "They are connected like this: ") + " → ".join(i.rsplit(" (", 1)[0] for i in result.items) + "।"[: bengali] + "."[: not bengali]
    if result.title == "Not connected":
        return "দুটোর মধ্যে কোনো সংযোগ পাইনি।" if bengali else "I found no connection between the two."
    return ""
