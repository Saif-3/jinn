/* Jinn over his other programs: a small pill of night glass whose edge is alive.
   The light on the edge is the aura of the sky (city.js) in small, with the same colours and the same meaning: teal and almost out
   while nothing happens, ice blue while Jinn listens, violet while it thinks, green while it works, gold when it needs his yes,
   rose when something went wrong. It turns faster when there is more to do and swells with the voice. An answer, a question or a
   lantern makes the pill grow into a card, and when it is over the card draws back into the pill. */
(() => {
  "use strict";
  const page = document.body, bar = document.getElementById("bar"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const EDGE = { // three colours, how strong, seconds for one turn
    idle: ["#2fa7a0", "#3f7fd6", "#7cd8ff", 0.5, 16], wake: ["#8fd8ff", "#d9f3ff", "#6f9bff", 1, 6], listen: ["#9fdcff", "#4fc3ff", "#8fe6d4", 1, 6],
    easy: ["#6f9bff", "#8a86ff", "#7cd8ff", 0.95, 5], normal: ["#8a86ff", "#c6a8ff", "#6f9bff", 1, 3.6], hard: ["#a45cff", "#ff9fc4", "#8a86ff", 1, 2.6],
    tool: ["#38d39a", "#8fe6b4", "#4fc3ff", 1, 3.4], speak: ["#4fc3ff", "#9fdcff", "#8a86ff", 1, 5], success: ["#4fe0b0", "#d9f3ff", "#7cd8ff", 1, 6],
    ask: ["#ffb648", "#ffe2ad", "#ff9f6b", 1, 7], error: ["#ff5a78", "#ffb4a6", "#c6a8ff", 0.95, 9], off: ["#2fa7a0", "#3f7fd6", "#2fa7a0", 0.2, 30],
  };
  const make = (id, ...kids) => { const n = document.createElement("div"); id && (n.id = id), n.setAttribute("aria-hidden", "true"), n.append(...kids); return n; };
  const lights = [document.createElement("i"), document.createElement("i")], bloom = make("bloom", make("", make("", lights[0]))), rim = make("rim", lights[1]);
  bar.prepend(bloom, rim);
  const turns = lights.map((one) => one.animate([{ transform: "rotate(0turn)" }, { transform: "rotate(1turn)" }], { duration: 1000, iterations: Infinity }));
  const small = () => page.dataset.shape === "small";

  let now = "", loud = 0, frame = 0;
  function tell() {
    if (!small()) return turns.forEach((t) => t.pause());
    const rings = Boolean(bar.querySelector("#ringing")), state = window.jinn.scene?.asks ? "ask" : rings ? "success" : page.dataset.orb || "idle", [a, b, c, strong, long] = EDGE[state] || EDGE.idle;
    turns.forEach((t) => (calm || page.classList.contains("faint") ? t.pause() : (t.play(), t.updatePlaybackRate(1 / long))));
    if (now !== state) (now = state), Object.entries({ "--c1": a, "--c2": b, "--c3": c, "--strong": strong }).forEach(([k, v]) => bar.style.setProperty(k, v));
    if (!frame && (state === "listen" || state === "speak" || loud > 0.01)) frame = requestAnimationFrame(swell);
  }
  /** With the voice: his while he speaks, Jinn's own while it answers. */
  function swell() {
    frame = 0;
    const levels = window.jinn.scene?.levels, to = small() && /listen|speak/.test(now) ? Math.min(1, Math.max(levels?.voice || 0, levels?.mic || 0) * 1.5) : 0;
    loud += (to - loud) * (to > loud ? 0.34 : 0.09);
    if (loud < 0.004 && !to) loud = 0;
    bar.style.setProperty("--loud", loud.toFixed(3));
    if (loud || /listen|speak/.test(now)) frame = requestAnimationFrame(swell);
  }
  new MutationObserver(tell).observe(page, { attributes: true, attributeFilter: ["data-orb", "data-shape", "class"] });
  setInterval(tell, 500); // a question for his yes is not written on the page

  // ── The pill becomes a card, and the card a pill ────────────────────────
  let was = 0;
  new ResizeObserver(() => {
    const { left, top, width, height } = bar.getBoundingClientRect(), before = was, grown = height - before, low = page.dataset.edge === "bottom";
    was = height;
    if (!small() || calm || !before || Math.abs(grown) < 16 || !height) return;
    const cut = (px) => `inset(${low ? px : 0}px 0 ${low ? 0 : px}px 0 round 24px)`;
    if (grown > 0) return void bar.animate([{ clipPath: cut(grown) }, { clipPath: cut(0) }], { duration: Math.min(560, 300 + grown * 0.6), easing: "cubic-bezier(0.22, 0.92, 0.32, 1)" });
    const rest = make("rest"); // what is left of the card for a moment; the window keeps its size until it is over (app.js: tellRegion)
    Object.assign(rest.style, { left: `${left}px`, width: `${width}px`, height: `${before}px`, [low ? "bottom" : "top"]: `${low ? innerHeight - top - height : top}px` });
    page.append(rest);
    rest.animate([{ clipPath: cut(0), opacity: 1 }, { clipPath: cut(-grown), opacity: 0.55 }], { duration: 300, easing: "cubic-bezier(0.4, 0, 0.2, 1)" }).onfinish = () => rest.remove();
  }).observe(bar);
  tell();
})();
