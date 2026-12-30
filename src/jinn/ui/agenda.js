/* Alarms, reminders, timers and things to do, as one sees them.
   Each is a lantern of glass on the water (city.js), with coloured light in it that runs down as the hour comes, or fills as far as
   a thing is done. Set: it comes up out of the water in front of him, full, and then floats to its place among the others; beside
   the clock stands a small tag. Asked for: it comes to the front with its numbers and its keys. Due: it comes to the middle, shines
   and rocks, and Jinn says what it is about. Taken away: it sinks. Where a window covers the water, the card shows its own lantern. */
(() => {
  "use strict";
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, OUT = "cubic-bezier(0.2, 0.9, 0.25, 1)", NS = "http://www.w3.org/2000/svg";
  const HUE = { alarm: "#ffcf7a", reminder: "#7cd8ff", timer: "#8fe6b4", task: "#c6a8ff" };
  let kit = null, rows = [], rev = -1, tags = null, big = null, panel = null, chime = 0, beat = 0, ear = null;

  let tongue = null, coming = null; // in the language in which he asked for it
  const bengali = () => window.jinn.tongue?.now === "bn", say = (bn, en) => (bengali() ? bn : en), aloud = (bn, en) => (tongue ?? kit.bn() ? bn : en), // what is shown follows the display, what is said follows him
    speaks = (r) => (tongue = /[\u0980-\u09ff]/.test(`${r.said} ${r.text}`) || (kit.bn() && !r.text));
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

  /** How much of the time is left, or how much of the work is done: 0 to 1. */
  const full = (r) => (r.span && !r.run && !r.part ? 1 : r.kind === "task" && !r.run && (r.part || !r.at) ? (r.part || 0) / 100 : r.at ? Math.max(0, Math.min(1, (r.at - Date.now() / 1000) / Math.max(1, r.at - (r.from || r.made || Date.now() / 1000)))) : 0);
  /** The lantern in small, for lists and for places where the water cannot be seen: glass, and in it the light that runs down or fills. */
  function jar(r, size) {
    const s = document.createElementNS(NS, "svg"), put = (to, tag, at) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(at)) n.setAttribute(k, v); to.append(n); return n; }, id = `jar${r.id}${size}`;
    s.setAttribute("viewBox", "0 0 40 50"), s.setAttribute("width", size * 0.8), s.setAttribute("height", size), s.setAttribute("aria-hidden", "true"), s.classList.add("jar"), s.style.setProperty("--full", full(r));
    put(put(put(s, "defs", {}), "clipPath", { id }), "rect", { x: 7, y: 9, width: 26, height: 34, rx: 4 });
    put(s, "ellipse", { cx: 20, cy: 45, rx: 17, ry: 3.4, class: "raft" }), put(s, "rect", { x: 7, y: 9, width: 26, height: 34, rx: 4, class: "glass" });
    const wet = put(put(s, "g", { "clip-path": `url(#${id})` }), "g", { class: "level" });
    put(wet, "path", { class: "wave back", d: "M-26 0q6.500-2.600 13 0t13 0 13 0 13 0 13 0 13 0V40H-26Z" }), put(wet, "path", { class: "wave", d: "M-26 0.600q6.500 2.600 13 0t13 0 13 0 13 0 13 0 13 0V40H-26Z" });
    put(s, "rect", { x: 7, y: 9, width: 26, height: 34, rx: 4, class: "edge" }), put(s, "rect", { x: 10, y: 4.500, width: 20, height: 4.500, rx: 1.800, class: "lid" });
    return s;
  }
  const many = (n) => Math.round(n).toLocaleString(lang());
  /** What stands under the time: “of 25 minutes”, “60 % done”, the hour. */
  function under(r) {
    const lasts = r.span ? say(`${long(r.span)}ের কাজ`, `${long(r.span)} of work`).replace("টাের", "টার") : "";
    if (r.span && !r.run && !r.part) return [lasts, r.at ? hour(r) : r.day ? new Date(`${r.day}T12:00`).toLocaleDateString(lang(), { weekday: "long", day: "numeric", month: "short" }) : say("যেকোনো সময়", "any time")].join(", ");
    if (r.run) return say(`${long(r.span)}র মধ্যে, শেষ ${clockOf(new Date(r.at * 1000))}`, `of ${long(r.span)}, until ${clockOf(new Date(r.at * 1000))}`);
    if (r.kind === "task" && (r.part || !r.at)) return r.part ? say(`${many(r.part)}% হয়েছে, ${many(100 - r.part)}% বাকি`, `${r.part}% done, ${100 - r.part}% left`) : say("শুরু হয়নি", "Not begun");
    if (r.kind !== "timer") return [hour(r), r.repeat && (r.repeat === "daily" ? say("প্রতিদিন", "every day") : say("প্রতি সপ্তাহে", "every week"))].filter(Boolean).join(", ");
    const all = Math.round((r.at - (r.from || r.made)) / 60 * 10) / 10;
    return all >= 1 ? say(`${many(all)} মিনিটের মধ্যে`, `of ${all} minute${all === 1 ? "" : "s"}`) : say(`${many(all * 60)} সেকেন্ডের মধ্যে`, `of ${Math.round(all * 60)} seconds`);
  }
  /** 5400 seconds: “1 hour 30 minutes”. */
  function long(s, bn = bengali()) { const m = Math.round(s / 60), H = Math.floor(m / 60), M = m % 60, n = (x) => x.toLocaleString("bn-BD"), one = (b, e) => (bn ? b : e); return [H && one(`${n(H)} ঘণ্টা`, `${H} hour${H > 1 ? "s" : ""}`), M && one(`${n(M)} মিনিট`, `${M} minute${M > 1 ? "s" : ""}`)].filter(Boolean).join(" ") || one(`${n(s)} সেকেন্ড`, `${s} seconds`); }
  const main = (r) => (r.span && !r.run && !r.part ? long(r.span) : r.kind === "task" && !r.run && (r.part || !r.at) ? `${many(r.part || 0)}%` : r.at ? left(r) : "");

  // ── The tags beside the clock ───────────────────────────────────────────
  function drawTags() {
    const { h } = kit;
    if (!tags) (tags = h("div", { id: "tags", role: "group", "aria-label": "What lies ahead" })), document.body.append(tags);
    const ahead = rows.filter((r) => r.state !== "rings"), near = ahead.slice(0, 3), more = ahead.length - near.length, was = new Map([...tags.querySelectorAll(".tag")].map((n) => [n.dataset.id, n]));
    const list = near.map((r) => {
      const old = was.get(r.id), tag = old || h("button.tag", { "data-id": r.id, onclick: () => (card?.dataset.id === r.id ? back() : front(rows.find((x) => x.id === r.id))) });
      was.delete(r.id), speaks(r), tag.style.setProperty("--hue", HUE[r.kind]), (tag.style.opacity = r.id === coming ? "0" : "");
      tag.replaceChildren(jar(r, 24), h("span", { dir: "auto" }, name(r)), h("small", null, r.kind === "timer" || r.run ? left(r) : hour(r)));
      return tag;
    });
    for (const gone of was.values()) if (rows.some((r) => r.id === gone.dataset.id)) gone.remove(); // it comes forward, or stands further down
    else if (!gone.classList.contains("going")) vanish(gone);
    (tongue = null), tags.append(...list);
    let rest = tags.querySelector(".more");
    if (more > 0 && near.length) rest || (rest = h("button.more", { onclick: () => (kit.small() ? toggle() : kit.plans()) })), (rest.textContent = say(`আরও ${more.toLocaleString("bn-BD")}টা`, `${more} more`)), tags.append(rest);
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

  // ── One of them in front ────────────────────────────────────────────────
  let card = null, going = 0;
  let spot = [0.735, 0.8]; // where the one in front stands; he may take it anywhere on the water, and it is remembered
  try { const was = JSON.parse(localStorage.getItem("jinn.lantern")); if (was?.length === 2 && was.every(Number.isFinite)) spot = was; } catch { /* the usual place */ }
  function place(x = spot[0], y = spot[1]) {
    spot = [Math.max(0.13, Math.min(0.87, x)), Math.max(0.66, Math.min(0.88, y))];
    if (!card) return;
    card.style.setProperty("--x", spot[0] * 100), card.style.setProperty("--y", (1 - spot[1] + 0.23) * 100);
    card.dataset.water === "true" && window.jinn.city?.lampFront(card.dataset.id, ...spot, 0.2);
  }
  const keep = () => { try { localStorage.setItem("jinn.lantern", JSON.stringify(spot)); } catch { /* only for now */ } };
  /** Taken with the mouse, by its card or by the lantern itself. */
  function held(node) {
    node.addEventListener("pointerdown", (event) => {
      if (event.button || event.target.closest("button") || node.dataset.water !== "true") return;
      grab(event, node);
    });
  }
  function grab(event, node = null) {
    const [x, y] = spot, from = [event.clientX, event.clientY], move = (e) => (card && (card.dataset.moved = Math.hypot(e.clientX - from[0], e.clientY - from[1]) > 6 ? "yes" : card.dataset.moved || ""), place(x + (e.clientX - from[0]) / innerWidth, y + (e.clientY - from[1]) / innerHeight));
    node?.setPointerCapture?.(event.pointerId), clearTimeout(going), addEventListener("pointermove", move), addEventListener("pointerup", () => (removeEventListener("pointermove", move), keep()), { once: true });
  }
  addEventListener("pointerdown", (event) => { // the lantern in front, taken itself
    if (event.button || !card || big || card.contains(event.target) || event.target.closest?.("button, a, input, textarea, .pane, [role=dialog], #bar, #tags, #agenda")) return;
    if (window.jinn.city?.lampAt?.(event.clientX, event.clientY)?.id === card.dataset.id) event.stopPropagation(), grab(event);
  }, { capture: true });

  /** Can the water be seen where the lantern would stand? Not under a window, on the bench or in the mind. */
  const open_ = (x, y) => { const px = x * innerWidth, py = y * innerHeight; return !(window.jinn.glass?.shown || []).some((s) => !s.node.closest("#lampcard, #ringing, #tags") && px > s.r.left - 40 && px < s.r.right + 40 && py > s.r.top - 60 && py < s.r.bottom); };
  function front(r, seconds = 0) {
    if (!r || big) return;
    if (window.jinn.plans?.on) return (coming = null), drawTags(), seconds || window.jinn.plans.open(r.group, r.id); // there it has its own place
    const inside = kit.small();
    if (inside && card?.dataset.id === r.id && !seconds) return back();
    const { h, pill, round } = kit, [X, Y] = spot, H = 0.2;
    back(false), speaks(r);
    const water = !inside && open_(X, Y) && window.jinn.city?.lampFront(r.id, X, Y, H), act = (what, more) => () => (post(what, r, more), back());
    const ways = r.run ? [pill("pri", say("হয়ে গেছে", "Done"), act("done")), pill("sec", say("+১৫ মিনিট", "+15 min"), () => post("more", r, { minutes: 15 }))] : r.kind === "task" ? [r.span ? pill("pri", say("শুরু করো", "Start"), () => post("begin", r)) : "", pill(r.span ? "sec" : "pri", say("হয়ে গেছে", "Done"), act("done")), ...(r.part >= 100 || r.span ? [] : [pill("sec", say("+২৫%", "+25%"), () => post("part", r, { part: Math.min(100, (r.part || 0) + 25) }))])] : r.kind === "timer" ? [pill("pri", say("থামাও", "Stop"), act("removed")), pill("sec", say("+৫ মিনিট", "+5 min"), () => post("more", r, { minutes: 5 }))] : [pill("pri", say("হয়ে গেছে", "Done"), act("done")), pill("sec", say("১০ মিনিট পরে", "10 min later"), () => post("more", r, { minutes: 10 }))];
    card = h("aside", { id: "lampcard", role: "status", "data-id": r.id, "data-water": String(Boolean(water)) }, water ? "" : jar(r, 96), h(".words", null, h("strong", null, main(r)), h("b", { dir: "auto" }, name(r)), h("small", { dir: "auto" }, under(r))), h(".ways", null, ...ways), round("close", say("পেছনে নাও", "Send it back"), () => back()));
    card.style.setProperty("--hue", HUE[r.kind]), place(), inside ? into(card) : document.body.append(card), (tongue = null), held(card);
    calm || inside || card.animate([{ opacity: 0, transform: "translate(-50%, 18px) scale(0.96)" }, { opacity: 1, transform: "translate(-50%, 0)" }], { duration: 420, delay: water ? 260 : 0, easing: OUT, fill: "backwards" });
    clearTimeout(going), seconds && (going = setTimeout(() => card && !card.matches(":hover") && back(), seconds * 1000));
  }
  function back(float = true) {
    clearTimeout(going), (coming = null), float && window.jinn.city?.lampFront("");
    if (!card) return;
    const was = card;
    (card = null), drawTags(), calm || was.classList.contains("here") ? was.remove() : (was.style.pointerEvents = "none", was.animate([{ opacity: 1 }, { opacity: 0, transform: "translate(-50%, 10px)" }], { duration: 220, fill: "forwards" }).onfinish = () => was.remove());
  }
  /** It has just been set: it comes up out of the water in front of him, full, and then floats to its place. */
  const rise = (r) => front(rows.find((x) => x.id === r.id) || r, 5);
  /** The small tags give way to every window that needs their place. */
  function give() {
    if (!tags || tags.hidden || panel) return;
    const r = tags.getBoundingClientRect(), covered = [...document.querySelectorAll(".pane, #lens, .lens, #shelf, .shelf, .glass.room, #talks, #harbour, #terminal")].some((n) => { if (n.hidden || !n.offsetWidth || getComputedStyle(n).visibility === "hidden") return false; const o = n.getBoundingClientRect(); return o.right > r.left && o.left < r.right && o.bottom > r.top && o.top < r.bottom; });
    tags.classList.toggle("away", covered);
  }
  /** Small, Jinn is only a bar: then the one that comes next stands in it as a tiny lantern with its numbers. */
  let mini = null;
  /** The card stands in the bar, which grows with it. */
  function into(node) { node.classList.add("here"), document.getElementById("command").after(node); }
  /** Does one of them have to be seen while he works in other programs? The one that rings, and what runs, unless he put it away. */
  const OFF = "jinn.lantern.off", off = () => { try { return localStorage.getItem(OFF) || ""; } catch { return ""; } };
  const runs = (x) => x.at && x.state !== "rings" && (x.kind === "timer" || x.run) && x.id !== off();
  let shown_ = false;
  function lit() {
    const want = Boolean(kit.inWindow && !kit.small() && window.jinn.active === false && (big || rows.some(runs)));
    if (want !== shown_) (shown_ = want), kit.tellWindow("card", { on: want });
  }
  function small() {
    if (!kit.outer) lit();
    const now = Date.now() / 1000, r = kit.outer ? !big && rows.filter(runs).sort((a, b) => a.at - b.at)[0] : kit.small() && rows.filter((x) => x.at && x.state !== "rings" && (x.kind === "timer" || x.run || x.at - now < 3600)).sort((a, b) => a.at - b.at)[0];
    if (!r) return mini?.remove(), void (mini = null);
    if (!mini || mini.dataset.id !== r.id) {
      mini?.remove(), (mini = kit.h("button", { id: "minilamp", type: "button", "data-id": r.id, onclick: () => front(rows.find((x) => x.id === mini?.dataset.id)) }, jar(r, 26), kit.outer ? kit.h("b", { dir: "auto" }, name(r)) : "", kit.h("span", null, "")));
      if (kit.outer) mini.append(kit.round("close", say("সরিয়ে রাখো", "Put it away"), (event) => { event.stopPropagation(); try { localStorage.setItem(OFF, r.id); } catch { /* then until it is over */ } small(); }));
      mini.style.setProperty("--hue", HUE[r.kind]), document.getElementById("mark")?.after(mini);
    }
    mini.setAttribute("aria-label", `${name(r)}, ${left(r)}`), (mini.querySelector("span").textContent = left(r));
  }
  function fresh() { // the numbers and the jars, twice a second
    const r = card && rows.find((x) => x.id === card.dataset.id);
    if (card && !r) return back();
    if (r) { speaks(r); const [a, , c] = card.querySelector(".words").children, said = main(r), low = under(r); a.textContent === said || (a.textContent = said), c.textContent === low || (c.textContent = low), (tongue = null); }
    for (const one of document.querySelectorAll("svg.jar")) { const x = rows.find((y) => y.id === one.closest("[data-id]")?.dataset.id); x && one.style.setProperty("--full", full(x)); }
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
    big?.node.remove(), panel && toggle(false), back(false);
    const inside = kit.small(); // small, the bar itself grows into the card; behind other programs a card of its own stands over them (lit)
    kit.outer || (inside ? kit.tellWindow?.("there") : lit());
    const X = 0.5, Y = 0.83, H = 0.2, water = !inside && innerHeight > 620 && open_(X, 0.72) && window.jinn.city?.lampFront(r.id, X, Y, H); // the lantern itself shines and rocks under the card
    const starts = r.span && !r.run, over = r.span && r.run; // it is time to begin; or the time for it is over
    const later = (n, words) => pill("sec", words, () => shut(() => post("later", r, { minutes: n })));
    const node = h("div", { id: "ringing", role: "alertdialog", "aria-label": name(r) }, h(".call", null, water ? "" : jar({ ...r, id: r.id }, 104), h("time", null, r.kind === "timer" || over ? say("সময় শেষ", "Time is up") : starts ? say("শুরু করার সময়", "Time to begin") : clockOf(new Date())), h("b", { dir: "auto" }, name(r)),
      r.late ? h("p.late", null, say(`এটা ছিল ${hour(r)}-এ। তখন জিন চালু ছিল না।`, `This was for ${hour(r)}. Jinn was not running then.`)) : "",
      r.said && r.said !== r.text ? h("p", { dir: "auto" }, say("আপনি বলেছিলেন: ", "You said: "), h("q", null, r.said)) : "", r.context ? h("p", { dir: "auto" }, r.context.replace("you spoke of: ", say("তখন কথা হচ্ছিল: ", "You spoke of: ")).replace("open then: ", say("সামনে খোলা ছিল: ", "Open then: "))) : "",
      h(".ways", null, starts ? pill("pri", say(`শুরু করো, ${long(r.span)}`, `Start, ${long(r.span)}`), () => shut(() => post("begin", r))) : pill("pri", r.kind === "alarm" ? say("উঠেছি", "I am up") : r.kind === "timer" ? say("থামাও", "Stop") : say("হয়ে গেছে", "Done"), () => shut(() => post("done", r))), over ? pill("sec", say("আরও ১৫ মিনিট", "15 more minutes"), () => shut(() => post("more", r, { minutes: 15 }))) : later(5, say("৫ মিনিট পরে", "In 5 minutes")), later(60, say("১ ঘণ্টা পরে", "In an hour")))));
    node.dataset.water = String(Boolean(water)), node.style.setProperty("--y", (1 - Y + H + 0.035) * 100), node.style.setProperty("--hue", HUE[r.kind]), inside ? into(node) : document.body.append(node), document.body.toggleAttribute("data-rings", true), (big = { id: r.id, node, row: r });
    const card = node.firstElementChild, to = card.getBoundingClientRect();
    if (!calm && from && !inside) {
      const dx = from.x + from.width / 2 - (to.x + to.width / 2), dy = from.y + from.height / 2 - (to.y + to.height / 2);
            card.animate([{ opacity: 0.3, transform: `translate(${dx}px, ${dy}px) scale(0.12)` }, { opacity: 1, transform: `translate(${dx * 0.3}px, ${dy * 0.18 - 40}px) scale(0.75)`, offset: 0.55 }, { transform: "translate(0, 0) scale(1.05)", offset: 0.82 }, { transform: "none" }], { duration: 980, easing: OUT });
    }
    if (kit.outer) return void (tongue = null); // the large page rings, speaks and listens; this one only shows
    inside || ((card.tabIndex = -1), card.focus({ preventScroll: true })); // not on “Done”: he may be typing in the moment in which it comes
    bell(true), post("rang", r);
    setTimeout(() => big?.id === r.id && kit.say?.(starts ? aloud(`সাইফ, এখন ${r.text}, ${long(r.span, true)}। শুরু করব?`, `Saif, it is time for ${r.text}, ${long(r.span, false)}. Shall we begin?`) : over ? aloud(`${r.text}, সময় শেষ। হয়েছে, নাকি আরও সময় লাগবে?`, `${r.text}: the time is over. Is it done, or do you need more?`) : r.kind === "timer" && !r.text ? aloud("সময় শেষ।", "The time is up.") : r.kind === "alarm" && !r.text ? aloud("সাইফ, সময় হয়ে গেছে।", "Saif, it is time.") : aloud(`সাইফ, মনে করিয়ে দিচ্ছি: ${r.text}।`, `Saif, a reminder: ${r.text}.`)), 1500);
  }
  function shut(then) {
    const was = big;
    bell(false), (big = null), document.body.removeAttribute("data-rings"), then?.();
    if (!was) return;
    window.jinn.city?.lampFront("");
    const end = () => was.node.remove();
    calm || was.node.classList.contains("here") ? end() : (was.node.firstElementChild.animate([{ transform: "none", opacity: 1 }, { transform: "scale(0.86) translateY(24px)", opacity: 0 }], { duration: 260, easing: "ease-in", fill: "forwards" }), (was.node.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, fill: "forwards" }).onfinish = end));
  }

  // ── The whole list ──────────────────────────────────────────────────────
  function toggle(on = !panel) {
    if (!on) return panel?.remove(), tags && (tags.style.visibility = ""), void (panel = null);
    const { h, round } = kit;
    back(), panel?.remove(), (panel = h("section", { id: "agenda", "aria-label": "What lies ahead" }));
    const line = (r) => { speaks(r); const li = h("li", { "data-id": r.id, onclick: (event) => event.target.closest("button") || (toggle(false), front(rows.find((x) => x.id === r.id))) }, h("button.tick", { "aria-label": say("হয়ে গেছে", "Done"), onclick: () => (li.classList.add("done"), setTimeout(() => post("done", r), 420)) }), jar(r, 42), h(".words", null, h("b", { dir: "auto" }, name(r)), h("small", { dir: "auto" }, [r.kind === "task" && (r.part || !r.at) ? under(r) : r.kind === "timer" ? say(`${left(r)} বাকি`, `${left(r)} left`) : r.at ? hour(r) : say("কোনো সময় নেই", "No time"), r.repeat && (r.repeat === "daily" ? say("প্রতিদিন", "every day") : say("প্রতি সপ্তাহে", "every week")), r.context].filter(Boolean).join(" · ").slice(0, 120))), round("close", say("সরাও", "Take away"), () => post("removed", r))); li.style.setProperty("--hue", HUE[r.kind]); return li; };
    panel.append(h("header", null, h("h3", null, say("সামনে যা আছে", "What lies ahead")), round("close", "Close", () => toggle(false))), rows.length ? h("ul", null, ...rows.map(line), (tongue = null, "")) : h("p", null, say("কিছু নেই। বলুন: “কাল সকাল ৭টায় অ্যালার্ম দাও” বা “১০ মিনিট পরে মনে করিয়ে দিও …”", "Nothing. Say “set an alarm for 7 am” or “remind me in ten minutes to …”")));
    document.body.append(panel), tags && (tags.style.visibility = "hidden");
    calm || panel.animate([{ opacity: 0, transform: "translateY(16px) scale(0.97)" }, { opacity: 1, transform: "none" }], { duration: 300, easing: OUT });
  }
  document.addEventListener("pointerdown", (event) => panel && !panel.contains(event.target) && !tags?.contains(event.target) && toggle(false), { capture: true });
  addEventListener("keydown", (event) => { if (event.key !== "Escape") return; if (big) event.stopPropagation(), event.preventDefault(), shut(() => post("later", big_ || {}, { minutes: 5 })); else if (panel) event.stopPropagation(), toggle(false); else if (card) event.stopPropagation(), back(); }, { capture: true });
  let big_ = null;
  addEventListener("click", (event) => { // a lantern on the water is pressed
    if (big || window.jinn.plans?.on || event.target.closest?.("button, a, input, textarea, .pane, [role=dialog], [data-pane], #bar, #tags, #agenda, #lampcard")) return;
    if (document.body.dataset.dragged) return;
    const l = window.jinn.city?.lampAt?.(event.clientX, event.clientY), home = window.jinn.city?.raftAt?.(event.clientX, event.clientY) === "@all";
    if (home && l?.id !== card?.dataset.id) return void (l ? kit.plans(l.group, l.id) : kit.plans()); // the raft on which all of them stand
    l && !window.jinn.glass?.covers?.(event.clientX, event.clientY) && (l.id === card?.dataset.id ? (card.dataset.moved ? (card.dataset.moved = "") : back()) : front(rows.find((r) => r.id === l.id)));
  });

  function take(told) {
    if (!told?.rows) return;
    (rows = told.rows), (rev = told.rev), drawTags(), panel && toggle(true);
    window.jinn.plans?.fresh(rows, told.groups);
    shown_ && kit.tellWindow("card", { on: true }); // the card over his other programs hears of it too
    window.jinn.city?.lamps(rows.map((r) => (speaks(r), { id: r.id, group: r.group, short: name(r).length > 20 ? `${name(r).slice(0, 19)}…` : name(r), kind: r.kind, from: r.from || r.made || 0, part: r.run ? 0 : r.part || 0, run: r.run || false, span: r.span || 0, due: r.state === "rings", name: `${name(r)}${r.at ? `, ${r.kind === "timer" ? left(r) : hour(r)}` : ""}`, at: r.at || 0, color: HUE[r.kind] }))), (tongue = null);
    const now = rows.find((r) => r.state === "rings");
    (big_ = now || null), now ? ring(now) : big && shut();
  }
  const load = () => fetch("/api/agenda").then((r) => r.json()).then(take).catch((error) => console.warn("Agenda:", error.message || error));
  function second() {
    const now = Date.now() / 1000;
    fresh(), give(), small();
    for (const r of rows) if ((r.kind === "timer" || r.run) && r.state !== "rings") { const at = tags?.querySelector(`[data-id="${r.id}"] small`); if (at) at.textContent = left(r); }
    if (rows.some((r) => r.state !== "rings" && r.at && r.at <= now) && now - beat > 1.5) (beat = now), post("rang", rows.find((r) => r.at && r.at <= now)); // due: the program marks it, and take() lets it ring
  }
  window.jinn.agenda = {
    give(tools) { (kit = tools), load(), setInterval(second, 500); },
    /** Jinn has set, finished or taken away something: it is shown as it happens. */
    did(what) { if (what.did === "front") what.to && ((spot = [{ left: 0.2, middle: 0.5, right: 0.8 }[what.to] ?? spot[0], spot[1]]), keep()), load().then(() => front(rows.find((r) => r.id === what.item?.id))); else if (what.did === "back") back(), toggle(false); else if (what.did === "set" && what.item) (coming = what.item.id), load().then(() => rise(what.item)); else if (what.did === "list") load().then(() => (kit.small() ? toggle(true) : kit.plans(what.group || ""))); else load(); },
    take, jar: (r, size) => jar(r, size), name: (r) => (speaks(r), name(r)), under: (r) => (speaks(r), under(r)), hour: (r) => (speaks(r), hour(r)), short: (r) => (speaks(r), [name(r), r.at && (r.kind === "timer" || r.run ? left(r) : hour(r))].filter(Boolean).join(", ")),
    /** It was put somewhere by itself: where, in one line. */
    note: (r, where) => kit.note?.(bengali() ? `“${name(r)}” রাখলাম “${where}”-এ${r.at ? `, ${hour(r)}` : ""}।` : `“${name(r)}” is under “${where}”${r.at ? `, ${hour(r)}` : ""}.`),
    lit, again: load, changed(now) { if (now !== undefined && now !== rev) load(); },
    timer: (minutes) => kit.post("/api/agenda", { do: "timer", minutes }).then((x) => x.json()).then((told) => { const mine = told.rows.find((r) => r.id === told.id); (coming = told.id), take(told), mine && rise(mine); }).catch(() => {}),
    /** What is set for one day, for the calendar. */
    on_day: (day) => rows.filter((r) => r.at && new Date(r.at * 1000).toDateString() === day.toDateString()).map((r) => (speaks(r), kit.h("p", { dir: "auto" }, `${new Date(r.at * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}  ${name(r)}`))),
    get on() { return Boolean(big || panel || card); }, get rings() { return Boolean(big); }, front: (id) => front(rows.find((r) => r.id === id)), back, close() { toggle(false), back(); },
  };
})();
