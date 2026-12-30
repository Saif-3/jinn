"""Every task has its page: what went well and in which way, what went wrong and why, and what would have been right.

He asked for it on 30 Dec 2026: “a log of every successful task, and a log of every wrong one, with the way in which Jinn did it,
so that patterns come of it and the mistakes get fewer”. The journal (journal.py) keeps the day as it was; this one judges it.

A task counts as done well only when a tool really did it, nothing was in doubt, and he did not object in his next two
sentences. A wrong one gets a class, so that the same fault is seen as the same. When the same wish works later, the right way
is written beside the wrong one. From both come examples for a later training of a model (finetune.jsonl, only on this
computer), and every way that was proved is given to Jinn's own layer, which picks the tool for a sentence.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from . import guard
from .journal import JOURNAL
from .system import place

_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731

_VERB = r"(?:open|re-?open|arrange|tile|swap|restore|place|bring|close|shut|switch|go(?: back)? to|click|press|type|minimi[sz]e|maximi[sz]e|move|resize|send|play|pause|resume|start|stop|run|execute|install|uninstall|delete|remove|rename|copy|create|make|take|turn|set|scroll|refresh|reload|download|upload|save|show|bring|put|hide|mute|unmute|lock|check|list|find|get|see|look at|read|verify)"
_THING = r"(?:tabs?|windows?|browser|brave|firefox|chrome|edge|terminal|konsole|console|screen ?shots?|screen|desktop|taskbar|folders?|files?|downloads|documents|pictures|programs?|apps?|commands?|volume|audio|sound|wi-?fi|bluetooth|network|n8n|docker|whatsapp|gmail|e?-?mails?|youtube|song|video|music|jinn|interface|settings?|mode|trash|laptop|computer|pc|system|mouse|cursor|conversation|mind(?: room)?|bench|space|reminders?|alarms?|timers?|tasks?|to-?do)"
_DEED = re.compile(rf"(?i)^\W*(?:(?:please|now|just|ok(?:ay)?|jinn|hey|and|then|also|again|can you|could you|will you|i want you to|you have to)[, ]+)*{_VERB}\b.{{0,140}}?\b{_THING}\b")
_DEED_BN = re.compile(_nfc(r"(?:ট্যাব|উইন্ডো|জানালা|ব্রাউজার|ব্র্যাভ|ফায়ারফক্স|টার্মিনাল|কনসোল|স্ক্রিনশট|স্ক্রিন|ফোল্ডার|ফাইল|ডাউনলোডস?|প্রোগ্রাম|অ্যাপ|কমান্ড|ভলিউম|সাউন্ড|গান|ভিডিও|সেটিংস?|ট্র্যাশ|মেসেজ|হোয়াটসঅ্যাপ|ইউটিউব|জিমেইল|n8n)\S*.{0,60}?(?:খোলো|খুলো|খুলে|বন্ধ কর|যাও|ক্লিক কর|লেখো|লিখো|লিখে|টাইপ কর|চালাও|চালু কর|পাঠাও|পাঠিয়ে|মুছে|মুছো|সরাও|নাও|দেখাও|আনো|নিয়ে আসো|বের কর|রান কর|সেট কর|চেক কর|থামাও)"))
_NO_DEED = re.compile(_nfc(r"(?i)^\W*(?:how|why|what is (?:a|an)\b|who|explain|do you know|did you|have you|tell me about|what does|should i)\b|^\W*(?:কীভাবে|কিভাবে|কেন)|\b(?:poem|story|essay|joke|sentence|paragraph|article|letter|recipe|translate|meaning of|difference between|plan for)\b"))


def wants_deed(text: str) -> bool:
    """He wants something done on his computer, so words alone are no answer."""
    text = _nfc(text)
    return len(text) < 400 and not _NO_DEED.search(text) and bool(_DEED.search(text) or _DEED_BN.search(text))


# ── Judging a task ────────────────────────────────────────────────────────

CLASSES = {  # name: (what it means, what is to be done about it)
    "only said": ("It said that something was done, or would be, and did nothing.", "Call the tool first, speak afterwards."),
    "tool failed": ("The right thing was tried and did not work.", "Read the reason, take the other way once, then tell him the reason."),
    "not seen": ("It was done, but the screen did not show it.", "Look at the result; say that it is not there."),
    "in circles": ("The same step again and again.", "After the second time another way, or the honest word that it does not go."),
    "he objected": ("He said that it was wrong.", "Do not defend it. Look anew, and do what he said."),
    "he asked again": ("It was called done, and he had to ask for the same again and again: so it was not what he wanted.", "Another way than the last times, and measure or look before saying done."),
    "said it cannot": ("It said that it cannot, though a tool can.", "Look at the list of tools before saying no."),
    "too slow": ("It took more than half a minute.", "Take the shorter way next time: the one that worked."),
    "refused by him": ("He said no when he was asked.", "That is no fault. Do not do it."),
}
_CANNOT = re.compile(_nfc(r"(?i)\bI (?:can ?not|can['’]?t|am (?:not able|unable) to|do(?:n['’]?t| not) have (?:access|the ability|a way))\b|পারছি না|পারি না|পারব না|সম্ভব না|সম্ভব নয়|দেখতে (?:পাই|পাচ্ছি) না"))
_NATURAL = {"media_control", "set_volume", "browser_go", "browser_tab", "scroll_page", "use_keyboard", "run_code", "run_in_terminal", "run_command", "made_files", "my_log", "agenda", "play_video", "web_search", "where_windows", "weather"}  # asked for again without anything being wrong
_ALWAYS_FINE = re.compile(r"(?i)nude|naked|porn|copyright|password")
_LOOKING = {"where_windows", "what_is_on_screen", "is_open", "look_at_screen", "find_files", "list_folder", "recall", "current_time", "system_status", "take_screenshot", "read_file", "computer_info", "calculate"}


class Deeds:
    def __init__(self, folder: Path | None = None):
        self._own = folder
        self.last: list[dict[str, Any]] = []  # the last tasks, which he can still object to

    @property
    def folder(self) -> Path:
        return self._own or Path(os.environ.get("JINN_JOURNAL") or place.DATA / "journal")

    @property
    def file(self) -> Path:
        return self.folder / "deeds.jsonl"

    def rows(self, days: float = 60) -> list[dict[str, Any]]:
        try:
            lines = self.file.read_text("utf-8").splitlines()[-8000:]
        except OSError:
            return []
        found: dict[str, dict] = {}
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            found[row["id"]] = found.get(row["id"], {}) | row  # a later line about the same task adds to it
        return [r for r in found.values() if r.get("time", 0) > time.time() - days * 86400]

    def _write(self, row: dict[str, Any]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        with os.fdopen(os.open(self.file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")

    def judge(self, asked: str, answer: str, steps: list[dict[str, Any]], seconds: float) -> tuple[bool | None, str]:
        """Good, wrong, or None when it was only talk."""
        wants, really = wants_deed(asked), [s for s in steps if s["tool"] not in _LOOKING]
        if steps and steps[-1].get("refused"):
            return None, "refused by him"
        if wants and not steps:
            if _ALWAYS_FINE.search(answer):
                return None, ""
            return False, "said it cannot" if _CANNOT.search(_nfc(answer)) else "only said"
        if not steps:
            return None, ""
        failed = [s for s in steps if not s["ok"]]
        if failed and not any(s["ok"] for s in steps[steps.index(failed[-1]) + 1 :]):
            same = Counter(s["tool"] for s in failed).most_common(1)[0][1]
            return False, "in circles" if same > 2 else "tool failed"
        if any(s.get("doubt") for s in steps[-1:]):
            return False, "not seen"
        if wants and _CANNOT.search(_nfc(answer)) and not really:
            return False, "said it cannot"
        return True, "too slow" if seconds > 30 else ""

    def add(self, id_: str, asked: str, answer: str, work: list, model: str, seconds: float, home: bool = False) -> dict[str, Any] | None:
        steps = []
        for _, _, results in work:
            for call, result in results:
                given = call.arguments if isinstance(call.arguments, dict) else {}
                steps.append({"tool": call.name, "with": {k: guard.clean(str(v))[:200] for k, v in given.items()}, "ok": bool(result.ok), **({"doubt": True} if result.doubt else {}), **({"refused": True} if result.title == "Not allowed" else {}), **({} if result.ok and not result.doubt else {"why": guard.clean(result.text)[:240]})})
        good, class_ = self.judge(asked, answer, steps, seconds)
        if good is None and not steps:
            return None
        row = {"id": id_, "time": int(time.time()), "asked": guard.clean(asked)[:400], "answer": guard.clean(answer)[:300], "steps": steps, "model": model, "seconds": round(seconds, 1), "good": good, "class": class_, **({"home": True} if home else {})}
        if good and (before := self._wrong_like(asked)):
            row["solves"] = before["id"]
        elif good is False and (before := self._wrong_like(asked)) and (idea := before.get("idea")) and not idea.get("bad") and any(s["tool"] == idea["tool"] and not s["ok"] for s in steps):
            self._write({"id": before["id"], "idea": idea | {"bad": True}})  # it was tried now, and it is no way
        if row.get("solves"):
            self._write({"id": before["id"], "solved": {"by": id_, "steps": steps, "time": int(time.time())}})
        self._write(row)
        self._again(row)
        self.last = [*self.last[-11:], row]
        JOURNAL.dirty = JOURNAL.dirty or time.monotonic()
        return row

    def _again(self, row: dict[str, Any]) -> None:
        """He says the same a third time within ten minutes, though it was “done” twice: then it was not done. Nobody has to say “wrong” for that.
        30 Dec 2026: twelve times “side by side”, each time “Done”, and every one of them stood in the log as a success."""
        want = _core(row["asked"])
        if len(want) < 2 or not wants_deed(row["asked"]) or all(s["tool"] in _LOOKING | _NATURAL for s in row["steps"]):
            return
        near = [r for r in self.last if 6 < row["time"] - r["time"] < 600 and (have := _core(r["asked"])) and len(want & have) >= 0.7 * max(len(want), len(have))]
        if len(near) < 2:
            return
        for r in near:
            if r["good"] is True:
                r |= {"good": False, "class": "he asked again"}
                self._write({k: r[k] for k in ("id", "good", "class")})

    def look_again(self, talks: list[dict[str, Any]] | None = None, days: float = 14) -> int:
        """The rows of the last days, judged once more with what is known today: what he had to say again and again, what he objected to
        in words that were not understood then, and “side by side” by keys that only ever moved one window."""
        rows, changed = sorted(self.rows(days), key=lambda r: r["time"]), {}
        for i, r in enumerate(rows):
            if r.get("good") is not True:
                continue
            want = _core(r["asked"])
            tiles = [s for s in r["steps"] if s["tool"] == "use_shortcut" and re.search(r"(?i)window (?:left|right)|super\+(?:left|right)", str(s.get("with")))]
            again = len(want) > 1 and wants_deed(r["asked"]) and not all(s["tool"] in _LOOKING | _NATURAL for s in r["steps"]) and sum(6 < o["time"] - r["time"] < 600 and (have := _core(o["asked"])) != set() and len(want & have) >= 0.7 * max(len(want), len(have)) for o in rows[i + 1 : i + 40]) >= 2
            if tiles or again:
                changed[r["id"]] = "he asked again"
        from .learning import protests

        for e in talks or []:
            if e.get("kind") == "said" and protests(e.get("he") or "") and (last := next((r for r in reversed(rows) if 0 <= e["time"] - r["time"] < 240), None)) and last.get("good") is True:
                changed[last["id"]] = "he objected"
        for id_, class_ in changed.items():
            self._write({"id": id_, "good": False, "class": class_})
        return len(changed)

    def spoiled(self, asked: str, tool: str) -> str:
        """The way that he has refused for this very wish before, by words or by asking again: it is not gone a third time."""
        want = _core(asked)
        if len(want) < 2 or tool in _LOOKING:
            return ""
        like = [r for r in self.rows(21) if (have := _core(r.get("asked", ""))) and len(want & have) >= 0.7 * max(len(want), len(have))]
        mine = [r for r in like if any(s["tool"] == tool for s in r.get("steps", []))]
        bad = [r for r in mine if r.get("good") is False and r.get("class") in ("he objected", "he asked again")]
        if len(bad) < 2 or any(r.get("good") for r in mine if r["time"] >= bad[-1]["time"]):
            return ""
        other = next((r for r in reversed(like) if r.get("good") and all(s["tool"] != tool for s in r["steps"])), None)
        his = next((r["his"] for r in reversed(bad) if r.get("his")), "")
        return f"Stopped: for this wish {tool} was called done {len(bad)} times, and he was not content{f' (he said: “{his[:140]}”)' if his else ''}. " + (f"What was right: {_way(other['steps'])}. Take that way." if other else "Take another tool that can do it, and look at the result before you say that it is done.")

    def objected(self, words: str) -> None:
        """He says that the last one was wrong: that weighs more than what the program thought."""
        row = next((r for r in reversed(self.last) if time.time() - r["time"] < 240), None)
        if row and row["good"] is not False:
            row |= {"good": False, "class": "he objected", "his": guard.clean(words)[:300]}
            self._write({k: row[k] for k in ("id", "good", "class", "his")})
        elif row and not row.get("his"):
            row["his"] = guard.clean(words)[:300]
            self._write({"id": row["id"], "his": row["his"]})

    def _wrong_like(self, asked: str) -> dict[str, Any] | None:
        want = _core(asked)
        if not want:
            return None
        for row in reversed(self.rows(7)[-400:]):
            if row.get("good") is False and not row.get("solved"):
                have = _core(row.get("asked", ""))
                if have and len(want & have) >= 0.75 * max(len(want), len(have)):
                    return row
        return None

    def from_journal(self, events: list[dict[str, Any]]) -> int:
        """Once: the talks of the days before this log began are judged too, so that it does not begin with nothing."""
        if self.file.is_file():
            return 0
        made = 0
        for n, e in enumerate(events):
            if e.get("kind") != "said" or not e.get("he"):
                continue
            asked, answer = e["he"], e.get("jinn", "")
            steps = [{"tool": re.sub(r" \(.*", "", t), "with": {}, "ok": "(" not in t, **({"refused": True} if "he said no" in t else {}), **({"why": "It failed."} if "(failed)" in t else {})} for t in e.get("tools", [])]
            good, class_ = self.judge(asked, answer, steps, e.get("seconds", 0))
            if good is None:
                continue
            self._write({"id": f"old{n}", "time": int(e.get("time", 0)), "asked": guard.clean(asked)[:400], "answer": guard.clean(answer)[:300], "steps": steps, "model": "", "seconds": e.get("seconds", 0), "good": good, "class": class_, "old": True})
            made += 1
        return made

    # ── What is learned from it ───────────────────────────────────────────

    def advice(self, asked: str, most: int = 2) -> list[str]:
        """For the brain, before it begins: its own tree of ways (insight.py), and how the same went wrong before."""
        from . import insight

        return [*insight.told(asked, self), *self._cures(asked, most)]

    def _cures(self, asked: str, most: int) -> list[str]:
        want, out = _core(asked), []
        if not want:
            return out
        for row in reversed(self.rows(30)):
            have = _core(row.get("asked", ""))
            if not have or len(want & have) < 0.7 * max(len(want), len(have)):
                continue
            if row.get("solved"):
                out.append(f"The same wish went wrong before ({row['class']}); this worked: {_way(row['solved']['steps'])}")
            if len(out) >= most:
                break
        return out

    def examples(self) -> list[dict[str, Any]]:
        """Sentences with the right tool, for a later training. Only what was proved, and nothing private in it."""
        from . import mentor

        out, helped = [], mentor.touched()  # where Claude helped is no material for a training: its terms forbid that
        rows = self.rows(400)
        for row in rows:
            if row["asked"][:300] in helped:
                continue
            steps = row["steps"] if row.get("good") else (row.get("solved") or {}).get("steps") if row.get("solved") else None
            if not steps or any(not s["ok"] or s.get("doubt") for s in steps) or len(steps) > 4 or time.time() - row.get("time", 0) < 600:
                continue
            asked = row["asked"]
            if guard.clean(asked) != asked or re.search(r"\[.{2,20} (?:hidden|removed)\]", asked):
                continue
            out.append({"messages": [{"role": "user", "content": asked}, *({"role": "assistant", "tool_calls": [{"type": "function", "function": {"name": s["tool"], "arguments": s["with"]}}]} for s in steps)], "from": "corrected" if not row.get("good") else "done", "time": row["time"]})
        return out

    def write_examples(self) -> int:
        made = self.examples()
        if made:
            from .knowledge import FOLDER

            FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
            with os.fdopen(os.open(FOLDER / "finetune.jsonl", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
                out.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in made)
            proved: dict[str, str] = {}
            for e in made:
                calls = [m["tool_calls"][0]["function"]["name"] for m in e["messages"][1:]]
                if len(calls) == 1:
                    proved[e["messages"][0]["content"]] = calls[0]
            with os.fdopen(os.open(FOLDER / "proved.jsonl", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
                out.writelines(json.dumps({"text": t, "tool": tool}, ensure_ascii=False) + "\n" for t, tool in proved.items() if 3 < len(t) < 160)
        return len(made)

    def count(self, days: float = 1) -> dict[str, Any]:
        rows = self.rows(days)
        return {"good": sum(r.get("good") is True for r in rows), "wrong": sum(r.get("good") is False for r in rows), "solved": sum(bool(r.get("solved")) for r in rows), "classes": dict(Counter(r["class"] for r in rows if r.get("good") is False).most_common())}

    # ── For him to read ───────────────────────────────────────────────────

    def pages(self) -> dict[str, str]:
        """Two pages for the day, and one with the patterns of all mistakes."""
        now, rows = time.localtime(), self.rows(30)
        today = [r for r in rows if time.localtime(r["time"])[:3] == now[:3]]
        at = lambda r: time.strftime("%H:%M", time.localtime(r["time"]))  # noqa: E731
        good, wrong = [r for r in today if r.get("good")], [r for r in today if r.get("good") is False]
        day = time.strftime("%Y-%m-%d")
        head = f"Kept by the program itself, last at {time.strftime('%H:%M')}."
        a = [f"# Done well, {time.strftime('%A %d %B %Y')}", "", f"{head} {len(good)} tasks.", ""]
        for r in good:
            a.append(f"## {at(r)} {_one(r['asked'])}\n- The way: {_way(r['steps'])}\n- Time: {r['seconds']} s, by {r['model']}" + ("\n- This had gone wrong before." if r.get("solves") else "") + "\n")
        b = [f"# Went wrong, {time.strftime('%A %d %B %Y')}", "", f"{head} {len(wrong)} tasks, {sum(bool(r.get('solved')) for r in wrong)} of them put right since.", ""]
        for r in wrong:
            why = "; ".join(s["why"] for s in r["steps"] if s.get("why"))[:300]
            b.append(
                f"## {at(r)} {_one(r['asked'])}\n- The fault: **{r['class']}**. {CLASSES.get(r['class'], ('', ''))[0]}\n- The way: {_way(r['steps']) or 'no tool was used'}\n- Jinn said: “{_one(r['answer'])[:200]}”"
                + (f"\n- Why: {why}" if why else "") + (f"\n- You said: “{_one(r['his'])}”" if r.get("his") else "")
                + (f"\n- What worked later: {_way(r['solved']['steps'])}" if r.get("solved") else f"\n- What is to be done: {CLASSES.get(r['class'], ('', ''))[1]}") + "\n"
            )  # fmt: skip
        classes, tools = Counter(r["class"] for r in rows if r.get("good") is False), Counter(s["tool"] for r in rows if r.get("good") is False for s in r["steps"] if not s["ok"])
        c = ["# The patterns in the mistakes", "", f"{head} The last thirty days: {sum(r.get('good') is True for r in rows)} done well, {sum(classes.values())} wrong.", "", "## By kind"]
        c += [f"- **{name}**: {n}. {CLASSES.get(name, ('', ''))[0]} {CLASSES.get(name, ('', ''))[1]}" for name, n in classes.most_common()] or ["- none"]
        c += ["", "## By tool", *([f"- {name}: failed {n} times" for name, n in tools.most_common(12)] or ["- none"]), "", "## Learned: went wrong, then worked"]
        c += [f"- “{_one(r['asked'])[:110]}”: {_way(r['steps']) or 'nothing done'} → {_way(r['solved']['steps'])}" for r in reversed(rows) if r.get("solved")][:40] or ["- nothing yet"]
        from . import insight

        return {"What I do when.md": insight.page(rows), f"{day} done well.md": "\n".join(a), f"{day} went wrong.md": "\n".join(b), "Patterns in mistakes.md": "\n".join(c)}


def _one(text: str) -> str:
    return " ".join(str(text).split())


def _way(steps: list[dict[str, Any]]) -> str:
    return " → ".join(s["tool"] + (f"({', '.join(f'{k}: {v}' for k, v in s['with'].items() if v)[:90]})" if s.get("with") else "") + ("" if s["ok"] else " ✗") for s in steps)


_WEAK = {_nfc(w) for w in "the a an to in of on and my me it is this that for with please now jinn at from you can could just আমার আমাকে একটু এখন জিন করো কর দাও এটা ওটা টা টি".split()}


def _core(text: str) -> set[str]:
    return {w for w in re.findall(r"[\w\u0980-\u09ff]+", _nfc(text).casefold()) if w not in _WEAK}


DEEDS = Deeds()
