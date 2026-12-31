/* Glass over the water (Beta 20, 31 Dec 2026). The room is drawn into a picture first. Then every panel of the page is laid over
   it as a pane of clear glass: what is behind it is seen through it, bent at its edge as real glass bends it, with the light of
   Jinn on the side that looks at it. Nothing here blurs the page (backdrop-filter), which cost the small laptop too much; each
   pane costs only its own piece of the picture.

   Glass is still, always. What moves is the water behind it, and it is seen through the pane, bent only at the rim. Until 1 Jan 2027
   the panes trembled where he touched them and with the voice; he asked for that to go: a flowing look belongs to how things come,
   go and make room (ui.css), not to their shape. A touch only brings a little light to the rim. */
(() => {
  "use strict";
  const gl = window.jinn?.gl, g = window.jinn?.paint, root = document.documentElement;
  if (!gl || !g) return;
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  // name: how clouded it is, how much it darkens what is behind it. Words need more of both than a button does.
  const PANES = {
    "#bar": [0.35, 0.34], "#doing": [0.45, 0.4], "#tray": [0.15, 0.2], ".pair": [0.15, 0.2], "#views": [0.55, 0.42], "#dock": [0.4, 0.3], "#talk": [0.8, 0.6], "#terminal": [0.94, 0.7], "#yours": [0.45, 0.4], "#talks": [0.45, 0.4], "#paper": [0.94, 0.66],
    "#day": [0.55, 0.46], "#alert": [0.4, 0.4], "#when .due": [0.4, 0.4], "#goal": [0.45, 0.4], "#signs": [0.5, 0.5], "#facing": [0.6, 0.5], "#sculpt": [0.92, 0.66], ".glass.room": [0.94, 0.68], ":is(#shelf, .shelf)": [0.94, 0.66],
    ":is(#lens, .lens)": [0.92, 0.66], "#web": [0.94, 0.7], "#gallery": [0.92, 0.66], "#coach": [0.92, 0.66], "#tree": [0.6, 0.5], "#lu": [0.94, 0.68], "#coder": [0.94, 0.68], "#bench > header": [0.35, 0.3], "#bench .parts": [0.4, 0.36], "#bench aside.surface": [0.5, 0.42],
    "#bench .tray": [0.4, 0.36], "#places_": [0.6, 0.5], "#compass": [0.2, 0.24], "#harbour": [0.85, 0.62], "#agenda": [0.8, 0.6], "#plan": [0.85, 0.6], "#ready": [0.85, 0.62], "#planbar": [0.5, 0.42], "#lampcard": [0.6, 0.46], "#ringing .call": [0.75, 0.55], "body.roomy > #sheet": [0.95, 0.7], "#palette .slab": [0.9, 0.62], "[data-pane]": [0.45, 0.4],
  };
  const MOST = 18, names = Object.keys(PANES), all = names.join(","), K = { clear: 1, on: true, sky: [1, 0, 0] };
  let shown = [], due = 0, made = null, S = null, B = [], size = [0, 0], clock = 0;
  const touch = { x: -999, y: -999, at: -9, press: -9 };

  // ── Which panes there are ─────────────────────────────────────────────
  const visible = (n) => !n.hidden && n.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && n.offsetWidth > 20;
  function depth(n) { let z = 0; for (let e = n; e && e !== document.body; e = e.parentElement) { const v = parseInt(getComputedStyle(e).zIndex, 10); if (v) z = v; } return z; }
  /** What the page may leave to the glass. In Small Jinn is only a bar over his programs, and no water is drawn there: then nothing may be
      clear, or its words stand on nothing. On the bench a table lies over the water: there the page itself frosts the panes. */
  function mode() {
    const small = document.body.dataset.shape === "small", bench = document.body.dataset.view === "bench";
    root.classList.toggle("clear", !small), root.classList.toggle("frost", bench && !small);
    if (!small && !bench) return false;
    for (const s of shown) s.node.removeAttribute("data-over");
    return (shown = []), true;
  }
  new MutationObserver(mode).observe(document.body, { attributes: true, attributeFilter: ["data-shape", "data-view"] }); // at once, also while nothing is drawn
  /** The list is made anew four times a second, and at once when something opens. Where one lies over another, the words of the
      lower one would be seen through it: there the upper one is not clear any more. */
  function gather(now) {
    due = now + 260;
    if (mode()) return;
    const old = new Map(shown.map((s) => [s.node, s])), next = [];
    for (const node of document.querySelectorAll(all)) {
      if (!visible(node) || node.closest("#words3d")) { old.has(node) && node.removeAttribute("data-over"); continue; }
      if (next.some((s) => s.node.contains(node) && !node.matches("#day, #alert"))) continue; // glass in glass is only a line
      const kind = thick(node) || PANES[names.find((n) => node.matches(n))], r = node.getBoundingClientRect(), css = getComputedStyle(node), was = old.get(node);
      next.push({ node, kind, z: depth(node), round: [css.borderTopLeftRadius, css.borderTopRightRadius, css.borderBottomRightRadius, css.borderBottomLeftRadius].map(parseFloat), r, live: was ? was.live : 0, stir: was ? was.stir : 0.5, x: was ? was.x : 0, y: was ? was.y : 0 });
    }
    next.sort((a, b) => a.z - b.z);
    next.forEach((s, i) => { const over = next.some((o, k) => k < i && !o.node.contains(s.node) && s.r.left < o.r.right - 3 && s.r.right > o.r.left + 3 && s.r.top < o.r.bottom - 3 && s.r.bottom > o.r.top + 3); if (over !== s.node.hasAttribute("data-over")) s.node.toggleAttribute("data-over", over); });
    for (const s of shown) if (!next.some((n) => n.node === s.node)) s.node.removeAttribute("data-over");
    shown = next.slice(-MOST);
    // Words that are no pane themselves, and lie below one: seen through the glass they ran into the words on it (“This computer” in the title of a report).
    for (const node of document.querySelectorAll(UNDER)) {
      const r = node.getBoundingClientRect(), z = depth(node), under = r.width > 0 && next.some((o) => o.z > z && !o.node.contains(node) && r.left < o.r.right && r.right > o.r.left && r.top < o.r.bottom && r.bottom > o.r.top);
      if (under !== node.hasAttribute("data-under")) node.toggleAttribute("data-under", under);
    }
  }
  const UNDER = "#machine > *, #raftnames > *, #viewkeys, #caption, #hearth, #compass, #when .due, #learns, #words3d span, #act, .toast, .actor, #running, .running";
  /** The bar he types in is clear while it is one line. Grown over other things, or in his space with its lines and names, it is thick glass: then only its own words can be read. */
  function thick(node) {
    if (node.id !== "bar" || document.body.dataset.shape === "small") return null;
    const high = node.offsetHeight > 84, view = document.body.dataset.view;
    return high ? [0.96, 0.78] : view ? [0.85, 0.6] : null;
  }
  new MutationObserver(() => (due = Math.min(due, performance.now() + 30))).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ["hidden", "class"] });
  addEventListener("pointermove", (e) => { touch.x = e.clientX, touch.y = e.clientY, touch.at = clock; }, { passive: true, capture: true });
  addEventListener("pointerdown", (e) => { touch.x = e.clientX, touch.y = e.clientY, touch.press = clock; for (const s of shown) if (inside(s, e.clientX, e.clientY)) (s.stir = 1), (s.x = e.clientX), (s.y = e.clientY); }, { passive: true, capture: true });
  const inside = (s, x, y, more = 0) => x > s.r.left - more && x < s.r.right + more && y > s.r.top - more && y < s.r.bottom + more;

  // ── The card's programs ───────────────────────────────────────────────
  function programs() {
    const full = `void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
    const make = (v, f) => { const p = g.program(v, f), at = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; at[n] = gl.getUniformLocation(p, n); } return { p, at }; };
    return {
      copy: make(full, `uniform sampler2D uS; uniform vec2 uRes; out vec4 o; void main() { o = vec4(texture(uS, gl_FragCoord.xy / uRes).rgb + (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 230.0, 1.0); }`),
      blur: make(full, `uniform sampler2D uS; uniform vec2 uRes, uDir; out vec4 o; void main() { vec2 u = gl_FragCoord.xy / uRes, d = uDir / uRes; vec3 c = texture(uS, u).rgb * 0.227; c += (texture(uS, u + d * 1.385).rgb + texture(uS, u - d * 1.385).rgb) * 0.316; c += (texture(uS, u + d * 3.231).rgb + texture(uS, u - d * 3.231).rgb) * 0.0705; o = vec4(c, 1.0); }`),
      // The light of the Orb and its rings on the water before it: the picture upside down, broken by the waves.
      mirror: make(`uniform vec4 uBox; uniform vec2 uPage; out vec2 p; void main() { p = uBox.xy + vec2(gl_VertexID & 1, gl_VertexID >> 1) * uBox.zw; gl_Position = vec4(p.x / uPage.x * 2.0 - 1.0, 1.0 - p.y / uPage.y * 2.0, 0.0, 1.0); }`,
        `in vec2 p; uniform sampler2D uS; uniform vec2 uPage; uniform vec3 uOrb; uniform float uTime, uAlpha; out vec4 o;
        float h1(vec2 v) { vec3 q = fract(vec3(v.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
        float ns(vec2 v) { vec2 i = floor(v), f = fract(v); f = f * f * (3.0 - 2.0 * f); return mix(mix(h1(i), h1(i + vec2(1, 0)), f.x), mix(h1(i + vec2(0, 1)), h1(i + vec2(1, 1)), f.x), f.y); }
        void main() { float y0 = uOrb.y + uOrb.z, d = (p.y - y0) / uOrb.z; vec2 w = vec2((p.x - uOrb.x) / uOrb.z, d); float far = 1.0 / (0.35 + max(d, 0.0));
          float a = ns(vec2(w.x * 5.0 * far, w.y * 26.0 - uTime * 0.8)) - 0.5, b = ns(vec2(w.x * 11.0 * far + 7.0, w.y * 52.0 - uTime * 1.5)) - 0.5; vec2 m = vec2(p.x + (a * 0.17 + b * 0.09) * uOrb.z * (0.4 + max(d, 0.0)), 2.0 * y0 - p.y - abs(b) * uOrb.z * 0.16);
          vec3 c = texture(uS, vec2(m.x / uPage.x, 1.0 - m.y / uPage.y)).rgb; c = max(c - 0.035, 0.0); float side = smoothstep(1.35, 0.9, abs(w.x)); o = vec4(c * uAlpha * side * smoothstep(-0.05, 0.12, d) * exp(-max(d, 0.0) * 1.7) * (0.7 + b), 0.0); }`),
      // Jinn's ball: clear glass with an eye in it. The water and the horizon are seen bent through its edge; its iris is wide while
      // it listens, turns while it thinks, is drawn into beams while it works, trembles with its own voice.
      ball: make(`uniform vec4 uBox; uniform vec2 uPage; uniform float uFar; out vec2 p; void main() { p = mix(uBox.xy - uBox.zw * 0.08, uBox.xy + uBox.zw * 1.08, vec2(gl_VertexID & 1, gl_VertexID >> 1)); gl_Position = vec4(p.x / uPage.x * 2.0 - 1.0, 1.0 - p.y / uPage.y * 2.0, uFar, 1.0); }`,
        `in vec2 p; uniform sampler2D uS, uB; uniform vec4 uBox, uEye, uMood, uLids, uFeel; uniform vec2 uPage; uniform vec3 uTint, uSign; uniform float uTime, uLive, uLoud, uTurn, uOwn; out vec4 o;
        vec3 at(sampler2D t, vec2 q) { return texture(t, vec2(q.x / uPage.x, 1.0 - q.y / uPage.y)).rgb; }
        float h1(float x) { return fract(sin(x * 127.1) * 43758.5453); }
        float fibre(float a, float n, float k) { float x = a / 6.2831853 * n, i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(h1(mod(i, n) + k), h1(mod(i + 1.0, n) + k), f); }
        void main() { float R = uBox.z * 0.5; vec2 mid = uBox.xy + R, v = (p - mid) / R; float d = length(v), a = atan(v.y, v.x), px = 1.0 / R;
          float shake = uLoud * 0.008 * (sin(a * 5.0 + uTime * 6.0) + sin(a * 9.0 - uTime * 8.0) * 0.6) + uFeel.w * 0.013 * (sin(a * 2.0 + uTime * 13.0) + 0.6 * sin(a * 3.0 - uTime * 17.0)); d += shake; float in_ = smoothstep(1.0 + px, 1.0 - px, d); if (d > 1.12) discard;
          float z = sqrt(max(1.0 - d * d, 0.0)), bend = pow(clamp(d, 0.0, 1.0), 7.0); vec2 sh = -v * bend * R * 0.62;
          vec3 c = vec3(at(uS, p + sh * 1.012).r, at(uS, p + sh).g, at(uS, p + sh * 0.988).b); c = mix(c, at(uB, p + sh), bend * 0.5); if (uOwn > 0.5) c = mix(vec3(0.010, 0.030, 0.062), vec3(0.020, 0.085, 0.150), smoothstep(-0.5, 0.9, v.y)) + uTint * 0.34 * exp(-d * d * 2.6); c *= 1.0 - 0.34 * pow(d, 10.0);
          c += vec3(0.010, 0.026, 0.044) * (1.0 - v.y) * 0.5 + uTint * 0.035 * (1.0 - d);
          // the eye; the small ball has it larger, or it would only be a point
          vec2 e = (v - uEye.xy * 0.30) * mix(1.0, 0.56, uOwn) / vec2(1.0 - 0.10 * abs(uEye.x), 1.0 - 0.10 * abs(uEye.y)) + 1e-5; float open_ = uEye.z * (1.0 - 2.6 * e.x * e.x * step(uEye.z, 0.97)), lid = uEye.z > 0.97 ? 1.0 : smoothstep(open_ + 0.05, open_ - 0.05, abs(e.y) * 2.9), r = length(e), b = atan(e.y, e.x) + uTurn, wide = (0.115 + 0.10 * uEye.w) * uFeel.x, out_ = (0.27 + 0.05 * uEye.w + uLoud * 0.03) * uFeel.x;
          // its two lids: straight and heavy when it is sad, the lower one bowed up when it smiles, both a little to one side when it is moved
          vec2 t_ = vec2(e.x * cos(uLids.w) + e.y * sin(uLids.w), e.y * cos(uLids.w) - e.x * sin(uLids.w)); float side = t_.x / out_, yu = mix(0.04, -1.32, uLids.x) * out_ + 0.16 * out_ * side * side * step(uLids.x, 0.995), yl = (mix(0.0, 1.36, uLids.y) - uLids.z * (1.0 - side * side)) * out_;
          float up_ = smoothstep(yu - 0.014, yu + 0.014, t_.y), low_ = 1.0 - smoothstep(yl - 0.014, yl + 0.014, t_.y), brim = (exp(-pow((t_.y - yu) / 0.0075, 2.0)) * smoothstep(1.0, 0.8, uLids.x) + exp(-pow((t_.y - yl) / 0.0075, 2.0)) * smoothstep(1.0, 0.8, uLids.y - uLids.z)) * smoothstep(out_ + 0.012, out_ - 0.05, r) * lid; lid *= up_ * low_;
          float f1 = fibre(b + sin(r * 40.0) * 0.02, 38.0, 3.0), f2 = fibre(b - r * 0.7, 113.0, 9.0), fine = fibre(b + r * 0.5, 211.0, 5.0), k = clamp((r - wide) / (out_ - wide), 0.0, 1.0), iris = smoothstep(wide - 0.045, wide + 0.03, r) * smoothstep(out_ + 0.03 * f2, out_ - 0.055, r);
          float dens = (0.16 + 0.62 * f2 * f2 + 0.42 * fine * fine * f1) * (0.55 + 0.45 * (1.0 - k)), arcs = pow(0.5 + 0.5 * cos(b * 3.0), 5.0), ring = exp(-pow((r - out_ - 0.008) / 0.0045, 2.0)) * mix(0.55, 0.12 + 1.5 * arcs, uMood.x) + exp(-pow((r - wide + 0.02) / 0.05, 2.0)) * 0.10;
          vec3 ic = mix(uTint, vec3(0.90, 0.97, 1.0), 0.10 + 0.42 * (1.0 - k)); c = mix(c, c * 0.42 + uTint * 0.012, smoothstep(out_ + 0.06, out_ - 0.05, r) * lid * 0.85); c += ic * lid * (iris * dens * (0.52 + 0.30 * uMood.y) + ring * 0.62) * (1.0 + uLoud * 0.6);
          float heart = wide * 0.40; c += lid * (mix(uTint, vec3(1.0), 0.86) * smoothstep(heart, heart * 0.55, r) * 0.98 + uTint * exp(-r * r / (wide * wide * 1.1)) * (0.42 + 0.5 * uLoud) + uTint * exp(-r * 6.5) * 0.10); // the light it is made of
          c = mix(c, c * 0.45, uFeel.y * smoothstep(out_ + 0.05, out_ - 0.05, r)); c += mix(uTint, vec3(0.9, 0.97, 1.0), 0.45) * brim * 0.55;
          if (uFeel.z > 0.01) { float turn = fract((a - uTime * 2.1) / 6.2831853); c += uTint * uFeel.z * pow(turn, 5.0) * smoothstep(1.0, 0.86, turn) * smoothstep(out_ + 0.02, out_ + 0.10, length(e)) * smoothstep(0.98, 0.66, d) * 0.30; } // it looks for something: a soft light goes round in the glass
          c += vec3(1.0) * lid * exp(-dot(e - vec2(-0.085, -0.10), e - vec2(-0.085, -0.10)) * 1500.0) * 0.45; // the light of the room in it
          if (uMood.z > 0.01) c += uSign * uMood.z * exp(-pow((r - out_ - 0.05) / 0.006, 2.0)) * smoothstep(0.25, 0.5, abs(cos(b * 0.5 - uTurn * 0.5))) * 0.9; // it waits: a ring that is open on two sides
          // the glass itself
          vec2 n = v / max(d, 0.001); float fres = pow(1.0 - z, 3.0), rim = smoothstep(2.2, 0.5, abs((d - 1.0) / px + 1.5)), top = max(-n.y, 0.0), low = max(n.y, 0.0);
          c += fres * (vec3(0.05, 0.13, 0.20) + uTint * 0.10) * (0.35 + 0.5 * top * top + 0.9 * low * low); c += rim * (vec3(0.80, 0.94, 1.0) * (0.10 + 0.55 * top * top * top + 0.30 * low * low) + uTint * (0.16 + 0.4 * uLoud));
          vec2 w = v - vec2(-0.42, -0.62); w = vec2(w.x * 0.83 - w.y * 0.56, w.y * 0.83 + w.x * 0.56); c += vec3(0.75, 0.9, 1.0) * 0.13 * exp(-dot(w / vec2(0.34, 0.075), w / vec2(0.34, 0.075)));
          float m = in_ * uLive; vec3 glow = uTint * exp(-max(d - 1.0, 0.0) * 34.0) * (1.0 - in_) * (0.10 + 0.3 * uLoud) * uLive; o = vec4(c * m + glow, m); }`),
      pane: make(`uniform vec4 uBox; uniform vec2 uPage; out vec2 p; void main() { vec2 a = uBox.xy - 56.0, b = uBox.xy + uBox.zw + 56.0; p = mix(a, b, vec2(gl_VertexID & 1, gl_VertexID >> 1)); gl_Position = vec4(p.x / uPage.x * 2.0 - 1.0, 1.0 - p.y / uPage.y * 2.0, 0.0, 1.0); }`,
        `in vec2 p; uniform sampler2D uS, uB; uniform vec4 uBox, uRound; uniform vec2 uPage, uKind; uniform vec3 uLight; uniform float uLive, uStir, uOver; out vec4 o;
        vec3 at(sampler2D t, vec2 q) { return texture(t, vec2(q.x / uPage.x, 1.0 - q.y / uPage.y)).rgb; }
        float edge(vec2 q) { vec2 h = uBox.zw * 0.5, v = q - uBox.xy - h; vec2 s = v.x > 0.0 ? uRound.yz : uRound.xw; float r = min(v.y > 0.0 ? s.y : s.x, min(h.x, h.y)); vec2 e = abs(v) - h + r; return length(max(e, 0.0)) + min(max(e.x, e.y), 0.0) - r; }
        void main() { float s = edge(p); vec2 h = uBox.zw * 0.5, mid = uBox.xy + h;
          if (s > 1.0) { float a = 0.36 * smoothstep(54.0, -8.0, edge(p - vec2(0.0, 15.0))) * uLive; o = vec4(0.0, 0.0, 0.0, a * a * 2.2); return; }
          float d = max(-s, 0.0), lens = min(19.0, min(h.x, h.y) * 0.8), k = 1.0 - clamp(d / lens, 0.0, 1.0), bend = min(k / sqrt(1.03 - k * k) / 3.2, 1.0); vec2 e = vec2(1.2, 0.0), n = normalize(vec2(edge(p + e.xy) - edge(p - e.xy), edge(p + e.yx) - edge(p - e.yx)) + 1e-5);
          vec2 sh = -n * bend * lens * 1.3;
          vec3 c = mix(vec3(at(uS, p + sh * 1.1 + n * bend * 2.5).r, at(uS, p + sh).g, at(uS, p + sh * 0.9 - n * bend * 2.5).b), at(uB, p + sh), uKind.x * (1.0 - bend * 0.7));
          c = min(c, vec3(0.62)) * (1.0 - uKind.y * (1.0 - bend * 0.7)); float up = 1.0 - clamp((p.y - uBox.y) / uBox.w, 0.0, 1.0); c += vec3(0.014, 0.027, 0.043) + vec3(0.017, 0.030, 0.046) * up;
          vec2 to = uLight.xy - p; float far = length(to) / uPage.y, fall = uLight.z / (1.0 + far * far * 1.5), a = dot(n, to / max(length(to), 1.0)), lit = max(a, 0.0), back = max(-a, 0.0);
          c += vec3(0.05, 0.13, 0.19) * exp(-far * 2.4) * uLight.z * 0.5; float rim = smoothstep(1.35, 0.3, abs(d - 0.8));
          c += vec3(0.85, 0.96, 1.0) * (rim * (0.16 + 0.72 * lit * lit * fall + 0.2 * pow(back, 4.0) + 0.24 * pow(max(-n.y, 0.0), 4.0) + uStir * 0.18) + exp(-d / 5.0) * lit * lit * 0.17 * fall);
          c = mix(c, vec3(0.030, 0.066, 0.120) + vec3(0.02, 0.04, 0.06) * up + vec3(0.85, 0.96, 1.0) * rim * 0.22, uOver * 0.96); float m = smoothstep(0.7, -0.7, s) * uLive; o = vec4(c * m, m); }`),
    };
  }
  // ── The picture of the room, and what is made of it ───────────────────
  function target(w, h, samples = null) {
    const f = gl.createFramebuffer(), t = samples !== null ? gl.createRenderbuffer() : gl.createTexture(); let z = null;
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    if (samples !== null) gl.bindRenderbuffer(gl.RENDERBUFFER, t), gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.RGBA8, w, h), gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, t), gl.bindRenderbuffer(gl.RENDERBUFFER, z = gl.createRenderbuffer()), gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.DEPTH_COMPONENT24, w, h), gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, z);
    else { gl.bindTexture(gl.TEXTURE_2D, t), gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); }
    return { f, t, w, h, drop() { gl.deleteFramebuffer(f), z && gl.deleteRenderbuffer(z), samples !== null ? gl.deleteRenderbuffer(t) : gl.deleteTexture(t); } };
  }
  // ── Where it looks, and how awake it is ───────────────────────────────
  // Alive by what it does, not by moving all the time: it looks at him when he speaks, at the window it works in, at the question
  // that waits for his answer. With nothing to do it glances about now and then, blinks, and after three quiet minutes it rests.
  const eye = { x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0, wide: 0.3, lid: 1, blink: 0, next: 3, look: 2, turn: 0, tint: [0.36, 0.70, 1], sign: [1, 0.76, 0.4], beams: 0, bright: 0, wait: 0, top: 1, low: 1, smile: 0, tilt: 0, big: 1, dim: 0, scan: 0, jelly: 0, hop: 0, vh: 0 };
  window.jinn.feel?.on((name, hop, jelly) => { if (calm.matches) return; if (hop) eye.vh = 3.4 * hop; if (jelly) eye.jelly = Math.max(eye.jelly, jelly); if (name === "hello") eye.blink = 1; });
  // One eye, the one he chose (31 Dec 2026): blue and round in every state. What Jinn does is told by how it moves: the pupil opens when it
  // listens, trembles with its voice, the iris turns and it looks up or at its window while it works. A ring in amber waits for his yes, one in rose says that something went wrong.
  const BLUE = [0.36, 0.70, 1.0], NEAR = [0.44, 0.77, 1.0], HUE = { idle: BLUE, wake: NEAR, listen: NEAR, easy: BLUE, normal: BLUE, hard: BLUE, tool: BLUE, speak: NEAR, success: BLUE, error: BLUE, ask: BLUE }, SIGN = { ask: [1.0, 0.76, 0.40], error: [1.0, 0.46, 0.44] };
  function gaze(dt, orb, state, asks) {
    const [ox, oy, r] = orb, to = (x, y, most = 1) => { const dx = x - ox, dy = y - oy, far = Math.hypot(dx, dy) || 1, k = Math.min(1, far / (r * 1.6)) * most; (eye.tx = (dx / far) * k), (eye.ty = (dy / far) * k); };
    const mood = asks ? "ask" : HUE[state] ? state : "idle", works = mood === "tool" || mood === "easy" || mood === "normal" || mood === "hard", quiet = mood === "idle" || mood === "success";
    if (asks) { const card = document.querySelector("#sheet:not([hidden]), #goal:not([hidden])")?.getBoundingClientRect(); card ? to(card.left + card.width / 2, card.top + card.height / 2, 0.8) : to(ox, oy + r); }
    else if (mood === "listen" || mood === "wake" || mood === "speak") (eye.tx = Math.sin(clock * 0.7) * 0.05), (eye.ty = Math.sin(clock * 0.53) * 0.04);
    else if (mood === "error") (eye.tx = 0), (eye.ty = 0.55);
    else if (mood === "hard") (eye.tx = 0.42 + Math.sin(clock * 0.8) * 0.12), (eye.ty = -0.5);
    else if (works) { const pane = [...document.querySelectorAll(".pane[data-front], .pane")].find((n) => !n.hidden && n.offsetWidth)?.getBoundingClientRect(); pane ? to(pane.left + pane.width / 2, pane.top + pane.height / 2) : ((eye.tx = Math.sin(clock * 1.7) * 0.5), (eye.ty = 0.12)); }
    else if (clock - touch.at < 2.5) to(touch.x, touch.y, 0.85);
    else if (clock > eye.look) { const near = Math.random() < 0.55; (eye.look = clock + 2.5 + Math.random() * 5), (eye.tx = near ? 0 : (Math.random() - 0.5) * 1.3), (eye.ty = near ? 0 : (Math.random() - 0.5) * 0.7); }
    const feel = window.jinn.feel, pose = feel?.pose || { top: 1, low: 1, smile: 0, tilt: 0, big: 1, dim: 0, wide: null, to: null }, looks = !asks && feel?.searches;
    if (looks) [eye.tx, eye.ty] = calm.matches ? [0, 0] : feel.line(clock);
    else if (!asks && pose.to) (eye.tx = pose.to[0] + Math.sin(clock * 0.9) * 0.03), (eye.ty = pose.to[1] + Math.sin(clock * 0.7) * 0.02);
    const pull = calm.matches ? 30 : looks ? 22 : 13; // quick, and then still: so eyes move
    for (const [k, v, t] of [["x", "vx", "tx"], ["y", "vy", "ty"]]) (eye[v] += ((eye[t] - eye[k]) * pull * pull - 2 * pull * eye[v]) * Math.min(dt, 0.03)), (eye[k] += eye[v] * Math.min(dt, 0.03));
    if (!calm.matches && clock > eye.next) (eye.blink = 1), (eye.next = clock + 3.5 + Math.random() * 6);
    eye.blink = Math.max(0, eye.blink - dt * 5.5);
    const soft = (key, value, speed) => (eye[key] += (value - eye[key]) * (1 - Math.exp(-dt * speed)));
    soft("wide", { listen: 0.5, wake: 0.55, speak: 0.4, hard: 0.24, tool: 0.26, error: 0.24, ask: 0.42 }[mood] ?? 0.32, 6), pose.wide !== null && !looks && !asks && soft("wide", pose.wide, 10), looks && soft("wide", 0.02, 9), soft("beams", works ? 0.45 : 0, 3), soft("bright", quiet ? 0 : 0.6, 3), soft("wait", asks ? 1 : mood === "error" ? 0.7 : 0, 4);
    soft("top", Math.min(pose.top, looks ? 0.8 : 1), 9), soft("low", Math.min(pose.low, looks ? 0.86 : 1), 9), soft("smile", pose.smile, 9), soft("tilt", looks ? 0 : pose.tilt, 5), soft("big", pose.big, 9), soft("dim", pose.dim, 4), soft("scan", looks ? 1 : 0, 5), soft("jelly", 0, 1.5);
    { const h = Math.min(dt, 0.03); eye.vh += (-eye.hop * 95 - eye.vh * 7.5) * h, (eye.hop += eye.vh * h); } // it jumps and settles on the water
    eye.turn += dt * (calm.matches ? 0 : { hard: 0.9, normal: 0.6, easy: 0.5, tool: 1.5 }[mood] ?? 0.035);
    for (let i = 0; i < 3; i++) (eye.tint[i] += (HUE[mood][i] - eye.tint[i]) * (1 - Math.exp(-dt * 4))), SIGN[mood] && (eye.sign[i] = SIGN[mood][i]);
  }
  let wet = null, soft_ = 0;
  function begin(width, height) {
    if (!K.on) return false;
    if (size[0] !== width || size[1] !== height) {
      for (const one of [wet, S, ...B]) one?.drop();
      const many = Math.min(gl.getParameter(gl.MAX_SAMPLES), (window.jinn.scene?.quality ?? 1) < 0.75 ? 0 : width * height > 1.7e6 || window.jinn.scene?.quality < 0.95 ? 2 : 4); // a weak card gets fewer points for each edge
      wet = target(width, height, many), S = target(width, height), B = [target(Math.ceil(width / 4), Math.ceil(height / 4)), target(Math.ceil(width / 4), Math.ceil(height / 4))], size = [width, height];
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error("no picture to draw into");
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, wet.f), gl.clear(gl.DEPTH_BUFFER_BIT);
    return true;
  }
  const empty = gl.createVertexArray();
  const draw = (one, set, to, w, h, how, n) => { gl.bindFramebuffer(gl.FRAMEBUFFER, to), gl.viewport(0, 0, w, h), gl.useProgram(one.p); let unit = 0; for (const [k, v] of Object.entries(set)) { const u = one.at[k]; if (u == null) continue; if (v?.t) gl.activeTexture(gl.TEXTURE0 + unit), gl.bindTexture(gl.TEXTURE_2D, v.t), gl.uniform1i(u, unit++); else if (typeof v === "number") gl.uniform1f(u, v); else gl[`uniform${v.length}f`](u, ...v); } gl.drawArrays(how, 0, n); };
  /** orb: where Jinn is, how large, and how much of it is there; voice: how loud somebody is. */
  function end(dt, width, height, { out = [width, height], orb, seen, voice, ball, state, asks }) {
    const now = performance.now(), W = innerWidth, H = innerHeight, still = calm.matches; clock += dt;
    made ||= programs();
    gl.bindVertexArray(empty), gl.disable(gl.BLEND);
    const blit = (from, to, how) => { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from.f), gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, to.f), gl.blitFramebuffer(0, 0, from.w, from.h, 0, 0, to.w, to.h, gl.COLOR_BUFFER_BIT, how); };
    blit(wet, S, gl.NEAREST), blit(S, B[0], gl.LINEAR);
    const blur = (d) => { draw(made.blur, { uS: B[0], uRes: [B[0].w, B[0].h], uDir: [d, 0] }, B[1].f, B[0].w, B[0].h, gl.TRIANGLES, 3), draw(made.blur, { uS: B[1], uRes: [B[0].w, B[0].h], uDir: [0, d] }, B[0].f, B[0].w, B[0].h, gl.TRIANGLES, 3); };
    if (seen > 0.02 && orb[1] > orb[2] * 0.4) { // the Orb on the water: from the small soft picture, so that no line of it breaks into dots
      blur(0.6), gl.enable(gl.BLEND), gl.blendFunc(gl.ONE, gl.ONE);
      draw(made.mirror, { uS: B[0], uBox: [orb[0] - orb[2] * 1.4, orb[1] + orb[2] * 0.94, orb[2] * 2.8, H - orb[1] - orb[2] * 0.94], uPage: [W, H], uOrb: [orb[0], orb[1], orb[2] * 1.02], uTime: still ? 0 : clock, uAlpha: 0.62 * seen }, S.f, S.w, S.h, gl.TRIANGLE_STRIP, 4);
      gl.disable(gl.BLEND);
    }
    if (now > due) gather(now);
    if (ball) gaze(dt, ball, state, asks);
    const live = shown.filter((s) => s.node.isConnected);
    if (live.length || seen > 0.02) blur(1), live.some((s) => s.kind[0] > 0.5) && blur(1.6);
    draw(made.copy, { uS: S, uRes: out }, null, ...out, gl.TRIANGLES, 3); // the room may be drawn with fewer points; the eye and the panes over it always have all of them
    gl.enable(gl.BLEND), gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    soft_ += (voice - soft_) * Math.min(1, dt * 9);
    if (ball && seen > 0.02) { const r = ball[2] * 0.735; draw(made.ball, { uS: S, uB: B[0], uBox: [ball[0] - r, ball[1] - r - eye.hop * r * 0.42, r * 2, r * 2], uPage: [W, H], uEye: [eye.x, eye.y, eye.lid * (1 - Math.sin(Math.min(1, eye.blink) * Math.PI) * 0.96), eye.wide], uLids: [eye.top, eye.low, eye.smile, eye.tilt], uFeel: [eye.big, eye.dim, eye.scan, eye.jelly], uMood: [eye.beams, eye.bright, eye.wait, 0], uTint: eye.tint, uTime: clock, uLive: seen, uLoud: soft_, uTurn: eye.turn, uSign: eye.sign, uOwn: 0, uFar: 0 }, null, ...out, gl.TRIANGLE_STRIP, 4); } // uOwn, uFar: the small eye of Space uses the same program, and what is not said here stays as it left it (31 Dec 2026)
    for (const s of live) {
      s.r = s.node.getBoundingClientRect(); const css = +getComputedStyle(s.node).opacity, near = clock - touch.at < 0.25 && inside(s, touch.x, touch.y);
      s.live = css; s.stir = still ? 0 : Math.max(0, s.stir - dt * 1.5);
      if (near && s.stir < 0.16) (s.stir = Math.min(0.16, s.stir + dt * 1.2)), (s.x = touch.x), (s.y = touch.y);
      if (s.live < 0.01 || s.r.width < 8 || s.r.bottom < 0 || s.r.top > H) continue;
      draw(made.pane, { uS: S, uB: B[0], uBox: [s.r.left, s.r.top, s.r.width, s.r.height], uRound: s.round, uPage: [W, H], uKind: [Math.min(1, s.kind[0] * K.clear), Math.min(0.82, s.kind[1] * (0.62 + 0.38 * K.clear))], uLight: [orb[0], orb[1], 0.55 + 0.45 * seen + soft_ * 0.4], uLive: s.live, uStir: s.stir, uOver: s.node.hasAttribute("data-over") ? 1 : 0 }, null, ...out, gl.TRIANGLE_STRIP, 4);
    }
    gl.bindVertexArray(null), gl.activeTexture(gl.TEXTURE0);
  }
  /** Is this place of the page under a pane? Names of folders are not written there. */
  const covers = (x, y, wide = 0, high = 0) => K.on && shown.some((s) => x + wide > s.r.left - 8 && x - wide < s.r.right + 8 && y + high > s.r.top - 8 && y - high < s.r.bottom + 8);
  /** Jinn while it floats over his folders: the same ball, small, with the same eye. It stands among them, so what is before it covers it. */
  function orb({ x, y, r, z, alpha }, width, height) {
    if (!made || alpha < 0.01 || !(r > 2)) return;
    gl.bindVertexArray(empty), draw(made.ball, { uBox: [x - r, y - r, r * 2, r * 2], uPage: [innerWidth, innerHeight], uEye: [eye.x, eye.y, eye.lid * (1 - Math.sin(Math.min(1, eye.blink) * Math.PI) * 0.96), eye.wide], uLids: [eye.top, eye.low, eye.smile, eye.tilt], uFeel: [eye.big, eye.dim, eye.scan, eye.jelly], uMood: [eye.beams, eye.bright, eye.wait, 0], uTint: eye.tint, uTime: clock, uLive: alpha, uLoud: soft_, uTurn: eye.turn, uSign: eye.sign, uOwn: 1, uFar: z }, wet.f, width, height, gl.TRIANGLE_STRIP, 4);
  }
  /** Something of his moved or opened: the pane answers once. */
  const stir = (node, strong = 0.7) => { const s = shown.find((o) => o.node === node); if (s) (s.stir = Math.max(s.stir, strong)), (s.x = s.r.left + s.r.width / 2), (s.y = s.r.top); };
  function set({ clear, on } = {}) {
    if (clear !== undefined) K.clear = clear;
    if (on !== undefined) K.on = on;
    root.classList.toggle("clear", K.on), root.style.setProperty("--veil", K.on ? "0" : "1");
    if (!K.on) for (const s of shown) s.node.removeAttribute("data-over");
  }
  window.jinn.glass = { begin, end, stir, set, covers, orb, eye, get on() { return K.on; }, get panes() { return shown.length; }, get shown() { return shown; }, fail(error) { console.warn("Glass:", error.message || error); set({ on: false }); gl.bindFramebuffer(gl.FRAMEBUFFER, null); } };
  set();
})();
