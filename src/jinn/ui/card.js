/* The page of the lantern that floats over his other programs (card.html): it gives agenda.js what the large page gives it, and tells
   the window (desktop.py) how large the card is, so that every click beside it goes to what lies below. */
(() => {
  "use strict";
  const CLOSE = "M7 7l10 10M17 7L7 17", bar = document.getElementById("bar");
  const tellWindow = (what, more = {}) => console.debug(`jinn:window ${JSON.stringify({ what, ...more })}`);
  function h(what, props, ...children) {
    const [tag, ...classes] = what.split("."), node = document.createElement(tag || "div");
    node.className = classes.join(" ");
    if (node.localName === "button") node.type = "button";
    for (const [name, value] of Object.entries(props || {})) name.startsWith("on") ? (node[name] = value) : value !== undefined && value !== false && node.setAttribute(name, value);
    node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
    return node;
  }
  const cross = () => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("viewBox", "0 0 24 24"), s.setAttribute("class", "i"), p.setAttribute("d", CLOSE), s.append(p); return s; };
  const post = (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) => (tellWindow("told"), r));
  window.jinn.agenda.give({
    h, post, tellWindow, outer: true, inWindow: true, small: () => true, bn: () => window.jinn.tongue?.now === "bn",
    pill: (kind, text, onclick) => h(`button.btn.${kind}`, { onclick }, text), round: (_name, title, onclick) => h("button.rnd.bare", { "aria-label": title, onclick }, cross()),
    setShape: () => tellWindow("come"),
  });
  let last = "", shrink = 0;
  new ResizeObserver(() => {
    const { width, height } = bar.getBoundingClientRect(), w = Math.ceil(width), t = Math.ceil(height), now = [innerWidth - w, innerHeight - t, w, t];
    clearTimeout(shrink);
    const send = () => String(now) !== last && ((last = String(now)), tellWindow("region", { region: now }));
    last && (w < Number(last.split(",")[2]) || t < Number(last.split(",")[3])) ? (shrink = setTimeout(send, 450)) : send();
  }).observe(bar);
  bar.addEventListener("dblclick", (event) => event.target.closest("button") || tellWindow("come"));
})();
