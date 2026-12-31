/* The small Jinn beside the writing bar, and all there is of it in the Small mode: the same ball of glass with the same eye as the
   large one (glass.js), drawn with an ordinary pen, because in the Small mode nothing runs on the graphics card.
   It costs nothing while it rests: a picture is drawn only when something changes, and one blink now and then. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const TAU = Math.PI * 2, { sin, cos, min, max, PI } = Math, calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  // The same blue eye as the large one, whatever it does; only when it waits for his yes or something went wrong it has another colour.
  // colour of the iris, how wide the pupil, how far open, how fast the light on the rim runs, where it looks when nothing calls it
  const LOOKS = {
    idle: ["#69b7ff", 0.34, 1, 0, 0, 0], wake: ["#69b7ff", 0.44, 1, 0, 0, 0], listen: ["#69b7ff", 0.44, 1, 0, 0, 0], easy: ["#69b7ff", 0.3, 1, 1.3, 0.3, -0.2], normal: ["#69b7ff", 0.3, 1, 1.6, 0.35, -0.3], hard: ["#69b7ff", 0.28, 1, 2, 0.42, -0.5],
    tool: ["#69b7ff", 0.3, 1, 2.6, 0, 0.3], speak: ["#69b7ff", 0.38, 1, 0, 0, 0], success: ["#69b7ff", 0.36, 1, 0, 0, 0], error: ["#ff8f86", 0.3, 1, 0, 0, 0.5], ask: ["#ffc870", 0.42, 1, 0, 0, -0.55],
  };
  const rnd = (n) => ((n = sin(n * 127.1 + 3.7) * 43758.5453), n - Math.floor(n));
  const fibres = new Map();
  /** The threads of the iris, drawn once for each colour. */
  function iris(color, size) {
    const key = color + size;
    if (fibres.has(key)) return fibres.get(key);
    const c = document.createElement("canvas"), pen = c.getContext("2d"), h = size / 2;
    c.width = c.height = size, pen.translate(h, h), pen.lineCap = "round";
    const base = pen.createRadialGradient(0, 0, h * 0.2, 0, 0, h);
    base.addColorStop(0, color), base.addColorStop(0.55, color + "99"), base.addColorStop(0.9, color + "55"), base.addColorStop(1, color + "00");
    pen.globalAlpha = 0.55, pen.fillStyle = base, pen.beginPath(), pen.arc(0, 0, h, 0, TAU), pen.fill();
    for (let i = 0; i < 88; i++) {
      const a = (i / 88) * TAU + rnd(i) * 0.05, from = 0.30 + rnd(i + 9) * 0.12, to = 0.70 + rnd(i + 5) * 0.24;
      pen.globalAlpha = 0.18 + 0.72 * rnd(i + 2) ** 2, pen.strokeStyle = i % 3 ? color : "#ffffff", pen.lineWidth = size * (0.006 + 0.012 * rnd(i + 4));
      pen.beginPath(), pen.moveTo(cos(a) * h * from, sin(a) * h * from), pen.lineTo(cos(a + 0.05) * h * to, sin(a + 0.05) * h * to), pen.stroke();
    }
    fibres.size > 24 && fibres.clear(), fibres.set(key, c);
    return c;
  }
  const mix = (a, b, x) => a + (b - a) * x;
  /** An eye on this canvas. now(): { state, level, look: [x, y] or null }. Gives a function that wakes it. */
  window.jinn.eyeOn = (canvas, now) => {
    const pen = canvas.getContext("2d"), is = { x: 0, y: 0, wide: 0.34, lid: 1, top: 1, low: 1, smile: 0, tilt: 0, big: 1, dim: 0, hop: 0, vh: 0, level: 0, turn: 0, color: "", fade: 1, old: "" };
    let frame = 0, last = 0, blink = 0, soon = 0, heard = performance.now(), sparks = [], live = 0;
    const feel = window.jinn.feel, CALM = { top: 1, low: 1, smile: 0, tilt: 0, big: 1, dim: 0, wide: null, to: null };
    feel?.on((_, hop) => { hop && !calm && (is.vh = 3 * hop), wake(), [2000, 3500, 5200, 9200, 14200].forEach((ms) => setTimeout(wake, ms)); });
    function draw(at) {
      frame = 0;
      const dt = min(0.05, last ? (at - last) / 1000 : 0.016), { state = "idle", level = 0, look = null, busy = false } = now(), quiet = busy ? (at - heard) / 1000 : 0, slow = busy && quiet > 8, late = busy && quiet > 25, [color, wide, open_, run_, lx, ly] = LOOKS[late ? "ask" : state] || LOOKS.idle;
      const run = busy && !run_ ? 1.3 : run_, open = slow ? 0.62 : open_; // nothing comes any more: it waits with half closed lids, and the light on its rim stands still
      last = at;
      const ease = (k) => (calm ? 1 : 1 - Math.exp(-dt * k)), pose = feel?.pose || CALM, seeks = state !== "ask" && feel?.searches, to = seeks && !calm ? feel.line(at / 1000) : state !== "ask" && pose.to ? pose.to : look || [lx + (run ? sin(at / 900) * 0.18 : 0), ly], pupil = seeks ? 0.2 : pose.wide !== null && state !== "ask" ? 0.24 + pose.wide * 0.34 : wide;
      if (color !== is.color) (is.old = is.color || color), (is.color = color), (is.fade = 0);
      is.fade = min(1, is.fade + dt * 5), is.x = mix(is.x, to[0], ease(11)), is.y = mix(is.y, to[1], ease(11)), is.wide = mix(is.wide, pupil + is.level * 0.25, ease(9)), is.lid = mix(is.lid, open, ease(8)), is.level = mix(is.level, level, ease(level > is.level ? 24 : 8)), live = mix(live, run && !slow ? 1 : 0, ease(5)), is.turn += dt * (run ? run * live : 0.05), blink = max(0, blink - dt * 5.2);
      for (const key of ["top", "low", "smile", "tilt", "big", "dim"]) is[key] = mix(is[key], pose[key], ease(9));
      is.vh += (-is.hop * 95 - is.vh * 7.5) * min(dt, 0.03), is.hop += is.vh * min(dt, 0.03);
      const S = canvas.width, h = S / 2, r = h * (0.86 + is.level * 0.05), ex = h + is.x * r * 0.26, ey = h + is.y * r * 0.26 - is.hop * r * 0.5, q = r * (0.64 + is.level * 0.06) * is.big, shut = is.lid * (1 - sin(min(1, blink) * PI) * 0.96);
      pen.setTransform(1, 0, 0, 1, 0, 0), pen.globalAlpha = 1, pen.clearRect(0, 0, S, S);
      const round = (x, y, k) => (pen.beginPath(), pen.arc(x, y, k, 0, TAU));
      const halo = pen.createRadialGradient(h, h, r * 0.8, h, h, h); // its light on the bar
      halo.addColorStop(0, color + "66"), halo.addColorStop(1, color + "00"), (pen.fillStyle = halo), pen.fillRect(0, 0, S, S);
      const body = pen.createRadialGradient(h - r * 0.2, h - r * 0.35, r * 0.1, h, h, r); // the ball: deep water behind glass, lighter below
      body.addColorStop(0, "#12335c"), body.addColorStop(0.6, "#0a1f3d"), body.addColorStop(1, "#071429"), (pen.fillStyle = body), round(h, h, r), pen.fill();
      pen.save(), round(h, h, r * 0.985), pen.clip();
      const low = pen.createRadialGradient(h, h + r * 0.95, 0, h, h + r * 0.95, r * 1.1);
      low.addColorStop(0, color + "70"), low.addColorStop(1, color + "00"), (pen.fillStyle = low), pen.fillRect(0, 0, S, S);
      // the eye, behind its lids
      pen.save();
      if (shut < 0.98) pen.beginPath(), pen.moveTo(ex - q * 1.25, ey), pen.quadraticCurveTo(ex, ey - q * 2.3 * shut, ex + q * 1.25, ey), pen.quadraticCurveTo(ex, ey + q * 2.3 * shut, ex - q * 1.25, ey), pen.clip();
      if (is.top < 0.985 || is.low < 0.985 || is.smile > 0.015) { // the lids of a feeling: the same shape as in the large eye
        const up = -q * 1.32 * is.top + q * 0.04 * (1 - is.top), down = q * 1.36 * is.low, c = cos(is.tilt), s = sin(is.tilt), put = (x, y) => [ex + x * c - y * s, ey + x * s + y * c];
        pen.beginPath(), pen.moveTo(...put(-q * 1.3, up)), pen.lineTo(...put(q * 1.3, up)), pen.lineTo(...put(q * 1.3, down)), pen.quadraticCurveTo(...put(0, down - q * 2 * is.smile), ...put(-q * 1.3, down)), pen.closePath(), pen.clip();
      }
      for (const [c, a] of [[is.old, 1 - is.fade], [is.color, is.fade]]) if (a > 0.01) pen.save(), (pen.globalAlpha = a), pen.translate(ex, ey), pen.rotate(is.turn * 0.25), pen.drawImage(iris(c, 128), -q, -q, q * 2, q * 2), pen.restore();
      const p = q * is.wide, heart = pen.createRadialGradient(ex, ey, 0, ex, ey, p * 1.9);
      heart.addColorStop(0, "#ffffff"), heart.addColorStop(0.34, "#ffffff"), heart.addColorStop(0.52, color + "c0"), heart.addColorStop(1, color + "00"), (pen.fillStyle = heart), round(ex, ey, p * 1.9), pen.fill();
      pen.globalAlpha = 0.5, pen.strokeStyle = color, pen.lineWidth = S * 0.012, round(ex, ey, q * 0.98), pen.stroke(), is.dim > 0.01 && ((pen.globalAlpha = is.dim * 0.6), (pen.fillStyle = "#071429"), round(ex, ey, q), pen.fill()), pen.restore();
      pen.globalAlpha = 0.85, pen.fillStyle = "#ffffff", round(ex - q * 0.34, ey - q * 0.4, S * 0.022), pen.fill(); // the room in it
      const shine = pen.createLinearGradient(0, h - r, 0, h - r * 0.25);
      shine.addColorStop(0, "#ffffff70"), shine.addColorStop(1, "#ffffff00"), (pen.globalAlpha = 0.5), (pen.fillStyle = shine), pen.beginPath(), pen.ellipse(h, h - r * 0.58, r * 0.62, r * 0.30, 0, 0, TAU), pen.fill(), pen.restore();
      const rim = pen.createLinearGradient(0, h - r, 0, h + r); // the edge of the glass
      rim.addColorStop(0, "#f2fbff"), rim.addColorStop(0.35, color + "80"), rim.addColorStop(0.7, color + "70"), rim.addColorStop(1, "#d5efff"), (pen.globalAlpha = 0.9), (pen.strokeStyle = rim), (pen.lineWidth = S * 0.02), round(h, h, r), pen.stroke();
      // While it works a light runs round the rim, three in deep thought, one quick one while it uses the computer. Every sign of life that
      // really came sends a spark from the rim into the eye. When nothing comes, the rim is only a row of still dots.
      if (run && live < 0.98) { pen.fillStyle = color; for (let i = 0; i < 12; i++) (pen.globalAlpha = (1 - live) * (late ? 0.45 + 0.4 * sin(at / 500) : 0.7)), round(h + cos((i / 12) * TAU) * r, h + sin((i / 12) * TAU) * r, S * 0.028), pen.fill(); }
      sparks = sparks.filter((s) => (s.t += dt * 2.1) < 1);
      for (const s of sparks) { const e = s.t * s.t, d = r * (1 - e) + q * 0.5 * e, a = s.a + s.t * 1.1; (pen.fillStyle = "#ffffff"), (pen.globalAlpha = sin(s.t * PI)), round(mix(h, ex, e) + cos(a) * d, mix(h, ey, e) + sin(a) * d, S * (0.034 - 0.014 * s.t)), pen.fill(); }
      const many = state === "hard" ? 3 : state === "tool" ? 1 : 2, long = state === "tool" ? 1.7 : state === "hard" ? 0.5 : 0.7;
      if (run) for (let i = 0, k = 0; i < many; i++, k = (i / many) * TAU) (pen.globalAlpha = 0.95 * live), (pen.strokeStyle = "#ffffff"), (pen.lineCap = "round"), (pen.lineWidth = S * 0.028), pen.beginPath(), pen.arc(h, h, r, is.turn * 2 + k, is.turn * 2 + k + long), pen.stroke();
      const moves = busy || sparks.length || state !== "idle" && state !== "success" && !calm || level > 0.02 || is.level > 0.02 || blink > 0 || is.fade < 1 || Math.abs(is.x - to[0]) + Math.abs(is.y - to[1]) + Math.abs(is.wide - pupil) + Math.abs(is.lid - open) + Math.abs(is.top - pose.top) + Math.abs(is.low - pose.low) + Math.abs(is.hop) + Math.abs(is.vh) * 0.1 > 0.012;
      if (moves) frame = requestAnimationFrame(draw);
      else (last = 0), calm || soon || (soon = setTimeout(() => ((soon = 0), document.hidden || ((blink = 1), wake())), 4200 + Math.random() * 6500));
    }
    const wake = () => (frame ||= requestAnimationFrame(draw));
    wake.beat = () => { const at = performance.now(); if (at - heard > 160 || !sparks.length) sparks.length < 5 && sparks.push({ t: 0, a: Math.random() * TAU }); heard = at, wake(); };
    wake.quiet = () => (performance.now() - heard) / 1000;
    return wake;
  };
})();
