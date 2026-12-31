/* What Jinn feels with him, as far as an eye can show it. One eye has no mouth and no brows, only two lids, a pupil, a place to look
   at, and its own weight on the water; that is enough, and more would only be busy. The large eye (glass.js), the small one in the bar and
   the one of the Small mode (eye.js) take the same shape from here.

   A feeling comes from what he said (mood.py, by plain rules on this computer) or from what came of the work. It comes quickly, stays a
   moment and goes by itself; then the eye shows again what Jinn does. What waits for his answer is always shown first. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  // top, low: how far the two lids are open. smile: how far the lower lid bows up in its middle. tilt: the head to one side.
  // wide: the pupil. big: the whole eye. dim: less light. to: where it looks. secs: how long. hop: a jump out of joy, jelly: the glass trembles.
  const POSES = {
    glad: { top: 0.94, low: 0.66, smile: 0.52, tilt: 0, wide: 0.5, big: 1.05, dim: 0, to: [0, -0.06], secs: 4.5, hop: 1, jelly: 0.6 },
    laugh: { top: 0.8, low: 0.6, smile: 0.62, tilt: 0.06, wide: 0.42, big: 1.04, dim: 0, to: [0, 0], secs: 3.2, hop: 0.7, jelly: 1.2 },
    care: { top: 0.64, low: 0.9, smile: 0.16, tilt: 0.17, wide: 0.86, big: 1.12, dim: 0.06, to: [0, 0.1], secs: 14 },
    hurt: { top: 0.42, low: 1, smile: 0, tilt: -0.2, wide: 0.24, big: 0.96, dim: 0.42, to: [0.1, 0.62], secs: 5 },
    sorry: { top: 0.52, low: 1, smile: 0, tilt: -0.13, wide: 0.26, big: 0.98, dim: 0.26, to: [0.05, 0.45], secs: 3 },
    wow: { top: 1, low: 1, smile: 0, tilt: 0, wide: 1.1, big: 1.24, dim: 0, to: [0, -0.1], secs: 2.4, hop: 0.45, jelly: 0.8 },
    found: { top: 1, low: 0.84, smile: 0.26, tilt: 0, wide: 0.9, big: 1.1, dim: 0, to: [0, 0], secs: 1.8, hop: 0.3, jelly: 0.5 },
    curious: { top: 0.9, low: 0.92, smile: 0, tilt: 0.24, wide: 0.72, big: 1.08, dim: 0, to: null, secs: 2.6 },
    hello: { top: 1, low: 0.78, smile: 0.34, tilt: 0.08, wide: 0.66, big: 1.06, dim: 0, to: [0, 0], secs: 3, hop: 0.6, jelly: 0.5 },
    night: { top: 0.36, low: 0.86, smile: 0.2, tilt: 0.1, wide: 0.4, big: 0.98, dim: 0.3, to: [0, 0.3], secs: 9 },
  };
  const REST = { top: 1, low: 1, smile: 0, tilt: 0, wide: null, big: 1, dim: 0, to: null };
  let name = "", until = 0, strong = 1, ways = [], looks = 0, found = 0;
  const now = () => (name && performance.now() < until ? name : (name = ""));
  const LOOKS_FOR = /^(?:find_files|find_program|web_search|search_\w+|research|recall|where_is|read_page|look_at_\w+|made_files|installed_book|empty_folders|learn_tool|ask_book|page_tables|what_is_here|what_is_on_screen|read_file|read_code|my_log|is_open|n8n)$/;
  window.jinn.feel = {
    get now() { return now(); },
    /** He said something, or something came of the work. */
    set(what, much = 1, secs) {
      if (!POSES[what]) return;
      const same = now() === what; // the same feeling again stays longer, without a second jump
      (name = what), (strong = Math.min(1, Math.max(0.4, much))), (until = performance.now() + (secs ?? POSES[what].secs) * 1000);
      ways.forEach((one) => one(what, same ? 0 : (POSES[what].hop || 0) * strong, same ? 0 : (POSES[what].jelly || 0) * strong));
    },
    clear() { name = ""; },
    on(one) { ways.push(one); },
    /** The shape of the eye now. A weak feeling is only half the way there. */
    get pose() {
      const at = POSES[now()];
      if (!at) return REST;
      const part = (key) => REST[key] + (at[key] - REST[key]) * strong;
      return { top: part("top"), low: part("low"), smile: part("smile"), tilt: part("tilt"), big: part("big"), dim: part("dim"), wide: at.wide, to: at.to };
    },
    /** Its work is looking for something: the eye reads line by line, until it is found. */
    search(tool, ok) {
      if (tool) return void (looks = LOOKS_FOR.test(tool) ? performance.now() : 0);
      if (looks && ok !== undefined) { const long = performance.now() - looks > 350; (looks = 0), ok && long && ((found = performance.now()), this.set("found")); }
      looks = 0;
    },
    get searches() { return looks > 0; },
    /** Where the eye stands while it reads: a few stops along each line, then back to the next one. */
    line(clock) {
      const row = Math.floor(clock / 1.3), x = Math.min(1, ((clock % 1.3) / 1.06)), stop = Math.floor(x * 5) / 5;
      return [-0.78 + 1.56 * stop, -0.34 + 0.3 * (row % 3)];
    },
  };
})();
