/* The room of LU, who works alone in the background: at the left what he gave it, in the middle the task that lies open with
   its plan, its steps and its answer, and what it learned out of its own work. Below, one line to give it something new. */
(() => {
  "use strict";
  const { scene, stage, rooms } = window.jinn, calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let kit = null, box = null, about, foot, list, one, learned, line, hour, now = null, timer = 0, pick = "", drawn = "";
  const lay = () => { const { left, right, bottom } = scene.home(); Object.assign(box.style, { left: `${left + 24}px`, top: "20px", width: `${right - left - 48}px`, height: `${bottom - 34}px` }); };
  const STATES = { waiting: "Waits", working: "Works on it", done: "Done", partly: "Partly done", failed: "Did not work out", asks: "Has a question", stopped: "Stopped", paused: "Paused" };
  const at = (s) => new Date(s * 1000).toLocaleString([], { weekday: "short", hour: "numeric", minute: "2-digit" });

  function make() {
    const { h, round, pill } = kit;
    about = h("small", { "aria-live": "polite" }), foot = h(".foot"), list = h(".tasks", { role: "list" }), one = h(".one"), learned = h(".rules");
    const field = (more) => { const e = h("input", { type: "text", dir: "auto", ...more }); e.addEventListener("keydown", (event) => { event.stopPropagation(); if (event.key === "Enter") give(); else if (event.key === "Escape") e.blur(); }); return e; };
    line = field({ placeholder: "What shall LU do?", "aria-label": "What shall LU do?", maxlength: "2500" }), hour = field({ placeholder: "Now, or: every day at 9 pm", "aria-label": "When", maxlength: "80" });
    box = h("section.glass.room", { id: "lu", "aria-label": "LU, the agent in the background", tabindex: "-1", hidden: "" },
      h("header", null, h(".who", null, h("b", null, "LU"), about), h(".tools", null, foot, kit.minus("lu", "large"), round("close", "Close", close, "large"))),
      h(".three", null, h(".left", null, list), one, learned), h(".give", null, line, hour, pill("pri.sm", "Give it to LU", give)));
    document.body.insertBefore(box, document.getElementById("corner"));
    addEventListener("resize", () => box.hidden || lay());
    addEventListener("keydown", (event) => { if (!box.hidden && event.key === "Escape" && !/INPUT|TEXTAREA/.test(event.target.tagName)) event.preventDefault(), event.stopPropagation(), close(); }, { capture: true });
  }
  async function act(body) {
    const reply = await kit.post("/api/lu", body).catch(() => null), told = await reply?.json?.().catch(() => null);
    if (told?.error) kit.note?.(told.error);
    else if (told) now = told;
    draw(true), look();
  }
  function give() { const what = line.value.trim(); what && (act({ do: "task", what, when: hour.value.trim() }), (line.value = hour.value = ""), (pick = "")); }

  function draw(force) {
    if (!box || box.hidden || !now) return;
    const key = JSON.stringify([now, pick]);
    if (key === drawn && !force) return;
    drawn = key;
    const { h, pill } = kit, t = now.tasks.find((x) => x.id === pick) || now.tasks.find((x) => x.id === now.now) || now.tasks[0], live = t && now.now === t.id && now.goal;
    about.textContent = `${now.now ? "Works in the background" : "Rests"} · thinks with ${now.brain === "here" ? `${now.model}, on this computer` : "the online brain"}`;
    foot.replaceChildren(...(now.now ? [pill("sec.sm", "Stop", () => act({ do: "stop" }))] : []), pill("sec.sm", now.brain === "here" ? "Use the online brain" : "Think on this computer", () => kit.post("/api/settings", { lu_brain: now.brain === "here" ? "online" : "here" }).then(look)), pill("sec.sm", now.program ? "Open the program" : "Get the program", () => (now.program ? act({ do: "open program" }) : (close(), kit.ask("install Locally Uncensored")))));
    list.replaceChildren(...(now.tasks.length ? now.tasks.map((x) => {
      const b = h("button", { role: "listitem", dir: "auto", onclick: () => ((pick = x.id), draw(true)) }, h("span", null, x.wish), h("small", null, x.state === "waiting" ? (x.at * 1000 > Date.now() ? at(x.at) : "Next") + (x.repeat ? ", again and again" : "") : x.wants?.length ? "Needs your yes" : STATES[x.state] || x.state));
      return b.classList.toggle("on", x.id === t?.id), (b.dataset.state = x.wants?.length ? "working" : x.last && x.state === "waiting" ? x.last : x.state), b;
    }) : [h("p.none", null, "Nothing yet. Give it something below, or say “LU, …”.")]));
    now.tasks.length ? list.setAttribute("role", "list") : list.removeAttribute("role"); // an empty list is no list for a screen reader
    one.replaceChildren(...(t ? [h("p.task", { dir: "auto" }, t.wish),
      ...(live ? [h("ol.plan", null, ...now.goal.plan.map((p) => { const li = h("li", { dir: "auto" }, p.step); return li.classList.toggle("done", p.state === "done"), li.classList.toggle("now", p.state === "now"), li; })), h(".steps", null, ...now.goal.log.map((s) => { const p = h("p", null, h("b", null, s.title || s.tool), " ", h("code", { dir: "auto" }, Object.values(s.with).join(", ").slice(0, 160))); return p.classList.add(s.ok ? "good" : "bad"), p; }))] : []),
      ...(t.said && !live ? [h("p.said", { dir: "auto" }, t.said)] : []),
      ...(t.wants?.length ? [h("p.ask", null, `For this it needs your yes: ${t.wants.map((w) => w.tool.replaceAll("_", " ")).join(", ")}.`), pill("pri.sm", "Do it", () => act({ do: "yes" }))] : []),
      ...(t.learned ? [h("p.new", { dir: "auto" }, h("b", null, "Learned from it "), t.learned)] : [])] : [h("p.none", null, "LU works alone and in the background, also at night or at a set hour. It writes only into Documents/Jinn/LU. For everything else it needs your yes.")]));
    learned.replaceChildren(h("b", null, now.rules.length ? "Its own rules" : "Its own rules come here"), ...(now.rules.length ? [...now.rules].reverse().map((r) => h(".rule", { dir: "auto" }, h("span", null, r.rule), h("small", null, `${r.because ? `${r.because}. ` : ""}Helped ${r.good}, did not ${r.bad} `, h("button", { onclick: () => act({ forget: r.id }) }, "Forget")))) : [h("p.none", null, "After a task that went wrong on the way it writes down what it will do better. A rule that does not help is thrown out.")]));
  }
  async function look() {
    clearTimeout(timer);
    if (!box || box.hidden) return;
    now = await fetch("/api/lu").then((r) => r.json()).catch(() => now);
    draw(), (timer = setTimeout(look, now?.now ? 1500 : 5000));
  }
  function open() {
    if (kit.small()) kit.setShape("full");
    kit.closeSheet();
    if (!box) make();
    const new_ = box.hidden;
    (box.hidden = false), lay(), stage.cards(true), (drawn = ""), draw(), look();
    if (new_ && !calm) box.animate([{ opacity: 0, transform: "translateY(26px) scale(0.97)" }, { opacity: 1, transform: "none" }], { duration: 400, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" });
    box.focus({ preventScroll: true });
  }
  function close() {
    if (!box || box.hidden) return;
    clearTimeout(timer);
    const end = () => { (box.hidden = true), stage.cards(false); };
    calm ? end() : (box.animate([{ opacity: 1 }, { opacity: 0, transform: "translateY(18px) scale(0.97)" }], { duration: 220, easing: "ease-in" }).onfinish = end);
  }
  const before = rooms.give;
  rooms.give = (tools) => { (kit = tools), before(tools); };
  rooms.lu = { open, close, get on() { return Boolean(box && !box.hidden); }, keep: () => open };
})();
