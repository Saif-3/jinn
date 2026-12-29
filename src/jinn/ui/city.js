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
    const to = ([x, y, z]) => (id ? [x * s, 0.05 + y * s, z * s] : [x, y, z]);
    return {
      line(a, b, light = 0.5) { lines.push(...to(a), id, light, ...to(b), id, light); },
      lamp(x, y, z, size = 1, light = 0.8) { lamps.push(...to([x, y, z]), id, size, light); },
      face(a, b, c) { for (const p of [a, b, c]) walls.push(...to(p), id); },
    };
  };
  // ── The body of a folder ──────────────────────────────────────────────
  // Every folder is built out of what lies in it: a tower of sheets, a ring of frames, reels of
  // film. Real bodies with depth, all in one light: colour is kept for what has a meaning. The more
  // files, the more there is of it.
  const mix3 = (a, b, x) => a.map((v, i) => mix(v, b[i], x));
  const TWO = (n) => (n / 24) * TAU;
  const loop = (m, r, y, light, { x = 0, z = 0, up = false, n = 32, part_ = 1 } = {}) => { // lying, or standing with its face to him
    const p = (i) => { const a = (i / n) * TAU * part_; return up ? [x + cos(a) * r, y + sin(a) * r, z] : [x + cos(a) * r, y, z + sin(a) * r]; };
    for (let i = 0; i < n; i++) m.line(p(i), p(i + 1), light);
  };
  /** A block with six sides, turned about its own middle. */
  function block(m, x, y, z, w, h, d, { light = 0.7, turn = 0, glass = true, floors = 0, lamps_ = 0 } = {}) {
    const c = cos(turn), s = sin(turn), at = (u, v, k) => [x + u * c - k * s, y + v, z + u * s + k * c], p = [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]];
    for (let i = 0; i < 4; i++) {
      const a = p[i], b = p[(i + 1) % 4];
      m.line(at(a[0], 0, a[1]), at(b[0], 0, b[1]), light * 0.6), m.line(at(a[0], h, a[1]), at(b[0], h, b[1]), light), h > 0.02 && m.line(at(a[0], 0, a[1]), at(a[0], h, a[1]), light * 0.8);
      for (let f = 1; f < floors; f++) m.line(at(a[0], (h * f) / floors, a[1]), at(b[0], (h * f) / floors, b[1]), light * 0.3);
      if (glass) m.face(at(a[0], 0, a[1]), at(b[0], 0, b[1]), at(b[0], h, b[1])), m.face(at(a[0], 0, a[1]), at(b[0], h, b[1]), at(a[0], h, a[1]));
    }
    if (glass) m.face(at(...[p[0][0], h, p[0][1]]), at(p[1][0], h, p[1][1]), at(p[2][0], h, p[2][1])), m.face(at(p[0][0], h, p[0][1]), at(p[2][0], h, p[2][1]), at(p[3][0], h, p[3][1]));
    for (let i = 0; i < lamps_; i++) { const u = rnd(i * 3 + x * 7 + y * 5) - 0.5, side = i % 2 ? 1 : -1; m.lamp(...at(u * w * 0.9, h * (0.2 + 0.6 * rnd(i + y)), (side * d) / 2), 1 + rnd(i + 2), 0.9); }
    return at;
  }
  const amount = (files, least, most) => min(most, max(least, Math.round(least + Math.log2(1 + files) * ((most - least) / 8))));
  const KINDS = {
    inlet(m, files) { // rings to fall through, and what falls
      const n = amount(files, 3, 7);
      for (let i = 0; i < n; i++) { const y = 0.08 + i * (1.5 / n), r = 0.5 + 0.5 * (i / n) ** 1.4; loop(m, r, y, 0.95), loop(m, r, y + 0.07, 0.55), loop(m, r * 0.9, y + 0.035, 0.35); for (let k = 0; k < 16; k++) { const a = (k / 16) * TAU + i * 0.2; m.line([cos(a) * r, y, sin(a) * r], [cos(a) * r, y + 0.07, sin(a) * r], 0.5), (k + i) % 4 || m.lamp(cos(a) * r, y + 0.035, sin(a) * r, 1.3, 1); } }
      for (let k = 0; k < 8; k++) { const a = (k / 8) * TAU; m.line([cos(a) * 0.5, 0.08, sin(a) * 0.5], [cos(a) * 0.98, 1.5, sin(a) * 0.98], 0.4); }
      const tip = [0, 0.42, 0], ring = (r, y) => Array.from({ length: 6 }, (_, k) => [cos((k / 6) * TAU) * r, y, sin((k / 6) * TAU) * r]), a = ring(0.4, 0.95), b = ring(0.17, 0.95), c = ring(0.17, 1.95); // an arrow with a body
      for (let k = 0; k < 6; k++) { const j = (k + 1) % 6; m.line(tip, a[k], 1.4), m.line(a[k], a[j], 1.4), m.line(b[k], b[j], 0.9), m.line(b[k], c[k], 1.2), m.line(c[k], c[j], 1.3), m.face(tip, a[k], a[j]), m.face(b[k], b[j], c[j]), m.face(b[k], c[j], c[k]); }
    },
    papers(m, files) { // a tower of sheets, each turned a little further
      const n = amount(files, 7, 26), high = 1.45;
      for (let i = 0; i < n; i++) block(m, (rnd(i) - 0.5) * 0.05, 0.03 + (i / n) * high, (rnd(i + 5) - 0.5) * 0.05, 1.36, 0.022, 1, { light: i % 4 ? 0.42 : 0.85, turn: (i / n) * 0.62 - 0.3 + (rnd(i + 9) - 0.5) * 0.08, glass: i % 3 === 0 });
      const at = block(m, 0, 0.03 + high, 0, 1.36, 0.03, 1, { light: 1.2, turn: 0.32 });
      for (let i = 0; i < 6; i++) m.line(at(-0.55, 0.035, -0.36 + i * 0.14), at(-0.55 + [0.7, 1.05, 0.95, 1.08, 0.85, 0.5][i], 0.035, -0.36 + i * 0.14), 0.95);
      const up = block(m, 0.25, high + 0.22, 0, 0.86, 0.02, 0.64, { light: 1.1, turn: 0.75 }); // one that has just been put there
      for (let i = 0; i < 3; i++) m.line(up(-0.32, 0.025, -0.18 + i * 0.16), up(0.28 - i * 0.14, 0.025, -0.18 + i * 0.16), 0.8);
    },
    notes(m, files) { // a record, and the sound standing round it
      for (const [r, l] of [[1, 0.9], [0.94, 0.4], [0.84, 0.28], [0.74, 0.28], [0.64, 0.28], [0.54, 0.28], [0.38, 0.9], [0.09, 1.2]]) loop(m, r, 0.14, l, { n: 40 });
      loop(m, 1, 0.06, 0.6, { n: 40 }), block(m, 0, 0.14, 0, 0.05, 0.3, 0.05, { light: 1 });
      const n = 36, more = 0.55 + 0.45 * min(1, Math.log2(1 + files) / 8);
      for (let i = 0; i < n; i++) { const a = (i / n) * TAU, h = (0.18 + 1.35 * abs(sin(i * 0.61) * cos(i * 0.23 + 0.6))) * more, r = 1.16, w = 0.055; block(m, cos(a) * r, 0.06, sin(a) * r, w * 2, h, w * 2, { light: 0.85, turn: a, glass: true }), m.lamp(cos(a) * r, 0.1 + h, sin(a) * r, 1.3, 1); }
    },
    pictures(m, files) { // pictures on steps, every one with its face to him
      const n = amount(files, 5, 11), rows = [[0, 0.62, 0.05, 1], [-0.64, 0.12, 0.42, 0.8], [0.64, 0.12, 0.42, 0.8], [0, -0.22, 0.86, 0.86], [-0.86, -0.5, 1.1, 0.62], [0.86, -0.5, 1.1, 0.62], [-0.34, -0.72, 1.42, 0.56], [0.42, -0.78, 1.46, 0.5], [-1.05, 0.6, 0.02, 0.42], [1.05, 0.6, 0.02, 0.42], [0, 1.02, 0.0, 0.34]];
      for (let i = 0; i < n; i++) {
        const [x, z, y, k] = rows[i], w = 0.86 * k, h = 0.6 * k, turn = -x * 0.32, at = block(m, x, y, z, w, h, 0.06, { light: 1, turn });
        const inner = [at(-w * 0.43, h * 0.1, 0.035), at(w * 0.43, h * 0.1, 0.035), at(w * 0.43, h * 0.9, 0.035), at(-w * 0.43, h * 0.9, 0.035)]; inner.forEach((p, j) => m.line(p, inner[(j + 1) % 4], 0.45));
        const v = [[-0.43, 0.22], [-0.2, 0.62], [0, 0.34], [0.16, 0.54], [0.43, 0.2]].map(([a, b]) => at(a * w, b * h, 0.04)); v.forEach((p, j) => j && m.line(v[j - 1], p, 1)), m.lamp(...at(w * 0.22, h * 0.76, 0.04), 1.9, 1);
        y > 0.1 && [-0.3, 0.3].forEach((u) => m.line(at(u * w, 0, 0), [at(u * w, 0, 0)[0], 0, z], 0.28)); // on thin feet
      }
    },
    film(m, files) { // a projector: its light falls on a screen, and there is the picture
      const at = block(m, -0.62, 0.34, 0.1, 0.78, 0.5, 0.42, { light: 1, turn: 0.12, floors: 2 }), n = amount(files, 2, 5);
      for (let k = 0; k < 4; k++) { const [u, v] = [[-0.36, -0.18], [0.36, -0.18], [0.36, 0.18], [-0.36, 0.18]][k]; m.line(at(u, 0, v), [-0.62 + u * 1.25, 0, 0.1 + v * 1.5], 0.7); }
      for (const [x, y, q] of [[-0.86, 1.2, 0.33], [-0.3, 1.13, 0.27]]) { // the reels lie on top of it, side on
        for (const z of [0.0, 0.2]) { loop(m, q, y, 1, { x, z, up: true, n: 30 }), loop(m, q * 0.2, y, 0.9, { x, z, up: true, n: 12 }); for (let k = 0; k < 6; k++) { const a = (k / 6) * TAU; m.line([x + cos(a) * q * 0.2, y + sin(a) * q * 0.2, z], [x + cos(a) * q, y + sin(a) * q, z], 0.7); } }
        for (let k = 0; k < 20; k++) { const a = (k / 20) * TAU; m.line([x + cos(a) * q, y + sin(a) * q, 0], [x + cos(a) * q, y + sin(a) * q, 0.2], 0.4); }
        for (let k = 0; k < n; k++) loop(m, q * (0.86 - k * 0.11), y, 0.35, { x, z: 0.1, up: true, n: 26 });
      }
      for (const [x, q] of [[-0.23, 0.13], [-0.1, 0.15], [0, 0.11]]) for (let k = 0; k < 14; k++) { const a = TWO(k * 24 / 14), b = TWO((k + 1) * 24 / 14); m.line([x, 0.62 + sin(a) * q, 0.14 + cos(a) * q], [x, 0.62 + sin(b) * q, 0.14 + cos(b) * q], 1.1); }
      const S = [[0.86, 0.2, -0.62], [1.1, 0.2, 0.82], [1.1, 1.3, 0.82], [0.86, 1.3, -0.62]], on = (u, v) => [mix(0.86, 1.1, u), mix(0.2, 1.3, v), mix(-0.62, 0.82, u)], eye_ = [0.02, 0.62, 0.14];
      S.forEach((p, i) => (m.line(p, S[(i + 1) % 4], 1.3), m.line(eye_, p, 0.5), m.face(eye_, p, S[(i + 1) % 4]))), m.face(S[0], S[1], S[2]), m.face(S[0], S[2], S[3]);
      for (let i = 1; i < 7; i++) m.line(mix3(eye_, S[0], i / 7), mix3(eye_, S[1], i / 7), 0.22), m.line(mix3(eye_, S[3], i / 7), mix3(eye_, S[2], i / 7), 0.22);
      for (const u of [0.05, 0.95]) m.line(on(u, 0), [on(u, 0)[0], 0, on(u, 0)[2]], 0.7);
      const play = [on(0.42, 0.34), on(0.42, 0.68), on(0.64, 0.51)]; play.forEach((p, i) => m.line(p, play[(i + 1) % 3], 1.5)), m.face(...play);
      for (let i = 0; i < 7; i++) for (const v of [0.05, 0.95]) m.lamp(...on(0.08 + i * 0.14, v), 1.1, 0.9);
      m.lamp(...eye_, 3, 1);
    },
    screen(m, files) { // a screen with depth; what is on it floats before it
      block(m, 0, 0.42, -0.2, 2, 1.3, 0.16, { light: 1, floors: 0 }), block(m, 0, 0.04, -0.2, 0.2, 0.4, 0.12, { light: 0.7 }), block(m, 0, 0, -0.1, 0.9, 0.05, 0.55, { light: 0.8 });
      const at = block(m, 0, 0, 0.72, 1.5, 0.07, 0.46, { light: 0.85 }); for (let i = 1; i < 12; i++) m.line(at(-0.75 + i * 0.125, 0.075, -0.2), at(-0.75 + i * 0.125, 0.075, 0.2), 0.35); for (let i = 0; i < 4; i++) m.line(at(-0.72, 0.075, -0.2 + i * 0.133), at(0.72, 0.075, -0.2 + i * 0.133), 0.4);
      for (let i = 0; i < min(4, 1 + files); i++) { const x = [-0.4, 0.42, -0.1, 0.55][i], y = [0.72, 0.92, 1.12, 0.6][i], z = 0.1 + i * 0.16; block(m, x, y, z, 0.7 - i * 0.07, 0.46 - i * 0.03, 0.03, { light: 0.9 }), m.line([x - 0.33 + i * 0.03, y + 0.36, z + 0.02], [x + 0.33 - i * 0.03, y + 0.36, z + 0.02], 0.7), m.lamp(x - 0.28 + i * 0.03, y + 0.41, z + 0.02, 1.1, 1); }
    },
    book(m, files) { // books that stand in a bow
      const n = amount(files, 7, 15);
      for (let i = 0; i < n; i++) { const a = mix(-1.15, 1.15, (i + 0.5) / n) + Math.PI / 2, h = 1 + rnd(i) * 0.65, w = 0.1 + rnd(i + 4) * 0.075, x = cos(a) * 1.05, z = 0.5 - sin(a) * 1.05 + 0.2, at = block(m, x, 0.1, z, w, h, 0.7, { light: 0.9, turn: a - Math.PI / 2 }); for (const y of [0.16, 0.24, h - 0.2]) m.line(at(-w / 2, y, 0.352), at(w / 2, y, 0.352), 0.9), m.line(at(-w / 2, y, -0.352), at(w / 2, y, -0.352), 0.5); m.lamp(...at(0, h * 0.55, 0.355), 1.2, 1); }
      for (const s of [-1, 1]) for (let i = 0; i < 5; i++) { const y = 0.1 + i * 0.022; m.line([0, y - 0.02, 0.62], [s * 0.4, y + 0.09, 0.62], 0.6), m.line([s * 0.4, y + 0.09, 0.62], [s * 0.72, y, 0.62], 0.6), i === 4 && (m.line([0, y - 0.02, 0.62], [0, y - 0.02, 1.2], 1), m.line([s * 0.72, y, 0.62], [s * 0.72, y, 1.2], 1), m.line([0, y - 0.02, 1.2], [s * 0.4, y + 0.09, 1.2], 1), m.line([s * 0.4, y + 0.09, 1.2], [s * 0.72, y, 1.2], 1)); }
    },
    code(m, files) { // layers of chips, joined through and through, with lights at work
      const n = amount(files, 3, 6);
      for (let i = 0; i < n; i++) {
        const w = 1.5 - i * 0.13, y = 0.12 + i * (1.6 / n), at = block(m, 0, y, 0, w, 0.12, w, { light: 1, turn: i * 0.12, lamps_: 14 });
        for (let k = 0; k < 9; k++) for (const s of [-1, 1]) { const u = -w * 0.42 + k * w * 0.105; m.line(at(u, 0.06, s * w * 0.5), at(u, 0.0, s * w * 0.6), 0.6), m.line(at(s * w * 0.5, 0.06, u), at(s * w * 0.6, 0.0, u), 0.6); }
        block(m, 0, y + 0.12, 0, w * 0.42, 0.06, w * 0.42, { light: 0.9, turn: i * 0.12 });
        for (let k = 0; k < 8; k++) { const u = -w * 0.38 + k * w * 0.108, v = w * (0.24 + 0.2 * rnd(k + i * 9)); m.line(at(u, 0.125, w * 0.21), at(u, 0.125, v), 0.55), m.line(at(u, 0.125, -w * 0.21), at(u, 0.125, -v), 0.55), m.lamp(...at(u, 0.13, v), 1.1, 0.9); }
      }
      for (const [x, z] of [[-0.42, -0.42], [0.42, -0.42], [0.42, 0.42], [-0.42, 0.42]]) m.line([x, 0, z], [x, 1.9, z], 0.75), m.lamp(x, 1.9, z, 1.8, 1);
    },
    build(m, files) { // something that is being put together: blocks in a frame, and blocks on their way
      block(m, 0, 0.02, 0, 1.9, 0.04, 1.9, { light: 0.9, glass: false }); // on its plan
      for (let i = 1; i < 10; i++) m.line([-0.95 + i * 0.19, 0.065, -0.95], [-0.95 + i * 0.19, 0.065, 0.95], 0.22), m.line([-0.95, 0.065, -0.95 + i * 0.19], [0.95, 0.065, -0.95 + i * 0.19], 0.22);
      const g = 0.42, done_ = amount(files, 8, 20), z0 = 0.08;
      let n = 0;
      for (let y = 0; y < 3; y++) for (let z = -1; z < 2; z++) for (let x = -1; x < 2; x++) if (n++ < done_ && !(y && rnd(n * 3) > 0.72)) block(m, x * g, z0 + y * g, z * g, g * 0.9, g * 0.9, g * 0.9, { light: 0.8, lamps_: n % 3 ? 0 : 2 });
      for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) m.line([x * 0.68, 0.06, z * 0.68], [x * 0.68, 1.9, z * 0.68], 0.95), m.lamp(x * 0.68, 1.9, z * 0.68, 1.6, 1);
      for (const y of [0.66, 1.28, 1.9]) for (let i = 0; i < 4; i++) { const p = [[-1, -1], [1, -1], [1, 1], [-1, 1]], a = p[i], b = p[(i + 1) % 4]; m.line([a[0] * 0.68, y, a[1] * 0.68], [b[0] * 0.68, y, b[1] * 0.68], y > 1.8 ? 0.95 : 0.45); }
      for (const [x, y, z, t] of [[0.1, 1.5, 0.05, 0.5], [-0.98, 0.9, 0.35, 0.3], [0.98, 1.25, 0.3, 0.8]]) { block(m, x, y, z, 0.34, 0.34, 0.34, { light: 1.2, turn: t }); m.line([x, y, z], [x * 0.4, y - 0.42, z * 0.4], 0.5); }
    },
    apps(m, files) { // keys of glass at different heights, one for every program
      const n = 3;
      block(m, 0, 0.02, 0, 1.9, 0.07, 1.9, { light: 0.8 });
      for (let x = 0; x < n; x++) for (let z = 0; z < n; z++) {
        const i = x * n + z, h = 0.16 + rnd(i + 3) * 0.55 + (n - 1 - z) * 0.24, px = (x - 1) * 0.6, pz = (z - 1) * 0.6, at = block(m, px, 0.1, pz, 0.48, h, 0.48, { light: 1, floors: 3 }), y = h + 0.01;
        if (i % 4 === 0) loop(m, 0.13, 0.1 + y, 1.1, { x: px, z: pz, n: 16 });
        else if (i % 4 === 1) for (const [a, b] of [[-0.12, 0], [0, -0.12]]) m.line(at(a, y, b), at(-a, y, -b), 1.2);
        else if (i % 4 === 2) { const t = [at(-0.09, y, -0.12), at(0.13, y, 0), at(-0.09, y, 0.12)]; t.forEach((p, k) => m.line(p, t[(k + 1) % 3], 1.2)); }
        else for (let k = -1; k < 2; k++) m.line(at(-0.12, y, k * 0.08), at(0.12, y, k * 0.08), 1.1);
        m.lamp(px + 0.2, 0.1 + y, pz + 0.2, 1.1, 1);
      }
    },
    folder(m, files) { // an open chest of glass with files standing in it
      const h = 0.72; block(m, 0, 0.06, 0, 1.6, h, 1.15, { light: 1, floors: 3 }), block(m, 0, 0.02, 0, 1.72, 0.05, 1.27, { light: 0.6, glass: false });
      const n = amount(files, 4, 11);
      for (let i = 0; i < n; i++) { const z = -0.48 + (i / max(1, n - 1)) * 0.96, up = 0.95 + rnd(i) * 0.42, tab = -0.55 + (i % 4) * 0.36, l = 0.85, p = [[-0.7, 0.12, z], [0.7, 0.12, z], [0.7, up, z], [tab + 0.3, up, z], [tab + 0.26, up + 0.1, z], [tab + 0.04, up + 0.1, z], [tab, up, z], [-0.7, up, z]]; p.forEach((a, k) => m.line(a, p[(k + 1) % 8], l * (k ? 1 : 0.4))), m.face(p[0], p[1], p[2]), m.face(p[0], p[2], p[7]), i % 2 && m.lamp(tab + 0.15, up + 0.05, z, 1.2, 1); }
    },
  };
  const kindOf = (name) => [[/download|ডাউনলোড/i, "inlet"], [/book|বই/i, "book"], [/document|paper|note|ডকুমেন্ট/i, "papers"], [/music|audio|song|sound|গান/i, "notes"], [/picture|photo|image|screenshot|ছবি/i, "pictures"], [/video|movie|film|ভিডিও/i, "film"], [/desktop|ডেস্কটপ/i, "screen"], [/project|প্রজেক্ট/i, "build"], [/application|^apps?$/i, "apps"], [/develop|code|src|git|work/i, "code"]].find(([rule]) => rule.test(name))?.[1] || "folder";

  // ── Where everything stands ───────────────────────────────────────────
  const where = new Map(); // "Documents/Jinn" → { x, z, h, id }
  let tops = [], grow = new Float32Array(MOST).fill(0), tint = new Float32Array(MOST * 4), tintTo = new Float32Array(MOST * 4), mesh = null, dirty = true;
  const places = new Float32Array(MOST * 4), opens = new Float32Array(MOST * 2);
  const large = (files) => 0.128 + 0.007 * Math.log2(1 + files); // half as wide as it stands there
  /** folders: [{ name, files, folders: [{ name, files }] }] */
  function build(folders) {
    where.clear();
    tops = folders.slice(0, MOST - 1).sort((a, b) => a.name.localeCompare(b.name));
    // Scattered like islands, not in a ring. Each has its own spot from its name, so it is found again
    // there tomorrow; then they push each other away until there is water between all of them.
    const seed = (name, k) => { let h = 2166136261 ^ k; for (const c of name) h = Math.imul(h ^ c.codePointAt(0), 16777619); return ((h >>> 0) % 9973) / 9973; };
    const spots = tops.map((f, i) => { const a = ((i + 0.5 + (seed(f.name, 1) - 0.5) * 0.7) / tops.length) * TAU, far = 0.92 + 0.7 * ((i * 0.618 + seed(f.name, 2) * 0.35) % 1); return [cos(a) * far, sin(a) * far]; });
    for (let round = 0; round < 160; round++) spots.forEach((p, i) => {
      for (let j = 0; j < spots.length; j++) if (j !== i) { const q = spots[j], dx = p[0] - q[0], dz = p[1] - q[1], d = hypot(dx, dz) || 0.01, need = 0.88; if (d < need) (p[0] += (dx / d) * (need - d) * 0.3), (p[1] += (dz / d) * (need - d) * 0.3); }
      const far = hypot(...p) || 0.01, k = far < 0.88 ? 0.88 / far : far > 1.62 ? 1.62 / far : 1; // room in the middle for Jinn, and nothing over the edge
      (p[0] *= k), (p[1] *= k);
    });
    tops.forEach((f, i) => {
      const [px, pz] = spots[i], far = hypot(px, pz), turn = Math.atan2(pz, px), all = f.files + f.folders.reduce((s, d) => s + d.files, 0);
      f.all = all;
      where.set(f.name, { x: px, z: pz, s: large(all), h: 0.06 + 1.95 * large(all), id: i + 1, turn });
      f.folders.slice(0, 20).forEach((d, n) => {
        const around = (n / min(20, f.folders.length)) * TAU + 0.4, r = 0.2 + 0.03 * (n % 2);
        where.set(`${f.name}/${d.name}`, { x: cos(turn) * far + cos(around) * r, z: sin(turn) * far + sin(around) * r, h: 0.03 + 0.005 * Math.log2(1 + d.files), id: i + 1, sub: true });
      });
    });
    dirty = true;
  }
  function make() {
    (lines = []), (lamps = []), (walls = []);
    const ground = part(0, 1);
    tops.forEach((f) => {
      const p = where.get(f.name), a = cos(p.turn), b = sin(p.turn), far = hypot(p.x, p.z);
      KINDS[kindOf(f.name)](part(p.id, p.s), f.all), places.set([p.x, p.z, 0.05 + 1.95 * p.s, /inlet|papers|code|notes/.test(kindOf(f.name)) ? 1 : 0], p.id * 4);
      for (const [name, one] of where) if (one.sub && name.startsWith(`${f.name}/`)) ground.line([one.x, 0, one.z], [one.x, one.h, one.z], 0.7), ground.lamp(one.x, one.h, one.z, 1.3, 1); // what lies inside
      for (const [r, l] of [[0.17, 0.85], [0.2, 0.3]]) for (let i = 0; i < 48; i++) ground.line([p.x + cos((i / 48) * TAU) * r, 0, p.z + sin((i / 48) * TAU) * r], [p.x + cos(((i + 1) / 48) * TAU) * r, 0, p.z + sin(((i + 1) / 48) * TAU) * r], l);
      for (let i = 0; i < 12; i++) { const x = mix(0.27, far - 0.22, i / 12), y = mix(0.27, far - 0.22, (i + 0.55) / 12); ground.line([a * x, 0, b * x], [a * y, 0, b * y], 0.35); } // the way from the core to it
    });
    for (let i = 0; i < 150; i++) i % 5 && ground.line([cos((i / 150) * TAU) * 2.2, 0, sin((i / 150) * TAU) * 2.2], [cos(((i + 1) / 150) * TAU) * 2.2, 0, sin(((i + 1) / 150) * TAU) * 2.2], 0.4); // the edge of the computer
    const load = (data, parts) => {
      const array = gl.createVertexArray();
      gl.bindVertexArray(array), gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()), gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
      const size = parts.reduce((a, b) => a + b);
      let at = 0;
      parts.forEach((n, i) => (gl.enableVertexAttribArray(i), gl.vertexAttribPointer(i, n, gl.FLOAT, false, size * 4, at * 4), (at += n)));
      gl.bindVertexArray(null);
      return { array, count: data.length / size };
    };
    // Beyond the edge: the ways of the net, straight and with one bend, as on a circuit board.
    for (let i = 0; i < 54; i++) {
      const a = (i / 54) * TAU + rnd(i) * 0.05, r0 = 2.26 + rnd(i + 9) * 0.1, r1 = r0 + 0.5 + rnd(i + 3) * 1.3, r2 = r1 + 0.8 + rnd(i + 5) * 2.6, b = a + (rnd(i + 7) - 0.5) * 0.34, p = [cos(a) * r0, 0, sin(a) * r0], q = [cos(a) * r1, 0, sin(a) * r1], e = [cos(b) * (r1 + 0.35), 0, sin(b) * (r1 + 0.35)], z = [cos(b) * r2, 0, sin(b) * r2], l = 0.28 + rnd(i + 2) * 0.35;
      ground.line(p, q, l), ground.line(q, e, l), ground.line(e, z, l * 0.8), ground.lamp(...z, 1.2, 0.5), ground.lamp(...p, 0.9, 0.6);
    }
    mesh = { lines: load(lines, [3, 1, 1]), lamps: load(lamps, [3, 1, 1, 1]), walls: load(walls, [3, 1]) };
    lines = lamps = walls = null;
    dirty = false;
  }
  // ── The eye ───────────────────────────────────────────────────────────
  const VIEWS = { // how high it stands, how far away, where the middle of the city is on the screen, how strong it is
    room: { up: 0.2, far: 4.6, low: 0.84, show: 0.62 }, work: { up: 0.34, far: 5.0, low: 0.84, show: 0.85 }, table: { up: 0.6, far: 4.45, low: 0.52, show: 1 }, cards: { up: 0.44, far: 5.2, low: 0.86, show: 0.7 }, mind: { up: 0.5, far: 4.4, low: 0.9, show: 0 }, bench: { up: 0.5, far: 4.4, low: 0.9, show: 0 },
  };
  const eye = { fx: 0, fz: 0, up: 0.12, far: 5, low: 0.9, show: 0, turn: 0.5, turnTo: 0.5, spin: 0, near: 1, nearTo: 1, held: false, lift: 0, liftTo: 0, px: 0, pz: 0, toX: 0, toZ: 0, round: false, lock: false };
  // Jinn, while it works from below: where it is under the surface, and where it goes.
  const J = { x: 0, z: 0, vx: 0, vz: 0, to: null, power: 0, level: 0, color: [0.49, 0.85, 1] };
  let live = 0.2, liveTo = 0.2, entered = 0, behind = [0, 0];
  function swim(dt) {
    let x = 0, z = 0;
    if (J.to && where.has(J.to)) { const p = where.get(J.to), long = hypot(p.x, p.z), k = max(0.3, (long - 0.3) / long), t = clock * 1.1; (x = p.x * k + cos(t) * 0.05), (z = p.z * k + sin(t) * 0.05); }
    else if (live > 0.5) (x = cos(clock * 0.55) * 0.3), (z = sin(clock * 0.83) * 0.3);
    const pull = 3.4;
    J.vx += ((x - J.x) * pull * pull - 2 * pull * J.vx) * dt, J.vz += ((z - J.z) * pull * pull - 2 * pull * J.vz) * dt;
    J.x += J.vx * dt, J.z += J.vz * dt;
  }
  let upFor = 0, view = "room", vp = null, stand = [0, 0, 0], box_ = null, clock = 0, waves = [], alerts = new Map(), movers = [], load = 20, sky = null, ground = null, wire = null, spot = null, face = null;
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
    box_ = [W, H];
  }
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
      // A folder comes in layers, from below up, each turning into its place. Entered, the same layers part
      // and let him in. While Jinn works they sway a little; while he works himself they stand still.
      float there = 1.0;
      vec3 stand(vec3 p, int i) {
        if (i == 0) return p;
        float n = clamp(p.y / uPlace[i].z, 0.0, 1.0), lay = floor(n * 11.0 + 0.001), own = fract(sin(lay * 12.99 + float(i) * 4.1) * 437.5), way = own > 0.5 ? 1.0 : -1.0, o = uOpen[i].x;
        float k = clamp(uGrow[i] * 2.0 - n, 0.0, 1.0); k = k * k * (3.0 - 2.0 * k);
        p.xz *= 1.0 + (1.0 - k) * (0.5 + own) + o * (0.7 + 1.1 * own);
        p.y += (1.0 - k) * 0.20 * (0.3 + own) + o * (n * 0.42) + uLive * 0.013 * sin(uTime * 1.4 - n * 4.0 + float(i) * 1.7);
        float t = 0.26 * sin(float(i) * 1.9) + uLive * (0.30 * sin(uTime * 0.5 + float(i) * 1.9) + uPlace[i].w * 0.13 * sin(uTime * 1.7 - n * 5.0)) + way * ((1.0 - k) * (0.8 + 1.4 * own) + o * (0.35 + 0.8 * own)), c = cos(t), s = sin(t);
        p.xz = vec2(p.x * c + p.z * s, p.z * c - p.x * s);
        there = k * uOpen[i].y * (1.0 - 0.55 * o);
        return vec3(uPlace[i].x + p.x * uFace.x + p.z * uFace.y, p.y, uPlace[i].y - p.x * uFace.y + p.z * uFace.x);
      }`;
    const at_ = (p) => Object.fromEntries(["uVP", "uModel", "uGrow", "uTint", "uWave", "uWaveC", "uShow", "uUnit", "uTime", "uEye", "uRes", "uSky", "uMood", "uHeight", "uColor", "uPlace", "uFace", "uOpen", "uLive", "uJ", "uJd", "uJc", "uFlip"].map((n) => [n, gl.getUniformLocation(p, n)]));
    const make_ = (v, f) => { const p = g.program(v, f); return { p, at: at_(p) }; };
    wire = make_(`${COMMON} layout(location=0) in vec3 p; layout(location=1) in float id; layout(location=2) in float b; uniform vec4 uColor; uniform float uFlip; out vec4 v;
      void main() { int i = int(id + 0.5); vec3 q = stand(p, i); vec4 w = uModel * vec4(q, 1.0); float deep = w.y; if (uFlip > 0.5) { w.x += 0.006 * sin(w.y * 46.0 + uTime * 1.6) * min(1.0, w.y * 6.0); w.y = -w.y * 0.92; } float far = distance(w.xyz, uEye), d = length(w.xz);
        vec3 c = i == 0 ? vec3(0.22, 0.46, 0.70) : mix(vec3(0.34, 0.58, 0.84), vec3(0.86, 0.95, 1.0), clamp(w.y * 3.2, 0.0, 1.0)); c = mix(c, uTint[i].rgb, uTint[i].a); c = mix(c, uColor.rgb, uColor.a);
        float s = ring(d, c); float a = b * (i == 0 ? 0.6 * smoothstep(0.0, 0.3, uGrow[0] * 4.0 - d) : 0.85 + 0.6 * clamp(w.y * 3.0, 0.0, 1.0) + uTint[i].a * 0.55 + uColor.a * 0.4) + s * (0.25 + b) * 0.8;
        if (uFlip > 0.5) a *= (i == 0 ? 0.0 : 0.34) * exp(-deep * 5.5); v = vec4(c, a * there * uShow * exp(-max(0.0, far - 4.2) * 0.4)); gl_Position = uVP * w; }`,
      `in vec4 v; out vec4 o; void main() { o = vec4(v.rgb * v.a, 0.0); }`);
    face = make_(`${COMMON} layout(location=0) in vec3 p; layout(location=1) in float id; out vec4 v;
      void main() { int i = int(id + 0.5); vec3 q = stand(p, i); float far = distance(q, uEye); vec3 c = mix(vec3(0.05, 0.14, 0.28), vec3(0.20, 0.42, 0.62), clamp(q.y * 3.0, 0.0, 1.0)); c = mix(c, uTint[i].rgb, uTint[i].a * 0.8);
        v = vec4(c, (0.10 + 0.16 * clamp(q.y * 2.0, 0.0, 1.0) + uTint[i].a * 0.14) * there * uShow * exp(-max(0.0, far - 4.2) * 0.4)); gl_Position = uVP * vec4(q, 1.0); }`,
      `in vec4 v; out vec4 o; void main() { o = vec4(v.rgb * v.a, v.a * 0.5); }`);
    spot = make_(`${COMMON} layout(location=0) in vec3 p; layout(location=1) in float id; layout(location=2) in float k; layout(location=3) in float b; out vec4 v;
      void main() { int i = int(id + 0.5); vec3 q = stand(p, i); float far = distance(q, uEye), d = length(q.xz); vec3 c = i == 0 ? vec3(0.30, 0.72, 1.0) : vec3(0.98, 0.93, 0.80);
        c = mix(c, uTint[i].rgb, uTint[i].a * 0.7); float s = ring(d, c); float blink = 0.72 + 0.28 * sin(uTime * (0.4 + fract(q.x * 91.0)) + q.z * 70.0);
        v = vec4(c, (b * blink + s * 0.8) * (i == 0 ? smoothstep(0.0, 0.3, uGrow[0] * 4.0 - d) : there) * uShow * exp(-max(0.0, far - 4.4) * 0.4)); gl_Position = uVP * vec4(q, 1.0); gl_PointSize = clamp(12.0 * k * uUnit / far, 1.0, 9.0); }`,
      `in vec4 v; out vec4 o; void main() { float d = length(gl_PointCoord - 0.5); if (d > 0.5) discard; o = vec4(v.rgb * v.a * (1.0 - d * 1.5), 0.0); }`);
    sky = make_(`void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`,
      `uniform vec2 uRes, uSky; uniform vec4 uMood; uniform float uTime, uShow; out vec4 o;
      void main() { vec2 p = gl_FragCoord.xy / uRes; float up = p.y - uSky.y; vec3 c = mix(vec3(0.006, 0.017, 0.034), vec3(0.003, 0.007, 0.016), smoothstep(0.0, 0.7, up));
        float band = exp(-abs(up) * (up > 0.0 ? 7.5 : 11.0)) * (0.35 + 0.65 * exp(-pow((p.x - uSky.x) * 1.7, 2.0))); c += band * mix(vec3(0.018, 0.115, 0.205), uMood.rgb * 0.34, uMood.a) * (0.45 + 0.55 * uShow);
        c += exp(-pow(up * 260.0, 2.0)) * vec3(0.05, 0.17, 0.24) * 0.5 * exp(-pow((p.x - uSky.x) * 2.4, 2.0)) * uShow;
        c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 220.0; o = vec4(c, 1.0); }`);
    ground = make_(`${COMMON} out vec2 q; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0; q = p * 11.0; gl_Position = uVP * vec4(q.x, 0.0, q.y, 1.0); }`,
      `${COMMON} in vec2 q; uniform vec4 uJ; uniform vec2 uJd; uniform vec3 uJc; out vec4 o;
      // Water at night. Three long waves, the rings of a search and of Jinn's voice, and the wake it draws
      // under the surface tilt it; what is seen is the light of the horizon and of Jinn on the slopes.
      vec2 slope(vec2 dir, float len, float speed, float high) { float k = 6.2831853 / len; return dir * k * high * cos(dot(q, dir) * k + uTime * speed); }
      void main() { float d = length(q), far = distance(vec3(q.x, 0.0, q.y), uEye), calm_ = 1.0 / (1.0 + far * far * 0.10);
        vec2 g = slope(vec2(0.83, 0.55), 0.62, 0.55, 0.0050) + slope(vec2(-0.42, 0.91), 0.41, -0.62, 0.0034) + slope(vec2(0.97, -0.26), 0.23, 0.95, 0.0013) + slope(vec2(0.31, 0.95), 0.137, 1.3, 0.0006);
        vec2 rel = q - uJ.xy; float dj = length(rel) + 1e-4, sp = length(uJd); vec2 dir = uJd / max(sp, 1e-4); float al = max(0.0, -dot(rel, dir)), ac = abs(rel.x * dir.y - rel.y * dir.x), fast = min(1.0, sp * 2.2);
        float rings = uJ.z * (0.10 + 0.55 * uJ.w) * exp(-dj * 4.2); g += rel / dj * rings * cos(dj * 46.0 - uTime * 5.0);
        float arms = al > 0.0 ? fast * uJ.z * exp(-al * 1.6) * exp(-pow((ac - al * 0.34) * 12.0, 2.0)) : 0.0, inner = al > 0.0 ? fast * uJ.z * exp(-al * 1.9) * smoothstep(al * 0.34 + 0.02, 0.0, ac) : 0.0;
        g += dir * inner * 0.28 * cos(al * 50.0 - uTime * 7.5) + vec2(-dir.y, dir.x) * arms * 0.3;
        vec3 c = vec3(0.10, 0.44, 0.78); float s = ring(d, c); g += q / max(d, 0.01) * s * 0.22;
        vec3 n = normalize(vec3(-g.x * calm_, 1.0, -g.y * calm_)), v = normalize(uEye - vec3(q.x, 0.0, q.y)), r = reflect(-v, n);
        float glance = pow(1.0 - max(0.0, dot(n, v)), 3.0), sky_ = exp(-abs(r.y) * 5.0);
        vec3 o_ = vec3(0.10, 0.34, 0.60) * sky_ * (0.10 + 0.85 * glance);                                            // the horizon on the water
        float shine = pow(max(0.0, dot(n, normalize(v + normalize(vec3(-uEye.x, 0.55, -uEye.z))))), 260.0); o_ += vec3(0.55, 0.80, 1.0) * shine * 0.55;  // glints
        vec3 under = uJc * uJ.z * (exp(-dj * dj * 30.0) * 0.85 + exp(-dj * 3.6) * 0.30 + arms * 0.55 + inner * 0.20);     // Jinn's light below, and its wake
        under *= 0.75 + 0.5 * clamp(dot(g, rel / dj) * 3.0 + 0.5, 0.0, 1.0);
        o_ += under + c * s * 0.24 + vec3(0.02, 0.09, 0.17) * exp(-d * 0.9);
        o = vec4(o_ * uShow * exp(-max(0.0, far - 4.2) * 0.28), 0.0); }`);
  }

  // ── The gate to the internet ──────────────────────────────────────────
  // It stands at the edge, on the side of Downloads, and is closed as long as nothing passes.
  let gateOpen = 0, gateTo = 0, gateColor = CYAN;
  const gatePlace = () => { const p = [...where.entries()].find(([name]) => kindOf(name) === "inlet" && !name.includes("/"))?.[1], a = p ? p.turn : 0.6; return { a, x: cos(a) * 2.18, z: sin(a) * 2.18 }; };
  const gateAt = () => { const p = gatePlace(); return at(p.x, 0.27, p.z); };
  function drawGate(dt) {
    gateOpen += (gateTo - gateOpen) * (1 - Math.exp(-dt * 5)), (gateTo = max(0, gateTo - dt * 1.6));
    const other = gateOpen < 0.05 && window.jinn.flow?.busy, a = max(gateOpen, view === "table" && !other ? 0.62 : 0.3) * eye.show * grow[0], p = gatePlace(), sx = -sin(p.a), sz = cos(p.a);
    if (a < 0.03) return;
    for (const [r, k, wide] of [[0.27, 1, 2.6], [0.225, -1.7, 1.4], [0.175, 2.6, 1.4]]) {
      const parts = r > 0.25 ? 1 : 5, points = (from, to) => { const out = []; for (let i = 0; i <= 12; i++) { const t = mix(from, to, i / 12) + clock * k * 0.4 * (0.45 + 1.6 * gateOpen), q = r * (0.72 + 0.28 * gateOpen); out.push(at(p.x + sx * cos(t) * q, 0.27 + sin(t) * q, p.z + sz * cos(t) * q)); } return out; };
      if (parts === 1) for (let i = 0; i < 4; i++) g.line(points((i / 4) * TAU, ((i + 1) / 4) * TAU), gateColor, wide, a);
      else for (let i = 0; i < parts; i++) g.line(points((i / parts) * TAU, ((i + 0.6) / parts) * TAU), gateColor, wide, a * 0.8);
    }
    const c = gateAt(), foot = at(p.x, 0, p.z);
    if (!c[2]) return;
    g.fade([foot[0], foot[1]], at(p.x, 0.27 - 0.27 * (0.72 + 0.28 * gateOpen), p.z), gateColor, 1.6, a, a), g.glow(c[0], c[1], 90 * c[2] * gateOpen, gateColor, 0.6 * gateOpen);
    if (view === "table" && !other) g.say("gate", "Internet", c[0], at(p.x, 0.6, p.z)[1] - 8, { size: 14, bold: 600, alpha: eye.show * (0.55 + 0.45 * gateOpen), kind: "glass" });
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
        const p = gatePlace(), k = m.out ? m.t : 1 - m.t, x = mix(J.x, p.x, k), z = mix(J.z, p.z, k), q = at(x, 0.02 + 0.25 * k * k, z), see = sin(clamp(m.t) * PI) * a;
        g.glow(q[0], q[1], 13 * q[2], m.out ? WHITE : CYAN, 0.8 * see), g.dot(q[0], q[1], 1.9 * q[2], "#ffffff", see);
        return m.t < 1;
      }
      return false;
    });
    if (net.on && a_() > 0.05) {
      gateTo = max(gateTo, 0.75), net.wait -= dt;
      if (net.wait < 0) (net.wait = net.in ? 0.09 : 0.2), movers.push({ kind: "net", out: !net.in, t: 0, long: 0.95 });
    }
  }
  const net = { on: false, in: false, wait: 0 }, a_ = () => eye.show * grow[0];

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
    for (let i = 0; i < MOST; i++) { tint[i * 4 + 3] += (tintTo[i * 4 + 3] - tint[i * 4 + 3]) * (1 - Math.exp(-dt * (tintTo[i * 4 + 3] > tint[i * 4 + 3] ? 12 : 1.3))); const to = up && mesh && i <= tops.length ? 1 : 0; grow[i] += (to - grow[i]) * (calm ? 1 : clamp(dt * (to ? 5.5 : 7)) * (!to || upFor > i * 0.055 ? 1 : 0)); }
    upFor = up ? upFor + dt : 0;
    waves = waves.filter((w) => (w.r += dt * 1.5) < 5);
    const horizon = at(behind[0], 0, behind[1]);
    gl.disable(gl.BLEND), gl.disable(gl.DEPTH_TEST), gl.bindVertexArray(empty);
    gl.useProgram(sky.p), gl.uniform2f(sky.at.uRes, width, height), gl.uniform2f(sky.at.uSky, horizon[0] / box_[0], 1 - horizon[1] / box_[1]), gl.uniform4fv(sky.at.uMood, mood), gl.uniform1f(sky.at.uShow, eye.show);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (eye.show < 0.02) return moving(dt);
    gl.enable(gl.BLEND), gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const wv = new Float32Array(12), wc = new Float32Array(12);
    waves.forEach((w, i) => (wv.set([w.r, w.strong * clamp((4.4 - w.r) / 3.0), 0, 0], i * 4), wc.set([...w.color, 1], i * 4)));
    const use = ({ p, at: u }) => { gl.useProgram(p), gl.uniformMatrix4fv(u.uVP, false, vp), u.uModel && gl.uniformMatrix4fv(u.uModel, false, unity), u.uGrow && gl.uniform1fv(u.uGrow, grow), u.uPlace && gl.uniform4fv(u.uPlace, places), u.uOpen && gl.uniform2fv(u.uOpen, opens), u.uLive && gl.uniform1f(u.uLive, live), u.uJ && gl.uniform4f(u.uJ, J.x, J.z, J.power, J.level), u.uJd && gl.uniform2f(u.uJd, J.vx, J.vz), u.uJc && gl.uniform3fv(u.uJc, J.color), u.uFace && gl.uniform2f(u.uFace, cos(eye.turn), sin(eye.turn)), u.uTint && gl.uniform4fv(u.uTint, tint), u.uWave && gl.uniform4fv(u.uWave, wv), u.uWaveC && gl.uniform4fv(u.uWaveC, wc), gl.uniform1f(u.uShow, eye.show), u.uUnit && gl.uniform1f(u.uUnit, unit), u.uTime && gl.uniform1f(u.uTime, clock), u.uEye && gl.uniform3fv(u.uEye, stand), u.uColor && gl.uniform4f(u.uColor, 0, 0, 0, 0); return u; };
    use(ground), gl.bindVertexArray(empty), gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    if (!mesh) return;
    { const u = use(wire); gl.uniform1f(u.uFlip, 1), gl.bindVertexArray(mesh.lines.array), gl.drawArrays(gl.LINES, 0, mesh.lines.count), gl.uniform1f(u.uFlip, 0); } // what stands there is seen in the water
    use(face), gl.bindVertexArray(mesh.walls.array), gl.drawArrays(gl.TRIANGLES, 0, mesh.walls.count);
    use(wire);
    gl.bindVertexArray(mesh.lines.array), gl.drawArrays(gl.LINES, 0, mesh.lines.count);
    moving(dt), drawGate(dt);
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

  window.jinn.city = {
    build, draw, at, head, foot, wave,
    gate: gateAt,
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
    jinnAt: (y = 0) => at(J.x, y, J.z),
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
    alert(name, color = RED) { color ? alerts.set(name, color) : alerts.delete(name); },
    busy: (percent) => (load = percent || 0),
  };
})();
