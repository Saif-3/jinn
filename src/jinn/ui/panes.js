/* The windows inside Jinn, kept apart. Until 30 Dec 2026 each window put itself in the middle, so two of them lay over
   each other. Now one place knows them all:

   - They share the free room without ever lying over each other. One alone has the size that suits it, two stand side by
     side, more of them in a grid. What finds no room goes down into the dock, the one that he has not touched longest.
   - He takes a window by its head and lays it where he likes. Over another window: the two change places. At an edge: it
     takes that half. Anywhere else: it stays there, and whatever lay under it makes room.
   - Every edge and corner can be pulled. A window that stands at that edge gives way, as with a divider.
   - The dock (dock.js) shows each window as one sign. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  // Escape has one meaning at a time: the uppermost thing goes, and nothing else. Every room used to listen for itself, so one
  // press closed the tray and a window with it (30 Dec 2026). This listener is the first of all; the page says what is on top.
  addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !event.isComposing && window.jinn.escape?.(event)) event.preventDefault(), event.stopImmediatePropagation();
  }, { capture: true });
  const GAP = 12, LEAST = { w: 380, h: 250 }, EASE = "cubic-bezier(0.22, 0.9, 0.24, 1)";
  /** kind: the element, how much of the room it likes when others stand beside it, and its size when it stands alone. */
  const KINDS = {
    web: ["web", 1.35, (a) => mid(a, 1900)], folder: ["shelf", 1.15, (a) => mid(a, 1320)], file: ["lens", 1, (a) => mid(a, file(a), 0.94)], pictures: ["gallery", 1.1, (a) => mid(a, 1500)],
    code: ["coder", 1.2, (a) => mid(a, 1500)], lu: ["lu", 1, (a) => mid(a, 1500)], tree: ["tree", 1.2, (a) => mid(a, 1500)], report: ["paper", 1, (a) => mid(a, 1080)],
    scribe: ["scribe", 0.72, (a) => { const w = Math.min(a.w, Math.max(400, Math.min(580, a.w * 0.32))), high = Math.min(a.h, Math.max(320, Math.min(520, a.h * 0.62))); return { x: a.x + a.w - w, y: a.y + a.h - high, w, h: high }; }], // small, and out of the middle
    terminal: ["terminal", 0.85, (a) => { const w = Math.min(a.w, Math.max(420, Math.min(760, a.w * 0.42))); return { x: a.x + a.w - w, y: a.y, w, h: a.h }; }],
  };
  for (let n = 2; n <= 4; n++) (KINDS[`folder${n}`] = [`shelf${n}`, ...KINDS.folder.slice(1)]), (KINDS[`file${n}`] = [`lens${n}`, ...KINDS.file.slice(1)]); // several folders and files can stand side by side
  const mid = (a, most, tall = 1) => { const w = Math.min(a.w, most), high = a.h * tall; return { x: a.x + (a.w - w) / 2, y: a.y + (a.h - high) / 2, w, h: high }; };
  const file = () => (document.querySelector(".lens iframe") ? 1420 : 980);
  const over = (a, b, slack = 2) => a.x + a.w > b.x + slack && b.x + b.w > a.x + slack && a.y + a.h > b.y + slack && b.y + b.h > a.y + slack;
  const clamp = (v, low, high) => Math.max(low, Math.min(Math.max(low, high), v));

  /** Boxes for some windows in one rectangle, or null when they would become too small. weights: how much each one likes. */
  function grid(room, weights) {
    const n = weights.length;
    if (!n) return [];
    const cut = (from, size, parts) => { const all = parts.reduce((s, p) => s + p, 0), free = size - GAP * (parts.length - 1); let at = from; return parts.map((p) => { const one = [at, (free * p) / all]; at += one[1] + GAP; return one; }); };
    const columns = (counts) => { // so many windows in each column
      let i = 0;
      const groups = counts.map((c) => weights.slice(i, (i += c)).map((w, k) => ({ w, i: i - c + k })));
      const wide = cut(room.x, room.w, groups.map((g) => Math.max(...g.map((o) => o.w)))), out = [];
      groups.forEach((g, c) => cut(room.y, room.h, g.map(() => 1)).forEach(([y, h], k) => (out[g[k].i] = { x: wide[c][0], y, w: wide[c][1], h })));
      return out;
    };
    const ways = { 1: [[1]], 2: [[1, 1], [2]], 3: [[1, 2], [1, 1, 1], [3]], 4: [[2, 2], [1, 1, 2]], 5: [[1, 2, 2], [2, 3]], 6: [[2, 2, 2], [3, 3]], 7: [[3, 2, 2]], 8: [[3, 3, 2]], 9: [[3, 3, 3]] }[n] || [];
    for (const way of ways) { const boxes = columns(way); if (boxes.every((b) => b.w >= LEAST.w - 1 && b.h >= LEAST.h - 1)) return boxes; }
    if (weights.some((w) => w !== weights[0])) return grid(room, weights.map(() => 1)); // the same for all of them, before one has to go
    return null;
  }

  /** The largest free rectangles between some boxes, the largest first. */
  function empties(room, boxes) {
    const xs = [...new Set([room.x, room.x + room.w, ...boxes.flatMap((b) => [b.x - GAP, b.x + b.w + GAP])])].filter((x) => x >= room.x && x <= room.x + room.w).sort((a, b) => a - b);
    const ys = [...new Set([room.y, room.y + room.h, ...boxes.flatMap((b) => [b.y - GAP, b.y + b.h + GAP])])].filter((y) => y >= room.y && y <= room.y + room.h).sort((a, b) => a - b);
    const out = [];
    for (let i = 0; i < xs.length; i++) for (let j = i + 1; j < xs.length; j++) for (let k = 0; k < ys.length; k++) for (let l = k + 1; l < ys.length; l++) {
      const r = { x: xs[i], y: ys[k], w: xs[j] - xs[i], h: ys[l] - ys[k] };
      if (r.w >= LEAST.w && r.h >= LEAST.h && !boxes.some((b) => over(r, b))) out.push(r);
    }
    return out.sort((a, b) => b.w * b.h - a.w * a.h);
  }
  window.jinn.paneMath = { grid, empties, over, GAP, LEAST }; // so that it can be tested by itself

  /** area(): the free room. down(kind): puts one into the dock. up(kind): brings it back. shut(kind): closes it. moving(on): something moves. */
  window.jinn.makePanes = ({ h, area, down, up, shut, note, moving, still, small, changed }) => {
    const open = new Map(); // kind → {kind, node, box, free, at}
    const ghost = h("i", { id: "ghost", hidden: "" });
    let room = null, held = null, turn = 0, wholeOne = "", aside = [];
    const node_ = (kind) => document.getElementById(KINDS[kind][0]);
    const there = (n) => n && !n.hidden && n.isConnected && !n.classList.contains("tucking"); // on its way into the dock: gone
    const list = () => [...open.values()];
    const recent = () => list().sort((a, b) => b.at - a.at);

    function show(one, glide = true) {
      const { node, box } = one, s = node.style;
      node.classList.toggle("glides", glide && !still);
      for (const [name, v] of [["--px", box.x], ["--py", box.y], ["--pw", box.w], ["--ph", box.h]]) s.setProperty(name, `${Math.round(v)}px`);
      node.dataset.wide = box.w < 600 ? "s" : box.w < 1000 ? "m" : "l", (node.dataset.tall = box.h < 420 ? "s" : "l");
    }
    let calmDown = 0;
    const clash = () => { const all = list(); return all.some((a, i) => all.some((b, j) => i < j && over(a.box, b.box))); };
    /** The last look before anything is shown: whatever still lies over another gets a place of its own. */
    function apart() {
      if (!clash()) return;
      const fixed = [];
      for (const o of recent()) {
        if (fixed.some((b) => over(b, o.box))) {
          const spot = empties(room, fixed)[0];
          if (!spot) return void split();
          const w = Math.min(spot.w, Math.max(LEAST.w, o.box.w)), high = Math.min(spot.h, Math.max(LEAST.h, o.box.h));
          o.box = { x: clamp(o.box.x, spot.x, spot.x + spot.w - w), y: clamp(o.box.y, spot.y, spot.y + spot.h - high), w, h: high };
        }
        fixed.push(o.box);
      }
    }
    function split() { const all = list(), boxes = grid(room, all.map((o) => KINDS[o.kind][1])); if (boxes) all.forEach((o, i) => ((o.box = boxes[i]), (o.free = false))); }
    /** All of them to their places. The web is a real page of another program: it is a picture while it moves. */
    function settle() {
      apart();
      for (const one of list()) show(one);
      moving(true), clearTimeout(calmDown), (calmDown = setTimeout(() => (list().forEach((o) => o.node.classList.remove("glides")), moving(false)), still ? 30 : 360));
      changed?.();
    }
    const alone = (one) => KINDS[one.kind][2](room);
    /** Laid out by his word, the windows keep their order from left to right when one goes or comes. */
    const byPlace = () => (list().some((o) => o.laid) ? list().sort((a, b) => (b.laid ? 1 : 0) - (a.laid ? 1 : 0) || a.box.x - b.box.x || a.box.y - b.box.y) : list());
    function tile(order = byPlace()) {
      let some = order;
      while (some.length) {
        if (some.length === 1) { some[0].box = alone(some[0]); break; }
        const boxes = grid(room, some.map((o) => KINDS[o.kind][1]));
        if (boxes) { some.forEach((o, i) => (o.box = boxes[i])); break; }
        const last = [...some].sort((a, b) => a.at - b.at)[0]; // no room for all: the one he left longest ago goes down
        some = some.filter((o) => o !== last), open.delete(last.kind), last.node.classList.remove("pane"), down(last.kind);
        note?.("There is no room for one more window beside the others, so the oldest one went down into the dock.");
      }
      some.forEach((o) => (o.free = o.laid = false));
      settle();
    }
    const inRoom = (b) => { const w = Math.min(b.w, room.w), high = Math.min(b.h, room.h); return { x: clamp(b.x, room.x, room.x + room.w - w), y: clamp(b.y, room.y, room.y + room.h - high), w, h: high }; };
    /** One of them has its place. Whatever it covers goes into the free room beside it. */
    function makeRoom(one) {
      one.box = inRoom(one.box);
      const others = recent().filter((o) => o !== one), fixed = [one.box, ...others.filter((o) => !over(o.box, one.box)).map((o) => o.box)], pushed = others.filter((o) => over(o.box, one.box));
      for (const o of pushed) {
        const spot = empties(room, fixed)[0];
        if (!spot) return half(one);
        const w = Math.min(spot.w, Math.max(LEAST.w, o.box.w)), high = Math.min(spot.h, Math.max(LEAST.h, o.box.h));
        o.box = { x: clamp(o.box.x, spot.x, spot.x + spot.w - w), y: clamp(o.box.y, spot.y, spot.y + spot.h - high), w, h: high }, (o.free = true), fixed.push(o.box);
      }
      settle();
    }
    /** It takes the half on whose side it lies, the others share the rest. */
    function half(one, side = "") {
      const others = list().filter((o) => o !== one), b = one.box, right = side ? side === "right" : b.x + b.w / 2 > room.x + room.w / 2;
      if (!others.length) {
        const w = (room.w - GAP) / 2, high = (room.h - GAP) / 2;
        one.box = { left: { x: room.x, y: room.y, w, h: room.h }, right: { x: room.x + room.w - w, y: room.y, w, h: room.h }, top: { x: room.x, y: room.y, w: room.w, h: high }, bottom: { x: room.x, y: room.y + room.h - high, w: room.w, h: high } }[side || (right ? "right" : "left")];
        one.free = true;
        return settle();
      }
      const upright = side === "top" || side === "bottom", size = upright ? (room.h - GAP) / 2 : (room.w - GAP) / 2;
      const mine = upright ? { x: room.x, y: side === "top" ? room.y : room.y + size + GAP, w: room.w, h: size } : { x: right ? room.x + size + GAP : room.x, y: room.y, w: size, h: room.h };
      const rest = upright ? { ...mine, y: side === "top" ? room.y + size + GAP : room.y } : { ...mine, x: right ? room.x : room.x + size + GAP };
      const boxes = grid(rest, others.map((o) => KINDS[o.kind][1]));
      if (!boxes) return tile([one, ...others]);
      one.box = mine, one.free = false, others.forEach((o, i) => ((o.box = boxes[i]), (o.free = false)));
      settle();
    }
    function front(one) {
      if (!one) return;
      one.at = ++turn;
      for (const o of list()) o.node.classList.toggle("front", o === one);
      changed?.();
    }

    // ── Coming and going ─────────────────────────────────────────────────
    function arrive(kind) {
      const node = node_(kind), one = { kind, node, box: null, free: false, at: ++turn };
      node.classList.add("pane"), dress(node, kind);
      const others = list();
      open.set(kind, one);
      if (wholeOne) (wholeOne = ""), (aside = []);
      if (others.some((o) => o.free)) { // he has laid them out himself: the new one takes what is free
        const spot = empties(room, others.map((o) => o.box)).find((r) => r.w >= 460 && r.h >= 300);
        if (spot) return (one.box = mid(spot, alone(one).w)), (one.free = true), show(one, false), front(one), settle();
      }
      one.box = alone(one), show(one, false), front(one), tile();
    }
    function gone(kind) {
      const one = open.get(kind);
      if (!one) return;
      open.delete(kind), one.node.classList.remove("pane", "front", "glides", "lifted");
      if (wholeOne) return wholeOne === kind ? back_() : undefined;
      if (!list().some((o) => o.free && !o.laid)) tile(); else settle(); // what he laid by hand stays; the rest shares the room that is free now
      front(recent()[0]);
    }
    /** Looks what stands there now. It is asked after every change, before anything is painted. */
    function look() {
      if (small()) return;
      const now = area();
      if (!room || Math.abs(room.x - now.x) + Math.abs(room.y - now.y) + Math.abs(room.w - now.w) + Math.abs(room.h - now.h) > 3) fit(now);
      for (const kind of Object.keys(KINDS)) {
        const on = there(node_(kind));
        if (on && !open.has(kind)) arrive(kind);
        else if (!on && open.has(kind)) gone(kind);
      }
      if (watched.size < Object.keys(KINDS).length) watch();
    }
    /** The room became larger or smaller: everything keeps its place in it, so nothing can come to lie over another. */
    function fit(now) {
      const was = room;
      room = now;
      if (!was || !open.size) return;
      if (wholeOne) { open.get(wholeOne).box = { ...room }; return settle(); }
      if (!list().some((o) => o.free)) return tile();
      const kx = room.w / was.w, ky = room.h / was.h;
      for (const o of list()) o.box = { x: room.x + (o.box.x - was.x) * kx, y: room.y + (o.box.y - was.y) * ky, w: o.box.w * kx, h: o.box.h * ky };
      if (list().some((o) => o.box.w < LEAST.w || o.box.h < LEAST.h)) tile(); else settle();
    }
    const watched = new Set(), seen = new MutationObserver(look);
    function watch() {
      for (const kind of Object.keys(KINDS)) { const n = node_(kind); if (n && !watched.has(n)) watched.add(n), seen.observe(n, { attributes: true, attributeFilter: ["hidden"] }); }
    }
    new MutationObserver(() => (watch(), look())).observe(document.body, { childList: true });
    addEventListener("resize", () => setTimeout(look));
    setInterval(look, 250);

    // ── Taken by the head, or by an edge ─────────────────────────────────
    const EDGES = ["n", "e", "s", "w", "ne", "se", "sw", "nw"];
    function dress(node, kind) {
      if (node.querySelector(":scope > .edge")) return;
      node.append(h("i.grip", { "aria-hidden": "true" }), ...EDGES.map((e) => h(`i.edge.to-${e}`, { "data-edge": e, "aria-hidden": "true" })));
      if (node.dataset.pane) return;
      node.dataset.pane = kind;
      new MutationObserver(() => node.classList.contains("pane") && !node.querySelector(":scope > .edge") && dress(node, kind)).observe(node, { childList: true }); // some windows draw themselves anew
      node.addEventListener("pointerdown", (event) => take(kind, event), { capture: true });
      node.addEventListener("contextmenu", (event) => { if (head(event) && open.has(kind)) event.preventDefault(), openMenu(kind, event.clientX, event.clientY); });
      node.addEventListener("dblclick", (event) => { if (head(event) && open.has(kind)) event.preventDefault(), event.stopPropagation(), large(kind); }, { capture: true });
    }
    const head = (event) => event.target.closest(".grip") || (event.target.closest("header") && !event.target.closest("button, input, a, label, [role=tab], .t-block") && !getSelection().toString());
    function take(kind, event) {
      const one = open.get(kind);
      if (!one || event.button) return;
      if (recent()[0] !== one) front(one);
      const edge = event.target.dataset?.edge;
      if (!edge && !head(event)) return;
      event.preventDefault(), event.stopPropagation();
      held = { one, edge, x: event.clientX, y: event.clientY, from: { ...one.box }, moved: false, was: new Map(list().map((o) => [o.kind, { ...o.box }])), id: event.pointerId };
      if (edge) held.beside = neighbours(one, edge);
      one.node.setPointerCapture(event.pointerId);
      one.node.addEventListener("pointermove", move), one.node.addEventListener("pointerup", drop), one.node.addEventListener("pointercancel", drop);
    }
    /** The whole line between the windows moves, as in a wall of drawers: all that end at it, and all that begin there. */
    function neighbours(one, edge) {
      const out = [], all = list(), near = (p, q) => Math.abs(p - q) < GAP + 10;
      const line = (side, at, size, across, wide) => { // side: "e" or "s" of what lies before the line, its opposite of what lies behind it
        const [here, there_] = side === "e" ? ["e", "w"] : ["s", "n"], behind = edge.includes(there_), where = behind ? one.box[at] - GAP : one.box[at] + one.box[size];
        const before = new Set(behind ? [] : [one]), after = new Set(behind ? [one] : []), touch = (p, set) => [...set].some((o) => o.box[across] < p.box[across] + p.box[wide] && p.box[across] < o.box[across] + o.box[wide]);
        for (let more = true; more; ) {
          more = false;
          for (const o of all) {
            if (!after.has(o) && near(o.box[at] - GAP, where) && touch(o, before)) after.add(o), (more = true);
            if (!before.has(o) && near(o.box[at] + o.box[size], where) && touch(o, after)) before.add(o), (more = true);
          }
        }
        for (const o of before) if (o !== one) out.push([o, here]);
        for (const o of after) if (o !== one) out.push([o, there_]);
      };
      if (/[ew]/.test(edge)) line("e", "x", "w", "y", "h");
      if (/[ns]/.test(edge)) line("s", "y", "h", "x", "w");
      return out;
    }
    function pull(from, edge, dx, dy) {
      const b = { ...from };
      if (edge.includes("e")) b.w = clamp(from.w + dx, LEAST.w, room.x + room.w - from.x);
      if (edge.includes("s")) b.h = clamp(from.h + dy, LEAST.h, room.y + room.h - from.y);
      if (edge.includes("w")) (b.w = clamp(from.w - dx, LEAST.w, from.x + from.w - room.x)), (b.x = from.x + from.w - b.w);
      if (edge.includes("n")) (b.h = clamp(from.h - dy, LEAST.h, from.y + from.h - room.y)), (b.y = from.y + from.h - b.h);
      return b;
    }
    let frame = 0, last = null;
    const move = (event) => { last = event; frame ||= requestAnimationFrame(() => ((frame = 0), held && drag(last))); };
    function drag(event) {
      let dx = event.clientX - held.x, dy = event.clientY - held.y;
      const { one, edge } = held;
      if (!held.moved) {
        if (Math.hypot(dx, dy) < 5) return;
        (held.moved = true), moving(true), document.body.classList.add("lifting"), one.node.classList.add("lifted");
        if (!edge && one.box.w > room.w * 0.8 && one.box.h > room.h * 0.8) { // it fills the room: taken hold of, it becomes one that can be laid somewhere
          const w = Math.max(LEAST.w, one.box.w * 0.62), high = Math.max(LEAST.h, one.box.h * 0.66), part = (held.x - one.box.x) / one.box.w;
          held.from = { x: held.x - w * part, y: one.box.y, w, h: high };
        }
        wholeOne = "", (aside = []);
      }
      if (edge) {
        // The others may not become too small: the pull ends where the first of them has its least size.
        for (const [o, side] of held.beside) {
          const was = held.was.get(o.kind);
          if (side === "w") dx = Math.min(dx, was.w - LEAST.w);
          if (side === "e") dx = Math.max(dx, LEAST.w - was.w);
          if (side === "n") dy = Math.min(dy, was.h - LEAST.h);
          if (side === "s") dy = Math.max(dy, LEAST.h - was.h);
        }
        one.box = pull(held.from, edge, dx, dy);
        const lay = new Map(list().map((o) => [o, o.box]));
        const ex = edge.includes("w") ? one.box.x - held.from.x : one.box.w - held.from.w, ey = edge.includes("n") ? one.box.y - held.from.y : one.box.h - held.from.h;
        const now = new Map(held.beside.map(([o]) => [o, held.was.get(o.kind)]));
        for (const [o, side] of held.beside) now.set(o, pull(now.get(o), side, ex, ey));
        for (const [o, box] of now) o.box = box;
        if (clash()) { for (const [o, box] of lay) o.box = box; return; } // it stops where another window stands
        for (const o of now.keys()) show(o, false);
        return show(one, false);
      }
      one.box = { ...held.from, x: clamp(held.from.x + dx, room.x - held.from.w + 120, room.x + room.w - 120), y: clamp(held.from.y + dy, room.y - 6, room.y + room.h - 46) };
      show(one, false), aim(event);
    }
    /** Shows where it will lie when he lets go. */
    function aim({ clientX: x, clientY: y }) {
      const { one } = held, edge = 26, w = (room.w - GAP) / 2;
      const on = list().find((o) => o !== one && x > o.box.x && x < o.box.x + o.box.w && y > o.box.y && y < o.box.y + o.box.h);
      held.to = x < room.x + edge ? "left" : x > room.x + room.w - edge ? "right" : y < room.y + 8 ? "whole" : on ? on : "";
      const box = held.to === "left" ? { x: room.x, y: room.y, w, h: room.h } : held.to === "right" ? { x: room.x + room.w - w, y: room.y, w, h: room.h } : held.to === "whole" ? room : held.to ? held.to.box : null;
      ghost.hidden = !box;
      if (box) Object.assign(ghost.style, { left: `${box.x}px`, top: `${box.y}px`, width: `${box.w}px`, height: `${box.h}px` });
    }
    function drop(event) {
      if (!held) return;
      const { one, edge, to, moved, was, from } = held;
      one.node.removeEventListener("pointermove", move), one.node.removeEventListener("pointerup", drop), one.node.removeEventListener("pointercancel", drop);
      cancelAnimationFrame(frame), (frame = 0);
      if (moved && last && event.type === "pointerup") drag(last);
      held = null, (last = null), (ghost.hidden = true);
      document.body.classList.remove("lifting"), one.node.classList.remove("lifted");
      if (!moved) return;
      if (event.type === "pointercancel") { for (const o of list()) if (was.has(o.kind)) o.box = was.get(o.kind); return settle(); }
      (one.free = true), (one.laid = false);
      if (edge) return makeRoom(one);
      if (to === "whole") return (one.box = was.get(one.kind)), large(one.kind);
      if (to === "left" || to === "right") return half(one, to);
      if (to) { // over another window: they change places
        const mine = was.get(one.kind);
        (one.box = { ...to.box }), (to.box = { ...mine }), (one.free = to.free);
        void from;
        return settle();
      }
      makeRoom(one);
    }

    // ── What he says, and what the keys beside "Close" do ────────────────
    /** One alone, in the whole room. The others wait in the dock, and come back when it becomes small again. */
    function large(kind) {
      const one = open.get(kind);
      if (!one) return false;
      if (wholeOne === kind) return back_(), true;
      const others = list().filter((o) => o !== one).map((o) => o.kind);
      aside = others, others.forEach((k) => (open.get(k).node.classList.remove("pane"), open.delete(k), down(k)));
      (wholeOne = kind), (one.box = { ...room }), (one.free = false), one.node.classList.add("whole"), front(one), settle();
      return true;
    }
    function back_() {
      const one = open.get(wholeOne), come = aside;
      (wholeOne = ""), (aside = []);
      if (one) one.node.classList.remove("whole");
      come.forEach((k) => up(k));
      look(), tile();
    }
    addEventListener("keydown", (event) => { // Ctrl+Alt+arrows: the window in front to that side
      const side = event.ctrlKey && event.altKey && { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "whole", ArrowDown: "down" }[event.key], one = recent()[0];
      if (!side || !one || small()) return;
      event.preventDefault(), act(side === "whole" ? "large" : side, one.kind);
    });
    /** Several of them exactly so: a box for each, in parts of the room (0 to 1). When one would become too small to be used,
        they share the room evenly instead. Nothing that he did not name may stand here any more: the page has put it down. */
    function lay(kinds, parts, swap = false) {
      look();
      const some = kinds.map((k) => open.get(k)).filter(Boolean);
      if (!some.length) return false;
      if (wholeOne) open.get(wholeOne)?.node.classList.remove("whole"), (wholeOne = ""), (aside = []);
      if (swap && some.length === 2) { const [a, b] = some, box = a.box; return (a.box = b.box), (b.box = box), (a.free = b.free = true), front(a), settle(), true; }
      if (some.length === kinds.length && list().length === some.length && parts?.length === some.length) {
        const wide = room.w + GAP, high = room.h + GAP, boxes = parts.map(([x, y, w, k]) => ({ x: room.x + x * wide, y: room.y + y * high, w: w * wide - GAP, h: k * high - GAP }));
        const fits = boxes.every((b) => b.w >= LEAST.w - 1 && b.h >= LEAST.h - 1), even = fits ? boxes : grid(room, some.map(() => 1));
        if (even) {
          some.forEach((o, i) => ((o.box = even[i]), (o.free = o.laid = true)));
          [...some].reverse().forEach((o) => (o.at = ++turn));
          return front(some[0]), settle(), true;
        }
      }
      return tile(), true;
    }
    /** do: front, left, right, top, bottom, large, small, tidy. True when it was done. */
    function act(what, kind = "") {
      const one = open.get(kind) || recent()[0];
      if (what === "tidy") return open.size ? (tile(), true) : false;
      if (!one) return false;
      front(one);
      if (["left", "right", "top", "bottom"].includes(what)) return half(one, what), true;
      if (what === "large") return wholeOne === one.kind || large(one.kind);
      if (what === "small") return wholeOne ? (back_(), true) : ((one.box = mid(room, Math.max(LEAST.w, one.box.w * 0.7), 0.7)), (one.free = true), makeRoom(one), true);
      if (what === "down") return down(one.kind), true;
      if (what === "front" && open.size > 1) { // the largest place is for it
        const most = [...list()].sort((a, b) => b.box.w * b.box.h - a.box.w * a.box.h)[0];
        if (most !== one && most.box.w * most.box.h > one.box.w * one.box.h * 1.05) [most.box, one.box] = [one.box, most.box], settle();
      }
      return true;
    }
    // ── The menu: every place with one press, for a hand that does not like to drag ──
    const PLACES = [["left", "Left", "3px 20px 3px 3px"], ["right", "Right", "3px 3px 3px 20px"], ["top", "Top", "3px 3px 13px 3px"], ["bottom", "Bottom", "13px 3px 3px 3px"]];
    let menu = null, rest = 0;
    function closeMenu() { if (!menu) return; menu.remove(), (menu = null), removeEventListener("pointerdown", away, true), moving(false); }
    const away = (event) => menu && !menu.contains(event.target) && closeMenu();
    function openMenu(kind, x, y, focus) {
      closeMenu();
      if (!open.has(kind) || small()) return;
      moving(true); // the web gives way to a picture of itself, so that the menu can lie over it
      const press = (what) => () => (closeMenu(), act(what, kind));
      menu = h("div", { id: "places_", role: "menu", "aria-label": "Where shall this window stand?" }, ...PLACES.map(([what, word, inside]) => h("button", { role: "menuitem", onclick: press(what) }, h("i", { style: `--in:${inside}`, "aria-hidden": "true" }), word)),
        h("hr"), h("button.wide", { role: "menuitem", onclick: press(wholeOne === kind ? "small" : "large") }, wholeOne === kind ? "As before" : "Whole room"), h("button.wide", { role: "menuitem", onclick: press("tidy") }, "Tidy all"), h("button.wide", { role: "menuitem", onclick: press("down") }, "Put down"), h("button.wide", { role: "menuitem", onclick: () => (closeMenu(), shut(kind)) }, "Close"));
      document.body.append(menu);
      const { offsetWidth: w, offsetHeight: high } = menu;
      Object.assign(menu.style, { left: `${clamp(x - w / 2, 8, innerWidth - w - 8)}px`, top: `${clamp(y, 8, innerHeight - high - 8)}px` });
      menu.addEventListener("pointerleave", () => (rest = setTimeout(closeMenu, 420))), menu.addEventListener("pointerenter", () => clearTimeout(rest));
      menu.addEventListener("keydown", (event) => {
        const all = [...menu.querySelectorAll("button")], at = all.indexOf(document.activeElement), step = { ArrowRight: 1, ArrowDown: at < 4 ? 4 : 2, ArrowLeft: -1, ArrowUp: at < 6 ? -4 : -2 }[event.key];
        if (event.key === "Escape") event.stopPropagation(), closeMenu(), open.get(kind)?.node.querySelector("header button")?.focus();
        else if (step) event.preventDefault(), all[(at + step + all.length) % all.length].focus();
      });
      addEventListener("pointerdown", away, true);
      if (focus) menu.querySelector("button").focus();
    }
    /** The key for the whole room opens the menu when the pointer rests on it, or with the arrow down. */
    function key(button, kind) {
      const at = () => { const b = button.getBoundingClientRect(); return [b.x + b.width / 2, b.bottom + 5]; };
      let wait = 0;
      button.addEventListener("pointerenter", (event) => event.pointerType === "mouse" && (wait = setTimeout(() => button.isConnected && openMenu(kind, ...at()), 620)));
      button.addEventListener("pointerleave", () => (clearTimeout(wait), menu && (rest = setTimeout(closeMenu, 420))));
      button.addEventListener("pointerdown", () => (clearTimeout(wait), closeMenu()));
      button.addEventListener("keydown", (event) => event.key === "ArrowDown" && (event.preventDefault(), openMenu(kind, ...at(), true)));
      return button;
    }
    document.body.append(ghost);
    watch();
    return { look, act, lay, large, key, get menu() { return Boolean(menu); }, closeMenu, get list() { return recent().map(({ kind, box, free }) => ({ kind, box: { ...box }, free })); }, get room() { return room; }, get over() { return clash(); }, get front() { return recent()[0]?.kind || ""; }, get whole() { return wholeOne; }, get moving() { return Boolean(held?.moved); } };
  };
})();
