/* The room of the coding agent. At the left what it plans and does, step by step as it happens; at the right every change,
   file by file and piece by piece, each with a tick: what he does not want is left out. Nothing is in his project before he
   presses “Put it in”, and “Take it back” brings the old files back. */
(() => {
  "use strict";
  const { scene, stage, rooms } = window.jinn, calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let kit = null, box = null, title, about, plan, steps, changes, foot, line, now = null, timer = 0, off = new Map(), folded = new Set(), drawn = "";

  const lay = () => { const { left, right, bottom } = scene.home(); Object.assign(box.style, { left: `${left + 24}px`, top: "20px", width: `${right - left - 48}px`, height: `${bottom - 34}px` }); };
  function make() {
    const { h, round } = kit;
    title = h("b", { dir: "auto" }), about = h("small", { "aria-live": "polite" }), plan = h("ol.plan"), steps = h(".steps", { role: "log" }), changes = h(".changes"), foot = h(".foot");
    line = h("input", { type: "text", dir: "auto", placeholder: "Tell the agent something…", "aria-label": "Tell the agent something", maxlength: "1500" });
    line.addEventListener("keydown", (event) => { event.stopPropagation(); if (event.key === "Enter" && line.value.trim()) act("say", { words: line.value.trim() }), (line.value = ""); else if (event.key === "Escape") line.blur(); });
    box = h("section.glass.room", { id: "coder", "aria-label": "Edith, the coding agent", tabindex: "-1", hidden: "" },
      h("header", null, h(".who", null, title, about), h(".tools", null, foot, kit.minus("coder", "large"), round("close", "Close", close, "large"))),
      h(".both", null, h(".left", null, plan, steps, line), changes));
    document.body.insertBefore(box, document.getElementById("corner"));
    addEventListener("resize", () => box.hidden || lay());
    addEventListener("keydown", (event) => { if (!box.hidden && event.key === "Escape" && !/INPUT|TEXTAREA/.test(event.target.tagName)) event.preventDefault(), event.stopPropagation(), close(); }, { capture: true });
  }
  const STATES = { working: "Working", asks: "It has a question", done: "Finished. Have a look", failed: "It did not get there", stopped: "Stopped", in: "In your project" };
  const time = (s) => (s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${s % 60} s`);

  async function act(what, more = {}) {
    const reply = await kit.post("/api/coder", { do: what, ...more }).catch(() => null), told = await reply?.json?.().catch(() => null);
    if (told?.error) kit.note?.(told.error);
    look();
  }
  /** What he unticked: whole files, and pieces of files. */
  const choice = () => ({ leave: [...off].filter(([, x]) => x === "all").map(([p]) => p), without: Object.fromEntries([...off].filter(([, x]) => x !== "all" && x.size).map(([p, x]) => [p, [...x]])) });

  function card(c) {
    const { h } = kit, gone = off.get(c.path), whole = gone === "all", shut = folded.has(c.path);
    const tick = (on, say, press) => { const b = h("button.tick", { role: "checkbox", "aria-checked": String(on), "aria-label": say, onclick: (event) => (event.stopPropagation(), press()) }); b.classList.toggle("on", on); return b; };
    const head = h("button.file", { "aria-expanded": String(!shut), onclick: () => (shut ? folded.delete(c.path) : folded.add(c.path), draw(true)) },
      h("span", null, c.path), h("em", null, c.conflict ? "you changed it meanwhile" : c.kind === "new" ? "new" : c.kind === "removed" ? "is removed" : ""), h("i.plus", null, `+${c.plus}`), h("i.minus", null, `−${c.minus}`));
    const parts = shut || c.conflict ? [] : c.pieces.map((p, n) => {
      const on = !whole && !(gone instanceof Set && gone.has(n));
      const table = h("pre", null, ...p.lines.map((l) => h(`span${l[0] === "+" ? ".in" : l[0] === "-" ? ".out" : ""}`, null, l || " ")));
      const row = h(".piece", null, h(".mark", null, tick(on, `Take this piece of ${c.path}`, () => { const set = gone instanceof Set ? gone : new Set(whole ? c.pieces.map((_, i) => i) : []); set.has(n) ? set.delete(n) : set.add(n); set.size ? off.set(c.path, set.size === c.pieces.length ? "all" : set) : off.delete(c.path); draw(true); }), h("small", null, `line ${p.at}`)), table);
      row.classList.toggle("off", !on);
      return row;
    });
    const all = h("article", null, h(".top", null, c.conflict ? "" : tick(!whole, `Take ${c.path}`, () => (whole ? off.delete(c.path) : off.set(c.path, "all"), draw(true))), head), ...parts);
    all.classList.toggle("off", whole);
    return all;
  }
  function draw(force) {
    if (!box || box.hidden) return;
    const { h, pill } = kit, w = now?.work;
    title.textContent = w ? `Edith · ${w.project}` : "Edith";
    about.textContent = w ? `${STATES[w.state] || w.state} · ${time(w.seconds)}${w.after ? ` · Tests: ${w.after}` : ""}` : "Say “add … to my project …” or “find the mistake in my project …”";
    const key = JSON.stringify([w?.id, w?.state, w?.plan, w?.log?.length, w?.log?.at(-1), w?.changes?.length, now?.undo]);
    if (key === drawn && !force) return;
    const end = steps.scrollHeight - steps.scrollTop - steps.clientHeight < 60;
    drawn = key;
    plan.replaceChildren(...(w?.plan || []).map((p) => { const li = h("li", { dir: "auto" }, p.step); li.classList.toggle("done", p.done); return li; }));
    steps.replaceChildren(...(w ? [h("p.task", { dir: "auto" }, w.task)] : []), ...(w?.log || []).map((s) => { const first = s.detail.split("\n")[0], more = s.detail.slice(first.length + 1), row = more ? h("details", null, h("summary", null, h("b", null, s.what), " ", h("code", { dir: "auto" }, first)), h("pre", null, more)) : h("p", null, h("b", null, s.what), " ", h("code", { dir: "auto" }, first)); row.classList.toggle("bad", s.ok === false), row.classList.toggle("good", s.ok === true); return row; }),
      ...(w?.state === "asks" ? [h("p.ask", { dir: "auto" }, w.question)] : []), ...(w && w.said && w.state !== "working" ? [h("p.said", { dir: "auto" }, w.said), ...(w.paper ? [h("p.paper", null, "Saved as ", h("code", null, w.paper))] : [])] : []));
    line.hidden = !w || w.state === "in", (line.placeholder = w?.state === "asks" ? "Your answer…" : w?.state === "working" ? "Tell the agent something while it works…" : "Not right yet? Say what should be different…");
    const list = w?.mode === "do" ? w.changes : [];
    changes.replaceChildren(...(list.length ? list.map(card) : [h("p.none", null, !w ? "Here the changes will lie, piece by piece, before anything is in your project." : w.state === "working" ? "The changes come here when it is finished. Your project is untouched." : w.mode === "do" ? "No file is changed." : "Nothing was changed; it only read.")]));
    if (end || force === "end") steps.scrollTop = steps.scrollHeight;
    foot.replaceChildren(...(w?.state === "working" ? [pill("sec.sm", "Stop", () => act("stop"))] : []),
      ...(w && !["working", "in"].includes(w.state) && list.length ? [pill("sec.sm", "Throw away", () => act("discard")), pill("pri.sm", off.size ? "Put in what is ticked" : "Put it in", () => act("apply", choice()))] : []),
      ...(w && w.mode === "plan" && w.state === "done" ? [pill("pri.sm", "Do this plan", () => act("apply"))] : []), ...(now?.undo && (!w || w.state === "in") ? [pill("sec.sm", "Take it back", () => act("undo"))] : []));
  }
  async function look() {
    clearTimeout(timer);
    if (!box || box.hidden) return;
    const was = now?.work;
    now = await fetch("/api/coder").then((r) => r.json()).catch(() => now);
    if (was?.id !== now?.work?.id || (was?.state !== now?.work?.state && now?.work?.state !== "in")) off = new Map(), (folded = new Set((now?.work?.changes || []).filter((c) => c.plus + c.minus > 160).map((c) => c.path)));
    draw(was?.id !== now?.work?.id && "end");
    timer = setTimeout(look, now?.work?.state === "working" ? 900 : 4000);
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
  const give = rooms.give;
  rooms.give = (tools) => { (kit = tools), give(tools); };
  rooms.coder = { open, close, get on() { return Boolean(box && !box.hidden); }, keep: () => open };
})();
