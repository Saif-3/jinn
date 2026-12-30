/* The small window in which the code is written while he looks on. Every letter comes from the brain that writes at this
   moment; the steps below are the ones that really happen. He can put it down: the work goes on, and its sign in the dock
   tells how it stands. At the end a light runs through the program from its first line to its last, as Python does it:
   through to the end when it works, and only up to the faulty line when it does not. (Saif, 30 Dec 2026) */
(() => {
  "use strict";
  const { rooms } = window.jinn, calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const STEPS = [["writing", "Write"], ["checking", "Check"], ["running", "Run"], ["looking", "Look at it"]];
  const WORDS = { thinking: "Thinking it out", writing: "Writing", checking: "Trying it with made-up data", running: "Running it", looking: "Somebody else looks at the result", wrong: "Found a mistake", done: "It works", failed: "It did not come right" };
  const KEYS = /^(?:def|class|return|if|elif|else|for|while|in|not|and|or|import|from|as|with|try|except|finally|raise|assert|lambda|yield|pass|break|continue|None|True|False|async|await|global|del|is|const|let|var|function|new|null|true|false|this|export|switch|case|echo|then|fi|do|done|local)$/;
  let kit = null, box = null, title, about, body, code, rail, foot, run = null, timer = 0, put = false, sweeping = 0;

  /** Colours for one line. Small on purpose: strings, comments, numbers, words of the language, names that are made. */
  function tint(line, lang) {
    const out = [], rule = lang === "html" ? /(<!--.*?-->)|("[^"]*"|'[^']*')|(<\/?[\w-]+|\/?>)|(\b\d+(?:\.\d+)?\b)|([A-Za-z_$][\w$]*)/g
      : /(#.*$|\/\/.*$)|([rbfu]{0,2}(?:"""|'''|"(?:[^"\\]|\\.)*"?|'(?:[^'\\]|\\.)*'?))|(\B@\w+)|(\b\d+(?:\.\d+)?\b)|([A-Za-z_$][\w$]*)/g;
    let at = 0, before = "";
    for (const m of line.matchAll(rule)) {
      if (m.index > at) out.push(line.slice(at, m.index));
      const kind = m[1] ? "c" : m[2] ? "s" : m[3] ? "k" : m[4] ? "n" : KEYS.test(m[5]) ? "k" : /^(?:def|class|function)$/.test(before) || line[m.index + m[0].length] === "(" ? "f" : "";
      out.push(kind ? kit.h(`span.${kind}`, null, m[0]) : m[0]), (before = m[5] || ""), (at = m.index + m[0].length);
    }
    return at < line.length && out.push(line.slice(at)), out;
  }
  const row = (n) => code.children[n - 1];
  /** The letters arrive in lumps; they are written evenly, and faster when many of them wait. */
  function write() {
    timer = 0;
    if (!run || put || !box || box.hidden) return;
    const rest = run.text.length - run.shown;
    if (rest <= 0) return;
    const from = run.shown;
    run.shown = calm ? run.text.length : Math.min(run.text.length, run.shown + Math.max(2, Math.ceil(rest / 14)));
    draw(from);
    if (run.shown < run.text.length) timer = requestAnimationFrame(write);
  }
  function draw(from = 0) {
    const text = run.text.slice(0, run.shown), first = from ? text.slice(0, from).split("\n").length : 1, lines = text.split("\n"), low = body.scrollHeight - body.scrollTop - body.clientHeight < 60;
    if (from === 0) code.replaceChildren();
    for (let n = first; n <= lines.length; n++) {
      let one = row(n);
      if (!one) code.append((one = kit.h("li", null, kit.h("code"))));
      one.firstChild.replaceChildren(...tint(lines[n - 1], run.lang));
    }
    while (code.children.length > lines.length) code.lastChild.remove();
    code.querySelector(".pen")?.classList.remove("pen");
    if (["writing", "thinking"].includes(run.state)) code.lastChild?.classList.add("pen");
    if (low || from === 0) body.scrollTop = body.scrollHeight;
  }
  function steps() {
    const order = STEPS.map(([k]) => k), at = run.state === "done" ? 9 : Math.max(0, order.indexOf(run.state === "thinking" ? "writing" : run.state === "wrong" || run.state === "failed" ? run.step : run.state));
    rail.replaceChildren(...STEPS.map(([k, name], i) => {
      const state = i < at ? (run.went.has(k) ? "past" : "") : i === at ? (run.state === "wrong" || run.state === "failed" ? "bad" : "now") : "";
      return kit.h(`li${state ? `.${state}` : ""}`, state === "now" ? { "aria-current": "step" } : null, kit.h("i"), kit.h("span", null, name));
    }));
  }
  function state(said) {
    box.dataset.state = run.state;
    title.textContent = run.name || run.title, (title.dataset.full = run.title);
    about.textContent = `${said || WORDS[run.state] || ""}${run.try > 1 && !["done", "failed"].includes(run.state) ? `, draft ${run.try}` : ""}`;
    steps();
  }
  /** A light runs through the lines, as far as Python really came. */
  function sweep(last, then) {
    const mine = ++sweeping, many = code.children.length;
    code.querySelectorAll(".ran").forEach((x) => x.classList.remove("ran"));
    last = Math.max(1, Math.min(last || many, many));
    if (calm || !many) return code.querySelectorAll("li").forEach((x, i) => i < last && x.classList.add("ran")), then();
    const long = Math.min(1500, 260 + last * 26), began = performance.now();
    let at = 0;
    body.scrollTop = 0;
    const go = (t) => {
      if (mine !== sweeping || box.hidden) return;
      const to = Math.ceil(Math.min(1, (t - began) / long) * last);
      while (at < to) row(++at)?.classList.add("ran");
      const line = row(at);
      if (line) body.scrollTop = Math.max(0, line.offsetTop - body.clientHeight * 0.55);
      at < last ? requestAnimationFrame(go) : then();
    };
    requestAnimationFrame(go);
  }
  const bangla = () => document.documentElement.lang === "bn" || /[\u0980-\u09ff]/.test(run.title) || Boolean(kit.bn?.());
  function fault() {
    const line = row(run.line), why = (bangla() && run.plain_bn) || run.plain, { h } = kit;
    code.querySelectorAll(".bad").forEach((x) => x.classList.remove("bad"));
    if (line) {
      line.classList.add("bad"), (body.scrollTop = Math.max(0, line.offsetTop - body.clientHeight * 0.4));
      if (!calm) line.animate([{ transform: "none" }, { transform: "translateX(-5px)" }, { transform: "translateX(4px)" }, { transform: "translateX(-2px)" }, { transform: "none" }], { duration: 380 });
    }
    foot.replaceChildren(h(".why", { role: "status" }, h("b", { dir: "auto" }, why ? `${why[0].toUpperCase()}${why.slice(1)}${/[.।]$/.test(why) ? "" : bangla() && run.plain_bn ? "।" : "."}` : "It stopped with a mistake."),
      h("span", { dir: "auto" }, `${run.line ? `Line ${run.line}: ` : ""}${run.error || ""}`), run.state === "failed" && h("small", null, `Stopped after ${run.try || 1} ${(run.try || 1) === 1 ? "draft" : "drafts"}, ${run.seconds || 0} s.`)));
    foot.hidden = false;
  }
  function finish() {
    const { h } = kit;
    foot.replaceChildren(h(".good", { role: "status" }, h("i"), h("b", null, run.went.has("running") ? "Finished. It ran without a mistake." : "Finished and checked."), run.said && h("pre", { dir: "auto" }, run.said.split("\n").slice(0, 4).join("\n")), h("small", null, `${run.lines} lines, ${run.seconds} s${run.try > 1 ? `, right in draft ${run.try}` : ""}${run.name ? ` · ${run.name}` : ""}`)));
    foot.hidden = false;
  }
  function make() {
    const { h, round } = kit;
    title = h("b", { dir: "auto" }), about = h("small", { "aria-live": "polite" }), code = h("ol", { "aria-label": "The code" }), body = h(".sheet", { tabindex: "0", "aria-label": "The code as it is written" }, code), rail = h("ol.rail", { "aria-label": "How far it is" }), foot = h("footer", { hidden: "" });
    box = h("section.glass.room", { id: "scribe", "aria-label": "The code that is being written", tabindex: "-1", hidden: "" }, h("header", null, h(".who", null, title, about), h(".tools", null, kit.minus("scribe"), round("close", "Close|The work goes on", close))), rail, body, foot);
    document.body.insertBefore(box, document.getElementById("corner"));
  }
  function open() {
    if (!run || kit.small()) return;
    if (!box) make();
    const new_ = box.hidden;
    (put = false), (box.hidden = false);
    if (new_) {
      run.shown = ["done", "failed", "wrong"].includes(run.state) || calm ? run.text.length : Math.max(0, run.text.length - 240);
      foot.hidden = true, draw(), state();
      if (run.state === "done") finish(); else if (["failed", "wrong"].includes(run.state)) fault();
      if (!calm) box.animate([{ opacity: 0, transform: "translateY(16px) scale(0.98)" }, { opacity: 1, transform: "none" }], { duration: 280, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" });
    }
    if (!timer) timer = requestAnimationFrame(write);
  }
  function close() {
    if (!box || box.hidden) return;
    (put = true), sweeping++, cancelAnimationFrame(timer), (timer = 0), (box.hidden = true);
  }
  /** One piece of news from the one who writes. */
  function see(news, said) {
    const fresh = !run || run.id !== news.id;
    if (fresh) (run = { text: "", shown: 0, step: "writing", state: "thinking", went: new Set() }), (put = false);
    const old = run.state;
    Object.assign(run, Object.fromEntries(Object.entries(news).filter(([k]) => !["text", "at"].includes(k))));
    if (STEPS.some(([k]) => k === run.state)) (run.step = run.state), run.went.add(run.state);
    if (news.text !== undefined) {
      const again = !news.at && run.text && !news.text.startsWith(run.text.slice(0, 40));
      run.text = run.text.slice(0, news.at) + news.text;
      if (!news.at) run.shown = again ? 0 : Math.min(run.shown, run.text.length);
      if (!news.at && box && !box.hidden) draw();
    }
    if (kit.small()) return; // beside the small bar he works on something else: it waits, and stands there when he comes back
    if (fresh) kit.arrives("scribe"), open();
    if (!box || box.hidden) return void kit.show(); // it was put down: only its sign tells how it stands
    if (old !== run.state) foot.hidden = !["wrong", "failed", "done"].includes(run.state), code.querySelectorAll(".bad, .ran").forEach((x) => run.state === "checking" || run.state === "running" || x.classList.remove("ran", "bad"));
    state(["checking", "running", "looking"].includes(run.state) ? said : "");
    if (["wrong", "failed"].includes(run.state)) run.shown = run.text.length, draw(), sweep(run.line || 1, fault);
    else if (run.state === "done") run.shown = run.text.length, draw(), (foot.hidden = true), sweep(0, () => (finish(), seal()));
    else if (!timer) timer = requestAnimationFrame(write);
    kit.show();
  }
  /** Done: the light that ran through the lines comes together below and closes the ring. */
  function seal() { if (!calm) box.classList.add("sealed"), setTimeout(() => box.classList.remove("sealed"), 1400); }
  const before = rooms.give;
  rooms.give = (tools) => { (kit = tools), before(tools); };
  rooms.scribe = { open, close, see, get on() { return Boolean(box && !box.hidden); }, get name() { return run ? (run.state === "done" ? "Code: done" : run.state === "failed" ? "Code: failed" : "Code") : "Code"; }, get state() { return run?.state || ""; }, keep: () => open, get now() { return run; } };
})();
