/* The dock at the left edge: one sign for every window that is open in Jinn, in the order in which they came. A window that
   was put down waits here as well, dimmed. Closed, its sign goes. (Saif, 30 Dec 2026) */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const SIGNS = { web: ["globe", "#6fb1ff"], folder: ["folder", "#7cd8ff"], file: ["page", "#ffd9a0"], pictures: ["picture", "#ff9fc4"], code: ["pen", "#8fc7ff"], scribe: ["code", "#8df0c4"], lu: ["lamp", "#ffd27a"], tree: ["branch", "#a7e79a"], report: ["report", "#58d6a3"], terminal: ["terminal", "#8df0c4"], lesson: ["hand", "#ffbf5e"], settings: ["gear", "#c9d6ee"], space: ["space", "#7cd8ff"], mind: ["mind", "#c3a6ff"], bench: ["bench", "#ffbf5e"], talk: ["talk", "#9fe0ff"] };
  /** press(one): the sign was pressed. close(one): its little cross. */
  window.jinn.makeDock = ({ h, icon, still, press, close }) => {
    const bar = h("nav", { id: "dock", "aria-label": "Open windows", hidden: "" }), signs = new Map();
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
        if (still) node.remove(); else node.animate([{ opacity: 1, height: `${node.offsetHeight}px`, scale: "1" }, { opacity: 0, height: "0px", margin: "-3px 0", scale: "0.6" }], { duration: 190, easing: "ease-in" }).onfinish = () => node.remove();
      }
      for (const one of list) {
        let node = signs.get(one.id);
        if (!node) {
          signs.set(one.id, (node = make(one))), bar.append(node);
          if (!still) node.animate([{ opacity: 0, scale: "0.5", translate: "-14px 0" }, { opacity: 1, scale: "1", translate: "0 0" }], { duration: 280, easing: "cubic-bezier(0.18, 1.3, 0.4, 1)" });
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
    return { bar, see, run };
  };
})();
