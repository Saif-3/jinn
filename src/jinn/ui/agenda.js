/* Alarms, reminders, timers and things to do, as one sees them.
   Set: a card rises in front of the Orb, its dial runs from now to the hour that he said, and then the card flies to the clock
   and stays there as a small tag. Due: the tag comes forward out of the corner, grows to the middle of the screen, the bell
   swings, and Jinn says what it is about. Taken away: the tag is struck through and dissolves. */
(() => {
  "use strict";
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, SPRING = "cubic-bezier(0.18, 1.35, 0.36, 1)", OUT = "cubic-bezier(0.2, 0.9, 0.25, 1)", NS = "http://www.w3.org/2000/svg";
  const HUE = { alarm: "#ffcf7a", reminder: "#7cd8ff", timer: "#8fe6b4", task: "#c6a8ff" };
  const SIGN = {
    alarm: "M12 6.500a6.500 6.500 0 1 1 0 13 6.500 6.500 0 0 1 0-13ZM12 9.500v3.700l2.400 1.500M4 7.500 7 5M20 7.500 17 5", reminder: "M12 4.500a5 5 0 0 1 5 5c0 4.500 2 5.500 2 7H5c0-1.500 2-2.500 2-7a5 5 0 0 1 5-5ZM10 19.500a2.200 2.200 0 0 0 4 0",
    timer: "M7 4.500h10M7 19.500h10M8 4.500c0 4 8 5 8 7.500s-8 3.500-8 7.500M16 4.500c0 4-8 5-8 7.500s8 3.500 8 7.500", task: "M5 6.500h14v12H5zM8.500 12.500l2.500 2.500 4.500-5",
  };
  let kit = null, rows = [], rev = -1, tags = null, big = null, panel = null, small_ = false, chime = 0, beat = 0, ear = null;

  let tongue = null, coming = null; // in the language in which he asked for it
  const bengali = () => tongue ?? kit.bn(), say = (bn, en) => (bengali() ? bn : en), speaks = (r) => (tongue = /[\u0980-\u09ff]/.test(`${r.said} ${r.text}`) || (kit.bn() && !r.text));
  const svg = (d, size = 24) => { const s = document.createElementNS(NS, "svg"), p = document.createElementNS(NS, "path"); s.setAttribute("viewBox", "0 0 24 24"), s.setAttribute("width", size), s.setAttribute("height", size), s.setAttribute("aria-hidden", "true"), p.setAttribute("d", d), s.append(p); return s; };
  const name = (r) => r.text || { alarm: say("অ্যালার্ম", "Alarm"), timer: say("টাইমার", "Timer"), reminder: say("রিমাইন্ডার", "Reminder"), task: say("কাজ", "To do") }[r.kind];
  const lang = () => (bengali() ? "bn-BD" : []);
  /** “রাত ১১:৪২” and not “১১:৪২ PM”. */
  function clockOf(d) {
    const words = d.toLocaleTimeString(lang(), { hour: "numeric", minute: "2-digit" }), n = d.getHours();
    if (!bengali()) return words;
    return `${n < 4 ? "রাত" : n < 6 ? "ভোর" : n < 12 ? "সকাল" : n < 15 ? "দুপুর" : n < 18 ? "বিকাল" : n < 20 ? "সন্ধ্যা" : "রাত"} ${words.replace(/\s*(?:AM|PM|এএম|পিএম)/i, "")}`;
  }
  function hour(r) {
    if (!r.at) return "";
    const d = new Date(r.at * 1000), days = Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 864e5), clock = clockOf(d);
    return days === 0 ? clock : days === 1 ? `${say("কাল", "Tomorrow")} ${clock}` : days > 1 && days < 7 ? `${d.toLocaleDateString(lang(), { weekday: "short" })} ${clock}` : `${d.toLocaleDateString(lang(), { day: "numeric", month: "short" })} ${clock}`;
  }
  const left = (r) => { const s = Math.max(0, Math.round(r.at - Date.now() / 1000)), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), n = (x) => x.toLocaleString(lang(), { minimumIntegerDigits: 2 }); return h ? `${n(h)}:${n(m)}:${n(s % 60)}` : `${n(m)}:${n(s % 60)}`; };
  const post = (what, r, more = {}) => kit.post("/api/agenda", { do: what, id: r.id, ...more }).then((x) => x.json()).then(take).catch(() => {});

  /** The dial: a clock whose arc runs from now to the hour that he said. */
  function dial(r, size) {
    const s = document.createElementNS(NS, "svg"), C = 2 * Math.PI * 44;
    s.setAttribute("viewBox", "-60 -60 120 120"), s.setAttribute("width", size), s.setAttribute("height", size), s.setAttribute("aria-hidden", "true"), s.classList.add("dial");
    const put = (tag, at) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(at)) n.setAttribute(k, v); s.append(n); return n; };
    for (let i = 0; i < 12; i++) put("line", { x1: 0, y1: -56, x2: 0, y2: i % 3 ? -53 : -50, transform: `rotate(${i * 30})`, class: "mark" });
    put("circle", { r: 44, class: "way" });
    const turn = (t) => ((t.getHours() % 12) / 12 + t.getMinutes() / 720) * 360, now = turn(new Date());
    const to = r.at ? turn(new Date(r.at * 1000)) : now + 360, part = r.kind === "timer" ? 1 : (((to - now) % 360) + 360) % 360 / 360 || 1;
    const arc = put("circle", { r: 44, class: "arc", "stroke-dasharray": `${C * part} ${C}`, transform: `rotate(${now - 90})` });
    const hand = put("line", { x1: 0, y1: 8, x2: 0, y2: -36, class: "hand" }), sign = svg(SIGN[r.kind], 26);
    sign.setAttribute("x", -13), sign.setAttribute("y", -13), r.at || (hand.remove(), s.append(sign));
    if (!calm) arc.animate([{ strokeDashoffset: C * part }, { strokeDashoffset: 0 }], { duration: 1100, delay: 260, easing: "cubic-bezier(0.5, 0, 0.2, 1)", fill: "backwards" }), hand.animate([{ transform: `rotate(${now}deg)` }, { transform: `rotate(${now + part * 360}deg)` }], { duration: 1100, delay: 260, easing: "cubic-bezier(0.5, 0, 0.2, 1)", fill: "both" });
    else hand.setAttribute("transform", `rotate(${now + part * 360})`);
    return s;
  }

  // ── The tags beside the clock ───────────────────────────────────────────
  function drawTags() {
    const { h } = kit;
    if (!tags) (tags = h("div", { id: "tags", role: "group", "aria-label": "What lies ahead" })), document.body.append(tags);
    const ahead = rows.filter((r) => r.state !== "rings"), near = ahead.slice(0, 3), more = ahead.length - near.length, was = new Map([...tags.querySelectorAll(".tag")].map((n) => [n.dataset.id, n]));
    const list = near.map((r) => {
      const old = was.get(r.id), tag = old || h("button.tag", { "data-id": r.id, onclick: () => toggle() });
      was.delete(r.id), speaks(r), tag.style.setProperty("--hue", HUE[r.kind]), (tag.style.opacity = r.id === coming ? "0" : "");
      tag.replaceChildren(svg(SIGN[r.kind], 17), h("span", { dir: "auto" }, name(r)), h("small", null, r.kind === "timer" ? left(r) : hour(r)));
      return tag;
    });
    for (const gone of was.values()) if (rows.some((r) => r.id === gone.dataset.id)) gone.remove(); // it comes forward, or stands further down
    else if (!gone.classList.contains("going")) vanish(gone);
    (tongue = null), tags.append(...list);
    let rest = tags.querySelector(".more");
    if (more > 0 && near.length) rest || (rest = h("button.more", { onclick: () => toggle() })), (rest.textContent = say(`আরও ${more.toLocaleString("bn-BD")}টা`, `${more} more`)), tags.append(rest);
    else rest?.remove();
    tags.hidden = !tags.children.length;
  }
  /** Struck through, and then it falls into dust. */
  function vanish(node) {
    node.classList.add("going");
    if (calm || !node.offsetWidth) return node.remove(); // nothing to see in the small bar
    const r = node.getBoundingClientRect(), box = document.createElement("div");
    (box.className = "dust"), Object.assign(box.style, { left: `${r.x}px`, top: `${r.y}px`, width: `${r.width}px`, height: `${r.height}px`, color: node.style.getPropertyValue("--hue") || "#fff" });
    for (let i = 0; i < 26; i++) { const p = document.createElement("i"), x = Math.random() * r.width, y = Math.random() * r.height; (p.style.left = `${x}px`), (p.style.top = `${y}px`), box.append(p), p.animate([{ opacity: 0, transform: "none" }, { opacity: 1, offset: 0.2 }, { opacity: 0, transform: `translate(${(Math.random() - 0.3) * 90}px, ${-20 - Math.random() * 60}px) scale(0.3)` }], { duration: 650 + Math.random() * 450, delay: 300 + (x / r.width) * 260, easing: "ease-out", fill: "both" }); }
    document.body.append(box), setTimeout(() => box.remove(), 1700);
    node.animate([{ opacity: 1 }, { opacity: 1, offset: 0.45 }, { opacity: 0 }], { duration: 780, fill: "forwards" }).onfinish = () => (node.remove(), tags && (tags.hidden = !tags.children.length));
  }

  // ── It is set: the card in front, then away to the clock ────────────────
  function rise(r) {
    const { h } = kit;
    document.getElementById("setcard")?.remove();
    if (kit.small()) return (coming = null), drawTags();
    speaks(r);
    const card = h("aside", { id: "setcard", role: "status" }, dial(r, 132), h(".words", null, h("b", { dir: "auto" }, name(r)), h("strong", null, r.at ? (r.kind === "timer" ? left(r) : hour(r)) : say("আপনার তালিকায়", "On your list")), r.repeat ? h("small", null, r.repeat === "daily" ? say("প্রতিদিন", "Every day") : say("প্রতি সপ্তাহে", "Every week")) : "", r.context ? h("small", { dir: "auto" }, r.context.replace(/^you spoke of: /, "").slice(0, 90)) : ""));
    card.style.setProperty("--hue", HUE[r.kind]), document.body.append(card);
    const run = r.kind === "timer" && setInterval(() => (card.querySelector("strong").textContent = left(r)), 500);
    if (!calm) card.animate([{ opacity: 0, transform: "translate(-50%, 46px) scale(0.7)" }, { opacity: 1, transform: "translate(-50%, 0) scale(1)" }], { duration: 560, easing: SPRING });
    setTimeout(() => {
      clearInterval(run), (coming = null), drawTags();
      const tag = tags.querySelector(`[data-id="${r.id}"]`) || document.getElementById("clock"), a = card.getBoundingClientRect(), b = tag?.getBoundingClientRect();
      if (calm || !b?.width || !a.width) return card.remove();
      tag.style.opacity = "0";
      const dx = b.x + b.width / 2 - (a.x + a.width / 2), dy = b.y + b.height / 2 - (a.y + a.height / 2), k = Math.max(0.12, b.width / a.width);
      card.animate([{ transform: "translate(-50%, 0)" }, { transform: `translate(calc(-50% + ${dx * 0.55}px), ${dy * 0.35 - 30}px) scale(${(1 + k) / 2})`, offset: 0.5 }, { transform: `translate(calc(-50% + ${dx}px), ${dy}px) scale(${k})`, opacity: 0.2 }], { duration: 720, easing: "cubic-bezier(0.5, 0, 0.3, 1)", fill: "forwards" }).onfinish = () => { card.remove(), (tag.style.opacity = ""), tag.animate([{ transform: "scale(1.22)" }, { transform: "none" }], { duration: 420, easing: SPRING }); };
    }, 3600);
  }

  // ── It is due: forward to the middle of the screen ──────────────────────
  function bell(on) {
    clearInterval(chime);
    if (!on) return void ear?.suspend();
    let times = 0;
    const strike = () => {
      if (++times > 50) return bell(false); // two minutes, then only the card stays
      ear ??= new AudioContext(), ear.resume().catch(() => {});
      for (const [pitch, at, loud] of [[784, 0, 0.2], [1175, 0.16, 0.16], [1568, 0.34, 0.12]]) {
        const start = ear.currentTime + at + 0.02, g = ear.createGain(), tone = ear.createOscillator();
        (tone.type = "sine"), (tone.frequency.value = pitch), g.gain.setValueAtTime(0, start), g.gain.linearRampToValueAtTime(loud, start + 0.012), g.gain.exponentialRampToValueAtTime(0.0006, start + 1.3), tone.connect(g).connect(ear.destination), tone.start(start), tone.stop(start + 1.4);
      }
    };
    strike(), (chime = setInterval(strike, 2400));
  }
  function ring(r) {
    if (big?.id === r.id) return;
    speaks(r);
    const { h, pill } = kit, from = tags?.querySelector(`[data-id="${r.id}"]`)?.getBoundingClientRect() || document.getElementById("clock")?.getBoundingClientRect();
    big?.node.remove(), panel && toggle(false), document.getElementById("setcard")?.remove();
    if (kit.small()) (small_ = true), kit.setShape("full"); // it comes in front of whatever he does
    kit.tellWindow?.("front");
    const sign = svg(SIGN[r.kind === "task" ? "reminder" : r.kind], 74);
    sign.classList.add("bell");
    const later = (n, words) => pill("sec", words, () => shut(() => post("later", r, { minutes: n })));
    const node = h("div", { id: "ringing", role: "alertdialog", "aria-label": name(r) }, h(".call", null, h(".round", null, h("i"), h("i"), h("i"), sign), h("time", null, clockOf(new Date())), h("b", { dir: "auto" }, name(r)),
      r.late ? h("p.late", null, say(`এটা ছিল ${hour(r)}-এ। তখন জিন চালু ছিল না।`, `This was for ${hour(r)}. Jinn was not running then.`)) : "",
      r.said && r.said !== r.text ? h("p", { dir: "auto" }, say("আপনি বলেছিলেন: ", "You said: "), h("q", null, r.said)) : "", r.context ? h("p", { dir: "auto" }, r.context.replace("you spoke of: ", say("তখন কথা হচ্ছিল: ", "You spoke of: ")).replace("open then: ", say("সামনে খোলা ছিল: ", "Open then: "))) : "",
      h(".ways", null, pill("pri", r.kind === "alarm" ? say("উঠেছি", "I am up") : say("হয়ে গেছে", "Done"), () => shut(() => post("done", r))), later(5, say("৫ মিনিট পরে", "In 5 minutes")), later(60, say("১ ঘণ্টা পরে", "In an hour")))));
    node.style.setProperty("--hue", HUE[r.kind]), document.body.append(node), (big = { id: r.id, node, row: r });
    const card = node.firstElementChild, to = card.getBoundingClientRect();
    if (!calm && from) {
      const dx = from.x + from.width / 2 - (to.x + to.width / 2), dy = from.y + from.height / 2 - (to.y + to.height / 2);
      node.animate([{ backgroundColor: "#01040b00" }, {}], { duration: 700 });
      card.animate([{ opacity: 0.3, transform: `translate(${dx}px, ${dy}px) scale(0.12)` }, { opacity: 1, transform: `translate(${dx * 0.3}px, ${dy * 0.18 - 40}px) scale(0.75)`, offset: 0.55 }, { transform: "translate(0, 0) scale(1.05)", offset: 0.82 }, { transform: "none" }], { duration: 980, easing: OUT });
    }
    (card.tabIndex = -1), card.focus({ preventScroll: true }); // not on “Done”: he may be typing in the moment in which it comes
    bell(true), post("rang", r);
    setTimeout(() => big?.id === r.id && kit.say?.(r.kind === "timer" && !r.text ? say("সময় শেষ।", "The time is up.") : r.kind === "alarm" && !r.text ? say("সাইফ, সময় হয়ে গেছে।", "Saif, it is time.") : say(`সাইফ, মনে করিয়ে দিচ্ছি: ${r.text}।`, `Saif, a reminder: ${r.text}.`)), 1500);
  }
  function shut(then) {
    const was = big;
    bell(false), (big = null), then?.();
    if (!was) return;
    const end = () => { was.node.remove(); if (small_ && !rows.some((r) => r.state === "rings")) (small_ = false), kit.setShape("small"); };
    calm ? end() : (was.node.firstElementChild.animate([{ transform: "none", opacity: 1 }, { transform: "scale(0.86) translateY(24px)", opacity: 0 }], { duration: 260, easing: "ease-in", fill: "forwards" }), (was.node.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, fill: "forwards" }).onfinish = end));
  }

  // ── The whole list ──────────────────────────────────────────────────────
  function toggle(on = !panel) {
    if (!on) return panel?.remove(), void (panel = null);
    const { h, round } = kit;
    panel?.remove(), (panel = h("section", { id: "agenda", "aria-label": "What lies ahead" }));
    const line = (r) => { speaks(r); const li = h("li", { "data-id": r.id }, h("button.tick", { "aria-label": say("হয়ে গেছে", "Done"), onclick: () => (li.classList.add("done"), setTimeout(() => post("done", r), 420)) }), svg(SIGN[r.kind], 20), h(".words", null, h("b", { dir: "auto" }, name(r)), h("small", { dir: "auto" }, [r.at ? hour(r) : say("কোনো সময় নেই", "No time"), r.repeat && (r.repeat === "daily" ? say("প্রতিদিন", "every day") : say("প্রতি সপ্তাহে", "every week")), r.context].filter(Boolean).join(" · ").slice(0, 120))), round("close", say("সরাও", "Take away"), () => post("removed", r))); li.style.setProperty("--hue", HUE[r.kind]); return li; };
    panel.append(h("header", null, h("h3", null, say("সামনে যা আছে", "What lies ahead")), round("close", "Close", () => toggle(false))), rows.length ? h("ul", null, ...rows.map(line), (tongue = null, "")) : h("p", null, say("কিছু নেই। বলুন: “কাল সকাল ৭টায় অ্যালার্ম দাও” বা “১০ মিনিট পরে মনে করিয়ে দিও …”", "Nothing. Say “set an alarm for 7 am” or “remind me in ten minutes to …”")));
    document.body.append(panel);
    calm || panel.animate([{ opacity: 0, transform: "translateY(16px) scale(0.97)" }, { opacity: 1, transform: "none" }], { duration: 300, easing: OUT });
  }
  document.addEventListener("pointerdown", (event) => panel && !panel.contains(event.target) && !tags?.contains(event.target) && toggle(false), { capture: true });
  addEventListener("keydown", (event) => { if (event.key !== "Escape") return; if (big) event.stopPropagation(), event.preventDefault(), shut(() => post("later", big_ || {}, { minutes: 5 })); else if (panel) event.stopPropagation(), toggle(false); }, { capture: true });
  let big_ = null;

  function take(told) {
    if (!told?.rows) return;
    (rows = told.rows), (rev = told.rev), drawTags(), panel && toggle(true);
    const now = rows.find((r) => r.state === "rings");
    (big_ = now || null), now ? ring(now) : big && shut();
  }
  const load = () => fetch("/api/agenda").then((r) => r.json()).then(take).catch(() => {});
  function second() {
    const now = Date.now() / 1000;
    for (const r of rows) if (r.kind === "timer" && r.state !== "rings") { const at = tags?.querySelector(`[data-id="${r.id}"] small`); if (at) at.textContent = left(r); }
    if (rows.some((r) => r.state !== "rings" && r.at && r.at <= now) && now - beat > 1.5) (beat = now), post("rang", rows.find((r) => r.at && r.at <= now)); // due: the program marks it, and take() lets it ring
  }
  window.jinn.agenda = {
    give(tools) { (kit = tools), load(), setInterval(second, 500); },
    /** Jinn has set, finished or taken away something: it is shown as it happens. */
    did(what) { if (what.did === "set" && what.item) (coming = what.item.id), load().then(() => rise(what.item)); else if (what.did === "list") load().then(() => toggle(true)); else load(); },
    changed(now) { if (now !== undefined && now !== rev) load(); },
    timer: (minutes) => kit.post("/api/agenda", { do: "timer", minutes }).then((x) => x.json()).then((told) => { const mine = told.rows.find((r) => r.id === told.id); (coming = told.id), take(told), mine && rise(mine); }).catch(() => {}),
    /** What is set for one day, for the calendar. */
    on_day: (day) => rows.filter((r) => r.at && new Date(r.at * 1000).toDateString() === day.toDateString()).map((r) => (speaks(r), kit.h("p", { dir: "auto" }, `${new Date(r.at * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}  ${name(r)}`))),
    get on() { return Boolean(big || panel); }, close() { toggle(false); },
  };
})();
