/* What Jinn does, as moving pictures: one act, one picture, always the same one.
   An act is drawn in a square from -100 to 100. While the work goes on it repeats; when the work
   is done it comes to its end once. Nothing here knows how long the work will take, so nothing
   pretends to. The same drawings appear in Jinn's room, in the small bar and over the real
   screen at the place where something happens. */
(() => {
  "use strict";
  const ICE = "#7cd8ff", SKY = "#2f8dff", LILAC = "#a99bff", MINT = "#58d6a3", SUN = "#ffbf5e", ROSE = "#ff8472", SNOW = "#fbf1dc", MIST = "#9db7dd";
  const TAU = Math.PI * 2;
  const { sin, cos, abs, min, max, floor, hypot, PI } = Math;
  const clamp = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
  const smooth = (x) => ((x = clamp(x)), x * x * (3 - 2 * x));
  const out = (x) => 1 - (1 - clamp(x)) ** 3;
  const back = (x) => ((x = clamp(x)), 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2);
  const mix = (a, b, x) => a + (b - a) * x;
  const span = (x, a, b) => clamp((x - a) / (b - a));
  const rnd = (n) => ((n = sin(n * 127.1 + 11.7) * 43758.5453), n - floor(n));
  const curve = (a, b, c, x) => [(1 - x) ** 2 * a[0] + 2 * x * (1 - x) * b[0] + x * x * c[0], (1 - x) ** 2 * a[1] + 2 * x * (1 - x) * b[1] + x * x * c[1]];

  // Glow is a small picture that is drawn again and again: a real blur would cost far more.
  const lights = new Map();
  function light(color) {
    if (lights.has(color)) return lights.get(color);
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 64;
    const pen = canvas.getContext("2d");
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
    const fade = pen.createRadialGradient(32, 32, 0, 32, 32, 32);
    for (const [at, a] of [[0, 0.85], [0.18, 0.42], [0.45, 0.12], [1, 0]]) fade.addColorStop(at, `rgba(${r},${g},${b},${a})`);
    pen.fillStyle = fade;
    pen.fillRect(0, 0, 64, 64);
    lights.set(color, canvas);
    return canvas;
  }

  /** The few strokes that everything is made of. */
  function brush(pen) {
    const g = {
      pen,
      ink(color, wide = 2.2, alpha = 1) {
        pen.strokeStyle = pen.fillStyle = color;
        pen.lineWidth = wide;
        pen.globalAlpha = clamp(alpha);
      },
      glow(x, y, r, color = ICE, alpha = 1) {
        if (alpha <= 0.01 || r <= 0) return;
        pen.globalAlpha = clamp(alpha);
        pen.drawImage(light(color), x - r, y - r, r * 2, r * 2);
      },
      dot(x, y, r, color = SNOW, alpha = 1) {
        if (alpha <= 0.01 || r <= 0) return;
        g.ink(color, 1, alpha);
        pen.beginPath();
        pen.arc(x, y, r, 0, TAU);
        pen.fill();
      },
      node(x, y, r = 4, color = ICE, alpha = 1) {
        g.glow(x, y, r * 4.4, color, alpha * 0.8);
        g.dot(x, y, r, SNOW, alpha);
      },
      ring(x, y, r, color = ICE, wide = 2, alpha = 1, from = 0, to = TAU) {
        if (alpha <= 0.01 || r <= 0) return;
        g.ink(color, wide, alpha);
        pen.beginPath();
        pen.arc(x, y, r, from, to);
        pen.stroke();
      },
      line(points, color = ICE, wide = 2.2, alpha = 1, closed = false) {
        if (alpha <= 0.01 || points.length < 2) return;
        g.ink(color, wide, alpha);
        pen.beginPath();
        points.forEach(([x, y], i) => pen[i ? "lineTo" : "moveTo"](x, y));
        if (closed) pen.closePath();
        pen.stroke();
      },
      /** The first part (0 to 1) of a line of points, as if it were being drawn now. */
      drawn(points, part, color, wide, alpha = 1) {
        const long = points.slice(1).map((p, i) => hypot(p[0] - points[i][0], p[1] - points[i][1]));
        let left = long.reduce((a, b) => a + b, 0) * clamp(part);
        const shown = [points[0]];
        for (let i = 0; i < long.length && left > 0; i++) {
          const x = min(1, left / (long[i] || 1));
          shown.push([mix(points[i][0], points[i + 1][0], x), mix(points[i][1], points[i + 1][1], x)]);
          left -= long[i];
        }
        g.line(shown, color, wide, alpha);
        return shown.at(-1);
      },
      box(x, y, w, h, r = 6, { fill, stroke = ICE, wide = 2, alpha = 1, inside = 0.14 } = {}) {
        if (alpha <= 0.01 || w <= 0 || h <= 0) return;
        pen.beginPath();
        pen.roundRect(x, y, w, h, min(r, w / 2, h / 2));
        if (fill) g.ink(fill, 1, alpha * inside), pen.fill();
        if (stroke) g.ink(stroke, wide, alpha), pen.stroke();
      },
      /** A strand between two places, bent by so much, up to a part of its way. */
      strand(a, b, bend = 0, color = ICE, wide = 2, alpha = 1, part = 1) {
        const c = [(a[0] + b[0]) / 2 - (b[1] - a[1]) * bend, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend];
        const points = [];
        for (let i = 0; i <= 18; i++) points.push(curve(a, c, b, (i / 18) * clamp(part)));
        g.line(points, color, wide, alpha);
        return (x) => curve(a, c, b, x);
      },
      say(text, x, y, tall, color = SNOW, alpha = 1, bold = 650) {
        g.ink(color, 1, alpha);
        pen.font = `${bold} ${tall}px Anek, "Noto Sans", sans-serif`;
        pen.textAlign = "center";
        pen.textBaseline = "middle";
        pen.fillText(text, x, y);
      },
      at(x, y, turn, big, paint) {
        pen.save();
        pen.translate(x, y);
        if (turn) pen.rotate(turn);
        if (typeof big === "number") pen.scale(big, big);
        else pen.scale(big[0], big[1]);
        paint();
        pen.restore();
      },
      within(x, y, w, h, r, paint) {
        pen.save();
        pen.beginPath();
        pen.roundRect(x, y, w, h, r);
        pen.clip();
        paint();
        pen.restore();
      },
    };
    return g;
  }
  const sheet = (g, x, y, w, h, color = ICE, alpha = 1, corner = 14) => {
    const edge = [[x, y], [x + w - corner, y], [x + w, y + corner], [x + w, y + h], [x, y + h]];
    g.pen.beginPath();
    edge.forEach(([a, b], i) => g.pen[i ? "lineTo" : "moveTo"](a, b));
    g.pen.closePath();
    g.ink(color, 1, alpha * 0.14);
    g.pen.fill();
    g.line(edge, color, 2.2, alpha, true);
    g.line([[x + w - corner, y], [x + w - corner, y + corner], [x + w, y + corner]], color, 1.6, alpha * 0.8);
  };
  const folder = (g, x, y, s, color = ICE, alpha = 1, open = 0) => {
    g.at(x, y, 0, s, () => {
      const shape = [[-34, 26], [-34, -26], [-10, -26], [-3, -17], [34, -17], [34, 26]];
      g.pen.beginPath();
      shape.forEach(([a, b], i) => g.pen[i ? "lineTo" : "moveTo"](a, b));
      g.pen.closePath();
      g.ink(color, 1, alpha * 0.12);
      g.pen.fill();
      g.line(shape, color, 2.2, alpha, true);
      const lean = open * 13;
      g.line([[-34, 26], [-34 + lean, -8 + open * 6], [34 + lean, -8 + open * 6], [34, 26]], color, 2.2, alpha * (0.5 + open * 0.5));
    });
  };
  const screen = (g, y = -8, color = ICE, alpha = 1, w = 128, h = 84) => {
    g.box(-w / 2, y - h / 2, w, h, 8, { fill: color, stroke: color, wide: 2.4, alpha, inside: 0.08 });
    g.line([[0, y + h / 2], [0, y + h / 2 + 13]], color, 2.4, alpha * 0.8);
    g.line([[-20, y + h / 2 + 14], [20, y + h / 2 + 14]], color, 2.4, alpha * 0.8);
  };
  const windowed = (g, x, y, w, h, color = ICE, alpha = 1, inside = 0.1) => {
    g.box(x, y, w, h, 8, { fill: color, stroke: color, wide: 2.2, alpha, inside });
    g.line([[x, y + 14], [x + w, y + 14]], color, 1.5, alpha * 0.6);
    for (let i = 0; i < 3; i++) g.dot(x + 9 + i * 7, y + 7, 1.9, color, alpha);
  };
  const globe = (g, x, y, r, turn, color = ICE, alpha = 1) => {
    g.ring(x, y, r, color, 2.2, alpha);
    g.line([[x - r, y], [x + r, y]], color, 1.4, alpha * 0.55);
    for (const s of [-1, 1]) g.pen.beginPath(), g.ink(color, 1.4, alpha * 0.55), g.pen.ellipse(x, y + s * r * 0.5, r * 0.86, r * 0.16, 0, 0, TAU), g.pen.stroke();
    for (let i = 0; i < 4; i++) {
      const wide = cos((i / 4) * PI + turn);
      g.pen.beginPath();
      g.ink(color, 1.6, alpha * (0.35 + 0.5 * abs(wide)));
      g.pen.ellipse(x, y, max(0.1, r * abs(wide)), r, 0, wide > 0 ? -PI / 2 : PI / 2, wide > 0 ? PI / 2 : PI * 1.5);
      g.pen.stroke();
    }
  };
  // A small sky in which things are remembered. The same stars in all three acts of memory.
  const SKY_OF_STARS = [[-62, -34], [-30, -62], [4, -28], [42, -56], [66, -10], [30, 14], [-18, 20], [-58, 30], [-8, 62], [46, 54]];
  const TIES = [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [2, 6], [6, 7], [6, 8], [8, 9], [5, 9]];

  /** Every act: (g, t: seconds since it began, e: 0 while it works, then 0 to 1 at its end, k: { ok, how, count, level }) */
  function boxes(g, t, e, back_) {
    const hue = [ICE, LILAC, MINT, SUN];
    for (let i = 0; i < 4; i++) { const x = -66 + i * 44; g.line([[x - 17, 26], [x - 17, 68], [x + 17, 68], [x + 17, 26]], hue[i], 2.6, 0.95); g.glow(x, 50, 26, hue[i], e * 0.6); }
    for (let i = 0; i < 12; i++) {
      const kind = (i * 7) % 4, c = e ? 1 : smooth(clamp(((t * 0.55 + i * 0.081) % 1.25) * 1.25 - 0.1)), u = back_ ? 1 - c : c, fx = -62 + rnd(i) * 124, fy = -72 + rnd(i + 20) * 62, tx = -66 + kind * 44 + ((i % 3) - 1) * 8, ty = 60 - ((i / 4) | 0) * 12;
      g.at(fx + (tx - fx) * u, fy + (ty - fy) * u - sin(u * PI) * 16, (1 - u) * (rnd(i + 5) - 0.5) * 2.2, 1, () => g.box(-7, -5, 14, 10, 2.5, { fill: hue[kind], stroke: hue[kind], inside: 0.35 + 0.4 * u, wide: 1.6 }));
    }
  }
  const ACTS = {
    // ── Hands on the screen ─────────────────────────────────────────────
    click_on_screen(g, t, e, k) {
      const w = k.w || 56, h = k.h || 26; // over the real screen the frame has the size of the real button
      const c = e ? 1 : (t % 1.5) / 1.5, near = out(span(c, 0, 0.45)), away = (1 - near) * 40;
      for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
        const x = a * (w / 2 + 7 + away), y = b * (h / 2 + 7 + away);
        g.line([[x - a * 13, y], [x, y], [x, y - b * 11]], ICE, 2.8, 0.25 + near * 0.75);
      }
      const fall = span(c, 0.3, 0.52);
      if (!e && fall < 1) g.node(0, mix(-92, 0, fall * fall), 4 + fall * 2, ICE, fall ? 1 : 0);
      for (let i = 0; i < 3; i++) {
        const r = e ? out(e * 1.4 - i * 0.18) : out(span(c, 0.52 + i * 0.09, 1));
        if (r > 0 && r < 1) g.ring(0, 0, 8 + r * (52 - i * 9), i ? ICE : SNOW, 3 - r * 2, 1 - r);
      }
      if (e) g.box(-w / 2 - 7, -h / 2 - 7, w + 14, h + 14, 9, { fill: k.ok ? MINT : ROSE, stroke: k.ok ? MINT : ROSE, inside: 0.3, alpha: sin(min(1, e * 1.1) * PI) });
    },
    click_on_page(g, t, e) {
      g.box(-70, -56, 140, 112, 8, { stroke: MIST, wide: 1.6, alpha: 0.55 });
      for (let i = 0; i < 3; i++) g.line([[-54, -34 + i * 15], [i === 2 ? 10 : 52, -34 + i * 15]], MIST, 3, 0.3);
      const c = e || (t % 1.7) / 1.7, under = out(span(c, 0.05, 0.5)), jump = back(span(c, 0.5, 0.85));
      g.line([[-54, 26], [-54 + 62 * under, 26]], ICE, 3.2);
      g.node(-54 + 62 * under, 26, 3, ICE, 1 - jump);
      for (let i = 0; i < 4; i++) g.box(-52 + i * 15, 10 - jump * 5, 11, 9, 2, { fill: ICE, stroke: null, inside: 0.45 + under * 0.5 });
      g.at(20 + jump * 26, 16 - jump * 40, 0, 0.6 + jump * 0.5, () => g.line([[-14, 14], [14, -14], [-2, -14]], SNOW, 4, jump) || g.line([[14, -14], [14, 2]], SNOW, 4, jump));
      g.glow(46, -24, 34, ICE, jump * 0.5);
    },
    point_at(g, t, e, k) {
      const swing = e ? 0 : sin(t * 2.4) * 0.75 * Math.exp(-t * 0.5) + (t > 3 ? sin(t * 1.3) * 0.05 : 0);
      g.at(0, 70, swing, 1, () => {
        const fade = g.pen.createLinearGradient(0, 0, 0, -132);
        fade.addColorStop(0, "#66d7ffcc");
        fade.addColorStop(1, "#66d7ff00");
        g.pen.globalAlpha = 0.6;
        g.pen.fillStyle = fade;
        g.pen.beginPath();
        g.pen.moveTo(-3, 0), g.pen.lineTo(-30, -132), g.pen.lineTo(30, -132), g.pen.lineTo(3, 0);
        g.pen.fill();
      });
      g.node(0, 70, 7, ICE);
      const beat = (t % 1.2) / 1.2;
      g.ring(0, -46, 16, SNOW, 3);
      g.ring(0, -46, 16 + out(beat) * 26, ICE, 2, 1 - beat);
      g.dot(0, -46, 4 + sin(t * 5), k.ok === false ? ROSE : SNOW);
    },
    think_again(g, t, e, k) { // the way is closed; two others are felt for, and one of them goes through
      const c = e ? 1 : (t % 3) / 3, n = smooth(clamp(c * 3)), m = smooth(clamp(c * 2.4 - 0.9));
      g.line([[-74, 0], [mix(-74, -20, n), 0]], ICE, 3.2);
      g.line([[-12, -13], [-12, 13]], ROSE, 5, n), g.glow(-12, 0, 22, ROSE, n * 0.5);
      for (const [sign, far, hue] of [[-1, 0.45, SUN], [1, 1, k.ok === false ? MIST : MINT]]) {
        const u = m * far, way = [];
        for (let i = 0; i <= 20; i++) { const s = (i / 20) * u; way.push([mix(-22, 72, s), sign * sin(min(1, s * 1.5) * PI) * 40]); }
        if (u > 0.02) g.line(way, hue, 3, 0.95), g.node(...way[20], 4, hue, e && far < 1 ? 0.3 : 1);
      }
      if (c > 0.85) g.ring(72, 0, 12 + sin(t * 6) * 2, k.ok === false ? MIST : MINT, 2.6, 0.9);
    },
    use_mouse(g, t, e, k) { // the hand's own way: over there, pressed, or taken along
      const c = e ? 1 : (t % 2.2) / 2.2, m = smooth(clamp(c * 1.7)), x = mix(-58, 44, m), y = 30 - sin(m * PI) * 62 - m * 34, drag = /drag|hold/.test(k.how || ""), down = c > 0.62 || drag;
      const way = []; for (let i = 0; i <= 18; i++) { const u = (m * i) / 18; way.push([mix(-58, 44, u), 30 - sin(u * PI) * 62 - u * 34]); }
      g.line(way, drag ? SUN : ICE, 2.2, 0.5);
      g.box(26, -20, 40, 30, 7, { stroke: c > 0.62 ? MINT : MIST, fill: MINT, wide: 2, alpha: c > 0.62 ? 1 : 0.5, inside: c > 0.62 ? 0.3 : 0 });
      if (drag) g.box(x - 11, y - 20, 22, 16, 4, { fill: SUN, stroke: SUN, wide: 1.8, inside: 0.5 });
      g.line([[x, y], [x + 8, y + 18], [x + 12, y + 11], [x + 19, y + 10], [x, y]], k.ok === false ? ROSE : SNOW, 2.8);
      if (down) for (let i = 0; i < 2; i++) { const r = out(clamp((c - 0.62) * 2.6 - i * 0.2)); if (r > 0 && r < 1) g.ring(x, y, 6 + r * 34, i ? ICE : SNOW, 2.6 - r * 2, 1 - r); }
    },
    where_is_mouse(g, t, e) { // the arrow stands still, and a ring closes round it
      const c = e ? 1 : (t % 1.8) / 1.8, r = mix(64, 25, out(c));
      g.line([[0, -8], [8, 10], [12, 3], [19, 2], [0, -8]], SNOW, 2.8);
      g.ring(6, 0, r, ICE, 2.4, 0.35 + 0.65 * c);
      for (const [x, y] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) g.line([[6 + x * (r + 4), y * (r + 4)], [6 + x * (r + 13), y * (r + 13)]], ICE, 2, c);
    },
    use_shortcut(g, t, e, k) { // two keys come down together, and what they mean lights up
      const press = e ? 1 : smooth(clamp(sin(t * 3.2) * 1.4)), up = 1 - press;
      [[-34, "Ctrl"], [18, String(k.how || "K").split(/[+ ]/).pop().slice(0, 1).toUpperCase()]].forEach(([x, name], i) => {
        const y = 14 - up * (7 + i * 3), wide = i ? 38 : 54;
        g.box(x - wide / 2, 24, wide, 12, 5, { stroke: MIST, wide: 1.4, alpha: 0.4 });
        g.box(x - wide / 2, y - 16, wide, 32, 8, { fill: ICE, stroke: ICE, wide: 2.4, inside: 0.12 + press * 0.4 });
        g.say(name, x, y + 1, 14, SNOW);
      });
      g.line([[-34, -14], [-34, -34], [40, -34], [40, -46]], k.ok === false ? ROSE : SUN, 2.2, press);
      g.node(40, -52, 5 + press * 4, k.ok === false ? ROSE : e ? MINT : SUN, press);
    },
    search_here(g, t, e, k) { // the field on the page itself, and the page answers
      windowed(g, -70, -52, 140, 106, ICE, 1);
      const c = e ? 1 : (t % 2.6) / 2.6, n = clamp(c * 2);
      g.box(-52, -32, 104, 20, 10, { stroke: SUN, fill: SUN, wide: 2.2, inside: 0.1 });
      g.ring(-40, -22, 5, SUN, 2.2), g.line([[-36, -18], [-32, -14]], SUN, 2.4);
      if (k.words) g.within(-26, -34, 74 * n, 24, 0, () => g.say(k.words.length > 12 ? `${k.words.slice(0, 11)}…` : k.words, 10, -21, 11, SNOW));
      else g.line([[-26, -22], [mix(-26, 44, n), -22]], SNOW, 3);
      for (let i = 0; i < 3; i++) { const u = out(clamp(c * 3 - 1.4 - i * 0.35)); if (u) g.box(-52, 0 + i * 16, 104 * u, 11, 4, { fill: MINT, stroke: MINT, wide: 1.4, alpha: u, inside: 0.25 }); }
    },
    what_is_here(g, t, e) { // every button says its own name
      windowed(g, -70, -52, 140, 106, ICE, 1);
      const spots = [[-46, -22], [0, -22], [46, -22], [-46, 22], [0, 22], [46, 22]], c = e ? 7 : (t * 2.2) % 7.5;
      spots.forEach(([x, y], i) => { const on = clamp(c - i); g.box(x - 15, y - 13, 30, 20, 6, { fill: on ? SUN : ICE, stroke: on ? SUN : ICE, wide: 1.8, alpha: 0.4 + on * 0.6, inside: on * 0.3 }); if (on) g.line([[x - 13, y + 15], [mix(x - 13, x + 13, on), y + 15]], SNOW, 2.8, on); });
    },
    wake_browser(g, t, e) {
      const c = e ? 1 : (t % 2.4) / 2.4, shut = sin(clamp(c * 1.2) * PI);
      g.at(0, 0, 0, 1 - shut * 0.55, () => { windowed(g, -62, -46, 124, 92, ICE, 1); for (let i = 0; i < 3; i++) g.box(-54 + i * 36, -60, 32, 14, 5, { fill: SUN, stroke: SUN, wide: 1.6, inside: 0.3 }); });
      g.ring(0, 4, 20 + shut * 8, e ? MINT : SUN, 2.8, 0.9), g.node(20 * cos(t * 5), 4 + 20 * sin(t * 5), 4, SNOW, e ? 0 : 1);
    },
    use_keyboard(g, t, e, k) {
      if (k.how) { // keys pressed together: rings on one thread
        const keys = String(k.how).split(/\s*\+\s*/).slice(0, 4), wide = 46, press = e ? sin(min(1, e * 1.4) * PI) : 0.5 + 0.5 * sin(t * 5);
        keys.forEach((name, i) => { const x = (i - (keys.length - 1) / 2) * wide; if (i) g.line([[x - wide + 20, 0], [x - 20, 0]], SNOW, 2.4, 0.8); g.glow(x, 0, 30 + press * 12, ICE, 0.35 + press * 0.4), g.ring(x, 0, 19 - press * 2, ICE, 2.6), g.say(name.length > 5 ? name.slice(0, 4) : name[0].toUpperCase() + name.slice(1), x, 1, name.length > 3 ? 11 : 14, SNOW); });
        return;
      }
      // His voice on the left becomes a seam on the right: what he said is written.
      for (let i = 0; i < 5; i++) { const h = e ? 4 : 5 + 17 * abs(sin(t * 6 + i * 1.3)) * (1 - abs(i - 2) * 0.22); g.line([[-86 + i * 7, -h], [-86 + i * 7, h]], SNOW, 3.4, 0.9); }
      const many = min(16, max(5, Math.ceil((k.count || 24) / 3))), step = 118 / many, done = e ? many : (t * 9) % (many + 5);
      for (let i = 0; i < many; i++) { const x = -34 + i * step, s = out(done - i); if (s > 0) g.line([[mix(-54, x, s), mix(sin(i * 2 + t * 6) * 18, 0, s)], [mix(-50, x + step * 0.62, s), mix(sin(i * 2 + 1 + t * 6) * 18, 0, s)]], s < 1 ? ICE : SNOW, 3.4, s); }
      if (!e && done < many) g.node(-34 + done * step, 0, 4, ICE);
      if (k.words) g.within(-40, -44, 40 + 84 * (e || clamp(done / many)), 40, 0, () => g.say(k.words.length > 26 ? `${k.words.slice(0, 25)}…` : k.words, 25, -18, min(17, 210 / min(26, k.words.length)), SNOW));
    },
    type_on_page(g, t, e, k) {
      const many = min(22, k.count || 11);
      g.box(-74, -20, 148, 40, 12, { fill: ICE, inside: 0.08, wide: 2.6 });
      const done = e ? many : min(many, (t * 6) % (many + 6));
      for (let i = 0; i < many; i++) {
        const landed = out(done - i), x = -60 + (i * 116) / many;
        if (landed <= 0) continue;
        g.dot(mix(90 + i * 2, x, landed), mix(-70 + rnd(i) * 140, 0, landed), mix(2, 3.4, landed), mix(0, 1, landed) > 0.95 ? SNOW : ICE, landed);
      }
      const x = -60 + (min(done, many) * 116) / many;
      g.line([[x, -11], [x, 11]], ICE, 2.6, 0.5 + 0.5 * sin(t * 8));
      if (e) g.box(-74 - e * 6, -20 - e * 6, 148 + e * 12, 40 + e * 12, 14, { stroke: k.ok === false ? ROSE : MINT, alpha: 1 - e });
    },
    scroll_page(g, t, e, k) {
      const way = /up|back|top/.test(k.how || "") ? -1 : 1, run = (e ? 0 : t * 70 * way) % 88;
      g.within(-48, -70, 96, 140, 10, () => {
        for (let i = -3; i < 10; i++) {
          const y = -70 + i * 22 - run + (way < 0 ? -88 : 0) + 22, edge = 1 - abs(y) / 74;
          g.line([[-34, y], [((i + 40) % 4) * 14 - 8, y]], (i + 40) % 4 ? ICE : SNOW, 5, edge);
        }
      });
      g.box(-48, -70, 96, 140, 10, { stroke: MIST, alpha: 0.5, wide: 1.6 });
      const thumb = ((way > 0 ? t * 0.35 : 1 - ((t * 0.35) % 1)) % 1) * 96;
      g.box(58, -66, 5, 132, 3, { fill: MIST, stroke: null, inside: 0.25 });
      g.box(58, -66 + thumb, 5, 34, 3, { fill: ICE, stroke: null, inside: 1 });
      for (let i = 0; i < 2; i++) g.at(-68, way * (((t * 40 + i * 18) % 36) - 18), 0, [1, way], () => g.line([[-8, -5], [0, 4], [8, -5]], ICE, 3, 0.8 - i * 0.3));
    },
    // ── Files and folders ───────────────────────────────────────────────
    open_file(g, t, e) {
      const c = e ? 1 : smooth(span((t % 2) / 2, 0.1, 0.75)); // a folded letter opens
      const fold = (y, from) => { const s = max(0.04, span(c, from, from + 0.45)); g.at(0, y, 0, [1, y < 0 ? s : s], () => (g.box(-42, y < 0 ? -40 : 0, 84, 40, 3, { fill: ICE, inside: 0.1 + (1 - s) * 0.3 }), [12, 24].forEach((d) => g.line([[-28, y < 0 ? -d - 4 : d + 2], [26, y < 0 ? -d - 4 : d + 2]], SNOW, 2.6, s * 0.8)))); };
      g.box(-42, -20, 84, 40, 3, { fill: ICE, inside: 0.22 });
      g.line([[-28, -6], [20, -6]], SNOW, 2.6, 0.9), g.line([[-28, 6], [28, 6]], SNOW, 2.6, 0.9);
      fold(-20, 0), fold(20, 0.4);
      g.glow(0, 0, 80, ICE, c * 0.25);
    },
    open_folder(g, t, e) {
      const c = e ? 1 : back(span((t % 2) / 2, 0.08, 0.6));
      for (let i = 0; i < 3; i++) g.at(0, 20, (i - 1) * 0.36 * c, 1, () => g.box(-21, -30 - c * 48, 42, 54, 4, { fill: i === 1 ? SNOW : ICE, stroke: i === 1 ? SNOW : ICE, inside: 0.13, wide: 1.8 }));
      folder(g, 0, 20, 1.55, ICE, 1, clamp(c));
      g.glow(0, 10, 70, ICE, c * 0.3);
    },
    list_folder(g, t, e) {
      folder(g, -58, 0, 0.62);
      const rows = 5, c = e ? 9 : (t * 2.6) % (rows + 3);
      for (let i = 0; i < rows; i++) {
        const y = (i - 2) * 28, x = out(c - i);
        g.strand([-34, 0], [18, y], 0.0, ICE, 1.6, x * 0.8, x);
        if (x > 0.7) g.node(18, y, 3.4, ICE, x), g.line([[30, y], [30 + (30 + rnd(i) * 26) * out(c - i - 0.5), y]], SNOW, 3.4, 0.85);
      }
    },
    find_files(g, t, e, k) {
      const sweep = e ? 2 : ((t * 0.75) % 1.35) * 2 - 0.3, hits = [7, 13, 22];
      for (let i = 0; i < 25; i++) {
        const cx = i % 5, cy = floor(i / 5), x = -62 + cx * 31, y = -62 + cy * 31, passed = sweep * 4 - (cx + cy) / 2, on = clamp(1 - abs(passed) * 1.6), found = hits.includes(i) && passed > 0 && k.ok !== false;
        g.box(x - 9 - (found ? 2 : 0), y - 11 - (found ? 2 : 0), 18 + (found ? 4 : 0), 22 + (found ? 4 : 0), 3, { fill: found ? SNOW : ICE, stroke: found ? SNOW : ICE, wide: found ? 2.4 : 1.4, alpha: found ? 1 : 0.28 + on * 0.6, inside: found ? 0.5 : 0.1 + on * 0.4 });
        if (found) g.glow(x, y, 26, ICE, 0.8);
      }
      if (e) return;
      const at = sweep * 124 - 62;
      g.line([[at + 74, -76], [at - 74, 72]], ICE, 2.4, 0.7);
    },
    read_file(g, t, e) {
      sheet(g, -50, -70, 100, 140);
      const c = e ? 6 : (t * 1.5) % 6;
      for (let i = 0; i < 6; i++) {
        const y = -44 + i * 19, long = 72 - (i % 3) * 14, here = clamp(c - i);
        g.line([[-36, y], [-36 + long, y]], MIST, 5, 0.25);
        if (here > 0) g.line([[-36, y], [-36 + long * here, y]], here < 1 ? SNOW : ICE, 5, here < 1 ? 1 : 0.7);
        if (here > 0 && here < 1) g.glow(-36 + long * here, y, 20, ICE), g.line([[-62, y], [-54, y]], SNOW, 3);
      }
    },
    move_file(g, t, e) {
      const c = e ? 0.62 + e * 0.38 : smooth(span((t % 1.9) / 1.9, 0.1, 0.72)) * (t < 1.9 ? 1 : 1), x = clamp(c);
      folder(g, -58, 34, 0.72, MIST, 0.8, 1 - x), folder(g, 58, 34, 0.72, ICE, 1, x);
      const way = g.strand([-58, 22], [58, 22], -0.62, ICE, 1.6, 0.3);
      for (let i = 1; i < 9; i++) { const p = way(max(0, x - i * 0.035)); g.dot(p[0], p[1] - 4, 4.6 - i * 0.45, ICE, x < 1 ? 0.5 - i * 0.05 : 0); }
      const [px, py] = way(x);
      g.at(px, py - 6, sin(x * TAU) * 0.22, 1 - span(x, 0.9, 1) * 0.55, () => (sheet(g, -13, -17, 26, 34, SNOW, 1, 7), g.line([[-6, 2], [6, 2]], SNOW, 2), g.line([[-6, 8], [4, 8]], SNOW, 2)));
      g.glow(58, 34, 60, ICE, span(x, 0.85, 1) * 0.6);
    },
    sort_folder(g, t, e) { // what lay about finds its own box, each kind another
      boxes(g, t, e, false);
    },
    undo_sorting(g, t, e) { // and out of the boxes again, each to where it was
      boxes(g, t, e, true);
    },
    check_online_brain(g, t, e) { // a word goes out along the thread, and an answer comes back
      g.box(-74, -18, 36, 36, 9, { stroke: ICE, wide: 2.4, inside: 0.12, fill: ICE });
      g.ring(52, 0, 26, e ? "#8ef0b4" : MIST, 2.6), g.ring(52, 0, 15, e ? "#8ef0b4" : ICE, 2, 0.7);
      const way = g.strand([-36, 0], [26, 0], 0.22, ICE, 1.6, 0.35), x = (t * 0.8) % 2, there = x < 1 ? x : 2 - x;
      if (!e) for (let i = 0; i < 6; i++) { const p = way(clamp(there - (x < 1 ? 1 : -1) * i * 0.05)); g.dot(p[0], p[1], 4.4 - i * 0.6, SNOW, 0.95 - i * 0.15); }
      if (e) g.line([[41, 1], [49, 9], [64, -8]], SNOW, 3.4);
      g.glow(52, 0, 60, ICE, 0.25 + e * 0.4);
    },
    download_picture(g, t, e) { // a picture comes together out of the net, line by line from the top
      const c = e ? 1 : (t * 0.5) % 1.15;
      g.box(-62, -46, 124, 92, 8, { stroke: ICE, wide: 2.6, inside: 0.06, fill: ICE });
      for (let y = 0; y < 8; y++) for (let x = 0; x < 11; x++) { const on = clamp(c * 11 - y - rnd(x + y * 11) * 1.4); if (on <= 0) continue; const hill = y > 6.6 - 3.2 * Math.abs(sin(x * 0.62 + 0.5)), sun = Math.hypot(x - 8, y - 1.6) < 1.3; g.box(-55 + x * 10, -39 + y * 10 - (1 - on) * 46, 8, 8, 1.5, { fill: sun ? SUN : hill ? MINT : SKY, inside: (sun ? 0.95 : hill ? 0.6 : 0.3) * on, stroke: "", wide: 0 }); }
      if (!e) g.line([[-62, -46 + 92 * clamp(c)], [62, -46 + 92 * clamp(c)]], SNOW, 2, 0.8);
      g.glow(0, 0, 80, ICE, 0.2 + e * 0.3);
    },
    rename_file(g, t, e) {
      g.line([[-78, 0], [-58, -26], [72, -26], [72, 26], [-58, 26]], ICE, 2.4, 1, true);
      g.ring(-58, 0, 5, ICE, 2.2);
      for (let i = 0; i < 6; i++) { // letters turn over like the board in a station
        const c = e ? 1 : span((t * 0.9) % 2, i * 0.13, i * 0.13 + 0.45), s = cos(c * PI), x = -34 + i * 19;
        g.at(x, 0, 0, [1, max(0.06, abs(s))], () => (g.box(-7.5, -14, 15, 28, 3, { fill: s > 0 ? MIST : ICE, stroke: s > 0 ? MIST : SNOW, wide: 1.6, inside: s > 0 ? 0.12 : 0.4 }), g.line([[-3.5 + rnd(i) * 3, s > 0 ? 5 : -5], [4, s > 0 ? 5 : -5]], s > 0 ? MIST : SNOW, 3)));
      }
    },
    create_folder(g, t, e) {
      const shape = [[-54, 44], [-54, -42], [-18, -42], [-6, -28], [54, -28], [54, 44], [-54, 44]];
      const c = e ? 1 : (t % 1.8) / 1.5, tip = g.drawn(shape, smooth(c), ICE, 3);
      if (c < 1) g.node(...tip, 4.5, ICE);
      const plus = back(e ? 1 : span(c, 0.8, 1.15));
      g.at(0, 9, 0, max(0.01, plus), () => (g.line([[-15, 0], [15, 0]], SNOW, 5), g.line([[0, -15], [0, 15]], SNOW, 5)));
      g.glow(0, 8, 62, ICE, plus * 0.45);
    },
    write_file(g, t, e) {
      sheet(g, -48, -66, 88, 132);
      const c = e ? 5 : (t * 1.25) % 5.4;
      let tip = [-34, -38];
      for (let i = 0; i < 5; i++) {
        const part = clamp(c - i), points = [];
        if (part <= 0) break;
        for (let n = 0; n <= 22 * part; n++) points.push([-34 + n * 2.7, -38 + i * 22 + sin(n * 1.7 + i) * 3.4 * (n % 7 ? 1 : 0.2)]);
        g.line(points, SNOW, 2.4, 0.9);
        if (points.length) tip = points.at(-1);
      }
      if (e) tip = [mix(tip[0], 76, out(e)), mix(tip[1], -70, out(e))];
      g.at(tip[0], tip[1], 0.62, 1, () => (g.line([[0, 0], [-7, -16], [-7, -58], [7, -58], [7, -16]], ICE, 2.2, 1, true), g.line([[0, 0], [0, -14]], ICE, 1.6), g.glow(0, 0, 16, ICE)));
    },
    edit_file(g, t, e) {
      const c = e ? 1 : smooth(span((t % 2.2) / 2.2, 0.12, 0.6)), gap = c * 26;
      g.box(-66, -64, 132, 128, 8, { stroke: MIST, alpha: 0.6, wide: 1.6 });
      for (let i = 0; i < 3; i++) g.line([[-50, -42 + i * 15], [44 - i * 18, -42 + i * 15]], ICE, 5, 0.5), g.line([[-50, 8 + i * 15 + gap], [30 + i * 9, 8 + i * 15 + gap]], ICE, 5, i === 2 ? 0.5 * (1 - c) : 0.5);
      const slide = out(span(c, 0.35, 1));
      g.glow(0, 9, 60, MINT, slide * 0.35);
      g.line([[mix(110, -50, slide), 9], [mix(190, 38, slide), 9]], MINT, 7, slide);
      g.line([[-60, -3], [-60, 9 + gap * 0.45]], MINT, 3, c);
      g.at(-60, 0, 0, c, () => (g.dot(0, 0, 5, MINT), 0));
    },
    old_version(g, t, e) { // the hand of a clock runs back, and the older sheet comes forward
      const c = e ? 1 : smooth(span((t % 2.4) / 2.4, 0.1, 0.8));
      g.box(-34 + c * 34, -58, 92, 116, 8, { stroke: MIST, alpha: 0.6 * (1 - c * 0.5), wide: 1.6 });
      g.box(-84 + c * 38, -50, 92, 116, 8, { fill: SNOW, stroke: SNOW, inside: 0.1 + c * 0.1, wide: 2.2 });
      for (let i = 0; i < 4; i++) g.line([[-68 + c * 38, -28 + i * 20], [-10 + c * 38 - i * 9, -28 + i * 20]], ICE, 4.5, 0.55);
      g.pen.beginPath(), g.ink(MINT, 3), g.pen.arc(52, -40, 26, -PI / 2, -PI / 2 - c * PI * 1.7, true), g.pen.stroke();
      const a = -PI / 2 - c * PI * 1.7;
      g.line([[52, -40], [52 + Math.cos(a) * 18, -40 + sin(a) * 18]], MINT, 3), g.dot(52, -40, 4, MINT);
    },
    read_code(g, t, e) { // a beam goes down the lines, and what they mean ties itself together at the side
      const c = e ? 1 : span((t % 2.8) / 2.8, 0.04, 0.9), y = mix(-54, 54, c);
      g.box(-92, -66, 104, 132, 8, { stroke: MIST, alpha: 0.5, wide: 1.6 });
      for (let i = 0; i < 9; i++) {
        const ly = -52 + i * 13, into = (i * 7) % 3, lit = ly < y;
        g.line([[-80 + into * 9, ly], [-80 + into * 9 + 34 + ((i * 23) % 30), ly]], lit ? ICE : MIST, 4, lit ? 0.85 : 0.3);
      }
      c < 1 && (g.line([[-90, y], [10, y]], SNOW, 2.4), g.glow(-40, y, 40, ICE, 0.35));
      const at = [[34, -44], [80, -20], [44, 8], [84, 34], [38, 54]];
      at.forEach(([x, py], i) => { const on = smooth(span(c, 0.16 + i * 0.15, 0.3 + i * 0.15)); if (on < 0.02) return; if (i) g.line([at[i - 1], [mix(at[i - 1][0], x, on), mix(at[i - 1][1], py, on)]], MINT, 2, 0.7 * on); g.node(x, py, 3 + on * 4, i % 2 ? MINT : SNOW, on); });
    },
    made_files(g, t, e) { // one sheet after the other lands on the shelf
      const c = e ? 1 : span((t % 2.4) / 2.4, 0.05, 0.85);
      g.line([[-88, 58], [88, 58]], MIST, 2, 0.5);
      for (let i = 0; i < 4; i++) {
        const d = smooth(span(c, i * 0.2, i * 0.2 + 0.34)), x = -78 + i * 41;
        d > 0.02 && (g.box(x, mix(-86, 0, d), 32, 52, 5, { fill: i === 3 ? SNOW : ICE, stroke: i === 3 ? SNOW : ICE, inside: 0.16, wide: 2, alpha: d }), g.line([[x + 8, mix(-68, 18, d)], [x + 24, mix(-68, 18, d)]], SNOW, 3, 0.6 * d), g.line([[x + 8, mix(-58, 28, d)], [x + 20, mix(-58, 28, d)]], SNOW, 3, 0.4 * d));
      }
    },
    trash_file(g, t, e) {
      const c = e ? 0.55 + e * 0.45 : span((t % 2.1) / 2.1, 0.05, 0.62) * 0.98, ball = smooth(span(c, 0, 0.5)), fall = span(c, 0.5, 0.86) ** 2, shut = back(span(c, 0.86, 1));
      const y = mix(-44, 38, fall), points = [];
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * TAU, far = min(26 / max(abs(cos(a)), 0.01), 34 / max(abs(sin(a)), 0.01));
        const r = mix(far, 13 + rnd(i) * 7, ball);
        points.push([cos(a + ball * 2.4 + fall * 2) * r, y + sin(a + ball * 2.4 + fall * 2) * r]);
      }
      if (fall < 1) g.line(points, SNOW, 2.2, 1, true), ball > 0.2 && g.line([points[1], points[5], points[9], points[3]], SNOW, 1.3, 0.6);
      g.line([[-30, 14], [-23, 74], [23, 74], [30, 14]], ICE, 2.6);
      for (const x of [-10, 0, 10]) g.line([[x, 28], [x * 0.85, 62]], ICE, 2, 0.5);
      g.at(-34, 10, (1 - shut) * -0.95, 1, () => (g.line([[0, 0], [68, 0]], ICE, 3), g.line([[25, 0], [25, -6], [43, -6], [43, 0]], ICE, 2.4)));
    },
    // ── Programs and windows ────────────────────────────────────────────
    open_app(g, t, e) {
      const c = e ? 1 : smooth(span((t % 2) / 2, 0.25, 0.7));
      for (let i = 0; i < 9; i++) {
        if (i === 4) continue;
        const x = (i % 3) - 1, y = floor(i / 3) - 1;
        g.box(x * (36 + c * 34) - 10, y * (36 + c * 30) - 10, 20, 20, 6, { fill: ICE, inside: 0.14, wide: 1.8, alpha: 0.7 * (1 - c) });
      }
      const wait = 1 + (1 - c) * 0.12 * sin(t * 9);
      const w = mix(20, 138, c) * wait, h = mix(20, 102, c) * wait;
      if (c > 0.45) windowed(g, -w / 2, -h / 2, w, h, SNOW, 1, 0.12);
      else g.box(-w / 2, -h / 2, w, h, 7, { fill: SNOW, stroke: SNOW, inside: 0.6 });
      g.glow(0, 0, 40 + c * 50, ICE, 0.5);
    },
    small_window(g, t, e, k) { // the little bar glides over the screen to its place, and the page under it is free
      const c = e ? 1 : smooth(span((t % 2) / 2, 0.15, 0.7)), to = String(k.where || "aside");
      g.box(-92, -62, 184, 118, 8, { stroke: MIST, alpha: 0.45, wide: 1.6 }), g.line([[-26, 72], [26, 72]], MIST, 3, 0.4), g.line([[0, 58], [0, 70]], MIST, 3, 0.4);
      for (let i = 0; i < 4; i++) g.line([[-74, -26 + i * 18], [50 - ((i * 31) % 50), -26 + i * 18]], ICE, 4, 0.16 + c * 0.3);
      const x = /left/.test(to) ? -62 : /right/.test(to) ? 62 : 0, y = /top|bar/.test(to) ? -50 : /^(left|right)$/.test(to) ? -8 : 44, w = /dot/.test(to) ? mix(54, 13, c) : 54;
      g.box(mix(0, x, c) - w / 2, mix(-50, y, c) - 6.5, w, 13, 6.5, { fill: SNOW, stroke: SNOW, inside: 0.75, wide: 2 }), g.glow(mix(0, x, c), mix(-50, y, c), 34, ICE, 0.6);
    },
    arrange_windows(g, t, e, k) { // windows that lie about fly each into its own part of the screen, and a rule measures them
      const names = String(k.windows || "").split(";").filter((n) => n.trim()).length, n = clamp((names || +k.how_many || 3) / 6) * 6 | 0 || 3, some = max(2, min(6, n)), rows = /rows/.test(k.layout || ""), grid = some > 3 || /grid/.test(k.layout || "");
      const c = e ? 1 : span((t % 2.4) / 2.4, 0.08, 0.78), across = rows ? 1 : grid ? Math.ceil(Math.sqrt(some)) : some, down = Math.ceil(some / across);
      g.box(-94, -66, 188, 132, 9, { stroke: MIST, alpha: 0.4, wide: 1.4 });
      for (let i = 0; i < some; i++) {
        const own = back(span(c, i * 0.09, 0.5 + i * 0.09)), row = floor(i / across), here = min(across, some - row * across), w = 176 / here - 6, h = 122 / down - 6;
        const x = mix(-46 + rnd(i) * 40, -88 + (i % across) * (176 / here) + 3, own), y = mix(-40 + rnd(i + 9) * 34, -61 + row * (122 / down) + 3, own);
        windowed(g, x, y, mix(64, w, own), mix(48, h, own), [ICE, SNOW, LILAC, MINT, SUN, SKY][i], 0.55 + 0.45 * own, 0.16);
      }
      const s = span(c, 0.72, 1), mark = 1 - span(c, 0.94, 1) * (e ? 0 : 1);
      for (let i = 1; i < across; i++) g.line([[-88 + (i * 176) / across, 74], [-88 + (i * 176) / across, 74 + 8 * s]], SUN, 2, s * mark);
      g.line([[-88, 78], [mix(-88, 88, s), 78]], SUN, 2.2, s * mark);
    },
    window_setup(g, t, e, k) { // the windows as he left them, with a ribbon that keeps their place
      const c = e ? 1 : span((t % 2.4) / 2.4, 0.08, 0.7), keeps = /save|keep/.test(k.how || ""), s = span(c, 0.45, 1);
      g.box(-94, -66, 188, 132, 9, { stroke: MIST, alpha: 0.4, wide: 1.4 });
      [[-88, -60, 108, 120, ICE], [26, -60, 62, 57, LILAC], [26, 3, 62, 57, MINT]].forEach(([x, y, w, h, color], i) => { const own = keeps ? 1 : back(span(c, i * 0.12, 0.6 + i * 0.12)); windowed(g, mix(x * 0.4, x, own), mix(y * 0.4 + 20, y, own), w * mix(0.5, 1, own), h * mix(0.5, 1, own), color, 0.5 + 0.5 * own, 0.16); });
      const y = mix(-92, -66, keeps ? back(s) : 1); g.line([[62, y], [62, y + 34], [71, y + 26], [80, y + 34], [80, y], [62, y]], SUN, 2.4, keeps ? s : 0.9), g.glow(71, y + 14, 26, SUN, 0.5 * (keeps ? s : 1));
    },
    where_windows(g, t, e) { // a rule runs over the screen and finds where each window begins and ends
      const c = e ? 1 : 0.5 - 0.5 * cos(t * 1.9), x = mix(-88, 88, c);
      g.box(-94, -62, 188, 124, 9, { stroke: MIST, alpha: 0.4, wide: 1.4 });
      windowed(g, -86, -54, 80, 108, ICE, 0.45 + 0.55 * clamp(1 - abs(x + 46) / 60), 0.16), windowed(g, 2, -54, 84, 64, SNOW, 0.45 + 0.55 * clamp(1 - abs(x - 44) / 60), 0.16);
      g.line([[x, -62], [x, 62]], SUN, 2.4, 0.9), g.glow(x, 0, 30, SUN, 0.35);
      for (const at of [-86, -6, 2, 86]) g.line([[at, 68], [at, abs(at - x) < 14 ? 82 : 75]], SUN, 2, 0.85);
    },
    windows_inside(g, t, e, k) { // three panes change their places, and never lie over each other
      const c = e ? 1 : smooth(span((t % 2) / 2, 0.15, 0.7)), how = String(k.do || "");
      g.box(-92, -66, 184, 132, 9, { stroke: MIST, alpha: 0.35, wide: 1.4 });
      const pane = (a, b, color, alpha = 1) => { const [x, y, w, h] = a.map((v, i) => mix(v, b[i], c)); w > 9 && h > 9 && windowed(g, x, y, w, h, color, alpha, 0.16); };
      if (/down|close|only/.test(how)) return pane([-84, -58, 168, 116], [-90, 52, 8, 8], SNOW), void g.node(-92, 58, 3 + c * 3, ICE, c);
      if (/large/.test(how)) return void pane([-30, -24, 62, 48], [-84, -58, 168, 116], SNOW);
      pane([-84, -58, 100, 116], [18, -58, 66, 54], ICE, 0.75), pane([24, -58, 60, 54], [-84, -58, 94, 116], SNOW), pane([24, 4, 60, 54], [18, 4, 66, 54], MIST, 0.7);
    },
    window_control(g, t, e, k) {
      const how = k.how || "front", c = e ? 1 : smooth(span((t % 1.8) / 1.8, 0.12, 0.66));
      g.line([[-84, 78], [84, 78]], MIST, 1.6, 0.4);
      if (/close|quit/.test(how)) { // the window folds into one line and is gone
        const h = mix(92, 0.1, span(c, 0, 0.55)), w = mix(124, 2, span(c, 0.5, 1));
        h > 16 ? windowed(g, -w / 2, -h / 2, w, h, ICE) : g.line([[-w / 2, 0], [w / 2, 0]], SNOW, 3.4), g.glow(0, 0, w * 0.6, ICE, span(c, 0.4, 0.7) * (1 - span(c, 0.8, 1)));
      } else if (/hide|min/.test(how)) { // it is drawn down into the bar like water
        const s = 1 - c * 0.9;
        g.pen.beginPath();
        g.ink(ICE, 2.4);
        g.pen.moveTo(-60 * s, -52 + c * 126), g.pen.lineTo(60 * s, -52 + c * 126);
        g.pen.quadraticCurveTo(60 * s, 40, mix(60, 7, c), mix(44, 76, c)), g.pen.lineTo(mix(-60, -7, c), mix(44, 76, c)), g.pen.quadraticCurveTo(-60 * s, 40, -60 * s, -52 + c * 126);
        g.pen.stroke();
        g.node(0, 78, 3 + c * 2, ICE, c);
      } else if (/max|full|large/.test(how)) {
        g.box(-86, -64, 172, 128, 6, { stroke: MIST, alpha: 0.4, wide: 1.4 });
        const w = mix(62, 172, c), h = mix(44, 128, c);
        windowed(g, -w / 2, -h / 2, w, h, SNOW);
        for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) g.line([[a * (w / 2 - 20), b * (h / 2 - 20)], [a * (w / 2 - 9), b * (h / 2 - 9)]], ICE, 3, 1 - c);
      } else { // from the back of the pile to the front
        const lift = sin(c * PI) * -34, front = c > 0.5;
        const card = (i, dx, dy, color, a) => windowed(g, -52 + dx, -36 + dy, 92, 66, color, a, 0.16);
        if (!front) card(0, 30, -26 + lift, SNOW, 1);
        card(1, 12 + c * 14, -8 - c * 14, MIST, 0.6), card(2, -6 + c * 14, 10 - c * 14, MIST, 0.7);
        if (front) card(0, 30 - c * 40, -26 + c * 40 + lift, SNOW, 1);
      }
    },
    run_command(g, t, e, k) {
      g.box(-76, -58, 152, 116, 10, { fill: SKY, stroke: ICE, inside: 0.1 });
      const c = e ? 9 : (t * 1.7) % 7;
      g.line([[-60, -42], [-51, -34], [-60, -26]], SNOW, 3.6);
      const typed = clamp(c) * 70;
      g.line([[-40, -34], [-40 + typed, -34]], ICE, 5);
      if (c < 1.4 && floor(t * 4) % 2) g.box(-34 + typed, -41, 8, 14, 1, { fill: SNOW, stroke: null, inside: 1 });
      for (let i = 0; i < 5; i++) if (c > 1.4 + i * 0.6) g.line([[-60, -14 + i * 15], [-60 + (40 + rnd(i * 3) * 70) * out((c - 1.4 - i * 0.6) * 2.4), -14 + i * 15]], e && i === 4 ? (k.ok === false ? ROSE : MINT) : MIST, 3.6, 0.75);
    },
    run_in_terminal(g, t, e, k) { // the letters go into the window, and what it says comes back out of it to Jinn
      g.box(-70, -62, 140, 92, 9, { fill: SKY, stroke: ICE, inside: 0.12 }), g.line([[-70, -44], [70, -44]], ICE, 2, 0.7);
      for (let i = 0; i < 3; i++) g.node(-60 + i * 11, -53, 3, [ROSE, SUN, MINT][i]);
      g.line([[-58, -30], [-50, -23], [-58, -16]], MINT, 3.4);
      const c = e ? 6 : (t * 1.4) % 6;
      g.line([[-42, -23], [-42 + clamp(c) * 78, -23]], SNOW, 4.4);
      for (let i = 0; i < 3; i++) if (c > 1.3 + i * 0.4) g.line([[-58, -4 + i * 12], [-58 + 46 + rnd(i * 5) * 58, -4 + i * 12]], e && k.ok === false ? ROSE : MIST, 3.4, 0.8);
      for (let i = 0; i < 4; i++) { const p = (c * 0.5 + i / 4) % 1; if (c > 2.4 || e) g.node(sin(i * 2.4) * 22, 32 + p * 34, 3.4 * (1 - p * 0.6), MINT); }
    },
    own_setting(g, t, e) { // a slider of its own is pushed over, and the light in it goes on
      const c = e ? 1 : smooth(span((t % 2.4) / 2.4, 0.2, 0.7));
      for (let i = 0; i < 3; i++) { const y = -34 + i * 34, p = i === 1 ? c : i ? 0.25 : 0.7; g.line([[-56, y], [56, y]], MIST, 5, 0.45), g.line([[-56, y], [-56 + 112 * p, y]], i === 1 ? SUN : ICE, 5, 0.95), g.node(-56 + 112 * p, y, i === 1 ? 11 : 8, i === 1 ? SUN : SNOW); }
      g.glow(-56 + 112 * c, 0, 30, SUN, 0.5 * c);
    },
    out_of_bin(g, t, e) { // the sheet rises out of the basket and stands again
      const c = e ? 1 : smooth(span((t % 2.6) / 2.6, 0.1, 0.8)), y = 26 - c * 62;
      g.box(-19, y - 24, 38, 48, 5, { fill: SKY, stroke: SNOW, inside: 0.3 });
      for (let i = 0; i < 3; i++) g.line([[-10, y - 10 + i * 10], [10, y - 10 + i * 10]], MIST, 2.6);
      g.line([[-40, 16], [-32, 66], [32, 66], [40, 16]], ICE, 4), g.line([[-46, 16], [46, 16]], ICE, 4);
      for (const x of [-14, 0, 14]) g.line([[x, 28], [x * 0.9, 56]], ICE, 2.4, 0.6);
    },
    computer_info(g, t, e) { // a light goes over the chip and reads its legs one by one
      const c = e ? 7 : floor((t * 4) % 8);
      g.box(-30, -30, 60, 60, 7, { fill: SKY, stroke: ICE, inside: 0.25 }), g.box(-13, -13, 26, 26, 4, { fill: SUN, stroke: null, inside: 0.9 });
      for (let i = 0; i < 4; i++) for (const [a, b, n] of [[-21 + i * 14, -30, i], [-21 + i * 14, 30, i + 4]]) g.line([[a, b], [a, b + Math.sign(b) * 20]], n <= c ? MINT : MIST, 4), n <= c && g.node(a, b + Math.sign(b) * 24, 4, MINT);
      for (let i = 0; i < 3; i++) g.line([[-30, -15 + i * 15], [-52, -15 + i * 15]], MIST, 4), g.line([[30, -15 + i * 15], [52, -15 + i * 15]], MIST, 4);
    },
    close_front(g, t, e) { // the front one of two windows folds down to a line and is gone
      const c = e ? 1 : smooth(span((t % 2.2) / 2.2, 0.25, 0.75));
      g.box(-62, -46, 96, 70, 8, { fill: SKY, stroke: MIST, inside: 0.14 });
      const k = 1 - c; g.box(-26, -16 + 34 * c, 90, 68 * k + 2, 8 * k + 1, { fill: SKY, stroke: ROSE, inside: 0.3 });
      if (k > 0.3) g.line([[46, -6 + 34 * c], [54, 2 + 34 * c]], SNOW, 3), g.line([[54, -6 + 34 * c], [46, 2 + 34 * c]], SNOW, 3);
    },
    n8n(g, t, e, k) { // a spark runs from node to node along the wires
      const at = [[-60, 0], [-20, -30], [-20, 30], [22, 0], [62, 0]], wires = [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4]];
      for (const [a, b] of wires) g.line([at[a], [(at[a][0] + at[b][0]) / 2, at[a][1]], [(at[a][0] + at[b][0]) / 2, at[b][1]], at[b]], MIST, 3, 0.7);
      const c = e ? 4 : (t * 1.5) % 4;
      at.forEach(([x, y], i) => g.box(x - 11, y - 11, 22, 22, 6, { fill: i <= c + 0.6 ? (k.ok === false ? ROSE : MINT) : SKY, stroke: SNOW, inside: i <= c + 0.6 ? 0.85 : 0.2 }));
      if (!e) for (const [a, b] of wires) { const s = c - (a === 0 ? 0 : a < 3 ? 1.2 : 2.4); if (s > 0 && s < 1) g.node(at[a][0] + (at[b][0] - at[a][0]) * s, at[a][1] + (at[b][1] - at[a][1]) * s, 5, SUN); }
    },
    work_it_out(g, t, e) { // a path of stations: each lights up when the one before it is done
      const at = [[-62, 30], [-26, -14], [16, 18], [58, -26]], c = e ? 4 : (t % 4.4) / 1.1;
      at.forEach(([x, y], i) => { i && g.line([at[i - 1], [x, y]], i < c ? MINT : MIST, 3, i < c ? 0.95 : 0.35); });
      at.forEach(([x, y], i) => { const on = i < c - 0.4; i === floor(c) && !e && g.glow(x, y, 26, SUN, 0.5), g.node(x, y, on ? 11 : 8, on ? MINT : i === floor(c) ? SUN : MIST); });
    },
    lu(g, t, e) { // a lamp that goes on burning in its own little house, while round it the hours go by
      const w = e ? 5.2 : t * 1.4;
      g.line([[-40, 34], [-40, -8], [0, -40], [40, -8], [40, 34], [-40, 34]], ICE, 3, 0.85), g.glow(0, 8, 34, SUN, 0.45 + 0.15 * sin(t * 3)), g.node(0, 8, 12, SUN);
      for (let i = 0; i < 12; i++) { const a = i * 0.5236 - 1.571, on = (w % 6.283) > i * 0.5236; g.node(cos(a) * 76, sin(a) * 58, on ? 4.6 : 3, on ? MINT : MIST); }
    },
    python_task(g, t, e) { // lines write themselves, run through a small wheel, and come out as a finished piece
      const c = e ? 1 : (t % 3.2) / 3.2;
      [40, 58, 34, 50].forEach((w, i) => { const on = smooth(span(c, i * 0.1, i * 0.1 + 0.2)); g.line([[-78 + (i % 2) * 8, -22 + i * 14], [-78 + (i % 2) * 8 + w * on, -22 + i * 14]], i % 2 ? SUN : ICE, 4, on); });
      for (let i = 0; i < 8; i++) { const a = i * 0.785 + (e ? 0 : t * 2.4); g.line([[14 + cos(a) * 13, sin(a) * 13], [14 + cos(a) * 21, sin(a) * 21]], ICE, 5, 0.9); }
      g.ring?.(14, 0, 13, ICE, 3), g.node(66, 0, 6 + 8 * smooth(span(c, 0.66, 0.9)), MINT), g.glow(66, 0, 26, MINT, 0.4 * smooth(span(c, 0.66, 0.9)));
    },
    build_from_scratch(g, t, e) { // a small tower: each block comes down onto the ones that carry it, is weighed, and turns green
      const at = [[-52, 34], [0, 34], [52, 34], [-26, 6], [26, 6], [0, -22]], c = e ? 7 : (t * 1.3) % 7.5;
      at.forEach(([x, y], i) => { const s = smooth(span(c, i, i + 0.8)); if (s > 0) g.box(x - 22, y - 12 - (1 - s) * 34, 44, 22, 5, { fill: c > i + 1 ? MINT : SUN, stroke: SNOW, inside: 0.3 + 0.5 * s }); });
      g.line([[-86, 50], [86, 50]], MIST, 3, 0.7), c > 6.4 && g.glow(0, -22, 40, MINT, 0.5);
    },
    built_from_nothing(g, t, e) { // a map of parts: the light goes from the roots up along the ways
      const at = [[-70, 36], [-24, 40], [24, 40], [70, 36], [-46, 0], [0, 4], [46, 0], [-22, -34], [24, -34]], up = [[0, 4], [1, 4], [1, 5], [2, 5], [2, 6], [3, 6], [4, 7], [5, 7], [5, 8], [6, 8]], c = e ? 9 : (t * 2.4) % 10;
      up.forEach(([a, b]) => g.line([at[a], at[b]], b < c ? MINT : MIST, 2.5, b < c ? 0.85 : 0.35));
      at.forEach(([x, y], i) => g.node(x, y, i < c ? 8 : 5.5, i < c ? (i > 6 ? SUN : MINT) : MIST));
    },
    ask_master(g, t, e) { // a small light asks a large quiet one, and gets a clear line back
      const c = e ? 1 : (t % 3) / 3, go = smooth(span(c, 0, 0.4)), back = smooth(span(c, 0.5, 0.9));
      g.glow(52, -8, 46, SUN, 0.35 + 0.35 * back), g.node(52, -8, 20, SUN), g.node(-58, 14, 9 + 3 * back, back > 0.9 ? MINT : ICE);
      g.line([[-46, 10], [-46 + 78 * go, 10 - 14 * go]], ICE, 3, 0.7 * (1 - back)), back > 0 && g.line([[32, -2], [32 - 78 * back, -2 + 14 * back]], SUN, 4, 0.95);
    },
    quiet_browser(g, t, e) { // a page that opens in the dark, with nobody watching
      g.box(-50, -36, 100, 72, 8, { stroke: ICE, inside: 0.08 }), g.line([[-50, -22], [50, -22]], ICE, 2, 0.7);
      for (let i = 0; i < 4; i++) { const w = smooth(span(e ? 1 : (t * 0.7) % 1.4, i * 0.2, i * 0.2 + 0.3)); g.line([[-38, -10 + i * 12], [-38 + (64 - i * 9) * w, -10 + i * 12]], i ? MIST : MINT, 4, 0.9 * w); }
    },
    page_tables(g, t, e) { // rows and columns light up cell by cell
      const n = e ? 12 : floor((t * 6) % 15);
      for (let i = 0; i < 12; i++) g.box(-54 + (i % 4) * 28, -30 + floor(i / 4) * 21, 25, 18, 3, { fill: i < n ? (i < 4 ? SUN : MINT) : MIST, stroke: MIST, inside: i < n ? 0.75 : 0.12 });
    },
    own_tools(g, t, e) { // a shelf of small tools, each lights up in its turn
      for (let i = 0; i < 9; i++) { const x = -44 + (i % 3) * 44, y = -34 + floor(i / 3) * 34, on = e || floor(t * 4) % 9 >= i; g.node(x, y, on ? 10 : 7, on ? [ICE, MINT, SUN][i % 3] : MIST); g.line([[x - 14, y + 15], [x + 14, y + 15]], MIST, 2, 0.6); }
    },
    count_in(g, t, e) { // a finger goes down the lines, and what fits lights up
      const n = 7, at = e ? n : (t * 3) % (n + 1);
      for (let i = 0; i < n; i++) { const hit = i % 3 === 1, on = i < at; g.line([[-58, -42 + i * 14], [hit ? 30 : 50, -42 + i * 14]], on && hit ? SUN : MIST, 4, on ? 0.9 : 0.35), on && hit && g.node(50, -42 + i * 14, 5, SUN); }
    },
    more_brains(g, t, e) { // many small lights, and one line after the other reaches the middle
      const n = e ? 9 : floor((t * 2.2) % 10);
      g.node(0, 0, 13, SUN), g.glow(0, 0, 34, SUN, 0.5);
      for (let i = 0; i < 9; i++) { const w = i * 0.698 + 0.3, r = 48 + (i % 3) * 9, x = cos(w) * r, y = sin(w) * r * 0.86; i < n && g.line([[x, y], [x * 0.3, y * 0.3]], ICE, 2.6, 0.8), g.node(x, y, i < n ? 7.5 : 5, i < n ? [MINT, ICE, ROSE][i % 3] : MIST); }
    },
    run_code(g, t, e, k) {
      const color = e ? (k.ok === false ? ROSE : MINT) : ICE; // a closed glass box, and what goes on in it
      const f = [[-46, -22], [22, -22], [22, 48], [-46, 48]], d = [26, -30];
      for (let i = 0; i < 7; i++) {
        const a = t * (2.1 + rnd(i) * 1.6) + i, b = t * (1.7 + rnd(i + 9) * 1.6) + i * 2, fold = (n) => abs(((n / PI) % 2) - 1);
        g.node(mix(-38, 36, fold(a)), mix(-18, 40, fold(b)), 2.6, i % 2 ? ICE : LILAC, 1 - e);
      }
      g.line(f, color, 2.4, 1, true);
      g.line([f[0], [f[0][0] + d[0], f[0][1] + d[1]], [f[1][0] + d[0], f[1][1] + d[1]], f[1]], color, 2, 0.8);
      g.line([[f[1][0] + d[0], f[1][1] + d[1]], [f[2][0] + d[0], f[2][1] + d[1]], f[2]], color, 2, 0.8);
      const s = e ? back(e) : 0.82 + 0.08 * sin(t * 6);
      g.at(-10, 13, 0, s, () => (g.pen.beginPath(), g.pen.moveTo(-11, -16), g.pen.lineTo(17, 0), g.pen.lineTo(-11, 16), g.pen.closePath(), g.ink(e ? color : SNOW, 3, e ? 1 : 0.8), e ? g.pen.fill() : g.pen.stroke()));
    },
    power(g, t, e, k) {
      const how = k.how || "";
      if (/lock/.test(how)) {
        const shut = e ? back(e) : 0.12 + 0.1 * sin(t * 4);
        g.box(-36, -6, 72, 58, 10, { fill: ICE, inside: 0.2, wide: 3 });
        g.at(0, mix(-22, -6, shut), 0, 1, () => (g.pen.beginPath(), g.ink(ICE, 5), g.pen.moveTo(-22, 0), g.pen.lineTo(-22, -20), g.pen.arc(0, -20, 22, PI, 0), g.pen.lineTo(22, mix(-14, 0, shut)), g.pen.stroke()));
        return g.dot(0, 18, 6), g.line([[0, 20], [0, 34]], SNOW, 4);
      }
      if (/sleep|suspend/.test(how)) {
        g.pen.save(), g.pen.beginPath(), g.ink(ICE, 2.6), g.pen.arc(-6, 0, 44, 0.9, 5.4), g.pen.arc(22, -10, 38, 4.4, 1.7, true), g.pen.closePath(), g.pen.stroke(), g.pen.globalAlpha = 0.18, g.pen.fill(), g.pen.restore();
        for (let i = 0; i < 3; i++) { const c = (t * 0.45 + i / 3) % 1; g.say("z", 26 + c * 30, 12 - c * 66, 12 + c * 12, SNOW, sin(c * PI) * (1 - e)); }
        return;
      }
      const again = /restart|reboot/.test(how), c = e ? 1 : (t % 2.4) / 2.4;
      if (again) { // round and into itself
        const a = t * 3.2;
        g.ring(0, 0, 48, ICE, 5, 1, a, a + 4.9);
        const x = cos(a + 4.9) * 48, y = sin(a + 4.9) * 48;
        g.at(x, y, a + 4.9 + PI / 2, 1, () => g.line([[-3, -13], [13, 0], [-3, 13]], SNOW, 5));
        return g.glow(0, 0, 40, ICE, 0.6 + 0.3 * sin(t * 5));
      }
      g.ring(0, 4, 46 * (1 - out(e)), ICE, 5, 1, -PI / 2 + 0.55, -PI / 2 - 0.55 + TAU * (1 - (e ? 0 : c) * 0.5)); // the light goes into one point, and out
      g.line([[0, -56 * (1 - e)], [0, -6 * (1 - e)]], SNOW, 6, 1 - e);
      g.node(0, 0, 5 * sin(e * PI), SNOW, sin(e * PI)), g.glow(0, 4, 60 * (1 - e), ICE, 0.5 * (1 - e));
    },
    set_volume(g, t, e, k) {
      const to = k.level ?? 0.6, level = e ? to : 0.5 + 0.35 * sin(t * 3);
      g.pen.beginPath(), g.ink(SNOW, 3);
      [[-66, -13], [-48, -13], [-26, -32], [-26, 32], [-48, 13], [-66, 13]].forEach(([x, y], i) => g.pen[i ? "lineTo" : "moveTo"](x, y));
      g.pen.closePath(), g.pen.stroke(), (g.pen.globalAlpha = 0.25), g.pen.fill();
      if (e && to < 0.02) return g.line([[2, -16], [34, 16]], ROSE, 5), g.line([[34, -16], [2, 16]], ROSE, 5);
      for (let i = 0; i < 5; i++) {
        const on = clamp(level * 5 - i);
        g.ring(-24, 0, 22 + i * 15, on > 0.05 ? ICE : MIST, 3 + on * 3, 0.16 + on * 0.84, -0.72, 0.72);
      }
    },
    system_status(g, t, e) {
      [[62, 0.82, MINT], [48, 0.55, ICE], [34, 0.3, LILAC]].forEach(([r, part, color], i) => {
        const x = e ? out(e) * part : (0.5 + 0.45 * sin(t * 2 + i * 1.4));
        g.ring(0, 0, r, color, 7, 0.14), g.pen.lineCap = "round", g.ring(0, 0, r, color, 7, 1, -PI / 2, -PI / 2 + TAU * max(0.02, x));
      });
      const beat = [];
      for (let i = 0; i <= 30; i++) { const x = i / 30, d = (x - ((t * 0.9) % 1.3)) * 14; beat.push([-22 + x * 44, abs(d) < 2 ? -sin(d * PI) * 15 * Math.exp(-d * d * 0.8) : 0]); }
      g.line(beat, SNOW, 2.4);
    },
    current_time(g, t, e) {
      g.ring(0, 0, 60, ICE, 2.6);
      const now = new Date(), h = ((now.getHours() % 12) + now.getMinutes() / 60) / 12, m = now.getMinutes() / 60, c = e ? out(e) : 0;
      for (let i = 0; i < 12; i++) { const a = (i / 12) * TAU; g.line([[cos(a) * 52, sin(a) * 52], [cos(a) * (i % 3 ? 47 : 43), sin(a) * (i % 3 ? 47 : 43)]], ICE, i % 3 ? 1.6 : 3); }
      const hand = (part, long, wide, fast) => { const a = mix(t * fast, part * TAU, c) - PI / 2; g.line([[-cos(a) * 8, -sin(a) * 8], [cos(a) * long, sin(a) * long]], SNOW, wide); g.glow(cos(a) * long, sin(a) * long, 12, ICE); };
      hand(h, 28, 5, 1.6), hand(m, 41, 3.4, 5.5), g.dot(0, 0, 4.4, ICE);
    },
    network_status(g, t, e) { // three bows of a radio, one after the other, over a dot
      const c = e ? 1 : (t % 2) / 2;
      g.ring(0, 30, 5, SNOW, 5, 1);
      for (let i = 1; i <= 3; i++) { const p = []; for (let k = 0; k <= 16; k++) { const a = -PI * 0.75 + (k / 16) * PI * 0.5; p.push([cos(a) * i * 22, 30 + sin(a) * i * 22]); } g.line(p, ICE, 4, max(0.15, clamp((c - i * 0.18) * 6))); }
    },
    weather(g, t, e) { // the sun behind a cloud, and a few drops
      const c = e ? out(e) : 0, sway = sin(t * 0.9) * 5 * (1 - c);
      g.glow(-26, -24, 58, SNOW, 0.35), g.ring(-26, -24, 20, SNOW, 3, 1);
      for (let i = 0; i < 10; i++) { const a = (i / 10) * TAU + t * 0.35; g.line([[-26 + cos(a) * 29, -24 + sin(a) * 29], [-26 + cos(a) * (36 + 4 * sin(t * 2 + i)), -24 + sin(a) * (36 + 4 * sin(t * 2 + i))]], SNOW, 2.6); }
      [[-22, 14, 20], [6, 2, 28], [36, 14, 19]].forEach(([x, y, r]) => g.glow(x + sway, y, r * 1.6, ICE, 0.5)), g.line([[-40 + sway, 30], [54 + sway, 30]], ICE, 5), g.ring(-22 + sway, 14, 20, ICE, 2.6, 1, PI * 0.6, PI * 1.6), g.ring(6 + sway, 2, 28, ICE, 2.6, 1, PI * 1.1, PI * 1.9), g.ring(36 + sway, 14, 19, ICE, 2.6, 1, PI * 1.5, PI * 2.45);
      for (let i = 0; i < 4; i++) { const f = (t * 0.9 + i * 0.27) % 1; g.line([[-26 + i * 20, 42 + f * 26], [-29 + i * 20, 50 + f * 26]], ICE, 2.6, (1 - f) * (1 - c)); }
    },
    notifications(g, t, e) {
      const ringing = e ? (1 - e) * 0.2 : 0.34;
      g.at(-34, -44, sin(t * 11) * ringing * (0.6 + 0.4 * sin(t * 2)), 1, () => {
        g.pen.beginPath(), g.ink(ICE, 2.8), g.pen.moveTo(-26, 52), g.pen.quadraticCurveTo(-20, 44, -20, 26), g.pen.bezierCurveTo(-20, -4, 20, -4, 20, 26), g.pen.quadraticCurveTo(20, 44, 26, 52), g.pen.closePath(), g.pen.stroke(), (g.pen.globalAlpha = 0.15), g.pen.fill();
        g.ring(0, 56, 7, SNOW, 3, 1, 0, PI), g.dot(0, 0, 3.4);
      });
      for (let i = 0; i < 3; i++) { const c = e ? 1 : back(span((t * 0.8) % 1.8, i * 0.28, i * 0.28 + 0.4)); g.box(mix(-20, 12, c), -50 + i * 34, 70 * clamp(c), 26, 8, { fill: ICE, inside: 0.16, wide: 1.8, alpha: clamp(c) }), g.dot(24, -37 + i * 34, 4, SNOW, clamp(c)), g.line([[36, -37 + i * 34], [70, -37 + i * 34]], SNOW, 3, clamp(c * 2 - 1)); }
    },
    // ── The web ─────────────────────────────────────────────────────────
    open_website(g, t, e) {
      const c = e ? smooth(e) : 0, r = 54;
      if (c < 1) globe(g, 0, 0, r * (1 + c * 0.2), t * 1.5, ICE, 1 - c);
      if (!e) for (let i = 0; i < 2; i++) { const a = t * 2.2 + i * PI; g.node(cos(a) * 72, sin(a) * 20, 3.4, ICE, 0.4 + 0.6 * (sin(a) > 0)); }
      if (c > 0) windowed(g, mix(-r, -72, c), mix(-r, -52, c), mix(r * 2, 144, c), mix(r * 2, 104, c), SNOW, c);
    },
    web_search(g, t, e) {
      const places = [[-74, -46], [-26, -72], [32, -66], [76, -34], [82, 16], [-84, 8]];
      places.forEach((p, i) => {
        const c = e ? 1 : (t * 0.7 + rnd(i + 2)) % 1, go = span(c, 0, 0.45), come = span(c, 0.5, 0.95);
        const way = g.strand([0, 52], p, (i - 2.5) * 0.09, ICE, 1.5, 0.25 + 0.3 * go);
        if (!e) go < 1 ? g.dot(...way(out(go)), 3, ICE) : g.node(...way(1 - smooth(come)), 3.6, SNOW, 1 - span(come, 0.9, 1));
        g.node(...p, 4 + (go >= 1) * 1.6, go >= 1 ? ICE : SKY, 0.5 + 0.5 * go);
      });
      g.glow(0, 52, 44 + e * 26, ICE, 0.9), g.ring(0, 52, 15, SNOW, 2.6), g.line([[11, 63], [22, 75]], SNOW, 4.5);
    },
    search_in_browser(g, t, e) {
      windowed(g, -78, -60, 156, 120, MIST, 0.6, 0.06);
      const y = e ? -8 : -8 + ((t * 26) % 60), x = e ? -20 : sin(t * 1.9) * 30, rows = [-30, -8, 14, 36];
      for (const [i, r] of rows.entries()) g.line([[-62, r], [44 - (i % 2) * 24, r]], MIST, 5, 0.3);
      g.pen.save(), g.pen.beginPath(), g.pen.arc(x, y, 24, 0, TAU), g.pen.clip();
      g.glow(x, y, 40, ICE, 0.5);
      for (const [i, r] of rows.entries()) g.line([[-62, mix(y, r, 1.35)], [60 - (i % 2) * 24, mix(y, r, 1.35)]], SNOW, 8);
      g.pen.restore();
      g.ring(x, y, 24, SNOW, 3.4), g.line([[x + 17, y + 17], [x + 34, y + 34]], SNOW, 6);
    },
    read_page(g, t, e) {
      g.box(-80, -56, 76, 112, 7, { stroke: ICE, wide: 2, fill: ICE, inside: 0.07 });
      for (let i = 0; i < 6; i++) {
        const y = -40 + i * 16, c = e ? 1 : (t * 0.8 + i * 0.16) % 1.3, gone = span(c, 0, 1);
        g.line([[-70 + gone * 54, y], [-14, y]], SNOW, 4.5, (1 - gone) * 0.8); // the words leave the page and run to him
        for (let n = 0; n < 5; n++) { const s = clamp(gone * 1.5 - n * 0.1); if (s > 0 && s < 1) { const p = curve([-14, y], [28, y], [62, 0], s); g.dot(...p, 2.8, n % 2 ? ICE : SNOW, sin(s * PI)); } }
      }
      g.glow(64, 0, 40 + 5 * sin(t * 6), ICE, 0.9), g.dot(64, 0, 9), g.ring(64, 0, 18, ICE, 2, 0.8);
    },
    look_at_page(g, t, e) {
      windowed(g, -78, -60, 156, 120, MIST, 0.55, 0.05);
      const spots = [[-58, -30, 40, 13], [-4, -30, 58, 13], [-58, -6, 62, 38], [18, 0, 40, 13], [18, 24, 26, 13]];
      const c = e ? 9 : (t * 2.4) % 6.5;
      spots.forEach(([x, y, w, h], i) => {
        const on = back(clamp((c - i) * 1.7));
        g.box(x, y, w, h, 3, { fill: MIST, stroke: null, inside: 0.25 });
        if (on > 0) g.box(x - 3, y - 3, w + 6, h + 6, 5, { stroke: ICE, alpha: clamp(on) }), g.dot(x - 3, y - 3, 7 * on, SKY), g.say(String(i + 1), x - 3, y - 2.6, 9 * max(0.1, on), SNOW);
      });
    },
    download_file(g, t, e) {
      for (let i = 0; i < 9; i++) { const c = (t * (0.8 + rnd(i) * 0.6) + rnd(i + 5)) % 1; g.line([[-32 + i * 8, -84 + c * 96], [-32 + i * 8, -84 + c * 96 - 12 * c]], i % 3 ? ICE : SNOW, 3, sin(c * PI) * (1 - e)); }
      const c = e ? back(e) : 0;
      if (e) sheet(g, -20, mix(-26, -30, c), 40, 52, SNOW, clamp(c), 10);
      g.line([[-58, 22], [-58, 58], [58, 58], [58, 22]], ICE, 4);
      const wave = [];
      for (let i = 0; i <= 20; i++) wave.push([-54 + i * 5.4, 40 + sin(i * 0.9 + t * 5) * 4 * (1 - e)]);
      g.line(wave, ICE, 2.4, 0.8 * (1 - e)), g.glow(0, 50, 60, ICE, 0.4);
    },
    send_message(g, t, e) {
      const c = e ? 0.5 + e * 0.5 : ((t * 0.5) % 1) * 0.5 + 0;
      const path = (x) => [mix(-78, 74, x) + sin(x * TAU) * 26, 34 - sin(x * PI) * 74 + sin(x * TAU * 1) * 26];
      const trail = [];
      for (let i = 0; i <= 26; i++) trail.push(path((c * i) / 26));
      g.pen.setLineDash([3, 8]), g.line(trail, ICE, 2.4, 0.7), g.pen.setLineDash([]);
      const [x, y] = path(c), [x2, y2] = path(min(1, c + 0.01)), a = Math.atan2(y2 - y, x2 - x);
      g.node(-78, 34, 4, SKY), g.ring(74, 34, 12 + (e ? out(e) * 14 : 0), e ? MINT : MIST, 2.4, e ? 1 - e * 0.6 : 0.6), e > 0.9 && g.dot(74, 34, 7, MINT);
      g.at(x, y, c >= 1 ? 0 : a, 1.1 - (e > 0.85 ? (e - 0.85) * 6 : 0), () => (g.line([[20, 0], [-16, -14], [-8, 0], [-16, 14]], SNOW, 2.8, 1, true), g.line([[20, 0], [-8, 0]], SNOW, 2)));
    },
    browser_go(g, t, e, k) {
      const how = k.how || "next";
      if (/refresh|reload/.test(how)) {
        g.box(-46, -62, 92, 124, 9, { stroke: MIST, alpha: 0.6 });
        const a = t * 4;
        for (const s of [0, PI]) g.ring(0, 0, 24, ICE, 4, 1, a + s, a + s + 2.3), g.at(cos(a + s + 2.3) * 24, sin(a + s + 2.3) * 24, a + s + 2.3 + PI / 2, 0.7, () => g.line([[-2, -9], [9, 0], [-2, 9]], SNOW, 4));
        return g.line([[-46, mix(-62, 62, e || (t * 0.8) % 1)], [46, mix(-62, 62, e || (t * 0.8) % 1)]], SNOW, 2, 0.7);
      }
      if (/full/.test(how)) {
        const c = e ? 1 : smooth(span((t % 1.4) / 1.4, 0.1, 0.8)), d = mix(20, 66, c), h = mix(14, 46, c);
        for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) g.line([[a * d, b * (h - 16)], [a * d, b * h], [a * (d - 18), b * h]], ICE, 4.4), g.line([[a * 8, b * 6], [a * (d - 8), b * (h - 6)]], SNOW, 2, 0.4);
        return;
      }
      if (/tab/.test(how)) {
        const c = e ? 1 : back(span((t % 1.6) / 1.6, 0.15, 0.6));
        g.box(-76, -26, 152, 76, 6, { stroke: ICE, fill: ICE, inside: 0.07 }), g.box(-70, -50, 48, 26, 7, { stroke: MIST, alpha: 0.7 });
        return g.box(-16, -50 + (1 - c) * 30, 48, 26, 7, { stroke: SNOW, fill: SNOW, inside: 0.3, alpha: clamp(c) }), g.line([[8, -46 + (1 - c) * 30], [8, -30 + (1 - c) * 30]], SNOW, 3, clamp(c)), g.line([[0, -38 + (1 - c) * 30], [16, -38 + (1 - c) * 30]], SNOW, 3, clamp(c));
      }
      const side = /back/.test(how) ? "x" : "y", way = /back|prev/.test(how) ? -1 : 1, c = e ? 1 : smooth(span((t % 1.5) / 1.5, 0.1, 0.62));
      for (let i = -1; i < 2; i++) { // one card goes, the next one comes
        const place = (i - (c - (i === 1 ? 0 : 0))) * 104 * way, a = 1 - min(1, abs(place) / 118);
        g.at(side === "x" ? place : 0, side === "y" ? place : 0, 0, 0.72 + a * 0.28, () => (g.box(-34, -56, 68, 112, 10, { fill: i ? ICE : MIST, stroke: i ? SNOW : MIST, inside: 0.15, alpha: a }), g.line([[-7, -11], [11, 0], [-7, 11]], i ? SNOW : MIST, 3, a, true)));
      }
      for (let i = 0; i < 4; i++) { const y = ((t * 60 + i * 24) % 96) * -way + 48 * way; g.dot(side === "x" ? y : 58, side === "x" ? 72 : y, 2.6, ICE, (1 - abs(y) / 50) * (1 - e)); }
    },
    // ── Sound and pictures ──────────────────────────────────────────────
    play_video(g, t, e, k) {
      const s = e ? 1 + sin(e * PI) * 0.16 : 0.9 + 0.05 * sin(t * 6);
      for (let i = 0; i < 40; i++) { const a = (i / 40) * TAU - PI / 2, loud = (0.35 + 0.65 * abs(sin(i * 1.7 + t * 5) * cos(i * 0.6 - t * 3))) * (e ? 1 : 0.35 + 0.65 * clamp(sin(a - t * 2.6))); g.line([[cos(a) * 46, sin(a) * 46], [cos(a) * (50 + loud * 28), sin(a) * (50 + loud * 28)]], i % 2 ? ICE : LILAC, 3.2, 0.35 + loud * 0.65); }
      g.at(0, 0, 0, s, () => (g.glow(0, 0, 62, SKY, 0.8), g.ring(0, 0, 36, SNOW, 3), g.pen.beginPath(), g.pen.moveTo(-10, -16), g.pen.lineTo(18, 0), g.pen.lineTo(-10, 16), g.pen.closePath(), g.ink(k.ok === false ? ROSE : SNOW), g.pen.fill()));
    },
    media_control(g, t, e, k) {
      const how = k.how || "", stops = /pause|stop/.test(how), next = /next|prev/.test(how);
      const a = stops ? 5 * out(t / 2) * 1.6 : t * 4, slide = next ? (e ? 1 : smooth(span((t % 1.4) / 1.4, 0.2, 0.75))) : 0, way = /prev/.test(how) ? -1 : 1;
      const disc = (x, turn, alpha) => { g.ring(x, 0, 52, ICE, 2.6, alpha), [42, 34, 26].forEach((r) => g.ring(x, 0, r, ICE, 1.2, alpha * 0.45)), g.ring(x, 0, 46, SNOW, 2, alpha * 0.8, turn, turn + 0.8), g.ring(x, 0, 38, SNOW, 2, alpha * 0.8, turn + PI, turn + PI + 0.8), g.dot(x, 0, 13, stops ? SUN : SKY, alpha), g.dot(x, 0, 3, SNOW, alpha); };
      if (next) disc(-slide * 130 * way, a, 1 - slide), disc((1 - slide) * 130 * way, a, slide);
      else disc(0, a, 1);
      const lift = stops ? out(t / 0.8) : 0;
      g.at(64, -58, mix(0.42, 0.02, lift), 1, () => (g.dot(0, 0, 6, SNOW), g.line([[0, 0], [0, 54], [-8, 72]], SNOW, 3.6)));
      if (stops && e) for (const x of [-8, 8]) g.line([[x, 66], [x, 86]], SNOW, 6, e);
    },
    watch_screen(g, t, e) {
      screen(g, 0, MIST, 0.65, 104, 68);
      [[-34, -16, 46], [-34, -2, 60], [-34, 12, 34]].forEach(([x, y, w]) => g.line([[x, y], [x + w, y]], MIST, 4, 0.35));
      const a = t * 1.5, x = cos(a) * 80, y = sin(a) * 30 - 2; // a companion that goes round and looks
      g.pen.beginPath(), g.ink(ICE, 1.4, 0.35), g.pen.ellipse(0, -2, 80, 30, 0, 0, TAU), g.pen.stroke();
      const to = [-34 + ((t * 32) % 60), -16 + floor((t * 32) / 60) % 3 * 14];
      g.line([[x, y], to], ICE, 1.6, 0.6), g.glow(...to, 13, ICE, 0.9), g.node(x, y, 6, ICE), g.ring(x, y, 11, ICE, 1.6, 0.7);
    },
    look_at_screen(g, t, e) {
      const c = e ? 1 : smooth(span(t, 0, 0.6)) * (sin(t * 1.4) > 0.985 ? 0.1 : 1), h = 42 * c; // it opens, and looks
      g.pen.beginPath(), g.ink(ICE, 3), g.pen.moveTo(-84, 0), g.pen.quadraticCurveTo(0, -h * 2, 84, 0), g.pen.quadraticCurveTo(0, h * 2, -84, 0), g.pen.stroke();
      if (c < 0.3) return;
      const x = sin(t * 2.1) * 13 * (1 - e), r = 32;
      g.glow(x, 0, 56, ICE, 0.6), g.ring(x, 0, r, ICE, 2.4);
      for (let i = 0; i < 18; i++) { const a = (i / 18) * TAU + t * 0.4; g.line([[x + cos(a) * 21, sin(a) * 21], [x + cos(a) * (r - 3), sin(a) * (r - 3)]], ICE, 1.6, 0.6); }
      g.box(x - 13, -9, 26, 18, 3, { fill: SNOW, stroke: SNOW, inside: 0.25, wide: 2 }), g.line([[x - 8, -3], [x + 6, -3]], SNOW, 2), g.line([[x - 8, 3], [x + 1, 3]], SNOW, 2);
    },
    hand_control(g, t, e, k) {
      const off = /off|stop/.test(k.how || ""), open = off ? 1 - (e ? 1 : 0.5 - 0.5 * cos(t * 3)) : e ? 1 : 0.5 - 0.5 * cos(t * 3);
      const palm = [0, 64], tips = [];
      [[-46, 0, 0.62], [-27, -40, 0.9], [-5, -48, 1], [17, -42, 0.93], [38, -24, 0.78]].forEach(([x, y], i) => {
        const root = [x * 0.55, i ? 8 : 34], end = [mix(root[0], x * 1.12, 0.25 + open * 0.75), mix(root[1] + 12, y - 28, open)], mid = [mix(root[0], end[0], 0.5) + (1 - open) * 6, mix(root[1], end[1], 0.5) - (1 - open) * 16];
        g.line([palm, root, mid, end], ICE, 2.8, 0.85), g.dot(...root, 3, ICE), g.dot(...mid, 3, ICE), tips.push(end);
      });
      tips.forEach((p) => g.node(...p, 4.2, off ? MIST : ICE)), g.node(...palm, 5, ICE);
    },
    // ── Making ──────────────────────────────────────────────────────────
    make_page(g, t, e) {
      const parts = [[-64, -62, 128, 16, -40, -90], [-64, -40, 128, 44, 130, 0], [-64, 10, 39, 52, -120, 40], [-19.5, 10, 39, 52, 0, 120], [25, 10, 39, 52, 120, 90]];
      const c = e ? 9 : (t * 1.6) % 8;
      parts.forEach(([x, y, w, h, fx, fy], i) => { // the pieces fly in and become a page
        const s = back(clamp(c - i * 0.7)), a = clamp(c - i * 0.7) * (e ? 1 : 1 - span(c, 7, 8));
        g.box(mix(x + fx, x, s), mix(y + fy, y, s), w, h, 5, { fill: [ICE, SKY, LILAC, ICE, MINT][i], stroke: [ICE, SKY, LILAC, ICE, MINT][i], inside: 0.22, alpha: a });
      });
      g.box(-74, -72, 148, 144, 10, { stroke: SNOW, alpha: e ? out(e) : 0.25, wide: e ? 3 : 1.4 });
    },
    change_page(g, t, e) {
      const c = e ? 1 : smooth(0.5 - 0.5 * cos(t * 1.8)); // the same pieces, another order and another colour
      const a = [[-66, -60, 132, 36], [-66, -16, 62, 76], [4, -16, 62, 76]], b = [[-66, -60, 50, 120], [-8, -60, 74, 56], [-8, 4, 74, 56]];
      const from = [MIST, SKY, ICE], to = [LILAC, MINT, SUN];
      a.forEach((p, i) => { const q = p.map((v, n) => mix(v, b[i][n], c)); g.box(...q, 7, { fill: from[i], stroke: from[i], inside: 0.2, alpha: 1 - c }), g.box(...q, 7, { fill: to[i], stroke: to[i], inside: 0.26, alpha: c }); });
      const x = mix(-84, 84, e ? 1 : ((t * 1.8) / TAU) % 1);
      g.line([[x, -74], [x, 74]], SNOW, 2, 0.6 * (1 - e));
    },
    write_program(g, t, e, k) {
      g.pen.lineJoin = "round";
      for (const s of [-1, 1]) g.pen.beginPath(), g.ink(SNOW, 4), g.pen.moveTo(s * 58, -66), g.pen.bezierCurveTo(s * 86, -66, s * 58, -8, s * 88, 0), g.pen.bezierCurveTo(s * 58, 8, s * 86, 66, s * 58, 66), g.pen.stroke();
      const nodes = [[0, -52], [-30, -14], [30, -14], [-30, 26], [30, 26], [0, 56]], ties = [[0, 1], [0, 2], [1, 3], [2, 4], [3, 5], [4, 5], [1, 4]], c = e ? 9 : (t * 1.9) % 9;
      ties.forEach(([a, b], i) => { const s = clamp(c - i * 0.8 - 0.4); if (s > 0) g.drawn([nodes[a], nodes[b]], s, ICE, 2.2, 0.8); });
      nodes.forEach(([x, y], i) => { const s = back(clamp(c - i * 0.85)); if (s > 0) i % 5 ? g.box(x - 9 * s, y - 7 * s, 18 * s, 14 * s, 4, { fill: ICE, stroke: ICE, inside: 0.35 }) : g.node(x, y, 6 * s, e && i ? (k.ok === false ? ROSE : MINT) : ICE); });
    },
    change_program(g, t, e) {
      const c = e ? 1 : smooth(span((t % 2) / 2, 0.15, 0.7));
      for (let i = 0; i < 5; i++) if (i !== 2) g.line([[-46, -48 + i * 24], [30 - (i % 2) * 22, -48 + i * 24]], ICE, 6, 0.45), g.dot(-62, -48 + i * 24, 3, MIST, 0.6);
      g.at(mix(0, -120, c), 0, 0, 1, () => (g.line([[-46, 0], [40, 0]], ROSE, 7, 1 - c), g.line([[-66, 0], [-58, 0]], ROSE, 3.4, 1 - c))); // the wrong line leaves, the right one takes its place
      g.at(mix(120, 0, c), 0, 0, 1, () => (g.line([[-46, 0], [54, 0]], MINT, 7, c), g.line([[-67, 0], [-57, 0]], MINT, 3.4, c), g.line([[-62, -5], [-62, 5]], MINT, 3.4, c)));
      g.glow(0, 0, 60, MINT, c * 0.35);
    },
    run_workflow(g, t, e) {
      const at = [[-68, 0], [0, -36], [0, 36], [68, 0]], ties = [[0, 1], [0, 2], [1, 3], [2, 3]], c = e ? 1 : (t * 0.6) % 1;
      ties.forEach(([a, b], i) => { const p = at[a], q = at[b], part = i < 2 ? span(c, 0, 0.5) : span(c, 0.5, 1); g.pen.beginPath(), g.ink(MIST, 2, 0.5), g.pen.moveTo(...p), g.pen.bezierCurveTo((p[0] + q[0]) / 2, p[1], (p[0] + q[0]) / 2, q[1], ...q), g.pen.stroke(); if (!e && part > 0 && part < 1) { const s = smooth(part); g.node(mix(p[0], q[0], part), mix(p[1], q[1], s), 4, SUN); } });
      at.forEach(([x, y], i) => { const on = e ? 1 : clamp(1 - abs(c - [0, 0.5, 0.5, 1][i]) * 5); g.box(x - 16, y - 16, 32, 32, 9, { fill: SUN, stroke: on > 0.3 ? SUN : ICE, inside: 0.06 + on * 0.5, wide: 2.4 }); });
    },
    calculate(g, t, e) {
      const c = e ? 1 : smooth(span((t % 1.9) / 1.9, 0.15, 0.7)); // three and four come together and are seven
      for (let i = 0; i < 7; i++) {
        const left = i < 3, a = left ? [-52 + (i % 2) * 22 - (i === 2) * -11, -14 + floor(i / 2) * 24] : [34 + ((i - 3) % 2) * 24, -16 + floor((i - 3) / 2) * 26];
        const turn = (i / 6) * TAU, b = i === 6 ? [0, 0] : [cos(turn) * 27, sin(turn) * 27];
        g.node(mix(a[0], b[0], c), mix(a[1], b[1], c), 6.4, left ? ICE : LILAC);
      }
      g.line([[-9, 0], [9, 0]], SNOW, 4, 1 - c * 1.6), g.line([[0, -9], [0, 9]], SNOW, 4, 1 - c * 1.6);
      g.ring(0, 0, 44, SNOW, 2.4, span(c, 0.7, 1));
      for (const y of [58, 66]) g.line([[-15 * c, y], [15 * c, y]], SNOW, 3, c);
    },
    // ── Memory ──────────────────────────────────────────────────────────
    work_on_screen(g, t, e, k) { // eyes, then a hand, then eyes again
      screen(g, -8, ICE);
      const spots = [[-38, -30], [30, -34], [-14, 2], [38, 18]], c = e ? 4 : (t * 0.8) % 4.4, i = min(3, floor(c)), part = clamp(c - i);
      spots.forEach(([x, y], n) => (g.box(x - 13, y - 7, 26, 14, 4, { fill: n < c ? MINT : ICE, stroke: n < c ? MINT : ICE, wide: 1.6, alpha: n < c ? 0.95 : 0.35, inside: n < c ? 0.45 : 0.08 }), n && g.line([spots[n - 1], spots[n]], MIST, 1.2, 0.25)));
      if (e) return void g.glow(0, -6, 46, k.ok === false ? ROSE : MINT, 0.5);
      const from = spots[max(0, i - 1)], to = spots[i], m = smooth(part * 1.5), x = mix(from[0], to[0], m), y = mix(from[1], to[1], m);
      g.line([[x, y], [x + 7, y + 15], [x + 10, y + 9], [x + 16, y + 8], [x, y]], SNOW, 2.4);
      if (part > 0.66) g.ring(to[0], to[1], (part - 0.66) * 62, SUN, 2.4, 1 - (part - 0.66) * 2.9);
      g.line([[-58, -48 + ((t * 40) % 76)], [58, -48 + ((t * 40) % 76)]], ICE, 1.4, 0.35);
    },
    browser_tab(g, t, e) {
      windowed(g, -70, -42, 140, 92, ICE, 1);
      const n = e ? 2 : floor(t * 1.1) % 3, slide = e ? 1 : smooth((t * 1.1) % 1 * 1.8);
      for (let i = 0; i < 3; i++) g.box(-64 + i * 42, -60, 38, 18, 6, { fill: i === n ? SUN : ICE, stroke: i === n ? SUN : ICE, wide: i === n ? 2.2 : 1.3, alpha: i === n ? 1 : 0.4, inside: i === n ? 0.35 : 0.08 });
      for (let i = 0; i < 4; i++) g.line([[-54, -20 + i * 16], [mix(-54, 48 - i * 17, slide), -20 + i * 16]], i ? MIST : SNOW, 3, 0.75);
    },
    my_log(g, t, e) { // a page that writes itself, with a mark for what went right and what went wrong
      sheet(g, -46, -68, 92, 136, SNOW);
      const c = e ? 7 : (t * 1.6) % 8;
      for (let i = 0; i < 6; i++) {
        const y = -46 + i * 19, on = clamp(c - i), bad = i === 2 || i === 4;
        if (!on) continue;
        g.dot(-33, y, 3.6, bad ? ROSE : MINT, on);
        g.line([[-22, y], [mix(-22, 34 - rnd(i) * 22, on), y]], SNOW, 2.6, 0.9);
        if (on < 1) g.node(mix(-22, 34 - rnd(i) * 22, on), y, 3.4, SUN);
      }
      g.line([[-33, -46], [-33, 49]], MIST, 1.2, 0.3);
    },
    where_is(g, t, e) { // through one folder after the other to the place itself
      const c = e ? 3 : (t * 1.2) % 3.6, at = [[-54, -34, 30], [-14, -4, 30], [26, 26, 30]];
      at.forEach(([x, y, s], i) => folder(g, x, y, s, i < c ? SUN : ICE, i < c ? 1 : 0.35, clamp(c - i)));
      for (let i = 0; i < 2; i++) g.drawn([[at[i][0] + 14, at[i][1] + 16], [at[i][0] + 14, at[i + 1][1]], [at[i + 1][0] - 18, at[i + 1][1]]], clamp(c - i - 0.4) * 1.7, SUN, 2.4, 0.9);
      if (c > 2.6) g.ring(26, 26, 26 + 5 * sin(t * 5), MINT, 2.6, 0.9), g.node(26, 26, 5, MINT);
    },
    unpack(g, t, e) {
      const c = e ? 1 : smooth(span((t % 2.4) / 2.4, 0.08, 0.7));
      g.box(-30, 4, 60, 48, 8, { fill: SUN, stroke: SUN, wide: 2.4, alpha: 1, inside: 0.22 });
      g.line([[-30, 18], [30, 18]], SUN, 1.6, 0.6);
      g.line([[-30, 4], [mix(-30, -52, c), mix(4, -14, c)]], SUN, 2.6), g.line([[30, 4], [mix(30, 52, c), mix(4, -14, c)]], SUN, 2.6);
      [[-50, -44], [-18, -66], [18, -62], [50, -40]].forEach(([x, y], i) => { const m = back(clamp(c * 1.6 - i * 0.18)); if (m > 0.02) sheet(g, mix(-9, x - 11, m), mix(10, y - 14, m), 22, 28, [ICE, MINT, LILAC, SNOW][i], min(1, m * 1.4), 5); });
    },
    take_screenshot(g, t, e) {
      screen(g, -8, ICE);
      const c = e ? 1 : (t % 1.9) / 1.9, s = mix(1.18, 0.84, smooth(c * 2.4)), w = 60 * s, h = 38 * s;
      for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) g.line([[a * w, -8 + b * (h - 13)], [a * w, -8 + b * h], [a * (w - 15), -8 + b * h]], SNOW, 3.2);
      const flash = e ? 0 : clamp(1 - abs(c - 0.5) * 9);
      if (flash) g.box(-64, -50, 128, 84, 10, { fill: SNOW, stroke: SNOW, wide: 1, alpha: flash, inside: flash * 0.8 });
      g.glow(0, -8, 40, SNOW, 0.18 + flash * 0.6);
    },
    bring_back(g, t, e) { // a star comes back out of the drawer
      g.box(-52, 26, 104, 36, 8, { fill: LILAC, stroke: LILAC, wide: 2.2, alpha: 0.95, inside: 0.16 }), g.line([[-14, 44], [14, 44]], LILAC, 3);
      const c = e ? 1 : smooth(span((t % 2.3) / 2.3, 0.1, 0.72)), y = mix(30, -40, c);
      g.drawn([[0, 26], [0, y]], 1, LILAC, 1.6, 0.4), g.node(0, y, 5 + c * 5, SUN), g.glow(0, y, 24 + c * 22, SUN, 0.7);
      for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU + 0.3, r = mix(4, 30, clamp(c * 1.5 - 0.5)); g.line([[cos(a) * 14, y + sin(a) * 14], [cos(a) * r, y + sin(a) * r]], SUN, 2, c); }
    },
    memory_check(g, t, e, k) { // each star is looked at, one by one
      const c = e ? 10 : (t * 5) % 11.5;
      TIES.forEach(([a, b]) => g.line([SKY_OF_STARS[a], SKY_OF_STARS[b]], MIST, 1.3, 0.35));
      SKY_OF_STARS.forEach(([x, y], i) => (i < c ? (g.line([[x - 6, y], [x - 1.5, y + 5], [x + 7, y - 6]], k.ok === false && i === 6 ? ROSE : MINT, 2.8)) : g.dot(x, y, 2.8, MIST, 0.7)));
      if (e || c >= 10) return;
      const [x, y] = SKY_OF_STARS[floor(c)];
      g.ring(x, y, 15, SUN, 2.4, 0.95), g.line([[x + 11, y + 11], [x + 21, y + 21]], SUN, 3.4);
    },
    draw_picture(g, t, e) { // a brush lays colour after colour into an empty frame
      g.box(-62, -50, 124, 92, 8, { fill: SNOW, stroke: SNOW, wide: 2.4, alpha: 0.95, inside: 0.06 });
      const c = e ? 4 : (t * 0.9) % 4.6, rows = [[ICE, -30, 7], [LILAC, -10, 11], [MINT, 12, 9], [SUN, 30, 5]];
      rows.forEach(([color, y, w], i) => { const on = clamp(c - i); if (!on) return; const p = []; for (let n = 0; n <= 14 * on; n++) p.push([-50 + n * 7.1, y + sin(n * 0.9 + i) * w]); p.length > 1 && g.line(p, color, 7, 0.85); if (on < 1 && p.length) { const [x, y2] = p.at(-1); g.line([[x + 4, y2 - 4], [x + 24, y2 - 32]], SNOW, 4), g.node(x, y2, 4, color); } });
    },
    sharpen_picture(g, t, e) { // large grains on one side, fine ones on the other
      const cut = e ? 62 : -62 + ((t * 0.55) % 1.2) * 124;
      for (let i = 0; i < 6; i++) for (let j = 0; j < 5; j++) { const x = -60 + i * 20, y = -48 + j * 20, v = 0.15 + 0.7 * rnd(i * 5 + j); if (x > cut) g.box(x, y, 19, 19, 2, { fill: MIST, stroke: MIST, wide: 0.6, alpha: v * 0.7, inside: v * 0.5 }); }
      if (cut > -58) g.box(-62, -50, min(124, cut + 62), 102, 8, { fill: ICE, stroke: ICE, wide: 2, alpha: 1, inside: 0.1 });
      for (let i = 0; i < 9; i++) { const x = -52 + i * 13; if (x < cut) g.line([[x, 38], [x + 7, 8 - 26 * rnd(i)], [x + 14, 38]], i % 2 ? MINT : SNOW, 1.6, 0.9); }
      if (!e) g.line([[cut, -60], [cut, 62]], SUN, 2.6, 0.95);
    },
    model_ranking(g, t, e) {
      const high = [58, 92, 40, 74, 26], c = e ? 1 : out(clamp((t % 3) / 1.3));
      high.forEach((h, i) => g.box(-60 + i * 25, 52 - h * c, 19, h * c, 5, { fill: i === 1 ? SUN : ICE, stroke: i === 1 ? SUN : ICE, wide: i === 1 ? 2.4 : 1.6, alpha: i === 1 ? 1 : 0.7, inside: i === 1 ? 0.4 : 0.14 }));
      if (c > 0.9) g.ring(-25.5, 52 - 92 * c - 13, 8, SUN, 2.6, (c - 0.9) * 10), g.glow(-25.5, 52 - 92 * c - 13, 20, SUN, 0.6);
    },
    open_helper(g, t, e) { // a friend's hand comes to help
      const c = e ? 1 : smooth(span((t % 2.4) / 2.4, 0.05, 0.6)), x = mix(74, 26, c);
      g.node(-26, 0, 13, ICE), g.ring(-26, 0, 22, ICE, 2, 0.6);
      g.node(x, 0, 11, MINT), g.ring(x, 0, 19, MINT, 2, 0.4 + c * 0.4);
      g.drawn([[-10, 0], [x - 14, 0]], c, SNOW, 3, c);
      for (let i = 0; i < 8; i++) { const a = (i / 8) * TAU, r = 20 + 16 * clamp(c * 2 - 1); g.dot(cos(a) * r, sin(a) * r, 2, SUN, clamp(c * 2 - 1)); }
    },
    brain_exam(g, t, e, k) { // questions come one after the other, and each gets its mark
      const c = e ? 9 : (t * 2.1) % 10.2;
      for (let i = 0; i < 9; i++) {
        const x = -48 + (i % 3) * 48, y = -48 + floor(i / 3) * 48, on = clamp(c - i), bad = i === 5 && k.ok !== true;
        g.box(x - 18, y - 18, 36, 36, 9, { fill: on ? (bad ? ROSE : MINT) : ICE, stroke: on ? (bad ? ROSE : MINT) : ICE, wide: 1.8, alpha: 0.35 + on * 0.6, inside: 0.06 + on * 0.2 });
        if (on) bad ? (g.line([[x - 7, y - 7], [x + 7, y + 7]], ROSE, 3, on), g.line([[x + 7, y - 7], [x - 7, y + 7]], ROSE, 3, on)) : g.drawn([[x - 9, y], [x - 2, y + 7], [x + 9, y - 7]], on, MINT, 3);
      }
    },
    research(g, t, e) { // three rounds, each wider, and what is found is carried to the middle
      const c = e ? 3 : (t * 0.75) % 3.3, turn = t * 0.5;
      for (let r = 0; r < 3; r++) {
        const on = clamp(c - r), R = 26 + r * 20;
        g.ring(0, 0, R, [ICE, LILAC, MINT][r], 2, on * 0.8);
        for (let i = 0; i < 3 + r; i++) { const a = (i / (3 + r)) * TAU + turn * (r % 2 ? -1 : 1) + r, give = clamp(on * 2 - 1), q = mix(R, 10, give * give); if (on > 0.15) g.node(cos(a) * q, sin(a) * q, 3.6 - give, [ICE, LILAC, MINT][r]); }
      }
      g.node(0, 0, 6 + c * 2.4, SUN), g.glow(0, 0, 18 + c * 10, SUN, 0.7);
    },
    is_open(g, t, e) { // two windows, one over the other, and an eye that finds the one behind
      const c = e ? 1 : 0.5 - 0.5 * cos(t * 2.2);
      g.box(-62, -46, 82, 60, 8, { fill: ICE, stroke: ICE, wide: 2, alpha: 0.4 + 0.6 * c, inside: 0.1 + 0.16 * c }), g.box(-24, -16, 82, 60, 8, { fill: MIST, stroke: MIST, wide: 2, alpha: 1 - 0.45 * c, inside: 0.2 });
      const x = mix(40, -40, c), y = mix(24, -26, c);
      g.glow(x, y, 34, SUN, 0.6), g.ring(x, y, 13, SUN, 3), g.line([[x + 10, y + 10], [x + 22, y + 22]], SUN, 4);
    },
    find_pattern(g, t, e) { // a row of steps that grow by a rule, and the next one falls into its place
      const c = e ? 1 : span((t % 2.6) / 2.6, 0.1, 0.75);
      for (let i = 0; i < 5; i++) {
        const last = i === 4, on = last ? back(span(c, 0.72, 1)) : smooth(span(c, i * 0.14, i * 0.14 + 0.2)), tall = 14 + i * i * 5, x = -58 + i * 26;
        g.box(x, 56 - tall * on, 18, max(1, tall * on), 4, { fill: last ? SUN : ICE, stroke: last ? SUN : ICE, wide: 2, alpha: on, inside: 0.24 });
        if (i) g.drawn([[x - 17, 48 - (14 + (i - 1) ** 2 * 5)], [x + 9, 48 - tall]], on, last ? SUN : LILAC, 2.4, on * 0.9);
      }
      g.glow(55, 56 - 94, 26, SUN, span(c, 0.8, 1));
    },
    learn_pattern(g, t, e) { // two pairs go in, and their rule comes out as a key
      const c = e ? 1 : smooth(span((t % 2.8) / 2.8, 0.08, 0.7));
      for (let i = 0; i < 2; i++) { const y = -46 + i * 34, x = mix(-62, -34, c); g.box(x, y, 26, 20, 5, { fill: ICE, stroke: ICE, wide: 1.8, alpha: 1 - c * 0.5, inside: 0.16 }), g.line([[x + 32, y + 10], [x + 44, y + 10]], MIST, 2.4, 1 - c * 0.5), g.box(x + 50, y, 26, 20, 5, { fill: MINT, stroke: MINT, wide: 1.8, alpha: 1 - c * 0.5, inside: 0.16 }); }
      g.ring(-24, 42, 13 * c, SUN, 4, c), g.drawn([[-11, 42], [44, 42]], c, SUN, 4, c), g.line([[30, 42], [30, 42 + 12 * c]], SUN, 4, c), g.line([[42, 42], [42, 42 + 15 * c]], SUN, 4, c);
      g.glow(8, 42, 46, SUN, c * 0.35);
    },
    use_pattern(g, t, e) { // one thing after the other goes through the rule and comes out in its new form
      const turn = e ? 0 : t * 0.9;
      g.ring(0, 0, 27, SUN, 3, 0.9), g.ring(0, 0, 11, SUN, 2.4, 0.7);
      for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU + turn; g.line([[cos(a) * 27, sin(a) * 27], [cos(a) * 34, sin(a) * 34]], SUN, 5, 0.9); }
      for (let i = 0; i < 4; i++) {
        const x = e ? -66 + i * 44 : (((t * 34 + i * 44) % 176) + 176) % 176 - 88, inside = abs(x) < 30;
        if (!inside) x < 0 ? g.box(x - 8, -8, 16, 16, 3, { fill: ICE, stroke: ICE, wide: 2, alpha: span(x, -88, -70), inside: 0.2 }) : (g.dot(x, 0, 9, MINT, span(88 - x, 0, 18)), g.glow(x, 0, 20, MINT, 0.4 * span(88 - x, 0, 18)));
      }
    },
    install_program(g, t, e, k) { // a parcel comes down, opens, and stands there as a program
      const c = e ? 1 : span((t % 2.8) / 2.8, 0.04, 0.9), fall = smooth(span(c, 0, 0.45)), open_ = smooth(span(c, 0.5, 0.75)), y = mix(-70, 14, fall), bad = k.ok === false;
      g.line([[-60, 52], [60, 52]], MIST, 2.4, 0.6);
      g.box(-30, y - 22, 60, 60, 8, { fill: SUN, stroke: SUN, wide: 2.4, alpha: 1 - open_ * 0.75, inside: 0.2 }), g.line([[0, y - 22], [0, y + 38]], SUN, 2, 1 - open_);
      if (open_) g.box(-26 * open_, 10 - 26 * open_, 52 * open_, 52 * open_, 12, { fill: bad ? ROSE : MINT, stroke: bad ? ROSE : MINT, wide: 2.6, alpha: open_, inside: 0.3 }), g.line(bad ? [[-9, 1], [9, 19]] : [[-11, 10], [-3, 18], [12, 0]], SNOW, 4, span(c, 0.75, 1));
    },
    find_program(g, t, e) { // three programs on a shelf, and a light that tries each
      const n = e ? 1 : floor(t * 1.6) % 3;
      g.line([[-72, 34], [72, 34]], MIST, 3, 0.8);
      [-50, 0, 50].forEach((x, i) => { const on = i === n; g.box(x - 18, -6 - (on ? 6 : 0), 36, 36, 9, { fill: on ? SUN : ICE, stroke: on ? SUN : ICE, wide: on ? 2.6 : 1.6, alpha: on ? 1 : 0.55, inside: on ? 0.35 : 0.1 }); if (on) g.ring(x, 6, 29, SUN, 2.4, 0.8), g.line([[x + 20, 27], [x + 32, 40]], SUN, 4); });
    },
    installed_book(g, t, e) { // a book in which every program has its line
      const c = e ? 5 : (t * 2) % 6.4;
      for (const side of [-1, 1]) g.line([[0, -44], [side * 60, -50], [side * 60, 42], [0, 48]], ICE, 2.4, 0.9, true);
      for (let i = 0; i < 5; i++) { const on = clamp(c - i), x = i % 2 ? 12 : -50, y = -30 + floor(i / 2) * 24; g.box(x, y, 11, 11, 3, { fill: MINT, stroke: MINT, wide: 1.6, alpha: on, inside: 0.4 }), g.line([[x + 17, y + 6], [x + 17 + 20 * on, y + 6]], SNOW, 3, on); }
    },
    knowledge_graph(g, t, e) { // points find each other, line by line, until all of it hangs together
      const at = [[-58, -20], [-24, -48], [14, -30], [56, -42], [-40, 26], [2, 12], [44, 14], [-8, 50], [34, 48]], ties = [[0, 1], [1, 2], [2, 3], [0, 4], [4, 5], [2, 5], [5, 6], [3, 6], [5, 7], [7, 8], [6, 8]];
      const c = e ? ties.length : ((t * 3.2) % (ties.length + 3));
      ties.forEach(([a, b], i) => { const on = clamp(c - i); on > 0 && g.line([at[a], [mix(at[a][0], at[b][0], on), mix(at[a][1], at[b][1], on)]], LILAC, 2, 0.85); });
      at.forEach(([x, y], i) => { const on = ties.some(([a, b], k) => c > k && (a === i || b === i)); g.node(x, y, i === 5 ? 7 : 4.5, on ? (i === 5 ? SUN : ICE) : MIST, on ? 1 : 0.4); });
    },
    what_sounds(g, t, e) { // waves come from three places, and the ear finds the one that sounds
      const c = e ? 1 : smooth(span((t % 2.4) / 2.4, 0.2, 0.8));
      [[-52, -26], [54, -14], [-20, 44]].forEach(([x, y], i) => { const on = i === 1; for (let k = 0; k < 3; k++) { const r = 8 + ((t * 0.8 + k / 3) % 1) * 28; g.ring(x, y, r, on ? SUN : MIST, 2, (on ? 0.9 : 0.35) * (1 - (r - 8) / 28)); } g.node(x, y, on ? 6 : 4, on ? SUN : MIST, on ? 1 : 0.6); });
      g.ring(mix(-40, 54, c), mix(10, -14, c), 24, SNOW, 3, 0.95), g.line([[mix(-40, 54, c) + 17, mix(10, -14, c) + 17], [mix(-40, 54, c) + 34, mix(10, -14, c) + 34]], SNOW, 5, 0.95);
    },
    empty_folders(g, t, e) { // frames without anything in them, and a light that finds them one by one
      const n = e ? 3 : floor(t * 1.5) % 3;
      [-54, 0, 54].forEach((x, i) => { const on = i <= n; g.box(x - 20, -14, 40, 34, 6, { fill: on ? SUN : ICE, stroke: on ? SUN : ICE, wide: 2, alpha: on ? 1 : 0.5, inside: on ? 0.14 : 0.05 }), g.line([[x - 20, -14], [x - 14, -22], [x - 2, -22], [x + 2, -14]], on ? SUN : ICE, 2, on ? 1 : 0.5); });
      if (!e) g.glow(-54 + n * 54, 2, 34, SUN, 0.5);
    },
    browser_profile(g, t, e) { // several people behind one window, and one of them steps to the front
      const c = e ? 1 : smooth(span((t % 2.4) / 2.4, 0.1, 0.7));
      g.box(-66, -46, 132, 92, 10, { fill: ICE, stroke: ICE, wide: 2, alpha: 0.8, inside: 0.06 }), g.line([[-66, -28], [66, -28]], ICE, 1.6, 0.6);
      [-38, 0, 38].forEach((x, i) => { const on = i === 1 ? c : 0, r = 9 + on * 5, color = on > 0.5 ? MINT : MIST; g.ring(x, -2, r, color, 2.4, 0.6 + on * 0.4), g.ring(x, 26 + on * 5, r * 1.5, color, 2.4, 0.6 + on * 0.4, PI, TAU); });
      g.glow(0, 8, 40, MINT, 0.45 * c);
    },
    learn_tool(g, t, e) { // an open manual; line after line goes over into a small card beside it
      const c = e ? 4 : (t * 1.4) % 4.5;
      for (const side of [-1, 1]) g.line([[-26, -36], [-26 + side * 40, -42], [-26 + side * 40, 32], [-26, 40]], LILAC, 2.2, 0.9, true);
      for (let i = 0; i < 4; i++) { const y = -24 + i * 14, on = clamp(c - i); g.line([[-58, y], [-34, y - 1]], MIST, 2, 0.7), g.line([[34, y], [34 + 32 * on, y]], MINT, 3, on), on > 0 && on < 1 && g.node(mix(-34, 34, on), y - 14 * sin(on * PI), 3.5, SUN); }
      g.box(26, -38, 48, 66, 7, { fill: MINT, stroke: MINT, wide: 1.8, alpha: 0.85, inside: 0.06 });
    },
    how_to(g, t, e) { // many pages, and out of three of them one way is drawn
      const c = e ? 1 : (t % 3) / 3;
      for (let i = 0; i < 5; i++) { const x = -72 + i * 36, on = i % 2 === 0; g.box(x - 13, -56, 26, 34, 4, { fill: on ? SUN : MIST, stroke: on ? SUN : MIST, wide: 1.8, alpha: on ? 0.95 : 0.4, inside: 0.08 }), on && g.line([[x, -20], [mix(x, 0, span(c, 0.1, 0.5)), mix(-20, 14, span(c, 0.1, 0.5))]], SUN, 2.4, 0.8); }
      g.line([[0, 14], [0, mix(14, 32, span(c, 0.5, 0.65))], [mix(0, 56, span(c, 0.65, 0.9)), 32]], MINT, 5, span(c, 0.5, 0.55)), g.node(56, 32, 7 * span(c, 0.88, 1), MINT), g.glow(0, 14, 30, SUN, 0.4);
    },
    explain_error(g, t, e) { // lines of an output; a lens goes down, one line is red, and it turns green
      const c = e ? 4 : (t * 1.1) % 4.4, at = mix(-46, 6, clamp(c / 1.6)), well = clamp(c - 2.6);
      for (let i = 0; i < 6; i++) { const y = -46 + i * 17.3, hit = i === 3; g.line([[-66, y], [hit ? 40 : [44, 18, 52, 0, 30, 12][i], y]], hit ? (well > 0.5 ? MINT : SUN) : MIST, hit ? 5 : 3, hit ? 0.95 : 0.4); }
      if (well < 1) g.node(20, at, 17 * (1 - well), ICE), g.line([[32, at + 12], [50, at + 30]], ICE, 5, 1 - well);
      else g.line([[50, 2], [58, 11], [74, -10]], MINT, 5, 1);
      g.glow(0, 6, 46, well > 0.5 ? MINT : SUN, 0.28);
    },
    install_by_guide(g, t, e) { // steps go up one by one, and at the top the thing stands
      const c = e ? 4 : (t * 1.2) % 4.8;
      for (let i = 0; i < 4; i++) { const on = clamp(c - i), x = -70 + i * 36, y = 40 - i * 22; g.line([[x, y], [x + 36 * on, y], ...(i < 3 && on >= 1 ? [[x + 36, y - 22]] : [])], on >= 1 ? MINT : ICE, 4, 0.3 + 0.7 * on), g.node(x + 18, y - 10, 4 * on, SUN); }
      const last = clamp(c - 3.4); g.box(46, -62, 28, 28, 5, { fill: SUN, stroke: SUN, wide: 2.4, alpha: last, inside: 0.3 }), g.glow(60, -48, 44, SUN, 0.5 * last);
    },
    teach_me(g, t, e) { // lamps on a string are hung up, and the first is lit
      const c = e ? 1 : smooth(span((t % 3.2) / 3.2, 0.05, 0.8)), at = (i) => [-72 + i * 29, -14 + sin((i / 5) * PI) * 34];
      g.line(Array.from({ length: 26 }, (_, i) => at((i / 25) * 5 * c)), MIST, 2.2, 0.8);
      for (let i = 0; i < 6; i++) { const [x, y] = at(i), on = clamp(c * 6 - i); g.line([[x, y], [x, y + 9]], MIST, 1.8, on), g.ring(x, y + 18, 9 * on, i ? ICE : SUN, 2.2, on), i || (g.node(x, y + 18, 6, SUN), g.glow(x, y + 18, 34, SUN, 0.7 * on)); }
    },
    lesson(g, t, e) { // the light goes on to the next lamp
      const n = e ? 6 : floor((t * 0.9) % 6), k = e ? 1 : smooth(span((t * 0.9) % 1, 0.4, 1)), at = (i) => [-72 + i * 29, -14 + sin((i / 5) * PI) * 34];
      g.line(Array.from({ length: 26 }, (_, i) => at((i / 25) * 5)), MIST, 2.2, 0.8);
      for (let i = 0; i < 6; i++) { const [x, y] = at(i), on = i < n ? 1 : i === n ? k : 0; g.line([[x, y], [x, y + 9]], MIST, 1.8, 1), g.ring(x, y + 18, 9, on > 0.5 ? SUN : ICE, 2.2, 0.9), on > 0 && (g.node(x, y + 18, 6 * on, SUN), g.glow(x, y + 18, 32, SUN, 0.6 * on)); }
    },
    review(g, t, e) { // the same lamp is lit again, each time after a longer while, and stays bright longer
      const c = e ? 1 : (t % 4) / 4, x = -80 + c * 160, marks = [-80, -52, -8, 62];
      g.line([[-80, 40], [80, 40]], MIST, 2, 0.6), g.line(Array.from({ length: 60 }, (_, i) => { const a = -80 + i * 2.7, k = marks.filter((m) => m <= a).length; return [a, 34 - 70 * Math.exp(-(a - (marks[k - 1] ?? -80)) / (14 * k * k))]; }).filter(([a]) => a <= x), SUN, 3, 1);
      marks.forEach((m) => m <= x && (g.node(m, 40, 5, MINT), g.glow(m, 40, 20, MINT, 0.5)));
    },
    find_addon(g, t, e) { // sockets of many shapes, and a glass goes over them
      const x = e ? 24 : -60 + ((t * 40) % 128);
      for (let i = 0; i < 6; i++) { const a = -62 + i * 25, near = max(0, 1 - Math.abs(a - x) / 24); g.box(a - 9, -12, 18, 24, 5, { fill: near > 0.5 ? MINT : ICE, stroke: near > 0.5 ? MINT : ICE, wide: 2, alpha: 0.5 + near * 0.5, inside: 0.08 }), g.line([[a - 3.5, -4], [a - 3.5, 3]], MIST, 2, 0.8), g.line([[a + 3.5, -4], [a + 3.5, 3]], MIST, 2, 0.8); }
      g.ring(x, 0, 28, SUN, 3.5, 1), g.line([[x + 20, 20], [x + 40, 40]], SUN, 6, 1);
    },
    connect(g, t, e) { // a plug goes into its socket, and light runs through the line
      const c = e ? 1 : smooth(span((t % 2.6) / 2.6, 0.05, 0.5)), x = mix(-34, 0, c), run = e ? 1 : span((t % 2.6) / 2.6, 0.5, 0.95);
      g.line([[-90, 0], [x - 26, 0]], ICE, 4, 0.9), g.box(x - 26, -16, 26, 32, 6, { fill: ICE, stroke: ICE, wide: 2.4, alpha: 1, inside: 0.12 }), g.line([[x, -7], [x + 12, -7]], SNOW, 3.5, 1), g.line([[x, 7], [x + 12, 7]], SNOW, 3.5, 1);
      g.box(12, -22, 30, 44, 8, { fill: MINT, stroke: MINT, wide: 2.4, alpha: 1, inside: 0.1 }), g.line([[42, 0], [90, 0]], MINT, 4, 0.9), run > 0 && run < 1 && g.node(mix(-90, 90, run), 0, 6, SUN), g.glow(20, 0, 46, MINT, 0.4 * c);
    },
    use_connection(g, t, e) { // a wish goes out through the line, and an answer comes back
      const c = e ? 1 : (t % 2) / 2, out = c < 0.5, x = out ? mix(-46, 46, c * 2) : mix(46, -46, c * 2 - 1);
      g.ring(-64, 0, 17, ICE, 2.6, 1), g.box(46, -20, 38, 40, 8, { fill: MINT, stroke: MINT, wide: 2.4, alpha: 1, inside: 0.1 }), g.line([[-46, 0], [46, 0]], MIST, 2, 0.6), g.node(x, 0, 6, out ? SUN : MINT), g.glow(x, 0, 26, out ? SUN : MINT, 0.6);
    },
    add_plugin(g, t, e) { // a new leaf is put into the book
      const c = e ? 1 : smooth(span((t % 2.4) / 2.4, 0.05, 0.75)), y = mix(-70, -8, c);
      for (const side of [-1, 1]) g.line([[0, -20], [side * 52, -27], [side * 52, 44], [0, 52]], LILAC, 2.4, 0.95, true);
      g.box(8, y - 12, 38, 46, 4, { fill: SUN, stroke: SUN, wide: 2, alpha: 1, inside: 0.16 }); for (let i = 0; i < 3; i++) g.line([[15, y + i * 10], [39 - i * 5, y + i * 10]], SUN, 2.2, 0.9); g.glow(27, y + 10, 36, SUN, 0.4 * c);
    },
    use_skill(g, t, e) { // the book opens at the right page, and a line of it is marked
      const c = e ? 1 : (t % 2.2) / 2.2;
      for (const side of [-1, 1]) { g.line([[0, -36], [side * 56, -43], [side * 56, 34], [0, 42]], LILAC, 2.6, 0.95, true); for (let i = 0; i < 4; i++) g.line([[side * 10, -22 + i * 15], [side * 46, -26 + i * 15]], MIST, 2, 0.6); }
      g.line([[10, 8], [mix(10, 46, smooth(c)), mix(8, 4, smooth(c))]], SUN, 7, 0.75), g.glow(28, 6, 34, SUN, 0.4 * c);
    },
    use_tool(g, t, e) { // a hand tool turns a bolt, by the mark on the page
      const c = e ? 1 : (t % 1.8) / 1.8, a = -0.9 + smooth(c) * 1.8;
      const six = (r, w) => Array.from({ length: 6 }, (_, i) => [cos(w + (i / 6) * TAU) * r, sin(w + (i / 6) * TAU) * r]);
      g.line(six(15, a), SUN, 3, 1, true), g.ring(0, 0, 27, ICE, 4, 0.95, a + 0.5, a + TAU - 0.5), g.line([[cos(a + PI) * 27, sin(a + PI) * 27], [cos(a + PI) * 80, sin(a + PI) * 80]], ICE, 7, 0.95);
      g.ring(0, 0, 46, MINT, 2, 0.8, -0.9, a), g.node(cos(a) * 46, sin(a) * 46, 4, MINT);
    },
    install_from_manual(g, t, e) { // a parcel comes down into a room of its own, and the door is shut
      const c = e ? 1 : smooth(span((t % 2.6) / 2.6, 0.05, 0.7)), y = mix(-74, 14, c);
      g.box(-38, -14, 76, 60, 9, { fill: ICE, stroke: ICE, wide: 2.4, alpha: 0.9, inside: 0.07 });
      g.box(-15, y - 13, 30, 26, 4, { fill: SUN, stroke: SUN, wide: 2.2, alpha: 1, inside: 0.3 }), g.line([[0, y - 13], [0, y + 13]], SUN, 1.8, 0.8);
      g.line([[-38, -14], [mix(-38, 38, span(c, 0.8, 1)), -14]], MINT, 4, span(c, 0.75, 0.9)), g.glow(0, 16, 44, SUN, 0.35 * c);
    },
    rebuild_tool(g, t, e) { // the large one stands behind, and a small one like it grows in front
      const c = e ? 1 : smooth(span((t % 3) / 3, 0.05, 0.85));
      const gear = (x, y, r, w) => Array.from({ length: 32 }, (_, i) => { const a = w + (i / 32) * TAU, q = r * (i % 4 < 2 ? 1 : 0.8); return [x + cos(a) * q, y + sin(a) * q]; });
      g.line(gear(-24, -10, 44, t * 0.25), MIST, 2, 0.55, true), g.ring(-24, -10, 14, MIST, 2, 0.55);
      const mine = gear(40, 24, 26, -t * 0.42); g.line(mine.slice(0, max(2, floor(32 * c))), MINT, 3, 1, c >= 1), g.ring(40, 24, 8, MINT, 2.4, c), g.glow(40, 24, 40, MINT, 0.45 * c);
    },
    set_reminder(g, t, e) { // the hand goes round to the hour, and a bell is hung there
      const c = e ? 1 : smooth(span((t % 2.6) / 2.6, 0.1, 0.8)), a = -PI / 2 + c * 4.1;
      for (let i = 0; i < 12; i++) { const w = (i / 12) * TAU; g.line([[cos(w) * 52, sin(w) * 52], [cos(w) * (i % 3 ? 57 : 60), sin(w) * (i % 3 ? 57 : 60)]], MIST, 2, 0.8); }
      const way = Array.from({ length: 30 }, (_, i) => { const w = -PI / 2 + (i / 29) * c * 4.1; return [cos(w) * 44, sin(w) * 44]; });
      g.line(way, SUN, 5, 0.95), g.line([[0, 0], [cos(a) * 34, sin(a) * 34]], SNOW, 4), g.node(0, 0, 4, SNOW), g.node(cos(a) * 44, sin(a) * 44, 6 + 3 * c, SUN), g.glow(cos(a) * 44, sin(a) * 44, 22, SUN, 0.6 * c);
    },
    agenda(g, t, e) { // a list, and one after the other gets its tick
      const n = e ? 4 : floor((t * 1.3) % 5);
      for (let i = 0; i < 4; i++) { const y = -39 + i * 26, on = i < n; g.ring(-46, y, 8, on ? MINT : ICE, 2.4, 0.95), on && g.node(-46, y, 4.5, MINT), g.line([[-26, y], [30 + (i % 2) * 18, y]], on ? MIST : SNOW, 4, on ? 0.5 : 0.95); }
    },
    my_patterns(g, t, e) { // the same way, walked day after day, becomes a path
      const c = e ? 1 : span((t % 3) / 3, 0.05, 0.85);
      for (let day = 0; day < 4; day++) {
        const on = smooth(span(c, day * 0.2, day * 0.2 + 0.4)), way = Array.from({ length: 13 }, (_, i) => [-66 + i * 11, 34 * sin(i * 0.62 + 0.4) + (rnd(day * 13 + i) - 0.5) * 20 * (1 - day / 3)]);
        g.drawn(way, on, day === 3 ? LILAC : MIST, day === 3 ? 5 : 1.8, day === 3 ? 1 : 0.45);
      }
      for (let i = 0; i < 4; i++) { const k = i * 4, y = 34 * sin(k * 0.62 + 0.4); g.node(-66 + k * 11, y, 4.6, LILAC, span(c, 0.7, 0.95)); }
    },
    follow_work(g, t, e) { // an arrow goes its way over a page, and a light learns the way behind it
      windowed(g, -70, -52, 140, 104, ICE, 0.9);
      const spots = [[-46, 24], [-14, -14], [18, 20], [46, -20]], c = e ? 3 : (t * 0.9) % 3.7, i = min(2, floor(c)), m = smooth(clamp(c - i)), at = c >= 3 ? spots[3] : [mix(spots[i][0], spots[i + 1][0], m), mix(spots[i][1], spots[i + 1][1], m)];
      spots.forEach(([x, y], n) => g.ring(x, y, n <= c ? 11 : 7, n <= c ? SUN : MIST, 2, n <= c ? 0.9 : 0.4));
      g.line([...spots.slice(0, i + 1), at], LILAC, 3, 0.8), g.glow(...at, 16, LILAC, 0.5);
      g.line([at, [at[0] + 6, at[1] + 15], [at[0] + 9, at[1] + 9], [at[0] + 15, at[1] + 8], at], SNOW, 2.4);
    },
    paint_me(g, t, e) { // two currents of colour come from both sides, meet, and light up where they meet
      const c = e ? 1 : smooth(span((t % 3.6) / 3.6, 0.05, 0.85));
      for (const [s, color] of [[-1, MINT], [1, SUN]]) for (let k = 0; k < 3; k++) { const p = []; for (let i = 0; i <= 26; i++) { const x = -78 + i * 6; p.push([x, s * (24 - 24 * Math.exp(-((x / 34) ** 2))) + sin(x * 0.05 + t * 0.7 + k) * 7 + k * 6 * s]); } g.drawn(p, c, color, 3.4 - k, 0.9 - k * 0.25); }
      g.glow(0, 0, 40 * c, SNOW, 0.6 * c), g.dot(0, 0, 5 * c, SNOW, c);
      for (let i = 0; i < 9; i++) g.dot(-70 + rnd(i) * 140, -52 + rnd(i + 30) * 104, 1.8, ICE, c * (0.4 + 0.6 * abs(sin(t * 1.4 + i))));
    },
    builders_book(g, t, e) { // a book opens, and out of its page a thing rises as a drawing
      const c = e ? 1 : smooth(span((t % 3.2) / 3.2, 0.05, 0.8)), w = 58;
      for (const s of [-1, 1]) g.line([[0, 48], [s * w, 38], [s * w, -2], [0, 8], [0, 48]], ICE, 2.6), [16, 24, 32].forEach((y) => g.line([[s * 10, y + 4], [s * (w - 10), y - 3]], MIST, 1.6, 0.6));
      const y = mix(10, -40, c), a = 15 * c;
      g.glow(0, y, 34, SUN, 0.5 * c), g.line([[-a, y - a], [a, y - a], [a, y + a], [-a, y + a], [-a, y - a]], SUN, 2.4, c), g.line([[-a, y - a], [-a + 9 * c, y - a - 9 * c], [a + 9 * c, y - a - 9 * c], [a, y - a]], SUN, 2, c), g.line([[a + 9 * c, y - a - 9 * c], [a + 9 * c, y + a - 9 * c], [a, y + a]], SUN, 2, c);
    },
    help_setup(g, t, e) { // steps on the water, one after the other they light up, and he goes over them
      const n = 5, c = e ? n : (t * 0.9) % (n + 0.7);
      for (let i = 0; i < n; i++) { const x = -64 + i * 32, y = 30 - i * 15, k = smooth(clamp(c - i)); g.box(x - 13, y, 26, 8, 4, { stroke: k > 0 ? MINT : MIST, fill: k > 0 ? MINT : null, inside: 0.3 * k, wide: 2, alpha: 0.4 + 0.6 * k }); }
      const i = min(n - 1, floor(c)), k = smooth(clamp((c - i) * 1.4)), x = mix(-64 + max(0, i - 1) * 32, -64 + i * 32, k), y = mix(30 - max(0, i - 1) * 15, 30 - i * 15, k) - 12 - sin(k * PI) * 13;
      g.glow(x, y, 20, ICE, 0.6), g.node(x, y, 6, SNOW);
    },
    watch_me(g, t, e) { // his pointer goes from thing to thing; an eye follows, and every thing that he used keeps a box
      const spots = [[-50, -26, 40], [4, -26, 34], [44, 16, 40]], c = e ? 3 : (t * 0.8) % 3.6, i = min(2, floor(c)), k = smooth(clamp(c - i)), from = i ? spots[i - 1] : [-70, 40], to = spots[i], x = mix(from[0], to[0], k), y = mix(from[1], to[1], k);
      windowed(g, -78, -58, 156, 100, ICE, 0.7);
      spots.forEach(([bx, by, w], n) => { const on = n < i || n === i && k > 0.92 || e; g.box(bx - w / 2, by - 11, w, 22, 6, { stroke: on ? SUN : MIST, fill: on ? SUN : null, inside: 0.16, wide: on ? 2.6 : 1.4, alpha: on ? 1 : 0.4 }); });
      g.line([[x, y], [x + 5, y + 15], [x + 9, y + 9], [x + 15, y + 8], [x, y]], SNOW, 2.4);
      g.ring(0, 66, 11, ICE, 2, 0.9), g.dot((x / 78) * 5, 66 + (y / 58) * 3, 4.4, SNOW);
    },
    do_shown(g, t, e) { // the same steps, one after the other, by itself: each gets its box and then its sign
      const n = 4, c = e ? n : (t * 1.5) % (n + 0.8);
      for (let i = 0; i < n; i++) { const x = -57 + i * 38, k = smooth(clamp(c - i)), on = k > 0; g.box(x - 15, -15, 30, 30, 8, { stroke: k >= 1 ? MINT : on ? ICE : MIST, fill: on ? (k >= 1 ? MINT : ICE) : null, inside: 0.15, wide: 2.4, alpha: on ? 1 : 0.4 }); if (i) g.line([[x - 23, 0], [x - 15, 0]], k > 0 ? MINT : MIST, 2, 0.7); if (k >= 1) g.line([[x - 6, 0], [x - 1.5, 5], [x + 7, -6]], SNOW, 2.8); else if (on) g.ring(x, 0, 4 + 9 * k, ICE, 2, 1 - k); }
      g.line([[-66, 40], [-66 + 132 * min(1, c / n), 40]], MINT, 4, 0.9), g.line([[-66, 40], [66, 40]], MIST, 1.5, 0.4);
    },
    mark_screen(g, t, e) { // boxes with numbers settle on everything that can be pressed
      windowed(g, -78, -56, 156, 112, ICE, 0.7);
      [[-46, -20, 48], [14, -20, 52], [-52, 14, 34], [-6, 14, 40], [46, 14, 40], [0, 42, 120]].forEach(([x, y, w], i) => { const k = e ? 1 : smooth(clamp((t % 3) * 2.4 - i * 0.5)), o = (1 - k) * 9; if (k <= 0) return; g.box(x - w / 2 - o, y - 10 - o, w + o * 2, 20 + o * 2, 5, { stroke: ICE, wide: 2, alpha: k, fill: ICE, inside: 0.08 }), g.dot(x - w / 2, y - 10, 7.5, ICE, k), g.say(String(i + 1), x - w / 2, y - 9.5, 10, "#04122a", k, 720); });
    },
    what_am_i_doing(g, t, e) { // the steps behind him, and faintly the one that will come
      const c = e ? 1 : smooth(span((t % 2.8) / 2.8, 0.05, 0.75)), way = [[-62, 30], [-34, 4], [-6, 22], [20, -8]];
      way.forEach(([x, y], n) => (n && g.line([way[n - 1], [x, y]], ICE, 3, 0.35 + 0.15 * n), g.node(x, y, 5 + n, ICE, 0.4 + 0.2 * n)));
      for (const [y, a] of [[-42, 1], [-10, 0.4], [18, 0.25]]) g.drawn([[20, -8], [56, y]], c, a === 1 ? SUN : MIST, a === 1 ? 3 : 1.6, a);
      g.ring(56, -42, 10 + 5 * c, SUN, 2.6, c), g.glow(56, -42, 24, SUN, 0.6 * c);
    },
    think_in_branches(g, t, e) { // three ways fork, one withers, two meet in the same answer
      const c = e ? 1 : span((t % 3) / 3, 0.05, 0.85), a = smooth(span(c, 0, 0.4)), b = smooth(span(c, 0.45, 0.85));
      g.node(-64, 0, 7, ICE);
      [[-44, MINT], [0, ROSE], [44, MINT]].forEach(([y, color], i) => {
        const lost = i === 1, way = Array.from({ length: 10 }, (_, k) => curve([-64, 0], [-40, y], [-2, y], k / 9));
        g.drawn(way, a, lost ? MIST : ICE, 3, lost ? 1 - b * 0.65 : 1);
        if (a > 0.9) lost ? (g.line([[-9, y - 7], [5, y + 7]], ROSE, 3, b), g.line([[5, y - 7], [-9, y + 7]], ROSE, 3, b)) : g.node(-2, y, 5, color, a);
        if (!lost) g.drawn(Array.from({ length: 10 }, (_, k) => curve([-2, y], [38, y], [58, 0], k / 9)), b, MINT, 3, b);
      });
      g.node(60, 0, 5 + b * 6, SUN, b);
    },
    code_project(g, t, e) { // lines of code write themselves, one is struck out and a better one takes its place
      windowed(g, -70, -56, 140, 112, ICE, 1);
      const c = e ? 1 : span((t % 3.4) / 3.4, 0.03, 0.9), rows = [[0, 62], [14, 78], [14, 54], [28, 66], [14, 40], [0, 30]];
      rows.forEach(([x, w], i) => {
        const on = smooth(span(c, i * 0.09, i * 0.09 + 0.16)), y = -32 + i * 15, turn = i === 2 ? smooth(span(c, 0.62, 0.78)) : 0;
        g.line([[-58 + x, y], [-58 + x + w * on, y]], i === 2 ? (turn > 0.5 ? MINT : ROSE) : i % 2 ? MIST : ICE, 4.6, on);
        if (i === 2 && turn > 0 && turn < 1) g.line([[-62 + x, y + 5], [-54 + x + w * turn, y - 5]], SNOW, 2, 1 - turn);
      });
      const done = span(c, 0.84, 1);
      if (done) g.glow(48, 38, 20, MINT, 0.6 * done), g.line([[39, 38], [46, 45], [58, 29]], MINT, 4.4, done);
    },
    code_control(g, t, e) { // two sheets lie side by side, and the piece that he took goes over
      const c = e ? 1 : smooth(span((t % 2.6) / 2.6, 0.2, 0.75));
      for (const [x, color] of [[-66, MIST], [14, ICE]]) g.box(x, -46, 52, 92, 7, { fill: color, stroke: color, wide: 2, alpha: 0.9, inside: 0.07 });
      for (let i = 0; i < 5; i++) for (const x of [-58, 22]) (i !== 2 || x < 0) && g.line([[x, -30 + i * 15], [x + 24 + (i % 3) * 6, -30 + i * 15]], x < 0 ? MIST : ICE, 3, 0.7);
      const x = mix(-58, 22, c), y = -sin(c * PI) * 26;
      g.line([[x, y], [x + 34, y]], MINT, 5), g.glow(x + 17, y, 22, MINT, 0.5);
    },
    make_tree(g, t, e) { // a trunk, limbs, twigs, and at the end of each a leaf
      const c = e ? 1 : span((t % 3.2) / 3.2, 0.03, 0.8);
      const limb = (x, y, angle, long, deep) => {
        const on = smooth(span(c, deep * 0.22, deep * 0.22 + 0.3)), sway = e ? 0 : sin(t * 1.4 + deep + x * 0.02) * 0.03 * deep, a = angle + sway, X = x + cos(a) * long, Y = y + sin(a) * long;
        if (on <= 0) return;
        g.drawn([[x, y], [X, Y]], on, deep > 1 ? MINT : ICE, 6 - deep * 1.6, 1);
        if (deep === 3) return g.node(X, Y, 3.2 * on, SUN, on);
        if (on > 0.95) limb(X, Y, a - 0.5, long * 0.72, deep + 1), limb(X, Y, a + 0.46, long * 0.7, deep + 1);
      };
      limb(0, 66, -PI / 2, 46, 0);
    },
    ask_book(g, t, e) { // a page turns until the line that was looked for shines
      const c = e ? 1 : (t % 2.6) / 2.6, turn = c < 0.6 ? (c / 0.6) * 3 % 1 : 1, found = smooth(span(c, 0.62, 0.85));
      for (const side of [-1, 1]) g.line([[0, -40], [side * 62, -48], [side * 62, 40], [0, 48]], ICE, 2.4, 0.95, true);
      const x = cos(turn * PI) * 62;
      if (c < 0.6) g.line([[0, -40], [x, -48 - sin(turn * PI) * 16], [x, 40 - sin(turn * PI) * 16], [0, 48]], SNOW, 2, 0.8);
      for (let i = 0; i < 4; i++) g.line([[-52, -28 + i * 17], [-12, -23 + i * 17]], MIST, 2, 0.5), g.line([[12, -23 + i * 17], [52, -28 + i * 17]], i === 2 ? SUN : MIST, i === 2 ? 2 + found * 3 : 2, i === 2 ? 0.5 + found * 0.5 : 0.5);
      g.glow(32, 8, 40, SUN, found * 0.5);
    },
    research_list(g, t, e) {
      for (let i = 0; i < 3; i++) {
        const c = e ? 1 : back(clamp(t * 1.5 - i * 0.3)), y = -50 + i * 38;
        g.box(mix(-110, -60, c), y, 120, 29, 7, { fill: ICE, stroke: ICE, wide: 1.8, alpha: c, inside: 0.12 });
        g.ring(mix(-96, -44, c), y + 14.5, 7, [MINT, SUN, LILAC][i], 2.4, c), g.line([[mix(-76, -28, c), y + 10], [mix(-10, 42, c), y + 10]], SNOW, 2.6, c), g.line([[mix(-76, -28, c), y + 19], [mix(-40, 14 - i * 8, c), y + 19]], MIST, 2, c * 0.7);
      }
    },
    remember(g, t, e) {
      TIES.forEach(([a, b]) => g.line([SKY_OF_STARS[a], SKY_OF_STARS[b]], MIST, 1.3, 0.35));
      SKY_OF_STARS.forEach(([x, y], i) => i !== 5 && g.dot(x, y, 2.6, MIST, 0.7));
      const c = e ? 1 : smooth(span((t % 2.2) / 2.2, 0, 0.55)), x = mix(-6, 30, c), y = mix(100, 14, c); // a new star rises to its place and is tied in
      g.node(x, y, 6 + c * 1.5, SUN);
      const tie = e ? 1 : span((t % 2.2) / 2.2, 0.55, 0.8);
      for (const other of [4, 2, 9]) g.drawn([[30, 14], SKY_OF_STARS[other]], tie, SUN, 2.4, tie);
      g.ring(30, 14, 9 + tie * 16, SUN, 2, tie * (1 - tie) * 4);
    },
    recall(g, t, e) {
      const way = [7, 6, 2, 3, 4], c = e ? 5 : (t * 2) % 6.4; // a light goes from star to star until it is there
      TIES.forEach(([a, b]) => g.line([SKY_OF_STARS[a], SKY_OF_STARS[b]], MIST, 1.3, 0.3));
      SKY_OF_STARS.forEach(([x, y]) => g.dot(x, y, 2.6, MIST, 0.6));
      for (let i = 0; i < 4; i++) { const s = clamp(c - i); if (s > 0) { const tip = g.drawn([SKY_OF_STARS[way[i]], SKY_OF_STARS[way[i + 1]]], s, LILAC, 3); if (s < 1) g.node(...tip, 4, LILAC); } }
      way.forEach((n, i) => c > i && g.node(...SKY_OF_STARS[n], i === 4 ? 7 : 4, LILAC));
      if (c > 4) g.ring(66, -10, 14 + 3 * sin(t * 6), LILAC, 2.4, 0.8);
    },
    forget(g, t, e) {
      const c = e ? e : span((t % 2.2) / 2.2, 0.1, 0.9) * 0.8;
      TIES.forEach(([a, b]) => { const mine = a === 2 || b === 2; g.line([SKY_OF_STARS[a], SKY_OF_STARS[b]], MIST, 1.3, 0.35 * (mine ? 1 - c : 1)); });
      SKY_OF_STARS.forEach(([x, y], i) => i !== 2 && g.dot(x, y, 2.6, MIST, 0.7));
      for (let i = 0; i < 26; i++) { const a = rnd(i) * TAU, far = c * (18 + rnd(i + 40) * 46); g.dot(4 + cos(a) * far + c * 20, -28 + sin(a) * far - c * c * 26, 2.6 * (1 - c), ROSE, 1 - c); } // the star becomes dust
      g.node(4, -28, 7 * (1 - span(c, 0, 0.35)), ROSE, 1 - span(c, 0, 0.4));
    },
    take_apart(g, t, e) {
      const c = e ? 1 : 0.5 - 0.5 * cos(t * 2.2); // a thing opens into its layers and closes again
      const plate = (y, w, color, a) => { const d = w * 0.5, p = [[-w, y], [0, y - d], [w, y], [0, y + d]]; g.pen.beginPath(), p.forEach(([x, z], i) => g.pen[i ? "lineTo" : "moveTo"](x, z)), g.pen.closePath(), g.ink(color, 1, 0.16 * a), g.pen.fill(), g.line(p, color, 2.3, a, true); };
      for (const s of [-1, 1]) g.line([[s * 52, -46 * c], [s * 52, 46 * c]], MIST, 1.3, 0.5 * c);
      plate(48 * c, 52, SKY, 1), plate(16 * c, 52, ICE, 0.9), g.box(-9, 16 * c - 7, 18, 14, 3, { fill: SUN, stroke: SUN, inside: 0.5, wide: 1.8 }), plate(-16 * c, 52, LILAC, 0.9), plate(-48 * c, 52, SNOW, 1);
    },
    visit(g, t, e) { // one step through a door of light into the next room
      const c = e ? 1 : (t * 0.7) % 1;
      for (let i = 0; i < 4; i++) { const k = (i + c) / 4, w = 16 + k * 60, h = 24 + k * 62; g.box(-w / 2, -h / 2, w, h, 4 + k * 8, { stroke: i % 2 ? ICE : LILAC, wide: 1.2 + k * 2, inside: 0.03, fill: ICE }); }
      g.node(0, 0, 5 + (e ? 4 : 0), SNOW);
    },
    eyes_control(g, t, e) { // a lid that rises or falls
      const c = e ? 1 : 0.5 + 0.5 * sin(t * 2.4), h = 6 + 34 * c;
      g.pen.beginPath(), g.ink(ICE, 3), g.pen.moveTo(-70, 0), g.pen.quadraticCurveTo(0, -h * 1.6, 70, 0), g.pen.quadraticCurveTo(0, h * 1.6, -70, 0), g.pen.stroke();
      g.ring(0, 0, 21 * c + 2, ICE, 2.6), g.dot(0, 0, 9 * c + 1, SNOW), g.glow(0, 0, 60, ICE, 0.2 + 0.4 * c);
    },
    show_pictures(g, t, e) { // pictures pass by in a row, the middle one large
      const c = e ? 0 : (t * 0.55) % 1;
      for (let i = -2; i <= 2; i++) { const d = i - smooth(c), k = 1 - min(1, abs(d)) * 0.36, x = d * 56, w = 58 * k, h = 44 * k; g.box(x - w / 2, -h / 2, w, h, 4, { stroke: abs(d) < 0.5 ? SNOW : ICE, wide: 2.2 * k, inside: 0.12 * k, fill: ICE }), g.line([[x - w * 0.4, h * 0.28], [x - w * 0.1, -h * 0.02], [x + w * 0.12, h * 0.2], [x + w * 0.24, h * 0.06], [x + w * 0.4, h * 0.28]], MINT, 1.8 * k, 0.8 * k), g.dot(x + w * 0.24, -h * 0.22, 3 * k, SUN); }
    },
    picture_to_3d(g, t, e) { // a flat picture gets a body
      const c = e ? 1 : 0.5 - 0.5 * cos(t * 1.8), d = 30 * c;
      const front = [[-44, -34], [32, -34], [32, 40], [-44, 40]], far = front.map(([x, y]) => [x + d, y - d * 0.7]);
      g.line(far, LILAC, 1.8, 0.3 + 0.6 * c, true), front.forEach((p, i) => g.line([p, far[i]], LILAC, 1.6, 0.3 + 0.6 * c)), g.box(-44, -34, 76, 74, 3, { stroke: ICE, wide: 2.8, inside: 0.1, fill: ICE });
      g.line([[-34, 26], [-14, 0], [2, 18], [10, 8], [24, 26]], MINT, 2), g.dot(12, -14, 6, SUN);
    },
    learn_word(g, t, e) { // two words find each other, and a thread stays between them
      const c = e ? 1 : smooth(0.5 + 0.5 * sin(t * 1.9)), far = 74 - 22 * c;
      g.box(-far - 26, -34, 52, 30, 8, { stroke: SNOW, wide: 2.4, inside: 0.08, fill: SNOW }), g.say("ক", -far, -18, 17, SNOW, 1, 640), g.box(far - 26, 6, 52, 30, 8, { stroke: ICE, wide: 2.4, inside: 0.08, fill: ICE }), g.say("A", far, 22, 17, ICE, 1, 700);
      const way = g.strand([-far + 24, -16], [far - 24, 18], 0.24, MINT, 2, 0.35 + 0.5 * c); if (!e) for (const o of [0, 0.5]) g.node(...way((t * 0.6 + o) % 1), 3, MINT);
    },
    // ── What is no tool, but is done too ────────────────────────────────
    think(g, t, e) {
      const layers = [3, 4, 4, 2], place = (l, i) => [-66 + l * 44, (i - (layers[l] - 1) / 2) * 34]; // one thought runs through the net
      const c = (t * 1.5) % 4.4;
      for (let l = 0; l < 3; l++) for (let i = 0; i < layers[l]; i++) for (let n = 0; n < layers[l + 1]; n++) { const s = clamp(c - l), on = rnd(l * 40 + i * 7 + n * 3 + floor((t * 1.5) / 4.4)) > 0.6; g.line([place(l, i), place(l + 1, n)], ICE, 1.2, 0.18); if (on && s > 0 && s < 1) { const a = place(l, i), b = place(l + 1, n); g.dot(mix(a[0], b[0], s), mix(a[1], b[1], s), 2.8, LILAC); } }
      layers.forEach((many, l) => { for (let i = 0; i < many; i++) g.node(...place(l, i), 4, LILAC, 0.35 + 0.65 * clamp(1 - abs(c - l) * 2.4)); });
    },
    think_private(g, t, e) {
      g.line([[-78, 58], [78, 58]], ICE, 4), g.box(-60, -46, 120, 96, 8, { fill: ICE, inside: 0.07, wide: 2.6 }); // everything stays inside the laptop
      for (let i = 0; i < 3; i++) { const a = t * (1.6 + i * 0.5) + i * 2.1; g.pen.beginPath(), g.ink(LILAC, 1.4, 0.45), g.pen.ellipse(0, 0, 36, 13, i * 1.05, 0, TAU), g.pen.stroke(); const x = cos(a) * 36, y = sin(a) * 13, r = i * 1.05; g.node(x * cos(r) - y * sin(r), x * sin(r) + y * cos(r), 3.4, LILAC); }
      g.dot(0, 0, 6);
    },
    permission(g, t) {
      const beat = 0.5 + 0.5 * sin(t * 3.2); // a gate that only he can open
      g.pen.beginPath(), g.ink(SUN, 3), g.pen.moveTo(-46, 62), g.pen.lineTo(-46, -14), g.pen.arc(0, -14, 46, PI, 0), g.pen.lineTo(46, 62), g.pen.stroke();
      for (const x of [-23, 0, 23]) g.line([[x, 62], [x, -14 - Math.sqrt(46 * 46 - x * x)]], SUN, 2, 0.55);
      g.line([[-46, 12], [46, 12]], SUN, 2, 0.55), g.glow(0, 12, 46, SUN, 0.4 + beat * 0.6), g.dot(0, 12, 10 + beat * 2, SUN), g.say("?", 0, 13, 15, "#1a1505", 1, 800);
    },
    teach(g, t, e, k) {
      const c = e ? 1 : (t * 0.6) % 1; // what one knows, the other one learns
      g.node(-58, -26, 12, SUN), g.ring(-58, -26, 22, SUN, 2, 0.6);
      for (let i = 0; i < 5; i++) { const s = clamp(c * 1.7 - i * 0.14), p = curve([-58, -26], [0, -74 + i * 22], [54, 26], smooth(s)); g.strand([-58, -26], [54, 26], -0.4 + i * 0.16, SUN, 1.2, 0.25); if (s > 0 && s < 1) g.dot(...p, 3.4, i % 2 ? SUN : SNOW); }
      const full = e ? 1 : smooth(c);
      g.ring(54, 26, 26, ICE, 2, 0.5), g.ring(54, 26, 26, MINT, 4, 1, -PI / 2, -PI / 2 + TAU * (e ? 1 : 0.0001)), g.node(54, 26, 6 + full * 7, e && k.ok !== false ? MINT : ICE);
    },
    change_own_design(g, t, e) { // its own rings are taken apart, painted anew and closed again
      const c = e ? 1 : 0.5 + 0.5 * sin(t * 1.4), n = 9;
      for (let i = 0; i < n; i++) { const a = (i / n) * TAU + t * 0.25, off = 20 * c * (e ? 1 - e : 1), new_ = e ? 1 : clamp((t * 1.1) % 3 * 0.6 - i / n * 0.8) > 0, x = cos(a + 0.28) * off, y = sin(a + 0.28) * off; g.ring(x, y, 62, new_ ? MINT : ICE, 5, 0.95, a, a + (TAU / n) * 0.78), g.ring(x * 0.5, y * 0.5, 40, new_ ? MINT : SKY, 2.5, 0.7, a, a + (TAU / n) * 0.6); }
      const p = -PI / 2 + t * 1.9; g.glow(0, 0, 34, ICE, 0.8), g.dot(0, 0, 6), e || (g.line([[cos(p) * 70, sin(p) * 70], [cos(p) * 92, sin(p) * 92]], SUN, 6), g.node(cos(p) * 68, sin(p) * 68, 4, SUN)); // the brush goes round
    },
    save_picture_on_page(g, t, e) { // one picture leaves its place on the page and goes down
      const c = e ? 1 : smooth((t * 0.6) % 1.2);
      g.box(-74, -58, 148, 84, 8, { stroke: ICE, wide: 2.4, inside: 0.05, fill: ICE });
      for (let i = 0; i < 3; i++) g.box(-62 + i * 43, -44, 36, 30, 4, { stroke: i ? ICE : MIST, wide: 1.8, alpha: i ? 0.9 : 0.35, inside: i ? 0.16 : 0, fill: ICE });
      g.box(-62 + 44 * c, -44 + 84 * c, 36, 30, 4, { stroke: SNOW, wide: 2.4, inside: 0.35, fill: SUN });
      g.line([[-40, 66], [-40, 76], [40, 76], [40, 66]], e ? MINT : ICE, 3);
    },
    live_talk(g, t, e) { // two voices, one line, no gap between them
      for (const [y, hue, k] of [[-16, ICE, 0], [16, SUN, PI]]) { const pts = []; for (let x = -76; x <= 76; x += 4) pts.push([x, y + sin(x * 0.13 + t * 5 + k) * (4 + 13 * Math.abs(sin(t * 1.6 + k + x * 0.02)))]); g.line(pts, hue, 2.6); }
      g.glow(0, 0, 60, e ? MINT : ICE, 0.35);
    },
    fix_myself(g, t, e) { // a light goes through its own rings and finds the one that is broken
      const a = -PI / 2 + (e ? 5.1 : t * 1.7);
      for (const [r, w] of [[70, 3], [50, 2.4], [30, 2]]) g.ring(0, 0, r, ICE, w, 0.6, r === 50 ? 0.5 : 0, r === 50 ? TAU - 0.1 : TAU);
      g.line([[0, 0], [cos(a) * 70, sin(a) * 70]], SUN, 2.4, 0.9), g.node(cos(a) * 50, sin(a) * 50, 5, SUN), g.glow(cos(a) * 50, sin(a) * 50, 34, SUN, 0.6);
      g.dot(0, 0, 6);
    },
    install_repair(g, t, e) { // the missing piece comes from outside and closes the ring
      const c = e ? 1 : smooth(clamp((t * 0.55) % 1.3)), far = 50 + (1 - c) * 46;
      g.ring(0, 0, 50, ICE, 5, 0.9, 0.35, TAU - 0.35), g.ring((far - 50), 0, 50, c > 0.98 ? MINT : SUN, 6, 1, -0.34, 0.34);
      g.glow(50, 0, 40 * c, MINT, 0.5 * c), g.dot(0, 0, 7);
    },
    undo_repair(g, t, e) { // the piece goes out again and the one that was there before returns
      const c = e ? 1 : smooth(clamp((t * 0.55) % 1.3));
      g.ring(0, 0, 50, ICE, 5, 0.9, 0.35, TAU - 0.35), g.ring(c * 44, -c * 20, 50, SUN, 5, 1 - c, -0.34, 0.34), g.ring((1 - c) * -30, 0, 50, SNOW, 5, c, -0.34, 0.34);
      g.dot(0, 0, 7);
    },
    undo_own_design(g, t, e) { // the same rings run backwards to where they were
      const c = e ? 1 : smooth((t * 0.6) % 1);
      for (const [r, w, k] of [[66, 5, 1], [46, 3, 1.6], [28, 2, 2.3]]) { const end = -PI / 2 - TAU * c * 0.86 * (e ? 1.16 : 1); g.ring(0, 0, r, MIST, w, 0.25), g.ring(0, 0, r, ICE, w, 1, end, -PI / 2), k === 1 && !e && g.line([[cos(end) * r - cos(end - 0.5) * 17, sin(end) * r - sin(end - 0.5) * 17], [cos(end) * r, sin(end) * r], [cos(end) * r + cos(end + 0.5) * 17, sin(end) * r + sin(end + 0.5) * 17]], SNOW, 5); }
      g.glow(0, 0, 26, e ? MINT : ICE, 0.8), g.dot(0, 0, 6);
    },
    press_button(g, t, e) { // a key goes down under a light, and its ring runs out
      const c = e ? 1 : (t * 0.9) % 1.3, d = Math.sin(clamp(c / 0.5) * PI) * 9;
      g.box(-58, -22 + d, 116, 44 - d * 0.6, 14, { stroke: SNOW, fill: ICE, inside: 0.16 + d * 0.02, wide: 2.6 }), g.line([[-26, d], [26, d]], SNOW, 5, 0.9);
      if (c > 0.4) g.ring(0, 0, 34 + (c - 0.4) * 66, ICE, 2.6, clamp(1.2 - c));
      g.glow(0, d, 60, ICE, 0.35);
    },
    show_page(g, t, e) { // a page that lay behind the others comes to the front
      const c = e ? 1 : smooth(clamp((t * 0.7) % 1.4));
      windowed(g, -80, -66, 104, 78, MIST, 0.4 * (1 - 0.5 * c), 0.05), windowed(g, -58, -52, 104, 78, MIST, 0.5 * (1 - 0.5 * c), 0.05);
      const s = mix(0.62, 1, c), w = 132 * s, d = 100 * s;
      g.glow(8 * c, 12, 80 * c, ICE, 0.45 * c), windowed(g, mix(-34, 8, c) - w / 2, mix(-14, 12, c) - d / 2, w, d, SNOW, 0.35 + 0.65 * c, 0.1);
    },
    close_view(g, t, e) { // the page folds into one line and is gone
      const c = e ? 1 : smooth(clamp((t * 0.75) % 1.4));
      if (c < 0.98) windowed(g, -70 * (1 - c * 0.35), -54 * (1 - c), 140 * (1 - c * 0.35), 108 * (1 - c) + 3, SNOW, 1 - c * 0.7, 0.08);
      g.line([[-46 * (1 - c * 0.6), 0], [46 * (1 - c * 0.6), 0]], ICE, 4, c), g.glow(0, 0, 50 * c, ICE, 0.5 * c);
    },
    what_is_on_screen(g, t, e) { // a light goes over the screen and lifts what really lies there
      g.box(-82, -58, 164, 106, 8, { stroke: ICE, wide: 2.6, fill: ICE, inside: 0.05 }), g.line([[-24, 66], [24, 66]], ICE, 4);
      const x = e ? 90 : -82 + ((t * 88) % 190);
      for (const [a, b, w, d] of [[-68, -44, 62, 44], [6, -44, 62, 26], [6, -8, 62, 42], [-68, 10, 62, 24]]) { const on = clamp((x - a) / 26); g.box(a, b, w, d, 4, { stroke: on ? SNOW : MIST, fill: ICE, inside: 0.06 + 0.2 * on, alpha: 0.35 + 0.65 * on }); }
      if (!e && x < 84) g.line([[x, -56], [x, 46]], SNOW, 3, 0.9), g.glow(x, -5, 46, ICE, 0.6);
    },
    exam(g, t, e, k) {
      const c = e ? 9 : (t * 1.5) % 5.5; // question after question; the marks come only at the end
      for (let i = 0; i < 4; i++) { const on = clamp(c - i); g.box(-68, -66 + i * 35, 136, 27, 7, { stroke: on > 0 && on < 1 ? SNOW : ICE, fill: ICE, inside: 0.05 + 0.1 * on, alpha: 0.5 + 0.5 * on, wide: 1.8 }), g.line([[-34, -52.5 + i * 35], [-34 + 84 * on, -52.5 + i * 35]], SNOW, 4, 0.85), g.ring(-52, -52.5 + i * 35, 6.5, ICE, 2); if (e) g.dot(-52, -52.5 + i * 35, 6 * back(e * 2 - i * 0.25), k.ok === false && i === 3 ? ROSE : MINT, clamp(e * 2 - i * 0.25)); }
    },
  };

  /** Draw one act into a pen, in the middle at x, y, size pixels wide.
      about: { t, end, ok, how, count, level, w, h, alpha } */
  function draw(name, pen, x, y, size, about) {
    const act = ACTS[name] || ACTS.think;
    pen.save();
    pen.translate(x, y);
    pen.scale(size / 200, size / 200);
    pen.lineCap = pen.lineJoin = "round";
    pen.globalCompositeOperation = "source-over";
    if (about.alpha !== undefined && about.alpha < 0.999) {
      const real = Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype, "globalAlpha");
      Object.defineProperty(pen, "globalAlpha", { configurable: true, get: () => real.get.call(pen) / (about.alpha || 1e-6), set: (value) => real.set.call(pen, value * about.alpha) });
    }
    act(brush(pen), about.t, clamp(about.end || 0), { ok: true, ...about });
    delete pen.globalAlpha;
    pen.restore();
  }
  window.jinn = window.jinn || {};
  window.jinn.acts = { draw, light, brush, names: Object.keys(ACTS), has: (name) => name in ACTS, colors: { ICE, SKY, LILAC, MINT, SUN, ROSE, SNOW, MIST } };
})();
