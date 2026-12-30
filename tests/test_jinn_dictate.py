"""Writing with the voice: sentences are found in a quiet room, beside a fan, with a weak microphone, and no word is lost."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

UI = Path(__file__).parents[1] / "src/jinn/ui"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs node")
_HEAD = f"""
global.window = global; require({json.dumps(str(UI / "dictate.js"))});
const J = window.jinn, rate = 16000 / 512; let seed = 5; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
/** Loudness over time: words of 0.35 s with small gaps, like a voice; between the sentences only the room. */
const room = (noise, s) => Array.from({{ length: Math.round(s * rate) }}, () => noise * (0.8 + rnd() * 0.4));
const talk = (noise, voice, s) => Array.from({{ length: Math.round(s * rate) }}, (_, i) => {{ const t = (i / rate) % 0.45; return noise * (0.8 + rnd() * 0.4) + (t < 0.35 ? voice * (0.45 + 0.55 * Math.sin((t / 0.35) * Math.PI)) : voice * 0.03); }});
"""


def _js(code: str):
    done = subprocess.run(["node", "-e", _HEAD + code], capture_output=True, text=True, timeout=40)
    assert done.returncode == 0, done.stderr[:900]
    return json.loads(done.stdout)


@pytest.mark.parametrize(("where", "noise", "voice"), [
    ("a quiet room", 0.0008, 0.05), ("a weak microphone", 0.0003, 0.007), ("a very weak one", 0.0002, 0.005), ("beside a fan", 0.02, 0.08), ("beside a loud fan", 0.03, 0.09), ("a loud voice", 0.002, 0.3),
])  # fmt: skip
def test_two_sentences_are_two_sentences_everywhere(where, noise, voice):
    found = _js(f"""
      const cut = J.makeSentences(rate), out = []; let begins = 0;
      for (const v of [...room({noise}, 1.5), ...talk({noise}, {voice}, 2.7), ...room({noise}, 1.6), ...talk({noise}, {voice}, 1.8), ...room({noise}, 2)]) {{
        const step = cut.feed([v], v); if (step?.begin) begins++; if (step?.sentence) out.push(step.sentence.chunks.length / rate);
      }}
      console.log(JSON.stringify({{ out, begins, left: Boolean(cut.rest()) }}));
    """)
    assert len(found["out"]) == 2 and found["begins"] == 2 and not found["left"], (where, found)
    assert 3.2 < found["out"][0] < 4.8 and 2.3 < found["out"][1] < 3.9, (where, found)


def test_who_speaks_at_once_and_who_never_stops_loses_nothing():
    found = _js("""
      let cut = J.makeSentences(rate), out = [], sent = 0;
      for (const v of [...talk(0.002, 0.06, 3), ...room(0.002, 1.4)]) { const s = cut.feed([v], v); if (s?.sentence) out.push(s.sentence.chunks.length / rate); }
      const first = out; out = [], (cut = J.makeSentences(rate));
      const all = [...room(0.002, 1), ...talk(0.002, 0.06, 60), ...room(0.002, 1.5)];
      for (const v of all) { const s = cut.feed([v], v); if (s?.sentence) out.push(s.sentence.chunks.length / rate); }
      const rest = cut.rest();
      const none = J.makeSentences(rate); let noise = 0;
      for (const v of room(0.02, 30)) if (none.feed([v], v)) noise++;
      const end = J.makeSentences(rate); for (const v of [...room(0.002, 1), ...talk(0.002, 0.06, 1.3)]) end.feed([v], v);
      console.log(JSON.stringify({ first, out, rest: rest && rest.chunks.length / rate, noise, end: end.rest().chunks.length / rate }));
    """)
    assert len(found["first"]) == 1 and found["first"][0] > 3
    total = sum(found["out"]) + (found["rest"] or 0)
    assert 3 <= len(found["out"]) <= 4 and max(found["out"]) <= 23 and 60 < total < 63  # cut where it is quietest, and every second is there
    assert found["noise"] == 0  # a fan alone never begins a sentence
    assert found["end"] > 1.3  # he presses the key while he still speaks


_FIELD = """
const field = { value: "", at: 0, hears: [], get selectionEnd() { return this.at; }, setSelectionRange(a) { this.at = a; }, addEventListener(_, f) { this.hears.push(f); }, removeEventListener(_, f) { this.hears = this.hears.filter((g) => g !== f); }, focus() {} };
const type = (value, at = value.length) => { field.value = value; field.at = at; field.hears.forEach((f) => f()); };
const wait = (ms) => new Promise((go) => setTimeout(go, ms)), notes = [], asked = []; let each, answers = [], slow = 0;
const D = J.makeDictation({ field, rate, open: async (f) => ((each = f), { shut() {}, name: "Test mic" }), listen: async (c, tongue) => { asked.push(tongue); await wait(slow); const a = answers.shift(); if (a instanceof Error) throw a; return a; }, glimpse: async () => "glimpse", level() {}, changed() {}, note: (t) => notes.push(t), problem: (e) => notes.push("!" + e.message), fit() {} });
const say = async (s = 1.5) => { for (const v of [...talk(0.002, 0.06, s), ...room(0.002, 1.1)]) each(new Float32Array(8).fill(v)); await wait(5); };
"""


def test_the_words_come_where_the_cursor_is_and_his_own_changes_stay():
    found = _js(_FIELD + """
      (async () => {
        const out = {};
        type("Dear all,  regards", 10);
        await D.start(); for (const v of room(0.002, 1)) each(new Float32Array(8).fill(v));
        answers = ["the meeting is at five. ", "আমি আসব।", "Bring the report"];
        await say(); out.one = field.value; await say(); out.two = field.value;
        type(field.value.replace("five", "six"), field.value.indexOf("আসব।") + 4 - 1); // he makes a word right
        await say(); out.three = field.value; out.asked = asked.slice();
        slow = 30; answers = ["first", "second", "third"]; type("");
        await Promise.all([say(), say(), say()]); await D.end(); out.queue = field.value;
        console.log(JSON.stringify(out));
      })();
    """)
    assert found["one"] == "Dear all, the meeting is at five. regards"
    assert found["two"] == "Dear all, the meeting is at five. আমি আসব। regards"
    assert found["three"] == "Dear all, the meeting is at six. আমি আসব। Bring the report regards"
    assert found["asked"] == ["", "en", "bn"]
    assert found["queue"] == "first second third"  # while one is read the others wait, and none is lost


def test_what_goes_wrong_is_said():
    found = _js(_FIELD + """
      (async () => {
        await D.start(); for (const v of room(0.0005, 10)) each(new Float32Array(8).fill(v));
        const idle = notes.slice(); notes.length = 0;
        answers = [new Error("The Bangla listening model is not installed yet"), "", "works again"];
        await say(); await say(2.5); await say(); const said = notes.slice(); notes.length = 0;
        for (let i = 0; i < rate * 3; i++) each(new Float32Array(8));
        console.log(JSON.stringify({ idle, said, silent: notes, value: field.value }));
      })();
    """)
    assert "Test mic" in found["idle"][-1] and "!The Bangla listening model is not installed yet" in found["said"] and found["value"] == "works again"
    assert found["silent"] and "pure silence" in found["silent"][0]


def test_the_hum_of_a_fan_counts_for_little_and_a_voice_for_much():
    found = _js("""
      const tone = (hz) => { const how = J.makeLoudness(); let v = 0; for (let k = 0; k < 20; k++) v = how(Float32Array.from({ length: 512 }, (_, i) => 0.1 * Math.sin((2 * Math.PI * hz * (i + k * 512)) / 16000))); return v; };
      console.log(JSON.stringify({ hum: tone(50), low: tone(120), voice: tone(700), high: tone(2500) }));
    """)
    assert found["hum"] < 0.005 and found["low"] < 0.02 and found["voice"] > 0.05 and found["high"] > 0.06
