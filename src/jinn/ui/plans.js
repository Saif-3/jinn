/* What he has to do, as a place of its own on the water. Every kind of thing has its own raft: time, work, study, home, people, health,
   money, and those that he makes himself; on it stand its lanterns (city.js draws them, groups.py sorts them). One press on a raft and it
   comes near, with a list beside it in which everything can be changed: the name, the time in his own words, the kind, how far it is done.
   A lantern can be taken with the mouse and put on another raft; Jinn keeps that in mind for the next one like it. */
(() => {
  "use strict";
  const HUE = { alarm: "#ffcf7a", reminder: "#7cd8ff", timer: "#8fe6b4", task: "#c6a8ff" };
  const RAFT = { time: "#ffcf7a", work: "#7cd8ff", study: "#a9b6ff", home: "#8fe6b4", people: "#ff9fc4", health: "#7df0d4", money: "#ffd27a", other: "#9db4d0" }, MORE = ["#c6a8ff", "#8fd8ff", "#ffb38a", "#b8f08a"];
  let kit = null, rows = [], groups = [], on = false, at = "", one = "", panel = null, bar = null, names = null, frame = 0, hold = null, drawn = "";
  const bn = () => window.jinn.tongue?.now === "bn", say = (b, e) => (bn() ? b : e), city = () => window.jinn.city, many = (n) => n.toLocaleString(bn() ? "bn-BD" : "en");
  const hue = (id) => RAFT[id] || MORE[Math.max(0, groups.filter((g) => g.mine).findIndex((g) => g.id === id)) % MORE.length];
  const called = (id) => { const g = groups.find((x) => x.id === id); return g ? (bn() ? g.bn : g.en) : id; };
  const mine = (id) => rows.filter((r) => r.group === id);
  /** The rafts that are there: every kind that has something, in their fixed order, and his own ones even when they are empty. */
  const there = () => groups.filter((g) => mine(g.id).length || g.mine);
  const post = (body) => kit.post("/api/agenda", body).then(async (r) => { const told = await r.json(); if (!r.ok) throw new Error(told.message || told.error?.message || told.error || ""); window.jinn.agenda.take(told); return told; });
  const trouble = (error) => kit.note?.(error.message || say("হলো না", "That did not work"), true);

  function rafts() { city()?.rafts(there().map((g) => ({ id: g.id, color: hue(g.id) })), at); }

  function drawNames() {
    const { h } = kit;
    if (!names) (names = h("div", { id: "raftnames" })), document.body.append(names);
    names.hidden = !on;
    if (!on) return;
    names.replaceChildren(...there().map((g) => {
      const list = mine(g.id), next = list.find((r) => r.at) || list[0];
      const node = h("button", { "data-id": g.id, "aria-pressed": String(g.id === at), onclick: () => open(g.id === at ? "" : g.id) }, h("span", null, h("b", { "data-his": "" }, called(g.id)), h("i", null, many(list.length))), next && !at ? h("small", { dir: "auto", "data-his": "" }, window.jinn.agenda.short(next)) : "");
      node.style.setProperty("--hue", hue(g.id));
      return node;
    }));
  }
  function follow() { // the names stand under their rafts
    frame = on ? requestAnimationFrame(follow) : 0;
    if (!on) return;
    for (const r of city()?.raftSpots?.() || []) { const node = names?.querySelector(`[data-id="${CSS.escape(r.id)}"]`); if (node) node.style.transform = `translate(${r.x.toFixed(1)}px, ${(r.y + r.high * 0.78 + 10).toFixed(1)}px) translate(-50%, 0)`, node.style.opacity = r.show.toFixed(2); }
  }

  function add(group) {
    const { h } = kit, field = h("input", { id: group ? "plan-add" : "plans-add", dir: "auto", autocomplete: "off", placeholder: group ? say("এখানে নতুন কিছু যোগ করো…", "Add something here…") : say("কী করতে হবে? যেমন: কাল বিকেল ৫টায় রাফিকে কল", "What is to be done? For example: call Rafi tomorrow at 5 pm"), "aria-label": say("নতুন কাজ", "Something new") });
    return h("form.new", { onsubmit: (event) => { event.preventDefault(); const text = field.value.trim(); if (!text) return; field.value = ""; post({ do: "add", text, ...(group ? { group } : {}) }).then((told) => { const r = told.rows.find((x) => x.id === told.id); if (r && !group) window.jinn.agenda.note?.(r, called(r.group)); }).catch(trouble); } }, field, h("button.btn.pri.sm", { type: "submit" }, say("যোগ করো", "Add")));
  }

  function line(r) {
    const { h, round, pill } = kit, A = window.jinn.agenda, opened = one === r.id;
    const li = h("li", { "data-id": r.id, class: opened ? "open" : "" },
      h("button.tick", { "aria-label": say("হয়ে গেছে", "Done"), onclick: () => (li.classList.add("done"), setTimeout(() => post({ do: "done", id: r.id }).catch(trouble), 420)) }),
      h("button.what_", { "aria-expanded": String(opened), onclick: () => ((one = opened ? "" : r.id), draw()) }, A.jar(r, 38), h("span.words", null, h("b", { dir: "auto", "data-his": "" }, A.name(r)), h("small", null, A.under(r)))));
    li.style.setProperty("--hue", HUE[r.kind]);
    if (!opened) return li;
    const name = h("input", { id: "plan-name", dir: "auto", value: r.text, "aria-label": say("নাম", "Name") }), when = h("input", { id: "plan-when", dir: "auto", placeholder: r.at ? A.hour(r) : say("যেমন: কাল সকাল ৯টা", "for example: tomorrow 9 am"), "aria-label": say("সময়", "Time") });
    const save = () => post({ do: "edit", id: r.id, ...(name.value.trim() && name.value.trim() !== r.text ? { text: name.value.trim() } : {}), ...(when.value.trim() ? { when: when.value.trim() } : {}) }).then(() => ((one = ""), draw())).catch(trouble);
    const enter = (event) => { if (event.key === "Enter") event.preventDefault(), save(); }, fresh = h("input", { id: "plan-group", dir: "auto", placeholder: say("নতুন ভাগ", "New kind"), "aria-label": say("নতুন ভাগ", "New kind"), onkeydown: (event) => { if (event.key === "Enter" && fresh.value.trim()) event.preventDefault(), sort(r, fresh.value.trim()); } });
    name.onkeydown = when.onkeydown = enter;
    li.append(h(".edit", null,
      r.kind === "timer" ? "" : h("label", null, h("span", null, say("নাম", "Name")), name),
      h("label", null, h("span", null, say("সময়", "Time")), when, r.at && r.kind !== "timer" && r.kind !== "alarm" ? h("button.link_", { type: "button", onclick: () => post({ do: "edit", id: r.id, when: "none" }).catch(trouble) }, say("সময় ছাড়া", "No time")) : ""),
      r.kind === "task" ? h("label", null, h("span", null, say("কতক্ষণ", "How long")), h("span.far", null, ...[15, 30, 60, 120].map((m) => h("button.link_", { type: "button", onclick: () => post({ do: "begin", id: r.id, minutes: m }).catch(trouble) }, say(`${many(m)} মি.`, `${m} min`))), h("small", null, say("চাপলেই ঘড়ি চলবে", "the clock runs at once")))) : "",
      r.kind === "task" && !r.run ? h("label", null, h("span", null, say("কতটুকু হয়েছে", "How far")), slider(r)) : "",
      h(".kinds", { role: "group", "aria-label": say("কোন ভাগে", "Which kind") }, ...groups.filter((g) => g.id !== "time" || r.group === "time").map((g) => { const b = h("button", { type: "button", "aria-pressed": String(g.id === r.group), "data-his": "", onclick: () => g.id !== r.group && sort(r, g.id) }, called(g.id)); b.style.setProperty("--hue", hue(g.id)); return b; }), fresh),
      h(".ways", null, pill("pri", say("রাখো", "Save"), save), pill("sec", say("মুছে ফেলো", "Delete"), () => post({ do: "removed", id: r.id }).catch(trouble)))));
    return li;
  }
  function slider(r) {
    const { h } = kit, out = h("output", null, `${many(r.part || 0)}%`), node = h("input", { id: "plan-part", type: "range", min: 0, max: 100, step: 5, value: r.part || 0, oninput: () => (out.textContent = `${many(+node.value)}%`), onchange: () => post({ do: "part", id: r.id, part: +node.value }).catch(trouble) });
    return h("span.far", null, node, out);
  }
  const sort = (r, group) => post({ do: "edit", id: r.id, group }).then((told) => { const now = told.rows.find((x) => x.id === r.id); if (now && at) (at = now.group), (one = r.id), draw(true); }).catch(trouble);

  function draw(again = false) {
    if (!kit) return;
    const { h, round } = kit;
    rafts(), drawNames();
    if (!on) return void (panel?.remove(), (panel = null), bar?.remove(), (bar = null));
    if (!at) {
      panel?.remove(), (panel = null);
      if (!bar) (bar = h("section", { id: "planbar", "aria-label": say("পরিকল্পনা", "Plans") }, add(""))), document.body.append(bar);
      return;
    }
    bar?.remove(), (bar = null);
    const list = mine(at), g = groups.find((x) => x.id === at), typing = panel?.contains(document.activeElement) && document.activeElement.matches("input:not([type=range])"), now = JSON.stringify([at, one, list, groups, bn()]);
    if (panel && !again && (typing || now === drawn)) return;
    drawn = now;
    const fresh = !panel, scroll = panel?.querySelector("ul")?.scrollTop || 0;
    if (!panel) (panel = h("section", { id: "plan" })), document.body.append(panel);
    panel.style.setProperty("--hue", hue(at)), panel.setAttribute("aria-label", called(at));
    panel.replaceChildren(h("header", null, h("h3", { "data-his": "" }, called(at)), h("small", null, list.length ? say(`${many(list.length)}টা`, `${list.length} to do`) : ""), h("span", null, g?.mine && !list.length ? h("button.link_", { onclick: () => post({ do: "drop", id: at }).then(() => open("")).catch(trouble) }, say("ভাগটা সরাও", "Remove this kind")) : "", round("close", say("সব ভেলা দেখাও", "All rafts"), () => open("")))),
      at === "time" ? "" : add(at), list.length ? h("ul", null, ...list.map(line)) : h("p", null, say("এখানে এখন কিছু নেই।", "Nothing here now.")));
    const ul = panel.querySelector("ul"); ul && (ul.scrollTop = scroll);
    if (fresh && !matchMedia("(prefers-reduced-motion: reduce)").matches) panel.animate([{ opacity: 0, transform: "translateX(26px)" }, { opacity: 1, transform: "none" }], { duration: 360, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" });
    one && ul?.querySelector("li.open")?.scrollIntoView({ block: "nearest" });
  }
  function open(group = "", id = "") {
    (at = group && groups.some((g) => g.id === group) ? group : ""), (one = id), (drawn = ""), draw(true);
  }

  // ── With the mouse ──────────────────────────────────────────────────────
  const free = (event) => event.target === document.body || event.target === document.documentElement;
  addEventListener("pointerdown", (event) => {
    if (!on || event.button || !free(event)) return;
    const l = city()?.lampAt(event.clientX, event.clientY), raft = !l && city()?.raftAt?.(event.clientX, event.clientY);
    if (l) hold = { id: l.id, x: event.clientX, y: event.clientY, far: 0 };
    else if (raft) open(raft === at ? "" : raft);
    else if (at) open("");
  });
  addEventListener("pointermove", (event) => {
    if (on && !hold && free(event)) document.body.style.cursor = city()?.lampAt(event.clientX, event.clientY) ? "grab" : city()?.raftAt?.(event.clientX, event.clientY) ? "pointer" : "";
    if (!hold) return;
    hold.far = Math.max(hold.far, Math.hypot(event.clientX - hold.x, event.clientY - hold.y));
    if (hold.far > 7) city().lampHold(hold.id, event.clientX, event.clientY), (document.body.style.cursor = "grabbing");
  });
  addEventListener("pointerup", (event) => {
    if (!hold) return;
    const was = hold, r = rows.find((x) => x.id === was.id), to = was.far > 7 && city().raftAt(event.clientX, event.clientY, 1.35);
    (hold = null), city().lampHold(""), (document.body.style.cursor = "");
    if (!r) return;
    if (was.far <= 7) return open(r.group, r.id);
    if (to && to !== r.group) post({ do: "edit", id: r.id, group: to }).catch(trouble);
  });

  window.jinn.plans = {
    give(tools) { kit = tools; },
    get on() { return on; }, get at() { return at; },
    /** The view is opened or left. */
    show(yes, group = "") { if (yes === on) return void (yes && group !== at && open(group)); (on = yes), (at = ""), (one = ""), yes ? (open(group), frame || follow()) : (draw(), (document.body.style.cursor = "")); },
    open,
    fresh(all, kinds) { (rows = all), kinds && (groups = kinds); if (at && !groups.some((g) => g.id === at)) at = ""; draw(); },
    /** One step back: from a raft to all of them. False when there is none. */
    back() { return on && at ? (open(""), true) : false; },
  };
})();
