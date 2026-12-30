/* Writing with the voice: he speaks, the words stand in the field, he changes them, and he sends.

   30 Dec 2026, Saif: "mic tipe voice to text jei part ta eta te thik moto detect korte parche na". What was wrong with it:
   - The noise of the room was only learned while it was quieter than a fixed measure. Beside a fan it was never learned: all of
     it counted as speech, no sentence ever ended. And a quiet microphone never came over the threshold, so nothing began.
   - What the ears could not do (not installed, an error) was thrown away without a word.
   - One blank too many in the text looked like a change by his own hand, and the words that followed were lost.
   - One word that was heard as English turned the ears to English for everything after it.
   Now the noise is what is left in the quietest moments, as in a talk. Each sentence is read by itself, in order, none is
   dropped, and the words come where the cursor stands. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};

  /** How loud a piece of sound is in the range where a voice carries. The deep hum of a fan or a car, which goes up and
      down like talk, counts for little: with it no pause was ever found (tried with a made-up fan on 30 Dec 2026). */
  window.jinn.makeLoudness = (rate = 16000, edge = 280) => {
    const a = Math.exp((-2 * Math.PI * edge) / rate);
    let x1 = 0, y1 = 0, y2 = 0, z2 = 0;
    return (chunk) => {
      let sum = 0;
      for (const x of chunk) { const y = a * (y1 + x - x1), z = a * (z2 + y - y2); (x1 = x), (y1 = y), (y2 = y), (z2 = z), (sum += z * z); }
      return Math.sqrt(sum / chunk.length);
    };
  };

  /** Cuts a stream of sound into sentences by loudness alone. feed() gives "begin", "end" or nothing. rate: chunks in a second. */
  window.jinn.makeSentences = (rate, longest = 22) => {
    const n = (seconds) => Math.max(1, Math.round(seconds * rate)), recent = [];
    let before = [], heard = null, loud = 0, quiet = 0, voiced = 0, levels = [], limit = 0.004, peak = 0;
    const floor = () => [...recent].sort((a, b) => a - b)[recent.length >> 3] ?? 0.002;
    function finish(cut = heard.length) {
      const chunks = heard.slice(0, cut), rest = heard.slice(cut), was = voiced;
      heard = null, before = rest, loud = quiet = voiced = 0, levels = [], peak = 0;
      return { chunks, voiced: was / rate };
    }
    return {
      get hearing() { return Boolean(heard); }, get limit() { return limit; }, get now() { return heard ? heard.slice() : []; }, get seconds() { return heard ? heard.length / rate : 0; }, get voiced() { return voiced / rate; }, get quiet() { return quiet / rate; },
      /** Gives {begin: true}, {sentence: {chunks, voiced}} or null. */
      feed(chunk, loudness) {
        recent.push(loudness), recent.length > n(4) && recent.shift();
        // A little above the noise is enough: whether it is a voice at all is heard by the ears a moment later.
        limit = Math.max(0.0012, Math.min(0.05, floor() * 1.7 + 0.0008));
        if (!heard) {
          before.push(chunk), before.length > n(1) && before.shift();
          loud = loudness > limit ? loud + 1 : Math.max(0, loud - 0.5);
          if (loud < Math.max(3, n(0.1))) return null;
          (heard = before), (before = []), (voiced = loud), (quiet = 0), (levels = heard.map(() => loudness));
          return { begin: true };
        }
        heard.push(chunk), levels.push(loudness), (peak = Math.max(peak * 0.999, loudness));
        // Beside a loud voice what is left of the breath is silence too.
        const speaks = loudness > Math.max(limit * 0.8, Math.min(peak * 0.06, limit * 2));
        speaks ? (voiced++, (quiet = 0)) : quiet++;
        if (quiet >= n(voiced < n(0.5) ? 0.6 : 0.85)) return { sentence: finish() };
        if (heard.length >= n(longest)) { // no breath for a long time: cut where it is quietest in the last five seconds
          let at = heard.length - n(5), least = Infinity;
          for (let i = at; i < heard.length - n(0.3); i++) { const sum = levels.slice(i, i + n(0.16)).reduce((a, b) => a + b, 0); if (sum < least) (least = sum), (at = i + n(0.08)); }
          return { sentence: finish(at), goes: true };
        }
        return null;
      },
      /** What is left when he ends it. */
      rest() { return heard && voiced >= n(0.12) ? finish() : null; },
    };
  };

  /** The field, and what stands in it: his own words before and after, and between them the ones being heard. */
  window.jinn.makeSlip = (field) => {
    let head = "", tail = "", live = "", mine = false;
    const joined = (a, b) => (!a || !b || /[\s([“"'-]$/.test(a) || /^[\s.,!?।;:)\]”]/.test(b) ? a + b : `${a} ${b}`);
    const here = () => { const at = field.selectionEnd ?? field.value.length; (head = field.value.slice(0, at)), (tail = field.value.slice(at)), (live = ""); };
    const lay = () => { const one = joined(head, live); mine = true, (field.value = joined(one, tail)), field.setSelectionRange(one.length, one.length), (mine = false); };
    here();
    return {
      here, get live() { return live; }, get busy() { return mine; },
      show(text) { (live = text.trim().replace(/\s+/g, " ")), lay(); },
      /** The words are final: they belong to him now, and the next ones come after them. */
      keep(text) { this.show(text), (head = joined(head, live)), (live = ""); },
    };
  };

  window.jinn.makeDictation = ({ field, rate, open, listen, glimpse, level, changed, note, problem, fit }) => {
    let on = null;
    function start(tongue = "") {
      const mine = { cut: window.jinn.makeSentences(rate), slip: window.jinn.makeSlip(field), line: [], reading: false, tongue, count: 0, zeros: 0, idle: 0, peeked: 0, words: 0, edited: false, told: "", sound: null, loudness: window.jinn.makeLoudness() };
      on = mine;
      mine.typed = () => { // he changes it himself: his hand is right, and what is being heard comes after it
        if (mine.slip.busy) return;
        if (mine.slip.live) mine.edited = true;
        mine.slip.here();
      };
      field.addEventListener("input", mine.typed), field.focus(), mine.slip.here(), changed();
      return open((chunk) => on === mine && hear(mine, chunk)).then((sound) => {
        mine.sound = sound;
        if (on !== mine) return sound.shut();
        note("Speak. Your words appear where the cursor is. Change what you like, then press Enter to send.");
      }, (error) => { if (on === mine) (on = null), end_(mine), problem(error); });
    }
    const end_ = (mine) => (field.removeEventListener("input", mine.typed), mine.sound?.shut(), changed());

    function hear(mine, chunk) {
      const sum = chunk.some((x) => x !== 0), loudness = mine.loudness(chunk), was = mine.cut.hearing, step = mine.cut.feed(chunk, loudness);
      level(Math.min(1, Math.max(0, loudness / Math.max(0.012, mine.cut.limit * 5))), mine.cut.hearing);
      mine.zeros = sum ? 0 : mine.zeros + 1, (mine.idle = mine.cut.hearing || mine.reading ? 0 : mine.idle + 1);
      if (mine.zeros === Math.round(rate * 2)) problem(new Error(`“${mine.sound?.name || "The microphone"}” gives pure silence. It may be muted by a key or a switch, or by the system.`));
      if (mine.idle === Math.round(rate * 9) && !mine.words && !mine.told) (mine.told = "idle"), note(`I hear no voice yet. I am listening through “${mine.sound?.name || "the standard microphone"}”. Another one can be chosen in Settings, Voice.`);
      if (mine.idle === Math.round(rate * 75)) return void (note("Nobody spoke for a while, so I stopped listening."), end());
      if (step?.sentence) put(mine, step.sentence);
      else if (step?.begin && !was) (mine.peeked = 0), changed();
      else if (mine.cut.hearing && !mine.line.length && !mine.reading && mine.cut.voiced > mine.peeked + 1.1 && mine.cut.quiet < 0.3) peek(mine);
    }
    /** While he goes on speaking the small ear shows what it has so far. It is only a glimpse: the whole sentence is read again. */
    async function peek(mine) {
      mine.peeked = mine.cut.voiced;
      const number = mine.count, text = await glimpse(mine.cut.now, mine.tongue).catch(() => "");
      if (text && on === mine && number === mine.count && !mine.edited && mine.cut.hearing && !mine.line.length && !mine.reading) mine.slip.show(text), fit();
    }
    function put(mine, sentence) {
      mine.count++, mine.line.push(sentence), changed();
      mine.work ||= read(mine).finally(() => (mine.work = null));
    }
    /** One sentence after the other, none is left out. */
    async function read(mine) {
      while (mine.line.length) {
        const { chunks, voiced } = mine.line.shift();
        mine.reading = true, changed();
        let text = "";
        try { text = (await listen(chunks, mine.tongue)) || ""; } catch (error) { mine.told !== error.message && ((mine.told = error.message), problem(error)); }
        mine.reading = false;
        if (text) {
          mine.words++, (mine.tongue = /[\u0980-\u09ff]/.test(text) ? (/[a-z]{3}/i.test(text) ? "" : "bn") : text.split(" ").length > 3 ? "en" : mine.tongue);
          if (mine.edited) mine.edited = false; // these words stood there already, and he has made them right
          else mine.slip.keep(text);
        } else {
          if (!mine.edited) mine.slip.show("");
          mine.edited = false;
          if (voiced > 1.2 && !mine.told) (mine.told = "words"), note("I heard a sound but no words in it. A little closer to the microphone helps.");
        }
        fit(), changed();
      }
    }
    /** Over. What he said last is still read: whoever sends waits for it. */
    async function end() {
      const mine = on;
      if (!mine) return;
      on = null;
      const last = mine.cut.rest();
      mine.sound?.shut(), changed();
      if (last) put(mine, last);
      await mine.work;
      end_(mine), field.focus();
    }
    return { start, end, get on() { return Boolean(on); }, get hearing() { return Boolean(on?.cut.hearing); }, get reading() { return Boolean(on?.reading); } };
  };
})();
