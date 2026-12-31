/* What happens round the Orb: the steps of a task as notes that tie themselves to each other, the
   search through his folders in the city (city.js), and the whole mind. Everything is drawn with
   the pencil of paint.js in the one picture of scene.js. Every movement follows something that
   really happened: a tool began or ended, a folder was looked through, a note was kept. */
(() => {
  "use strict";
  const { acts, scene, paint: g, city, flow, forms } = window.jinn;
  const { ICE, SKY, LILAC, MINT, SUN, ROSE, SNOW, MIST } = acts.colors;
  const RED = "#ff5b4d", TAU = Math.PI * 2;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const clamp = (x) => Math.max(0, Math.min(1, x));
  const smooth = (x) => ((x = clamp(x)), x * x * (3 - 2 * x));
  const out = (x) => 1 - (1 - clamp(x)) ** 3;
  const mix = (a, b, x) => a + (b - a) * x;
  const small = () => document.body.dataset.shape === "small";
  // Each part of the brain has a colour of its own, so that he sees at once where one ends and the next begins.
  const FIELD = { python: "#4f8dff", javascript: "#ffd166", html: "#ff8a5c", css: ICE, design: "#ff8fc7", architecture: "#9a8cff", devops: "#4fd1c5", tools: SUN, math: LILAC, physics: "#e08bff", ai: MINT, bangladesh: "#ff6f61" };
  const colorOf = (name) => FIELD[name] || MIST;
  const label = (key, text, x, y, color = "#c9dcf8", alpha = 1, bold = 500, size = 14) => g.say(key, text, x, y, { color, alpha, bold, size });
  let clock = 0;

  // ── The steps of one task ─────────────────────────────────────────────
  const END = 0.62; // how long an act takes to come to its end
  const LEAST = 0.55; // an act that is over at once is still seen
  let steps = [], done = 0, asking = false, folding = -1, onCards = false;
  const SLOTS = 16;
  // The act itself stands in the middle; what is done goes round it, in its order.
  /** With windows open the act is not laid over what he reads: it stands small beside the writing bar, with its words. */
  let tucked = false, tuckedAt = -9;
  const aside_ = () => { if (clock - tuckedAt > 0.4) (tuckedAt = clock), (tucked = document.body.dataset.shape === "full" && innerWidth > 1180 && [...document.querySelectorAll(".pane")].some((n) => !n.hidden && n.offsetWidth > 60 && getComputedStyle(n).visibility !== "hidden")); return tucked; };
  const spot = () => { if (aside_()) { const r = document.getElementById("bar").getBoundingClientRect(); return { size: 58, x: r.right + 42, y: r.top + r.height / 2, tucked: true }; } const { left, right, bottom } = scene.home(), size = Math.max(130, Math.min(340, bottom * 0.36, (right - left) * 0.4)); return { size, x: (left + right) / 2, y: bottom * 0.36 }; };
  const angle = (i) => -Math.PI * 0.94 + (i % SLOTS) * 0.33;
  const slot = (i) => { const { size, x, y } = spot(); return [x + Math.cos(angle(i)) * size * 1.02, y + Math.sin(angle(i)) * size * 0.74]; };
  // An act is a small picture of its own, laid over the room: two of them, for the one that goes and the one that comes.
  const actors = [0, 1].map(() => {
    const canvas = document.createElement("canvas");
    canvas.className = "actor";
    canvas.hidden = true;
    canvas.setAttribute("aria-hidden", "true");
    document.body.insertBefore(canvas, document.getElementById("talk"));
    return { canvas, pen: canvas.getContext("2d"), used: false };
  });
  function act(i, name, x, y, size, about) {
    const one = actors[i], ratio = Math.min(devicePixelRatio || 1, 1.25), wide = Math.ceil(Math.min(340, size) * 1.12 * ratio);
    one.used = true;
    if (one.canvas.width !== wide) one.canvas.width = one.canvas.height = wide;
    else one.pen.clearRect(0, 0, wide, wide);
    acts.draw(name, one.pen, wide / 2, wide / 2, wide / 1.12, { ...about, alpha: 1 });
    const shown = size * 1.12;
    one.canvas.hidden = false;
    Object.assign(one.canvas.style, { width: `${shown}px`, height: `${shown}px`, opacity: about.alpha, transform: `translate3d(${x - shown / 2}px, ${y - shown / 2}px, 0)` });
  }
  /** These really go out: lights fly to the lighthouse while they ask, and back from it with what was found. */
  const GOES_OUT = new Set(["web_search", "read_page", "research", "open_website", "search_in_browser", "look_at_page", "weather", "find_program", "install_program", "check_online_brain", "download_program", "ask_master", "build_from_scratch", "play_video", "model_ranking"]);
  const SHOWS_ITSELF = new Set(["visit", "agenda", "set_reminder", "help_setup", "windows_inside"]);
  const step = {
    start({ id, name, label: text, how = "", count = 0, words = "", at = "", to = "", kind = "", file = "" }) {
      if (SHOWS_ITSELF.has(name)) return; // what opens or floats up at once is its own picture
      if (folding >= 0) (steps = []), (done = 0), (folding = -1);
      const goes = Boolean(flow?.has(name, { kind })) || Boolean(at && (name === "open_folder" || name === "list_folder")); // the thing itself moves over the map: that is the picture
      if (!view && name !== "find_files") pose(goes ? "table" : "work");
      const one = { id, name, label: text, how, count, words, at, to, kind, goes, born: clock, over: -1, ok: true, left: -1, slot: -1 };
      steps.push(one);
      if (GOES_OUT.has(name)) (one.net = true), city?.online("out");
      if (goes && flow.has(name, { kind })) flow.begin({ id, name, kind, file, at, to });
      city?.go(at);
      if (to) setTimeout(() => city?.go(to), 1100);
      if (at && (name === "open_folder" || name === "list_folder")) pose("table"), city?.enter(at), name === "open_folder" && setTimeout(() => onCards || city?.enter(), 2600);
    },
    end({ id, ok, level, title, thing }) {
      const one = steps.find((s) => s.id === id);
      if (!one) return;
      if (one.goes) flow.end({ id, ok, ...thing });
      if (one.net) city?.online(ok ? "in" : ""), ok && setTimeout(() => steps.some((s) => s.net && s.over < 0) || city?.online(""), 1500);
      one.ok = ok;
      if (level !== undefined) one.level = level;
      one.over = Math.max(clock, one.born + LEAST);
      if (!city) return;
      if (ok) return void (one.goes || city.wave(MINT, 0.5));
      if (title !== "Not allowed") city.wave(RED, 0.9), city.mood(RED, 0.75), setTimeout(() => city.mood(asking ? SUN : ""), 1600); // red: something needs a look
    },
    ask(on) {
      asking = on;
      scene.calls(on);
      city?.mood(on ? SUN : "", 0.7);
    },
    finish() {
      if (!steps.length) return;
      for (const one of steps) if (one.over < 0) (one.over = clock), (one.ok = false);
      folding = Math.max(clock, ...steps.map((s) => s.over + END + (steps.length > 1 ? 0.75 : 0.35)));
      step.ask(false);
    },
    /** He pressed Stop: gone at once. */
    stop() {
      steps = [], done = 0, folding = -1, search = null;
      step.ask(false);
      city?.clear(), flow?.stop();
      if (!view) pose(onCards ? "cards" : "");
    },
  };
  /** Where the Orb stands and how the city is looked at belong together. */
  let aside = false, posed = "";
  function pose(name) {
    posed = name;
    if (!name && aside) return scene.stand("aside"), city?.look("room"); // he has put Jinn to the side
    scene.stand(name === "plans" ? "table" : name);
    city?.look(name || "room");
  }

  function drawSteps() {
    if (!steps.length) return;
    const place = spot(), core = city ? city.jinnAt(0) : [place.x, place.y + place.size], orb = { x: core[0], y: core[1] };
    if (folding >= 0 && flow?.busy) folding = Math.max(folding, clock + 0.1);
    // Only one act is on the stage. When the next one waits, the last one leaves at once: work is never held up.
    let on = steps.find((s) => s.left < 0);
    while (on) {
      const next = steps[steps.indexOf(on) + 1];
      const ended = on.over >= 0 && clock > on.over + (next && next.over >= 0 && clock > next.over ? 0 : END + (next ? 0 : 0.5));
      if (!ended || (!next && folding < 0)) break;
      on.left = clock;
      on.slot = steps.indexOf(on);
      on = next;
    }
    const fold = folding >= 0 ? clock - folding : -1;
    if (fold > 0.3) city?.go();
    if (fold > 0.3 && !onCards && !view && !search) pose("");
    if (fold > 0.95) return void ((steps = []), (done = 0), (folding = -1));
    // The little drawing belongs on the free water. Over a window it would be a stray sign that nobody can read (31 Dec 2026: a small
    // tree stood on the edge of his window, and he asked what it was): then only the line in the bar says what is being done.
    const r_ = place.size * 0.5, covered = [[0, 0], [-r_, -r_], [r_, -r_], [-r_, r_], [r_, r_]].some(([dx, dy]) => window.jinn.glass?.covers?.(place.x + dx, place.y + dy));
    if (covered) return;
    if (place.tucked) {
      const now = on || steps.at(-1), a = clamp((clock - now.born) / 0.3) * (fold > 0.3 ? 1 - clamp((fold - 0.3) / 0.5) : 1), end = now.over >= 0 ? clamp((clock - now.over) / END) : 0, color = asking ? SUN : end && !now.ok ? RED : "#eaf3ff";
      act(0, asking ? "permission" : now.name, place.x, place.y, place.size, { t: calm ? 0.7 : clock - now.born, end: asking ? 0 : end, ok: now.ok, how: now.how, count: now.count, words: now.words, level: now.level, alpha: a });
      g.say("on", (asking ? "Waiting for you" : now.label).slice(0, 26), place.x + 38, place.y, { size: 15, bold: 580, color, alpha: a, align: "left" });
      return;
    }
    const inward = fold > 0.3 ? smooth((fold - 0.3) / 0.6) : 0, flash = fold >= 0 ? Math.sin(clamp(fold / 0.3) * Math.PI) : 0, dim = asking ? 0.22 : 1;
    let before = null;
    steps.forEach((one, i) => {
      if (one.left < 0) return;
      const way = out((clock - one.left) / 0.5), [sx, sy] = slot(one.slot);
      const x = mix(mix(place.x, sx, way), orb.x, inward), y = mix(mix(place.y, sy, way) + Math.sin(way * Math.PI) * -46, orb.y, inward);
      const color = one.ok ? ICE : RED, a = (1 - inward) * dim;
      if (before) g.strand(before, [x, y], 0.16, ICE, 1.4 + flash * 1.6, (0.4 + flash * 0.6) * a * way);
      if (way < 0.9 && one.name !== "find_files" && !one.goes) act(1, one.name, x, y, mix(place.size, 34, way), { t: 9, end: 1, ok: one.ok, how: one.how, count: one.count, words: one.words, level: one.level, alpha: (1 - way) ** 3 * a });
      g.node(x, y, (4.4 + flash * 3) * way, color, a * (0.6 + flash * 0.4)), g.ring(x, y, 11 * way, color, 1.4, a * 0.6);
      if (i >= steps.length - 5 && way > 0.9 && steps.length > 1) { const right = Math.cos(angle(one.slot)) > 0; g.say(`s${one.id}`, one.label, x + (right ? 19 : -19), y, { size: 14, color: one.ok ? "#c9dcf8" : RED, alpha: a * 0.85, align: right ? "left" : "right" }); }
      before = [x, y];
    });
    if (!on) return;
    const t = clock - on.born, grown = out(t / 0.4), end = on.over >= 0 ? clamp((clock - on.over) / END) : 0, a = grown * (1 - inward), x = place.x, y = mix(mix(orb.y, place.y, 0.6), place.y, grown);
    const quietly = (on.name === "find_files" || on.goes) && !asking; // what happens on the map is the picture
    if (end && on.ok && !on.told && end >= 0.9) (on.told = true), done++;
    if (quietly) return;
    const color = asking ? SUN : end && !on.ok ? RED : ICE;
    // Until 28 Dec 2026 a line with three beads hung down from here to the floor. It looked like a stray mark, and he had it taken away.
    if (before) g.strand(before, [x - place.size * 0.3, y - place.size * 0.34], -0.12, ICE, 1.2, 0.3 * a * dim);
    g.glow(x, y, place.size * (0.7 + 0.25 * Math.sin(end * Math.PI)), color, (0.13 + 0.2 * Math.sin(end * Math.PI)) * a); // the answer is there: it lights up once
    act(0, asking ? "permission" : on.name, x, y, place.size * mix(0.5, 1, grown), { t: calm ? 0.7 : t, end: asking ? 0 : end, ok: on.ok, how: on.how, count: on.count, words: on.words, level: on.level, alpha: a });
    label("on", asking ? "Waiting for you" : on.label, x, y + place.size * 0.58, color === ICE ? "#fff" : color, a, 600, 19);
    if (done) label("done", `${done} done`, x, y + place.size * 0.58 + 23, "#c9dcf8", a * 0.75, 450, 15);
  }

  // ── The search: over the roofs, in the real order, slower than it was ─
  let search = null; // { way: [{ name, files, hits }], born, long, over }
  function scan({ folders, end }) {
    if (!view && !search) pose("table");
    if (!search) (search = { way: [], born: clock + 0.25, long: 0, over: -1 }), city?.clear(), city?.wave(ICE, 1);
    for (const [name, files, hits] of folders) {
      const known = search.way.find((w) => w.name === name);
      known ? ((known.files += files), (known.hits += hits)) : search.way.push({ name, files, hits, seen: false });
    }
    search.long = Math.max(1.1, Math.min(2.8, search.way.length * 0.085));
    if (end) search.over = search.born + search.long;
  }
  /** Seconds until the light has reached the last folder. */
  const searching = () => (search ? Math.max(0, search.born + search.long - clock) : 0);
  function arch(from, to, color, wide, alpha, part = 1) {
    const top = Math.min(from[1], to[1]) - 22 - Math.hypot(to[0] - from[0], to[1] - from[1]) * 0.17, m = [(from[0] + to[0]) / 2, top];
    const way = (x) => [(1 - x) ** 2 * from[0] + 2 * x * (1 - x) * m[0] + x * x * to[0], (1 - x) ** 2 * from[1] + 2 * x * (1 - x) * m[1] + x * x * to[1]], points = [];
    for (let i = 0; i <= 16; i++) points.push(way((i / 16) * clamp(part)));
    g.line(points, color, wide, alpha);
    return (x) => way(x * clamp(part));
  }
  function drawSearch() {
    if (!search || !city) return;
    const age = clock - search.born, gone = search.over >= 0 ? smooth((clock - search.over - 1.6) / 0.8) : 0;
    if (gone >= 1) return void ((search = null), city.go(), city.clear(), !view && pose(onCards ? "cards" : ""));
    const a = 1 - gone, many = search.way.length, at = calm ? many : clamp(age / search.long) * many, live = scene.place();
    let from = [live.x, live.y];
    search.way.forEach((one, i) => {
      const part = clamp(at - i), here = city.head(one.name), hit = one.hits > 0;
      if (part <= 0 || !here[2]) return;
      const flare = Math.max(0, 1 - (at - i) * (search.long / many) * 1.4), top = !one.name.includes("/");
      if (part >= 1 && !one.seen) (one.seen = true), hit ? city.mark(one.name, MINT, 0.85) : search.way.some((w) => w.hits && w.name.split("/")[0] === one.name.split("/")[0]) || (city.mark(one.name, SNOW, 0.6), setTimeout(() => city.mark(one.name), 260));
      if (part < 1) city.go(one.name);
      const way = arch(from, here, hit ? MINT : ICE, hit ? 2.2 : 1.3, (hit ? 0.75 : 0.1 + flare * 0.75) * a, part);
      if (part < 1) for (let k = 0; k < 4; k++) g.node(...way(clamp(1 - k * 0.07)), 5 - k, "#ffffff", a * (1 - k * 0.22)); // the light that goes from roof to roof
      if (flare > 0.05) g.node(here[0], here[1], 3 + flare * 4, hit ? MINT : SNOW, flare * a);
      if (hit) { // a green sign over every place with a hit
        const up = here[1] - 34, beat = 1 + 0.12 * Math.sin(clock * 5);
        g.fade([here[0], here[1]], [here[0], up + 9], MINT, 1.6, 0.9 * a, 0.9 * a), g.ring(here[0], up, 9 * beat, MINT, 2.2, a), g.line([[here[0] - 4, up], [here[0] - 1, up + 3.4], [here[0] + 4.5, up - 3.6]], "#ffffff", 2, a);
        label(`h${one.name}`, `${one.name.split("/").at(-1)}, ${one.hits}`, here[0], up - 23, "#fff", a, 600, 15);
      } else if (top && flare > 0.12) label(`h${one.name}`, one.name, here[0], here[1] - 18, "#c9dcf8", flare * a);
      from = here;
    });
    const middle = city.at(0, 0, 0), files = search.way.reduce((sum, w, i) => sum + w.files * clamp(at - i), 0);
    label("count", Math.round(files).toLocaleString("en"), middle[0], middle[1] - 9, "#fff", a, 600, 27), label("counted", "files looked at", middle[0], middle[1] + 14, "#c9dcf8", a * 0.85);
  }

  // ── Views: his city, and Jinn's whole mind ────────────────────────────
  let view = "", shown = 0, pointer = null;
  let mind = { nodes: [], pairs: [], fields: {}, school: { models: [] } };
  let notes = []; // where they are on the screen now: [x, y, field, index]
  function setView(name) {
    if (name === view) return;
    if (view === "mind") scene.camera(); // the camera of the mind goes back, or the ball at home stands a little to the left of its place
    view = name;
    if (name === "mind") Object.assign(eye, { near: "", spin: 0, big: 0.7, x: 0, y: 0, his: -99 }), (eye.to.big = 1), (eye.to.tilt = 0.34), (talk = null), (waiting = []); // the camera comes closer
    if (name === "mind" || name === "bench" || name === "plans") pose(name);
    else pose(onCards ? "cards" : name === "space" ? "table" : "");
    shown = 0;
  }
  // The brain: every light in it is one checked note. The folds are only its form and stay dark.
  // Each field has its own region, as large as what is known of it. Round it sit those who teach and
  // learn; between them runs only what really happened: a question, the answers, who decided, what stays.
  const eye = { turn: 0.5, tilt: 0.34, big: 1, x: 0, y: 0, to: { turn: 0.5, tilt: 0.34, big: 1 }, spin: 0, near: "", held: 0, his: -99 };
  let places = []; // where every note is: [x, y, z, field, index]
  let centres = {}; // the middle of each region on the skin, and how large it is
  let born = []; // when a note came into being while he was looking
  let branches = []; // from every note to the one it grew out of: a tree of nerves in each part
  let tracts = []; // the ways from part to part, and from each part to Jinn's own layer in the middle
  let hubs = {}; // where the tree of each part begins, deep inside
  let sparks = []; // thoughts on their way: a note, up its branch, over to the middle
  const CORE = [-0.05, 0.02, 0], APART = 0.12; // so far the parts stand from each other, that each is seen as one
  const then = { at: Infinity, counts: null }; // how many notes there were at the moment he looks at
  const ORDER = ["bangladesh", "architecture", "devops", "tools", "python", "javascript", "html", "css", "design", "ai", "math", "physics"]; // what is near in life lies near here
  /** A direction, laid on the skin of the brain: x to the front, y up, z to the sides. */
  function skin(x, y, z, deep = 1) {
    const side = z < 0 ? -1 : 1, gap = Math.exp(-((z / 0.16) ** 2)) * clamp(y + 0.45);
    let r = 1 + 0.028 * Math.sin(8 * x + 3 * Math.sin(5 * y + side) + 5 * z) - 0.15 * gap;
    r *= 1 - 0.13 * clamp(x - 0.35) + 0.05 * Math.sin((x + 0.2) * 2.4); // slimmer in front
    const low = y < 0 ? 0.5 + 0.13 * clamp(1 - Math.abs(x - 0.1) * 1.6) * clamp(Math.abs(z) * 1.6) : 0.74; // flat below, with the lobes at the sides
    return [x * 1.06 * r * deep, y * low * r * deep, z * 0.74 * r * deep + side * 0.03];
  }
  const folds = (() => { // the lines between the folds, once
    const lines = [];
    for (const side of [-1, 1]) for (let i = 0; i < 15; i++) {
      const lean = 0.07 + (i / 14) * 2.15, line = [];
      for (let n = 0; n <= 76; n++) {
        const u = n / 76, a = (0.045 + 0.91 * u) * Math.PI + 0.035 * Math.sin(u * 41 + i * 1.9), w = lean + (i ? 0.105 : 0.02) * Math.sin(u * 24 + i * 2.3 + side) + (i ? 0.05 : 0) * Math.sin(u * 47 + i * 1.3);
        line.push(skin(Math.cos(a), Math.sin(a) * Math.cos(w), side * Math.sin(a) * Math.sin(w), 1.005));
      }
      lines.push(line);
    }
    for (let i = 0; i < 6; i++) { // the small brain behind, below
      const line = [], y = -0.36 - i * 0.052, r = 0.31 * Math.sqrt(Math.max(0.1, 1 - ((i - 2.3) / 4) ** 2));
      for (let n = 0; n <= 16; n++) { const a = Math.PI * (0.42 + 1.16 * (n / 16)); line.push([-0.6 + Math.cos(a) * r, y, Math.sin(a) * r * 1.35]); }
      lines.push(line);
    }
    for (const s of [-0.07, 0, 0.07]) lines.push([[-0.2 + s, -0.3, s], [-0.24 + s, -0.55, s], [-0.3 + s * 0.8, -0.82, s]]); // and the stem
    return lines;
  })();
  function settleMind() {
    const all = mind.nodes.length, names = Object.keys(mind.fields).sort((p, q) => (ORDER.indexOf(p) + 99 * (ORDER.indexOf(p) < 0)) - (ORDER.indexOf(q) + 99 * (ORDER.indexOf(q) < 0)));
    const count = Object.fromEntries(names.map((n) => [n, 0]));
    for (const field of mind.nodes) count[field] = (count[field] || 0) + 1;
    const spots = Array.from({ length: all }, (_, i) => { const y = 1 - (2 * (i + 0.5)) / all, r = Math.sqrt(1 - y * y), a = i * 2.399963; return [Math.cos(a) * r, y, Math.sin(a) * r]; });
    const own = {}, laid = new Map(), skins = (p) => { let at = laid.get(p); if (!at) laid.set(p, (at = skin(...p))); return at; };
    (function share(list, points) { // cut in two, as large as what belongs there, until every field has its region
      if (list.length < 2) return void (own[list[0]] = points);
      const half = Math.ceil(list.length / 2), first = list.slice(0, half), need = first.reduce((sum, n) => sum + count[n], 0);
      let axis = 0, wide = -1;
      for (const k of [0, 1, 2]) { let low = 9, high = -9; for (const p of points) (low = Math.min(low, p[k])), (high = Math.max(high, p[k])); if (high - low > wide + 0.1) (wide = high - low), (axis = k); }
      const sorted = points.slice().sort((p, q) => p[axis] - q[axis]);
      share(first, sorted.slice(0, need)), share(list.slice(half), sorted.slice(need));
    })(names, spots);
    centres = {}, hubs = {};
    const out_ = {};
    for (const n of names) {
      const mid = own[n].reduce((s, p) => [s[0] + p[0], s[1] + p[1], s[2] + p[2]], [0, 0, 0]), long = Math.hypot(...mid) || 1;
      if (own[n].length) {
        const at = skin(mid[0] / long, mid[1] / long, mid[2] / long), far = Math.hypot(...at) || 1;
        out_[n] = at.map((v) => (v / far) * APART), centres[n] = [...at.map((v, k) => v + out_[n][k]), Math.sqrt(own[n].length / all) * 1.05];
        hubs[n] = [...at.map((v, k) => v * 0.52 + out_[n][k]), n, -1];
      }
      own[n].sort((p, q) => Math.hypot(p[0] - mid[0] / long, p[1] - mid[1] / long, p[2] - mid[2] / long) - Math.hypot(q[0] - mid[0] / long, q[1] - mid[1] / long, q[2] - mid[2] / long)); // it grows from its middle
    }
    for (const line of folds) for (const p of line) { // a fold has the colour of the field it lies in
      let near = 0.2, field = "";
      for (const n of names) for (let i = 0; i < own[n].length; i += 3) { const q = skins(own[n][i]), d = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]); if (d < near) (near = d), (field = n); }
      p[3] = g.rgb(field ? colorOf(field) : "#5f86bd"), p[4] = field, p[5] = out_[field] || [0, 0, 0];
    }
    const seen = {};
    // Every note lies in the body of its part, not only on the skin, and holds on to the one before it that is nearest on
    // the way to the root. So each part grows one branched tree, as nerve cells do, and a new note is a new twig.
    const grown = Object.fromEntries(names.map((n) => [n, hubs[n] ? [{ at: hubs[n], far: 0, from: null }] : []]));
    branches = [];
    places = mind.nodes.map((field, i) => {
      const n = (seen[field] = (seen[field] ?? -1) + 1), p = own[field]?.[n] || [0, 1, 0], away = out_[field] || [0, 0, 0], deep = 0.97 - 0.36 * Math.pow((n * 0.618) % 1, 1.7);
      const at = [...skin(...p, deep).map((v, k) => v + away[k]), field, i], tree = grown[field];
      let best = null, cost = Infinity;
      for (const one of tree) { const d = Math.hypot(one.at[0] - at[0], one.at[1] - at[1], one.at[2] - at[2]), c = d + one.far * 0.3; if (c < cost) (cost = c), (best = one); }
      if (!best) return at;
      const root = best.at, before = best.from?.at || CORE, d = Math.hypot(root[0] - at[0], root[1] - at[1], root[2] - at[2]), back_ = Math.hypot(root[0] - before[0], root[1] - before[1], root[2] - before[2]) || 1;
      const twig = { at, far: best.far + d, from: best, load: 1, mid: [0, 1, 2].map((k) => (root[k] + at[k]) / 2 + ((root[k] - before[k]) / back_) * d * 0.2) }; // it leaves in the direction in which the branch came
      tree.push(twig), branches.push(twig), (at[5] = twig);
      return at;
    });
    for (let i = branches.length - 1; i >= 0; i--) if (branches[i].from.load) branches[i].from.load += branches[i].load; // the nearer to the root, the thicker
    // From part to part: to the two that lie nearest, and where notes of two parts really belong together.
    const both = {}, there = names.filter((n) => hubs[n]), apart = (p, q) => Math.hypot(hubs[p][0] - hubs[q][0], hubs[p][1] - hubs[q][1], hubs[p][2] - hubs[q][2]), key = (p, q) => (p < q ? `${p}|${q}` : `${q}|${p}`);
    for (const n of there) for (const m of there.filter((x) => x !== n).sort((p, q) => apart(n, p) - apart(n, q)).slice(0, 2)) both[key(n, m)] = 1;
    for (const [p, q] of mind.pairs) { const x = places[p], y = places[q]; if (x && y && x[3] !== y[3] && hubs[x[3]] && hubs[y[3]]) both[key(x[3], y[3])] = (both[key(x[3], y[3])] || 0) + 1; }
    const way = (p, q, pull, from, to, strong) => { // three threads that lie beside each other
      for (const s of [-1, 0, 1]) {
        const m = [0, 1, 2].map((k) => ((p[k] + q[k]) / 2) * pull + s * 0.035 * (k === 1 ? 1 : 0.6)), points = [];
        for (let i = 0; i <= 9; i++) { const t = i / 9; points.push([0, 1, 2].map((k) => (1 - t) * (1 - t) * p[k] + 2 * t * (1 - t) * m[k] + t * t * q[k])); }
        tracts.push({ points, from: g.rgb(from), to: g.rgb(to), strong: s ? strong * 0.6 : strong, a: p[3], b: q[3] });
      }
    };
    tracts = [];
    for (const [pair, times] of Object.entries(both).sort((p, q) => q[1] - p[1]).slice(0, 26)) { const [p, q] = pair.split("|"); way(hubs[p], hubs[q], 0.62, colorOf(p), colorOf(q), Math.min(1, 0.42 + times * 0.06)); }
    for (const n of there) way([...hubs[n].slice(0, 3), n], [...CORE, ""], 0.8, colorOf(n), MINT, 0.5);
  }
  let sight = null, frame = { x: 0, y: 0, wide: 300 };
  function lookAtMind() {
    const open = innerWidth > 1180, left = open ? 372 : 24, right = innerWidth - (open ? 432 : 24), top = 26, bottom = innerHeight - 156;
    frame = { left, right, top, bottom, x: (left + right) / 2, y: top + (bottom - top) * 0.53, wide: Math.min((right - left) * 0.335, (bottom - top) * 0.44) };
    const ct = Math.cos(eye.turn), st = Math.sin(eye.turn), cl = Math.cos(eye.tilt), sl = Math.sin(eye.tilt);
    sight = ([x, y, z]) => {
      const rx = x * ct - z * st, rz = x * st + z * ct, ry = y * cl - rz * sl, rd = y * sl + rz * cl, near = 4.2 / (4.2 - rd * Math.min(1.5, eye.big));
      return [frame.x + (rx - eye.x) * frame.wide * near * eye.big, frame.y - (ry - eye.y) * frame.wide * near * eye.big, near, rd];
    };
  }
  /** Who sits round it. Jinn's own layer lies in the middle, where every wish comes by first. */
  const brains = () => {
    const { left, right, top, bottom, x, y } = frame, own = mind.school?.own?.at(-1), models = mind.school?.models || [];
    const at = { nemotron: [x + (right - left) * 0.0, top + 34, 0], gemma: [left + 70, y - 40, 1], qwen: [right - 70, y - 40, -1] };
    const put = models.map((one, i) => { const [px, py, side] = at[one.id] || Object.values(at)[i % 3], last = one.tools?.at(-1); return { ...one, x: px, y: py, side, color: one.teacher ? SUN : LILAC, mark: last ? `${last.right} of ${last.of}` : "" }; });
    const core = sight([-0.05, 0.02, 0]);
    return [...put, { id: "jinn", name: "Jinn’s own layer", x: core[0], y: core[1], side: 0, color: MINT, core: true, mark: own ? `${own.right} of ${own.of}` : "" }, { id: "saif", name: "The judge", x, y: bottom - 6, side: 0, color: SNOW, mark: "" }];
  };
  const front = (d) => 0.13 + 0.87 * smooth((d + 0.42) / 0.75); // what lies behind shines only a little through
  function noteNear(x, y) {
    let best = null, near = 11;
    for (const [nx, ny, , i] of notes) { const d = Math.hypot(nx - x, ny - y); if (d < near) (near = d), (best = i); }
    return best;
  }
  function drawMind(orb, ratio, dt) {
    const soft = 1 - Math.exp(-dt * 4.5), a = shown;
    if (!eye.held && !calm) {
      if (clock - eye.his > 14 && !eye.near) eye.to.turn += (0.42 + 0.62 * Math.sin(clock * 0.09) - eye.to.turn) * (1 - Math.exp(-dt * 0.5)); // left alone it sways, so that it is always seen as a brain
      else eye.to.turn += dt * eye.spin, (eye.spin *= Math.exp(-dt * 1.6));
    }
    eye.turn += (eye.to.turn - eye.turn) * (1 - Math.exp(-dt * 11));
    eye.tilt += (eye.to.tilt - eye.tilt) * (1 - Math.exp(-dt * 11));
    eye.big += (eye.to.big - eye.big) * soft;
    const c = centres[eye.near];
    let tx = 0, ty = 0;
    if (c) { const ct = Math.cos(eye.turn), st = Math.sin(eye.turn), rz = c[0] * st + c[2] * ct; (tx = c[0] * ct - c[2] * st), (ty = c[1] * Math.cos(eye.tilt) - rz * Math.sin(eye.tilt)); }
    eye.x += (tx - eye.x) * soft;
    eye.y += (ty - eye.y) * soft;
    lookAtMind();
    const zero = sight([0, 0, 0]);
    scene.camera(zero[0] - orb.x, zero[1] - orb.y, eye.big, true);
    const quiet = (eye.near ? 0.5 : 1) * a;
    for (const [name, at] of Object.entries(centres)) { const p = sight(at.map((v, k) => (k < 3 ? v * 0.72 : v))); g.glow(p[0], p[1], at[3] * frame.wide * eye.big * 1.15, colorOf(name), 0.13 * front(p[3]) * a * (eye.near && eye.near !== name ? 0.3 : 1)); } // the light inside each part
    for (const line of folds) {
      let before = null, was = 0, hue = null, part = null;
      for (const point of line) {
        const o = point[5] || [0, 0, 0], p = sight([point[0] + o[0], point[1] + o[1], point[2] + o[2]]), see = front(p[3]) * 0.46 * quiet * (eye.near && point[4] === eye.near ? 1.7 : 1);
        if (before && part === point[4]) g.piece(before[0], before[1], p[0], p[1], hue, was, point[3], see, 1.4); // between two parts the fold is open
        (before = p), (was = see), (hue = point[3]), (part = point[4]);
      }
    }
    for (const one of tracts) {
      const dim = eye.near ? (one.a === eye.near || one.b === eye.near ? 1.2 : 0.2) : 0.75;
      let before = null;
      one.points.forEach((point, i) => { const p = sight(point), t = i / 9, see = one.strong * 0.4 * dim * a * (0.4 + 0.6 * front(p[3])); if (before) g.piece(before[0], before[1], p[0], p[1], t < 0.55 ? one.from : one.to, before[4], t < 0.45 ? one.from : one.to, see, 1.3); before = [...p.slice(0, 4), see]; });
    }
    // He points at a note: the whole way from it to the root and on to the middle is lit.
    const at_ = pointer && noteNear(...pointer), lit = new Set();
    for (let one = at_ !== null && at_ !== undefined && places[at_]?.[5]; one; one = one.from) lit.add(one);
    for (const one of branches) {
      if (one.at[4] >= then.at) continue;
      const name = one.at[3], on = lit.has(one), color = g.rgb(on ? "#ffffff" : colorOf(name)), dim = eye.near && eye.near !== name ? 0.2 : 1, x = sight(one.from.at), m = sight(one.mid), y = sight(one.at), wide = Math.min(3.6, 0.75 + Math.log2(one.load) * 0.42) * Math.min(1.5, eye.big) * (on ? 1.5 : 1);
      const see = (p) => (on ? 0.95 : 0.24 + 0.09 * Math.min(4, Math.log2(one.load))) * a * dim * front(p[3]);
      g.piece(x[0], x[1], m[0], m[1], color, see(x), color, see(m), wide), g.piece(m[0], m[1], y[0], y[1], color, see(m), color, see(y), wide * 0.86);
    }
    for (const [name, hub] of Object.entries(hubs)) { const p = sight(hub), see = front(p[3]) * a * (eye.near && eye.near !== name ? 0.25 : 1); g.glow(p[0], p[1], 20 * eye.big, colorOf(name), 0.5 * see), g.node(p[0], p[1], 3.4 * Math.min(1.6, eye.big), colorOf(name), see); }
    // Light runs only where something truly worked: from a note that lay before a good answer of the last weeks, down its branch to the
    // root and on to the middle. The oftener it helped, the oftener it runs. Until 31 Dec 2026 any note was taken by chance.
    const helped = mind.used || [];
    if (!calm && helped.length && branches.length && sparks.length < 22 && Math.random() < dt * Math.min(9, 1.2 + helped.length * 0.6)) {
      let sum = 0, want = Math.random() * helped.reduce((all, [, n]) => all + Math.min(8, n), 0), which = helped[0];
      for (const row of helped) if ((sum += Math.min(8, row[1])) >= want) { which = row; break; }
      let one = places[which[0]]?.[5];
      if (one && one.at[4] < then.at) {
        const points = [], name = one.at[3];
        for (; one?.mid; one = one.from) points.push(one.at, one.mid);
        points.push(hubs[name], [0, 1, 2].map((k) => (hubs[name][k] + CORE[k]) / 2 * 0.9), CORE);
        sparks.push({ points, name, born: clock, long: 0.5 + points.length * 0.13 });
      }
    }
    sparks = sparks.filter((one) => {
      const t = (clock - one.born) / one.long;
      if (t >= 1) return false;
      for (let i = 0; i < 3; i++) {
        const u = clamp(t - i * 0.025) * (one.points.length - 1), k = Math.min(one.points.length - 2, Math.floor(u)), f = u - k, p = sight([0, 1, 2].map((n) => one.points[k][n] * (1 - f) + one.points[k + 1][n] * f));
        g.node(p[0], p[1], (2.6 - i * 0.6) * Math.min(1.5, eye.big), i ? colorOf(one.name) : "#ffffff", (1 - i * 0.3) * a * (0.35 + 0.65 * front(p[3])) * Math.min(1, (1 - t) * 6));
      }
      return true;
    });
    const fresh = [], grow = Math.min(2.2, Math.max(1, eye.big * 0.95)) * Math.min(1.15, frame.wide / 330);
    notes = [];
    for (const at of places) {
      if (at[4] >= then.at) continue;
      const p = sight(at), f = front(p[3]), see = f * a * (eye.near && eye.near !== at[3] ? 0.3 : 1), color = colorOf(at[3]);
      if (then.at < places.length && at[4] > then.at - 10) fresh.push([p, at]);
      g.glow(p[0], p[1], (4 + f * 5) * grow, color, 0.5 * see), g.dot(p[0], p[1], (0.9 + f * 1.05) * grow * (at_ === at[4] ? 2.4 : 1), f > 0.78 || at_ === at[4] ? "#ffffff" : color, 0.95 * see);
      if (f > 0.5) notes.push([p[0], p[1], at[3], at[4]]);
    }
    for (const [p, at] of fresh) { const t = clamp((then.at - at[4]) / 10); g.node(p[0], p[1], 5 * (1 - t) + 1.5, SNOW, a), g.ring(p[0], p[1], 6 + t * 26, colorOf(at[3]), 1.8, (1 - t) * a); } // just then it was learned
    for (const [i, n] of mind.used || []) { // the notes that helped him stand out, with a ring that grows with how often
      const at = places[i], p = at && at[4] < then.at && sight(at), see = p ? (0.35 + 0.65 * front(p[3])) * a * (eye.near && eye.near !== at[3] ? 0.3 : 1) : 0;
      if (p) g.node(p[0], p[1], 2.4 * grow, "#ffffff", see), g.ring(p[0], p[1], (4.5 + Math.min(6, n)) * grow, colorOf(at[3]), 1.3, 0.8 * see);
    }
    born = born.filter(([i, at]) => { // a new note: it is born with a ring round it
      const t = clock - at, p = places[i] && sight(places[i]);
      if (!p || t > 3) return false;
      if (t > 0) g.node(p[0], p[1], 7 * Math.min(1, t * 2) * (1 - clamp((t - 2) / 1)) + 1, SNOW, a), g.ring(p[0], p[1], 8 + out(t / 1.4) * 44, colorOf(places[i][3]), 2, 1 - clamp(t / 1.4));
      return true;
    });
    // The names stand outside, each on a thread from its region, and move apart when they would touch.
    const tags = Object.entries(centres).map(([name, at]) => { const p = sight(at), q = sight([at[0] * 1.3, at[1] * 1.34, at[2] * 1.34]); return { name, p, x: Math.max(frame.x - frame.wide * 1.2, Math.min(frame.x + frame.wide * 1.2, q[0])), y: q[1], see: smooth((p[3] + 0.12) / 0.4) * a * (eye.near && eye.near !== name ? 0.25 : 1) }; }).filter((t) => t.see > 0.03).sort((m, n) => m.y - n.y);
    for (let round = 0; round < 3; round++) for (let i = 0; i < tags.length; i++) for (let j = i + 1; j < tags.length; j++) if (Math.abs(tags[i].x - tags[j].x) < 104 && Math.abs(tags[i].y - tags[j].y) < 38) { const push = (38 - Math.abs(tags[i].y - tags[j].y)) / 2; (tags[i].y -= push), (tags[j].y += push); }
    for (const one of brains()) for (const tag of tags) { // the names of the parts give way to those who sit round it
      const need = one.core ? 64 : one.id === "saif" ? 74 : 70, d = tag.y - one.y;
      if (Math.abs(tag.x - one.x) < 104 && Math.abs(d) < need) tag.y = one.y + (d < 0 || one.id === "saif" ? -need : need);
    }
    for (const { name, p, x, y, see } of tags) {
      g.fade([p[0], p[1]], [x, y + (p[1] > y ? 18 : -10)], colorOf(name), 1.2, 0.8 * see, 0.25 * see);
      label(`f${name}`, name === "ai" ? "AI" : name === "css" || name === "html" ? name.toUpperCase() : name[0].toUpperCase() + name.slice(1), x, y - 4, "#fff", see, 620, 16);
      label(`n${name}`, `${(then.counts ? then.counts[name] || 0 : mind.fields[name]).toLocaleString("en")} notes`, x, y + 13, "#b9d2f2", see * 0.85, 450, 13);
    }
    for (const one of brains()) {
      const see = a * (eye.near && !one.core ? 0.14 : 1);
      if (one.core) { const beat = 1 + Math.sin(clock * 1.6) * 0.05; g.glow(one.x, one.y, 54 * beat, MINT, 0.3 * see), g.node(one.x, one.y, 6, MINT, see), g.ring(one.x, one.y, 14 * beat, MINT, 1.6, 0.8 * see), g.say("mjinn", "Jinn’s own layer", one.x, one.y + 30, { size: 15, bold: 640, alpha: 0.95 * see, kind: "glass" }), one.mark && g.say("wjinn", one.mark, one.x, one.y + 51, { size: 13, alpha: 0.9 * see, color: "#b9f5d8" }); continue; }
      g.node(one.x, one.y, 8, one.color, see), g.ring(one.x, one.y, 17, one.color, 1.8, 0.8 * see);
      if (one.here) g.ring(one.x, one.y, 23 + Math.sin(clock * 3) * 1.5, one.color, 1, 0.5 * see); // it is in the memory now
      const low = one.id === "saif" ? -30 : one.id === "nemotron" ? 0 : 36, wide = one.id === "nemotron" ? 28 : 0;
      g.say(`m${one.id}`, one.name, one.x + wide, one.y + low, { size: 17, bold: 640, alpha: see, align: wide ? "left" : "center" });
      if (one.mark && !talk?.answers?.[one.id]) g.say(`w${one.id}`, one.mark, one.x + wide, one.y + low + 19, { size: 13.5, alpha: 0.85 * see, color: "#b9d2f2", align: wide ? "left" : "center" });
    }
  }

  // One story at a time: a question, what each of them answered, who decided, and what stays.
  let talk = null, waiting = [];
  function lesson(one) {
    waiting.push(one);
    if (waiting.length > 6) waiting.splice(0, waiting.length - 6);
  }
  const cut = (text = "", most = 64) => { text = String(text).replace(/\s+/g, " ").trim(); return text.length > most ? `${text.slice(0, most - 1).trimEnd()}…` : text; };
  function drawBeams() {
    if (view !== "mind" || !sight) return;
    if (!talk && waiting.length) talk = { ...waiting.shift(), born: clock };
    if (!talk) return;
    const t = clock - talk.born, long = talk.answers ? 7.2 : 3.4;
    if (t > long) return void (talk = null);
    const who = Object.fromEntries(brains().map((b) => [b.id, b])), a = shown * smooth(t / 0.4) * (1 - smooth((t - long + 0.7) / 0.7)), region = centres[talk.field] && sight(centres[talk.field]);
    const to = who[talk.to] || who.jinn, teacher = who[talk.from], judge = who.saif, asker = talk.kind === "study" ? { x: frame.left + 40, y: frame.top + 60 } : who.nemotron || who.gemma;
    if (talk.again) g.say("t-when", talk.again, frame.x, frame.top + 72, { size: 13, color: "#8fb0d6", alpha: a });
    const run = (p, q, bend, color, from, last, wide = 2.2) => { // a light that runs along its way and leaves the way behind for a moment
      const x = clamp((t - from) / last), way = g.strand([p.x, p.y], [q.x, q.y], bend, color, wide, 0.75 * a * (1 - smooth((t - from - last - 0.8) / 0.8)), smooth(x));
      if (t > from && x < 1) for (let i = 0; i < 4; i++) g.node(...way(clamp(smooth(x) - i * 0.05)), 4.2 - i * 0.7, color, (1 - i * 0.22) * a);
    };
    let at = 0.2;
    if (talk.ask) g.say("t-ask", cut(talk.ask, 78), frame.x, frame.top + 94, { size: 16, bold: 560, alpha: a, kind: "glass" });
    if (talk.answers) {
      const said = Object.entries(talk.answers).filter(([id]) => who[id]);
      for (const [id] of said) if (who[id] !== asker) run(asker, who[id], who[id].side * 0.22 || 0.1, ICE, at, 0.9);
      if (t > 1.2) for (const [id, one] of said) {
        const b = who[id], see = a * smooth((t - 1.2) / 0.35), color = one.ok === undefined ? SNOW : one.ok ? MINT : ROSE, high = id === "nemotron" ? 19 : 62;
        g.say(`t-a${id}`, cut(one.said, 26), b.x + (id === "nemotron" ? 28 : 0), b.y + high, { size: 14.5, bold: 560, color, alpha: see, align: id === "nemotron" ? "left" : "center" });
        if (one.ok !== undefined) g.ring(b.x, b.y, 17 + out((t - 1.2) / 0.7) * 22, color, 2.4, (1 - clamp((t - 1.2) / 0.7)) * a);
      }
      at = 2.2;
    }
    if (talk.by && t > at) { // who decided it
      run(judge, to, 0.12, talk.ok === false ? ROSE : SNOW, at, 0.7, 1.4);
      g.say("t-by", talk.by === "Saif" ? "You decided it" : `Decided by ${talk.by}`, judge.x, judge.y + 18, { size: 14, color: "#dbe8ff", alpha: a * smooth((t - at) / 0.4) });
      at += 0.9;
    }
    if (teacher && teacher !== to) run(teacher, to, -0.26, SUN, at, 0.9), (at += 1.1);
    if (talk.ok !== undefined && t > at) {
      const color = talk.ok ? MINT : ROSE;
      g.ring(to.x, to.y, 17 + out((t - at) / 0.8) * 30, color, 2.6, (1 - clamp((t - at) / 0.8)) * a);
      if (talk.kept !== false && talk.ok) { const goal = region ? { x: region[0], y: region[1] } : who.jinn; run(to, goal, 0.18, MINT, at + 0.2, 0.9); if (t > at + 1.1) g.ring(goal.x, goal.y, 8 + out((t - at - 1.1) / 0.9) * 40, MINT, 2.2, (1 - clamp((t - at - 1.1) / 0.9)) * a); }
    }
  }

  function drawCity() { // names over the roofs, while he looks at his city
    if (!city || view !== "space") return;
    const over = pointer && folderAt(...pointer), live = scene.place();
    // The near ones first: a name that would stand on another one goes a little higher, and its thread grows with it.
    const placed = [], rows = city.tops.map((f) => ({ f, head: city.head(f.name) })).filter((r) => r.head[2]).sort((a, b) => b.head[2] - a.head[2] || a.f.name.localeCompare(b.f.name));
    for (const { f, head } of rows) {
      const on = f.name === over, note = f.all ? `${f.all.toLocaleString("en")} ${f.all === 1 ? "file" : "files"}` : "empty", size = 15 * Math.min(1.25, Math.max(0.9, head[2])), half = (f.name.length * size * 0.56 + note.length * 6.6 + 34) / 2;
      let want = 14;
      for (let i = 0; i < 6; i++) { const hit = placed.find((p) => Math.abs(p[0] - head[0]) < p[2] + half + 4 && Math.abs(p[1] - (head[1] - want - 21)) < 29); if (!hit) break; want = head[1] - 21 - hit[1] + 30; }
      f.rise = f.rise === undefined ? want : f.rise + (want - f.rise) * 0.12;
      const up = f.rise + (on ? 8 : 0);
      placed.push([head[0], head[1] - want - 21, half]);
      const a = shown * clamp(head[2] * 1.4 - 0.35);
      g.fade([head[0], head[1]], [head[0], head[1] - up], on ? SNOW : ICE, 1.4, 0.75 * a, 0.35 * a);
      if (on) arch([live.x, live.y], head, SNOW, 2, 0.8 * shown), g.node(head[0], head[1], 5, SNOW, shown);
      if (on !== f.on) (f.on = on), city.mark(f.name, on ? SNOW : "", 0.75);
      g.say(`c${f.name}`, f.name, head[0], head[1] - up - 21, { size, bold: 600, alpha: a, kind: on ? "glass on" : "glass", note });
      if (on) for (const [name] of city.where) if (name.startsWith(`${f.name}/`)) { const p = city.head(name); g.dot(p[0], p[1], 2.4, SNOW, shown); }
    }
  }
  function folderAt(x, y) {
    let best = null, near = 34;
    for (const f of city?.tops || []) {
      const foot = city.foot(f.name), head = city.head(f.name), t = clamp((y - head[1] + 48) / (foot[1] - head[1] + 60)), d = Math.hypot(head[0] + (foot[0] - head[0]) * t - x, head[1] - 48 + (foot[1] - head[1] + 60) * t - y);
      if (d < near) (near = d), (best = f.name);
    }
    return best;
  }

  // Jinn while it works from below: nothing of it stands over the surface. Its light, its rings and its
  // wake are drawn in the floor (city.js): warm while it listens, stronger while somebody talks, amber
  // while it waits for him. The map moves while Jinn works, and stands still while he works himself.
  let level = 0, touched = -9;
  for (const kind of ["pointermove", "pointerdown", "wheel", "keydown"]) addEventListener(kind, () => (touched = clock), { passive: true, capture: true });
  function drawCore(dt) {
    if (!city) return;
    const m = scene.melted(), is = document.body.dataset.orb || "idle", loud = Math.max(scene.levels.mic, scene.levels.voice), color = asking ? SUN : { listen: SNOW, hard: LILAC, error: RED }[is] || ICE;
    const works = steps.some((s) => s.over < 0) || search || flow?.busy || ["normal", "hard", "tool", "easy", "speak"].includes(is);
    level += (loud - level) * Math.min(1, dt * (loud > level ? 22 : 7)), Number.isFinite(level) || (level = 0);
    city.alive(works ? 1 : clock - touched < 1.6 ? 0 : 0.25);
    city.jinn(clamp((m - 0.6) / 0.4) * (view === "mind" || view === "bench" ? 0 : posed ? 1 : 0.45), level, color);
    if (asking && m > 0.6) { const p = city.pool(), beat = (clock * 0.8) % 1, points = []; for (let n = 0; n <= 40; n++) points.push([p[0] + Math.cos((n / 40) * TAU) * (20 + beat * 120) * p[2], p[1] + Math.sin((n / 40) * TAU) * (8 + beat * 48) * p[2]]); g.line(points, SUN, 2.4, 1 - beat); }
  }

  // ── Every picture ─────────────────────────────────────────────────────
  scene.layers.push((dt) => {
    clock += dt;
    scene.busy = Boolean(steps.length || search || onCards || flow?.busy || (view && (clock - touched < 5 || (view === "mind" && (talk || born.length)))));
    for (const one of actors) one.used = false;
    if (view) shown += (1 - shown) * (1 - Math.exp(-dt * 5));
    if (view === "mind") drawMind(scene.home(), 1, dt), drawBeams();
    drawCore(dt);
    drawCity();
    drawSearch();
    drawSteps();
    for (const one of actors) if (!one.used && !one.canvas.hidden) one.canvas.hidden = true;
  });
  // In the small bar the room rests, and there is room for the act alone.
  let bar = 0, last = 0;
  function inBar(now) {
    bar = 0;
    if (!small()) return;
    clock += Math.min(0.05, (now - last) / 1000 || 0.016);
    last = now;
    const box = document.getElementById("act"), on = steps.findLast((s) => s.over < 0) || steps.at(-1), show = Boolean(on) && !(folding >= 0 && clock > folding);
    if (box.hidden === show) box.hidden = !show;
    if (!show) return folding >= 0 && ((steps = []), (folding = -1), (done = 0));
    const pen = box.getContext("2d");
    pen.clearRect(0, 0, box.width, box.height);
    acts.draw(asking ? "permission" : on.name, pen, box.width / 2, box.height / 2, box.height * 0.94, { t: clock - on.born, end: on.over >= 0 && !asking ? clamp((clock - on.over) / END) : 0, ok: on.ok, how: on.how, count: on.count, words: on.words, level: on.level });
    bar = requestAnimationFrame(inBar);
  }
  setInterval(() => small() && steps.length && (bar ||= requestAnimationFrame(inBar)), 80);
  addEventListener("pointermove", (event) => (pointer = [event.clientX, event.clientY]), { passive: true });

  /** Where he was last: the way from the middle to the folder lights up, and the thing stands over it. */
  function here({ at = "", kind = "folder", file = "" }) {
    city?.clear();
    if (at) city?.mark(at, SNOW, 0.9);
    flow?.here({ kind, file: [at.split("/").join(" / "), file].filter(Boolean).join(" / ") || "Home", at });
    city?.wave(SNOW, 0.8);
  }
  window.jinn.stage = {
    here,
    /** Jinn to the side, or back in front of him. */
    aside(on = !aside) { (aside = on), posed || pose(""); return aside; },
    get asideNow() { return aside; },
    step, scan, searching, lesson, colorOf,
    view: setView,
    get now() { return view; },
    get busy() { return Boolean(steps.length || search || flow?.busy); },
    enter: (name) => city?.enter(name) && city.go(name),
    /** The way to a folder, before it opens. */
    trip(from, to) {
      if (!city) return;
      onCards = false;
      pose("table");
      city.enter(), city.clear(), city.mark(to, SNOW, 0.8), city.trip(from, to), city.go(to);
      setTimeout(() => city.clear(), 1900);
    },
    cards(on) {
      onCards = on;
      if (!on && city?.entered) city.enter(), city.go(); // out again: the layers close behind him
      if (view !== "mind" && view !== "bench" && view !== "plans") pose(on ? "cards" : view === "space" || search ? "table" : steps.length && folding < 0 ? "work" : "");
    },
    land: (data) => city?.build(data.folders),
    mind(data) {
      const before = mind.nodes.length;
      mind = data;
      settleMind();
      if (view === "mind" && before) for (let i = before; i < data.nodes.length && i < before + 12; i++) born.push([i, clock + (i - before) * 0.12 + 1.6]); // after its beam has come
    },
    /** Turning and coming closer, by mouse or hand. */
    turn(dx, dy, held = true) {
      if (view === "space" || !view) return void city?.turn(dx, dy, held);
      eye.held = held;
      if (!held) return;
      eye.to.turn -= dx * 0.0052;
      eye.his = clock;
      eye.to.tilt = Math.max(-0.7, Math.min(1.45, eye.to.tilt + dy * 0.004));
      eye.spin = eye.spin * 0.8 - dx * 0.02;
    },
    closer(by) {
      if (view === "space") return void city?.closer(by);
      eye.to.big = Math.max(0.6, Math.min(4.5, eye.to.big * by));
      if (eye.to.big < 1.15) eye.near = "";
    },
    /** The camera flies to a field, or back to the whole. */
    fly(x, y) {
      const hit = Object.entries(centres).map(([name, at]) => { const p = sight(at); return [p[3] < -0.1 ? 9 : Math.hypot(p[0] - x, p[1] - y) / (at[3] * frame.wide * p[2] * eye.big + 16), name]; }).sort((p, q) => p[0] - q[0])[0];
      eye.near = hit && hit[0] < 1 && hit[1] !== eye.near ? hit[1] : "";
      eye.to.big = eye.near ? 2.1 : 1;
      if (eye.near) { // it turns to the front on the shorter way
        const [cx, , cz] = centres[eye.near], to = Math.PI / 2 - Math.atan2(cz, cx);
        eye.to.turn += ((((to - eye.to.turn + Math.PI) % TAU) + TAU) % TAU) - Math.PI;
        eye.spin = 0;
        eye.his = clock;
      }
      return eye.near;
    },
    /** Nothing is told at this moment. */
    get still() { return !talk && !waiting.length; },
    /** The mind as it was when it had so many of the notes that are drawn. */
    until(count) {
      then.at = count >= places.length ? Infinity : count;
      then.counts = null;
      if (then.at < Infinity) {
        then.counts = Object.fromEntries(Object.keys(mind.fields).map((name) => [name, mind.fields[name]]));
        for (let i = Math.max(0, Math.floor(count)); i < places.length; i++) then.counts[places[i][3]]--;
      }
    },
    /** Which of the models sits there. */
    modelAt(x, y) {
      return view === "mind" && sight ? brains().find((one) => Math.hypot(one.x - x, one.y - y) < 34)?.id : undefined;
    },
    whole() {
      eye.near = "";
      eye.to.big = 1;
    },
    get mindEye() {
      return { ...eye.to, near: eye.near };
    },
    folderAt,
    spotOf(name) {
      const p = name && city?.find(name) ? city.head(name) : null, orb = scene.place();
      return p && p[2] ? p : [orb.x, orb.y];
    },
    noteAt: noteNear,
  };
})();
