/* The voice, felt where he writes: the bar glows a little with it, warm when it is Saif, light when it is Jinn.
   The three bands that lay over the bar until 28 Dec 2026 looked like a stray line, and he had them taken away. */
(() => {
  "use strict";
  const { scene } = window.jinn, bar = document.getElementById("bar");
  let frame = 0, last = 0, loud = 0, seen = 0, who = 0, told = -1;
  const state = () => document.body.dataset.orb || "idle";
  function draw(now) {
    frame = 0;
    if (document.body.dataset.shape === "small") return;
    const dt = Math.min(0.05, (now - last) / 1000 || 0.016), is = state(), { mic, voice } = scene.levels, on = is === "listen" || is === "speak" || voice > 0.02;
    last = now;
    const to = Math.max(mic, voice);
    loud += (to - loud) * Math.min(1, dt * (to > loud ? 16 : 5));
    seen += ((on ? 0.35 + Math.min(1, loud * 1.8) * 0.65 : 0) - seen) * Math.min(1, dt * 5);
    who += ((voice > 0.02 || is === "speak" ? 1 : 0) - who) * Math.min(1, dt * 7);
    const glow = Math.round(seen * loud * 40) / 40;
    if (glow !== told) bar.style.setProperty("--voice", (told = glow)), bar.style.setProperty("--hue", who > 0.5 ? "124 216 255" : "255 214 150");
    if (on || seen > 0.01) wake();
  }
  const wake = () => (frame ||= requestAnimationFrame(draw));
  new MutationObserver(wake).observe(document.body, { attributes: true, attributeFilter: ["data-orb", "data-shape"] });
  addEventListener("resize", wake);
  window.jinn.thread = { wake };
})();
