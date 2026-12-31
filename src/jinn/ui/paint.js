/* A pencil that draws on the graphics card. An ordinary canvas is drawn by the processor in this
   window and cost forty milliseconds a picture on Saif's laptop; this costs less than one. Lines,
   lights and rings are collected and drawn together, in the pixels of the page. Words are ordinary
   text of the page, so that they stay sharp. */
(() => {
  "use strict";
  const gl = window.jinn?.gl;
  const TAU = Math.PI * 2, clamp = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
  const colors = new Map();
  const rgb = (hex) => {
    let c = colors.get(hex);
    if (!c) colors.set(hex, (c = [1, 3, 5].map((i) => parseInt(hex.length < 7 ? hex[(i + 1) / 2].repeat(2) : hex.slice(i, i + 2), 16) / 255)));
    return c;
  };
  const MANY = 90000, DOTS = 6000;
  const lines = new Float32Array(MANY * 8), dots = new Float32Array(DOTS * 9);
  let ln = 0, dn = 0, ready = null;

  function program(vertex, fragment) {
    const made = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, `#version 300 es\nprecision highp float;\n${text}`), gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
      gl.attachShader(made, shader);
    }
    gl.linkProgram(made);
    if (!gl.getProgramParameter(made, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(made));
    return made;
  }
  function begin() {
    const table = (size, data, parts) => {
      const array = gl.createVertexArray(), buffer = gl.createBuffer();
      gl.bindVertexArray(array), gl.bindBuffer(gl.ARRAY_BUFFER, buffer), gl.bufferData(gl.ARRAY_BUFFER, data.byteLength, gl.DYNAMIC_DRAW);
      let at = 0;
      parts.forEach((n, i) => (gl.enableVertexAttribArray(i), gl.vertexAttribPointer(i, n, gl.FLOAT, false, size * 4, at * 4), (at += n)));
      gl.bindVertexArray(null);
      return { array, buffer };
    };
    const line = program(`layout(location=0) in vec2 p; layout(location=1) in vec4 c; layout(location=2) in vec2 s; uniform vec2 uRes; out vec4 v; out vec2 w;
      void main() { v = c; w = s; gl_Position = vec4(p.x / uRes.x * 2.0 - 1.0, 1.0 - p.y / uRes.y * 2.0, 0.0, 1.0); }`,
      `in vec4 v; in vec2 w; out vec4 o; void main() { float a = v.a * clamp((1.0 - abs(w.x)) * w.y, 0.0, 1.0); o = vec4(v.rgb * a, a * 0.55); }`);
    const dot = program(`layout(location=0) in vec3 p; layout(location=1) in vec4 c; layout(location=2) in vec2 k; uniform vec2 uRes; uniform float uUnit; out vec4 v; out vec3 w;
      void main() { v = c; w = vec3(k, p.z); gl_PointSize = p.z * 2.0 * uUnit; gl_Position = vec4(p.x / uRes.x * 2.0 - 1.0, 1.0 - p.y / uRes.y * 2.0, 0.0, 1.0); }`,
      `in vec4 v; in vec3 w; out vec4 o; void main() { float d = length(gl_PointCoord - 0.5) * 2.0, a;
        if (w.x < 0.5) { a = v.a * pow(max(0.0, 1.0 - d), 2.2) * 0.9; o = vec4(v.rgb * a, 0.0); return; }
        if (w.x < 1.5) a = v.a * clamp((1.0 - d) * w.z, 0.0, 1.0); else a = v.a * clamp(1.0 - (abs(d * w.z - (w.z - w.y - 0.5)) - w.y * 0.5) , 0.0, 1.0);
        o = vec4(v.rgb * a, a * 0.6); }`);
    const at = (p) => ({ p, res: gl.getUniformLocation(p, "uRes"), unit: gl.getUniformLocation(p, "uUnit") });
    ready = { line: at(line), dot: at(dot), lines: table(8, lines, [2, 4, 2]), dots: table(9, dots, [3, 4, 2]) };
  }
  function corner(x, y, c, a, side, wide) {
    const i = ln * 8;
    lines[i] = x, lines[i + 1] = y, lines[i + 2] = c[0], lines[i + 3] = c[1], lines[i + 4] = c[2], lines[i + 5] = a, lines[i + 6] = side, lines[i + 7] = wide;
    ln++;
  }
  /** One straight piece; colour and strength may change along it. */
  function piece(ax, ay, bx, by, ca, aa, cb, ab, wide, wideEnd = wide) {
    if (ln + 6 > MANY) return;
    const dx = bx - ax, dy = by - ay, long = Math.hypot(dx, dy);
    if (long < 0.01) return;
    const ra = wide / 2 + 0.8, rb = wideEnd / 2 + 0.8, nx = -dy / long, ny = dx / long;
    corner(ax + nx * ra, ay + ny * ra, ca, aa, 1, ra), corner(ax - nx * ra, ay - ny * ra, ca, aa, -1, ra), corner(bx + nx * rb, by + ny * rb, cb, ab, 1, rb);
    corner(bx + nx * rb, by + ny * rb, cb, ab, 1, rb), corner(ax - nx * ra, ay - ny * ra, ca, aa, -1, ra), corner(bx - nx * rb, by - ny * rb, cb, ab, -1, rb);
  }
  function mark(x, y, r, color, alpha, kind, wide = 0) {
    if (dn >= DOTS || alpha <= 0.01 || r <= 0.2) return;
    const c = rgb(color), i = dn++ * 9;
    dots[i] = x, dots[i + 1] = y, dots[i + 2] = r, dots[i + 3] = c[0], dots[i + 4] = c[1], dots[i + 5] = c[2], dots[i + 6] = clamp(alpha), dots[i + 7] = kind, dots[i + 8] = wide;
  }
  const curve = (a, b, c, x) => [(1 - x) ** 2 * a[0] + 2 * x * (1 - x) * b[0] + x * x * c[0], (1 - x) ** 2 * a[1] + 2 * x * (1 - x) * b[1] + x * x * c[1]];
  const g = {
    piece,
    rgb,
    glow: (x, y, r, color = "#7cd8ff", alpha = 1) => mark(x, y, r, color, alpha, 0),
    dot: (x, y, r, color = "#fbf1dc", alpha = 1) => mark(x, y, r + 0.7, color, alpha, 1),
    node(x, y, r = 4, color = "#7cd8ff", alpha = 1) {
      g.glow(x, y, r * 4.6, color, alpha * 0.85), g.dot(x, y, r, "#ffffff", alpha);
    },
    ring(x, y, r, color = "#7cd8ff", wide = 2, alpha = 1) {
      mark(x, y, r + wide / 2 + 1, color, alpha, 2, wide);
    },
    line(points, color = "#7cd8ff", wide = 2, alpha = 1, closed = false) {
      if (alpha <= 0.01) return;
      const c = rgb(color), n = points.length - (closed ? 0 : 1);
      for (let i = 0; i < n; i++) { const p = points[i], q = points[(i + 1) % points.length]; piece(p[0], p[1], q[0], q[1], c, clamp(alpha), c, clamp(alpha), wide); }
    },
    /** From one strength to another along the way. */
    fade(a, b, color, wide, from, to, colorTo = color) {
      piece(a[0], a[1], b[0], b[1], rgb(color), clamp(from), rgb(colorTo), clamp(to), wide);
    },
    way(points, color, wide, alpha, dash = 0, gap = 0, slide = 0) { // a line of stitches
      const c = rgb(color);
      let along = -(((slide % (dash + gap)) + dash + gap) % (dash + gap));
      for (let i = 0; i + 1 < points.length; i++) {
        const [ax, ay] = points[i], [bx, by] = points[i + 1], long = Math.hypot(bx - ax, by - ay), from = along;
        for (let k = Math.floor(from / (dash + gap)); k * (dash + gap) < from + long; k++) {
          const s = Math.max(0, k * (dash + gap) - from), e = Math.min(long, k * (dash + gap) + dash - from);
          if (e > s) piece(ax + ((bx - ax) * s) / long, ay + ((by - ay) * s) / long, ax + ((bx - ax) * e) / long, ay + ((by - ay) * e) / long, c, alpha, c, alpha, wide);
        }
        along += long;
      }
    },
    strand(a, b, bend = 0, color = "#7cd8ff", wide = 2, alpha = 1, part = 1) {
      const m = [(a[0] + b[0]) / 2 - (b[1] - a[1]) * bend, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bend];
      if (wide && alpha > 0.01 && part > 0) { const points = []; for (let i = 0; i <= 14; i++) points.push(curve(a, m, b, (i / 14) * clamp(part))); g.line(points, color, wide, alpha); }
      return (x) => curve(a, m, b, x);
    },
    fill(points, color, alpha) { // convex shapes only
      const c = rgb(color);
      for (let i = 1; i + 1 < points.length && ln + 3 < MANY; i++) for (const p of [points[0], points[i], points[i + 1]]) corner(p[0], p[1], c, alpha, 0, 9);
    },
  };

  // A drawing as a texture, shown in pieces that can each lie somewhere else.
  let tiles = null;
  const batch = new Float32Array(200 * 6 * 6);
  g.texture = (canvas) => {
    const made = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, made), gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true), gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, canvas), gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.generateMipmap(gl.TEXTURE_2D), gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR), gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE), gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return made;
  };
  /** They are kept until flush, so that they lie over the lines. */
  g.cells = (texture, tint, fill) => {
    const own = [];
    fill((...one) => own.push(one));
    pictures.push([texture, tint, own]);
  };
  let pictures = [];
  function putPictures() {
    if (!tiles) {
      const p = program(`layout(location=0) in vec2 p; layout(location=1) in vec2 t; layout(location=2) in vec2 k; uniform vec2 uRes; out vec2 v, w;
        void main() { v = t; w = k; gl_Position = vec4(p.x / uRes.x * 2.0 - 1.0, 1.0 - p.y / uRes.y * 2.0, 0.0, 1.0); }`,
        `in vec2 v, w; uniform sampler2D uPic; uniform vec3 uTint; out vec4 o; void main() { vec4 c = texture(uPic, v); o = vec4(mix(c.rgb, uTint * (c.a * 0.8 + dot(c.rgb, vec3(0.3)) * 0.5), w.y), c.a) * w.x; }`);
      const array = gl.createVertexArray(), buffer = gl.createBuffer();
      gl.bindVertexArray(array), gl.bindBuffer(gl.ARRAY_BUFFER, buffer), gl.bufferData(gl.ARRAY_BUFFER, batch.byteLength, gl.DYNAMIC_DRAW);
      for (let i = 0; i < 3; i++) gl.enableVertexAttribArray(i), gl.vertexAttribPointer(i, 2, gl.FLOAT, false, 24, i * 8);
      tiles = { p, array, buffer, res: gl.getUniformLocation(p, "uRes"), tint: gl.getUniformLocation(p, "uTint") };
    }
    gl.useProgram(tiles.p), gl.uniform2f(tiles.res, innerWidth, innerHeight), gl.bindVertexArray(tiles.array), gl.bindBuffer(gl.ARRAY_BUFFER, tiles.buffer), gl.activeTexture(gl.TEXTURE0);
    for (const [texture, tint, list] of pictures) {
      let n = 0;
      for (const [x0, y0, x1, y1, u0, v0, u1, v1, a, light] of list.slice(0, 200)) for (const [x, y, u, v] of [[x0, y0, u0, v0], [x1, y0, u1, v0], [x0, y1, u0, v1], [x1, y0, u1, v0], [x1, y1, u1, v1], [x0, y1, u0, v1]]) batch.set([x, y, u, v, a, light], n), (n += 6);
      gl.bindTexture(gl.TEXTURE_2D, texture), gl.uniform3fv(tiles.tint, rgb(tint)), gl.bufferSubData(gl.ARRAY_BUFFER, 0, batch.subarray(0, n)), gl.drawArrays(gl.TRIANGLES, 0, n / 6);
    }
    pictures = [];
  }

  // Words: a pool of page elements, moved but not laid out again.
  const said = new Map();
  let shelf = null, turn = 0;
  g.say = (key, text, x, y, { size = 14, alpha = 1, bold = 500, color = "#fff", align = "center", kind = "", note = "" } = {}) => {
    const wide = size * 0.27 * String(text).length, mid = align === "center" ? x : align === "right" ? x - wide : x + wide;
    if (alpha <= 0.02 || window.jinn.glass?.covers(mid, y, wide, size * 0.6)) return;
    if (!shelf) (shelf = document.createElement("div")), (shelf.id = "words3d"), shelf.setAttribute("aria-hidden", "true"), document.body.insertBefore(shelf, document.getElementById("board") || null);
    let one = said.get(key);
    if (!one) (one = { node: document.createElement("span") }), shelf.append(one.node), said.set(key, one);
    const { node } = one;
    if (one.text !== text) (one.text = text), (one.note = ""), (node.textContent = /^(?:c|file|trip|way)/.test(key) ? text : window.jinn.tongue?.tr(text) ?? text); // names of his own things stay as they are
    if ((one.note || "") !== note) { one.note = note; node.querySelector("small")?.remove(); if (note) { const small = document.createElement("small"); (small.textContent = window.jinn.tongue?.tr(note) ?? note), node.append(small); } }
    const look = `${kind}|${size | 0}|${bold}|${color}|${align}`;
    if (one.look !== look) (one.look = look), (node.className = kind), (node.style.font = `${bold} ${size | 0}px var(--ui)`), (node.style.color = color), (one.shift = align === "center" ? "-50%" : align === "right" ? "-100%" : "0");
    node.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) translate(${one.shift}, -50%)`;
    const shown = alpha.toFixed(2);
    if (one.alpha !== shown) node.style.opacity = one.alpha = shown;
    one.turn = turn;
  };
  /** Draw what was collected, over what is there. */
  g.flush = (unit) => {
    turn++;
    for (const [key, one] of said) if (one.turn !== turn - 1) one.node.remove(), said.delete(key);
    if (!ln && !dn && !pictures.length) return;
    if (!ready) begin();
    gl.enable(gl.BLEND), gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA), gl.disable(gl.DEPTH_TEST);
    for (const [kind, buffer, data, count, size, how] of [[ready.line, ready.lines, lines, ln, 8, gl.TRIANGLES], [ready.dot, ready.dots, dots, dn, 9, gl.POINTS]]) {
      if (!count) continue;
      gl.useProgram(kind.p), gl.uniform2f(kind.res, innerWidth, innerHeight), kind.unit && gl.uniform1f(kind.unit, unit);
      gl.bindVertexArray(buffer.array), gl.bindBuffer(gl.ARRAY_BUFFER, buffer.buffer), gl.bufferSubData(gl.ARRAY_BUFFER, 0, data.subarray(0, count * size)), gl.drawArrays(how, 0, count);
    }
    if (pictures.length) putPictures();
    gl.bindVertexArray(null);
    ln = dn = 0;
  };
  g.program = program;
  window.jinn.paint = g;
})();
