/* Jinn's body: rings round the core, like the dial of an instrument that is alive. Each ring hangs by itself:
   while he speaks, or while Jinn works, every one turns over its own axis, in a direction and at a pace that
   changes by chance, as in a gyroscope. At rest they come back into one plane, one after the other. Nothing on it is
   decoration: the outer ring is the time, then battery, memory and processor, then what it knows,
   field by field, then the voice. At rest they lie in one plane and can be read. When he speaks they
   part along their axis, like the barrel of a lens through which his words go; while Jinn works the
   opened barrel turns; when it speaks they breathe with its voice; when it needs his yes they close. */
(() => {
  "use strict";
  const { scene } = window.jinn;
  if (!window.jinn.paint) return void (window.jinn.dial = { vitals() {}, fields() {}, asks() {} });
  // The rings fade with the ball, so every stroke of theirs goes through here.
  const pencil = window.jinn.paint;
  let seen = 1;
  const g = { ...pencil, piece: (a, b, c, d, e, f, h, i, ...more) => pencil.piece(a, b, c, d, e, f * seen, h, i * seen, ...more), glow: (x, y, q, c, a = 1) => pencil.glow(x, y, q, c, a * seen), dot: (x, y, q, c, a = 1) => pencil.dot(x, y, q, c, a * seen), line: (p, c, w, a = 1, ...more) => pencil.line(p, c, w, a * seen, ...more), way: (p, c, w, a = 1, ...more) => pencil.way(p, c, w, a * seen, ...more), fill: (p, c, a = 1) => pencil.fill(p, c, a * seen), say: (k, t, x, y, o) => pencil.say(k, t, x, y, { ...o, alpha: (o.alpha ?? 1) * seen }) };
  const ICE = "#7cd8ff", LILAC = "#a99bff", MINT = "#4fe6a0", SUN = "#ffbf5e", ROSE = "#ff5b4d", SNOW = "#fbf1dc", MIST = "#8fb4dd";
  const TAU = Math.PI * 2;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const about = { battery: null, memory: null, processor: null, fields: [], asks: false };
  window.jinn.dial = { vitals: (v) => Object.assign(about, { battery: v.battery, memory: v.memory, processor: v.processor }), knows: (fields) => (about.fields = fields), asks: (on) => (about.asks = on) };
  if (!g) return;
  let clock = 0, open = 0, loud = 0, waves = [], sinceWave = 0;
  const bars = new Float32Array(72);
  // All rings share one axis. d is where a ring sits on it, z how it is turned in itself.
  const RINGS = [1, 0.905, 0.815, 0.7, 0.6].map((r, i) => ({ r, d: 0, z: 0, vz: 0, a: 0, b: 0, va: 0, vb: 0, wa: 0, wb: 0, until: 0, slow: 5 - i * 0.6 }));
  const wander = (ring, lively) => { // a new direction, never the one of its neighbour
    const way = Math.random() * TAU, pace = lively * (0.55 + Math.random() * 0.75);
    ring.wa = Math.cos(way) * pace, ring.wb = Math.sin(way) * pace, ring.until = clock + 1.6 + Math.random() * 2.6;
  };
  const LIVELY = { idle: 0, ask: 0, error: 0, listen: 1.25, work: 1.5, hard: 2.1, speak: 0.9 };
  const axis = { x: 0, y: 0 };
  // How the axis leans (x up and down, y to the side), how far the rings part, and how fast each turns.
  const LOOKS = {
    idle: () => [0, 0, 0, [0, 0, 0.03, -0.02, 0.05]],
    listen: (t) => [0.16 + Math.sin(t * 0.5) * 0.05, Math.sin(t * 0.37) * 0.12, 0.05, [0.05, -0.08, 0.1, -0.05, 0.3]],
    work: (t) => [0.14 + Math.sin(t * 0.43) * 0.1, Math.sin(t * 0.31) * 0.2, 0.04, [0.16, -0.32, 0.4, -0.55, 0.9]],
    hard: (t) => [0.18 + Math.sin(t * 0.6) * 0.15, Math.sin(t * 0.47) * 0.25, 0.05, [0.3, -0.6, 0.75, -1, 1.6]],
    speak: (t) => [0.08 + Math.sin(t * 0.5) * 0.05, Math.sin(t * 0.4) * 0.12, 0.05, [0.03, -0.05, 0.07, 0.04, -0.2]],
    ask: () => [0, 0, 0, [0, 0, 0, 0, 0]],
    error: () => [0.25, -0.4, 0.1, [0, 0, 0, 0, 0]],
  };
  const LOOK_OF = { idle: "idle", success: "idle", wake: "listen", listen: "listen", easy: "work", normal: "work", tool: "work", hard: "hard", speak: "speak", error: "error" };

  scene.layers.push((dt) => {
    const state = document.body.dataset.orb || "idle", look = about.asks ? "ask" : LOOK_OF[state] || "idle";
    clock += dt;
    const there = 1 - scene.melted();
    if (there < 0.03) return;
    seen = there * there;
    const { x: ox, y: oy, r: whole } = scene.ball(), r = whole * (0.75 + 0.25 * there), big = Math.min(1, r / 230);
    const level = Math.max(scene.levels.mic, scene.levels.voice), soft = calm ? 1 : 1 - Math.exp(-dt * 3.6);
    loud += (level - loud) * Math.min(1, dt * (level > loud ? 24 : 8));
    open += ((look === "idle" || look === "ask" ? 0 : 1) - open) * Math.min(1, dt * 4);
    const warm = state === "listen" ? SNOW : ICE, edge = about.asks ? SUN : state === "error" ? ROSE : warm, flat = 1 - Math.min(1, open * 1.4);
    const [lean, side, part, spins] = LOOKS[look](calm ? 0 : clock);
    axis.x += (lean - axis.x) * soft;
    axis.y += (side - axis.y) * soft;
    RINGS.forEach((ring, i) => {
      const to = part * (2 - i) * (1 + loud * (state === "speak" ? 1.5 : 0.35) * Math.sin(clock * 11 - i * 0.9) * 0.4);
      ring.d += (to - ring.d) * (calm ? 1 : 1 - Math.exp(-dt * (5 - i * 0.55))); // one after the other, the outermost first
      ring.vz += (spins[i] - ring.vz) * soft;
      ring.z += ring.vz * dt * (calm ? 0 : 1);
      const lively = calm ? 0 : LIVELY[look] || 0;
      if (lively) {
        if (clock > ring.until || !ring.free) wander(ring, lively), (ring.free = true);
        const k = 1 - Math.exp(-dt * 1.7); // it leans into a new direction, it never jerks
        ring.va += (ring.wa - ring.va) * k, ring.vb += (ring.wb - ring.vb) * k;
        ring.a += ring.va * dt * (1 + loud * 0.8), ring.b += ring.vb * dt * (1 + loud * 0.8);
      } else if (ring.a || ring.b) { // home the shorter way, softly, with what it still has of its swing
        ring.free = false;
        for (const [at, v] of [["a", "va"], ["b", "vb"]]) {
          const to = Math.round(ring[at] / TAU) * TAU, pull = 2.6 + i * 0.35;
          ring[v] += ((to - ring[at]) * pull * pull - 2 * pull * ring[v]) * dt, ring[at] += ring[v] * dt;
          if (Math.abs(to - ring[at]) < 0.0015 && Math.abs(ring[v]) < 0.003) ring[at] = ring[v] = 0;
        }
      }
      ring.ca = Math.cos(ring.a), ring.sa = Math.sin(ring.a), ring.cb = Math.cos(ring.b), ring.sb = Math.sin(ring.b);
      if (look === "idle" && i < 2) ring.z += (Math.round(ring.z / TAU) * TAU - ring.z) * soft; // time and gauges come to stand upright
    });
    const cx = Math.cos(axis.x), sx = Math.sin(axis.x), cy = Math.cos(axis.y), sy = Math.sin(axis.y);
    /** A point of a ring on the screen, and whether it is behind. */
    const at = (ring, turn, far = 1, deep = 0) => {
      const a = turn + ring.z - Math.PI / 2;
      let x = Math.cos(a) * ring.r * far, y = Math.sin(a) * ring.r * far, z = ring.d + deep;
      if (ring.ca !== undefined && (ring.a || ring.b)) { // over its own axis first
        const y0 = y * ring.ca - z * ring.sa, z0 = z * ring.ca + y * ring.sa;
        (y = y0), ([x, z] = [x * ring.cb + z0 * ring.sb, z0 * ring.cb - x * ring.sb]);
      }
      const x1 = x * cy + z * sy, z1 = z * cy - x * sy, y1 = y * cx - z1 * sx, z2 = z1 * cx + y * sx, near = 3.6 / (3.6 - z2);
      return [ox + x1 * near * r, oy + y1 * near * r, z2 - ring.d * cy * cx];
    };
    const arc = (ring, from, to, color, wide, alpha, far = 1, deep = 0) => {
      const n = Math.max(2, Math.ceil(Math.abs(to - from) / 0.085)), c = g.rgb(color);
      let p = at(ring, from, far, deep);
      for (let i = 1; i <= n; i++) { const q = at(ring, from + ((to - from) * i) / n, far, deep), a = alpha * (q[2] < -0.02 ? 0.36 : 1); g.piece(p[0], p[1], q[0], q[1], c, a, c, a, wide * big); p = q; }
    };
    const ticks = (ring, count, long, color, wide, alpha, pick = null) => {
      const c = g.rgb(color);
      for (let i = 0; i < count; i++) { if (pick && !pick(i)) continue; const turn = (i / count) * TAU, p = at(ring, turn), q = at(ring, turn, 1 - (typeof long === "function" ? long(i) : long)), a = alpha * (p[2] < -0.02 ? 0.34 : 1); g.piece(p[0], p[1], q[0], q[1], c, a, c, a, wide * big); }
    };
    /** A piece of a ring with a body: from the side a band, from the front a line. */
    const band = (ring, from, to, deep, color, alpha) => {
      const n = Math.max(1, Math.ceil((to - from) / 0.16));
      for (let i = 0; i < n; i++) { const a = from + ((to - from) * i) / n, b = from + ((to - from) * (i + 1)) / n; g.fill([at(ring, a, 1, -deep / 2), at(ring, b, 1, -deep / 2), at(ring, b, 1, deep / 2), at(ring, a, 1, deep / 2)], color, alpha * 0.22); }
      arc(ring, from, to, color, 1.1, alpha * 0.8, 1, -deep / 2), arc(ring, from, to, color, 1.1, alpha * 0.8, 1, deep / 2);
    };

    const time = new Date(), sec = time.getSeconds() + time.getMilliseconds() / 1000, min = time.getMinutes() + sec / 60, hour = (time.getHours() % 12) + min / 60;
    ticks(RINGS[0], 60, 0.03, edge, 1.3, 0.42, (i) => i % 5);
    ticks(RINGS[0], 12, 0.062, edge, 2, 0.85);
    ticks(RINGS[0], 60, 0.055, SNOW, 2.4, 1, (i) => i < sec && i > sec - 3); // the second runs with a short tail
    arc(RINGS[0], 0, (min / 60) * TAU, SNOW, 2.2, 0.75, 1.028);
    { const p = at(RINGS[0], (hour / 12) * TAU, 1.028); g.dot(p[0], p[1], 4 * big, SNOW, 1); }

    [["Battery", about.battery, about.battery !== null && about.battery < 20 ? ROSE : MINT], ["Memory", about.memory, about.memory > 88 ? ROSE : ICE], ["Processor", about.processor, LILAC]].forEach(([name, value, color], i) => {
      const from = (i / 3) * TAU + 0.12, to = ((i + 1) / 3) * TAU - 0.12;
      arc(RINGS[1], from, to, MIST, 5, 0.13);
      if (open > 0.02) band(RINGS[1], from, to, 0.1 * open, value === null ? MIST : color, 0.55 * open);
      if (value === null) return;
      arc(RINGS[1], from, from + ((to - from) * value) / 100, color, 5, 0.85);
      const p = at(RINGS[1], (from + to) / 2, i === 1 ? 1.24 : 1.2);
      if (r > 170 && !(i === 1 && window.jinn.hearth)) g.say(`dial${i}`, `${name} ${value}%`, p[0], p[1], { size: 14, alpha: 0.8 * flat, color: "#c9dcf8", align: i === 0 ? "left" : i === 2 ? "right" : "center" });
    });

    const all = about.fields.reduce((sum, f) => sum + f[1], 0);
    let from = 0;
    for (const [, count, color] of about.fields) {
      const part_ = (count / all) * TAU;
      arc(RINGS[2], from + 0.022, from + part_ - 0.022, color, 2.6, 0.8);
      if (open > 0.02 && part_ > 0.12) band(RINGS[2], from + 0.022, from + part_ - 0.022, 0.06 * open, color, 0.6 * open);
      from += part_;
    }
    if (!all) arc(RINGS[2], 0, TAU, MIST, 1.4, 0.3);

    // The voice: bars go outwards for Jinn and inwards for him.
    const inward = scene.levels.mic >= scene.levels.voice, bands = scene.levels.bands;
    for (let i = 0; i < 72; i++) {
      const mirror = i < 36 ? i : 71 - i, band_ = bands ? bands[Math.min(7, Math.floor(mirror / 4.6))] : 0;
      bars[i] += (loud * (0.35 + 0.65 * band_) * (0.55 + 0.45 * Math.abs(Math.sin(i * 1.7 + clock * 9))) - bars[i]) * Math.min(1, dt * 22);
    }
    ticks(RINGS[3], 72, (i) => (inward ? 1 : -1) * (0.012 + bars[i] * 0.3), inward && loud > 0.03 ? SNOW : ICE, 2, 0.4 + loud * 0.6);

    const look_ = window.jinn.glass?.on ? window.jinn.glass.eye : null; // the light in the middle goes where it looks
    if (!look_) { const ex = ox, ey = oy, glow = r * (0.42 + loud * 0.34 + open * 0.08); g.glow(ex, ey, glow, about.asks ? SUN : { listen: SNOW, tool: MINT, hard: LILAC, error: ROSE }[state] || ICE, 0.75), g.dot(ex, ey, r * (0.022 + loud * 0.03), "#ffffff", 0.95); }
    const parts = look === "hard" ? 9 : 6;
    for (let i = 0; i < parts; i++) arc(RINGS[4], (i / parts) * TAU, ((i + 0.55) / parts) * TAU, state === "tool" ? MINT : state === "hard" ? LILAC : edge, 2, 0.25 + open * 0.55);

    sinceWave += dt;
    if (state === "speak" && scene.levels.voice > 0.22 && sinceWave > 0.24) waves.push({ t: 0, a: scene.levels.voice }), (sinceWave = 0);
    waves = waves.filter((w) => (w.t += dt / 1.1) < 1);
    for (const w of waves) { const points = []; for (let i = 0; i < 64; i++) points.push([ox + Math.cos((i / 64) * TAU) * r * (0.72 + w.t * 0.66), oy + Math.sin((i / 64) * TAU) * r * (0.72 + w.t * 0.66)]); g.line(points, ICE, 2, (1 - w.t) ** 2 * 0.6 * w.a, true); }
  });
})();
