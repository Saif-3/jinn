/* The inside of the computer as a map of light. Every folder stands there as what it is: Downloads
   is rings with something falling through, Music a record with the sound standing round it, Pictures
   a ring of frames, Documents a tower of sheets. They are all of one quiet light. Colour is rank, and only there when
   it says something: green is found or done, amber waits for him, red needs him. In the middle is
   Jinn's core. Outside the edge is the internet; the only way in or out is the gate, and what goes
   through it is drawn in flow.js. The floor is water at night: things are mirrored in it, a search and his
   voice go over it as a wave, and Jinn swims under it. */
(() => {
  "use strict";
  const { gl, paint: g } = window.jinn;
  if (!gl || !g) return void (window.jinn.city = null);
  const TAU = Math.PI * 2, { sin, cos, max, min, floor, sqrt, abs, PI, hypot } = Math;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const CYAN = "#7cd8ff", WHITE = "#fbf1dc", GREEN = "#4fe6a0", AMBER = "#ffbf5e", RED = "#ff5b4d", SKY = "#2f8dff";
  const MOST = 18; // folders; 0 is the ground and what drives and flies
  const rnd = (n) => ((n = sin(n * 127.1 + 11.7) * 43758.5453), n - floor(n));
  const clamp = (x) => max(0, min(1, x)), mix = (a, b, x) => a + (b - a) * x, soft = (x) => ((x = clamp(x)), x * x * (3 - 2 * x));

  // ── Building ──────────────────────────────────────────────────────────
  let lines, lamps, walls;
  const part = (id, s) => {
    const to = ([x, y, z]) => (id ? [x * s, y * s, z * s] : [x, y, z]);
    return {
      line(a, b, light = 0.5) { lines.push(...to(a), id, light, ...to(b), id, light); },
      lamp(x, y, z, size = 1, light = 0.8) { lamps.push(...to([x, y, z]), id, size, light); },
      /** A solid block of glass, standing on y, turned about its own middle, leaning back by lean. sign: what is drawn on its face to him (or on
          its top). move 1: it follows the music, 2: the lighthouse, 3: it turns while music plays, 4: it sinks while something comes in. */
      box(x, y, z, w, h, d, { turn = 0, hue = HUES.folder, move = 0, at = null, sign = "", top = "", lean = 0 } = {}) {
        const c = cos(turn), k = sin(turn), cl = cos(lean), sl = sin(lean), color = g.rgb(hue), mid = to([x, y + h / 2, z]), chance = at ?? rnd(x * 91 + y * 53 + z * 17);
        const set = ([X, Y, Z]) => { const Y1 = Y * cl + Z * sl, Z1 = Z * cl - Y * sl; return [x + X * c + Z1 * k, y + Y1, z - X * k + Z1 * c]; };
        const face = (o, u, v, U, V, n, shows = "") => {
          const cell = shows ? cellOf(shows) : -1, m = set(n), z0 = set([0, 0, 0]);
          const p = (i, j) => walls.push(...to(set([0, 1, 2].map((q) => o[q] + u[q] * i + v[q] * j))), id, m[0] - z0[0], m[1] - z0[1], m[2] - z0[2], i * U * s, j * V * s, U * s, V * s, ...mid, move, chance, ...color, i, j, cell);
          for (const [i, j] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) p(i, j);
        };
        const a = w / 2, b = d / 2;
        face([-a, h, b], [w, 0, 0], [0, 0, -d], w, d, [0, 1, 0], top), face([-a, 0, -b], [w, 0, 0], [0, h, 0], w, h, [0, 0, -1]), face([-a, 0, b], [w, 0, 0], [0, h, 0], w, h, [0, 0, 1], sign), face([-a, 0, -b], [0, 0, d], [0, h, 0], d, h, [-1, 0, 0]), face([a, 0, -b], [0, 0, d], [0, h, 0], d, h, [1, 0, 0]);
      },
      /** A round body: r0 below, r1 above. */
      round(x, y, z, r0, r1, h, { hue = HUES.folder, move = 0, at = null, top = "", n = 28 } = {}) {
        const color = g.rgb(hue), mid = to([x, y + h / 2, z]), chance = at ?? rnd(x * 91 + y * 53), cell = top ? cellOf(top) : -1;
        const p = (q, nrm, e, st) => walls.push(...to(q), id, ...nrm, ...e, ...mid, move, chance, ...color, ...st);
        for (let i = 0; i < n; i++) {
          const [A, B] = [(i / n) * TAU, ((i + 1) / n) * TAU], P = (a, r, up) => [x + cos(a) * r, y + up, z + sin(a) * r], N = (a) => [cos(a), 0, sin(a)], E = (v) => [9, v * h * s, 18, h * s], T = (a, r) => [0.5 + cos(a) * r, 0.5 - sin(a) * r, cell];
          for (const [a, r, v] of [[A, r0, 0], [B, r0, 0], [B, r1, 1], [A, r0, 0], [B, r1, 1], [A, r1, 1]]) p(P(a, r, v * h), N(a), E(v), [0, 0, -1]);
          p([x, y + h, z], [0, 1, 0], [r1 * s, 9, 99, 18], [0.5, 0.5, cell]), p(P(A, r1, h), [0, 1, 0], [0, 9, 99, 18], T(A, 0.5)), p(P(B, r1, h), [0, 1, 0], [0, 9, 99, 18], T(B, 0.5));
        }
      },
    };
  };
  // ── What lies on a raft ───────────────────────────────────────────────
  // Every folder is a round raft of thin glass, and on it stands what it is: pictures in their frames, a record with the sound
  // standing round it, a screen for films, a pile of sheets, a tray where things land. That much says what the folder is for. Everything
  // else on it are his files: each a small card with the sign of its kind (forms.js), from about two dozen on one card for several.
  // An empty folder has only the first. The record turns and the sound moves while music really plays, and the tray sinks
  // while something really comes in; at other times they are still.
  const HUES = { folder: "#a9c4e8", song: "#cdb4ff", sheet: "#dbe7ff" };
  const SIDE = 6, CELL = 170, cells = new Map(), atlas = document.createElement("canvas");
  atlas.width = atlas.height = SIDE * CELL;
  /** The signs that are drawn on the glass, each in its own field of one picture. */
  const OWN = {
    lines(pen, c) { pen.fillStyle = "#dbe7ff"; for (let i = 0; i < 8; i++) (pen.globalAlpha = i ? 0.5 : 0.95), pen.fillRect(c * 0.16, c * (0.14 + i * 0.095), c * [0.42, 0.68, 0.6, 0.68, 0.52, 0.68, 0.64, 0.3][i], c * (i ? 0.028 : 0.05)); },
    hills(pen, c) { scape(pen, c, "#2a5f9e", "#0f2c55", "#ffe7b0", 0.72, 0.28, [[0, 0.72, 0.3, 0.36, 0.62, 0.8], [0.35, 0.86, 0.7, 0.44, 1, 0.74]], "#123a5e"); },
    sunset(pen, c) { scape(pen, c, "#7a4a8e", "#e08a5e", "#ffe0a0", 0.5, 0.6, [[0, 0.8, 0.5, 0.66, 1, 0.82]], "#2b2350"); },
    shore(pen, c) { scape(pen, c, "#5aa7d8", "#bfe6f2", "#fff6d8", 0.24, 0.24, [[0, 0.62, 0.5, 0.6, 1, 0.62], [0, 0.86, 0.4, 0.74, 1, 0.92]], "#2f7ea8"); },
    face(pen, c) { scape(pen, c, "#31507c", "#1a2f52", "#31507c", 2, 2, [], "#000"); pen.fillStyle = "#cfe0f7", pen.beginPath(), pen.arc(c * 0.5, c * 0.42, c * 0.15, 0, TAU), pen.fill(), pen.beginPath(), pen.ellipse(c * 0.5, c * 0.92, c * 0.29, c * 0.27, 0, PI, TAU), pen.fill(); },
    play(pen, c) { scape(pen, c, "#241f4d", "#0c1330", "#241f4d", 2, 2, [], "#000"); pen.fillStyle = "#ffffff", pen.beginPath(), pen.arc(c * 0.5, c * 0.5, c * 0.2, 0, TAU), (pen.globalAlpha = 0.18), pen.fill(), (pen.globalAlpha = 1), pen.beginPath(), pen.moveTo(c * 0.44, c * 0.38), pen.lineTo(c * 0.63, c * 0.5), pen.lineTo(c * 0.44, c * 0.62), pen.fill(); for (const y of [0.06, 0.88]) for (let i = 0; i < 7; i++) (pen.globalAlpha = 0.6), pen.fillRect(c * (0.05 + i * 0.135), c * y, c * 0.08, c * 0.055); },
    record(pen, c) { const h = c / 2; pen.fillStyle = "#0b1226", pen.fillRect(0, 0, c, c); for (let r = 0.2; r < 0.49; r += 0.022) (pen.strokeStyle = "#cdb4ff"), (pen.globalAlpha = 0.2 + 0.2 * rnd(r * 99)), (pen.lineWidth = 1.4), pen.beginPath(), pen.arc(h, h, c * r, 0, TAU), pen.stroke(); for (const a of [0.5, 3.6]) (pen.globalAlpha = 0.22), (pen.fillStyle = "#ffffff"), pen.beginPath(), pen.moveTo(h, h), pen.arc(h, h, c * 0.49, a, a + 0.5), pen.fill(); (pen.globalAlpha = 1), (pen.fillStyle = "#cdb4ff"), pen.beginPath(), pen.arc(h, h, c * 0.155, 0, TAU), pen.fill(), (pen.fillStyle = "#1b1436"), pen.beginPath(), pen.arc(h, h, c * 0.025, 0, TAU), pen.fill(), pen.beginPath(), pen.arc(h + c * 0.085, h, c * 0.016, 0, TAU), pen.fill(); },
    note(pen, c) { pen.strokeStyle = pen.fillStyle = "#e6d8ff", (pen.lineWidth = c * 0.05), pen.beginPath(), pen.moveTo(c * 0.36, c * 0.72), pen.lineTo(c * 0.36, c * 0.26), pen.lineTo(c * 0.72, c * 0.18), pen.lineTo(c * 0.72, c * 0.64), pen.stroke(); for (const [x, y] of [[0.27, 0.73], [0.63, 0.65]]) pen.beginPath(), pen.ellipse(c * x, c * y, c * 0.1, c * 0.075, -0.3, 0, TAU), pen.fill(); },
    land(pen, c) { pen.strokeStyle = "#bfeaff", (pen.lineWidth = c * 0.07), (pen.lineCap = pen.lineJoin = "round"), pen.beginPath(), pen.moveTo(c * 0.5, c * 0.16), pen.lineTo(c * 0.5, c * 0.62), pen.moveTo(c * 0.3, c * 0.44), pen.lineTo(c * 0.5, c * 0.64), pen.lineTo(c * 0.7, c * 0.44), pen.moveTo(c * 0.2, c * 0.82), pen.lineTo(c * 0.8, c * 0.82), pen.stroke(); },
    desk(pen, c) { scape(pen, c, "#123a66", "#0a1d3c", "#123a66", 2, 2, [], "#000"); for (const [x, y, w, h] of [[0.1, 0.16, 0.5, 0.46], [0.42, 0.36, 0.46, 0.42]]) (pen.fillStyle = "#0d2748"), pen.fillRect(c * x, c * y, c * w, c * h), (pen.strokeStyle = "#7cd8ff"), (pen.lineWidth = 2.4), pen.strokeRect(c * x, c * y, c * w, c * h), (pen.fillStyle = "#7cd8ff"), pen.fillRect(c * x, c * y, c * w, c * 0.06); },
  };
  function scape(pen, c, sky, low, sun, sx, sy, hills, ground) { const s = pen.createLinearGradient(0, 0, 0, c); s.addColorStop(0, sky), s.addColorStop(1, low), (pen.fillStyle = s), pen.fillRect(0, 0, c, c), (pen.fillStyle = sun), pen.beginPath(), pen.arc(c * sx, c * sy, c * 0.1, 0, TAU), pen.fill(); hills.forEach((q, i) => { (pen.fillStyle = ground), (pen.globalAlpha = 0.8 + i * 0.2), pen.beginPath(), pen.moveTo(0, c), pen.lineTo(c * q[0], c * q[1]), pen.lineTo(c * q[2], c * q[3]), pen.lineTo(c * q[4], c * q[5]), pen.lineTo(c, c), pen.fill(); }), (pen.globalAlpha = 1); }
  let fresh_ = false;
  function cellOf(name) {
    if (cells.has(name)) return cells.get(name);
    const i = cells.size % (SIDE * SIDE), pen = atlas.getContext("2d");
    pen.save(), pen.translate((i % SIDE) * CELL, floor(i / SIDE) * CELL), pen.beginPath(), pen.rect(2, 2, CELL - 4, CELL - 4), pen.clip();
    if (OWN[name]) OWN[name](pen, CELL); else window.jinn.forms?.draw(name, pen, CELL / 2, CELL / 2, CELL * 0.92, 0.4);
    pen.restore(), cells.set(name, i), (fresh_ = true);
    return i;
  }
  const paintOf = (ending) => window.jinn.forms?.color(ending) || HUES.folder;
  /** {pdf: 3, …} → as many cards as there are to be: [{kind, hue}], those of one kind together, the most frequent first. */
  function cards(kinds, files, most) {
    const sums = new Map(), of = window.jinn.forms?.of || (() => "file");
    for (const [ending, n] of Object.entries(kinds || {})) sums.set(of(ending), (sums.get(of(ending)) || 0) + n);
    if (!sums.size && files) sums.set("file", files);
    const all = [...sums.values()].reduce((a, b) => a + b, 0), k = min(1, most / max(1, all)), out = [];
    for (const [kind, n] of [...sums].sort((a, b) => b[1] - a[1])) for (let i = 0; i < max(1, Math.round(n * k)) && out.length < most; i++) out.push({ kind, hue: paintOf(kind) });
    return out;
  }
  /** Cards that stand one behind the other as in a box of cards, each kind in its own row, the sign of the first one free to see. */
  function rowsOf(m, all, x0, z0, wide, deep, { w = 0.1, h = 0.12, y = 0 } = {}) {
    const rows = [];
    all.forEach((c) => { const row = rows.find((r) => r.kind === c.kind && r.n < 9); row ? row.n++ : rows.push({ ...c, n: 1 }); });
    const cols = max(1, min(3, rows.length)), lines = Math.ceil(rows.length / cols);
    rows.slice(0, 9).forEach((r, i) => { const x = x0 + ((i % cols) - (min(cols, rows.length - floor(i / cols) * cols) - 1) / 2) * (wide / cols), z = z0 + deep / 2 - (floor(i / cols) + 0.5) * (deep / lines); for (let k = r.n - 1; k >= 0; k--) m.box(x + k * 0.003, y, z - k * 0.02, w, h + (k % 3) * 0.006, 0.007, { hue: r.hue, sign: k ? "" : r.kind, lean: 0.14 }); });
  }
  const KINDS = {
    inlet(m, f) { // where things land: a tray, and the arrow over it
      for (const [x, z, w, d] of [[0, 0.19, 0.44, 0.012], [0, -0.17, 0.44, 0.012], [-0.214, 0.01, 0.012, 0.35], [0.214, 0.01, 0.012, 0.35]]) m.box(x, 0, z, w, 0.05, d, { hue: "#5fd0ff" });
      m.box(0, 0.19, -0.18, 0.13, 0.13, 0.014, { hue: "#5fd0ff", sign: "land", move: 4 });
      rowsOf(m, cards(f.kinds, f.all, 24), 0, 0.02, 0.40, 0.31, { w: 0.108, h: 0.128, y: 0.006 });
    },
    folder(m, f) { m.box(0, 0, -0.17, 0.32, 0.21, 0.016, { hue: HUES.folder, sign: "folder", lean: 0.1 }), rowsOf(m, cards(f.kinds, f.all, 22), 0, 0.03, 0.40, 0.28); },
    screen(m, f) { // his desktop: a screen on its foot, and what lies on it
      m.box(0, 0.07, -0.13, 0.42, 0.25, 0.018, { hue: "#7fe0e6", sign: "desk" }), m.box(0, 0, -0.14, 0.035, 0.07, 0.02, { hue: "#7fe0e6" }), m.box(0, 0, -0.13, 0.16, 0.01, 0.09, { hue: "#7fe0e6" });
      rowsOf(m, cards(f.kinds, f.all, 18), 0, 0.09, 0.44, 0.2, { w: 0.092, h: 0.105 });
    },
    papers(m, f) { // a pile of sheets, and the foremost of each kind standing by it
      const all = cards(f.kinds, f.all, 30), kinds = [...new Set(all.map((c) => c.kind))].slice(0, 4);
      m.box(-0.12, 0, -0.03, 0.17, 0.004, 0.225, { hue: HUES.sheet, top: "lines", turn: 0.1 });
      for (let i = 0; i < min(22, all.length); i++) m.box(-0.12 + (rnd(i) - 0.5) * 0.012, 0.005 + i * 0.0085, -0.03 + (rnd(i + 5) - 0.5) * 0.012, 0.17, 0.0055, 0.225, { hue: all[i].hue, top: "lines", turn: 0.1 + (rnd(i + 9) - 0.5) * 0.26 });
      m.box(0.09, 0, -0.13, 0.19, 0.25, 0.008, { hue: HUES.sheet, sign: "lines", lean: 0.12, turn: -0.2 });
      kinds.forEach((kind, i) => m.box(0.045 + (i % 2) * 0.125, 0, 0.02 + floor(i / 2) * 0.12, 0.108, 0.135, 0.008, { hue: paintOf(kind), sign: kind, lean: 0.14, turn: -0.12 }));
    },
    notes(m, f) { // a record, and the sound that stands round it
      m.round(0, 0, 0.02, 0.17, 0.17, 0.016, { hue: HUES.song, top: "record", move: 3, n: 40 });
      const n = min(30, f.all ? max(8, f.all) : 0);
      for (let k = 0; k < n; k++) { const a = PI * 1.02 + (k / max(1, n - 1)) * PI * 0.96, r = 0.245; m.box(cos(a) * r, 0, 0.03 + sin(a) * r, 0.022, 0.05 + 0.14 * abs(sin(k * 0.61) * cos(k * 0.23 + 0.6)) + 0.03 * rnd(k), 0.022, { hue: HUES.song, turn: -a, move: 1 }); }
      m.box(0.16, 0, 0.17, 0.085, 0.1, 0.008, { hue: HUES.song, sign: "note", lean: 0.14, turn: -0.2 });
    },
    pictures(m, f) { // pictures in their frames, the large ones behind, every one with its face to him
      const places_ = [[0.0, -0.17, 0.03, 0.27], [-0.175, -0.04, 0, 0.185], [0.175, -0.045, 0, 0.185], [0.01, 0.05, 0, 0.165], [-0.16, 0.14, 0, 0.125], [0.165, 0.13, 0, 0.13], [0.0, 0.19, 0, 0.1]], n = f.all ? min(7, max(2, Math.round(f.all / (f.all > 14 ? f.all / 7 : 2)))) : 1;
      for (let i = 0; i < n; i++) { const [x, z, y, w] = places_[i]; y && [-0.3, 0.3].forEach((u) => m.box(x + u * w, 0, z - 0.03, 0.01, 0.05, 0.01, { hue: "#ffb8d6" })), m.box(x, y, z, w, w * 0.74, 0.013, { hue: "#ffd0e4", sign: f.all ? ["hills", "sunset", "shore", "face"][i % 4] : "", turn: -x * 1.1, lean: 0.1 }); }
    },
    film(m, f) { // a screen that shows a film, and the pieces of film before it
      m.box(0, 0.06, -0.14, 0.42, 0.245, 0.016, { hue: "#a99bff", sign: "play" }); for (const x of [-0.17, 0.17]) m.box(x, 0, -0.14, 0.016, 0.06, 0.016, { hue: "#a99bff" });
      const all = cards(f.kinds, f.all, 10); all.forEach((c, k) => m.box(((k % 5) - (min(5, all.length - floor(k / 5) * 5) - 1) / 2) * 0.098, 0, 0.07 + floor(k / 5) * 0.1, 0.09, 0.062, 0.01, { hue: c.hue, sign: c.kind === "video" ? "play" : c.kind, lean: 0.2 }));
    },
    book(m, f) { cards(f.kinds, f.all, 16).forEach((c, k, all) => m.box(((k % 8) - min(7, all.length - 1) / 2) * 0.052, 0, k < 8 ? 0.06 : -0.12, 0.042, 0.17 + rnd(k) * 0.07, 0.14, { hue: ["#e3b98f", "#b9a2ff", "#8fc7ff", "#a8d8d0"][k % 4], sign: "lines" })); },
    code(m, f) { // a house for every project, as high as there is much in it, with its code on the wall
      const own = [...f.folders].sort((a, b) => b.files - a.files).slice(0, 7), at_ = [[0, -0.15], [-0.16, -0.08], [0.16, -0.09], [-0.09, 0.06], [0.09, 0.07], [-0.2, 0.12], [0.2, 0.11]];
      if (!own.length) return void KINDS.folder(m, f);
      own.forEach((d, i) => { const [x, z] = at_[i], floors = min(7, 1 + Math.round(Math.log2(1 + d.files) * 0.8)), w = 0.105 - (i > 2) * 0.012; for (let k = 0; k < floors; k++) m.box(x, k * 0.05, z, w, 0.045, w, { hue: k % 2 ? "#9fd8ff" : "#74c4ee" }); m.box(x, 0.006, z + w / 2 + 0.006, w * 0.82, min(0.09, floors * 0.05), 0.004, { hue: "#8df0c4", sign: "code" }); });
    },
    apps(m, f) { cards(f.kinds, f.all, 9).forEach((c, k) => m.box(((k % 3) - 1) * 0.13, 0, (floor(k / 3) - 1) * 0.13, 0.108, 0.05 + 0.02 * (2 - floor(k / 3)), 0.108, { hue: "#8ec5ff", top: "app" })); },
  };
  KINDS.build = KINDS.code;
  const kindOf = (name) => [[/download|ডাউনলোড/i, "inlet"], [/book|বই/i, "book"], [/document|paper|note|ডকুমেন্ট/i, "papers"], [/music|audio|song|sound|গান/i, "notes"], [/picture|photo|image|screenshot|ছবি/i, "pictures"], [/video|movie|film|ভিডিও/i, "film"], [/desktop|ডেস্কটপ/i, "screen"], [/project|প্রজেক্ট/i, "build"], [/application|^apps?$/i, "apps"], [/develop|code|src|git|work/i, "code"]].find(([rule]) => rule.test(name))?.[1] || "folder";

  // ── Where everything stands ───────────────────────────────────────────
  const where = new Map(); // "Documents/Jinn" → { x, z, h, id }
  let tops = [], grow = new Float32Array(MOST).fill(0), tint = new Float32Array(MOST * 4), tintTo = new Float32Array(MOST * 4), mesh = null, dirty = true;
  const RAFT = 0.030, WIDE = 0.3; // a raft: how high its top is above the water, and half as wide as it is (times p.s)
  const places = new Float32Array(MOST * 4), opens = new Float32Array(MOST * 2);
  const large = (files) => 0.94 + 0.032 * Math.log2(1 + files); // half as wide as it stands there
  /** folders: [{ name, files, folders: [{ name, files }] }] */
  function build(folders) {
    where.clear();
    tops = folders.slice(0, MOST - 2).sort((a, b) => a.name.localeCompare(b.name));
    // Scattered like islands, not in a ring. Each has its own spot from its name, so it is found again
    // there tomorrow; then they push each other away until there is water between all of them.
    const seed = (name, k) => { let h = 2166136261 ^ k; for (const c of name) h = Math.imul(h ^ c.codePointAt(0), 16777619); return ((h >>> 0) % 9973) / 9973; };
    const spots = tops.map((f, i) => { const a = ((i + 0.5 + (seed(f.name, 1) - 0.5) * 0.7) / tops.length) * TAU, far = 1.12 + 0.86 * ((i * 0.618 + seed(f.name, 2) * 0.35) % 1); return [cos(a) * far, sin(a) * far]; });
    for (let round = 0; round < 160; round++) spots.forEach((p, i) => {
      for (let j = 0; j < spots.length; j++) if (j !== i) { const q = spots[j], dx = p[0] - q[0], dz = p[1] - q[1], d = hypot(dx, dz) || 0.01, need = 1.14; if (d < need) (p[0] += (dx / d) * (need - d) * 0.3), (p[1] += (dz / d) * (need - d) * 0.3); }
      const far = hypot(...p) || 0.01, k = far < 1.08 ? 1.08 / far : far > 2.06 ? 2.06 / far : 1; // room in the middle for Jinn, and nothing over the edge
      (p[0] *= k), (p[1] *= k);
    });
    tops.forEach((f, i) => {
      const [px, pz] = spots[i], far = hypot(px, pz), turn = Math.atan2(pz, px), all = f.files + f.folders.reduce((s, d) => s + d.files, 0);
      f.all = all;
      where.set(f.name, { x: px, z: pz, s: large(all), h: RAFT + 0.08, id: i + 1, turn });
      f.folders.slice(0, 20).forEach((d, n) => {
        const around = (n / min(20, f.folders.length)) * TAU + 0.4, r = 0.262;
        where.set(`${f.name}/${d.name}`, { x: cos(turn) * far + cos(around) * r, z: sin(turn) * far + sin(around) * r, h: RAFT + 0.03 + 0.005 * Math.log2(1 + d.files), id: i + 1, sub: true });
      });
    });
    dirty = true;
  }
  function make() {
    (lines = []), (lamps = []), (walls = []);
    const ground = part(0, 1);
    tops.forEach((f) => {
      const p = where.get(f.name), a = cos(p.turn), b = sin(p.turn), far = hypot(p.x, p.z);
      const from = walls.length;
      KINDS[kindOf(f.name)](part(p.id, p.s), f);
      let top = 0; for (let i = from; i < walls.length; i += 22) top = max(top, walls[i + 1]);
      p.h = RAFT + top + 0.055, places.set([p.x, p.z, p.s, 0], p.id * 4);
      for (const [name, one] of where) if (one.sub && name.startsWith(`${f.name}/`)) ground.line([one.x, RAFT, one.z], [one.x, one.h, one.z], 0.7), ground.lamp(one.x, one.h, one.z, 1.3, 1); // what lies inside
      for (let i = 0; i < 12; i++) { const x = mix(0.27, far - WIDE * p.s - 0.03, i / 12), y = mix(0.27, far - WIDE * p.s - 0.03, (i + 0.55) / 12); ground.line([a * x, 0, b * x], [a * y, 0, b * y], 0.35); } // the way from the core to it
    });
    for (let i = 0; i < 150; i++) i % 5 && ground.line([cos((i / 150) * TAU) * 2.66, 0, sin((i / 150) * TAU) * 2.66], [cos(((i + 1) / 150) * TAU) * 2.66, 0, sin(((i + 1) / 150) * TAU) * 2.66], 0.4); // the edge of the computer
    const load = (data, parts) => {
      const array = gl.createVertexArray();
      gl.bindVertexArray(array), gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()), gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
      const size = parts.reduce((a, b) => a + b);
      let at = 0;
      parts.forEach((n, i) => (gl.enableVertexAttribArray(i), gl.vertexAttribPointer(i, n, gl.FLOAT, false, size * 4, at * 4), (at += n)));
      gl.bindVertexArray(null);
      return { array, count: data.length / size };
    };
    // Beyond the gate: the ways of the net, straight and with one bend, as on a circuit board. There are none where nothing goes out.
    const out_ = gatePlace().a, lamp_ = part(tops.length + 1, 1), LIT = "#bfe6ff"; // the lighthouse: six rings of glass, the lens on top
    places.set([gatePlace().x, gatePlace().z, 0.42, 0], (tops.length + 1) * 4);
    for (let i = 0; i < 6; i++) lamp_.round(0, i * 0.066, 0, 0.056 - i * 0.0055, 0.052 - i * 0.0055, 0.060, { hue: LIT, move: 2, at: i / 6, n: 20 });
    lamp_.round(0, 0.398, 0, 0.038, 0.038, 0.008, { hue: LIT, move: 2, at: 0.9, n: 20 }), lamp_.round(0, 0.474, 0, 0.036, 0.008, 0.03, { hue: LIT, move: 2, at: 1, n: 20 });
    for (let i = 0; i < 16; i++) {
      const a = out_ + (i / 15 - 0.5) * 0.62 + rnd(i) * 0.03, r0 = 2.72 + rnd(i + 9) * 0.1, r1 = r0 + 0.5 + rnd(i + 3) * 1.3, r2 = r1 + 0.8 + rnd(i + 5) * 2.6, b = a + (rnd(i + 7) - 0.5) * 0.34, p = [cos(a) * r0, 0, sin(a) * r0], q = [cos(a) * r1, 0, sin(a) * r1], e = [cos(b) * (r1 + 0.35), 0, sin(b) * (r1 + 0.35)], z = [cos(b) * r2, 0, sin(b) * r2], l = 0.28 + rnd(i + 2) * 0.35;
      ground.line(p, q, l), ground.line(q, e, l), ground.line(e, z, l * 0.8), ground.lamp(...z, 1.2, 0.5), ground.lamp(...p, 0.9, 0.6);
    }
    mesh = { lines: load(lines, [3, 1, 1]), lamps: load(lamps, [3, 1, 1, 1]), walls: load(walls, [3, 1, 3, 4, 3, 2, 3, 3]) };
    lines = lamps = walls = null;
    dirty = false;
  }
  // ── The eye ───────────────────────────────────────────────────────────
  const VIEWS = { // how high it stands, how far away, where the middle of the city is on the screen, how strong it is
    room: { up: 0.2, far: 4.6, low: 0.84, show: 0.62 }, work: { up: 0.34, far: 5.0, low: 0.84, show: 0.85 }, table: { up: 0.43, far: 5.0, low: 0.535, show: 1 }, cards: { up: 0.44, far: 5.2, low: 0.86, show: 0.7 }, plans: { up: 0.31, far: 5.0, low: 0.6, show: 1 }, mind: { up: 0.5, far: 4.4, low: 0.9, show: 0 }, bench: { up: 0.5, far: 4.4, low: 0.9, show: 0 },
  };
  const eye = { fx: 0, fz: 0, up: 0.12, far: 5, low: 0.9, show: 0, turn: 0.5, turnTo: 0.5, spin: 0, near: 1, nearTo: 1, held: false, lift: 0, liftTo: 0, px: 0, pz: 0, toX: 0, toZ: 0, round: false, lock: false };
  // Jinn, while it works from below: where it is under the surface, and where it goes.
  const J = { y: 0.27, x: 0, z: 0, vx: 0, vz: 0, to: null, power: 0, level: 0, color: [0.49, 0.85, 1] };
  let live = 0.2, liveTo = 0.2, entered = 0, behind = [0, 0];
  function swim(dt) {
    let x = 0, z = 0;
    if (J.to && where.has(J.to)) { const p = where.get(J.to), long = hypot(p.x, p.z), k = max(0.3, (long - 0.3 * p.s - 0.16) / long), t = clock * 1.1; (x = p.x * k + cos(t) * 0.05), (z = p.z * k + sin(t) * 0.05); }
    else if (view === "plans" && ray) { const p = water(innerWidth * 0.5, innerHeight * 0.33); if (p) (x = p[0]), (z = p[1]); } // his rafts have the middle
    else if (live > 0.5) (x = cos(clock * 0.35) * 0.07), (z = sin(clock * 0.53) * 0.07);
    const pull = 3.4;
    J.vx += ((x - J.x) * pull * pull - 2 * pull * J.vx) * dt, J.vz += ((z - J.z) * pull * pull - 2 * pull * J.vz) * dt;
    J.x += J.vx * dt, J.z += J.vz * dt;
    // It floats over the water in the middle. To work in a folder it dives, runs there as a light under the surface, and comes up beside the raft.
    const dives = hypot(x - J.x, z - J.z) > 0.22 && J.to || hypot(J.vx, J.vz) > 0.55, up = dives && view !== "plans" ? -0.24 : 0.27 + 0.012 * sin(clock * 1.1);
    if ((J.y > 0) !== (J.y + (up - J.y) * (1 - Math.exp(-dt * (dives ? 5.5 : 3.2))) > 0)) rips.push({ x: J.x, z: J.z, t: 0, k: 1.5 }), rips.length > 8 && rips.shift(); // it goes through the surface
    J.y += (up - J.y) * (1 - Math.exp(-dt * (dives ? 5.5 : 3.2)));
  }
  let upFor = 0, view = "room", vp = null, stand = [0, 0, 0], box_ = null, clock = 0, waves = [], alerts = new Map(), movers = [], load = 20, sky = null, ground = null, wire = null, spot = null, face = null, raft = null, door = null, noise = null, plate = null; const back = [0, 0], backTo = [0, 0];
  function look(area) {
    const W = innerWidth, H = innerHeight, f = 1 / Math.tan(0.36), near = 0.05, far = 30, d = eye.far / eye.near;
    const high = min(1.42, max(0.07, eye.up + eye.lift));
    stand = [sin(eye.turn) * cos(high) * d, sin(high) * d, cos(eye.turn) * cos(high) * d];
    let [ex, ey, ez] = stand;
    const fx = -ex / d, fy = -ey / d, fz = -ez / d, sx = -fz / hypot(fx, fz), sz = fx / hypot(fx, fz), ux = -sz * fy, uy = sz * fx - sx * fz, uz = sx * fy; // side × forward
    (ex += eye.fx), (ez += eye.fz), (behind = [-stand[0] * 60, -stand[2] * 60]), (stand = [ex, ey, ez]); // it looks at the middle, or at the folder he has entered
    const V = [sx, ux, -fx, 0, 0, uy, -fy, 0, sz, uz, -fz, 0, -(sx * ex + sz * ez), -(ux * ex + uy * ey + uz * ez), fx * ex + fy * ey + fz * ez, 1];
    // The lens is shifted, so that the city stands in the free part of the window.
    const cx = ((area.left + area.right) / 2 / W) * 2 - 1, cy = 1 - ((area.bottom * eye.low) / H) * 2, P = [(f * H) / W, 0, 0, 0, 0, f, 0, 0, -cx, -cy, (far + near) / (near - far), -1, 0, 0, (2 * far * near) / (near - far), 0];
    vp = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) vp[c * 4 + r] += P[k * 4 + r] * V[c * 4 + k];
    box_ = [W, H], ray = { from: [ex, ey, ez], f: [fx, fy, fz], s: [sx, 0, sz], u: [ux, uy, uz], k: f, cx, cy };
  }
  let ray = null, rips = [], lastRip = [0, 0, -9];
  /** The place on the water under a place of the page, or null when that is the sky. */
  function water(px, py) {
    if (!ray) return null;
    const [W, H] = box_, X = (((px / W) * 2 - 1 - ray.cx) * W) / (H * ray.k), Y = (1 - (py / H) * 2 - ray.cy) / ray.k, d = [0, 1, 2].map((i) => ray.f[i] + ray.s[i] * X + ray.u[i] * Y);
    if (d[1] > -0.012) return null;
    const t = -ray.from[1] / d[1];
    return t > 24 ? null : [ray.from[0] + d[0] * t, ray.from[2] + d[2] * t, t];
  }
  /** Somebody touches the water there. */
  function touch(px, py, strong = 1) {
    if (calm || !vp || eye.show < 0.1) return;
    const p = water(px, py);
    if (p) rips.push({ x: p[0], z: p[1], t: 0, k: strong }), rips.length > 8 && rips.shift();
  }
  // Under his hand the water gives way a little; where he presses, a drop falls in. Not where a window or a key lies.
  const onWater = (e) => !(window.jinn.glass?.shown || []).some((s) => e.clientX > s.r.left && e.clientX < s.r.right && e.clientY > s.r.top && e.clientY < s.r.bottom);
  addEventListener("pointermove", (e) => { const [x, y, at] = lastRip, far = hypot(e.clientX - x, e.clientY - y); if (far > 46 && clock - at > 0.07 && onWater(e)) touch(e.clientX, e.clientY, min(0.55, 0.2 + far / 700)), (lastRip = [e.clientX, e.clientY, clock]); }, { passive: true, capture: true });
  addEventListener("pointerdown", (e) => onWater(e) && touch(e.clientX, e.clientY, 1.9), { passive: true, capture: true });
  /** A place in the city, y above the ground, in the pixels of the page. The last value grows as it comes nearer. */
  function at(x, y, z) {
    const w = vp[3] * x + vp[7] * y + vp[11] * z + vp[15], X = vp[0] * x + vp[4] * y + vp[8] * z + vp[12], Y = vp[1] * x + vp[5] * y + vp[9] * z + vp[13];
    return [(X / w * 0.5 + 0.5) * box_[0], (0.5 - Y / w * 0.5) * box_[1], w > 0.05 ? 4.6 / w : 0];
  }
  const find = (name) => where.get(name) || where.get((name || "").split("/")[0]);
  const head = (name) => { const p = find(name); return p ? at(p.x, p.h * grow[p.id], p.z) : at(0, 0.3, 0); };
  const foot = (name) => { const p = find(name); return p ? at(p.x, 0, p.z) : at(0, 0, 0); };

  // ── The card's programs ───────────────────────────────────────────────
  function programs() {
    const COMMON = `uniform mat4 uVP, uModel; uniform float uGrow[${MOST}]; uniform vec4 uPlace[${MOST}]; uniform vec2 uOpen[${MOST}], uFace; uniform float uLive; uniform vec4 uTint[${MOST}], uWave[3], uWaveC[3]; uniform float uShow, uUnit, uTime; uniform vec3 uEye;
      float ring(float d, inout vec3 c) { float s = 0.0; for (int i = 0; i < 3; i++) { float k = exp(-pow((d - uWave[i].x) * 11.0, 2.0)) * uWave[i].y; s += k; c = mix(c, uWaveC[i].rgb, min(1.0, k)); } return s; }
      // A folder comes up out of the water on its raft, then its blocks, the lowest first. Entered, they part and let him in. The raft
      // rocks on the waves with everything that stands on it.
      float there = 1.0;
      float rise(int i) { float k = clamp(uGrow[i] * 1.6, 0.0, 1.0); return k * k * (3.0 - 2.0 * k); }
      float rock(int i, vec2 q) { float n = float(i); return 0.006 * sin(uTime * 0.9 + n * 1.7) + q.x * 0.018 * sin(uTime * 0.7 + n * 2.0) + q.y * 0.016 * cos(uTime * 0.55 + n) - (1.0 - rise(i)) * 0.2; }
      vec3 set(vec3 p, int i) { return vec3(uPlace[i].x + p.x * uFace.x + p.z * uFace.y, p.y + rock(i, p.xz) + ${RAFT}, uPlace[i].y - p.x * uFace.y + p.z * uFace.x); }
      vec3 stand(vec3 p, int i) { if (i == 0) return p; there = rise(i) * uOpen[i].y; return set(p, i); }`;
    const at_ = (p) => Object.fromEntries(["uVP", "uModel", "uGrow", "uTint", "uWave", "uWaveC", "uShow", "uUnit", "uTime", "uEye", "uRes", "uSky", "uMood", "uHeight", "uColor", "uPlace", "uFace", "uOpen", "uLive", "uJ", "uJd", "uJc", "uFlip", "uN", "uBack", "uPass", "uSong", "uJy", "uGate", "uGateZ", "uNet", "uSigns", "uRip", "uAura", "uVoice"].map((n) => [n, gl.getUniformLocation(p, n)]));
    const make_ = (v, f) => { const p = g.program(v, f); return { p, at: at_(p) }; };
    wire = make_(`${COMMON} layout(location=0) in vec3 p; layout(location=1) in float id; layout(location=2) in float b; uniform vec4 uColor; uniform float uFlip; out vec4 v;
      void main() { int i = int(id + 0.5); vec3 q = stand(p, i); vec4 w = uModel * vec4(q, 1.0); float deep = w.y; if (uFlip > 0.5) { w.x += 0.006 * sin(w.y * 46.0 + uTime * 1.6) * min(1.0, w.y * 6.0); w.y = -w.y * 0.92; } float far = distance(w.xyz, uEye), d = length(w.xz);
        vec3 c = i == 0 ? vec3(0.22, 0.46, 0.70) : mix(vec3(0.34, 0.58, 0.84), vec3(0.86, 0.95, 1.0), clamp(w.y * 3.2, 0.0, 1.0)); c = mix(c, uTint[i].rgb, uTint[i].a); c = mix(c, uColor.rgb, uColor.a);
        float s = ring(d, c); float a = b * (i == 0 ? 0.6 * smoothstep(0.0, 0.3, uGrow[0] * 4.0 - d) : 0.85 + 0.6 * clamp(w.y * 3.0, 0.0, 1.0) + uTint[i].a * 0.55 + uColor.a * 0.4) + s * (0.25 + b) * 0.8;
        if (uFlip > 0.5) a *= (i == 0 ? 0.0 : 0.34) * exp(-deep * 5.5); v = vec4(c, a * there * uShow * exp(-max(0.0, far - 4.2) * 0.4)); gl_Position = uVP * w; }`,
      `in vec4 v; out vec4 o; void main() { o = vec4(v.rgb * v.a, 0.0); }`);
    // The blocks are solid glass: light falls on them from Jinn in the middle, their edges hold it, and the water shows them again.
    face = make_(`${COMMON} layout(location=0) in vec3 p; layout(location=1) in float id; layout(location=2) in vec3 n; layout(location=3) in vec4 uv; layout(location=4) in vec3 mid; layout(location=5) in vec2 how; layout(location=6) in vec3 hue; layout(location=7) in vec3 st; out vec3 s_;
      uniform float uFlip, uSong; uniform vec3 uJy, uNet; out vec4 v; out vec3 w, nn; out vec4 e; out vec4 h; // uNet: what goes out, what comes in, and whether there is a line at all
      void main() { int i = int(id + 0.5); float o = uOpen[i].x, late = clamp(uGrow[i] * 2.2 - 0.35 - mid.y * 1.6 - how.y * 0.25, 0.0, 1.0); late = late * late * (3.0 - 2.0 * late); vec3 q = p;
        if (how.x > 0.5 && how.x < 1.5) q.y *= mix(0.55, 0.35 + 0.9 * abs(sin(uTime * 3.1 + how.y * 6.3) * sin(uTime * 1.7 + how.y * 17.0)), uSong);
        if (how.x > 2.5 && how.x < 3.5) { float a = uTime * 1.7 * uSong, c = cos(a), d = sin(a); q.xz = mid.xz + mat2(c, d, -d, c) * (q.xz - mid.xz); } // the record
        if (how.x > 3.5) q.y += uNet.y * 0.04 * sin(uTime * 5.0) - uNet.y * 0.05; // the arrow over the tray
        s_ = st; q = mid + (q - mid) * (0.35 + 0.65 * late); q.y -= (1.0 - late) * 0.09; q.xz += mid.xz * o * (1.5 + how.y); q.y += o * (0.10 + 0.35 * how.y);
        vec3 s = set(q, i); float far = distance(s, uEye); w = s; if (uFlip > 0.5) { s.x += 0.010 * sin(s.y * 40.0 + uTime * 1.7); s.y = -s.y; } nn = vec3(n.x * uFace.x + n.z * uFace.y, n.y, -n.x * uFace.y + n.z * uFace.x);
        e = uv; h = vec4(mix(hue, uTint[i].rgb, uTint[i].a * 0.75), uTint[i].a); if (how.x > 1.5) { float up = pow(0.5 + 0.5 * cos((how.y - uTime * 1.25) * 6.283), 4.0), down = pow(0.5 + 0.5 * cos((how.y + uTime * 1.25) * 6.283), 4.0), on = max(uNet.x * up, uNet.y * down); h.rgb = mix(mix(vec3(0.42, 0.50, 0.60), hue, uNet.z), uNet.x * up > uNet.y * down ? vec3(1.0, 0.90, 0.72) : vec3(0.42, 0.85, 1.0), min(1.0, on * 1.4)); h.a = on * 3.2; }
        float a = late * uOpen[i].y * uShow * (1.0 - 0.5 * o); v = vec4(uJy, uFlip > 0.5 ? a * 0.62 * exp(-w.y * 3.2) : a); gl_Position = uVP * vec4(s, 1.0); }`,
      `uniform vec3 uEye; uniform float uFlip; uniform sampler2D uSigns; in vec4 v; in vec3 w, nn, s_; in vec4 e, h; out vec4 o;
      void main() { if (w.y < 0.0) discard; float far = distance(w, uEye), ed = min(min(e.x, e.z - e.x), min(e.y, e.w - e.y)), px = max(fwidth(ed), 1e-5), ln = smoothstep(px * 1.7, px * 0.5, ed), soft_ = exp(-ed / 0.018); vec3 n = normalize(nn), l = v.xyz - w; float dist = length(l), df = max(dot(n, l / dist), 0.0) / (0.55 + dist * 0.6), up = max(n.y, 0.0), graze = pow(1.0 - abs(dot(n, normalize(uEye - w))), 3.0);
        vec3 hue = mix(h.rgb, vec3(0.62, 0.80, 0.98), 0.24), c = mix(vec3(0.012, 0.036, 0.072), hue * vec3(0.13, 0.16, 0.20), 0.6) + hue * (0.10 * up + 0.30 * df) + hue * soft_ * 0.15 + vec3(0.3, 0.55, 0.8) * graze * 0.10; c += mix(hue, vec3(1.0), 0.45) * ln * (0.40 + 0.45 * df + 0.22 * up); c += hue * h.a * (0.12 + 0.25 * soft_);
        if (s_.z > -0.5) { float i = floor(s_.z + 0.5); vec2 u = (vec2(mod(i, 6.0), floor(i / 6.0)) + clamp(vec2(s_.x, 1.0 - s_.y), 0.02, 0.98)) / 6.0; vec4 t = texture(uSigns, u); c = mix(c, t.rgb / max(t.a, 0.01) * 0.92, t.a * 0.94 * (1.0 - ln)); } // what is drawn on it
        c = mix(c, vec3(0.018, 0.075, 0.135), clamp((far - 4.0) * 0.14, 0.0, 0.5)); float a = v.a * (uFlip > 0.5 ? 1.0 : 0.94); o = vec4(c * a, a); }`);
    // The raft: a thin round plate of glass, and the light it puts on the water round it.
    raft = make_(`${COMMON} layout(location=0) in vec3 p; layout(location=1) in vec3 n; uniform float uPass; out vec3 w; out vec4 v; out vec2 k; out float side; flat out int id_;
      void main() { int i = gl_InstanceID + 1; id_ = i; float a = rise(i) * uOpen[i].y, s = uPlace[i].z * ${WIDE}; vec3 q = uPass < 0.5 ? vec3(p.x * 1.75 * s, 0.0, p.z * 1.75 * s) : vec3(p.x * s, (p.y - 1.0) * ${(RAFT * 1.25)}, p.z * s); k = p.xz * (uPass < 0.5 ? 1.75 : 1.0); side = n.y > 0.5 ? 0.0 : 1.0;
        w = uPass < 0.5 ? vec3(uPlace[i].x + q.x * uFace.x + q.z * uFace.y, 0.0, uPlace[i].y - q.x * uFace.y + q.z * uFace.x) : set(q, i); if (s < 0.01) w = vec3(0.0); v = vec4(uTint[i].rgb, a * uShow); there = uTint[i].a; v.rgb = mix(vec3(0.36, 0.72, 1.0), uTint[i].rgb, uTint[i].a); gl_Position = uVP * vec4(w, 1.0); }`,
      `uniform vec3 uEye; uniform float uPass, uTime; in vec3 w; in vec4 v; in vec2 k; in float side; flat in int id_; out vec4 o;
      void main() { float r = length(k), far = distance(w, uEye);
        if (uPass < 0.5) { float d = (r - 1.0) * 0.3; if (d < 0.0) { o = vec4(0.0, 0.0, 0.0, v.a * 0.35); return; } float rings = exp(-d * 13.0) * (0.5 + 0.5 * sin(d * 105.0 - uTime * 2.2 + float(id_))); o = vec4(v.rgb * v.a * (rings * 0.10 + exp(-d * 15.0) * 0.17 + exp(-d * 120.0) * 0.22), 0.0) * smoothstep(1.75, 1.3, r); return; }
        if (w.y < -0.01) discard; float px = max(fwidth(r), 1e-4), rim = smoothstep(px * 1.7, px * 0.4, abs(r - 1.0 + px * 1.2)), in_ = exp(-(1.0 - r) * 11.0), f = pow(1.0 - clamp(normalize(uEye - w).y, 0.0, 1.0), 3.0), core = 0.5 + 0.5 * dot(normalize(vec2(-w.x, -w.z) + 1e-4), normalize(uEye.xz)); 
        if (side > 0.5) { o = vec4((vec3(0.02, 0.07, 0.13) + v.rgb * 0.11) * v.a, v.a * 0.9); return; }
        vec3 c = vec3(0.018, 0.060, 0.115) + vec3(0.16, 0.34, 0.52) * f * 0.42 + v.rgb * (in_ * 0.17 + rim * (0.34 + 0.30 * core)); float a = v.a * clamp(0.60 + 0.25 * f + rim * 0.4, 0.0, 1.0); o = vec4(c * a, a); }`);
    // The beam of the lighthouse. What goes out climbs into the sky in warm light; what comes in falls from there in blue, and spreads on the
    // water round it. With nothing on its way there is no beam at all.
    door = make_(`${COMMON} uniform vec4 uGate; out vec2 k; void main() { k = vec2(float(gl_VertexID & 1) * 2.0 - 1.0, gl_VertexID >> 1); vec3 q = vec3(uGate.x + k.x * uGate.w * uFace.x, uGate.y + k.y * uGate.z, 0.0); q.z = uGateZ - k.x * uGate.w * uFace.y; gl_Position = uVP * vec4(q, 1.0); }`.replace("uniform vec4 uGate;", "uniform vec4 uGate; uniform float uGateZ;"),
      `uniform float uTime, uShow; uniform vec3 uNet; in vec2 k; out vec4 o;
      float h1(float x) { return fract(sin(x * 127.1) * 43758.5453); }
      float drops(float x, float y, float n) { float c = floor(x * n), f = fract(x * n) - 0.5, s = h1(c + 3.0), v = fract(y * (1.4 + s) - uTime * (0.55 + 0.5 * s) + s * 7.0); return exp(-f * f * 26.0) * exp(-v * 7.0) * step(0.35, h1(c * 1.7)); } // a head and a tail behind it
      void main() { float wide = mix(0.16, 1.0, k.y), x = k.x / wide; if (abs(x) > 1.0) discard; float body = pow(1.0 - x * x, 2.0), far = exp(-k.y * 2.3), core = exp(-x * x * 26.0);
        vec3 out_ = vec3(1.0, 0.86, 0.62) * (body * 0.14 + core * 0.26 + 0.95 * body * drops(x * 0.5 + 0.5, k.y * 2.2, 9.0)), in_ = vec3(0.36, 0.80, 1.0) * (body * 0.12 + core * 0.16 + 0.95 * body * drops(x * 0.5 + 0.5, (1.0 - k.y) * 2.2, 9.0));
        vec3 c = (out_ * uNet.x + in_ * uNet.y) * mix(far, 0.75, 0.2) * smoothstep(1.0, 0.7, k.y); o = vec4(c * uShow, 0.0); }`);
    spot = make_(`${COMMON} layout(location=0) in vec3 p; layout(location=1) in float id; layout(location=2) in float k; layout(location=3) in float b; out vec4 v;
      void main() { int i = int(id + 0.5); vec3 q = stand(p, i); float far = distance(q, uEye), d = length(q.xz); vec3 c = i == 0 ? vec3(0.30, 0.72, 1.0) : vec3(0.98, 0.93, 0.80);
        c = mix(c, uTint[i].rgb, uTint[i].a * 0.7); float s = ring(d, c); float blink = 0.72 + 0.28 * sin(uTime * (0.4 + fract(q.x * 91.0)) + q.z * 70.0);
        v = vec4(c, (b * blink + s * 0.8) * (i == 0 ? smoothstep(0.0, 0.3, uGrow[0] * 4.0 - d) : there) * uShow * exp(-max(0.0, far - 4.4) * 0.4)); gl_Position = uVP * vec4(q, 1.0); gl_PointSize = clamp(12.0 * k * uUnit / far, 1.0, 9.0); }`,
      `in vec4 v; out vec4 o; void main() { float d = length(gl_PointCoord - 0.5); if (d > 0.5) discard; o = vec4(v.rgb * v.a * (1.0 - d * 1.5), 0.0); }`);
    // The night over the water: mist that hardly moves, a few stars, the light of the horizon. He may choose silk of light or
    // the lights of the north instead (uBack). All of it is read from one small picture of noise, which costs next to nothing.
    sky = make_(`void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`,
      `uniform vec2 uRes, uSky, uBack; uniform vec4 uMood, uAura; uniform float uVoice; uniform float uTime, uShow; uniform sampler2D uN; out vec4 o;
      float h1(vec2 v) { vec3 q = fract(vec3(v.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float ns(vec2 u) { return texture(uN, u).r; }
      void main() { vec2 p = gl_FragCoord.xy / uRes; float up = p.y - uSky.y, wide = uRes.x / uRes.y, u = (p.x - uSky.x) * wide, y = clamp(up / max(0.2, 1.0 - uSky.y), 0.0, 1.0), high = smoothstep(-0.01, 0.05, up), near = exp(-max(up, 0.0) * 5.5);
        vec3 c = mix(vec3(0.005, 0.013, 0.031), vec3(0.016, 0.062, 0.112), pow(1.0 - y, 3.0)); c = mix(vec3(0.004, 0.015, 0.032) + vec3(0.008, 0.036, 0.066) * exp(min(up, 0.0) * 7.0) * uShow, c, high);
        float m = ns(vec2(u * 0.17 - uTime * 0.0012, up * 0.30 + uTime * 0.0009)) * 0.62 + ns(vec2(u * 0.41 + uTime * 0.0021, up * 0.72 + 0.37)) * 0.38; c += vec3(0.024, 0.070, 0.125) * smoothstep(0.40, 0.78, m) * high * (0.45 + 0.55 * near);
        if (uBack.x > 0.01) { float k = ns(vec2(u * 0.16 + uTime * 0.0035, up * 0.21)) * 5.0 + ns(vec2(u * 0.33 + 0.4, up * 0.4 - uTime * 0.005)) * 1.8, a = up * 6.0 + k * 2.0 + u * 1.2 - uTime * 0.11, l = pow(0.5 + 0.5 * sin(a), 3.4), e = pow(0.5 + 0.5 * sin(a * 2.0 + k + 1.0), 9.0); c += uBack.x * high * (l * 0.7 + e * 0.2) * mix(vec3(0.03, 0.18, 0.30), vec3(0.11, 0.12, 0.34), ns(vec2(u, up) * 0.15 + 0.6)) * (0.3 + 0.9 * m); }
        if (uAura.a > 0.01) { // the aura over Jinn: curtains of light that stand on the horizon. Its colour is what Jinn does, its height and its trembling the voice
          float x = u * 0.30 + (ns(vec2(u * 0.10 + uTime * 0.0021, 0.15)) - 0.5) * 0.9, b = pow(ns(vec2(x * 0.9 + 0.3, uTime * 0.0045)), 1.6) * (0.55 + 0.45 * ns(vec2(x * 7.0 - uTime * 0.004, uTime * 0.016))) * 2.1, tall = 0.26 + 0.20 * ns(vec2(x * 1.7, uTime * 0.006 + 0.5)) + 0.22 * uVoice, foot = 0.05 + 0.05 * sin(x * 7.0 + uTime * 0.09), f = y - foot, wide_ = exp(-u * u * 0.62);
          float rays = 0.72 + 0.28 * ns(vec2(x * 26.0, uTime * (0.03 + 0.10 * uVoice))); c += uAura.a * b * rays * wide_ * smoothstep(-0.05, 0.09, f) * exp(-max(f, 0.0) / tall * 1.5) * mix(uAura.rgb, uAura.rgb * 0.35 + vec3(0.10, 0.12, 0.34), clamp(f * 1.6, 0.0, 0.85)) * 1.55; }
        if (uBack.y > 0.01) { float x = u * 0.17 + ns(vec2(u * 0.12 + uTime * 0.0015, 0.2)) * 0.5, b = pow(ns(vec2(x * 1.4, uTime * 0.004)), 2.2) * (0.62 + 0.38 * ns(vec2(x * 11.0, uTime * 0.02))) * 2.2, foot = 0.30 + 0.09 * sin(x * 9.0 + uTime * 0.07), f = y - foot; c += uBack.y * b * smoothstep(-0.06, 0.06, f) * exp(-max(f, 0.0) * 3.4) * mix(vec3(0.08, 0.52, 0.55), vec3(0.24, 0.20, 0.64), clamp(f * 1.9, 0.0, 1.0)); }
        vec2 g = gl_FragCoord.xy / (uRes.y / 95.0), k = fract(g) - 0.5; float s = h1(floor(g)); vec2 off = vec2(fract(s * 917.0), fract(s * 331.0)) * 0.7 - 0.35; c += step(0.982, s) * exp(-dot(k - off, k - off) * 95.0) * high * smoothstep(0.02, 0.35, up) * (0.30 + 0.16 * sin(uTime * 0.9 + s * 9e3)) * vec3(0.75, 0.9, 1.0);
        float band = exp(-abs(up) * (up > 0.0 ? 7.5 : 11.0)) * (0.35 + 0.65 * exp(-pow((p.x - uSky.x) * 1.7, 2.0))); c += band * mix(vec3(0.016, 0.100, 0.180), uMood.rgb * 0.34, uMood.a) * (0.45 + 0.55 * uShow);
        c += exp(-pow(up * 260.0, 2.0)) * vec3(0.05, 0.17, 0.24) * 0.5 * exp(-pow((p.x - uSky.x) * 2.4, 2.0)) * uShow;
        c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 220.0; o = vec4(c, 1.0); }`);
    ground = make_(`${COMMON} out vec2 q; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0; q = p * 27.0; gl_Position = uVP * vec4(q.x, 0.0, q.y, 1.0); }`,
      `${COMMON} in vec2 q; uniform vec4 uJ; uniform vec2 uJd; uniform vec3 uJc, uJy; uniform sampler2D uN; uniform vec4 uRip[8]; out vec4 o;
      // Water at night. Two long waves carry it, wind roughens it, and the rings of a search and of Jinn's voice and the wake it
      // draws under the surface tilt it; what is seen is the light of the sky, of the horizon and of Jinn on the slopes.
      vec2 slope(vec2 dir, float len, float speed, float high) { float k = 6.2831853 / len; return dir * k * high * cos(dot(q, dir) * k + uTime * speed); }
      vec2 wind(vec2 u) { return texture(uN, u).gb * 2.0 - 1.0; }
      void main() { float d = length(q), far = distance(vec3(q.x, 0.0, q.y), uEye), calm_ = 1.0 / (1.0 + far * far * 0.07);
        vec2 g = slope(vec2(0.83, 0.55), 0.92, 0.55, 0.0052) + slope(vec2(-0.42, 0.91), 0.57, -0.62, 0.0030);
        g += wind(q * vec2(0.36, 0.44) + uTime * vec2(0.0090, -0.0140)) * 0.085 + wind(q.yx * 0.93 + uTime * vec2(-0.0200, 0.0260)) * 0.085 + wind(q * 2.30 + uTime * vec2(0.0420, 0.0330)) * 0.055;
        vec2 rel = q - uJ.xy; float dj = length(rel) + 1e-4, sp = length(uJd); vec2 dir = uJd / max(sp, 1e-4); float al = max(0.0, -dot(rel, dir)), ac = abs(rel.x * dir.y - rel.y * dir.x), fast = min(1.0, sp * 2.2);
        float rings = uJ.z * (0.05 + 0.45 * uJ.w) * exp(-dj * 4.2); g += rel / dj * rings * cos(dj * 46.0 - uTime * 5.0);
        float arms = al > 0.0 ? fast * uJ.z * exp(-al * 1.6) * exp(-pow((ac - al * 0.34) * 12.0, 2.0)) : 0.0, inner = al > 0.0 ? fast * uJ.z * exp(-al * 1.9) * smoothstep(al * 0.34 + 0.02, 0.0, ac) : 0.0;
        g += dir * inner * 0.28 * cos(al * 50.0 - uTime * 7.5) + vec2(-dir.y, dir.x) * arms * 0.3;
        float splash = 0.0; for (int i = 0; i < 8; i++) if (uRip[i].w > 0.0) { // where he touched the water, and where Jinn went in: rings that run out and die away
          vec2 a = q - uRip[i].xy; float l = length(a) + 1e-4, t = uRip[i].z, f = l - t * 0.62, w = uRip[i].w * exp(-f * f * 34.0) * exp(-t * 1.25); g += a / l * w * 0.62 * sin(f * 30.0); splash += w * 0.5 * pow(0.5 + 0.5 * cos(f * 30.0), 3.0) + uRip[i].w * 0.5 * exp(-l * l * 260.0) * exp(-t * 5.0); }
        vec3 c = vec3(0.10, 0.44, 0.78); float s = ring(d, c); g += q / max(d, 0.01) * s * 0.22;
        vec3 n = normalize(vec3(-g.x * calm_, 1.0, -g.y * calm_)), v = normalize(uEye - vec3(q.x, 0.0, q.y)), r = reflect(-v, n);
        float glance = pow(1.0 - max(0.0, dot(n, v)), 3.0), low = exp(-abs(r.y) * 4.2), mist = texture(uN, vec2(atan(r.x, -r.z) * 0.17, r.y * 0.3 + uTime * 0.0009)).r;
        vec3 o_ = vec3(0.085, 0.300, 0.530) * low * (0.08 + 0.85 * glance) + vec3(0.020, 0.062, 0.110) * (0.5 + 0.9 * mist) * (0.25 + 0.75 * glance);   // the horizon and the sky on the water
        o_ += vec3(0.022, 0.078, 0.130) * pow(clamp(0.42 + dot(g, normalize(uEye.xz)) * 3.4, 0.0, 1.0), 1.7);                                                    // the slopes that look at him
        float shine = pow(max(0.0, dot(n, normalize(v + normalize(vec3(-uEye.x, 0.55, -uEye.z))))), 260.0); o_ += vec3(0.55, 0.80, 1.0) * shine * 0.5 * clamp(1.5 - uEye.y * 0.5, 0.06, 1.0);  // glints
        vec3 under = uJc * uJ.z * (exp(-dj * dj * 30.0) * mix(0.95, 0.34, smoothstep(-0.1, 0.1, uJy.y)) + exp(-dj * 3.6) * 0.26 + arms * 0.55 + inner * 0.20);     // Jinn's light below, and its wake
        under *= 0.75 + 0.5 * clamp(dot(g, rel / dj) * 3.0 + 0.5, 0.0, 1.0);
        o_ += under + vec3(0.26, 0.58, 0.82) * splash * 0.8 + c * s * 0.24 + vec3(0.02, 0.09, 0.17) * exp(-d * 0.9);
        o = vec4(o_ * uShow * exp(-max(0.0, far - 4.2) * 0.10) * smoothstep(26.0, 9.0, far), 0.0); }`);
    noise = roughen(), plate = slab();
  }
  /** One small picture of noise that can be laid side by side: how high (r), and which way it slopes (g, b). */
  function roughen(n = 256) {
    const high = new Float32Array(n * n), data = new Uint8Array(n * n * 4), hash = (x, y, k) => rnd(x * 37 + y * 141 + k * 977), s = (t) => t * t * t * (t * (t * 6 - 15) + 10);
    for (const [cells, strong] of [[6, 0.52], [13, 0.27], [29, 0.14], [61, 0.07]]) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const u = (x / n) * cells, v = (y / n) * cells, i = floor(u), j = floor(v), a = s(u - i), b = s(v - j), I = (i + 1) % cells, J_ = (j + 1) % cells;
      high[y * n + x] += strong * mix(mix(hash(i, j, cells), hash(I, j, cells), a), mix(hash(i, J_, cells), hash(I, J_, cells), a), b);
    }
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const o = y * n + x, dx = high[y * n + ((x + 1) % n)] - high[y * n + ((x + n - 1) % n)], dy = high[((y + 1) % n) * n + x] - high[((y + n - 1) % n) * n + x]; data.set([high[o] * 255, 127.5 + max(-1, min(1, dx * 11)) * 127, 127.5 + max(-1, min(1, dy * 11)) * 127, 255], o * 4); }
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t), gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, n, n, 0, gl.RGBA, gl.UNSIGNED_BYTE, data), gl.generateMipmap(gl.TEXTURE_2D), gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR), gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    return t;
  }
  /** A round plate, one wide and one high: its side, and its top. */
  function slab(n = 56) {
    const data = [], on = (i) => [cos((i / n) * TAU), sin((i / n) * TAU)];
    for (let i = 0; i < n; i++) { const a = on(i), b = on(i + 1); for (const [p, y] of [[a, 0], [b, 0], [b, 1], [a, 0], [b, 1], [a, 1]]) data.push(p[0], y, p[1], p[0], 0, p[1]); }
    const side = data.length / 6;
    for (let i = 0; i < n; i++) { const a = on(i), b = on(i + 1); for (const p of [[0, 0], a, b]) data.push(p[0], 1, p[1], 0, 1, 0); }
    const array = gl.createVertexArray();
    gl.bindVertexArray(array), gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()), gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    for (const i of [0, 1]) gl.enableVertexAttribArray(i), gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, i * 12);
    gl.bindVertexArray(null);
    return { array, side, count: data.length / 6 };
  }

  // ── The gate to the internet ──────────────────────────────────────────
  // A lighthouse of glass at the edge. It is dark as long as nothing passes; its light says which way it goes.
  let gateOpen = 0, gateTo = 0, gateColor = CYAN, netUp = 0, netDown = 0; // light that goes out, and light that comes in
const gatePlace = () => ({ a: -3.0, x: cos(-3.0) * 2.62, z: sin(-3.0) * 2.62 }); // far back at the left, where it covers nothing
  const gateAt = () => { const p = gatePlace(); return at(p.x, RAFT + 0.45, p.z); };
  function drawGate(dt) {
    gateOpen += (gateTo - gateOpen) * (1 - Math.exp(-dt * 5)), (gateTo = max(0, gateTo - dt * 1.6));
    const out_ = gateColor !== CYAN; (netUp += ((out_ ? gateOpen : 0) - netUp) * (1 - Math.exp(-dt * 6))), (netDown += ((out_ ? 0 : gateOpen) - netDown) * (1 - Math.exp(-dt * 6)));
    const other = gateOpen < 0.05 && window.jinn.flow?.busy, a = max(gateOpen, view === "table" && !other ? 0.62 : 0.3) * eye.show * risen_(), p = gatePlace(), sx = -sin(p.a), sz = cos(p.a);
    if (a < 0.03) return;
    const c = gateAt(), foot = at(p.x, 0, p.z);
    if (!c[2]) return;
    // The lens: a point as long as there is a line to the internet, bright only while something is on its way.
    const line_ = navigator.onLine; g.glow(c[0], c[1], (9 + 60 * gateOpen) * c[2], line_ ? gateColor : AMBER, 0.35 + 0.4 * gateOpen), g.dot(c[0], c[1], (1.5 + 2.2 * gateOpen) * c[2], "#ffffff", line_ ? 0.6 + 0.4 * gateOpen : 0.25);
    if (netDown > 0.05) for (let i = 0; i < 2; i++) { const x = (clock * 0.8 + i / 2) % 1, ring_ = []; for (let n = 0; n <= 40; n++) ring_.push(at(p.x + cos((n / 40) * TAU) * (0.14 + x * 0.34), 0.002, p.z + sin((n / 40) * TAU) * (0.14 + x * 0.34)).slice(0, 2)); g.line(ring_, CYAN, 1.8 * (1 - x) + 0.4, (1 - x) * 0.7 * netDown); }
    if (view === "table" && !other) g.say("gate", navigator.onLine ? (netUp > 0.3 ? "Sending" : netDown > 0.3 ? "Receiving" : "Internet") : "No internet", c[0], at(p.x, 0.6, p.z)[1] - 4, { size: 14, bold: 600, alpha: eye.show * (0.55 + 0.45 * gateOpen), kind: "glass" });
  }
  function wave(color = CYAN, strong = 1) {
    waves.push({ r: 0.1, color: g.rgb(color), strong });
    if (waves.length > 3) waves.shift();
  }
  /** Colour a building: "" takes the colour away again. */
  function mark(name, color = "", strong = 0.9) {
    const p = find(name);
    if (!p) return;
    if (color) tintTo.set([...g.rgb(color), strong], p.id * 4);
    else tintTo[p.id * 4 + 3] = 0;
    if (color) tint.set(g.rgb(color), p.id * 4);
  }
  const clear = () => { for (let i = 0; i < MOST; i++) tintTo[i * 4 + 3] = 0; };

  /** From one folder to another, told in four steps that take 1.4 seconds together (TRIP in app.js):
      1. The folder he leaves sinks into its house, and the house lights up under its name.
      2. A way is drawn from its roof to the roof of the other one, whose name appears: so he knows where it goes.
      3. The light runs along that way and burns it up behind itself; it hurries in the middle and slows down before the end.
      4. It dives into the other house. A ring runs over the water, and the house opens (app.js lets the folder grow out of it). */
  function trip_(m, dt) {
    const s = m.t * m.long, A = m.from, B = m.to, ease = (x) => ((x = clamp(x)), x * x * x * (x * (x * 6 - 15) + 10));
    const out = clamp(s / 0.34), way = ease((s - 0.3) / 0.36), go = ease((s - 0.5) / 0.74), land = clamp((s - 1.24) / 0.5), gone = clamp((s - 1.5) / 0.4);
    const top = (p, x, z) => (p ? p.h : 0.02) + 0.03, x0 = A ? A.x : m.a[0], z0 = A ? A.z : m.a[1], y0 = top(A), y1 = top(B), long = hypot(B.x - x0, B.z - z0), high = 0.2 + long * 0.2;
    const on = (k) => at(mix(x0, B.x, k), mix(y0, y1, k) + sin(k * PI) * high, mix(z0, B.z, k)), line = (from, to, n = 30) => Array.from({ length: n + 1 }, (_, i) => on(mix(from, to, i / n))).map((p) => [p[0], p[1]]);
    const a = eye.show * (1 - gone);
    if (a < 0.02) return s < 2;
    // The way ahead: fine strokes that lie there before the light comes, and are used up by it.
    if (way > 0.01 && go < 0.995) g.way(line(go, max(go, way)), CYAN, 2.4, 0.75 * a, 9, 8, -clock * 22);
    // The light: a head and a tail that is long when it is quick.
    const quick = clamp((ease((s - 0.44) / 0.74) - ease((s - 0.56) / 0.74)) * 5.5), tail = 0.05 + 0.34 * quick, pts = line(max(0, go - tail), go, 26);
    if (s > 0.3 && land < 1) for (let i = 1; i < pts.length; i++) { const u = i / 26, f = a * (1 - land); g.fade(pts[i - 1], pts[i], WHITE, 0.8 + 4.6 * u, 0.95 * (u - 0.04) ** 2 * f, 0.95 * u * u * f), g.fade(pts[i - 1], pts[i], CYAN, 5 + 15 * u, 0.2 * u * f, 0.24 * u * f); }
    const head_ = on(go), rise = clamp((s - 0.24) / 0.2) * (1 - land);
    g.glow(head_[0], head_[1], 30 + 26 * quick + 20 * sin(clamp((s - 0.24) / 0.3) * PI), CYAN, 0.8 * rise * a), g.dot(head_[0], head_[1], 3.6 + 2 * quick, "#ffffff", rise * a);
    if (s > 0.55 && land <= 0) for (let i = 0; i < 9; i++) { const k = go - (i + (clock * 9) % 1) * 0.026 * (0.4 + quick); if (k > 0.02) { const p = on(k), n = i * 7.3 + floor(clock * 9); g.dot(p[0] + sin(n * 12.9) * 7, p[1] + 5 + i * 1.9 + cos(n * 7.1) * 5, 1.7 - i * 0.14, WHITE, (0.75 - i * 0.075) * quick * a); } }
    // Both houses, each with its light and its name.
    for (const [p, name, k] of [[A, m.names[0], out * (1 - ease((s - 0.75) / 0.5))], [B, m.names[1], 0.55 * way + 0.45 * land]]) {
      if (!p || k <= 0.02) continue;
      const foot_ = at(p.x, 0, p.z), roof = at(p.x, top(p), p.z), here = p === B;
      g.fade([foot_[0], foot_[1]], [roof[0], roof[1]], here ? WHITE : CYAN, 2.6 + 9 * (here ? sin(land * PI) : 0), 0.9 * k * a, 0.5 * k * a), g.glow(roof[0], roof[1], 34 + (here ? 80 * sin(land * PI) : 0), here ? WHITE : CYAN, 0.55 * k * a);
      g.say(`trip${here ? "b" : "a"}`, name, roof[0], roof[1] - 30, { size: here ? 17 : 15, bold: here ? 660 : 580, alpha: k * a, kind: "glass" });
    }
    if (land > 0) { // it went in: a light falls down inside, and rings run out from its foot
      const roof = top(B), drop = at(B.x, roof * (1 - ease(land * 1.6)), B.z);
      g.glow(drop[0], drop[1], 50 * (1 - land), "#ffffff", (1 - land) * a);
      for (const late of [0, 0.22]) { const k = clamp((land - late) / (1 - late)), ring_ = []; if (k <= 0) continue; for (let i = 0; i <= 44; i++) ring_.push(at(B.x + cos((i / 44) * TAU) * (0.12 + k * 0.5), 0.004, B.z + sin((i / 44) * TAU) * (0.12 + k * 0.5)).slice(0, 2)); g.line(ring_, CYAN, 2.6 * (1 - k) + 0.6, (1 - k) * a); }
      if (!m.told) (m.told = true), wave(CYAN, 0.9);
    }
    return s < 1.9;
  }

  function moving(dt) {
    // Ordinary traffic is the work of the processor: a busy laptop has busy roads.
    const wanted = grow[0] < 0.6 || !tops.length ? 0 : Math.round(3 + load / 7);
    while (movers.filter((m) => m.kind === "light").length < wanted) { const f = tops[floor(Math.random() * tops.length)], p = find(f.name); movers.push({ kind: "light", p, out: Math.random() > 0.5, t: Math.random(), long: 3 + Math.random() * 3 }); }
    movers = movers.filter((m) => {
      m.t += dt / m.long;
      const a = eye.show;
      if (m.kind === "light") {
        const x = m.out ? m.t : 1 - m.t, far = mix(0.33, hypot(m.p.x, m.p.z) - 0.09, x), dx = m.p.x / hypot(m.p.x, m.p.z), dz = m.p.z / hypot(m.p.x, m.p.z), side = m.out ? 0.007 : -0.007, p = at(dx * far - dz * side, 0.005, dz * far + dx * side);
        if (p[2] && a > 0.05) g.glow(p[0], p[1], 6 * p[2], m.out ? CYAN : WHITE, sin(clamp(m.t) * PI) * a), g.dot(p[0], p[1], 0.9 * p[2], "#ffffff", sin(clamp(m.t) * PI) * a);
        return m.t < 1;
      }
      if (m.kind === "trip") return trip_(m, dt);
      if (m.kind === "net") { // a question that really goes out to the large model, or its answer coming in
        const p = gatePlace(), k = m.out ? m.t : 1 - m.t, x = mix(J.x, p.x, k), z = mix(J.z, p.z, k), see = sin(clamp(m.t) * PI) * a, bow = m.bow ??= (Math.random() - 0.5) * 0.5, over = (u) => { const w = sin(u * PI), l = hypot(p.x - J.x, p.z - J.z) || 1; return at(mix(J.x, p.x, u) - ((p.z - J.z) / l) * bow * w, mix(0.14, RAFT + 0.46, u) + 0.34 * w, mix(J.z, p.z, u) + ((p.x - J.x) / l) * bow * w); }, tail = [];
        for (let i = 0; i < 9; i++) { const u = clamp(k + (m.out ? -1 : 1) * i * 0.026), q = over(u); tail.push([q[0], q[1]]); }
        const q = over(k); g.line(tail, m.out ? WHITE : CYAN, 1.7, 0.45 * see), g.glow(q[0], q[1], 13 * q[2], m.out ? WHITE : CYAN, 0.8 * see), g.dot(q[0], q[1], 1.9 * q[2], "#ffffff", see);
        return m.t < 1;
      }
      return false;
    });
    if (net.on && view === "room") gateTo = max(gateTo, 0.75);
    if (net.on && a_() > 0.05) {
      gateTo = max(gateTo, 0.75), net.wait -= dt;
      if (net.wait < 0) (net.wait = net.in ? 0.09 : 0.2), movers.push({ kind: "net", out: !net.in, t: 0, long: 0.95 });
    }
  }
  /** What lies ahead as lanterns on the water: glass with coloured light in it, like water in a jar. For a timer, an alarm or a reminder the
      jar was full when it was set and runs empty as the hour comes; for a thing to do it fills as far as it is done. A day away it is a
      small one at the horizon, and it floats nearer as its hour does. The one that he asks for comes to the front and stays until he
      sends it back; the one that is due shines and rocks. Amber rings, blue reminds, green counts down, violet is to be done. */
  let lamps_ = [], mouse = [-999, -999], lantern = null, front_ = null, held_ = null, kinds_ = [], kind_ = "";
  const rafts_ = new Map(); // where the rafts of his plans float now
  addEventListener("pointermove", (e) => (mouse = [e.clientX, e.clientY]), { passive: true });
  function makeLantern() {
    const names = ["uVP", "uEye", "uAt", "uSize", "uHue", "uIs", "uTime", "uPass"], p = g.program(`uniform mat4 uVP; uniform vec3 uEye; uniform vec4 uAt, uSize; uniform float uPass; out vec3 l; flat out vec3 n, e; out vec2 k;
      vec2 turn(vec2 v, float a) { float c = cos(a), s = sin(a); return vec2(v.x * c - v.y * s, v.x * s + v.y * c); }
      void main() { int f = gl_VertexID / 6, c = gl_VertexID % 6; vec2 q = vec2(c == 1 || c == 3 || c == 4 ? 1.0 : -1.0, c == 2 || c == 4 || c == 5 ? 1.0 : -1.0); k = q * 2.7; e = l = n = vec3(0.0);
        if (uPass < 0.5) { gl_Position = f > 0 ? vec4(2.0, 2.0, 2.0, 1.0) : uVP * vec4(uAt.x + k.x * uSize.x, 0.0, uAt.z + k.y * uSize.x, 1.0); return; } // its round raft, and the light on the water
        float s = f % 2 == 0 ? 1.0 : -1.0; int ax = f / 2; n = ax == 0 ? vec3(s, 0, 0) : ax == 1 ? vec3(0, s, 0) : vec3(0, 0, s); vec3 p = ax == 0 ? vec3(s, q.y, q.x) : ax == 1 ? vec3(q.x, s, q.y) : vec3(q.x, q.y, s);
        l = p * vec3(1.0, uSize.y, 1.0); vec3 w = l * uSize.x; w.xy = turn(w.xy, uSize.w); w.xz = turn(w.xz, uAt.w); w += vec3(uAt.x, uAt.y + uSize.y * uSize.x, uAt.z);
        vec3 o = uEye; if (uPass < 1.5) { w.y = -w.y; o.y = -o.y; } o -= vec3(uAt.x, uAt.y + uSize.y * uSize.x, uAt.z); o.xz = turn(o.xz, -uAt.w); o.xy = turn(o.xy, -uSize.w); e = o / uSize.x; gl_Position = uVP * vec4(w, 1.0); }`,
      `uniform vec4 uHue, uIs, uSize; uniform float uTime, uPass; in vec3 l; flat in vec3 n, e; in vec2 k; out vec4 o; // uIs: how full, how bright, how awake, which one
      float top(vec2 p) { return (uIs.x * 1.86 - 0.96) * uSize.y + (0.022 + 0.05 * uIs.z) * (sin(p.x * 3.1 + uTime * 1.7 + uIs.w) + sin(p.y * 3.9 - uTime * 1.3 + p.x * 1.4)); }
      float edge(vec3 p) { vec3 a = vec3(1.0, uSize.y, 1.0) - abs(p); return a.x > a.y ? (a.x > a.z ? max(a.y, a.z) : max(a.x, a.y)) : (a.y > a.z ? max(a.x, a.z) : max(a.x, a.y)); }
      float h1(float x) { return fract(sin(x * 91.7) * 43758.5453); }
      void main() { vec3 hue = uHue.rgb;
        if (uPass < 0.5) { float r = length(k), d = r - 1.62, px = fwidth(r), lit = uIs.y; if (d < 0.0) { float a = 0.72 * uHue.a, rim = smoothstep(px * 2.2, px * 0.5, abs(d + px)); vec3 c = vec3(0.015, 0.05, 0.10) + hue * (0.16 * lit * exp(-max(r - 1.0, 0.0) * 3.0) + 0.10 * exp(d * 9.0) + 0.75 * rim); o = vec4(c * uHue.a, a); return; }
          float rings = 0.5 + 0.5 * sin(d * 16.0 - uTime * (1.6 + 3.0 * uIs.z)); o = vec4(hue * uHue.a * lit * exp(-d * 3.1) * smoothstep(2.7, 2.2, r) * (0.16 + 0.20 * rings), 0.0); return; }
        vec3 d = normalize(l - e); if (dot(d, n) > 0.0) discard;
        vec3 far = abs(vec3(1.0, uSize.y, 1.0) * sign(d) - l) / max(abs(d), vec3(1e-5)); float t = min(far.x, min(far.y, far.z)); vec3 m = l + d * t;
        float a = l.y - top(l.xz), b = m.y - top(m.xz), in_ = a < 0.0 && b < 0.0 ? 1.0 : a > 0.0 && b > 0.0 ? 0.0 : (a < 0.0 ? a / (a - b) : b / (b - a)), way = t * in_, thick = 1.0 - exp(-way * 0.95);
        float px = max(fwidth(l.x) + fwidth(l.y) + fwidth(l.z), 1e-4), thin = clamp(0.075 / px, 0.22, 1.0), e1 = edge(l), e2 = edge(m), line = smoothstep(px * 1.05, px * 0.25, e1) * thin, back = smoothstep(px * 1.0, px * 0.2, e2) * thin, soft_ = exp(-e1 * 7.0), graze = pow(1.0 - abs(dot(d, n)), 3.0);
        vec3 mid = l + d * t * 0.5; float core = exp(-dot(mid.xz, mid.xz) * 1.6) * (0.75 + 0.25 * sin(uTime * 1.1 + uIs.w)), deep = 0.55 + 0.45 * smoothstep(-uSize.y, uSize.y, -mid.y);
        vec3 rich = hue * hue * 1.05 + hue * 0.12, wet = mix(rich, mix(hue, vec3(1.0), 0.35), core * 0.62) * (0.50 + 0.72 * core) * deep + 0.05 * hue * sin(mid.x * 5.0 + mid.y * 4.0 + uTime) * core;
        vec3 c = hue * 0.05 + wet * thick * uIs.y + rich * uIs.z * (0.25 + 0.75 * core) * (0.55 + 0.45 * sin(uTime * 5.0)); float cover = 0.26 + 0.62 * thick + 0.2 * uIs.z;
        if (a * b < 0.0) { vec3 s = l + d * t * abs(a / (a - b)); float g_ = 0.5 + 0.5 * sin(s.x * 6.0 + s.z * 5.0 + uTime * 2.0); c += mix(hue, vec3(1.0), 0.35) * (0.16 + 0.16 * g_) * uIs.y; cover = max(cover, 0.6); } // the face of the water, seen from above or below
        c += mix(hue, vec3(1.0), 0.45) * smoothstep(px * 1.5, 0.0, abs(a)) * 0.62 * thin * uIs.y; // where it meets the glass
        for (int i = 0; i < 5; i++) { float q = float(i) + uIs.w * 3.0, u = fract(uTime * (0.05 + 0.05 * h1(q)) * (1.0 + 2.0 * uIs.z) + h1(q + 4.0)); vec2 at = vec2(h1(q + 1.0) - 0.5, h1(q + 2.0) - 0.5) * 1.3; float y = mix(-uSize.y, top(at), u); vec3 to = vec3(at.x, y, at.y) - l; float off = length(to - d * dot(to, d)); c += vec3(1.0) * smoothstep(0.055, 0.03, off) * smoothstep(0.012, 0.03, off) * 0.35 * step(0.04, uIs.x) * uIs.y; } // small bubbles: it is alive
        float lid = smoothstep(0.86, 0.90, l.y / uSize.y); c += vec3(0.75, 0.88, 1.0) * (0.05 + 0.16 * lid) * (0.4 + graze) + mix(hue, vec3(1.0), 0.42) * (line * 0.74 + back * 0.24 * (1.0 - thick) + soft_ * 0.15 + (smoothstep(px * 2.0, 0.0, abs(l.y - 0.86 * uSize.y)) * step(abs(n.y), 0.5) * 0.35 * thin)); // glass, its edges and its lid
        cover = max(cover, max(line * 0.8, 0.3 + 0.4 * lid)); float f = uHue.a; if (uPass < 1.5) f *= 0.42 * exp(-(l.y + uSize.y) * 0.75); o = vec4(c * f, cover * f); }`);
    lantern = { p, at: Object.fromEntries(names.map((n) => [n, gl.getUniformLocation(p, n)])) };
  }
  /** What of the time or of the work is left in the jar. */
  const full = (l, now) => (l.span && !l.run && !l.part ? 1 : l.kind === "task" && !l.run && (l.part || !l.at) ? clamp((l.part || 0) / 100) : l.at && l.from ? clamp((l.at - now) / max(1, l.at - l.from)) : 1);
  function drawLamps(dt) {
    if ((!lamps_.length && !rafts_.size && view !== "plans") || eye.show < 0.1) return;
    lantern || makeLantern();
    const back = Math.atan2(-stand[2] + eye.fz, -stand[0] + eye.fx), now = Date.now() / 1000, ease = (k) => (calm ? 1 : 1 - Math.exp(-dt * k)), W = innerWidth, H = innerHeight, unit_ = (p) => at(p[0], 0, p[1])[2] * 0.2888 * H;
    // Where they stand: in his plans every kind on its own raft; everywhere else all of them together on one, except what is near in time.
    const plans = view === "plans", soon = (l) => !plans && (l.kind === "timer" || l.run || l.due || (l.at && l.at - now < 3600)), rx = ray.s[0], rz = ray.s[2], fl = hypot(ray.f[0], ray.f[2]) || 1, fx = ray.f[0] / fl, fz = ray.f[2] / fl, slots = new Map();
    const lay = (id, color, px, py, size, list, bright = 1) => { // one raft, and its lanterns in rows on it, the first in front
      const p = water(px * W, py * H); if (!p) return;
      const s_ = size / unit_(p), n = list.length, cols = n < 4 ? max(1, n) : Math.ceil(Math.sqrt(n * 1.7)), lines_ = max(1, Math.ceil(n / cols)), r = s_ * max(2.3, 1.55 * hypot(cols, lines_ * 1.12)), old = rafts_.get(id) || { x: p[0], z: p[1], r: r * 0.6, show: 0 };
      const k = ease(2.6); (old.x += (p[0] - old.x) * k), (old.z += (p[1] - old.z) * k), (old.r += (r - old.r) * k), (old.show += (bright - old.show) * ease(2.2)), Object.assign(old, { id, color, live: true }), rafts_.set(id, old);
      list.forEach((l, i) => { const row = floor(i / cols), inRow = min(cols, n - row * cols), dx = (i % cols - (inRow - 1) / 2) * 2.75 * s_, dz = (row - (lines_ - 1) / 2) * 3.1 * s_; slots.set(l.id, { x: old.x + rx * dx + fx * dz, z: old.z + rz * dx + fz * dz, size: s_, bright, big: size, raft: id }); });
    };
    for (const r of rafts_.values()) r.live = false;
    if (plans) {
      const n = kinds_.length, chosen = kinds_.findIndex((k) => k.id === kind_), others = kinds_.filter((k) => k.id !== kind_), of = (k) => lamps_.filter((l) => l.group === k.id && !l.gone);
      if (chosen >= 0) lay(kind_, kinds_[chosen].color, 0.31, 0.71, min(46, W * 0.03), of(kinds_[chosen])), others.forEach((k, i) => lay(k.id, k.color, others.length < 2 ? 0.31 : 0.07 + (0.5 * i) / (others.length - 1), 0.36, 9, of(k), 0.55));
      else { const far_ = n > 4 ? Math.ceil(n / 2) : 0, near_ = n - far_, size = min(24, W * 0.0165); kinds_.forEach((k, i) => (i < near_ ? lay(k.id, k.color, near_ < 2 ? 0.5 : 0.17 + (0.66 * i) / (near_ - 1), far_ ? 0.72 : 0.62, size * 1.12, of(k)) : lay(k.id, k.color, far_ < 2 ? 0.5 : 0.13 + (0.74 * (i - near_)) / (far_ - 1), 0.43, size * 0.82, of(k)))); }
    } else if (view !== "table") { const all = lamps_.filter((l) => !soon(l) && !l.gone && l.id !== front_?.id).sort((a, b) => (a.group || "").localeCompare(b.group || "")).slice(0, 18); all.length && lay("@all", "#5fb7e8", 0.175, 0.70, 11, all); }
    for (const [id, r] of rafts_) if (!r.live && (r.show += (0 - r.show) * ease(3)) < 0.03) rafts_.delete(id);
    let side = 0;
    const seen = lamps_.filter((l) => l.id === front_?.id || l.gone || slots.has(l.id) || (soon(l) && !entered)).slice(0, 40);
    for (const l of seen) {
      const mine = l.id === front_?.id, hours = l.at ? max(0, (l.at - now) / 3600) : 20, i = lamps_.indexOf(l), near = clamp(1 - hours / 1.5), slot = slots.get(l.id);
      let x, z, high;
      const spot = held_?.id === l.id ? water(held_.x, max(held_.y, H * 0.33)) : mine && water(front_.x * W, front_.y * H);
      if (spot) (x = spot[0]), (z = spot[1]), (high = mine ? front_.high * H : 0);
      else if (slot) ({ x, z } = slot);
      else { const n = side++, far = 2.5 + 8 * (1 - Math.exp(-hours / 5)), a = back + (n % 2 ? -1 : 1) * (0.30 + floor(n / 2) * 0.19); (x = eye.fx + cos(a) * far), (z = eye.fz + sin(a) * far), (high = 0); }
      l.x ??= x * 1.3, l.z ??= z * 1.3, l.is ??= full(l, now), l.y ??= -0.5, l.wake ??= 0;
      if (slot && hypot(l.x - x, l.z - z) < l.size * 1.6) l.on = slot.raft; else if (!slot || l.on !== slot.raft) l.on = ""; // on its raft it goes with it, and is not left behind
      const k = held_?.id === l.id || l.on ? ease(18) : ease(mine || plans ? 3.2 : 1.7); (l.vx = x - l.x), (l.vz = z - l.z), (l.x += l.vx * k), (l.z += l.vz * k), (l.y += ((l.gone ? -1.2 : 0) - l.y) * ease(l.gone ? 1.6 : 2.2)); if (l.gone && l.y < -1) { lamps_ = lamps_.filter((o) => o !== l); continue; }
      const want = high ? high / 2.9 / (l.unit || 200) : slot ? slot.size : 0.066 + 0.03 * near;
      l.size = (l.size || 0.02) + (want - (l.size || 0.02)) * ease(2.8), (l.wake += ((l.due ? 1 : 0) - l.wake) * ease(3)), (l.is += (full(l, now) - l.is) * ease(l.kind === "timer" ? 6 : 2));
      l.turn = (l.turn ?? 0.5 + i) + (((mine ? Math.atan2(stand[0] - l.x, stand[2] - l.z) * -1 + 0.62 : 0.6 + i * 0.7 + 0.12 * sin(clock * 0.3 + i)) - (l.turn ?? 0.5 + i))) * ease(1.6);
      if (l.wake > 0.4 && clock - (l.rip || 0) > 0.85) (l.rip = clock), rips.push({ x: l.x, z: l.z, t: 0, k: 1.5 }), rips.length > 8 && rips.shift();
      l.p = at(l.x, l.size * 1.45, l.z), l.unit = l.p[2] * 0.2888 * innerHeight, l.off = hypot(l.x - stand[0], l.z - stand[2]);
    }
    gl.useProgram(lantern.p), gl.bindVertexArray(empty), gl.uniformMatrix4fv(lantern.at.uVP, false, vp), gl.uniform3fv(lantern.at.uEye, stand), gl.uniform1f(lantern.at.uTime, calm ? 0 : clock);
    for (const q of rafts_.values()) gl.uniform4f(lantern.at.uAt, q.x, 0, q.z, 0), gl.uniform4f(lantern.at.uSize, q.r / 1.62, 1, 0, 0), gl.uniform4f(lantern.at.uHue, ...g.rgb(q.color), q.show * 0.8), gl.uniform4f(lantern.at.uIs, 0, 0.42 + 0.35 * (kind_ === q.id), 0, 1), gl.uniform1f(lantern.at.uPass, 0), gl.drawArrays(gl.TRIANGLES, 0, 36);
    const order = [...seen].sort((a, b) => b.off - a.off);
    for (const pass of [1, 0, 2]) for (const l of order) {
      if (pass === 0 && slots.has(l.id) && l.id !== front_?.id) continue; // it stands on a raft already
      const u = lantern.at, i = lamps_.indexOf(l), y = l.size * (0.10 + 0.05 * sin(clock * 1.1 + i * 2.1)) + l.y * l.size * 3, rock = 0.035 * sin(clock * 0.9 + i) + l.wake * 0.10 * sin(clock * 7), show = eye.show > 0.5 ? 1 : eye.show * 2, mist = l.id === front_?.id ? 1 : slots.get(l.id)?.bright ?? clamp(1.25 - l.off * 0.055, 0.35, 1);
      gl.uniform4f(u.uAt, l.x, y, l.z, l.turn), gl.uniform4f(u.uSize, l.size, 1.42, 0, rock), gl.uniform4f(u.uHue, ...g.rgb(l.color), show * clamp(1 + l.y * 1.1) * max(0.35, min(1, mist))), gl.uniform4f(u.uIs, l.is, 0.95 + 0.55 * l.wake * (0.6 + 0.4 * sin(clock * 5)), l.wake, i), gl.uniform1f(u.uPass, pass), gl.drawArrays(gl.TRIANGLES, 0, 36);
    }
    gl.useProgram(null);
    for (const l of seen) {
      if (!l.p[2] || l.id === front_?.id) continue;
      const h = l.size * l.unit * 1.5, over = hypot(mouse[0] - l.p[0], mouse[1] - l.p[1]) < max(26, h * 1.6);
      if (l.wake > 0.1) g.glow(l.p[0], l.p[1], h * 5, l.color, 0.5 * l.wake);
      const slot = slots.get(l.id);
      if (slot?.big > 30 && !over) g.say(`file_lamp${l.id}`, l.short || l.name, l.p[0], l.p[1] - h - 20, { size: 13.5, bold: 600, alpha: 0.95 });
      if (over && !held_) g.say(`file_lamp${l.id}`, l.name, l.p[0], l.p[1] - h - 22, { size: 14, bold: 600, kind: "glass", alpha: 1 });
    }
  }
  /** What comes from the internet, or goes out: a jar of glass like the lanterns, on the water between the lighthouse and a raft. How far it
      has come and how full it is are the same number: the real share of the bytes. It leaves a wake, and the water moves under it. */
  let cargo_ = [];
  const smooth = (x) => ((x = clamp(x)), x * x * (3 - 2 * x));
  function drawCargo(dt) {
    if (!cargo_.length || eye.show < 0.1) return;
    lantern || makeLantern();
    const gate_ = gatePlace(), ease = (k) => 1 - Math.exp(-dt * k);
    cargo_ = cargo_.filter((c) => {
      c.t += dt, (c.at_ += (c.part - c.at_) * ease(c.part >= 1 ? 3.2 : 2.4));
      const b = find(c.to), end = b ? [b.x, b.z] : [J.x, J.z], len = hypot(end[0], end[1]) || 1, reach = b ? (b.s || 0.3) * 0.55 + 0.10 : 0.16, land = [end[0] * (1 + reach / len), end[1] * (1 + reach / len)], from = [gate_.x * 0.93, gate_.z * 0.93];
      const a0 = Math.atan2(from[1], from[0]); let a1 = Math.atan2(land[1], land[0]); while (a1 - a0 > PI) a1 -= TAU; while (a1 - a0 < -PI) a1 += TAU;
      const r0 = hypot(...from), r1 = hypot(...land), outer = max(r0, r1) + 0.16; // round the outside, where no raft lies in the way
      c.way = (x) => { const e = smooth(clamp(x)), a = a0 + (a1 - a0) * e, r = r0 + (r1 - r0) * e + (outer - max(r0, r1)) * sin(e * PI) * min(1, abs(a1 - a0)); return [cos(a) * r, sin(a) * r]; };
      const x = c.out ? 1 - c.at_ : c.at_;
      [c.x, c.z] = c.way(x);
      if (c.state === "there") { // up from the water, over the edge of the raft, and down among the other things
        c.hop = min(1, (c.hop || 0) + dt / 1.05); const e = smooth(c.hop); (c.x += (end[0] - c.x) * e), (c.z += (end[1] - c.z) * e), (c.y = sin(c.hop * PI) * 0.30 + e * (b ? b.h * 0.7 : 0.05));
      } else c.y = (c.y || 0) + ((c.state === "lost" ? -0.16 : 0) - (c.y || 0)) * ease(1.5);
      if (c.state === "gone" || (c.out && c.at_ > 0.985)) c.climb = min(1, (c.climb || 0) + dt / 0.9), (c.y = c.climb * c.climb * 1.5); // out: up into the beam
      const end_ = c.state === "there" ? (c.hop >= 1 ? 1 : 0) : c.state === "lost" ? clamp((c.off || 0) - 1.6) : c.climb >= 1 ? 1 : 0; c.off = c.state === "lost" ? (c.off || 0) + dt : 0;
      c.show += ((end_ ? 0 : 1) - c.show) * ease(end_ ? 4 : 3);
      c.size = (c.big || 0.085) * (c.state === "there" ? 1 - 0.55 * smooth(c.hop) : 1 - 0.7 * (c.climb || 0));
      if (!calm && c.state === "on" && abs(c.part - c.at_) > 0.004 && clock - (c.rip || 0) > 0.42) (c.rip = clock), rips.push({ x: c.x, z: c.z, t: 0, k: 0.55 }), rips.length > 8 && rips.shift();
      c.p = at(c.x, c.y + c.size * 1.4, c.z);
      return !(end_ && c.show < 0.03);
    });
    gateTo = max(gateTo, cargo_.some((c) => c.state === "on") ? 0.85 : 0), cargo_.length && (gateColor = cargo_.at(-1).out ? WHITE : CYAN);
    for (const c of cargo_) { // the way it has come shines, the way before it is only hinted at
      const see = c.show * a_(), n = 34, behind = [], before = [], here_ = c.out ? 1 - c.at_ : c.at_;
      for (let i = 0; i <= n; i++) { const x = i / n, [px, pz] = c.way(x), q = at(px, 0.004, pz); (c.out ? x >= here_ : x <= here_) ? behind.push([q[0], q[1]]) : before.push([q[0], q[1]]); }
      if (c.state !== "lost") behind.length > 1 && g.line(behind, c.color, 2.2, 0.34 * see), before.length > 1 && g.way(before, c.color, 1.4, 0.30 * see, 5, 9, calm ? 0 : (c.out ? 1 : -1) * clock * 16);
      if (!calm && c.state === "on") for (let i = 0; i < 3; i++) { const u = (clock * 0.45 + i / 3) % 1, [px, pz] = c.way(c.out ? 1 - u * c.at_ : u * c.at_), q = at(px, 0.012, pz); g.glow(q[0], q[1], 9 * q[2], c.color, 0.6 * see * sin(u * PI)), g.dot(q[0], q[1], 1.6 * q[2], "#ffffff", 0.9 * see * sin(u * PI)); }
      const unit = c.p[2] * 0.2888 * innerHeight; c.high = c.size * unit * 1.5, g.glow(c.p[0], c.p[1], c.high * 3.2, c.state === "lost" ? RED : c.color, 0.30 * see);
    }
    const u = lantern.at; gl.useProgram(lantern.p), gl.bindVertexArray(empty), gl.uniformMatrix4fv(u.uVP, false, vp), gl.uniform3fv(u.uEye, stand), gl.uniform1f(u.uTime, calm ? 0 : clock);
    for (const pass of [1, 0, 2]) for (const c of cargo_) {
      if (pass === 0 && (c.y > 0.05 || c.state === "there")) continue;
      gl.uniform4f(u.uAt, c.x, c.y + c.size * (0.10 + 0.05 * sin(clock * 1.3)), c.z, 0.62 + clock * 0.10), gl.uniform4f(u.uSize, c.size, 1.25, 0, 0.05 * sin(clock * 1.1)), gl.uniform4f(u.uHue, ...g.rgb(c.state === "lost" ? RED : c.color), c.show), gl.uniform4f(u.uIs, c.known || c.state !== "on" ? max(0.04, c.at_) : 0.45 + 0.25 * sin(clock * 1.6), 1.05, 0.25, c.seed), gl.uniform1f(u.uPass, pass), gl.drawArrays(gl.TRIANGLES, 0, 36);
    }
    gl.useProgram(null);
    for (const c of cargo_) { if (!c.p[2] || c.climb > 0.1) continue; const y = c.p[1] - c.high - 34, a = c.show * a_(); c.name && g.say(`cargo${c.id}`, c.name, c.p[0], y, { size: 15, bold: 640, alpha: a, kind: "glass" }), c.says && g.say(`cargo_${c.id}`, c.says, c.p[0], y + 25, { size: 13.5, bold: 560, alpha: 0.9 * a, color: c.state === "lost" ? "#ffb9b1" : "#cfe6ff" }); }
  }
  const cargo = {
    /** out: it goes to the internet. to: the raft, or "" for Jinn itself. */
    start(one) { cargo_ = cargo_.filter((c) => c.id !== one.id), cargo_.push({ part: 0.02, at_: 0, t: 0, show: 0, state: "on", color: CYAN, y: 0, known: false, seed: cargo_.length * 2.3, ...one }); },
    part(id, more) { const c = cargo_.find((o) => o.id === id); c && Object.assign(c, more); },
    end(id, ok, says = "") { const c = cargo_.find((o) => o.id === id); if (!c) return; if (ok) { (c.part = 1), (c.known = true), (c.says = says); const wait = () => (c.at_ > 0.97 || c.t > 90 ? (c.state = c.out ? "gone" : "there") : setTimeout(wait, 60)); wait(); } else (c.state = "lost"), (c.part = c.at_), (c.says = says); },
    clear: () => (cargo_ = []), get busy() { return cargo_.length > 0; }, get list() { return cargo_.map(({ id, at_, state, x, z, name }) => ({ id, at: at_, state, x, z, name })); },
  };
  const slotless = (l) => l.size * l.unit > 18;
  /** The lantern under the pointer. */
  const lampAt = (px, py) => (eye.show > 0.3 ? lamps_.find((l) => !l.gone && l.p && l.p[2] && abs(px - l.p[0]) < max(slotless(l) ? 20 : 10, l.size * l.unit * 1.4) && abs(py - l.p[1]) < max(slotless(l) ? 24 : 12, l.size * l.unit * 1.7)) : null);
  const AURA = { idle: ["#2fa7a0", 0.62], wake: ["#8fd8ff", 1], listen: ["#9fdcff", 1], easy: ["#6f9bff", 0.9], normal: ["#8a86ff", 1], hard: ["#a45cff", 1.2], tool: ["#38d39a", 1.05], speak: ["#4fc3ff", 1], success: ["#4fe0b0", 1.1], error: ["#ff5a78", 1.05], ask: ["#ffb648", 1.1], off: ["#2fa7a0", 0.2] }, aura = [0.18, 0.65, 0.63, 0, 0];
  let auraOn = true;
  const net = { on: false, in: false, wait: 0 }, risen_ = () => max(grow[0], grow[tops.length + 1] || 0), a_ = () => eye.show * risen_();

  // ── Each picture ──────────────────────────────────────────────────────
  const mood = [0.1, 0.5, 0.7, 0], moodTo = [0.1, 0.5, 0.7, 0], unity = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  function draw(dt, area, width, height, unit) {
    clock += dt;
    if (!wire) programs();
    if (dirty && tops.length) make();
    const to = VIEWS[view], ease = calm ? 1 : 1 - Math.exp(-dt * 2.6);
    for (const key of ["up", "far", "low", "show"]) eye[key] += (to[key] - eye[key]) * ease;
    if (!eye.held && !calm && !eye.lock) (eye.turnTo += dt * ((eye.round && view === "table" ? 0.24 : 0.03 * live) + eye.spin)), (eye.spin *= Math.exp(-dt * 1.8));
    eye.lift += (eye.liftTo - eye.lift) * (calm ? 1 : 1 - Math.exp(-dt * 9 * (0.16 + 0.84 * (eye.haste ?? 1) ** 3)));
    // Back to the beginning he is carried slowly, in about two seconds; under his own hand it follows at once.
    eye.haste = min(1, (eye.haste ?? 1) + dt / 2.4);
    const lazy = 0.16 + 0.84 * eye.haste ** 3;
    eye.turn += (eye.turnTo - eye.turn) * (calm ? 1 : 1 - Math.exp(-dt * 10 * lazy));
    eye.near += (eye.nearTo - eye.near) * (calm ? 1 : 1 - Math.exp(-dt * 6 * lazy));
    live += (liveTo - live) * (1 - Math.exp(-dt * 2.2));
    if (!calm) swim(min(dt, 0.033));
    const to_ = entered && places[entered * 4 + 2] ? [places[entered * 4] * 0.94, places[entered * 4 + 1] * 0.94] : [eye.toX, eye.toZ], glide = calm ? 1 : 1 - Math.exp(-dt * 3.4 * (0.4 + 0.6 * (eye.haste ?? 1)));
    eye.fx += (to_[0] - eye.fx) * glide, eye.fz += (to_[1] - eye.fz) * glide;
    for (let i = 1; i < MOST; i++) opens[i * 2] += ((entered === i ? 1 : 0) - opens[i * 2]) * (calm ? 1 : 1 - Math.exp(-dt * 3)), opens[i * 2 + 1] += ((entered && entered !== i ? 0.16 : 1) - opens[i * 2 + 1]) * (calm ? 1 : 1 - Math.exp(-dt * 4));
    look(area);
    for (let i = 0; i < 4; i++) mood[i] += (moodTo[i] - mood[i]) * (1 - Math.exp(-dt * 3));
    // The folders lie under the surface until there is work: then they come up out of it, one after the other.
    const up = view === "table" || view === "work" || view === "cards";
    for (let i = 0; i < MOST; i++) { tint[i * 4 + 3] += (tintTo[i * 4 + 3] - tint[i * 4 + 3]) * (1 - Math.exp(-dt * (tintTo[i * 4 + 3] > tint[i * 4 + 3] ? 12 : 1.3))); const tower = i === tops.length + 1 && view === "room" && (net.on || gateOpen > 0.12), to = (up || tower) && mesh && i <= tops.length + 1 ? 1 : 0; grow[i] += (to - grow[i]) * (calm ? 1 : clamp(dt * (to ? (tower ? 2.6 : 5.5) : tower || i === tops.length + 1 ? 2.2 : 7)) * (!to || tower || upFor > i * 0.055 ? 1 : 0)); } // at home the lighthouse alone comes up out of the water, when something goes out
    upFor = up ? upFor + dt : 0;
    waves = waves.filter((w) => (w.r += dt * 1.5) < 5);
    const horizon = at(behind[0], 0, behind[1]);
    gl.disable(gl.BLEND), gl.disable(gl.DEPTH_TEST), gl.bindVertexArray(empty);
    gl.useProgram(sky.p), gl.uniform2f(sky.at.uRes, width, height), gl.uniform2f(sky.at.uSky, horizon[0] / box_[0], 1 - horizon[1] / box_[1]), gl.uniform4fv(sky.at.uMood, mood), gl.uniform1f(sky.at.uShow, eye.show), gl.uniform1f(sky.at.uTime, calm ? 0 : clock);
    for (const i of [0, 1]) back[i] += (backTo[i] - back[i]) * (1 - Math.exp(-dt * 2));
    { // what he does stands in the sky: quiet teal at rest, white when it listens, violet when it thinks, green when it works, amber when it asks, red after a fault
      const scene = window.jinn.scene, does = scene?.asks ? "ask" : document.body.dataset.orb || "idle", [color, strong] = AURA[does] || AURA.idle, to = g.rgb(color), voice = Math.max(scene?.levels?.voice || 0, scene?.levels?.mic || 0);
      for (let i = 0; i < 3; i++) aura[i] += (to[i] - aura[i]) * (1 - Math.exp(-dt * 1.6));
      aura[3] += ((auraOn ? strong * (0.45 + 0.55 * eye.show) : 0) - aura[3]) * (1 - Math.exp(-dt * 1.4)), (aura[4] += (Math.min(1, voice * 1.5) - aura[4]) * (1 - Math.exp(-dt * (voice > aura[4] ? 9 : 2.4))));
      gl.uniform4f(sky.at.uAura, aura[0], aura[1], aura[2], aura[3] * (1 + 0.6 * aura[4])), gl.uniform1f(sky.at.uVoice, aura[4]);
    }
    gl.uniform2f(sky.at.uBack, ...back), gl.activeTexture(gl.TEXTURE0), gl.bindTexture(gl.TEXTURE_2D, noise), gl.uniform1i(sky.at.uN, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (eye.show < 0.02) return moving(dt);
    gl.enable(gl.BLEND), gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const wv = new Float32Array(12), wc = new Float32Array(12);
    waves.forEach((w, i) => (wv.set([w.r, w.strong * clamp((4.4 - w.r) / 3.0), 0, 0], i * 4), wc.set([...w.color, 1], i * 4)));
    const use = ({ p, at: u }) => { gl.useProgram(p), gl.uniformMatrix4fv(u.uVP, false, vp), u.uModel && gl.uniformMatrix4fv(u.uModel, false, unity), u.uGrow && gl.uniform1fv(u.uGrow, grow), u.uPlace && gl.uniform4fv(u.uPlace, places), u.uOpen && gl.uniform2fv(u.uOpen, opens), u.uLive && gl.uniform1f(u.uLive, live), u.uJ && gl.uniform4f(u.uJ, J.x, J.z, J.power, J.level), u.uJd && gl.uniform2f(u.uJd, J.vx, J.vz), u.uJc && (gl.uniform3fv(u.uJc, J.color), gl.uniform3f(u.uJy, J.x, J.y, J.z)), u.uFace && gl.uniform2f(u.uFace, cos(eye.turn), sin(eye.turn)), u.uTint && gl.uniform4fv(u.uTint, tint), u.uWave && gl.uniform4fv(u.uWave, wv), u.uWaveC && gl.uniform4fv(u.uWaveC, wc), gl.uniform1f(u.uShow, eye.show), u.uUnit && gl.uniform1f(u.uUnit, unit), u.uTime && gl.uniform1f(u.uTime, clock), u.uEye && gl.uniform3fv(u.uEye, stand), u.uColor && gl.uniform4f(u.uColor, 0, 0, 0, 0); return u; };
    { const u = use(ground), all = new Float32Array(32); rips = rips.filter((r) => (r.t += dt) < 3.4); rips.slice(-8).forEach((r, i) => all.set([r.x, r.z, r.t, r.k], i * 4)), gl.uniform4fv(u.uRip, all); }
    gl.bindVertexArray(empty), gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    if (!mesh) return;
    const wires = () => (gl.bindVertexArray(mesh.lines.array), gl.drawArrays(gl.LINES, 0, mesh.lines.count)), n = tops.length, song = window.jinn.song?.() ? 1 : 0, y = max(0, J.y);
    const boxes = (flip) => { const u = use(face); signs(u.uSigns); gl.uniform1f(u.uFlip, flip), gl.uniform1f(u.uSong, calm ? 0 : song), gl.uniform3f(u.uJy, J.x * J.power, 0.3 + y, J.z * J.power), gl.uniform3f(u.uNet, netUp, netDown, navigator.onLine ? 1 : 0), gl.bindVertexArray(mesh.walls.array), gl.drawArrays(gl.TRIANGLES, 0, mesh.walls.count); };
const beam = () => { const u = use(door), p = gatePlace(); gl.uniform4f(u.uGate, p.x, RAFT + 0.45, 3.2, 0.62), gl.uniform1f(u.uGateZ, p.z), gl.uniform3f(u.uNet, netUp, netDown, 1), gl.bindVertexArray(empty), gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
    // First what the water shows again, then the rafts and what stands on them, the near before the far (glass.js gives the picture its depth).
    gl.enable(gl.DEPTH_TEST), gl.depthFunc(gl.LEQUAL);
    if (n) boxes(1), gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST);
    use(wire), wires();
    const lit = clamp(J.power * 2.4) * clamp(eye.show * 1.4), ball = lit > 0.02 && window.jinn.glass?.on, spot_ = (h) => { const c = at(J.x, h, J.z), top = at(J.x, h + 0.13, J.z), w = vp[3] * J.x + vp[7] * h + vp[11] * J.z + vp[15]; return { x: c[0], y: c[1], r: abs(c[1] - top[1]), z: (vp[2] * J.x + vp[6] * h + vp[10] * J.z + vp[14]) / w }; };
    if (ball && J.y > 0) window.jinn.glass.orb({ ...spot_(-J.y), alpha: 0.26 * lit }, width, height);
    if (n) {
      const u = use(raft); gl.bindVertexArray(plate.array);
      gl.uniform1f(u.uPass, 0), gl.drawArraysInstanced(gl.TRIANGLES, plate.side, plate.count - plate.side, n + 1);
      gl.enable(gl.DEPTH_TEST), gl.uniform1f(u.uPass, 1), gl.drawArraysInstanced(gl.TRIANGLES, 0, plate.count, n + 1), boxes(0);
    }
    gl.enable(gl.DEPTH_TEST), gl.depthMask(false), max(netUp, netDown) > 0.02 && beam(), gl.depthMask(true);
    if (ball && J.y > -0.12) window.jinn.glass.orb({ ...spot_(J.y), alpha: lit * soft((J.y + 0.12) / 0.16) }, width, height);
    gl.disable(gl.DEPTH_TEST);
    moving(dt), drawGate(dt), drawLamps(dt), drawCargo(dt);
    use(spot), gl.bindVertexArray(mesh.lamps.array), gl.drawArrays(gl.POINTS, 0, mesh.lamps.count);
    gl.bindVertexArray(null);
    for (const [name, color] of alerts) { // something needs him there
      const p = name ? find(name) : { x: 0, z: 0, h: 0.02 };
      if (!p) continue;
      const a = at(p.x, 0, p.z), b = at(p.x, p.h + 0.75, p.z), beat = 0.55 + 0.45 * sin(clock * 5);
      g.fade(a, b, color, 9 * a[2], 0.3 * beat * eye.show, 0), g.fade(a, b, color, 2 * a[2], eye.show, 0);
      for (let i = 0; i < 2; i++) { const x = (clock * 0.7 + i / 2) % 1, points = []; for (let n = 0; n <= 40; n++) points.push(at(p.x + cos((n / 40) * TAU) * x * 0.3, 0, p.z + sin((n / 40) * TAU) * x * 0.3)); g.line(points, color, 2, (1 - x) * eye.show); }
    }
  }
  const empty = gl.createVertexArray();
  let signed = null;
  function signs(at) { // the picture with the signs, sent to the card when a new one was drawn
    if (!signed || fresh_) {
      signed ||= gl.createTexture(), (fresh_ = false);
      gl.bindTexture(gl.TEXTURE_2D, signed), gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true), gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, atlas), gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false), gl.generateMipmap(gl.TEXTURE_2D), gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    }
    gl.activeTexture(gl.TEXTURE0), gl.bindTexture(gl.TEXTURE_2D, signed), gl.uniform1i(at, 0);
  }

  window.jinn.city = {
    build, draw, at, head, foot, wave, touch,
    gate: gateAt, cargo,
    /** Into a folder: its layers part and he goes in. Without a name: out again, and they close. */
    enter(name = "") { const p = name && where.get(name.split("/")[0]); (entered = p ? p.id : 0), (eye.nearTo = p ? 1.85 : 1), p && wave(CYAN, 0.5); return Boolean(p); },
    get entered() { return entered > 0; },
    /** The way from one folder to another, seen from above. */
    trip(from, name) {
      const b = find(name), a = from ? find(from) : null;
      if (!b || calm) return;
      movers = movers.filter((m) => m.kind !== "trip"); // he changed his mind on the way: only the new one is seen
      movers.push({ kind: "trip", from: a, to: b, a: [J.x, J.z], names: [(from || "").split("/").at(-1), name.split("/").at(-1)], t: 0, long: 1 });
    },
    /** Jinn talks with the large model on the internet: "out" asks, "in" hears the answer, "" is over. */
    online(way = "") { (net.on = Boolean(way)), (net.in = way === "in"), (gateColor = way === "in" ? CYAN : WHITE); },
    /** Jinn swims to a folder, or back to the middle. */
    go(name) { J.to = name ? (where.has(name) ? name : name.split("/")[0]) : null; },
    jinnAt: (y = 0) => at(J.x, y + max(0, J.y) * J.power, J.z),
    pool: () => at(J.x, 0, J.z), // the water under it
    jinn(power, level, color) { (J.power = power), (J.level = level), J.color.splice(0, 3, ...g.rgb(color)); },
    alive: (x) => (liveTo = x),
    open(on, color = CYAN) { gateTo = on, gateColor = color; },
    mark, clear, find, where,
    colors: { CYAN, WHITE, GREEN, AMBER, RED, SKY },
    get tops() { return tops; },
    get show() { return eye.show; },
    get risen() { return grow[0]; },
    get tables() { return view; },
    look(name) {
      view = VIEWS[name] ? name : "room";
      if (view !== "table" && !entered) (eye.nearTo = 1), (eye.liftTo = eye.toX = eye.toZ = 0);
    },
    turn(dx, dy, held) {
      eye.held = held;
      if (held) eye.haste = 1;
      if (held && !eye.lock) (eye.turnTo -= dx * 0.0052), (eye.spin = eye.spin * 0.8 - dx * 0.022), (eye.liftTo = min(0.95, max(-0.55, eye.liftTo + dy * 0.0034)));
    },
    /** Along the water, in the direction of the hand. */
    slide(dx, dy) {
      if (eye.lock) return;
      const k = (0.0042 * eye.far) / 5 / eye.near, c = cos(eye.turn), s = sin(eye.turn);
      eye.toX = max(-2.4, min(2.4, eye.toX - (dx * c + dy * s) * k)), eye.toZ = max(-2.4, min(2.4, eye.toZ - (dy * c - dx * s) * k));
    },
    closer: (by) => eye.lock || (eye.nearTo = max(0.62, min(3, eye.nearTo * by))),
    round(on) { eye.round = on; if (on) eye.lock = false; },
    lock(on) { eye.lock = on; if (on) (eye.round = false), (eye.spin = 0); },
    /** Everything in view again. */
    whole() { // back to how it was at the beginning, and a short breath of the camera, so that he sees it answer
      (eye.lock = eye.round = false), (eye.spin = 0), (eye.liftTo = eye.toX = eye.toZ = 0), (eye.nearTo = 1), (entered = 0);
      const round_ = Math.round((eye.turnTo - 0.5) / TAU) * TAU;
      eye.turnTo = 0.5 + round_, (eye.haste = 0);
    },
    get eye() { return { round: eye.round, lock: eye.lock, moved: Math.abs(eye.liftTo) + hypot(eye.toX, eye.toZ) + Math.abs(eye.nearTo - 1) > 0.1 }; },
    /** What the sky says: "" is calm, amber waits, red is trouble. */
    mood(color = "", strong = 0.8) {
      if (color) moodTo.splice(0, 3, ...g.rgb(color));
      moodTo[3] = color ? strong : 0;
    },
    /** What lies ahead: [{ id, name, at (seconds), color }]. */
    lamps(list) { const old = new Map(lamps_.map((l) => [l.id, l])); lamps_ = list.map((l) => Object.assign(old.get(l.id) || {}, l, { gone: false })); for (const l of old.values()) if (l.p && !lamps_.includes(l)) (l.gone = true), touch(l.p[0], l.p[1] + l.size * l.unit, 1.6), lamps_.push(l); /* it sinks */ if (front_ && !lamps_.some((l) => l.id === front_.id && !l.gone)) front_ = null; },
    /** One of them comes to the front: where on the page it stands, and how high it is there. Without an id the front is empty again. */
    lampFront(id = "", x = 0.72, y = 0.78, high = 0.2) { front_ = id && lamps_.some((l) => l.id === id) ? { id, x, y, high } : null; return Boolean(front_) && eye.show > 0.3; },
    /** His plans: the kinds, each with its colour, and the one that he has chosen. */
    rafts(list, chosen = "") { (kinds_ = list), (kind_ = chosen); },
    raftSpots: () => (vp ? [...rafts_.values()].filter((q) => q.id !== "@all").map((q) => { const p = at(q.x, 0, q.z), low = at(q.x - ray.f[0] * q.r, 0, q.z - ray.f[2] * q.r); return { id: q.id, x: p[0], y: p[1], high: abs(low[1] - p[1]), show: q.show * eye.show }; }) : []),
    /** The raft under the pointer; “@all” is the one on which all of them stand together. */
    raftAt(px, py, wide = 1.1) { const p = eye.show > 0.3 && vp && water(px, py); return (p && [...rafts_.values()].filter((q) => q.live && hypot(q.x - p[0], q.z - p[1]) < q.r * wide).sort((a, b) => hypot(a.x - p[0], a.z - p[1]) - hypot(b.x - p[0], b.z - p[1]))[0]?.id) || ""; },
    lampHold(id = "", x = 0, y = 0) { held_ = id ? { id, x, y } : null; },
    lampAt, lampSpot: (id) => { const l = lamps_.find((x) => x.id === id); return l?.p?.[2] ? { x: l.p[0], y: l.p[1], half: l.size * l.unit * 1.45, is: l.is } : null; },
    /** What is over the water: "" the aura that shows what Jinn does, "still" nothing, "silk" light that flows, "north" the lights of the north. */
    back(kind = "") { (backTo[0] = kind === "silk" ? 1 : 0), (backTo[1] = kind === "north" ? 1 : 0), (auraOn = !kind); },
    alert(name, color = RED) { color ? alerts.set(name, color) : alerts.delete(name); },
    busy: (percent) => (load = percent || 0),
  };
})();
