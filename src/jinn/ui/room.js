/* The desk: one plain window from which all of Jinn is used, as people know it from the great chat programs.

   1 Jan 2027, Saif: “the window shall be as easy as the desktop app where I talk with you: the chats in it, everything it can do in it, and all of
   Jinn worked from there, with our own sense of design.” And before that: “a place where it teaches me, so that a small child would understand.”

   On the left the rail: a new chat, the places of Jinn, all chats. Beside it one of the pages: Home with the living Orb over the water, a chat,
   Learn, Plugins. Or one of the large rooms that were there before (Space, Mind, Plans, Web, Edith, LU): they take the width that is left,
   and the rail stays. On the right, when there is something to tell: the steps of what is being done, or the way of a lesson.
   It is the same talk, the same bar and the same tools as everywhere in Jinn. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const LEVELS = ["do", "child", "plain", "deep"];
  window.jinn.makeRoom = ({ h, icon, round, pill, post, note, chat, page, past, send, say, terminal, focus, changed, main, keep, recall, visit, card, written, models, live, night, box, picture, careful }) => {
    const of = (en, bn) => window.jinn.tongue?.of(en, bn) ?? en, num = (n) => window.jinn.tongue?.num(n) ?? String(n);
    let on = false, where = "home", id = "", level = "do", outside = null, lesson = null, task = null, rows = [], next = [], notes = [], due = 0, turns = 0, talking_ = false, told_ = null, projects = {}, project = "", kind = "chat", root = "", programs = [], peek = null, work = null, workTimer = 0;
    const parked = new Map(); // a chat that is still being answered keeps its own page while he looks at another
    const day = (at) => Math.round((new Date().setHours(0, 0, 0, 0) - new Date(at * 1000).setHours(0, 0, 0, 0)) / 864e5);
    const GROUPS = [[0, of("Today", "আজ")], [1, of("Yesterday", "গতকাল")], [7, of("The last seven days", "গত সাত দিন")], [30, of("This month", "এই মাসে")], [1e9, of("Earlier", "আরও আগে")]];
    const his = (what, text, more = {}) => h(what, { dir: "auto", "data-his": "", ...more }, text); // his own words are never translated

    // ── The rail ──────────────────────────────────────────────────────────
    // Three ways to use it, as three pages of one book: to talk, to have a piece of work finished, to work on a program.
    const KIND = [["chat", "talk", of("Chat", "চ্যাট")], ["work", "steps", of("Work", "কাজ")], ["code", "code", of("Code", "কোড")]];
    const NEW = { chat: of("New chat", "নতুন চ্যাট"), work: of("New task", "নতুন কাজ"), code: of("New work on code", "কোডে নতুন কাজ") };
    const PLACES = [ // where it stands, its sign, its name, and on which of the three pages
      ["home", "home", of("Home", "হোম"), "chat work code"], ["learn", "learn", of("Learn", "শেখা"), "chat"], ["plans", "plans", of("Plans", "পরিকল্পনা"), "chat work"], ["lu", "refresh", of("Background", "পেছনের কাজ"), "work"], ["code", "code", of("Edith’s room", "Edith-এর ঘর"), "code"],
      ["space", "folder", of("Files", "ফাইল"), "chat work code"], ["mind", "mind", of("Mind", "মাইন্ড"), "chat"], ["web", "globe", of("Web", "ওয়েব"), "chat"], ["made", "page", of("Made for me", "যা বানিয়েছে"), "chat work"], ["addons", "bench", of("Plugins", "প্লাগইন"), "chat work code"],
    ];
    const count = {}, find = h("input", { id: "room-find", dir: "auto", spellcheck: "false", autocomplete: "off", placeholder: of("Search the chats", "চ্যাটে খোঁজো"), "aria-label": of("Search the chats", "চ্যাটে খোঁজো") });
    const nav = h(".nav_", { role: "list" }, ...PLACES.map(([key, sign, name, on_]) => h("button", { "data-to": key, "data-on": on_, "data-tip": name, onclick: () => go(key) }, icon(sign), h("span", null, name), (count[key] = h("em", { hidden: "" })))));
    const list = h(".talks_", { role: "list" }), undo = h(".undo", { role: "status", hidden: "" }), who = h("small", null, "");
    const rail = h("nav", { id: "rail", "aria-label": of("Jinn’s desk", "জিনের ডেস্ক"), hidden: "" },
      h("header", null, h("b", null, "Jinn"), round("rail", of("Narrow or wide", "সরু বা চওড়া"), () => { const slim = page.classList.toggle("slim"); keep("jinn.slim", slim ? "1" : ""); dispatchEvent(new Event("resize")); })),
      h(".kinds", { role: "tablist", "aria-label": of("What for", "কী জন্য") }, ...KIND.map(([k, sign, name]) => h("button", { role: "tab", "data-kind": k, "data-tip": name, onclick: () => turn(k) }, icon(sign), h("span", null, name)))),
      h("button.new_", { onclick: () => fresh(), "data-tip": "Ctrl N" }, icon("plus"), h("span", null, NEW.chat), h("kbd", null, "Ctrl N")),
      h(".mid_", null, nav, h("label.find_", { for: "room-find" }, icon("find"), find), list), undo,
      h(".foot_", null, h("button", { "data-tip": of("Settings", "সেটিংস"), onclick: () => visit("settings") }, icon("gear"), h("span", null, of("Settings", "সেটিংস"))),
        h("button", { "data-tip": of("How everything is used", "সব কীভাবে ব্যবহার করে"), onclick: () => visit("manual") }, icon("book"), h("span", null, of("Help", "সাহায্য"))),
        h("button.him", { onclick: () => leave(), "data-tip": of("Only the Orb|The desk is there again with “open the desk”", "শুধু Orb|“ডেস্ক খোলো” বললে ডেস্ক আবার আসে") }, h("i", { "aria-hidden": "true" }, "S"), h("span", null, "Saif", who), icon("whole"))));

    // ── The pages ─────────────────────────────────────────────────────────
    const title = his("h2", ""), wayKey = round("railright", of("Hide or show the right side", "ডান পাশটা লুকাও বা দেখাও"), () => { if (peek) unlook(); page.classList.toggle("noway"); });
    const moreKey = round("dots", of("More", "আরও"), () => menu(moreKey, [
      ["project", of("Put it into a project", "প্রজেক্টে রাখো"), project_() || of("Chats that belong together", "একসাথে থাকা চ্যাট")], ["write", of("Keep it as a file", "ফাইল করে রাখো"), "Documents/Jinn/Chats"], ["pin", rows.find((r) => r.id === id)?.pinned ? of("Do not keep at the top", "ওপর থেকে নামাও") : of("Keep at the top", "ওপরে রাখো")], ["delete", of("Delete", "মুছো"), of("It can be brought back for 30 days", "৩০ দিন পর্যন্ত ফেরানো যায়")],
    ], "", async (what) => {
      if (what === "project") return choose_();
      if (what === "pin") return act(id, "pin", !rows.find((r) => r.id === id)?.pinned).then(load);
      if (what === "write") { const done = await act(id, "write"); return done && note(of(`Kept as ${done.file.split("/").pop()} in Documents, Jinn, Chats.`, `${done.file.split("/").pop()} নামে Documents, Jinn, Chats-এ রেখেছি।`)); }
      if (await act(id, "delete")) (turns = 0), go("home"), load();
    }));
    const project_ = () => rows.find((r) => r.id === id)?.project || "";
    /** Into which project this chat goes: one that is there, or a new one. */
    function choose_(key = moreKey) {
      const names = Object.keys(projects), put = async (name) => { if (name && !projects[name]) { const said = await act("", "set project", { name }); if (said) projects = said.projects; } if (!turns) (into = name), chips(), focus(); else if (await act(id, "project", name)) load(); };
      if (!names.length) return newProject(put);
      menu(key, [...names.map((n) => [n, n]), ["", of("In none", "কোনোটাতে না")], ["+", of("A new project", "নতুন প্রজেক্ট")]], project_(), (name) => (name === "+" ? newProject(put) : put(name)));
    }
    function newProject(then) {
      const name = h("input", { dir: "auto", maxlength: "48", placeholder: of("Name of the project", "প্রজেক্টের নাম"), "aria-label": of("Name of the project", "প্রজেক্টের নাম") }), form = h("form.ask_name", { onsubmit: (event) => { event.preventDefault(); const said = name.value.trim(); form.remove(); if (said) then(said); } }, name, h("button.btn.pri.sm", null, of("Make it", "বানাও")));
      form.lastElementChild.type = "submit", (name.onkeydown = (event) => void (event.key === "Escape" && (event.stopPropagation(), form.remove()))), (node.hidden || where === "home" ? page : node).append(form), name.focus();
    }
    const top = h("header.top_", null, title, round("terminal", of("Terminal|Try it here yourself", "টার্মিনাল|এখানে নিজে করে দেখো"), () => terminal()), moreKey, wayKey);
    const way = h("aside.way_", { "aria-label": of("What is being done", "যা হচ্ছে"), hidden: "" });
    const home = h("section.home_", { hidden: "" }), more = h("section.sheet_", { hidden: "" });
    const node = h("section", { id: "room", "aria-label": of("Desk", "ডেস্ক"), hidden: "" }, top, home, way, more);
    page.insertBefore(node, document.getElementById("talk")), page.insertBefore(rail, document.getElementById("corner"));

    // ── What stands in the writing box besides ────────────────────────────
    const MODES = [["do", of("Chat", "চ্যাট"), of("Does the work, all of it", "কাজ পুরোটাই করে দেয়")], ["child", of("Teach me, very simply", "শেখাও, একদম সহজে"), of("A small child would understand it", "ছোট বাচ্চাও বুঝবে")], ["plain", of("Teach me", "শেখাও"), of("Step by step, with examples", "ধাপে ধাপে, উদাহরণ দিয়ে")], ["deep", of("Teach me in depth", "গভীরে শেখাও"), of("How it works inside, with sources", "ভেতরে কীভাবে চলে, সূত্রসহ")]];
    const modeKey = h("button.chip_", { "aria-haspopup": "menu", onclick: () => menu(modeKey, MODES, level, setLevel) }), brainKey = h("button.chip_", { "aria-haspopup": "menu", onclick: () => menu(brainKey, models.all().map((m) => [m.id, m.name, m.about]), models.now().id, (to) => (models.set(to), chips())) });
    const liveKey = h("button.chip_.live_", { "data-tip": of("Live|Talk without waiting. Your voice goes to Google while it is on", "Live|অপেক্ষা ছাড়া কথা। চালু থাকলে গলা Google-এ যায়"), onclick: () => live() }, icon("pulse"), h("span", null, "Live"));
    const plusKey = h("button.chip_.plus_", { "aria-label": of("Add something", "কিছু যোগ করো"), "data-tip": of("Add something|A picture, a file, a plugin", "কিছু যোগ করো|ছবি, ফাইল, প্লাগইন"), "aria-haspopup": "menu", onclick: () => menu(plusKey, [
      ["picture", of("Picture", "ছবি"), of("Or paste one with Ctrl V", "বা Ctrl V দিয়ে পেস্ট করো")], ["file", of("File or folder", "ফাইল বা ফোল্ডার"), of("Or type @ and its name", "বা @ দিয়ে নাম লেখো")], ["addons", of("Plugins and connections", "প্লাগইন আর কানেকশন")], ["careful", careful.now() ? of("Ask before every step: on", "প্রতি ধাপে জিজ্ঞেস: চালু") : of("Ask before every step: off", "প্রতি ধাপে জিজ্ঞেস: বন্ধ"), of("Otherwise only before what matters", "নাহলে শুধু দরকারি জায়গায় জিজ্ঞেস করে")], ["keys", of("Keys that make it quick", "তাড়াতাড়ি করার কী"), "Ctrl /"],
    ], "", (what) => ({ picture, file: () => at(true), addons: () => go("addons"), careful: () => careful.set(!careful.now()), keys: shortcuts })[what]()) }, icon("plus"));
    /** @ and the first letters of a name: his files, and the chosen one is written into the question with its place. */
    let atBox = null, atSoon = 0;
    function at(begin) {
      const from = begin ? (box.setRangeText(`${box.value && !/\s$/.test(box.value.slice(0, box.selectionStart)) ? " " : ""}@`, box.selectionStart, box.selectionEnd, "end"), box.focus(), box.dispatchEvent(new Event("input", { bubbles: true })), box.selectionStart) : box.selectionStart;
      const word = on && /(?:^|\s)@([^\s@]{0,40})$/.exec(box.value.slice(0, from));
      clearTimeout(atSoon);
      if (!word) return void (atBox?.remove(), (atBox = null));
      atSoon = setTimeout(async () => {
        const { files = [] } = await fetch(`/api/desk?find=${encodeURIComponent(word[1])}`).then((r) => r.json()).catch(() => ({}));
        atBox?.remove(), (atBox = null);
        if (!files.length || !/(?:^|\s)@[^\s@]{0,40}$/.test(box.value.slice(0, box.selectionStart))) return;
        const take = (f) => { const start = box.value.slice(0, box.selectionStart).lastIndexOf("@"); box.setRangeText(`“${f.path}” `, start, box.selectionStart, "end"), box.focus(), box.dispatchEvent(new Event("input", { bubbles: true })), atBox?.remove(), (atBox = null); };
        atBox = h("div", { id: "desk-menu", role: "listbox" }, ...files.map((f, i) => h("button", { role: "option", "aria-selected": String(!i), onclick: () => take(f) }, his("b", f.name), his("small", f.folder)))), (atBox.take = () => take(files[[...atBox.children].findIndex((n) => n.getAttribute("aria-selected") === "true")]));
        page.append(atBox);
        const b = document.getElementById("bar").getBoundingClientRect(), low = innerHeight - b.bottom > atBox.offsetHeight + 20 && b.top < innerHeight / 2;
        Object.assign(atBox.style, { left: `${b.left + 12}px`, ...(low ? { top: `${b.bottom + 8}px` } : { bottom: `${innerHeight - b.top + 8}px` }) });
      }, begin ? 0 : 160);
    }
    box.addEventListener("input", () => at());
    box.addEventListener("keydown", (event) => {
      if (atBox) {
        const all = [...atBox.children], i = all.findIndex((n) => n.getAttribute("aria-selected") === "true"), step_ = { ArrowDown: 1, ArrowUp: -1 }[event.key];
        if (step_) event.preventDefault(), all[i].setAttribute("aria-selected", "false"), all[(i + step_ + all.length) % all.length].setAttribute("aria-selected", "true");
        else if (event.key === "Enter" || event.key === "Tab") event.preventDefault(), event.stopImmediatePropagation(), atBox.take();
        else if (event.key === "Escape") event.stopPropagation(), atBox.remove(), (atBox = null);
      } else if (on && event.key === "Tab" && !event.shiftKey && !box.value && hinted) event.preventDefault(), (box.value = hinted), box.dispatchEvent(new Event("input", { bubbles: true }));
    }, { capture: true });
    // In the empty box stands, in grey, what would be a good next step for him. Tab takes it.
    let hinted = "";
    function hint() { hinted = on && where === "home" && next.length ? next[Math.floor(Date.now() / 36e5) % next.length] : ""; }
    /** What presses save him a walk with the mouse. */
    function shortcuts() {
      document.getElementById("desk-menu")?.remove();
      const rows_ = [["Ctrl N", of("New chat", "নতুন চ্যাট")], ["Ctrl K", of("Go anywhere, find anything", "যেকোনো জায়গায় যাও, যেকোনো কিছু খোঁজো")], ["Ctrl B", of("The rail, narrow or wide", "বাঁ পাশ সরু বা চওড়া")], ["Tab", of("Take the grey suggestion", "ধূসর লেখাটা নাও")], ["@", of("Give a file by its name", "নাম দিয়ে ফাইল দাও")], ["Ctrl V", of("Paste a picture or text", "ছবি বা লেখা পেস্ট")], ["Shift Enter", of("A new line", "নতুন লাইন")], ["Esc", of("Stop", "থামাও")], ["Ctrl /", of("This list", "এই তালিকা")]];
      const card_ = h("div", { id: "desk-menu", class: "keys_", role: "dialog", "aria-label": of("Keys", "কী"), tabindex: "-1" }, h("h3", null, of("Keys that make it quick", "তাড়াতাড়ি করার কী")), ...rows_.map(([k, say_]) => h("p", null, h("span", null, say_), h("kbd", null, k))));
      card_.className = "keys_", page.append(card_), card_.focus();
      const shut = () => (card_.remove(), removeEventListener("pointerdown", shut, true));
      (card_.onkeydown = (event) => void (event.key === "Escape" && (event.stopPropagation(), shut()))), setTimeout(() => addEventListener("pointerdown", shut, true));
    }
    const extras = h("span", { id: "desk-keys" }, plusKey, modeKey, liveKey);
    document.getElementById("command").append(extras);
    // Under the box: where it belongs, when he is asked, and who thinks.
    const placeKey = h("button.chip_", { "aria-haspopup": "menu", onclick: () => choosePlace() }), askKey = h("button.chip_", { "aria-haspopup": "menu", onclick: () => menu(askKey, [["", of("Ask before what matters", "দরকারি জায়গায় জিজ্ঞেস"), of("Deleting, sending, paying, installing, changing", "মোছা, পাঠানো, টাকা, ইনস্টল, বদলানো")], ["all", of("Ask before every step", "প্রতি ধাপে জিজ্ঞেস"), of("Also before it opens or clicks something", "কিছু খোলা বা ক্লিকের আগেও")]], careful.now() ? "all" : "", async (to) => { await careful.set(to === "all"); chips(); }) });
    document.getElementById("command").after(h(".strip_", null, placeKey, askKey, h("i", null), brainKey));
    async function choosePlace() {
      if (kind !== "code") return choose_(placeKey);
      const told = await fetch("/api/desk?code=1").then((r) => r.json()).catch(() => ({}));
      programs = told.projects || [];
      menu(placeKey, [...programs.map((p) => [p.path, p.name, p.folder]), ["", of("Say it in the text", "লেখায় বলে দেব"), of("Or a new project", "বা নতুন প্রজেক্ট")]], root, (to) => { root = to, chips(); if (turns) act(id, "root", to); });
    }
    function chips() {
      const one = MODES.find(([k]) => k === level);
      modeKey.replaceChildren(icon(level === "do" ? "talk" : "learn"), h("span", null, one[1])), modeKey.classList.toggle("on", level !== "do");
      const its = kind === "code" ? root.split("/").pop() : project_() || into;
      placeKey.replaceChildren(icon("folder"), h("span", { "data-his": "" }, its || (kind === "code" ? of("Which project?", "কোন প্রজেক্ট?") : of("Work in a project", "প্রজেক্টে কাজ করো")))), askKey.replaceChildren(icon("shield"), h("span", null, careful.now() ? of("Asks at every step", "প্রতি ধাপে জিজ্ঞেস") : of("Asks when it matters", "দরকারি জায়গায় জিজ্ঞেস")));
      modeKey.hidden = kind !== "chat", brainKey.replaceChildren(icon("spark"), h("span", null, models.now().name)), (who.textContent = models.now().online === false ? of("Thinks on this laptop", "এই ল্যাপটপে ভাবে") : of("Thinks online", "অনলাইনে ভাবে"));
    }
    /** A small list over a key: one of several. */
    function menu(key, all, now, pick) {
      const before = document.getElementById("desk-menu");
      before?.remove();
      if (before?.of === key) return;
      const b = key.getBoundingClientRect(), box = h("div", { id: "desk-menu", role: "menu" }, ...all.map(([k, name, about]) => h("button", { role: "menuitemradio", "aria-checked": String(k === now), onclick: () => (shut(), pick(k), focus()) }, h("b", null, name), about && h("small", null, about))));
      const shut = () => (box.remove(), removeEventListener("pointerdown", away, true)), away = (event) => box.contains(event.target) || key.contains(event.target) || shut();
      (box.of = key), page.append(box);
      const low = innerHeight - b.bottom > box.offsetHeight + 20;
      Object.assign(box.style, { left: `${Math.max(12, Math.min(b.left, innerWidth - box.offsetWidth - 12))}px`, ...(low && b.top < innerHeight / 2 ? { top: `${b.bottom + 10}px` } : { bottom: `${innerHeight - b.top + 10}px` }) });
      box.onkeydown = (event) => { const all_ = [...box.children], i = all_.indexOf(document.activeElement), step = { ArrowDown: 1, ArrowUp: -1 }[event.key]; if (step) event.preventDefault(), all_[(i + step + all_.length) % all_.length].focus(); else if (event.key === "Escape") event.stopPropagation(), shut(), key.focus(); };
      addEventListener("pointerdown", away, true), (box.querySelector("[aria-checked=true]") || box.firstElementChild)?.focus();
    }
    function setLevel(k) { level = k, chips(); if (turns) act(id, "level", k); }

    // ── The chats ─────────────────────────────────────────────────────────
    async function load() {
      const told = await fetch(`/api/room?lang=${window.jinn.tongue?.now || "en"}&find=${encodeURIComponent(find.value.trim())}`).then((r) => r.json()).catch(() => null);
      if (!told?.rows) return;
      (rows = told.rows), (next = told.next || []), (due = told.due || 0), (notes = told.notes || []), (projects = told.projects || {});
      draw(), tally("learn", due), where === "learn" && learn(), where === "project" && folder(), hint();
    }
    const tally = (key, n) => { count[key].hidden = !n, (count[key].textContent = num(n)); };
    const act = async (id_, what, value) => {
      const response = await post("/api/room", { id: id_, do: what, value }).catch(() => null), said = await response?.json().catch(() => null);
      if (!response?.ok) return note(said?.error || of("That did not work.", "হলো না।"), true), null;
      return said;
    };
    function draw() {
      const nodes = [], seen = new Set(), mine = rows.filter((r) => (r.kind || "chat") === kind), names = kind === "code" ? [] : [...new Set([...Object.keys(projects), ...rows.map((r) => r.project).filter(Boolean)])];
      if (names.length && !find.value.trim()) nodes.push(h("p.group", null, of("Projects", "প্রজেক্ট")), ...names.map((name) => h(".talk_.proj", null, h("button.open_", { "aria-current": String(where === "project" && project === name), onclick: () => ((project = name), go("project")) }, icon("folder"), his("span", name)))));
      for (const one of find.value.trim() ? rows : mine) {
        if (one.project && !one.pinned && !find.value.trim()) continue; // it stands in its project
        const group = one.pinned ? of("Pinned", "ওপরে রাখা") : kind === "code" && !find.value.trim() ? one.root?.split("/").pop() || of("No project", "প্রজেক্ট ছাড়া") : GROUPS.find(([days]) => day(one.time) <= days)[1];
        if (!seen.has(group)) seen.add(group), nodes.push(h("p.group", null, group));
        const line = row_(one);
        nodes.push(line);
      }
      if (!(find.value.trim() ? rows : mine).length) nodes.push(h("p.none", null, find.value.trim() ? of("Nothing was said about that here.", "এখানে এটা নিয়ে কথা হয়নি।") : { chat: of("Your chats will stand here.", "তোমার চ্যাটগুলো এখানে থাকবে।"), work: of("The pieces of work you give will stand here.", "যে কাজগুলো দেবে সেগুলো এখানে থাকবে।"), code: of("Your work on programs will stand here, by project.", "কোডের কাজগুলো এখানে প্রজেক্ট ধরে থাকবে।") }[kind]));
      list.replaceChildren(...nodes);
    }
    /** One chat, with what can be done with it. */
    function row_(one) {
        const line = h(".talk_", { role: "listitem" }, h("button.open_", { "aria-current": String(where === "chat" && one.id === id), onclick: () => open(one.id) }, his("span", one.title), one.lesson && h("small", null, of(`Lesson, ${one.lesson.done} of ${one.lesson.of}`, `পাঠ, ${num(one.lesson.of)}টার ${num(one.lesson.done)}টা হয়েছে`))), h("span.keys", null,
          round("pen", of("Rename", "নাম বদলাও"), () => {
            const name = h("input", { dir: "auto", maxlength: "80", "aria-label": of("New name", "নতুন নাম") });
            name.value = one.title;
            const done = async (yes) => { name.onblur = null; if (yes && name.value.trim() && name.value !== one.title && (await act(one.id, "title", name.value))) { if (one.id === id) title.textContent = name.value.trim(); } load(); };
            name.onkeydown = (event) => { event.stopPropagation(); if (event.key === "Enter") done(true); else if (event.key === "Escape") done(false); };
            name.onblur = () => done(true);
            line.replaceChildren(name), name.focus(), name.select();
          }),
          round("up", one.pinned ? of("Do not keep at the top", "ওপর থেকে নামাও") : of("Keep at the top", "ওপরে রাখো"), () => act(one.id, "pin", !one.pinned).then(load)),
          round("trash", of("Delete|It can be brought back for 30 days", "মুছো|৩০ দিন পর্যন্ত ফেরানো যায়"), async () => {
            if (!(await act(one.id, "delete"))) return;
            if (one.id === id) where === "chat" ? go("home") : ((id = ""), (turns = 0));
            undo.replaceChildren(h("span", null, of("Deleted.", "মুছলাম।")), pill("sec.sm", of("Bring it back", "ফিরিয়ে আনো"), async () => { undo.hidden = true; await act(one.id, "undelete"), load(); }));
            undo.hidden = false, clearTimeout(undo.timer), (undo.timer = setTimeout(() => (undo.hidden = true), 9000)), load();
          })));
        return line;
    }
    let soon = 0;
    find.oninput = () => (clearTimeout(soon), (soon = setTimeout(load, 220)));
    find.onkeydown = (event) => { if (event.key === "Escape" && find.value) event.stopPropagation(), (find.value = ""), load(); };

    // ── Home ──────────────────────────────────────────────────────────────
    const clock = (at) => new Date(at * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    const KINDS = { timer: "#7cd8ff", alarm: "#ff9d8a", reminder: "#ffd98f", task: "#8df0c4" };
    async function greet() {
      const hour = new Date().getHours(), hello = hour < 5 ? of("Still up, Saif?", "এখনো জেগে আছো, সাইফ?") : hour < 12 ? of("Good morning, Saif", "শুভ সকাল, সাইফ") : hour < 17 ? of("Good afternoon, Saif", "শুভ দুপুর, সাইফ") : hour < 20 ? of("Good evening, Saif", "শুভ সন্ধ্যা, সাইফ") : of("Good evening, Saif", "শুভ রাত্রি, সাইফ");
      const date = new Date().toLocaleDateString(window.jinn.tongue?.now === "bn" ? "bn-BD" : "en-GB", { weekday: "long", day: "numeric", month: "long" });
      const put = () => {
        if (kind !== "chat") return begin();
        const w = told_?.weather, quick = [["plans", of("Plan my day", "আমার দিনটা সাজাও")], ["page", of("Sum up a file for me", "একটা ফাইলের সারাংশ করো")], ["learn", of("Teach me something new", "নতুন কিছু শেখাও")], ["laptop", of("How is my laptop doing?", "আমার ল্যাপটপের অবস্থা কী?")]];
        const ask = { page: of("I want a summary of a file. Show me my newest files so that I can choose one", "একটা ফাইলের সারাংশ চাই। আমার নতুন ফাইলগুলো দেখাও, আমি একটা বেছে নেব"), learn: "" };
        home.replaceChildren(h(".hail", null, h("h1", null, hello), h("p", null, h("span", null, date), w && h("span", null, icon(w.sign || "sun"), of(`${w.warm}° in ${w.town}, ${w.en}`, `${w.town_bn || w.town}ে ${num(w.warm)}°, ${w.bn}`)))),
          h(".under", null, h(".quick", null, ...quick.map(([sign, text]) => h("button", { onclick: () => (sign === "learn" ? go("learn") : send(ask[sign] || text)) }, icon(sign), h("span", null, text)))),
            h(".two_", null, today(), behind())));
      };
      put();
      const fresh_ = await fetch("/api/desk").then((r) => r.json()).catch(() => null);
      if (fresh_ && on) (told_ = fresh_), tally("plans", told_.today.length), tally("lu", told_.jobs.filter((j) => j.state === "working" || j.state === "asks").length), where === "home" && put();
    }
    /** The first page of “Work” and of “Code”. */
    function begin() {
      const work_ = kind === "work", ideas = work_ ? [["picture", of("Name my screenshots by their date and sort them into folders", "আমার স্ক্রিনশটগুলো তারিখ দিয়ে নাম দিয়ে ফোল্ডারে গুছিয়ে দাও")], ["find", of("Look into a subject for me and give me a report as a file", "একটা বিষয় ঘেঁটে রিপোর্ট বানিয়ে ফাইল করে দাও")], ["folder", of("Tidy my Downloads folder", "আমার Downloads ফোল্ডারটা গুছিয়ে দাও")], ["plans", of("Go through my week and make a plan of it", "আমার সপ্তাহটা দেখে একটা প্ল্যান বানাও")]]
        : [["pulse", of("Find the mistake and mend it", "ভুলটা খুঁজে ঠিক করো")], ["plus", of("Add something new", "নতুন কিছু যোগ করো")], ["good", of("Write tests for it", "এর টেস্ট লিখে দাও")], ["book", of("Explain to me how this code works", "কোডটা কীভাবে চলে আমাকে বুঝিয়ে দাও")]];
      home.replaceChildren(h(".hail", null, h("h1", null, work_ ? of("What shall I finish for you?", "কোন কাজটা শেষ করে দেব?") : of("What shall we build?", "আজ কী বানাব?")), h("p", null, work_ ? of("Name the result. I plan it, do every step, check it, and hand you the files.", "শুধু ফলটা বলো। আমি প্ল্যান করব, প্রতিটা ধাপ করব, মিলিয়ে দেখব, তারপর ফাইল হাতে দেব।") : of("Choose a project below the box. Edith works on a copy, and nothing changes before you say so.", "বাক্সের নিচে প্রজেক্ট বাছো। Edith একটা কপিতে কাজ করে, তুমি না বলা পর্যন্ত কিছু বদলায় না।"))),
        h(".under", null, h(".quick.cards_", null, ...ideas.map(([sign, text]) => h("button", { onclick: () => { box.value = text + (work_ ? "" : " "), box.dispatchEvent(new Event("input", { bubbles: true })), focus(); } }, icon(sign), h("span", null, text)))), h(".two_", null, behind(), work_ ? lately() : folders())));
    }
    const lately = () => h("section", null, h("header", null, h("h3", null, of("Made for you lately", "সম্প্রতি যা বানিয়েছি")), h("button", { onclick: () => go("made") }, of("All of it", "সব দেখো"))), h(".pane_", null, ...(told_?.made || []).filter((f) => !f.dir).slice(0, 4).map(file_), !(told_?.made || []).length && h("p.none", null, of("Nothing yet.", "এখনো কিছু নেই।"))));
    function folders() {
      const body = h(".pane_", null, ...programs.slice(0, 5).map((p) => h("button.line_.file", { "data-is": p.path === root ? "chosen" : "", onclick: () => ((root = p.path), chips(), begin(), focus()) }, h("i", null, icon("folder")), h("span", null, his("b", p.name), his("small", p.folder)))), !programs.length && h("p.none", null, of("Looking for your projects…", "তোমার প্রজেক্টগুলো খুঁজছি…")));
      if (!programs.length) fetch("/api/desk?code=1").then((r) => r.json()).then(({ projects: found = [] }) => { programs = found; if (where === "home" && kind === "code" && found.length) begin(); }).catch(() => {});
      return h("section", null, h("header", null, h("h3", null, of("Your projects", "তোমার প্রজেক্ট"))), body);
    }
    const file_ = (f) => h("button.line_.file", { onclick: () => made_(f) }, h("i", null, icon(f.dir ? "folder" : /\.(?:png|jpe?g|webp|gif|svg)$/i.test(f.name) ? "picture" : "page")), h("span", null, his("b", f.name), his("small", f.folder)));
    /** Something made earlier: looked at here, at the right. */
    async function made_(f) {
      if (f.dir) return send(of(`Open “${f.path}”`, `“${f.path}” খোলো`));
      const response = await post("/api/file", { session: main.session(), do: "card", path: f.path }).catch(() => null), told = await response?.json().catch(() => null);
      told?.card ? look(told.card) : note(told?.error || of("That file is not there any more.", "ফাইলটা আর নেই।"), true);
    }
    function today() {
      const all = told_?.today || [], lines = all.slice(0, 4).map((r) => h("button.line_", { style: `--hue:${KINDS[r.kind] || KINDS.task}`, onclick: () => go("plans") }, h("time", null, r.at ? (day(r.at) === 0 ? clock(r.at) : of("Tomorrow", "কাল")) : of("Open", "খোলা")), h("span", null, his("b", r.text || of("Timer", "টাইমার")), h("small", null, r.repeat ? of("Again and again", "বারবার") : { timer: of("Timer", "টাইমার"), alarm: of("Alarm", "অ্যালার্ম"), reminder: of("Reminder", "রিমাইন্ডার"), task: of("Task", "কাজ") }[r.kind] || ""))));
      return h("section", null, h("header", null, h("h3", null, of("Your day", "আজকের দিন")), h("button", { onclick: () => go("plans") }, of("All plans", "সব পরিকল্পনা"))),
        h(".pane_", null, ...(due ? [h("button.line_", { style: "--hue:#ffe2a8", onclick: () => ask_(of("Quiz me on what I learned", "আমাকে ঝালাই করাও")) }, h("time", null, of("Now", "এখন")), h("span", null, h("b", null, of("So that it stays in your head", "ভুলে যাওয়ার আগে ঝালাই")), h("small", null, of(`${due} small ${due === 1 ? "question" : "questions"}`, `${num(due)}টা ছোট প্রশ্ন`))))] : []), ...lines, !lines.length && !due && h("p.none", null, told_ ? of("Nothing is planned for today. Say “remind me at five to …” and it stands here.", "আজ কিছু ঠিক করা নেই। বলো “পাঁচটায় মনে করিয়ে দিও …”, এখানে চলে আসবে।") : of("Looking…", "দেখছি…"))));
    }
    function behind() {
      const jobs = told_?.jobs || [], STATE = { working: of("Working on it", "কাজ করছে"), waiting: of("Waits for its hour", "সময়ের অপেক্ষায়"), asks: of("Has a question for you", "তোমাকে একটা প্রশ্ন আছে"), done: of("Done", "হয়ে গেছে"), partly: of("Partly done", "কিছুটা হয়েছে"), failed: of("Did not work out", "হয়নি"), ready: of("Ready for you to look at", "দেখে নাও, তৈরি") };
      return h("section", null, h("header", null, h("h3", null, of("In the background", "পেছনে যা চলছে")), h("button", { onclick: () => go("lu") }, of("All of it", "সব দেখো"))),
        h(".pane_", null, ...jobs.slice(0, 4).map((j) => h("button.line_.job", { "data-is": j.state, onclick: () => go(j.who) }, h("i", null, icon(j.who === "code" ? "code" : "lamp")), h("span", null, his("b", j.text), h("small", null, `${j.who === "code" ? "Edith" : "LU"} · ${STATE[j.state] || j.state}`), j.part !== null && j.state === "working" && h("u", { style: `--part:${j.part}` })))),
          !jobs.length && h("p.none", null, told_ ? of("Nothing runs. Give LU a long piece of work, and it goes on while you do something else.", "এখন কিছু চলছে না। লম্বা কোনো কাজ LU-কে দাও, তুমি অন্য কিছু করলেও সেটা চলতে থাকবে।") : of("Looking…", "দেখছি…"))));
    }

    // ── Learn ─────────────────────────────────────────────────────────────
    const START = [of("Teach me the terminal from the very beginning", "টার্মিনাল একদম শুরু থেকে শেখাও"), of("Teach me to use git", "git ব্যবহার করা শেখাও"), of("Show me how a program is installed, I will do it myself", "একটা প্রোগ্রাম কীভাবে ইনস্টল করে দেখাও, আমি নিজে করব"), of("What is an AI model? Explain it so that a child understands", "AI মডেল জিনিসটা কী? ছোট বাচ্চাও বুঝবে এমন করে বোঝাও")];
    const head = (name, about) => h("header", null, h(".", null, h("h1", null, name), h("p", null, about)));
    /** A new chat in which he is taught. */
    const ask_ = (text) => { fresh(); if (level === "do") (level = "child"), chips(); send(text); };
    function learn() {
      const seek = h("input", { id: "learn-find", dir: "auto", placeholder: of("What do you want to learn? For example Python, Photoshop, how the internet works", "কী শিখতে চাও? যেমন Python, Photoshop, ইন্টারনেট কীভাবে চলে"), "aria-label": of("What do you want to learn?", "কী শিখতে চাও?") });
      const form = h("form.seek", { onsubmit: (event) => { event.preventDefault(); if (seek.value.trim()) ask_(of(`Teach me ${seek.value.trim()} from the very beginning`, `আমাকে ${seek.value.trim()} একদম শুরু থেকে শেখাও`)); } }, icon("learn"), seek, h("button.btn.pri.sm", null, of("Begin", "শুরু করি")));
      form.lastElementChild.type = "submit";
      const open_ = rows.filter((r) => r.lesson), KIND = [["can", of("You can this already", "তুমি এগুলো পারো")], ["stuck", of("Here you got stuck", "এখানে আটকেছিলে")], ["helps", of("This made it clear to you", "এভাবে বোঝালে তোমার সহজ লাগে")]];
      const forget = async (say_) => { const response = await post("/api/room", { do: "forget", value: say_ }).catch(() => null); response?.ok ? ((notes = (await response.json()).notes), learn()) : note(of("That did not work.", "হলো না।"), true); };
      const typed = seek_?.value, had = document.activeElement?.id === "learn-find";
      more.replaceChildren(head(of("Learn", "শেখা"), of("Jinn reads the manuals, makes a way of small steps, and looks whether you did each. In the end you can do it yourself.", "জিন ম্যানুয়াল পড়ে ছোট ছোট ধাপ বানায়, আর তুমি প্রতিটা ঠিকমতো করলে কি না দেখে। শেষে তুমি নিজেই পারবে।")), form,
        due > 0 && h("button.due_", { onclick: () => ask_(of("Quiz me on what I learned", "আমাকে ঝালাই করাও")) }, icon("refresh"), h("span", null, h("b", null, of("So that it stays in your head", "ভুলে যাওয়ার আগে ঝালাই")), h("small", null, of(`${due} small ${due === 1 ? "question" : "questions"} from what you have done`, `যা শিখেছ তা থেকে ${num(due)}টা ছোট প্রশ্ন`)))),
        ...(open_.length ? [h("h2", null, of("Your lessons", "তোমার পাঠ")), h(".lessons", null, ...open_.map((r) => h("button", { onclick: () => open(r.id) }, his("b", r.lesson.topic), h("u", { style: `--part:${r.lesson.done / r.lesson.of}` }), h("small", null, r.lesson.done === r.lesson.of ? of("All of it done", "সবটা শেষ") : of(`Go on at step ${r.lesson.done + 1} of ${r.lesson.of}`, `${num(r.lesson.of)}টার ${num(r.lesson.done + 1)} নম্বর ধাপ থেকে`)))))] : []),
        h("h2", null, next.length >= 3 ? of("What would help you next", "এরপর যা শিখলে তোমার কাজে লাগবে") : of("To begin with", "এখান থেকে শুরু করতে পারো")), h(".lessons.ideas", null, ...(next.length >= 3 ? next : START).map((text) => h("button", { onclick: () => ask_(text) }, his("b", text)))),
        ...(notes.length ? [h("h2", null, of("What Jinn noticed about you", "তোমাকে নিয়ে জিনের নোট")), h("p.tip_", null, of("Out of your lessons, so that the next one begins where you are. It stays on this computer.", "তোমার পাঠ থেকে নেওয়া, যাতে পরেরটা ঠিক তোমার জায়গা থেকে শুরু হয়। এই কম্পিউটারেই থাকে।")),
          ...KIND.flatMap(([kind, name]) => { const mine = notes.filter((n) => n.kind === kind); return mine.length ? [h("h3", null, name), h("ul.noted", null, ...mine.reverse().map((n) => h("li", null, his("span", n.say), round("close", of("Forget this", "এটা ভুলে যাও"), () => forget(n.say)))))] : []; })] : []));
      seek_ = seek; if (typed) seek.value = typed; if (had) seek.focus();
    }
    let seek_ = null;

    // ── What was made for him, and a project ──────────────────────────────
    async function made() {
      const told = await fetch("/api/desk").then((r) => r.json()).catch(() => null);
      if (where !== "made" || !told) return;
      let last = "";
      more.replaceChildren(head(of("Made for me", "যা বানিয়েছে"), of("Every file that Jinn made, changed or fetched for you, the newest first.", "জিন তোমার জন্য যত ফাইল বানিয়েছে, বদলেছে বা নামিয়েছে, নতুনগুলো আগে।")), ...(told.made.length ? told.made.flatMap((f) => { const group = GROUPS.find(([days]) => day(f.time) <= days)[1], first = group !== last; last = group; return [first && h("h2", null, group), file_(f)].filter(Boolean); }) : [h("p.none", null, of("Nothing yet. What Jinn makes for you will stand here.", "এখনো কিছু নেই। জিন যা বানাবে তা এখানে থাকবে।"))]));
    }
    function folder() {
      if (document.activeElement?.matches("#project-about")) return;
      const mine = rows.filter((r) => r.project === project), about = h("textarea", { id: "project-about", rows: "4", dir: "auto", maxlength: "4000", placeholder: of("What always holds in this project: what it is about, who it is for, how you want things done, where its files lie", "এই প্রজেক্টে সবসময় যা মানতে হবে: কী নিয়ে, কার জন্য, কীভাবে চাও, ফাইল কোথায়"), "aria-label": of("What always holds here", "এখানে সবসময় যা মানতে হবে") });
      about.value = projects[project]?.about || "", (about.onchange = async () => { const said = await act("", "set project", { name: project, about: about.value }); if (said) (projects = said.projects), note(of("Kept. It holds in every chat of this project.", "রেখেছি। এই প্রজেক্টের সব চ্যাটে মানব।")); });
      more.replaceChildren(h("header", null, h(".", null, his("h1", project), h("p", null, of("Chats that belong together. Jinn knows in each of them what stands here.", "একসাথে থাকা চ্যাট। এখানে যা লেখা, জিন এর প্রতিটা চ্যাটে সেটা জানে।"))), sure(of("Remove the project|Its chats stay. Press twice", "প্রজেক্ট সরাও|চ্যাটগুলো থাকবে। দুইবার চাপো"), of("Press again to remove it", "সরাতে আবার চাপো"), async () => { const said = await act("", "set project", { name: project, gone: true }); if (said) (projects = said.projects), await load(), go("home"); })),
        about, h(".two", null, pill("pri", of("New chat in this project", "এই প্রজেক্টে নতুন চ্যাট"), async () => { const name = project; fresh(); into = name; })), h("h2", null, of("Its chats", "এর চ্যাট")), ...(mine.length ? mine.map(row_) : [h("p.none", null, of("No chat yet.", "এখনো কোনো চ্যাট নেই।"))]));
    }
    let into = ""; // the next new chat belongs to this project

    // ── Plugins and connections ───────────────────────────────────────────
    let wanted = "";
    const change = async (name, do_, value) => {
      const response = await post("/api/addons", { name, do: do_, value }).catch(() => null), said = await response?.json().catch(() => null);
      if (!response?.ok) return note(said?.error || of("That did not work.", "হলো না।"), true), addons();
      addons(said);
    };
    const sure = (name, about, yes) => { // a second press, in the same place
      const key = round("trash", name, () => { if (key.dataset.sure) return yes(); (key.dataset.sure = "1"), key.classList.add("sure"), (key.dataset.tip = about), key.setAttribute("aria-label", about), setTimeout(() => (delete key.dataset.sure, key.classList.remove("sure")), 4000); });
      return key;
    };
    function line(one, what, body) {
      const turn = h("button.turn_", { role: "switch", "aria-checked": String(!one.off), "aria-label": one.title || one.repo, onclick: () => change(one.name, one.off ? "on" : "off") }, h("i.sw"));
      return h("article", { "data-off": String(Boolean(one.off)) }, h("header", null, h(".", null, his("h3", one.title || one.repo), his("p", one.about)), turn, sure(of("Remove|Press twice", "সরাও|দুইবার চাপো"), of("Press again to remove it", "সরাতে আবার চাপো"), () => change(one.name, "remove"))), h("small", null, what), body);
    }
    function keys(one) {
      if (!one.needs.length) return null;
      const fields = one.needs.map((n) => { const input = h("input", { type: "password", autocomplete: "off", spellcheck: "false", name: n.name, id: `need-${one.name}-${n.name}`.replace(/\W/g, "-"), placeholder: n.there ? of("It is there. Type to replace it", "দেওয়া আছে। বদলাতে চাইলে লেখো") : n.must ? of("Needed", "লাগবে") : of("Not needed", "না দিলেও চলে") }); return [h("label", { for: input.id }, his("b", n.say), n.about && his("small", n.about), input), input]; });
      const form = h("form.needs", { onsubmit: (event) => { event.preventDefault(); const value = Object.fromEntries(fields.map(([, i]) => [i.name, i.value]).filter(([, v]) => v.trim())); if (Object.keys(value).length) (key.disabled = true), (key.textContent = of("Trying it…", "চালিয়ে দেখছি…")), change(one.name, "put", value); } }, ...fields.map(([l]) => l));
      const key = h("button.btn.pri.sm", null, of("Save it and try", "রাখো আর চালিয়ে দেখো")); key.type = "submit";
      form.append(key, h("p", null, of("It stays on this computer. Jinn never shows it again and never sends it to a brain.", "এটা এই কম্পিউটারেই থাকে। জিন এটা আর কখনো দেখায় না, কোনো ব্রেইনকেও পাঠায় না।")));
      return form;
    }
    async function addons(told) {
      told ||= await fetch("/api/addons").then((r) => r.json()).catch(() => null);
      if (where !== "addons" || !told) return;
      const seek = h("input", { id: "addon-find", dir: "auto", placeholder: of("What should Jinn be able to do? For example GitHub, Notion, database", "জিন আর কী পারুক? যেমন GitHub, Notion, database"), "aria-label": of("Look for a plugin", "প্লাগইন খোঁজো") });
      const ask = h("form.seek", { onsubmit: (event) => { event.preventDefault(); if (seek.value.trim()) fresh(), send(of(`Find a plugin or a connection for ${seek.value.trim()}, and tell me what each would give me`, `${seek.value.trim()} এর জন্য প্লাগইন বা কানেকশন খোঁজো, আর কোনটা আমার কী কাজে লাগবে বুঝিয়ে বলো`)); } }, icon("find"), seek, h("button.btn.pri.sm", null, of("Look for it", "খোঁজো")));
      ask.lastElementChild.type = "submit";
      const tools = (all, sign) => all.length ? h("details", null, h("summary", null, sign), h("ul", null, ...all.map((t) => h("li", null, his("b", t.name), his("span", ` ${t.about}`))))) : null;
      more.replaceChildren(head(of("Plugins and connections", "প্লাগইন আর কানেকশন"), of("A connection gives Jinn the tools of another service. A plugin teaches it how a kind of work is done well.", "কানেকশন দিলে জিন অন্য সার্ভিসের কাজও করতে পারে। প্লাগইন জিনকে শেখায় কোনো একটা কাজ ভালোভাবে কীভাবে করে।")), ask,
        h("h2", null, of("Connections", "কানেকশন")), ...(told.links.length ? told.links.map((o) => line(o, o.tools.length ? of(`${o.tools.length} tools. ${o.tools.filter((t) => t.looks).length} only look; the others ask you each time`, `${num(o.tools.length)}টা কাজ পারে। ${num(o.tools.filter((t) => t.looks).length)}টা শুধু দেখে, বাকিগুলো প্রতিবার তোমাকে জিজ্ঞেস করে`) : o.needs.some((n) => n.must && !n.there) ? of("Waits for what it needs", "যা লাগবে তার অপেক্ষায় আছে") : of("Not started yet", "এখনো চালু হয়নি"), h(".", null, keys(o), tools(o.tools, of("What it can do", "কী কী পারে")), his("code", o.where)))) : [h("p.none", null, of("Nothing is connected yet. Look for something above.", "এখনো কিছু জোড়া হয়নি। ওপরে খুঁজে দেখো।"))]),
        h("h2", null, of("Plugins", "প্লাগইন")), ...(told.plugins.length ? told.plugins.map((p) => line(p, of(`${p.skills.length} pages of know-how`, `${num(p.skills.length)}টা শেখার পাতা`), tools(p.skills, of("What it teaches Jinn", "জিনকে যা শেখায়")))) : [h("p.none", null, of("No plugin yet.", "এখনো কোনো প্লাগইন নেই।"))]));
      if (wanted) more.querySelector(`[id^="need-${wanted.replace(/\W/g, "-")}"]`)?.focus(), (wanted = "");
    }

    // ── On the right: how far it is, what came of it, what it used; the way of a lesson; Edith's changes; or one thing looked at closely ──
    const section = (name, more_, ...body) => h("details.sect", { open: "" }, h("summary", null, h("span", null, name), more_ && h("em", null, more_)), ...body.filter(Boolean));
    function drawWay() {
      if (peek) return;
      const steps = task?.plan?.length ? task.plan.map((p) => ({ name: p.step, about: p.state === "done" ? p.proof || "" : "", is: { done: "done", now: "now", failed: "bad" }[p.state] || "later" })) : task && task.steps.length > 1 ? task.steps : null;
      const made__ = task?.files || [], used = task?.used || new Map(), code = withHer() && work && where === "chat" && edithHere() ? work : null;
      const there = where === "chat" && Boolean(lesson || steps || made__.length || code);
      way.hidden = wayKey.hidden = !there, page.classList.toggle("lessoned", there), page.classList.toggle("coding", Boolean(there && code?.changes?.length));
      if (!there) return;
      way.replaceChildren(...[lesson && wayOf(), code && codeOf(code), !lesson && steps && progress(steps), made__.length && section(of("Made", "তৈরি হয়েছে"), num(made__.length), h(".outs", null, ...made__.map((c) => h("button", { onclick: () => look(c) }, icon(sign_(c)), h("span", null, his("b", c.title || c.name), his("small", c.folder || c.kind)))))),
        !lesson && used.size > 0 && section(of("Used", "যা ব্যবহার করেছি"), "", h("ul.used", null, ...[...used].slice(0, 12).map(([name, n]) => h("li", null, h("span", null, name), n > 1 && h("small", null, `×${num(n)}`)))))].filter(Boolean));
    }
    const sign_ = (c) => (c.kind === "folder" ? "folder" : /^(?:png|jpe?g|webp|gif|svg|bmp|avif|heic)$/.test(c.kind) ? "picture" : /^(?:html?|js|py|ts|css|json|sh)$/.test(c.kind) ? "code" : "page");
    function progress(steps) {
      const done = steps.filter((s) => s.is === "done").length, busy = main.busy() === `room-${id}`;
      return section(of("Progress", "অগ্রগতি"), busy ? of(`${done} of ${steps.length}`, `${num(steps.length)}টার ${num(done)}টা`) : of("Finished", "শেষ"), h("ol", { style: `--done:${steps.length > 1 ? Math.max(0, (done - 0.5) / (steps.length - 1)) : 0}` }, ...steps.map((s) => h("li", { "data-is": !busy && s.is === "now" ? "later" : s.is }, h(".step_", null, h("i", null, s.is === "done" ? "✓" : s.is === "bad" ? "!" : ""), h("span", null, h("b", null, s.name), s.about && his("small", s.about)))))));
    }
    function wayOf() {
      const done = lesson.steps.filter((s) => s.done).length, all = lesson.steps.length;
      return h(".lesson_", null, his("h3", lesson.topic), his("p.goal_", lesson.goal),
        h("ol", { style: `--done:${all > 1 ? Math.max(0, Math.min(1, (lesson.steps.findLastIndex((s) => s.done) + 0.5) / (all - 1))) : 0}` }, ...lesson.steps.map((s, i) => h("li", { "data-is": s.done ? "done" : i === lesson.at ? "now" : "later" }, h("button.step_", { "aria-current": i === lesson.at ? "step" : "false", onclick: () => send(of(`Go to step ${i + 1}`, `${num(i + 1)} নম্বর ধাপে যাই`)) }, h("i", null, s.done ? "✓" : num(i + 1)), his("span", s.title))))),
        h("p.count", { role: "status" }, done === all ? of("You did all of it.", "সবগুলো করে ফেলেছ।") : of(`${done} of ${all} done`, `${num(all)}টার ${num(done)}টা হয়েছে`)),
        h(".two", null, lesson.at < all && pill("pri.sm", of("I did it, look", "করেছি, দেখো"), () => send(of("I did it. Check it.", "করেছি, দেখো ঠিক হয়েছে কি না।"))), pill("ghost.sm", of("Put it away", "পাঠ সরাও"), () => send(of("Put this lesson away", "এই পাঠটা সরিয়ে রাখো")))),
        ...(lesson.pages?.length ? [h("details", null, h("summary", null, of("Where it is from", "কোথা থেকে নেওয়া")), ...lesson.pages.map((url) => his("a", new URL(url).hostname.replace(/^www\./, ""), { href: url, target: "_blank", rel: "noreferrer" })))] : []));
    }
    /** What Jinn does now, step by step; and what it made or found, as cards in the answer itself. */
    const MAKES = /write|make|create|edit|build|draw|save|convert|program|page|sheet|chart|picture|download|report|unpack|rename|trash|study|tool/;
    function step(event, reply) {
      if (!on || !task) return;
      if (event.type === "tool") task.steps.push({ id: event.id, name: event.label, tool: event.name, is: "now", about: "" });
      else {
        const one = task.steps.find((s) => s.id === event.id);
        if (one) (one.is = event.ok ? "done" : "bad"), (one.about = event.title && event.title !== one.name ? event.title.slice(0, 90) : ""), task.used.set(one.name, (task.used.get(one.name) || 0) + 1);
        if (event.cards?.length) {
          if (one && event.ok && MAKES.test(one.tool)) for (const c of event.cards.slice(0, 12)) if (c.kind !== "folder" && !task.files.some((f) => f.path === c.path)) task.files.push(c);
          if (kind !== "work" || one && MAKES.test(one.tool)) reply?.steps.append(h(".files_", null, ...event.cards.slice(0, 8).map((c) => h("button", { onclick: () => (c.kind === "folder" ? card(c) : look(c)) }, icon(sign_(c)), h("span", null, his("b", c.title || c.name), his("small", c.folder || c.kind || ""))))));
        }
      }
      drawWay();
    }
    /** The plan of a whole task, as it goes on. */
    function plan(event) { if (!on || !task) return false; (task.plan = event.plan), drawWay(); return where === "chat"; }

    // ── One thing looked at closely, beside the chat ──
    async function look(c) {
      peek = c, page.classList.add("peeking"), (way.hidden = false);
      const from = `/api/file?session=${encodeURIComponent(main.session())}&n=${c.n}`, body = h(".look_", null, h("p.none", null, of("Opening…", "খুলছি…")));
      way.replaceChildren(h("header.peek_", null, h("span", null, his("b", c.title || c.name), his("small", [c.folder, c.size].filter(Boolean).join(" · "))), round("whole", of("Larger or smaller", "বড় বা ছোট"), () => page.classList.toggle("peekwide")), ...(c.src ? [] : [round("next", of("Open it in its own program", "নিজের প্রোগ্রামে খোলো"), () => post("/api/file", { session: main.session(), n: c.n, do: "open" }).catch(() => {})), round("folder", of("Show its folder", "ফোল্ডারটা দেখাও"), () => post("/api/file", { session: main.session(), n: c.n, do: "folder" }).catch(() => {}))]), round("close", of("Close", "বন্ধ করো"), () => unlook())), body);
      const put = (...nodes) => peek === c && body.replaceChildren(...nodes), gone = () => put(h("p.none", null, of("This kind cannot be shown here. Open it in its own program.", "এই ধরনের ফাইল এখানে দেখানো যায় না। নিজের প্রোগ্রামে খোলো।")));
      if (/^html?$/.test(c.kind)) return put(h("iframe", { src: c.src || `${from}&large=1`, title: c.name, sandbox: "allow-scripts" }));
      if (/^(?:mp4|webm|mov|mkv|m4v)$/.test(c.kind)) return put(h("video", { src: `${from}&large=1`, controls: "" }));
      if (/^(?:mp3|wav|ogg|m4a|flac|opus)$/.test(c.kind)) return put(h("audio", { src: `${from}&large=1`, controls: "" }));
      if (c.face === "picture") {
        const many = c.kind === "pdf" ? Math.min(40, Number(await fetch(`${from}&count=1`).then((r) => r.text()).catch(() => 1)) || 1) : 1;
        return put(...Array.from({ length: many }, (_, i) => h("img", { src: `${from}&large=1&page=${i + 1}`, alt: "", loading: i > 1 ? "lazy" : "eager", onerror: (event) => (event.target.remove(), i || gone()) })));
      }
      const response = await fetch(`${from}&large=1&page=1`).catch(() => null);
      if (!response?.ok || !/text/.test(response.headers.get("Content-Type") || "")) return gone();
      const text = await response.text();
      if (/^(?:md|markdown)$/.test(c.kind)) put(his("div.said", "", {})), body.firstChild.replaceChildren(...written(text));
      else if (/^(?:csv|tsv)$/.test(c.kind)) { const cut = c.kind === "tsv" ? "\t" : ",", cells = text.split("\n").filter(Boolean).slice(0, 300).map((l) => l.match(new RegExp(`("(?:[^"]|"")*"|[^${cut}]*)(?:${cut}|$)`, "g"))?.slice(0, -1).map((x) => x.replace(new RegExp(`${cut}$`), "").replace(/^"|"$/g, "").replaceAll('""', '"')) || [l]); put(h("table", null, ...cells.map((r, i) => h("tr", null, ...r.map((x) => his(i ? "td" : "th", x)))))); }
      else put(his("pre", text));
    }
    function unlook() { if (!peek) return; peek = null, page.classList.remove("peeking", "peekwide"), (way.hidden = true), way.replaceChildren(), drawWay(); }

    // ── Edith beside the chat: what she does, and every change before it is in his project ──
    const left_ = new Set();
    /** Is what she does the work of this chat? With a project: hers there. Without one: what was begun since he asked. */
    const withHer = () => kind === "code" || Boolean(task?.hers);
    const edithHere = () => Boolean(work && (kind === "code" && root ? work.path === root : task && work.began >= task.began));
    const press = async (what, more_ = {}) => { const response = await post("/api/coder", { do: what, ...more_ }).catch(() => null), told = await response?.json().catch(() => null); if (told?.error) note(told.error, true); watch(); };
    function codeOf(w) {
      const list_ = w.mode === "do" ? w.changes || [] : [], plus = list_.reduce((n, c) => n + c.plus, 0), minus = list_.reduce((n, c) => n + c.minus, 0), over = !["working", "in"].includes(w.state);
      return h(".edith", null, w.plan?.length > 0 && section(of("Plan", "প্ল্যান"), "", h("ol", { style: "--done:0" }, ...w.plan.map((p) => h("li", { "data-is": p.done ? "done" : "later" }, h(".step_", null, h("i", null, p.done ? "✓" : ""), his("span", p.step)))))),
        section(of("Changes", "যা বদলেছে"), list_.length ? h("span", null, h("i.plus", null, `+${num(plus)}`), " ", h("i.minus", null, `−${num(minus)}`)) : "",
          list_.length ? h(".diffs", null, ...list_.map((c) => h("details", { open: list_.length < 4 && c.plus + c.minus < 120 ? "" : undefined, "data-off": String(left_.has(c.path)) }, h("summary", null, over && h("input", { type: "checkbox", "aria-label": of(`Take ${c.path}`, `${c.path} নাও`), onclick: (event) => { event.stopPropagation(); left_.has(c.path) ? left_.delete(c.path) : left_.add(c.path); drawWay(); }, ...(left_.has(c.path) ? {} : { checked: "" }) }), his("b", c.path), h("i.plus", null, `+${num(c.plus)}`), h("i.minus", null, `−${num(c.minus)}`)),
            ...c.pieces.map((p) => h("pre", null, ...p.lines.map((l) => h(`span${l[0] === "+" ? ".in" : l[0] === "-" ? ".out" : ""}`, null, l || " "))))))) : h("p.none", null, w.state === "working" ? of("They come here when she is finished. Your project is untouched.", "শেষ হলে এখানে আসবে। তোমার প্রজেক্ট অক্ষত আছে।") : of("Nothing was changed.", "কিছু বদলায়নি।"))),
        w.after && section(of("Tests", "পরীক্ষা"), "", his("p.goal_", w.after)),
        h(".two", null, w.state === "working" && pill("sec.sm", of("Stop", "থামাও"), () => press("stop")), over && list_.length > 0 && pill("pri.sm", left_.size ? of("Put in what is ticked", "টিক দেওয়াগুলো বসাও") : of("Put it in", "প্রজেক্টে বসাও"), () => press("apply", { leave: [...left_], without: {} })), over && list_.length > 0 && pill("ghost.sm", of("Throw away", "ফেলে দাও"), () => press("discard")), w.undo && pill("ghost.sm", of("Take it back", "ফিরিয়ে নাও"), () => press("undo"))));
    }
    const seeIt = (name) => look({ name, kind: "html", folder: work.state === "in" ? work.project : of(`${work.project}, not in your project yet`, `${work.project}, এখনো প্রজেক্টে বসেনি`), src: `/api/coder/page?work=${encodeURIComponent(work.id)}&path=${encodeURIComponent(name)}` }); // the page of his project itself, beside the chat
    /** As long as this page is open he sees every step of hers, also below the last words of the chat. */
    async function watch() {
      clearTimeout(workTimer);
      if (!on || !withHer() || where !== "chat") return;
      const told = await fetch("/api/coder").then((r) => r.json()).catch(() => null), was = work?.id;
      if (told) (work = told.work ? { ...told.work, undo: told.undo && told.work.state === "in" } : null);
      if (was !== work?.id) left_.clear();
      if (!withHer() || where !== "chat") return;
      const mine = edithHere(), STATE = { working: of("Edith works", "Edith কাজ করছে"), asks: of("Edith asks", "Edith জিজ্ঞেস করছে"), done: of("Edith is finished. Look at the changes at the right", "Edith শেষ করেছে। ডান পাশে বদলগুলো দেখো"), failed: of("Edith did not get there", "Edith পারেনি"), stopped: of("Stopped", "থামানো হয়েছে"), in: of("It is in your project", "প্রজেক্টে বসানো হয়েছে") };
      chat.querySelector(".edith_")?.remove();
      if (mine && turns) {
        const near = chat.scrollHeight - chat.scrollTop - chat.clientHeight < 140, face = (work.changes || []).map((c) => c.path).find((p) => /\.html?$/.test(p)) || (work.front || ""), log = (work.log || []).slice(work.state === "working" ? -4 : -1), n = (work.changes || []).length;
        chat.append(h(".edith_", { "data-is": work.state }, h("b", null, STATE[work.state] || work.state), work.state === "working" ? h("ul", null, !log.length && h("li", null, of("Reads the project first…", "আগে প্রজেক্টটা পড়ছে…")), ...log.map((l) => h("li", null, h("span", null, l.what), his("code", String(l.detail || "").split("\n")[0].slice(0, 110))))) : work.question && work.state === "asks" ? his("p", work.question) : work.said && h(".words_", { dir: "auto" }, ...written(work.said)),
          n > 0 && h("small", null, of(`${n} ${n === 1 ? "file" : "files"} changed`, `${num(n)}টা ফাইল বদলেছে`)), work.state !== "working" && h(".sees_", null, face && h("button.see_", { onclick: () => seeIt(face) }, icon("globe"), of(`Look at ${face}`, `${face} দেখো`)), n > 0 && work.mode === "do" && work.state !== "in" && h("button.see_.in_", { onclick: () => press("apply", { leave: [...left_], without: {} }) }, h("i", null, "✓"), left_.size ? of("Put in what is ticked", "টিক দেওয়াগুলো বসাও") : of("Put it in my project", "আমার প্রজেক্টে বসাও")))));
        if (near) chat.scrollTop = chat.scrollHeight;
      }
      drawWay(), (workTimer = setTimeout(watch, work?.state === "working" ? 1200 : 5000));
    }

    // ── Going from page to page ───────────────────────────────────────────
    const PAGES = ["home", "chat", "learn", "addons", "made", "project"], SHEETS = ["learn", "addons", "made", "project"];
    /** One of the pages here, or one of the large rooms beside the rail. */
    /** Chat, Work or Code: the rail, the list and the first page change with it. */
    function turn(to, stay = false) {
      kind = to, keep("jinn.kind", to), page.setAttribute("data-kind", to);
      rail.querySelectorAll(".kinds button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.kind === to)));
      nav.querySelectorAll("button").forEach((b) => (b.hidden = !b.dataset.on.includes(to)));
      rail.querySelector(".new_ span").textContent = NEW[to];
      if (!stay) fresh(), draw(), chips();
    }
    function go(to) {
      if (!on) return enter("", "", to);
      unlook();
      const was = where, own = PAGES.includes(to);
      where = own ? to : "view";
      page.classList.toggle("room", own), page.classList.toggle("home", to === "home"), page.classList.toggle("sheeted", SHEETS.includes(to)), (node.hidden = !own), (home.hidden = to !== "home"), (more.hidden = !SHEETS.includes(to)), hint();
      nav.querySelectorAll("button").forEach((b) => b.setAttribute("aria-current", String(b.dataset.to === to)));
      if (own && was === "view" || own) night(to !== "home"), changed(own);
      else night(false);
      if (to === "home") blank(), greet(), focus();
      else if (to === "learn") more.scrollTop = 0, learn(), load();
      else if (to === "addons") more.replaceChildren(), addons();
      else if (to === "made") more.replaceChildren(), made();
      else if (to === "project") (more.scrollTop = 0), folder();
      else if (to === "chat") focus(), watch();
      else if (to !== "orb") visit(to, false, true);
      drawWay(), draw();
    }
    const newId = () => crypto.randomUUID();
    function park() { if (id && main.busy() === `room-${id}`) parked.set(id, [...chat.childNodes]); }
    function show(id_, told, nodes) {
      (id = id_), (lesson = told?.lesson || null), (turns = nodes?.length ? 1 : told?.turns.length || 0), nodes || (task = null), (work = null);
      if (told?.turns.length) (root = told.root || ""), (told.kind || "chat") !== kind && turn(told.kind || "chat", true);
      level = LEVELS.includes(told?.level) ? told.level : "do", chips();
      main.session(`room-${id}`), post("/api/room", { id, do: "here" }).catch(() => {});
      title.textContent = told?.title || "";
      chat.replaceChildren(...(nodes || (told?.turns || []).flatMap((t) => past({ question: t.he, answer: t.jinn, time: t.time, brain: t.here ? "" : "nvidia", id: t.id }))));
      chat.scrollTop = chat.scrollHeight, drawWay(), draw(), (mends = false), nexts();
    }
    /** A chat that has not begun yet: what he writes now is its first word. */
    function blank() { if (!turns && id) return; park(), show(newId(), null); }
    function fresh() { if (!on) return enter("", "", "home"); (into = ""), park(), show(newId(), null), go("home"); }
    async function open(id_) {
      if (id_ !== id || !turns) {
        const told = await fetch(`/api/room?id=${id_}`).then((r) => r.json()).catch(() => null);
        if (!told) return note(of("This chat is not there any more.", "এই চ্যাটটা আর নেই।"), true), load();
        park();
        const nodes = main.busy() === `room-${id_}` && parked.get(id_);
        parked.delete(id_), show(id_, told, nodes || null);
      }
      go("chat"), (chat.scrollTop = chat.scrollHeight);
    }
    async function enter(id_ = "", first = "", to = "") {
      if (!on) {
        on = true, (talking_ = page.classList.contains("talking")), page.classList.remove("talking");
        outside = { nodes: [...chat.childNodes], session: main.session(), at: chat.scrollTop };
        page.classList.add("desk"), page.classList.toggle("slim", recall("jinn.slim", "") === "1"), (rail.hidden = false), keep("jinn.desk", "1"), (id = ""), (turns = 0), chat.replaceChildren(), turn(["chat", "work", "code"].includes(recall("jinn.kind", "")) ? recall("jinn.kind", "") : "chat", true), blank(), load();
      }
      if (id_) await open(id_); else go(to || "home");
      if (first) send(first);
    }
    function leave() {
      if (!on) return;
      park(), (on = false), keep("jinn.desk", "");
      main.session(outside.session), chat.replaceChildren(...outside.nodes), (chat.scrollTop = outside.at), post("/api/room", { do: "main", id: outside.session }).catch(() => {});
      unlook(), clearTimeout(workTimer), page.classList.remove("desk", "room", "home", "sheeted", "lessoned", "coding", "noway", "slim"), (rail.hidden = node.hidden = true), page.classList.toggle("talking", talking_), (outside = null), night(false), changed(false);
    }

    // ── After an answer ───────────────────────────────────────────────────
    const NEXT = [[of("Simpler", "আরও সহজ করে"), of("Explain it once more, simpler, with another picture", "আরও সহজ করে, অন্য একটা উদাহরণ দিয়ে আবার বোঝাও")], [of("One more example", "আরেকটা উদাহরণ"), of("Give me one more example", "আরেকটা উদাহরণ দাও")], [of("I want to do it myself", "আমি নিজে করব"), of("I want to do it myself. Tell me the first step, and wait until I did it", "আমি নিজে করব। প্রথম ধাপটা বলো, আর আমি করা পর্যন্ত অপেক্ষা করো")], [of("Ask me", "আমাকে প্রশ্ন করো"), of("Ask me something to see whether I understood it", "আমি বুঝেছি কি না দেখতে আমাকে একটা প্রশ্ন করো")]];
    const DID = [[of("Teach me how you did that", "এটা কীভাবে করলে শেখাও"), of("Teach me how you did that", "এইমাত্র যা করলে সেটা শেখাও")]];
    const MENDS = [[of("Do it for me", "তুমিই করে দাও"), of("Do it for me", "তুমিই করে দাও")], [of("It is still there", "এখনো হয়নি"), of("It still does not work", "এখনো হয়নি")], [of("It works now", "ঠিক হয়েছে"), of("It works now", "ঠিক হয়েছে")], NEXT[0]];
    let mends = false;
    function nexts() { // also after a chat is opened again
      chat.querySelectorAll(".nexts").forEach((n) => n.remove());
      const last = chat.lastElementChild, all = mends ? MENDS : level !== "do" ? NEXT : task?.steps.some((s) => s.is === "done") ? DID : [];
      if (on && turns && all.length && !main.busy() && last?.matches(".message:not(.you, .trouble)")) last.append(h(".nexts", null, ...all.map(([name, text]) => h("button", { onclick: () => send(text) }, name))));
    }
    let again = 0;
    /** An answer has ended: its title may have come, a lesson may have gone on. */
    async function answered(session, text, foot, mended = false) {
      mends = mended;
      const mine = session.slice(5), did = foot?.closest(".message")?.querySelector(".steps");
      if (!session.startsWith("room-")) return;
      const count_ = did ? did.querySelectorAll(":scope > .step").length : 0;
      if (count_ > 2) { // the way is put together to one line; who wants to see it opens it
        const all = [...did.childNodes].filter((n) => !n.matches?.(".files_")), bad = did.querySelectorAll(":scope > .step > .st.no").length;
        did.prepend(h("details.all_", null, h("summary", null, of(`Done in ${count_} steps${bad ? `, ${bad} of them by another way` : ""}`, `${num(count_)}টা ধাপে করেছি${bad ? `, ${num(bad)}টায় অন্য পথ নিতে হয়েছে` : ""}`)), ...all));
      }
      if (foot && text) foot.append(round("speaker", of("Read it to me", "পড়ে শোনাও"), () => say(text)));
      if (!on) return;
      if (mine !== id) return parked.delete(mine), load();
      setTimeout(nexts, 60);
      if (into) { const name = into; into = ""; await act(mine, "project", name); }
      const see = async () => { const told = await fetch(`/api/room?id=${mine}`).then((r) => r.json()).catch(() => null); if (told && on && mine === id) (title.textContent = told.title), (lesson = told.lesson), LEVELS.includes(told.level) && told.level !== level && ((level = told.level), chips()), drawWay(); return load(); };
      await see(), clearTimeout(again), (again = setTimeout(see, 5000));
      if (task && where === "chat" && mine === id) { // what was made for him in these minutes, whatever tool made it
        const told = await fetch("/api/desk").then((r) => r.json()).catch(() => null);
        for (const f of (told?.made || []).filter((m) => m.time > task.began && !m.dir && !task.files.some((x) => x.path === m.path)).slice(0, 8).reverse()) {
          const response = await post("/api/file", { session, do: "card", path: f.path }).catch(() => null), one = response?.ok && (await response.json()).card;
          if (one) task.files.push(one);
        }
        drawWay();
      }
      const best = task?.files.findLast((f) => /^(?:html?|md|pdf|png|jpe?g|svg|webp|csv)$/.test(f.kind)); // what was made is looked at, not only named
      if (best && !peek && where === "chat" && innerWidth > 1240 && kind !== "code") look(best);
      if (where === "view" && text.length > 420) go("chat"); // a long answer needs a page
    }
    /** His last question, written anew: what came after it makes room, and the new one goes out. */
    async function rewrite(message, text) {
      const own = [...chat.querySelectorAll(".message.you")], n = own.indexOf(message), told = await fetch(`/api/room?id=${id}`).then((r) => r.json()).catch(() => null), turn = told?.turns[told.turns.length - (own.length - n)];
      if (!turn || !(await act(id, "cut", turn.id))) return;
      for (let node_ = message, after; node_; node_ = after) (after = node_.nextSibling), node_.remove();
      send(text);
    }
    function pencil(message, text) {
      const said = message.querySelector(".said");
      message.append(h("span.redo", null, round("pen", of("Change it and ask again", "বদলে আবার জিজ্ঞেস করো"), () => {
        const field_ = h("textarea", { rows: String(Math.min(10, text.split("\n").length + 1)), dir: "auto", "aria-label": of("Your question", "তোমার প্রশ্ন") }), go_ = () => field_.value.trim() && rewrite(message, field_.value.trim());
        field_.value = text, (field_.onkeydown = (event) => { event.stopPropagation(); if (event.key === "Enter" && !event.shiftKey) event.preventDefault(), go_(); else if (event.key === "Escape") form.replaceWith(said); });
        const form = h(".anew", null, field_, h(".two", null, pill("sec.sm", of("Leave it", "থাক"), () => form.replaceWith(said)), pill("pri.sm", of("Ask again", "আবার জিজ্ঞেস করো"), go_)));
        said.replaceWith(form), field_.focus();
      }), round("refresh", of("Answer it once more", "আবার উত্তর দাও"), () => rewrite(message, text))));
    }
    const chats = () => rows.map((r) => ({ sign: "talk", name: r.title, his: true, more: "", kind: of("Chat", "চ্যাট"), go: () => (on ? open(r.id) : enter(r.id)) }));

    /** He has sent something: the chat is there from now on. */
    function began(text) {
      if (!on) return;
      turns ||= 1, (task = { wish: text, steps: [], files: [], used: new Map(), plan: null, began: Date.now() / 1000 }), unlook(), chat.querySelectorAll(".nexts").forEach((n) => n.remove());
      if (!title.textContent) title.textContent = text.slice(0, 60);
      if (where !== "view" && where !== "chat") go("chat"); else drawWay(), watch();
    }
    addEventListener("keydown", (event) => { if (on && event.ctrlKey && !event.altKey && !event.shiftKey && (event.code === "KeyB" || event.code === "Slash")) return event.preventDefault(), event.stopPropagation(), event.code === "Slash" ? shortcuts() : rail.querySelector("header button").click(); if (on && event.ctrlKey && !event.altKey && (event.code === "KeyN" && !event.shiftKey || event.code === "KeyO" && event.shiftKey)) event.preventDefault(), event.stopPropagation(), fresh(); }, { capture: true });
    chips();
    /** A file that a tool lays before him: beside the chat, not over it. Folders keep their own room. */
    const showHere = (c) => (on && where === "chat" && c && typeof c === "object" && c.kind !== "folder" && c.n !== undefined ? (setTimeout(() => look(c), 300), true) : false);
    return { plan, look, unlook, turn, show: showHere, code: () => (on && where === "chat" ? (task && (task.hers = true), watch(), true) : false), get kind() { return kind; }, get root() { return root; }, get peek() { return Boolean(peek); }, get lies() { return peek && !peek.src ? { kind: "file", key: "file", name: peek.name, place: [peek.folder, peek.name].filter(Boolean).join("/") } : null; }, pencil, chats, get hinted() { return hinted; }, enter, leave, open, fresh, began, answered, step, go, chips, needs: (name) => ((wanted = name), go("addons")), get on() { return on; }, get id() { return id; }, get level() { return level; }, get where() { return where; } };
  };
})();
