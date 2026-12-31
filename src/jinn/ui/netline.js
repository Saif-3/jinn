/* What is wrong with the internet, as long as it is wrong (net.py). One line at the top, in plain words, with how long it lasts. It is said
   aloud once. When the line is back that is said too, and Live takes the talk back by itself. It also tells when the inner part of
   Jinn itself had to start again. (Saif, 31 Dec 2026: “when the network fails, arrange that it is said”) */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const state = { up: navigator.onLine, now: "up", seq: -1 };
  Object.defineProperty(window.jinn, "netUp", { get: () => state.up && navigator.onLine });
  /** h: makes an element. speak(text): aloud. changed(now): for Live. bangla(): which language he spoke last. */
  window.jinn.watchNet = ({ h, speak, changed, bangla }) => {
    let line = null, clock = 0, hide = 0, spoke = -1e9, lost = 0;
    const far = (since) => { const s = Math.max(0, Math.round(Date.now() / 1000 - since)); return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min`; };
    const gone = () => { clearInterval(clock), clearTimeout(hide), line?.remove(), (line = null); };
    function show(kind, words, since, secs) {
      gone();
      const time = h("em", null, since ? far(since) : "");
      line = h("p", { id: "netline", role: "status", "data-now": kind }, h("i"), h("span", { dir: "auto", "data-his": "" }, words), time);
      document.body.append(line);
      if (since) clock = setInterval(() => (time.textContent = far(since)), 1000);
      if (secs) hide = setTimeout(gone, secs * 1000);
    }
    function told(now, first) {
      const bn = bangla(), say = now.say[bn ? 0 : 1], short = now.short[bn ? 0 : 1];
      state.up = !now.down;
      if (first && now.now === "up") return;
      if (now.now === "up") show("up", short, 0, 5); else show(now.now, short, now.since);
      changed(now);
      if (now.now === "up" ? now.lasted > 12 && spoke > 0 : performance.now() - spoke > 90000) (spoke = performance.now()), speak(say); // a line that comes and goes is shown each time, and spoken of now and then
    }
    async function follow() {
      for (;;) {
        try {
          const now = await (await fetch(`/api/net?seen=${state.seq}`, { cache: "no-store" })).json();
          if (lost > 1) show("up", bangla() ? "জিনের ভেতরের অংশ থেমে গিয়েছিল, আবার চালু হয়েছে" : "The inner part of Jinn had stopped. It runs again", 0, 8);
          lost = 0;
          if (now.seq !== state.seq) { const first = state.seq < 0; (state.seq = now.seq), told(now, first); }
        } catch {
          if (++lost === 2) show("self", bangla() ? "জিনের ভেতরের অংশ থেমে গেছে, আবার চালু হচ্ছে" : "The inner part of Jinn has stopped. It starts again", Date.now() / 1000), (state.seq = -1);
          await new Promise((go) => setTimeout(go, 2500));
        }
      }
    }
    follow();
    return { state };
  };
})();
