/* The dock beside the time, at the lower right: one sign for every window that is open in Jinn, in the order in which they came. A window that
   was put down waits here as well, dimmed. Closed, its sign goes. (Saif, 30 Dec 2026) */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const SIGNS = { web: ["globe", "#6fb1ff"], folder: ["folder", "#7cd8ff"], file: ["page", "#ffd9a0"], pictures: ["picture", "#ff9fc4"], code: ["pen", "#8fc7ff"], scribe: ["code", "#8df0c4"], lu: ["lamp", "#ffd27a"], tree: ["branch", "#a7e79a"], report: ["report", "#58d6a3"], terminal: ["terminal", "#8df0c4"], lesson: ["hand", "#ffbf5e"], settings: ["gear", "#c9d6ee"], space: ["space", "#7cd8ff"], mind: ["mind", "#c3a6ff"], bench: ["bench", "#ffbf5e"], talk: ["talk", "#9fe0ff"] };
  /** press(one): the sign was pressed. close(one): its little cross. */
  window.jinn.makeDock = ({ h, icon, still, press, close, all }) => {
    const bar = h("nav", { id: "dock", "aria-label": "Open windows", hidden: "" }), signs = new Map(), more = h("button.more", { hidden: "", onclick: () => all?.() });
    bar.append(more);
    /** What finds no place between the bar and the time is behind one key: the Harbour shows all of them. */
    function fit() {
      const nodes = [...signs.values()], side = [...(bar.parentElement?.children || [])].filter((n) => n !== bar && n.offsetWidth).map((n) => n.getBoundingClientRect()).sort((a, b) => a.left - b.left)[0], left = document.getElementById("bar")?.getBoundingClientRect().right || 0;
      const room = side?.width ? Math.max(1, Math.floor((side.left - left - 42) / 46)) : 9, away = nodes.length > room ? nodes.length - room + 1 : 0, order = [...nodes].sort((a, b) => (a.one.state === "down" ? 0 : 1) - (b.one.state === "down" ? 0 : 1)); // what waits steps back first
      nodes.forEach((node) => { const off = order.indexOf(node) < away; if (node.hidden !== off) node.hidden = off; });
      if (more.hidden === Boolean(away)) more.hidden = !away;
      if (away && more.textContent !== `+${away}`) (more.textContent = `+${away}`), more.setAttribute("aria-label", `${away} more windows`), (more.dataset.tip = `${away} more|Press to see everything that is open or waits`);
    }
    const short = (name) => { const n = name.replace(/\.[a-z0-9]{1,5}$/i, ""); return n.length > 11 ? `${n.slice(0, 10).trimEnd()}…` : n; };
    function make(one) {
      const [sign, hue] = SIGNS[one.kind] || ["page", "#7cd8ff"], word = h("span", { dir: "auto" }), key = h("button.app", { onclick: () => press(node.one) }, h("i", null, icon(sign)), word);
      const node = h(".slot", { style: `--hue:${hue}` }, key, h("button.x", { onclick: () => close(node.one) }, icon("close")));
      node.key = key, node.word = word;
      return node;
    }
    /** list: [{id, kind, name, state: "front" | "open" | "down"}]. Only what changed is touched. */
    function see(list) {
      for (const [id, node] of signs) {
        if (list.some((one) => one.id === id) || node.going) continue;
        node.going = true, signs.delete(id);
        if (still) node.remove(); else node.animate([{ opacity: 1, width: `${node.offsetWidth}px`, scale: "1" }, { opacity: 0, width: "0px", margin: "0 -1px", scale: "0.6" }], { duration: 190, easing: "ease-in" }).onfinish = () => node.remove();
      }
      for (const one of list) {
        let node = signs.get(one.id);
        if (!node) {
          signs.set(one.id, (node = make(one))), more.before(node);
          if (!still) node.animate([{ opacity: 0, scale: "0.5", translate: "0 12px" }, { opacity: 1, scale: "1", translate: "0 0" }], { duration: 280, easing: "cubic-bezier(0.18, 0.92, 0.4, 1)" });
        }
        node.one = one;
        const says = { front: "in front. Press to put it down", open: "open. Press to bring it forward", down: "put down. Press to open it again" }[one.state];
        if (node.dataset.state !== one.state) node.dataset.state = one.state;
        if ((node.dataset.work || "") !== (one.work || "")) node.dataset.work = one.work || ""; // someone is at work in it, or has finished
        if (node.word.textContent !== short(one.name)) node.word.textContent = short(one.name);
        const label = `${one.name}, ${says}`;
        if (node.key.getAttribute("aria-label") !== label) node.key.setAttribute("aria-label", label), (node.key.dataset.tip = `${one.name}|${says[0].toUpperCase()}${says.slice(1)}`), node.lastChild.setAttribute("aria-label", `Close ${one.name}`), (node.lastChild.dataset.tip = "Close it");
        node.key.setAttribute("aria-current", String(one.state === "front"));
      }
      fit();
      const empty = !list.length;
      if (bar.hidden !== empty) (bar.hidden = empty), document.body.classList.toggle("docked", !empty);
    }
    /** A window runs down into its sign, or comes up out of it. */
    function run(id, box, up) {
      const node = signs.get(id);
      if (still || !node || !box?.width) return;
      const to = node.getBoundingClientRect(), k = [to.width / box.width, to.height / box.height], light = h("i.running", { style: `--hue:${node.style.getPropertyValue("--hue")};left:${box.x}px;top:${box.y}px;width:${box.width}px;height:${box.height}px` });
      const small = { transform: `translate(${to.x - box.x}px, ${to.y - box.y}px) scale(${k[0]}, ${k[1]})`, opacity: 0.2 }, large = { transform: "none", opacity: 0.75 };
      document.body.append(light);
      light.animate(up ? [small, { ...large, opacity: 0 }] : [large, small], { duration: up ? 260 : 300, easing: "cubic-bezier(0.4, 0, 0.2, 1)" }).onfinish = () => light.remove();
    }
    // ── The Harbour ──────────────────────────────────────────────────────
    // Asked for with the voice, everything that is open or waits here is shown as a tree: a limb for each kind of work, a leaf for
    // each window, also those that stand on his own desktop. Pressed, a leaf comes to the front; its cross closes it, wherever it is.
    const LIMBS = [["Files", "folder", "#7cd8ff", ["folder", "file", "pictures"]], ["Web", "globe", "#6fb1ff", ["web"]], ["Code", "code", "#8df0c4", ["code", "scribe", "terminal"]], ["Thinking", "branch", "#c3a6ff", ["tree", "lu", "lesson", "mind"]], ["Report", "report", "#58d6a3", ["report"]], ["Views", "space", "#7cd8ff", ["space", "bench"]]];
    let grove = null;
    function shutHarbour() { grove?.remove(), (grove = null); }
    /** list: as for see(). desk: the windows of his own desktop, [{id, program, title, small}]. */
    function harbour(list, desk = [], front = () => {}) {
      shutHarbour();
      const limbs = LIMBS.map(([name, sign, hue, kinds]) => ({ name, sign, hue, all: list.filter((one) => kinds.includes(one.kind)).map((one) => ({ sign: SIGNS[one.kind]?.[0] || "page", name: one.name, state: one.state, go: () => (one.state === "front" ? shutHarbour() : press(one)), shut: () => close(one) })) }));
      limbs.push({ name: "On your desktop", sign: "small", hue: "#ffd9a0", all: desk.slice(0, 8).map((w) => ({ sign: "small", name: w.title || w.program, state: w.small ? "down" : "open", go: () => front(w) })) });
      const some = limbs.filter((l) => l.all.length), tree = h(".grove"), lines = document.createElementNS("http://www.w3.org/2000/svg", "svg"), says = { front: "in front", open: "open", down: "waits" };
      lines.setAttribute("class", "limbs"), tree.append(lines);
      grove = h("aside", { id: "harbour", "aria-label": "Harbour: what is open and what waits" }, h("header", null, h("b", null, "Harbour"), h("small", null, `${list.length} here, ${desk.length} on your desktop`), h("button.rnd", { "aria-label": "Close", onclick: shutHarbour }, icon("close"))), tree);
      let i = 0;
      for (const l of some) tree.append((l.row = h(".limb", { style: `--hue:${l.hue}` }, (l.head = h("b", null, icon(l.sign), l.name)), h(".leaves", null, ...l.all.map((leaf) => (leaf.node = h(".leaf", { "data-state": leaf.state, style: `animation-delay:${0.12 + 0.03 * i++}s` }, h("button", { dir: "auto", onclick: () => (leaf.go(), setTimeout(shutHarbour, 120)) }, icon(leaf.sign), h("span", null, leaf.name), h("small", null, says[leaf.state])), leaf.shut && h("button.rnd", { "aria-label": `Close ${leaf.name}`, onclick: () => (leaf.shut(), leaf.node.remove(), draw()) }, icon("close")))))))));
      if (!some.length) tree.append(h("p.none", null, "Nothing is open, and nothing waits here."));
      document.body.append(grove);
      const draw = () => { // the limbs: from the stem to each kind, and from there to its leaves
        const box = tree.getBoundingClientRect(), at = (n, side) => { const r = n.getBoundingClientRect(); return [(side ? r.right + 8 : r.left - 6) - box.left, r.top + r.height / 2 - box.top]; }, stem = [2, box.height / 2], bend = (a, b) => `M${a[0]} ${a[1]}C${(a[0] + b[0]) / 2} ${a[1]} ${(a[0] + b[0]) / 2} ${b[1]} ${b[0]} ${b[1]}`;
        lines.replaceChildren(...some.flatMap((l) => { const left = l.all.filter((leaf) => leaf.node.isConnected); if (!left.length) return l.row.remove(), []; return [[stem, at(l.head)], ...left.map((leaf) => [at(l.head, true), at(leaf.node)])].map(([a, b]) => { const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", bend(a, b)), p.setAttribute("pathLength", "1"), (p.style.stroke = l.hue + "99"); return p; }); }));
      };
      draw();
      return grove;
    }
    addEventListener("pointerdown", (event) => grove && !grove.contains(event.target) && !bar.contains(event.target) && shutHarbour(), { capture: true });
    return { bar, see, run, harbour, shutHarbour, get harbours() { return Boolean(grove); } };
  };
})();
