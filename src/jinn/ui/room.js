/* The learning room: long talks in writing, each with a thread of its own, and lessons with their way beside them.

   1 Jan 2027, Saif: “a place inside Jinn as you have it, used in the same way: and there it teaches me, so that a small child would
   understand it.” It is the same talk, the same bar and the same tools as everywhere in Jinn; the room only gives them width, a list
   of the talks on the left, and on the right the steps of the lesson that is open. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const LEVELS = ["child", "plain", "deep"];
  window.jinn.makeRoom = ({ h, icon, round, pill, post, note, chat, page, past, send, stop, say, terminal, focus, changed, main, keep, recall }) => {
    const of = (en, bn) => window.jinn.tongue?.of(en, bn) ?? en, num = (n) => window.jinn.tongue?.num(n) ?? String(n);
    let on = false, id = "", level = LEVELS.includes(recall("jinn.level", "")) ? recall("jinn.level", "") : "child", outside = null, lesson = null, rows = [], turns = 0, talking_ = false;
    const parked = new Map(); // a talk that is still being answered keeps its own page while he looks at another
    const day = (at) => Math.round((new Date().setHours(0, 0, 0, 0) - new Date(at * 1000).setHours(0, 0, 0, 0)) / 864e5);
    const GROUPS = [[0, of("Today", "আজ")], [1, of("Yesterday", "গতকাল")], [7, of("The last seven days", "গত সাত দিন")], [30, of("This month", "এই মাসে")], [1e9, of("Earlier", "আরও আগে")]];

    // ── The parts of the room ─────────────────────────────────────────────
    const find = h("input", { id: "room-find", dir: "auto", spellcheck: "false", autocomplete: "off", placeholder: of("Search the talks", "পুরনো কথায় খোঁজো"), "aria-label": of("Search the talks", "পুরনো কথায় খোঁজো") });
    const list = h(".talks_", { role: "list" }), undo = h(".undo", { role: "status", hidden: "" });
    const rail = h("nav.side_", { "aria-label": of("Talks", "কথাবার্তা") },
      h("button.back_", { onclick: () => leave() }, icon("back"), h("span", null, of("Back to Jinn", "জিনে ফেরো"))),
      h("button.new_", { onclick: () => fresh(), "data-tip": of("New talk|Ctrl Shift O", "নতুন কথা|Ctrl Shift O") }, icon("pen"), h("span", null, of("New talk", "নতুন কথা"))),
      h("label.find_", { for: "room-find" }, icon("find"), find), list, undo,
      h("button.more_", { onclick: () => sheet("addons") }, icon("bench"), h("span", null, of("Plugins and connections", "প্লাগইন আর কানেকশন"))),
      h("button.more_", { onclick: () => sheet("notes") }, icon("mind"), h("span", null, of("What Jinn noticed about me", "আমাকে নিয়ে জিনের নোট"))));
    const title = h("h2", { dir: "auto", "data-his": "" });
    const levels = h(".seg", { role: "radiogroup", "aria-label": of("How simply", "কত সহজ করে") }, ...[["child", of("Very simple", "একদম সহজ")], ["plain", of("Normal", "সাধারণ")], ["deep", of("In depth", "গভীরে")]].map(([k, name]) => h("button", { role: "radio", "data-level": k, "aria-checked": String(k === level), onclick: () => setLevel(k) }, name)));
    const wayKey = round("branch", of("The way of the lesson", "পাঠের ধাপগুলো"), () => page.classList.toggle("noway"));
    const top = h("header.top_", null, title, levels, round("terminal", of("Terminal|Try it here yourself", "টার্মিনাল|এখানে নিজে করে দেখো"), () => terminal()), wayKey);
    const way = h("aside.way_", { "aria-label": of("The lesson", "পাঠ"), hidden: "" });
    const more = h("section.sheet_", { hidden: "" });
    const START = [
      ["terminal", of("Teach me the terminal from the very beginning", "টার্মিনাল একদম শুরু থেকে শেখাও")],
      ["branch", of("Teach me to use git", "git ব্যবহার করা শেখাও")],
      ["load", of("Show me how a program is installed, I will do it myself", "একটা প্রোগ্রাম কীভাবে ইনস্টল করে দেখাও, আমি নিজে করব")],
      ["mind", of("What is an AI model? Explain it so that a child understands", "AI মডেল জিনিসটা কী? ছোট বাচ্চাও বুঝবে এমন করে বোঝাও")],
    ];
    const hello = h(".hello_", null, h("h1", null, of("What do you want to understand today?", "আজ কী বুঝতে চাও?")), h("p", null, of("Ask anything, small or large. I explain it with examples, and then you do it yourself.", "ছোট-বড় যা খুশি জিজ্ঞেস করো। উদাহরণ দিয়ে বোঝাব, তারপর তুমি নিজে করবে।")),
      h(".starts", null, ...START.map(([sign, text]) => h("button", { onclick: () => send(text) }, icon(sign), h("span", null, text)))));
    /** What would help him next, out of what he can, where he got stuck and what he works on; and what is due to be repeated. */
    function offer({ next, due }) {
      const sign = ["learn", "spark", "terminal", "mind"], cards = next.length >= 3 ? next.map((text, i) => [sign[i], text]) : START;
      hello.querySelector(".starts").replaceChildren(...(due ? [h("button.due", { onclick: () => send(of("Quiz me on what I learned", "আমাকে ঝালাই করাও")) }, icon("refresh"), h("span", null, of(`${due} small ${due === 1 ? "question" : "questions"} so that it stays in your head`, `ভুলে যাওয়ার আগে ঝালাই: ${num(due)}টা ছোট প্রশ্ন`)))] : []), ...cards.slice(0, 4).map(([s, text]) => h("button", { onclick: () => send(text) }, icon(s), h("span", { dir: "auto", "data-his": "" }, text))));
    }
    const node = h("section", { id: "room", "aria-label": of("Learning room", "শেখার ঘর"), hidden: "" }, rail, top, hello, way, more);
    page.insertBefore(node, document.getElementById("talk"));

    // ── Plugins and connections, and the notes of the teacher ─────────────
    let shown = "", wanted = "";
    const head = (name, about) => h("header", null, h(".", null, h("h1", null, name), h("p", null, about)), round("close", of("Close", "বন্ধ করো"), () => sheet("")));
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
      return h("article", { "data-off": String(Boolean(one.off)) }, h("header", null, h(".", null, h("h3", { "data-his": "" }, one.title || one.repo), h("p", { "data-his": "" }, one.about)), turn, sure(of("Remove|Press twice", "সরাও|দুইবার চাপো"), of("Press again to remove it", "সরাতে আবার চাপো"), () => change(one.name, "remove"))), h("small", null, what), body);
    }
    function keys(one) {
      if (!one.needs.length) return null;
      const fields = one.needs.map((n) => { const input = h("input", { type: "password", autocomplete: "off", spellcheck: "false", name: n.name, id: `need-${one.name}-${n.name}`.replace(/\W/g, "-"), placeholder: n.there ? of("It is there. Type to replace it", "দেওয়া আছে। বদলাতে চাইলে লেখো") : n.must ? of("Needed", "লাগবে") : of("Not needed", "না দিলেও চলে") }); return [h("label", { for: input.id }, h("b", { "data-his": "" }, n.say), n.about && h("small", { "data-his": "" }, n.about), input), input]; });
      const form = h("form.needs", { onsubmit: (event) => { event.preventDefault(); const value = Object.fromEntries(fields.map(([, i]) => [i.name, i.value]).filter(([, v]) => v.trim())); if (Object.keys(value).length) (go.disabled = true), (go.textContent = of("Trying it…", "চালিয়ে দেখছি…")), change(one.name, "put", value); } }, ...fields.map(([l]) => l));
      const go = h("button.btn.pri.sm", null, of("Save it and try", "রাখো আর চালিয়ে দেখো")); go.type = "submit";
      form.append(go, h("p", null, of("It stays on this computer. Jinn never shows it again and never sends it to a brain.", "এটা এই কম্পিউটারেই থাকে। জিন এটা আর কখনো দেখায় না, কোনো ব্রেইনকেও পাঠায় না।")));
      return form;
    }
    async function addons(told) {
      told ||= await fetch("/api/addons").then((r) => r.json()).catch(() => null);
      if (shown !== "addons" || !told) return;
      const seek = h("input", { id: "addon-find", dir: "auto", placeholder: of("What should Jinn be able to do? For example GitHub, Notion, database", "জিন আর কী পারুক? যেমন GitHub, Notion, database"), "aria-label": of("Look for a plugin", "প্লাগইন খোঁজো") });
      const ask = h("form.seek", { onsubmit: (event) => { event.preventDefault(); if (seek.value.trim()) sheet(""), send(of(`Find a plugin or a connection for ${seek.value.trim()}, and tell me what each would give me`, `${seek.value.trim()} এর জন্য প্লাগইন বা কানেকশন খোঁজো, আর কোনটা আমার কী কাজে লাগবে বুঝিয়ে বলো`)); } }, icon("find"), seek, h("button.btn.pri.sm", null, of("Look for it", "খোঁজো")));
      ask.lastElementChild.type = "submit";
      const tools = (rows, sign) => rows.length ? h("details", null, h("summary", null, sign), h("ul", null, ...rows.map((t) => h("li", null, h("b", { "data-his": "" }, t.name), h("span", { "data-his": "" }, ` ${t.about}`))))) : null;
      more.replaceChildren(head(of("Plugins and connections", "প্লাগইন আর কানেকশন"), of("A connection gives Jinn the tools of another service. A plugin teaches it how a kind of work is done well.", "কানেকশন দিলে জিন অন্য সার্ভিসের কাজও করতে পারে। প্লাগইন জিনকে শেখায় কোনো একটা কাজ ভালোভাবে কীভাবে করে।")), ask,
        h("h2", null, of("Connections", "কানেকশন")), ...(told.links.length ? told.links.map((o) => line(o, o.tools.length ? of(`${o.tools.length} tools. ${o.tools.filter((t) => t.looks).length} only look; the others ask you each time`, `${num(o.tools.length)}টা কাজ পারে। ${num(o.tools.filter((t) => t.looks).length)}টা শুধু দেখে, বাকিগুলো প্রতিবার তোমাকে জিজ্ঞেস করে`) : o.needs.some((n) => n.must && !n.there) ? of("Waits for what it needs", "যা লাগবে তার অপেক্ষায় আছে") : of("Not started yet", "এখনো চালু হয়নি"), h(".", null, keys(o), tools(o.tools, of("What it can do", "কী কী পারে")), h("code", { "data-his": "" }, o.where)))) : [h("p.none", null, of("Nothing is connected yet. Look for something above.", "এখনো কিছু জোড়া হয়নি। ওপরে খুঁজে দেখো।"))]),
        h("h2", null, of("Plugins", "প্লাগইন")), ...(told.plugins.length ? told.plugins.map((p) => line(p, of(`${p.skills.length} pages of know-how`, `${num(p.skills.length)}টা শেখার পাতা`), tools(p.skills, of("What it teaches Jinn", "জিনকে যা শেখায়")))) : [h("p.none", null, of("No plugin yet.", "এখনো কোনো প্লাগইন নেই।"))]));
      if (wanted) more.querySelector(`[id^="need-${wanted.replace(/\W/g, "-")}"]`)?.focus(), (wanted = "");
    }
    async function notes_(rows_) {
      rows_ ||= (await fetch("/api/room").then((r) => r.json()).catch(() => null))?.notes || [];
      if (shown !== "notes") return;
      const KIND = [["can", of("You can this already", "তুমি এগুলো পারো")], ["stuck", of("Here you got stuck", "এখানে আটকেছিলে")], ["helps", of("This made it clear to you", "এভাবে বোঝালে তোমার সহজ লাগে")]];
      const forget = async (say_) => { const response = await post("/api/room", { do: "forget", value: say_ }).catch(() => null); response?.ok ? notes_((await response.json()).notes) : note(of("That did not work.", "হলো না।"), true); };
      more.replaceChildren(head(of("What Jinn noticed about me", "আমাকে নিয়ে জিনের নোট"), of("Out of your lessons, so that the next one begins where you are. It stays on this computer.", "তোমার পাঠ থেকে নেওয়া, যাতে পরেরবার ঠিক তোমার জায়গা থেকে শুরু হয়। এই কম্পিউটারেই থাকে।")),
        ...(rows_.length ? KIND.flatMap(([kind, name]) => { const mine = rows_.filter((n) => n.kind === kind); return mine.length ? [h("h2", null, name), h("ul.noted", null, ...mine.reverse().map((n) => h("li", null, h("span", { dir: "auto", "data-his": "" }, n.say), round("close", of("Forget this", "এটা ভুলে যাও"), () => forget(n.say)))))] : []; }) : [h("p.none", null, of("Nothing yet. After a few answers in this room the first notes stand here.", "এখনো কিছু নেই। এই ঘরে কয়েকটা কথা হলেই এখানে প্রথম নোটগুলো আসবে।"))]));
    }
    function sheet(kind) {
      (shown = kind === shown ? "" : kind), (more.hidden = !shown), page.classList.toggle("sheeted", Boolean(shown));
      rail.querySelectorAll(".more_").forEach((b, i) => b.setAttribute("aria-pressed", String(shown === ["addons", "notes"][i])));
      if (shown === "addons") more.replaceChildren(), addons(); else if (shown === "notes") more.replaceChildren(), notes_(); else if (on) focus();
    }

    // ── The list ──────────────────────────────────────────────────────────
    async function load() {
      const told = await fetch(`/api/room?lang=${window.jinn.tongue?.now || "en"}&find=${encodeURIComponent(find.value.trim())}`).then((r) => r.json()).catch(() => null);
      if (told?.rows) (rows = told.rows), draw(), told.next && offer(told);
    }
    const act = async (id_, what, value) => {
      const response = await post("/api/room", { id: id_, do: what, value }).catch(() => null), said = await response?.json().catch(() => null);
      if (!response?.ok) return note(said?.error || of("That did not work.", "হলো না।"), true), null;
      return said;
    };
    function draw() {
      const nodes = [], seen = new Set();
      for (const one of rows) {
        const group = one.pinned ? of("Pinned", "ওপরে রাখা") : GROUPS.find(([days]) => day(one.time) <= days)[1];
        if (!seen.has(group)) seen.add(group), nodes.push(h("p.group", null, group));
        const open_ = h("button.open_", { "aria-current": String(one.id === id), onclick: () => open(one.id) }, h("span", { dir: "auto", "data-his": "" }, one.title), one.lesson && h("small", null, of(`Lesson, ${one.lesson.done} of ${one.lesson.of}`, `পাঠ, ${num(one.lesson.of)}টার ${num(one.lesson.done)}টা হয়েছে`)));
        const line = h(".talk_", { role: "listitem" }, open_, h("span.keys", null,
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
            if (one.id === id) fresh();
            undo.replaceChildren(h("span", null, of("Deleted.", "মুছলাম।")), pill("sec.sm", of("Bring it back", "ফিরিয়ে আনো"), async () => { undo.hidden = true; await act(one.id, "undelete"), load(); }));
            undo.hidden = false, clearTimeout(undo.timer), (undo.timer = setTimeout(() => (undo.hidden = true), 9000)), load();
          })));
        nodes.push(line);
      }
      if (!rows.length) nodes.push(h("p.none", null, find.value.trim() ? of("Nothing was said about that here.", "এখানে এটা নিয়ে কথা হয়নি।") : of("Your talks will stand here.", "তোমার কথাগুলো এখানে থাকবে।")));
      list.replaceChildren(...nodes);
    }
    let soon = 0;
    find.oninput = () => (clearTimeout(soon), (soon = setTimeout(load, 220)));
    find.onkeydown = (event) => { if (event.key === "Escape" && find.value) event.stopPropagation(), (find.value = ""), load(); };

    // ── The lesson beside the talk ────────────────────────────────────────
    function drawWay() {
      way.hidden = wayKey.hidden = !lesson, page.classList.toggle("lessoned", Boolean(lesson));
      if (!lesson) return;
      const done = lesson.steps.filter((s) => s.done).length, all = lesson.steps.length;
      way.replaceChildren(h("h3", { dir: "auto", "data-his": "" }, lesson.topic), h("p.goal_", { dir: "auto", "data-his": "" }, lesson.goal),
        h("ol", { style: `--done:${all > 1 ? Math.max(0, Math.min(1, (lesson.steps.findLastIndex((s) => s.done) + 0.5) / (all - 1))) : 0}` }, ...lesson.steps.map((s, i) => h("li", { "data-is": s.done ? "done" : i === lesson.at ? "now" : "later" }, h("button", { "aria-current": i === lesson.at ? "step" : "false", onclick: () => send(of(`Go to step ${i + 1}`, `${num(i + 1)} নম্বর ধাপে যাই`)) }, h("i", null, s.done ? "✓" : num(i + 1)), h("span", { dir: "auto", "data-his": "" }, s.title))))),
        h("p.count", { role: "status" }, done === all ? of("You did all of it.", "সবগুলো করে ফেলেছ।") : of(`${done} of ${all} done`, `${num(all)}টার ${num(done)}টা হয়েছে`)),
        h(".two", null, lesson.at < all && pill("pri.sm", of("I did it, look", "করেছি, দেখো"), () => send(of("I did it. Check it.", "করেছি, দেখো ঠিক হয়েছে কি না।"))), pill("ghost.sm", of("Put it away", "পাঠ সরাও"), () => send(of("Put this lesson away", "এই পাঠটা সরিয়ে রাখো")))),
        ...(lesson.pages?.length ? [h("details", null, h("summary", null, of("Where it is from", "কোথা থেকে নেওয়া")), ...lesson.pages.map((url) => h("a", { href: url, target: "_blank", rel: "noreferrer", "data-his": "" }, new URL(url).hostname.replace(/^www\./, ""))))] : []));
    }
    function setLevel(k) {
      level = k, keep("jinn.level", k);
      levels.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.level === k)));
      if (turns) act(id, "level", k);
    }

    // ── Going from talk to talk ───────────────────────────────────────────
    const newId = () => crypto.randomUUID();
    const empty = () => (page.classList.toggle("fresh", !turns), (hello.hidden = Boolean(turns)), (chat.inert = !turns));
    function park() { if (main.busy()) parked.set(id, [...chat.childNodes]); }
    function show(id_, told, nodes) {
      if (shown) sheet("");
      (id = id_), (lesson = told?.lesson || null), (turns = nodes?.length ? 1 : told?.turns.length || 0);
      if (told?.level) (level = told.level), levels.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.level === level)));
      main.session(`room-${id}`), keep("jinn.room", id), post("/api/room", { id, do: "here" }).catch(() => {});
      title.textContent = told?.title || of("New talk", "নতুন কথা");
      chat.replaceChildren(...(nodes || (told?.turns || []).flatMap((t) => past({ question: t.he, answer: t.jinn, time: t.time, brain: t.here ? "" : "nvidia", id: t.id }))));
      chat.scrollTop = chat.scrollHeight, empty(), drawWay(), draw(), nexts();
    }
    function fresh() { if (!on) return; park(), show(newId(), null), focus(); }
    async function open(id_) {
      if (id_ === id && turns) return void (shown && sheet(""));
      const told = await fetch(`/api/room?id=${id_}`).then((r) => r.json()).catch(() => null);
      if (!told) return note(of("This talk is not there any more.", "এই কথাটা আর নেই।"), true), load();
      park();
      const nodes = main.busy() === `room-${id_}` && parked.get(id_);
      parked.delete(id_), show(id_, told, nodes || null), focus();
    }
    async function enter(id_ = "", first = "", sheet_ = "") {
      if (!on) {
        on = true, (talking_ = page.classList.contains("talking")), page.classList.remove("talking");
        outside = { nodes: [...chat.childNodes], session: main.session(), at: chat.scrollTop };
        page.classList.add("room"), (node.hidden = false), changed(true);
        load();
      }
      if (id_) await open(id_); else if (!id || !turns) show(newId(), null); else show(id, await fetch(`/api/room?id=${id}`).then((r) => r.json()).catch(() => null), main.busy() === `room-${id}` ? parked.get(id) : null);
      focus();
      if (sheet_) (wanted = sheet_), (shown = ""), sheet("addons");
      if (first) send(first);
    }
    function leave() {
      if (!on) return;
      if (shown) sheet("");
      park(), (on = false);
      main.session(outside.session), chat.replaceChildren(...outside.nodes), (chat.inert = false), (chat.scrollTop = outside.at), post("/api/room", { do: "main", id: outside.session }).catch(() => {});
      page.classList.remove("room", "fresh", "lessoned", "noway"), (node.hidden = true), page.classList.toggle("talking", talking_), (outside = null), changed(false);
    }

    // ── After an answer ───────────────────────────────────────────────────
    const NEXT = [[of("Simpler", "আরও সহজ করে"), of("Explain it once more, simpler, with another picture", "আরও সহজ করে, অন্য একটা উদাহরণ দিয়ে আবার বোঝাও")], [of("One more example", "আরেকটা উদাহরণ"), of("Give me one more example", "আরেকটা উদাহরণ দাও")], [of("I want to do it myself", "আমি নিজে করব"), of("I want to do it myself. Tell me the first step, and wait until I did it", "আমি নিজে করব। প্রথম ধাপটা বলো, আর আমি করা পর্যন্ত অপেক্ষা করো")], [of("Ask me", "আমাকে প্রশ্ন করো"), of("Ask me something to see whether I understood it", "আমি বুঝেছি কি না দেখতে আমাকে একটা প্রশ্ন করো")]];
    function nexts() {
      chat.querySelectorAll(".nexts").forEach((n) => n.remove());
      const last = chat.lastElementChild;
      if (on && turns && !main.busy() && last?.matches(".message:not(.you, .trouble)")) last.append(h(".nexts", null, ...NEXT.map(([name, text]) => h("button", { onclick: () => send(text) }, name))));
    }
    let again = 0;
    /** An answer has ended: its title may have come, a lesson may have gone on. */
    async function answered(session, text, foot) {
      const mine = session.slice(5);
      if (!session.startsWith("room-")) return;
      if (foot && text) foot.append(round("speaker", of("Read it to me", "পড়ে শোনাও"), () => say(text)));
      if (!on) return;
      if (mine !== id) return parked.delete(mine), load();
      setTimeout(nexts, 60);
      const look = async () => { const told = await fetch(`/api/room?id=${mine}`).then((r) => r.json()).catch(() => null); if (told && on && mine === id) (title.textContent = told.title), (lesson = told.lesson), drawWay(); return load(); };
      await look(), clearTimeout(again), (again = setTimeout(look, 5000));
    }
    const began = () => { if (!on) return; if (shown) sheet(""); (turns ||= 1), empty(), chat.querySelectorAll(".nexts").forEach((n) => n.remove()); };
    addEventListener("keydown", (event) => { if (on && event.ctrlKey && event.shiftKey && event.code === "KeyO") event.preventDefault(), event.stopPropagation(), fresh(); }, { capture: true });
    return { sheet, get shown() { return shown; }, enter, leave, open, fresh, began, answered, setLevel, get on() { return on; }, get id() { return id; }, get level() { return level; } };
  };
})();
