/* The tray at the bottom left: every view of Jinn lies in it. A press opens it and closes it. Whatever opens, by a word,
   a hand or the mouse, is seen to come out of it along a thread of light, and goes back into it when it is closed. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const HUES = { space: "#7cd8ff", mind: "#c3a6ff", bench: "#ffbf5e", web: "#6fb1ff", report: "#58d6a3", manual: "#ffd9a0", research: "#9fe0ff", trees: "#a7e79a", code: "#8fc7ff", log: "#ffb7a3", terminal: "#8df0c4" };
  const HINTS = { space: "Your folders and windows", mind: "What Jinn knows", bench: "3D things, taken apart", web: "The internet, in here", report: "What it learned today", manual: "How to use everything", research: "Questions with sources", trees: "Ideas as branches", code: "Works on your projects", log: "What went right and wrong", terminal: "Your own commands" };
  window.jinn.makeTray = ({ h, icon, still, small, changed }) => {
    const grid = h(".tiles", { role: "menu" }), panel = h("section", { id: "views", role: "group", "aria-label": "All views", "aria-hidden": "true" }, grid);
    const emblem = h("i.bowl", { "aria-hidden": "true" });
    emblem.innerHTML = '<svg viewBox="0 0 32 32"><g class="lights"><circle cx="9.5" cy="11" r="2.1"/><circle cx="16" cy="8" r="2.5"/><circle cx="22.5" cy="11" r="2.1"/></g><path class="dish" d="M4 17.5h6.2l1.9 3.2h7.8l1.9-3.2H28v5.2a3.6 3.6 0 0 1-3.6 3.6H7.6A3.6 3.6 0 0 1 4 22.7z"/></svg>';
    const name = h("span", null, "Views"), key = h("button", { id: "tray", "aria-label": "Views", "aria-expanded": "false", "aria-controls": "views", "data-tip": "Views|Everything Jinn can open. Or say its name" , onclick: () => toggle() }, emblem, name);
    const tiles = {}, was = {};
    let open_ = false, calm = 0;
    function toggle(on = !open_) {
      if (on === open_ || (on && small())) return;
      open_ = on;
      panel.classList.toggle("open", on), key.classList.toggle("open", on), document.body.classList.toggle("trayed", on);
      panel.setAttribute("aria-hidden", String(!on)), key.setAttribute("aria-expanded", String(on));
      panel.inert = !on, changed?.();
      if (on) (grid.querySelector("[aria-pressed=true]") || grid.firstElementChild)?.focus({ preventScroll: true });
      else if (panel.contains(document.activeElement)) key.focus({ preventScroll: true });
    }
    panel.inert = true;
    /** One view: its sign, its name, what it is for, and how it is opened. */
    function add(sign, word, title, onclick, target) {
      const hint = HINTS[target] || title.split("|")[1] || title, node = h("button.tile_", { role: "menuitem", "aria-label": word, style: `--n:${grid.children.length};--hue:${HUES[target] || "#7cd8ff"}`, onclick: () => (onclick(), setTimeout(toggle, 90, false)) }, h("i.sign", null, icon(sign)), h("b", null, word), h("small", null, hint));
      if (target) (node.dataset.for = target), (tiles[target] = { node, sign, word });
      grid.append(node);
    }
    // ── What comes out of the tray, and goes back into it ────────────────
    const middle = (node) => { const b = node.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; };
    function fly(target, out, panel_) {
      if (still || small() || document.hidden) return;
      const one = tiles[target], from = middle(emblem), box = panel_?.getBoundingClientRect(), to = box?.width ? [box.x + box.width / 2, box.y + Math.min(box.height / 2, innerHeight * 0.45)] : [innerWidth / 2, innerHeight * 0.42];
      const [a, b] = out ? [from, to] : [to, from], hue = HUES[target], lift = Math.min(150, Math.hypot(b[0] - a[0], b[1] - a[1]) * 0.24), bend = [(a[0] + b[0]) / 2 - lift * 0.5, (a[1] + b[1]) / 2 - lift];
      const at = (t) => [0, 1].map((i) => (1 - t) * (1 - t) * a[i] + 2 * t * (1 - t) * bend[i] + t * t * b[i]);
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS(svg.namespaceURI, "path");
      svg.setAttribute("class", "flight"), path.setAttribute("d", `M${a} Q${bend} ${b}`), path.setAttribute("stroke", hue), path.setAttribute("pathLength", "1"), svg.append(path);
      const light = h("i.flyer", { style: `--hue:${hue}` }, icon(one.sign));
      document.body.append(svg, light);
      const long = out ? 620 : 460, steps = 12;
      path.style.strokeDasharray = "1 1";
      path.animate([{ strokeDashoffset: "1" }, { strokeDashoffset: "0" }], { duration: long, easing: "cubic-bezier(.45,0,.25,1)", fill: "forwards" }); // it draws itself behind the light
      path.animate([{ opacity: 0.15 }, { opacity: 0.85, offset: 0.4 }, { opacity: 0 }], { duration: long + 60, fill: "forwards" });
      light.animate(Array.from({ length: steps + 1 }, (_, i) => { const t = i / steps, [x, y] = at(t), s = out ? 0.55 + t * 0.9 + (t > 0.85 ? (t - 0.85) * 9 : 0) : 1.4 - t * 0.95; return { transform: `translate(${x}px, ${y}px) translate(-50%, -50%) scale(${s})`, opacity: out ? (t < 0.08 ? 0 : t > 0.85 ? (1 - t) / 0.15 : 1) : t > 0.94 ? 0 : 0.95 }; }), { duration: long, easing: "cubic-bezier(.45,0,.25,1)", fill: "forwards" }).onfinish = () => (svg.remove(), light.remove(), out || pulse(hue));
      if (out) {
        pulse(hue);
        // The window itself grows out of the tray, where the light lands.
        if (box?.width) panel_.animate([{ translate: `${from[0] - to[0]}px ${from[1] - to[1]}px`, scale: "0.1", opacity: 0 }, { translate: `${(from[0] - to[0]) * 0.55}px ${(from[1] - to[1]) * 0.55}px`, scale: "0.24", opacity: 0.2, offset: 0.38 }, { opacity: 1, offset: 0.7 }, { translate: "0 0", scale: "1", opacity: 1 }], { duration: 680, easing: "cubic-bezier(.2,.8,.2,1)" });
      }
    }
    function pulse(hue) {
      key.style.setProperty("--hue", hue);
      key.classList.remove("gives"), void key.offsetWidth, key.classList.add("gives");
    }
    /** now: {view: false, or true, or the element it stands in}. Whatever changed since the last look is shown to come or to go. */
    function see(now) {
      const settled = performance.now() > calm;
      let last = "";
      for (const [target, there] of Object.entries(now)) {
        const one = tiles[target], on = Boolean(there);
        if (!one) continue;
        if (on) last = target;
        if (was[target] === on) continue;
        one.node.setAttribute("aria-pressed", String(on));
        if (settled && was[target] !== undefined) fly(target, on, there instanceof Element ? there : null);
        was[target] = on;
      }
      const word = last ? tiles[last].word : "Views";
      if (name.textContent !== word) {
        name.textContent = word, key.style.setProperty("--hue", HUES[last] || "#7cd8ff"), key.classList.toggle("holds", Boolean(last));
        if (!still) name.animate([{ opacity: 0, transform: "translateY(9px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
      }
    }
    /** At the start, and when the window changes its size, things appear without a show. */
    const quiet = (ms = 900) => (calm = performance.now() + ms);
    quiet(2500);
    addEventListener("pointerdown", (event) => open_ && !panel.contains(event.target) && !key.contains(event.target) && toggle(false), { capture: true });
    addEventListener("keydown", (event) => {
      if (!open_) return;
      if (event.key === "Escape") return event.stopPropagation(), toggle(false);
      const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 3, ArrowUp: -3 }[event.key], all = [...grid.children], i = all.indexOf(document.activeElement);
      if (step && i >= 0) event.preventDefault(), event.stopPropagation(), all[(i + step + all.length) % all.length].focus();
    }, { capture: true });
    return { key, panel, add, see, toggle, quiet, get open() { return open_; } };
  };
})();
