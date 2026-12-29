/* A tree that he can walk through: the branches of a subject, the chapters of a book, what Jinn keeps about him, or the
   ways in which it thought about a question. The trunk stands at the left and the limbs grow out of it, thinner from fork to
   fork, in the order in which they are read. Pressing a branch opens it, dragging moves the tree, the wheel makes it larger. */
(() => {
  "use strict";
  const { scene, stage, rooms } = window.jinn, NS = "http://www.w3.org/2000/svg";
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, EASE = "cubic-bezier(0.2, 0.9, 0.25, 1)";
  const HUES = ["#6fd3ff", "#8fe6b4", "#ffcf7a", "#c6a8ff", "#ff9fae", "#7fe8e0", "#f3e58c"];
  let kit = null, box = null, field, plane, lines, title, about, tree = null, open_ = new Set(), at = { x: 0, y: 0, k: 1 }, chosen = "", spots = new Map(), held = null, fresh = new Set();

  function make() {
    const { h, round, pill } = kit;
    box = h("section.glass.room", { id: "tree", "aria-label": "Tree", tabindex: "-1", hidden: "" });
    title = h("b", { dir: "auto" }), about = h("aside", { dir: "auto", "aria-live": "polite" }), lines = document.createElementNS(NS, "svg"), plane = h(".plane", { role: "tree" }), field = h(".field", null, plane);
    plane.append(lines);
    box.append(h("header", null, title, h(".tools", null, pill("sec.sm", "Open all", () => all(true)), pill("sec.sm", "Fold", () => all(false)), pill("sec.sm", "Whole tree", () => fit(true)), kit.minus("tree", "large"), round("close", "Close", close, "large"))), field, about);
    document.body.insertBefore(box, document.getElementById("corner"));
    field.addEventListener("pointerdown", (event) => {
      if (event.button) return;
      held = { x: event.clientX, y: event.clientY, from: { ...at }, far: 0, id: event.pointerId };
    });
    field.addEventListener("pointermove", (event) => {
      if (!held || held.id !== event.pointerId) return;
      const dx = event.clientX - held.x, dy = event.clientY - held.y;
      held.far = Math.max(held.far, Math.hypot(dx, dy));
      if (held.far < 5) return;
      field.setPointerCapture(event.pointerId), (at.x = held.from.x + dx), (at.y = held.from.y + dy), move();
    });
    for (const kind of ["pointerup", "pointercancel"]) field.addEventListener(kind, () => setTimeout(() => (held = null)));
    field.addEventListener("wheel", (event) => {
      event.preventDefault();
      if (event.shiftKey) return (at.x -= event.deltaY || event.deltaX), move();
      zoom(Math.exp(-event.deltaY * 0.0014), event.clientX, event.clientY);
    }, { passive: false });
    addEventListener("resize", () => box.hidden || (lay(), fit()));
    addEventListener("keydown", (event) => {
      if (box.hidden || /INPUT|TEXTAREA/.test(event.target.tagName)) return;
      if (event.key === "Escape") return event.preventDefault(), event.stopPropagation(), close();
      const way = { ArrowDown: 1, ArrowUp: -1 }[event.key], all_ = [...plane.querySelectorAll(".node")], i = all_.indexOf(document.activeElement);
      if (way && all_.length) event.preventDefault(), event.stopPropagation(), all_[Math.max(0, Math.min(all_.length - 1, i + way))].focus();
      if ((event.key === "ArrowRight" || event.key === "ArrowLeft") && i >= 0) event.preventDefault(), event.stopPropagation(), fold(all_[i].dataset.id, event.key === "ArrowRight");
    }, { capture: true });
  }
  const lay = () => { const { left, right, bottom } = scene.home(); const w = right - left - 48; Object.assign(box.style, { left: `${left + 24}px`, top: "20px", width: `${w}px`, height: `${bottom - 34}px` }); };
  const move = (soft) => { plane.style.transition = soft && !calm ? `transform 420ms ${EASE}` : "none"; plane.style.transform = `translate(${at.x}px, ${at.y}px) scale(${at.k})`; };
  function zoom(by, cx, cy) {
    const r = field.getBoundingClientRect(), x = (cx ?? r.x + r.width / 2) - r.x, y = (cy ?? r.y + r.height / 2) - r.y, k = Math.max(0.3, Math.min(2.2, at.k * by));
    (at.x = x - ((x - at.x) * k) / at.k), (at.y = y - ((y - at.y) * k) / at.k), (at.k = k), move();
  }

  const walk = (node, id = "0", depth = 0, hue = "", from = null, out = []) => {
    const one = { node, id, depth, hue, from, kids: [] };
    out.push(one);
    if (from) from.kids.push(one);
    if (open_.has(id)) (node.children || []).forEach((c, i) => walk(c, `${id}.${i}`, depth + 1, depth ? hue : HUES[i % HUES.length], one, out));
    return out;
  };
  const count = (node) => (node.children || []).reduce((n, c) => n + 1 + count(c), 0);

  function draw(soft = true) {
    const { h } = kit, rows = walk(tree.root), before = spots;
    const seen = new Map([...plane.querySelectorAll(".node")].map((n) => [n.dataset.id, n]));
    fresh = new Set();
    for (const one of rows) {
      let b = seen.get(one.id);
      seen.delete(one.id);
      const kids = (one.node.children || []).length;
      if (!b) {
        b = h("button.node", { "data-id": one.id, role: "treeitem", onclick: () => held?.far > 5 || press(one.id) });
        plane.append(b), fresh.add(one.id);
      }
      b.className = `node d${Math.min(3, one.depth)}${one.node.best ? " best" : ""}${tree.kind === "thinking" && one.depth === 1 && !one.node.best ? " lost" : ""}${one.id === chosen ? " on" : ""}`;
      b.style.setProperty("--hue", one.hue || "#bfe4ff");
      b.setAttribute("aria-expanded", kids ? String(open_.has(one.id)) : "");
      const mark = one.node.sign ? h(`i.sign${one.node.sign === "+" ? ".plus" : ".less"}`, null, one.node.sign === "+" ? "+" : "−") : null;
      b.replaceChildren(...[mark, h("span", { dir: "auto" }, one.node.name, tree.kind === "thinking" && one.depth && one.node.note ? h("small", null, one.node.note) : ""), one.node.marks !== undefined && one.depth === 1 ? h("em", { title: "How well it held" }, `${Math.round(one.node.marks * 100)}%`) : null, kids && !open_.has(one.id) ? h("u", null, String(count(one.node))) : null].filter(Boolean));
      one.b = b;
    }
    seen.forEach((n) => n.remove());
    // Widths first: every fork stands as far to the right as the widest one before it needs.
    const deep = [];
    rows.forEach((r) => ((r.w = r.b.offsetWidth), (r.h = r.b.offsetHeight), (deep[r.depth] = Math.max(deep[r.depth] || 0, r.w))));
    const left = deep.reduce((all_, w) => [...all_, all_.at(-1) + w + 74], [0]);
    let down = 0;
    const set = (r) => {
      r.x = left[r.depth];
      if (!r.kids.length) return (r.y = down + r.h / 2), void (down += r.h + (r.depth > 1 ? 8 : 16));
      const start = down;
      r.kids.forEach(set);
      const lack = r.h + 8 - (down - start); // a tall branch with one small twig: the twig stands at its middle
      if (lack > 0) { const push = (k) => ((k.y += lack / 2), k.kids.forEach(push)); r.kids.forEach(push), (down = start + r.h + 8); }
      r.y = (r.kids[0].y + r.kids.at(-1).y) / 2;
      down += 10;
    };
    set(rows[0]);
    const old = spots;
    spots = new Map(rows.map((r) => [r.id, r]));
    for (const r of rows) {
      const was = old.get(r.id), home = r.from && (old.get(r.from.id) || r.from);
      r.b.style.transition = "none";
      const to = `translate(${r.x}px, ${r.y - r.h / 2}px)`;
      if (calm || !soft) r.b.style.transform = to;
      else if (was) r.b.animate([{ transform: `translate(${was.x}px, ${was.y - r.h / 2}px)` }, { transform: to }], { duration: 420, easing: EASE }), (r.b.style.transform = to);
      else {
        const from = home ? `translate(${home.x + 30}px, ${home.y - r.h / 2}px) scale(0.6)` : `${to} scale(0.8)`;
        r.b.animate([{ opacity: 0, transform: from }, { opacity: 0, transform: from, offset: 0.25 }, { opacity: 1, transform: to }], { duration: 480 + r.depth * 130, easing: EASE, fill: "backwards" }), (r.b.style.transform = to);
      }
    }
    limbs(rows, soft && before.size);
    plane.size = { w: left[deep.length - 1] + deep.at(-1), h: down };
  }
  function limbs(rows) {
    lines.replaceChildren();
    for (const r of rows) {
      if (!r.from) continue;
      const p = r.from, x = p.x + p.w, end = r.x - 4, mid = x + (end - x) * 0.5, thick = Math.max(1.4, 7 - r.depth * 2.2) * (0.75 + Math.min(1, count(r.node) / 14) * 0.6);
      const path = document.createElementNS(NS, "path");
      path.setAttribute("d", `M${x - 6} ${p.y} C${mid} ${p.y}, ${mid - 12} ${r.y}, ${end} ${r.y}`);
      path.setAttribute("stroke", r.hue || "#bfe4ff"), path.setAttribute("stroke-width", thick.toFixed(1));
      path.classList.toggle("lost", tree.kind === "thinking" && r.depth === 1 && !r.node.best), path.classList.toggle("best", Boolean(r.node.best));
      lines.append(path);
      if (!calm && fresh.has(r.id)) { const long = path.getTotalLength(); path.animate([{ strokeDasharray: `${long}`, strokeDashoffset: `${long}` }, { strokeDasharray: `${long}`, strokeDashoffset: "0" }], { duration: 460 + r.depth * 120, easing: "cubic-bezier(0.3, 0.7, 0.2, 1)", fill: "backwards" }); }
    }
  }
  /** The whole tree, or as much of it as can still be read. */
  function fit(soft) {
    const { w, h: tall } = plane.size, r = { w: field.clientWidth - 40, h: field.clientHeight - 30 };
    at.k = Math.max(0.62, Math.min(1.12, r.w / w, r.h / tall));
    (at.x = Math.max(20, (r.w + 40 - w * at.k) / 2)), (at.y = tall * at.k > r.h ? field.clientHeight / 2 - spots.get("0").y * at.k : (field.clientHeight - tall * at.k) / 2), move(soft);
  }
  /** So that a branch he opened is in sight. */
  function show(id) {
    const r = spots.get(id);
    if (!r) return;
    const inside = [r, ...r.kids], right = Math.max(...inside.map((n) => n.x + n.w)) * at.k + at.x, low = Math.max(...inside.map((n) => n.y + n.h)) * at.k + at.y, top = Math.min(...inside.map((n) => n.y - n.h)) * at.k + at.y;
    if (right > field.clientWidth - 24) at.x -= Math.min(right - field.clientWidth + 24, r.x * at.k + at.x - 24);
    if (top < 12) at.y += 12 - top;
    else if (low > field.clientHeight - 12) at.y -= Math.min(low - field.clientHeight + 12, top - 12);
    move(true);
  }
  function tell(one) {
    const path = [];
    for (let r = one; r; r = r.from) path.unshift(r.node.name);
    const { h, pill } = kit, can = ["subject", "book"].includes(tree.kind) && one.depth;
    about.replaceChildren(h("small", null, path.slice(0, -1).join(" › ")), h("strong", null, one.node.name), one.node.note ? h("p", null, one.node.note) : "",
      can ? h(".ways", null, pill("sec.sm", tree.kind === "book" ? "Ask about it" : "Let it grow", () => { const line = document.getElementById("prompt"); line.value = tree.kind === "book" ? `In the book ${tree.title}, explain “${one.node.name}”` : `Let the branch “${one.node.name}” of the tree ${tree.title} grow`; line.focus(), line.dispatchEvent(new Event("input", { bubbles: true })); })) : "");
  }
  function press(id) {
    const one = spots.get(id);
    if (!one) return;
    const was = chosen === id;
    chosen = id;
    if ((one.node.children || []).length && (was || !open_.has(id))) open_.has(id) && id !== "0" ? open_.delete(id) : open_.add(id);
    draw(), tell(spots.get(id)), show(id);
  }
  function fold(id, on) { if (on) open_.add(id); else if (id !== "0") open_.delete(id); draw(), show(id); }
  function all(on) {
    const every = (node, id = "0") => { (node.children || []).length && open_.add(id), (node.children || []).forEach((c, i) => every(c, `${id}.${i}`)); };
    open_ = new Set(["0"]);
    if (on) every(tree.root);
    draw(), fit(true);
  }
  function open(found) {
    if (!found?.root) return;
    if (kit.small()) kit.setShape("full");
    kit.closeSheet();
    if (!box) make();
    const new_ = box.hidden;
    (tree = found), (open_ = new Set(["0"])), (spots = new Map()), (chosen = "0");
    plane.querySelectorAll(".node").forEach((n) => n.remove());
    title.textContent = tree.title, (box.hidden = false), lay(), stage.cards(true);
    const total = count(tree.root);
    (tree.root.children || []).forEach((c, i) => (tree.kind === "thinking" ? c.best || total < 16 : total < 26) && open_.add(`0.${i}`));
    draw(), fit(), tell(spots.get("0"));
    if (new_ && !calm) box.animate([{ opacity: 0, transform: "translateY(26px) scale(0.96)" }, { opacity: 1, transform: "none" }], { duration: 420, easing: EASE });
    box.focus({ preventScroll: true });
  }
  function close() {
    if (!box || box.hidden) return;
    const end = () => { (box.hidden = true), stage.cards(false); };
    calm ? end() : (box.animate([{ opacity: 1 }, { opacity: 0, transform: "translateY(18px) scale(0.97)" }], { duration: 230, easing: "ease-in" }).onfinish = end);
  }
  const give = rooms.give;
  rooms.give = (tools) => { (kit = tools), give(tools); };
  rooms.tree = {
    open, close, get on() { return Boolean(box && !box.hidden); }, get name() { return tree?.title || "Tree"; },
    keep() { const was = tree; return () => open(was); },
    two(d) { if (d.grow) zoom(Math.exp(d.grow * 1.35)); (at.x += d.x * innerWidth), (at.y += d.y * innerHeight), move(); },
    /** “open mechanics”, “fold it”, “the whole tree”: said while a tree lies there. */
    hear(said) {
      if (!box || box.hidden || said.split(" ").length > 8) return false;
      const does = [[/^(?:open|show) (?:all|everything|every branch)|সব (?:খোলো|খুলে দাও|দেখাও)/, () => all(true)], [/^fold|^collapse|গুটাও|গুটিয়ে/, () => all(false)], [/bigger|larger|zoom in|বড় কর/, () => zoom(1.35)], [/smaller|zoom out|ছোট কর/, () => zoom(0.74)], [/whole tree|পুরো(?:টা| গাছ| ট্রি)/, () => fit(true)], [/^close|^বন্ধ|^done$/, close]].find(([rule]) => rule.test(said));
      if (does) return does[1](), true;
      const name = said.replace(/^(?:open|show(?: me)?|go to)\s+(?:the )?(?:branch )?|\s*(?:branch|শাখা(?:টা)?|খোলো|দেখাও|খুলে দাও)\s*/g, "").trim();
      if (!/^(?:open|show|go to)|শাখা|খোলো|দেখাও/.test(said) || name.length < 3) return false;
      const find = (node, id = "0", way = []) => (node.name.toLowerCase().includes(name) && id !== "0" ? [id, way] : (node.children || []).reduce((hit, c, i) => hit || find(c, `${id}.${i}`, [...way, id]), null));
      const hit = find(tree.root);
      if (!hit) return false;
      hit[1].forEach((id) => open_.add(id)), (chosen = ""), draw(), press(hit[0]);
      return true;
    },
  };
})();
