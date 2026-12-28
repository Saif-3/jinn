"""Jinn looking at its own work: from the record the program keeps, never from what it believes.

A model that is asked "what did you do wrong today?" invents an answer. Here every turn is on
file with the tools that really ran, and what he said next shows whether he was content.
"""

from __future__ import annotations

import json
import re
import time
import unicodedata

from .learning import Learning, praises, protests

_ASKS = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)\b(?:what|where|when|which)\b.{0,40}\b(?:you|u)\b.{0,25}\b(?:did|do|went|go|were|got)\b.{0,15}\b(?:wrong|right|mistakes?|well)\b|\b(?:improve|train|teach) (?:yourself|your ?self)\b|\b(?:review|check|look (?:back )?at|learn from) (?:yourself|your (?:own )?(?:work|answers?|mistakes?))\b"
        r"|\byour mistakes?\b|\bwhat (?:did|have) you learn\w*\b|(?:তুমি|তোমার|আপনি|আপনার).{0,30}(?:ভুল (?:কী|কি|গুলো|করেছ|করছ)|কী কী ভুল)|নিজেকে (?:উন্নত|ঠিক|ইমপ্রুভ)|(?:কী|কি|কতটুকু) শিখ(?:লা|লে|ছ|েছ)",
    )
)
_RULE = re.compile(
    unicodedata.normalize(
        "NFC",
        r"(?i)\bfrom (?:now on|(?:the )?next time)\b|\bnext time\b.{0,30}\b(?:you|do|always|never)\b|\bwhenever i\b|\b(?:always|never) (?:do|say|open|use|ask|call|play|answer|speak)\b|\bremember (?:this|that|to)\b|এখন থেকে|এরপর থেকে|পরের ?বার থেকে|সব ?সময় (?:তুমি|এভাবে|এইভাবে)|যখনই আমি|কখনও? .{0,20}(?:করবা|করবে|বলবা) না",
    )
)


def asked(text: str) -> bool:
    return bool(_ASKS.search(unicodedata.normalize("NFC", text)))


def is_rule(text: str) -> bool:
    return bool(_RULE.search(unicodedata.normalize("NFC", text))) and len(text) > 14


def turns(learning: Learning, hours: float = 20, most: int = 400) -> list[dict]:
    try:
        lines = (learning.folder / "turns.jsonl").read_text("utf-8").splitlines()[-most:]
    except FileNotFoundError:
        return []
    return [t for t in map(json.loads, lines) if time.time() - t["time"] < hours * 3600]


def judged(rows: list[dict]) -> list[tuple[dict, str, str]]:
    """Each turn with "good", "bad" or "" and what he said to it."""
    found = []
    for turn, after in zip(rows, [*rows[1:], None]):
        said = after["question"] if after and after["time"] - turn["time"] < 240 and not asked(after["question"]) else ""
        found.append((turn, "bad" if protests(said) else "good" if praises(said) else "", said))
    return found


def today(learning: Learning) -> str:
    rows = judged(turns(learning))
    if not rows:
        return "Nothing was done in the last hours."
    bad, good = [r for r in rows if r[1] == "bad"], [r for r in rows if r[1] == "good"]
    tell = lambda turn, said: f"- He: “{turn['question'][:110]}” Tools that ran: {', '.join(dict.fromkeys(turn['tools'])) or 'none'}. You said: “{turn['answer'][:90]}” Then he said: “{said[:120]}”"  # noqa: E731
    return f"{len(rows)} turns, {len(bad)} that he complained about, {len(good)} that he praised.\nComplaints:\n" + ("\n".join(tell(t, s) for t, _, s in bad[-7:]) or "None is on record. Say so, and do not invent one.") + "\nPraise:\n" + "\n".join(tell(t, s) for t, _, s in good[-3:])
