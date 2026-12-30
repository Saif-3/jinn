/* Where a thing comes from and where it goes, over the map of his computer. The thing itself moves,
   in its own body (forms.js), and every way has its own movement, because they are not the same:
     come    from the internet: the gate at the edge opens, the pieces arrive and join over the folder
     write   made on this computer: no gate; light from Jinn writes it line by line, from the top
     change  a file that is there is lifted, and only its middle is written again
     move    lifted from one folder, set down in the other
     send    out through the gate, piece by piece
     burst   to the trash: red, and it falls apart
     read    lifted, a line of light goes over it, and what it says flows to Jinn
     open    lifted out of its folder and towards him
   Work of unknown length waits before its end: nothing here says "done" before it is done. */
(() => {
  "use strict";
  const { scene, paint: g, city, forms } = window.jinn;
  if (!g || !city) return void (window.jinn.flow = null);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const N = 13, CYAN = "#7cd8ff", GREEN = "#4fe6a0", RED = "#ff5b4d", LIGHT = "#fbf1dc";
  const clamp = (x) => Math.max(0, Math.min(1, x)), mix = (a, b, x) => a + (b - a) * x, soft = (x) => ((x = clamp(x)), x * x * (3 - 2 * x)), out = (x) => 1 - (1 - clamp(x)) ** 3;
  const rnd = (n) => ((n = Math.sin(n * 127.1 + 11.7) * 43758.5453), n - Math.floor(n));
  const OF = { download_file: "come", download_picture: "come", save_picture_on_page: "come", write_file: "write", make_page: "write", make_project: "write", create_folder: "write", edit_file: "change", move_file: "move", rename_file: "", trash_file: "burst", send_message: "send", read_file: "read", open_file: "open" };
  const bodies = new Map(); // kind → { texture, full: which of the pieces are not empty }
  function body(kind) {
    kind = forms.of(kind);
    if (bodies.has(kind)) return bodies.get(kind);
    const canvas = document.createElement("canvas"), pen = canvas.getContext("2d", { willReadFrequently: true });
    canvas.width = canvas.height = 384;
    forms.draw(kind, pen, 192, 192, 372, 1.3);
    const data = pen.getImageData(0, 0, 384, 384).data, full = [], one = 384 / N;
    for (let i = 0; i < N * N; i++) { let sum = 0; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) sum += data[(Math.floor(((i / N | 0) + (y + 0.5) / 4) * one) * 384 + Math.floor(((i % N) + (x + 0.5) / 4) * one)) * 4 + 3]; full.push(sum > 150); }
    const made = { texture: g.texture(canvas), full, color: forms.color(kind) };
    bodies.set(kind, made);
    return made;
  }
  /** All pieces in one go; how: (i, column, row) → [dx, dy, scale, alpha, light] or null. */
  const show = (b, x, y, size, alpha, how, tint = LIGHT) => {
    const one = size / N;
    g.cells(b.texture, tint, (put) => {
      for (let i = 0; i < N * N; i++) {
        if (!b.full[i]) continue;
        const c = i % N, r = (i / N) | 0, h = how ? how(i, c, r) : null;
        if (how && !h) continue;
        const [dx, dy, s, a, light] = h || [0, 0, 1, 1, 0], half = (one / 2) * s, px = x + (c + 0.5) * one - size / 2 + dx, py = y + (r + 0.5) * one - size / 2 + dy;
        put(px - half, py - half, px + half, py + half, c / N, r / N, (c + 1) / N, (r + 1) / N, a * alpha, light);
      }
    });
  };
  // A jar on the water has the colour of the place it goes to; red is kept for what goes wrong.
  const HUES = { Documents: "#8fd8ff", Downloads: "#7cd8ff", Music: "#c3a6ff", Pictures: "#ff9fc4", Videos: "#9db4ff", Desktop: "#ffd9a0" }, hue = (at) => HUES[(at || "").split("/")[0]] || CYAN;
  let flights = [], clock = 0;

  /** Where the whole thing hangs while it is made: over its folder, but free of the edges. */
  function hang(name, size) {
    const h = city.head(name), { left, right, bottom } = scene.home();
    return [Math.max(left + size * 0.7, Math.min(right - size * 0.7, h[0] || (left + right) / 2)), Math.max(size * 0.72, Math.min(bottom - size * 1.3, h[1] - size * 0.62 - 34)), h];
  }
  const arc = (a, b, x, up = 0.3) => { const m = [(a[0] + b[0]) / 2, Math.min(a[1], b[1]) - Math.hypot(b[0] - a[0], b[1] - a[1]) * up]; return [(1 - x) ** 2 * a[0] + 2 * x * (1 - x) * m[0] + x * x * b[0], (1 - x) ** 2 * a[1] + 2 * x * (1 - x) * m[1] + x * x * b[1]]; };

  function draw(f, dt) {
    f.t += dt;
    if (f.cargo) return f.over < 0 || f.t - f.over < 3.4 || city.cargo.list.some((c) => c.id === f.id); // city.js draws it
    const { mode } = f, b = body(f.kind), size = f.size, ended = f.over >= 0;
    // How far it is: it creeps while the work goes on, and only the end of the work lets it finish.
    const long = { come: 1.9, write: 1.7, change: 1.4, move: 1.3, send: 1.7, burst: 1.1, read: 1.5, open: 0.9, here: 0.8 }[mode];
    if (f.t > f.lift && f.ok) f.go = ended ? Math.min(1, f.go + dt / long) : f.go + (f.most - f.go) * (1 - Math.exp(-dt / long));
    if (f.go >= 1 && !f.full) (f.full = f.t), f.at && !["send", "burst", "open", "here"].includes(mode) && glow(mode === "move" ? f.to : f.at, GREEN);
    const away = f.full ? f.t - f.full : !f.ok ? f.t - f.over : 0;
    if (away > { burst: 0.25, send: 0.5, open: 0.55, read: 0.9 }[mode] + 0.0 || away > (f.stay || 1.5) + 0.65) return false;
    const [x, y, h] = hang(f.at, size), core = city.jinnAt(0), gate = city.gate(), p = f.go;
    const settle = away > (f.stay || 1.5) ? soft((away - (f.stay || 1.5)) / 0.6) : 0, sway = calm ? 0 : Math.sin(f.t * 1.6) * 3;
    const stands = (k, a, name = true) => { // the light under it, and its name
      const foot = city.head(k), top = y + size * 0.46;
      if (foot[2]) g.fade([foot[0], foot[1]], [x, top], b.color, 1.6, 0.8 * a, 0.25 * a), g.glow(foot[0], foot[1], 22, b.color, 0.5 * a);
      if (name && f.name) g.say(`file${f.id}`, f.name, x, y + size * 0.6, { size: 17, bold: 620, alpha: a, kind: "glass" });
    };
    const done = (a) => { // the green sign, only at the real end
      const s = out(away / 0.35), [cx, cy] = [x + size * 0.36, y - size * 0.37];
      g.glow(cx, cy, 34 * s, GREEN, 0.6 * a), g.dot(cx, cy, 13 * s, "#06301f", a), g.ring(cx, cy, 13 * s, GREEN, 2.4, a), g.line([[cx - 5.5 * s, cy], [cx - 1.5 * s, cy + 4.5 * s], [cx + 6 * s, cy - 5 * s]], "#ffffff", 2.4, a);
    };
    if (!f.ok) { // it did not work: what was there falls down
      const e = clamp(away / 0.9);
      show(b, x, y, size, (1 - e) * (mode === "come" || mode === "write" ? clamp(p * 1.4 + 0.15) : 1), (i) => [(rnd(i) - 0.5) * 90 * e, (30 + 150 * rnd(i + 9)) * e * e, 1 - e * 0.5, 1, 0.75], RED);
      return e < 1;
    }
    if (mode === "come") {
      city.open(1, CYAN);
      const s = 1 - settle * 0.85, X = mix(x, h[0], settle), Y = mix(y + sway, h[1], settle);
      show(b, X, Y, size * s, 1 - settle * 0.9, (i, c, r) => {
        const turn = ((N - 1 - r) * N + rnd(i) * N * 3.2) / (N * N + N * 2.2), k = clamp((p * 1.42 - turn) / 0.42); // from the bottom up, not in a row
        if (k <= 0) return null;
        const e = soft(k), px = X + (c + 0.5 - N / 2) * (size / N), py = Y + (r + 0.5 - N / 2) * (size / N), [ax, ay] = arc(gate, [px, py], e, 0.12 + rnd(i + 3) * 0.3);
        if (k < 1) g.glow(ax, ay, 9, i % 3 ? CYAN : b.color, 0.55);
        return [ax - px, ay - py, mix(0.5, 1, e), 1, k < 1 ? 0.85 * (1 - e) + 0.15 : 0];
      });
      if (!f.full) { g.ring(X, Y, size * 0.66, CYAN, 1.2, 0.25); const n = 40, pts = []; for (let i = 0; i <= n * p; i++) pts.push([X + Math.sin((i / n) * Math.PI * 2) * size * 0.66, Y - Math.cos((i / n) * Math.PI * 2) * size * 0.66]); g.line(pts, CYAN, 3, 0.9); }
      stands(f.at, clamp(p * 2) * (1 - settle));
      if (f.full) done(1 - settle);
    } else if (mode === "write" || mode === "change") {
      const s = 1 - settle * 0.85, X = mix(x, h[0], settle), Y = mix(y + sway, h[1], settle), from = mode === "write" ? 0 : 0.3, to = mode === "write" ? 1 : 0.72;
      const line = mix(from, to, p) * N, row = Math.floor(line), at = [X + ((line - row) - 0.5) * size * 0.8, Y + (row + 0.5 - N / 2) * (size / N)];
      show(b, X, Y, size * s, 1 - settle * 0.9, (i, c, r) => {
        const w = r + (c + 0.5) / N;
        if (w > line) return mode === "write" ? [0, 0, 1, 0.07, 0.6] : [0, 0, 1, r > to * N ? 1 : 0.35, 0];
        return [0, 0, 1, 1, w > from * N ? clamp(1 - (line - w) / 1.6) * (f.full ? 0 : 0.9) : 0];
      });
      if (!f.full) { // the pen of light
        const top = core[1] < Y ? core : core, m = [mix(top[0], at[0], 0.5), Math.min(top[1], at[1]) + Math.abs(top[1] - at[1]) * 0.35];
        g.fade(top, m, CYAN, 1.4, 0.25, 0.7), g.fade(m, at, CYAN, 1.8, 0.7, 1), g.node(at[0], at[1], 4.5, LIGHT, 1), g.glow(at[0], at[1], 46, b.color, 0.7);
        for (let i = 0; i < 5; i++) { const k = (f.t * 1.9 + rnd(i)) % 1; g.dot(at[0] + (rnd(i + (f.t * 1.9 | 0)) - 0.5) * 44 * k, at[1] + 26 * k * k, 1.6 * (1 - k), LIGHT, 1 - k); }
      }
      stands(f.at, (1 - settle) * clamp(f.t / 0.4));
      if (f.full) done(1 - settle);
    } else if (mode === "move") {
      const a = hang(f.at, size), c = hang(f.to || f.at, size), up = out(f.t / 0.45), e = soft(p), [X, Y] = p < 0.02 ? [mix(a[2][0], a[0], up), mix(a[2][1], a[1], up)] : arc(a, c, e, 0.16);
      const S = mix(0.2, 0.8, up) * (1 - settle * 0.8), tail = [];
      for (let i = 0; i <= 14; i++) tail.push(arc(a, c, Math.max(0, e - i * 0.03), 0.16));
      if (e > 0.01 && !settle) g.line(tail, b.color, 3, 0.4);
      show(b, mix(X, c[2][0], settle), mix(Y, c[2][1], settle), size * S, up * (1 - settle * 0.9), null);
      for (const [k, on] of [[f.at, 1 - e], [f.to, e]]) { const q = city.head(k); if (k && q[2]) g.fade([q[0], q[1]], [X, Y + size * S * 0.4], b.color, 1.5, 0.75 * on * up * (1 - settle), 0.2 * on), g.say(`way${k}`, k.split("/").at(-1), q[0], q[1] - 20, { size: 14, bold: 600, alpha: (0.45 + 0.55 * on) * (1 - settle), kind: "glass" }); }
      if (f.name) g.say(`file${f.id}`, f.name, X, Y + size * S * 0.64, { size: 16, bold: 620, alpha: up * (1 - settle), kind: "glass" });
    } else if (mode === "send") {
      city.open(1, LIGHT);
      const up = out(f.t / 0.5), start = f.at ? h : core, X = mix(start[0], x, up), Y = mix(start[1], y, up);
      show(b, X, Y, size * mix(0.2, 1, up), up, (i, c, r) => {
        const turn = (c + rnd(i) * 3) / (N + 3), k = clamp((p * 1.4 - turn) / 0.4), px = X + (c + 0.5 - N / 2) * (size / N), py = Y + (r + 0.5 - N / 2) * (size / N);
        if (k >= 1) return null;
        const [ax, ay] = arc([px, py], gate, k * k, 0.1 + rnd(i + 3) * 0.25);
        if (k > 0) g.glow(ax, ay, 8, b.color, 0.5);
        return [ax - px, ay - py, 1 - k * 0.55, 1, k * 0.9];
      });
      if (p < 0.25 && f.name) g.say(`file${f.id}`, f.name, X, Y + size * 0.6, { size: 17, bold: 620, alpha: up * (1 - p * 4), kind: "glass" });
    } else if (mode === "burst") {
      const up = out(f.t / 0.45), X = mix(h[0], x, up), Y = mix(h[1], y, up), e = p * p, foot = city.foot(f.at);
      show(b, X, Y, size * mix(0.2, 1, up), up * (1 - clamp((p - 0.55) / 0.45)), (i, c, r) => { const k = clamp((p * 1.5 - rnd(i) * 0.5)); return [(rnd(i) - 0.5) * 130 * k, (foot[1] - Y) * 0.9 * k * k * (0.6 + rnd(i + 5) * 0.4), 1 - k * 0.55, 1, clamp(f.t / 0.6) * 0.75]; }, RED);
      g.glow(X, Y, size * 0.8, RED, 0.28 * up * (1 - e));
      if (f.name && p < 0.6) g.say(`file${f.id}`, f.name, X, Y + size * 0.6, { size: 17, bold: 620, color: "#ffb9b1", alpha: up * (1 - p / 0.6), kind: "glass" });
    } else if (mode === "read") {
      const up = out(f.t / 0.45), gone = f.full ? soft(away / 0.8) : 0, X = mix(h[0], x, up * (1 - gone)), Y = mix(h[1], y, up * (1 - gone)), S = size * mix(0.2, 1, up * (1 - gone)), beat = f.full ? 1 : (p * 2.6) % 1, line = Y - S * 0.42 + S * 0.84 * beat;
      show(b, X, Y, S, up * (1 - gone), (i, c, r) => [0, 0, 1, 1, f.full ? 0 : 0.75 * Math.exp(-((((r + 0.5) / N - 0.08 - 0.84 * beat) * 9) ** 2))]);
      if (!f.full && up > 0.8) { g.line([[X - S * 0.42, line], [X + S * 0.42, line]], CYAN, 2.6, 0.95), g.glow(X, line, S * 0.4, CYAN, 0.3); for (let i = 0; i < 7; i++) { const k = (f.t * 0.8 + i / 7) % 1, q = arc([X + (rnd(i) - 0.5) * S * 0.7, line], core, k, 0.1); g.node(q[0], q[1], 2.6 * (1 - k * 0.4), b.color, Math.sin(k * Math.PI)); } }
      stands(f.at, up * (1 - gone));
    } else if (mode === "here") { // it stands there, and the way to it is lit
      const up = out(f.t / 0.6), a = up * (1 - settle), X = mix(h[0], x, up), Y = mix(h[1], y + sway, up), foot = city.foot(f.at), points = [];
      for (let i = 0; i <= 14; i++) points.push(city.jinnAt(0).map((v, k) => mix(v, foot[k], (i / 14) * clamp(f.t / 0.7))));
      if (f.at) g.way(points, LIGHT, 3, a, 12, 8, -f.t * 60);
      show(b, X, Y, size * mix(0.2, 1, up), a, null), g.glow(X, Y, size * 0.7, b.color, 0.2 * a), stands(f.at, a);
    } else if (mode === "open") {
      const up = out(f.t / 0.5), e = soft(p), { left, right, bottom } = scene.home(), X = mix(mix(h[0], x, up), (left + right) / 2, e), Y = mix(mix(h[1], y, up), bottom * 0.42, e), S = size * mix(mix(0.2, 1, up), 2.4, e), a = up * (1 - (f.full ? soft(away / 0.5) : 0));
      show(b, X, Y, S, a, null), g.glow(X, Y, S * 0.7, b.color, 0.25 * a);
      if (f.name) g.say(`file${f.id}`, f.name, X, Y + S * 0.56, { size: 18, bold: 620, alpha: a, kind: "glass" });
    }
    return true;
  }
  const glow = (name, color) => city.find(name) && (city.mark(name, color), setTimeout(() => city.mark(name), 900));

  scene.layers.push((dt) => {
    clock += dt;
    if (flights.length) scene.busy = true;
    flights = flights.filter((f) => draw(f, Math.min(dt, 0.05)));
  });
  window.jinn.flow = {
    here(one) {
      flights = flights.filter((f) => f.mode !== "here");
      flights.push({ id: "here", mode: "here", kind: one.kind, name: one.file, at: one.at, to: "", size: Math.max(130, Math.min(240, scene.home().bottom * 0.25)), t: 0, go: 0, lift: 0.2, most: 1, over: 0, ok: true, stay: 14 });
    },
    has: (name, one = {}) => Boolean(OF[name]) && (name === "send_message" || Boolean(one.kind)),
    begin(one) { // { id, name (of the act), kind, file, at, to }
      if (OF[one.name] === "come" || OF[one.name] === "send") {
        const goes = OF[one.name] === "send";
        flights.push({ id: one.id, mode: OF[one.name], cargo: true, kind: one.kind || "message", name: one.file || "", at: one.at || "", t: 0, over: -1, ok: true });
        return void city.cargo.start({ id: one.id, to: one.at || "", out: goes, color: goes ? LIGHT : hue(one.at), name: (one.file || "").slice(0, 34), part: goes ? 0.9 : 0.06 });
      }
      const mode = OF[one.name], tall = scene.home().bottom;
      flights.push({ id: one.id, mode, kind: one.kind || "message", name: one.file || "", at: one.at || "", to: one.to || "", size: Math.max(130, Math.min(280, tall * 0.29)), t: 0, go: 0, lift: { come: 0.35, move: 0.5, send: 0.6, burst: 0.75, read: 0.5, open: 0.45 }[mode] || 0.25, most: { come: 0.82, write: 0.86, move: 0.02, send: 0.02, burst: 0, open: 0.05 }[mode] ?? 0.8, over: -1, ok: true });
    },
    end({ id, ok, file, kind, at }) {
      const f = flights.find((one) => one.id === id);
      if (!f) return;
      if (kind) f.kind = kind; // only now is it known what really came
      if (file) f.name = file;
      if (at) f.at = at;
      f.over = f.t, f.ok = ok;
      if (f.cargo) city.cargo.part(id, { to: f.at || "", name: (f.name || "").slice(0, 34) }), city.cargo.end(id, ok, ok ? "" : "Stopped"), ok && f.at && setTimeout(() => glow(f.at, GREEN), 2400);
    },
    /** The real share of a download, as the program counts it. */
    part({ id, part = null, much = "", left = null, file = "", kind = "", at = "" }) {
      const f = flights.find((one) => one.id === id);
      if (!f?.cargo) return;
      Object.assign(f, { name: file || f.name, at: at || f.at, kind: kind || f.kind });
      const known = part !== null, wait = left === null || left < 2 ? "" : left < 90 ? `, ${left} s left` : `, ${Math.round(left / 60)} min left`;
      city.cargo.part(id, { to: f.at || "", known, part: known ? Math.max(0.04, Math.min(0.985, part)) : Math.min(0.9, 1 - Math.exp(-f.t / 14)), name: (f.name || "").slice(0, 34), color: hue(f.at), says: known ? `${Math.round(part * 100)}% · ${much}${wait}` : much });
    },
    stop: () => ((flights = []), city.cargo.clear()),
    get busy() { return flights.some((f) => f.mode !== "here"); },
    probe: () => flights.at(-1)?.go ?? 9,
    get waits() { return flights.some((f) => f.over < 0); },
  };
})();
