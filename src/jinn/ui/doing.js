/* What Jinn does just now, in one line over the writing bar: the step, what it is about, how far it is and for how long. Nothing here is
   made up: every word comes from a step that really began on this computer, and a step that ended says how. Press the line and all the
   steps stand there, each with its time. When the work is over the line says so once and goes. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const h = (tag, cls, ...kids) => { const n = document.createElement(tag); cls && (n.className = cls); n.append(...kids.filter((k) => k !== null && k !== undefined)); return n; };
  const T = () => window.jinn.tongue, line = h("section", "surface"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  line.id = "doing", line.hidden = true, line.setAttribute("aria-label", "What Jinn does now");
  const dots = h("i", "dots", h("i"), h("i"), h("i")), verb = h("b"), about = h("span", "about"), part = h("span", "part"), time = h("time"), turn = h("i", "turn"), head = h("button", "head", dots, verb, about, part, time, turn), list = h("ol", "steps"), fill = h("i", "fill");
  head.type = "button", head.setAttribute("aria-expanded", "false"), about.dataset.his = "", list.hidden = true, line.append(list, head, fill);
  let steps = [], began = 0, over = 0, tick = 0, wide = false, gone = 0, asks = false;
  const secs = (ms) => { const s = Math.max(0, Math.floor(ms / 1000)); return s < 60 ? `${s} s` : `${Math.floor(s / 60)} m ${s % 60} s`; };
  const spoken = (ms) => T()?.now === "bn" ? T().num(secs(ms)).replace("m", "মি").replace("s", "সে") : secs(ms);
  const put = (node, text) => { if (node.dataset.said === text) return; (node.dataset.said = text), (node.textContent = T()?.tr(text) ?? text); };
  const kept = (text, most = 64) => { text = String(text || "").replace(/\s+/g, " ").trim(); return text.length > most ? `${text.slice(0, most - 1)}…` : text; };
  const last = () => steps[steps.length - 1];
  function draw() {
    const one = last();
    if (!one) return;
    put(verb, over ? (one.ok === false ? "That did not work" : "Done") : asks ? "Waiting for your yes" : one.label);
    const what = over ? "" : one.about; if (about.textContent !== what) about.textContent = what;
    const more = over ? "" : one.part >= 0 ? `${Math.round(one.part * 100)}%` : one.count || ""; if (part.textContent !== more) part.textContent = T()?.num(more) ?? more;
    time.textContent = spoken((over || performance.now()) - began);
    line.style.setProperty("--part", over ? 1 : one.part >= 0 ? one.part : 0), line.toggleAttribute("data-done", Boolean(over)), line.toggleAttribute("data-asks", asks), line.toggleAttribute("data-bad", Boolean(over && one.ok === false));
    if (!wide) return;
    steps.forEach((s, i) => {
      const row = list.children[i] || list.appendChild(h("li", "", h("i", "st"), h("span", "what"), h("span", "about"), h("time")));
      const state = s.ends ? (s.ok === false ? "no" : "ok") : asks && s === one ? "ask" : "go";
      if (row.dataset.state !== state) row.dataset.state = state;
      row.children[2].dataset.his = "", put(row.children[1], s.label), row.children[2].textContent = s.ends && s.came ? s.came : s.about, (row.children[3].textContent = spoken((s.ends || performance.now()) - s.at));
    });
    while (list.children.length > steps.length) list.lastChild.remove();
  }
  const close = (at = performance.now(), ok = true) => { const one = last(); if (one && !one.ends) (one.ends = at), (one.ok = ok); };
  function step(label, given = {}) {
    const one = last(), what = kept(given.about);
    if (one && !one.ends && one.label === label && one.about === what) return;
    if (one && !one.ends && one.soft && performance.now() - one.at < 250) steps.pop(); // it was only the beginning of this one
    close(), steps.push({ label, about: what, at: performance.now(), part: -1, soft: !given.id, id: given.id || "" });
    if (steps.length > 40) steps.splice(1, 1);
    draw();
  }
  function show() {
    clearTimeout(gone), (line.hidden = document.body.dataset.shape === "small"), line.classList.remove("goes");
    clearInterval(tick), (tick = setInterval(draw, 500));
  }
  head.addEventListener("click", () => { (wide = !wide), (list.hidden = !wide), head.setAttribute("aria-expanded", String(wide)), draw(); if (!wide && over) finish(1200); });
  function finish(ms) { clearTimeout(gone), (gone = setTimeout(() => { if (wide || line.matches(":hover")) return finish(1500); line.classList.add("goes"), setTimeout(() => { if (line.classList.contains("goes")) (line.hidden = true), clearInterval(tick); }, calm ? 0 : 320); }, ms)); }
  document.body.append(line);
  window.jinn.doing = {
    begin(text) { (steps = []), list.replaceChildren(), (began = performance.now()), (over = 0), (asks = false), (wide = false), (list.hidden = true), head.setAttribute("aria-expanded", "false"), step("Understanding what you said", { about: kept(text, 46) }), setTimeout(() => { if (steps.length && !over) show(), draw(); }, 380); }, // what is done at once needs no line
    /** A step of the work really began. */
    tool(event) { step(event.label, { id: event.id, about: event.about || event.file || event.words || event.at || "" }); },
    think(label, what) { step(label, { about: what }); },
    /** How far it is: as a share, or in its own words. */
    progress(event) {
      const one = steps.find((s) => s.id === event.id) || last();
      if (!one || one.ends) return;
      if (event.part !== undefined) one.part = Math.min(1, Math.max(0, event.part));
      if (event.title && event.title !== one.label) one.about = kept([event.file, event.left].filter(Boolean).join(", ") || event.title);
      draw();
    },
    scan(event) { const one = steps.find((s) => s.id === event.id); if (one && !one.ends) { const n = event.folders?.length || 0, seen = event.folders?.reduce((a, f) => a + (f[1] || 0), 0) || 0; (one.count = seen ? `${seen.toLocaleString("en")} files, ${n} folders` : ""), draw(); } },
    result(event) {
      const one = steps.find((s) => s.id === event.id);
      if (one && !one.ends) (one.ends = performance.now()), (one.ok = event.ok !== false), (one.came = kept([event.title !== one.label ? event.title : "", event.items?.length === 1 && !String(event.items[0]).includes("|") ? event.items[0] : ""].filter(Boolean).join(": "), 80));
      step("Reading what came back", {});
    },
    asks(on) { (asks = on), draw(); },
    end(ok = true) {
      if (!steps.length || over) return;
      close(performance.now(), ok), (last().ok = ok), (over = performance.now()), (asks = false);
      if (line.hidden) return clearInterval(tick);
      draw(), finish(ok ? 1600 : 4200);
    },
    /** The same line for the Small mode and for who listens to the page. */
    get words() { const one = last(); if (!one || over) return ""; const tr = (s) => T()?.tr(s) ?? s; return [tr(one.label), one.about].filter(Boolean).join(": ") + (one.part >= 0 ? ` ${T()?.num(`${Math.round(one.part * 100)}%`) ?? `${Math.round(one.part * 100)}%`}` : ""); },
    get time() { return began && !over ? spoken(performance.now() - began) : ""; },
    get steps() { return steps; },
  };
})();
