/* Jinn's page: one bar, the conversation, and the Orb behind them. Talks to the local server.

   How the bar behaves (what it shows while it listens, works and asks, the sheets that grow
   out of it, settings one page at a time, the ridge that follows the voice) follows OpenSky:
   app/bar.js, settings.js, ui.js and wave.js, (c) 2026 Saad Kamal and Opensky contributors,
   MIT licence, see LICENSES/opensky.txt. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const page = document.body;
  const bar = $("bar");
  const chat = $("chat");
  const field = $("prompt");
  const sheet = $("sheet");
  let session = crypto.randomUUID(); // the talk that is open: the one of this start, or a thread of the learning room (room.js)
  const inWindow = new URLSearchParams(location.search).has("window"); // Jinn's own window, not a browser tab
  const VERSION = "Beta 20";

  let run = null; // the reply in progress
  let talk = null; // hands-free voice mode
  let lastLanguage = ""; // of what was said before, for one-word answers
  let awaiting = false; // did Jinn's last answer end with a question?

  // ── Remembered choices ────────────────────────────────────────────────
  const recall = (key, fallback) => {
    try {
      return localStorage.getItem(key) ?? fallback;
    } catch {
      return fallback; // private window
    }
  };
  const remembered = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
  const remember = (key, value) => {
    try {
      localStorage.setItem(key, value);
    } catch {
      /* not remembered, still works now */
    }
  };
  let voiceOn = recall("jinn.voice", "on") !== "off";
  let voiceBn = recall("jinn.voice.bn", "nodi"); // which Bengali voice
  let voiceEn = recall("jinn.voice.en", "grace").replace("lily", "grace"); // and which English one
  let choice = recall("jinn.model", "auto");
  let models = []; // what can answer, from the server
  let settings = { ask: "matters", own_folder: false, youtube: "firefox", browser: "inside", live: false, voice_online: true, live_voice: "Charon", eyes: true, follow: false, share: true, english: "" };
  let connected = false;
  const chosen = () => models.find((model) => model.id === choice) || models[0] || { id: "auto", name: "Auto", about: "", online: true };

  // ── Parts ─────────────────────────────────────────────────────────────
  const ICON = {
    dictate: "M4 7h9M4 12h6M4 17h5M17 5.500a2 2 0 0 1 2 2v4a2 2 0 0 1-4 0v-4a2 2 0 0 1 2-2ZM13 11.500a4 4 0 0 0 8 0M17 15.500v3.500",
    mic: "M12 3.5a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0v-5a3 3 0 0 0-3-3ZM5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3",
    send: "M12 19V5M6 11l6-6 6 6",
    stop: "M8 8h8v8H8Z",
    close: "M7 7l10 10M17 7 7 17",
    picture: "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15.5 9.5h.01",
    minus: "M6 12h12",
    whole: "M9.500 4.500h-5v5M14.500 4.500h5v5M9.500 19.500h-5v-5M14.500 19.500h5v-5",
    folder: "M3.500 6.500h6l2 2.500h9v10.500h-17Z",
    page: "M6 3.500h8l4 4v13H6ZM13.500 3.500v4.500H18M9 12.500h6M9 16h6",
    branch: "M12 20.500v-7M12 13.500c0-3.500-5.500-3-5.500-7M12 13.500c0-3.500 5.500-3 5.500-7M12 13.500V5.500M6.500 6.500a1.500 1.500 0 1 0 0-.1M17.500 6.500a1.500 1.500 0 1 0 0-.1M12 5a1.500 1.500 0 1 0 0-.1",
    back: "m14.5 5.5-6.5 6.5 6.5 6.5",
    up: "M5.500 5h13M12 20V9M7.500 13 12 8.500l4.500 4.500",
    rail: "M4 5.500h16v13H4ZM9.500 5.500v13", railright: "M4 5.500h16v13H4ZM14.500 5.500v13",
    plus: "M12 5.500v13M5.500 12h13",
    dots: "M5.200 12a.8.8 0 1 0 1.600 0a.8.8 0 1 0-1.600 0M11.200 12a.8.8 0 1 0 1.600 0a.8.8 0 1 0-1.600 0M17.200 12a.8.8 0 1 0 1.600 0a.8.8 0 1 0-1.600 0",
    steps: "M5 6.500h.01M9 6.500h10M5 12h.01M9 12h10M5 17.500h.01M9 17.500h10",
    sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M18.400 5.600 17 7M7 17l-1.400 1.400",
    learn: "M3.500 9.500 12 5.500l8.500 4L12 13.500ZM7 11.500v4.500c2.800 2.400 7.200 2.400 10 0v-4.500M20.500 9.500v5.500",
    next: "m9.5 6 6 6-6 6",
    gear: "M12 15.2a3.2 3.2 0 1 0 0-6.4 3.2 3.2 0 0 0 0 6.4ZM19 12a7 7 0 0 0-.1-1.2l2-1.5-2-3.4-2.3.9a7 7 0 0 0-2.1-1.2L14.2 3.200h-4.400l-.3 2.400a7 7 0 0 0-2.1 1.200l-2.3-.9-2 3.4 2 1.500a7 7 0 0 0 0 2.400l-2 1.5 2 3.4 2.3-.9a7 7 0 0 0 2.1 1.200l.3 2.400h4.400l.3-2.400a7 7 0 0 0 2.1-1.200l2.3.9 2-3.4-2-1.500A7 7 0 0 0 19 12Z",
    good: "M7.5 11v8.5h-3V11h3ZM7.5 11l4-7c1.5 0 2.3 1 2 2.500l-.5 3h5c1.3 0 2.2 1.2 1.8 2.500l-1.7 6c-.3.9-1 1.5-2 1.500H7.5",
    bad: "M16.5 13V4.500h3V13h-3ZM16.5 13l-4 7c-1.5 0-2.3-1-2-2.500l.5-3H6c-1.3 0-2.2-1.2-1.8-2.500l1.7-6c.3-.9 1-1.5 2-1.500h8.6",
    copy: "M9 9h10v11H9ZM15 9V4H5v11h4",
    talk: "M4.5 5.500h15v10.500h-8l-4 3.500V16h-3Z",
    code: "m8.500 7-5 5 5 5M15.500 7l5 5-5 5M13.500 4.500l-3 15",
    terminal: "m5 8 4 4-4 4M12 16.500h7",
    small: "M4 5.500h16v13H4ZM11.5 11.500h6v4.500h-6Z",
    hand: "M8 12.500V6.200a1.4 1.4 0 0 1 2.8 0v4.6-6.400a1.4 1.4 0 0 1 2.8 0v6.4-5a1.4 1.4 0 0 1 2.8 0v6-2.600a1.4 1.4 0 0 1 2.8 0V15a6 6 0 0 1-6 6h-1.200a6 6 0 0 1-4.7-2.300l-3.6-4.600a1.5 1.5 0 0 1 2.3-1.900Z",
    eye: "M2.8 12s3.3-6 9.2-6 9.2 6 9.2 6-3.3 6-9.2 6-9.2-6-9.2-6ZM12 14.600a2.6 2.6 0 1 0 0-5.2 2.6 2.6 0 0 0 0 5.200Z",
    eyeoff: "M4 4.5 20 19.500M9.7 6.300A9.6 9.6 0 0 1 12 6c5.9 0 9.2 6 9.2 6a16 16 0 0 1-2.7 3.300M6.2 8.200A16 16 0 0 0 2.8 12s3.3 6 9.2 6c1.5 0 2.8-.4 4-1M10.1 10.300a2.6 2.6 0 0 0 3.6 3.6",
    space: "M12 12m-2 0a2 2 0 1 0 4 0 2 2 0 1 0-4 0M5 6.500a1.5 1.5 0 1 0 0-.1M19 6.500a1.5 1.5 0 1 0 0-.1M5 18.500a1.5 1.5 0 1 0 0-.1M19 18.500a1.5 1.5 0 1 0 0-.1M6.2 7.500l4.2 3.200M17.8 7.500l-4.2 3.200M6.2 17l4.2-3.500M17.8 17l-4.2-3.5",
    plans: "M8 8h8v10H8ZM9.500 5.500h5V8h-5ZM5 20.500h14M8 13q2-1.500 4 0t4 0",
    mind: "M9 4.500a3 3 0 0 0-3 3 3.2 3.2 0 0 0-1.5 5.500A3.2 3.2 0 0 0 6.5 18a2.8 2.8 0 0 0 5.5.5V6.500a2.5 2.5 0 0 0-3-2ZM15 4.500a3 3 0 0 1 3 3 3.2 3.2 0 0 1 1.5 5.5 3.2 3.2 0 0 1-2 5 2.8 2.8 0 0 1-5.5.5M12 6.500a2.5 2.5 0 0 1 3-2M8.5 10.5 12 12.500M15.5 13.5 12 15.5",
    bench: "M12 3.5 19.5 7.5 12 11.5 4.5 7.500ZM4.5 12 12 16l7.5-4M4.5 16.3 12 20.300l7.5-4",
    home: "M4 11.5 12 5l8 6.500V19h-5.500v-5h-5v5H4Z",
    report: "M5 19.500V4.500h14v15ZM8.5 15.500v-3M12 15.500V8.500M15.5 15.500v-5",
    book: "M12 6.500C10 5 7 4.8 4.5 5.300v13c2.5-.5 5.5-.3 7.5 1.2 2-1.5 5-1.7 7.5-1.200v-13C17 4.8 14 5 12 6.500ZM12 6.500v13",
    trash: "M5 7h14M10 7V4.500h4V7M7 7l1 12.500h8L17 7",
    refresh: "M19 8.500A7.500 7.500 0 1 0 19.500 12M19.500 4.500v4.500H15",
    globe: "M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17ZM3.500 12h17M12 3.500c2.500 2.300 3.700 5.200 3.700 8.500s-1.200 6.200-3.700 8.500c-2.500-2.300-3.700-5.200-3.700-8.500s1.200-6.200 3.700-8.500Z",
    pulse: "M3.500 12.500h4l2.500-7 4 13 2.500-6h4",
    ear: "M7 9.500a5 5 0 0 1 10 0c0 3.500-3.500 4.200-3.500 7.300A3 3 0 0 1 8 18M10 10a2 2 0 0 1 4-.300c0 1.800-2 2-2 3.800",
    shield: "M12 3.500 5 6v5.500c0 4.300 3 7.500 7 9 4-1.500 7-4.700 7-9V6Z",
    laptop: "M5.500 6h13v9h-13ZM3 18.500h18",
    heart: "M12 19.500S4.500 15 4.500 9.500A3.900 3.900 0 0 1 12 8a3.900 3.900 0 0 1 7.500 1.500C19.500 15 12 19.500 12 19.500Z",
    spark: "M12 4v4M12 16v4M4 12h4M16 12h4M6.500 6.500l2.500 2.500M15 15l2.500 2.500M17.500 6.500 15 9M9 15l-2.500 2.500",
    lamp: "M9 18h6M10 21h4M12 3a6 6 0 0 0-3.500 10.900V16h7v-2.100A6 6 0 0 0 12 3Z",
    pen: "M5 19l1-4L16 5l3 3L9 18ZM14 7l3 3",
    load: "M12 4v11M7 10.500l5 5 5-5M5 19.500h14",
    info: "M12 20.500a8.500 8.500 0 1 0 0-17 8.500 8.500 0 0 0 0 17ZM12 11v5.500M12 8h.01",
    speaker: "M4.500 9.500v5H8l4.500 4v-13L8 9.500ZM16 9a4.500 4.500 0 0 1 0 6M18.500 6.500a8 8 0 0 1 0 11",
    find: "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13ZM15.5 15.5 20.5 20.5",
  };
  function icon(name) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "i");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(svg.namespaceURI, "path");
    path.setAttribute("d", ICON[name]);
    svg.append(path);
    return svg;
  }
  /** h("button.ln", { onclick }, "text", node): an element with its classes, properties and children. */
  function h(what, props, ...children) {
    const [tag, ...classes] = what.split(".");
    const node = document.createElement(tag || "div");
    node.className = classes.join(" ");
    if (node.localName === "button") node.type = "button";
    for (const [name, value] of Object.entries(props || {})) {
      if (name.startsWith("on")) node[name] = value;
      else if (value !== undefined && value !== false) node.setAttribute(name, value);
    }
    node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
    return node;
  }
  // A tip says what a button does, and after a line what it is now or which key does the same.
  const round = (name, title, onclick, more = "bare") => h(`button.rnd.${more}`, { "data-tip": title, "aria-label": title.replace("|", ". "), onclick }, icon(name));
  /** The keys beside every "Close": the whole room for it, and down into the dock. */
  const TILES = ["web", "folder", "file", "pictures", "code", "scribe", "lu", "tree", "report", "terminal"];
  /** Up to four folders and four files can stand side by side: “folder”, “folder2” … The first word is what it is. */
  const MANY = 4, root = (kind) => kind.replace(/\d$/, ""), nth = (kind) => (+(/\d$/.exec(kind)?.[0] || 1)) - 1;
  function minus(kind, more) {
    const keys = document.createDocumentFragment();
    if (TILES.includes(root(kind))) keys.append(panes.key(round("whole", "Whole room|And back again. Rest on it to choose another place", () => panes.act(panes.whole === kind ? "small" : "large", kind), more), kind));
    keys.append(round("minus", "Put it down|It waits in the dock at the left edge. Or say “minimize”", () => inside.put(kind), more));
    return keys;
  }
  const swap = (node, name, title) => (node.replaceChildren(icon(name)), (node.dataset.tip = title), node.setAttribute("aria-label", title.replace("|", ". ")));
  const pill = (kind, text, onclick) => h(`button.btn.${kind}`, { onclick }, text);
  const words = (title, detail) => h(".", null, title, detail && h("small", null, detail));
  const opens = (title, detail, onclick, value) => h("button.ln", { onclick }, words(title, detail), h("span.r", null, value, icon("next")));
  const row = (title, detail, value) => h(".ln", null, words(title, detail), h("span.r", null, value));
  const lab = (text) => h("p.lab", null, text);
  const tip = (text) => h("p.tip", null, text);
  function toggle(title, detail, on, change) {
    const node = h("button.ln", { role: "switch", "aria-checked": String(on), "aria-label": title }, words(title, detail), h("span.r", null, h("i.sw")));
    node.onclick = async () => {
      const next = node.getAttribute("aria-checked") !== "true";
      node.setAttribute("aria-checked", String(next));
      if ((await change(next)) === false) node.setAttribute("aria-checked", String(!next)); // it could not be changed
    };
    return node;
  }
  function group(name, build, list, now, change) {
    const nodes = list.map((one) => {
      const node = build(one);
      node.setAttribute("role", "radio");
      node.setAttribute("aria-checked", String(one[0] === now));
      node.onclick = () => {
        nodes.forEach((other) => other.setAttribute("aria-checked", String(other === node)));
        change(one[0]);
      };
      return node;
    });
    return [nodes, { role: "radiogroup", "aria-label": name }];
  }
  function choices(name, list, now, change) {
    const [nodes, props] = group(name, ([, title, detail, badge]) => h("button.md", null, h("i"), h("span", null, title, detail && h("small", null, detail)), badge && h("em", null, badge)), list, now, change);
    return h(".", props, ...nodes);
  }
  function segments(name, list, now, change) {
    const [nodes, props] = group(name, ([, title]) => h("button", null, title), list, now, change);
    return h(".seg", props, ...nodes);
  }
  const { scene, stage, dial, city, forms, rooms, coach } = window.jinn;

  // ── The Orb in the bar: a small one that costs nothing while it rests ──
  const mini = $("mini").firstElementChild;
  const wakeMini = window.jinn.eyeOn(mini, () => {
    const eye = page.dataset.shape !== "small" && window.jinn.glass?.on && scene.active ? window.jinn.glass.eye : null; // the large one and the small one look the same way
    return { state: scene.asks ? "ask" : page.dataset.orb || "idle", busy: Boolean(run && !run.answered && page.dataset.orb !== "speak" && !scene.asks), level: Math.max(scene.levels.voice, scene.levels.mic), look: eye && (page.dataset.orb || "idle") !== "idle" ? [eye.x, eye.y] : null };
  });

  // ── The ridge that rises with the voice ───────────────────────────────
  const hash = (n) => {
    const s = Math.sin(n * 127.1) * 43758.5453;
    return s - Math.floor(s);
  };
  const noise = (x) => {
    const i = Math.floor(x);
    const u = (x - i) * (x - i) * (3 - 2 * (x - i));
    return hash(i) * (1 - u) + hash(i + 1) * u;
  };
  function ridge(x, seed) {
    let value = 0;
    let size = 0.56;
    let rate = 1;
    for (let octave = 0; octave < 6; octave++) {
      value += size * (1 - Math.abs(2 * noise(x * rate + seed + octave * 17) - 1));
      size *= 0.46;
      rate *= 2.07;
    }
    return value;
  }
  let waveLevel = 0;
  function drawWave(time) {
    if (!talk) return;
    requestAnimationFrame(drawWave);
    const canvas = $("wave");
    const ratio = Math.min(2, devicePixelRatio) || 1;
    const { clientWidth: width, clientHeight: height } = canvas;
    if (!width) return;
    if (canvas.width !== Math.round(width * ratio)) {
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
    }
    waveLevel += (Math.max(scene.levels.voice, scene.levels.mic) - waveLevel) * 0.22;
    const pen = canvas.getContext("2d");
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    pen.clearRect(0, 0, width, height);
    const base = height - 1.5;
    for (const [color, alpha, pace, stretch] of [["#66d7ff", 0.35, 1.7, 1.12], ["#fff", 0.95, 1, 0.85]]) {
      pen.beginPath();
      pen.moveTo(0, base);
      for (let x = 0; x <= width; x += 2) {
        const edge = Math.sin((Math.PI * x) / width);
        const peak = ridge((x / width) * 4.5 + time / (900 * pace), 5 + pace * 9);
        pen.lineTo(x, base - edge * (2 + peak * (4 + waveLevel * 19) * (height / 26)) * stretch);
      }
      pen.lineTo(width, base);
      pen.closePath();
      pen.globalAlpha = alpha;
      pen.fillStyle = color;
      pen.fill();
    }
    pen.globalAlpha = 1;
  }

  // ── Two shapes: the room with the Orb, and the small bar over other programs ──
  /** Heard by jinn/desktop.py, which moves and shapes the window. */
  const tellWindow = (what, more = {}) => inWindow && console.debug(`jinn:window ${JSON.stringify({ what, ...more })}`);
  const small = () => page.dataset.shape === "small";
  let showing = false; // small bar: is the last answer unfolded?
  function setShape(next, tell = true) {
    if (sheetKind === "settings" && page.dataset.shape !== next) closeSheet();
    page.dataset.shape = next;
    region = [0, 0, 0, 0];
    if (next === "small" && room.on) room.leave(), (setShape.room = true); // over his other programs the everyday talk goes on; the room is there again with the large window
    remember("jinn.shape", next);
    (next === "small" ? bar : $("talk")).append(chat);
    next === "small" ? $("gear").before($("hand"), $("eye")) : (page.insertBefore($("hand"), $("corner")), $("side").prepend($("eye")));
    scene.rest(next === "small");
    if (next === "small") $("terminal").hidden = true;
    if (tell) tellWindow("shape", { shape: next });
    refresh();
    chat.scrollTop = chat.scrollHeight;
    if (next === "full") field.focus();
    if (next === "full" && setShape.room) (setShape.room = false), setTimeout(() => small() || room.enter(), 60);
  }
  // Everything outside this area lets clicks through. It grows at once and shrinks when the
  // movement is over, so nothing is ever cut off.
  let region = [0, 0, 0, 0], side_ = ["middle", "top"];
  /** The window stands at this edge: the bar lies there too, and grows into the screen. */
  window.jinn.anchor = (where) => ((side_ = where), ([page.dataset.across, page.dataset.edge] = where), (region = [0, 0, 0, 0]), requestAnimationFrame(tellRegion));
  // ── Only a dot of light ──
  let dot = recall("jinn.dot", "") === "1";
  window.jinn.dot = (on) => (remember("jinn.dot", (dot = on) ? "1" : ""), on && !run && (showing = false), (region = [0, 0, 0, 0]), refresh(), setTimeout(tellRegion, 260));
  // It fades while nobody needs it, so that what lies under it can be seen through. The pointer or a word brings it back.
  let near_ = 0, lately_ = 0, faint = false;
  const fades = () => {
    const now = small() && !run && !talk && !showing && !sheetKind && !openCard && !window.jinn.agenda?.on && !field.value && performance.now() - near_ > 4500 && recall("jinn.fades", "on") !== "off";
    if (run || talk || page.dataset.orb === "speak") lately_ = performance.now(); // as a dot it opens for an answer, and goes back into the dot when he has had time to read it
    // the card draws back into the pill by itself when he has had time to read it, and is not at it with the mouse
    if (small() && showing && !run && !openCard && !sheetKind && !field.value && !bar.matches(":hover") && performance.now() - Math.max(near_, lately_) > 9000 + Math.min(dot ? 16000 : 80000, ($("chat").lastElementChild?.textContent.length || 0) * (dot ? 45 : 65))) unfold(false);
    if (now !== faint) (faint = now), page.classList.toggle("faint", now), tellWindow("fade", { to: now ? 0.8 : 1 });
  };
  window.jinn.behind = (yes) => ((window.jinn.active = !yes), window.jinn.agenda?.lit()); // desktop.py: does he work in another program now?
  setInterval(fades, 400);
  for (const kind of ["pointerenter", "pointermove", "pointerdown", "keydown"]) addEventListener(kind, () => ((near_ = performance.now()), faint && fades()), { capture: true, passive: true });
  let shrink = 0;
  function tellRegion() {
    if (!small()) return;
    const { left, top, width, height } = bar.getBoundingClientRect();
    const now = [Math.floor(left), Math.floor(top), Math.ceil(width), Math.ceil(height)];
    clearTimeout(shrink);
    if (now[2] > region[2] || now[3] > region[3]) {
      const wide = Math.max(now[2], region[2]);
      const tall = Math.max(now[3], region[3]);
      region = [side_[0] === "left" ? 0 : side_[0] === "right" ? innerWidth - wide : Math.floor((innerWidth - wide) / 2), side_[1] === "bottom" ? innerHeight - tall : 0, wide, tall];
      tellWindow("region", { region });
    }
    shrink = setTimeout(() => String(now) !== String(region) && tellWindow("region", { region: (region = now) }), 450);
  }
  new ResizeObserver(tellRegion).observe(bar);
  $("prompt").addEventListener("pointerdown", () => small() && !showing && !run && $("chat").children.length && unfold(true)); // the last answer again
  function unfold(on) {
    showing = on;
    refresh();
  }
  function converse(on) {
    page.classList.toggle("talking", on);
    remember("jinn.panel", on ? "1" : "");
    refresh();
  }

  // ── Sheets: a question, a page of the settings, or a word to him ──────
  let sheetKind = "";
  let noteTimer = 0;
  function openSheet(kind, ...nodes) {
    clearTimeout(noteTimer);
    sheetKind = kind;
    // The settings have a room of their own in the middle. Everything else grows out of the bar.
    const roomy = kind === "settings" && !small();
    if (roomy) almanac.close(), inside.arrange("harbour closed");
    if (roomy && sheet.parentNode !== page) page.insertBefore(sheet, $("corner"));
    if (!roomy && sheet.parentNode === page) bar.prepend(sheet);
    page.classList.toggle("roomy", roomy);
    sheet.replaceChildren(...nodes.filter(Boolean));
    sheet.hidden = false, sheet.setAttribute("role", "region"), sheet.setAttribute("aria-label", sheet.querySelector("[role=heading]")?.textContent || "Settings");
    sheet.scrollTop = 0;
    refresh();
  }
  function closeSheet() {
    clearTimeout(noteTimer);
    sheetKind = "";
    sheet.hidden = true;
    sheet.replaceChildren();
    page.classList.remove("roomy");
    if (sheet.parentNode === page) bar.prepend(sheet);
    refresh();
  }
  function note(text, isError) {
    if (!text) return;
    if (sheetKind && sheetKind !== "note") { // a page of the settings is open. What went wrong is said over it: until 29 Dec 2026 it was said nowhere
      if (!isError) return;
      document.querySelector(".toast")?.remove();
      const toast = h("p.toast", { role: "alert" }, text);
      document.body.append(toast), setTimeout(() => toast.remove(), 9000);
      return;
    }
    openSheet("note", h("p.tip", { role: "status" }, text));
    noteTimer = setTimeout(() => sheetKind === "note" && closeSheet(), isError ? 9000 : 5000);
  }

  // ── State ─────────────────────────────────────────────────────────────
  let label = "Ready";
  let idleTimer = 0;
  function setState(state, text) {
    clearTimeout(idleTimer);
    label = text;
    page.dataset.orb = state;
    scene.state(state);
    wakeMini();
    $("live").textContent = text;
    refresh();
  }
  function rest() {
    if (voiceOn) caption.hide(2500);
    if (talk) return setState("listen", "Listening");
    if (page.dataset.orb === "error") return setState("idle", "Ready");
    setState("success", "Done");
    idleTimer = setTimeout(() => setState("idle", "Ready"), 1400);
  }

  // ── The conversation ──────────────────────────────────────────────────
  const time = (at) => new Date(at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  const day = (at) => {
    const days = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(at).setHours(0, 0, 0, 0)) / 864e5);
    return days === 0 ? "Today" : days === 1 ? "Yesterday" : new Date(at).toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" });
  };
  /** A formula as it is written on paper (Temml, MIT licence), or the text itself if it is none. */
  function formula(source, block) {
    const node = h(block ? "div.formula" : "span");
    try {
      window.temml.render(source, node, { displayMode: block, throwOnError: true });
    } catch {
      node.textContent = source;
    }
    return node;
  }
  /** Bold, lists, code, formulas and addresses; everything else stays the text it is. */
  function inline(text) {
    const parts = text.split(/(\\\(.+?\\\)|\$[^$\n]*[\\^_=][^$\n]*\$)/);
    if (parts.length > 1) return parts.flatMap((part, i) => (i % 2 ? [formula(part.replace(/^(?:\\\(|\$)|(?:\\\)|\$)$/g, ""), false)] : part ? inline(part) : []));
    if (/^\*[^*\s][^*]*\*$/.test(text.trim())) return [h("i", null, text.trim().slice(1, -1))];
    return text.split(/(\[[^\]\n]+\]\(https?:[^)\s]+\)|\*\*[^*\n]+\*\*|`[^`\n]+`|https?:\/\/[^\s<>"”)\]]+[^\s<>"”)\].,;:!?।])/).filter(Boolean).map((part) =>
      /^\[.+\]\(https?:/.test(part) ? h("a", { href: part.slice(part.lastIndexOf("](") + 2, -1), target: "_blank", rel: "noreferrer" }, part.slice(1, part.lastIndexOf("]("))) : /^\*\*.+\*\*$/.test(part) ? h("b", null, part.slice(2, -2)) : /^`.+`$/.test(part) ? h("code", null, part.slice(1, -1)) : /^https?:/.test(part) ? h("a", { href: part, target: "_blank", rel: "noreferrer" }, part) : part,
    );
  }
  function format(text) {
    const out = [];
    let list = null;
    let code = null;
    let sum = null; // the lines of a formula that stands by itself
    for (const line of text.split("\n")) {
      if (/^\s*```/.test(line)) {
        if (code) code = null;
        else {
          const mine = (code = h("pre")), shell = /^\s*```\s*(?:bash|sh|shell|zsh|console|terminal|)\s*$/.test(line);
          out.push(h(".code", null, code, round("copy", "Copy", () => navigator.clipboard.writeText(mine.textContent)),
            shell && room.on && round("terminal", "Put it into the terminal|You press Enter there yourself", () => tryIt(mine.textContent))));
        }
        continue;
      }
      if (!code && (sum || /^\s*(?:\$\$|\\\[)/.test(line))) {
        sum = `${sum ?? ""}${line}\n`;
        const whole = /^\s*(?:\$\$|\\\[)([^]*?)(?:\$\$|\\\])\s*$/.exec(sum);
        if (whole) out.push(formula(whole[1].trim(), true)), (sum = list = null);
        continue;
      }
      if (code) {
        code.append((code.childNodes.length ? "\n" : "") + line);
        continue;
      }
      const item = /^\s*(?:([-*•])|(\d{1,2}|[০-৯]{1,2})[.)।])\s+(.+)/.exec(line);
      if (item) {
        const kind = item[1] ? "ul" : "ol";
        if (list?.localName !== kind) out.push((list = h(kind, { start: Number(item[2]) || undefined })));
        list.append(h("li", null, ...inline(item[3])));
        continue;
      }
      list = null;
      const plain = line.trim().replace(/^#{1,6}\s+/, "");
      if (plain) out.push(h("p", null, ...inline(plain)));
    }
    return out;
  }
  /** A page in Markdown as a page: headings, lists, tables and links. For Jinn's log, its research and its examinations. */
  function written(text) {
    const out = [], lines = text.split("\n");
    let part = [], table = null;
    const rest = () => (part.length && out.push(...format(part.join("\n"))), (part = []));
    let code = false;
    for (const line of lines) {
      if (/^\s*```/.test(line)) code = !code; // a # or a | in a program is no heading and no table
      if (code || /^\s*```/.test(line)) { (table = null), part.push(line); continue; }
      if (/^\s*>\s?/.test(line)) { rest(), (table = null), out.push(h("blockquote", null, ...inline(line.replace(/^\s*>\s?/, "")))); continue; }
      const cells = /^\s*\|(.+)\|\s*$/.exec(line), head = /^(#{1,6})\s+(.+)/.exec(line);
      if (cells) {
        rest();
        if (/^[\s|:-]+$/.test(cells[1])) continue;
        if (!table) out.push((table = h("table")));
        table.append(h("tr", null, ...cells[1].split("|").map((cell) => h(table.childNodes.length ? "td" : "th", null, ...inline(cell.trim())))));
        continue;
      }
      table = null;
      if (head) rest(), out.push(h(`h${Math.min(5, head[1].length + 1)}`, null, ...inline(head[2])));
      else if (line.trim()) part.push(line);
      else rest();
    }
    rest();
    return out;
  }
  const atEnd = () => chat.scrollHeight - chat.scrollTop - chat.clientHeight < 90;
  function follow(wasAtEnd = true) {
    if (wasAtEnd) chat.scrollTop = chat.scrollHeight;
  }
  function addUser(text) {
    const node = h(".message.you", null, h(".said", { dir: "auto" }, text));
    chat.append(node);
    if (room.on) room.pencil(node, text);
    return node;
  }
  function addReply() {
    const said = h(".said", { dir: "auto" }, h("span.dots", null, h("i"), h("i"), h("i")));
    const steps = h(".steps");
    const foot = h("footer");
    const node = h(".message", null, steps, said, foot);
    chat.append(node);
    follow();
    // Words come in lumps from the model. They are written out evenly instead, never far behind.
    let whole = "", shown = 0, frame = 0, before = 0;
    const wide = room.on; // there he reads long answers, with headings and tables
    const put = () => {
      const near = atEnd();
      said.replaceChildren(...(wide ? written : format)(whole.slice(0, shown)));
      follow(near);
    };
    const flow = (now) => {
      frame = 0;
      const dt = Math.min(0.1, (now - before) / 1000 || 0.016);
      if (dt < (shown > 3000 ? 0.09 : 0.03)) return void (frame = requestAnimationFrame(flow)); // not more often than the eye sees
      before = now;
      shown = Math.min(whole.length, shown + Math.max(1, Math.ceil((whole.length - shown) * Math.min(1, dt * 7) + 25 * dt)));
      put();
      if (shown < whole.length) frame = requestAnimationFrame(flow);
    };
    return {
      node, said, steps, foot,
      write(text, now = true) {
        whole = text;
        if (now || document.hidden || matchMedia("(prefers-reduced-motion: reduce)").matches) {
          cancelAnimationFrame(frame);
          frame = 0;
          shown = whole.length;
          return put();
        }
        shown = Math.min(shown, whole.length);
        frame ||= requestAnimationFrame(flow);
      },
      tell: (text) => foot.replaceChildren(text),
    };
  }

  // Earlier days. Everything he and Jinn said is in a file on this laptop.
  let oldest = 0;
  let newestDay = "";
  function pastTurn(turn) {
    const foot = h("footer", null, `${time(turn.time * 1000)} · ${turn.brain === "nvidia" ? "Online" : "On this PC"}`);
    const said = h(".said", { dir: "auto" }, ...(room.on ? written : format)(turn.answer));
    return [h(".message.you", null, h(".said", { dir: "auto" }, turn.question)), h(".message", null, said, foot)];
  }
  function byDay(turns) {
    const nodes = [];
    let last = "";
    for (const turn of turns) {
      const name = day(turn.time * 1000);
      if (name !== last) nodes.push(h("p.day", null, (last = name)));
      nodes.push(...pastTurn(turn));
    }
    return [nodes, last];
  }
  async function earlier() {
    const { turns, more } = await (await fetch(`/api/history?before=${oldest}`)).json();
    chat.querySelector(".earlier")?.remove();
    if (!turns.length) return;
    const [nodes, last] = byDay(turns);
    const height = chat.scrollHeight;
    const first = !oldest;
    oldest = turns[0].time;
    if (chat.querySelector(".day")?.textContent === last) chat.querySelector(".day").remove();
    if (first) newestDay = last;
    chat.prepend(...(more ? [h("button.btn.sec.sm.earlier", { onclick: earlier }, "Show earlier")] : []), ...nodes);
    chat.scrollTop = first ? chat.scrollHeight : chat.scrollHeight - height;
  }
  // ── The desk (room.js): the same talk, with room to read, all chats beside it, and every place of Jinn one press away ──
  /** One command, or the first of several, into the line of the terminal. He presses Enter: that is what he learns. */
  function tryIt(text) {
    if ($("terminal").hidden) showTerminal();
    const line = $("command-line"), lines = text.split("\n").map((l) => l.trim().replace(/^[$❯#]\s+/, "")).filter((l) => l && !l.startsWith("#"));
    line.value = lines[0] || "", line.dispatchEvent(new Event("input", { bubbles: true })), line.focus();
    if (lines.length > 1) note(`The first of ${lines.length} commands. Run it, then take the next one.`);
  }
  const aloud = (text) => speakAlone(text.replace(/```[^]*?```/g, " ").replace(/[*#|`>]/g, " "), true);
  let roomNext = null; // a lesson that was made outside opens when the answer is over
  const room = window.jinn.makeRoom({
    h, icon, round, pill, post: (...what) => post(...what), chat, page, written, box: $("prompt"), note: (text, bad) => note(text, bad), recall, keep: remember,
    past: (turn) => { const [his, mine_] = pastTurn(turn); room.pencil(his, turn.question), mine_.querySelector("footer").append(round("copy", "Copy", () => navigator.clipboard.writeText(turn.answer)), round("speaker", "Read it to me", () => aloud(turn.answer))); return [his, mine_]; },
    send: (text) => { if (run && !run.answered) return note("Jinn is still working. Wait, or press Stop."); if (run) stop(); send(text); }, stop: () => stop(), say: (text) => aloud(text), terminal: () => showTerminal(), focus: () => field.focus({ preventScroll: true }),
    /** One of its own pages is there now (or the desk is gone): what lay open before gives way. */
    changed: () => { inside.allDown(), board.clear(), stage.now && look(stage.now), sheetKind && closeSheet(), (paper.hidden = true), tray.toggle(false), coach.close(), rooms.web.close(), rooms.coder.close(), rooms.lu.close(), rooms.gallery.close(), rooms.tree.close(), refresh(); },
    night: (on) => scene.rest(on || small()), visit: (...where) => visit(...where), card: (one) => (one.kind === "folder" ? board.openFolder(one.folder ? `${one.folder}/${one.name}` : one.name) : board.show(one)),
    models: { all: () => models, now: () => chosen(), set: (id) => { (choice = id), remember("jinn.model", id), refresh(); if (!chosen().online) post("/api/wake", { model: id }).catch(() => {}); } },
    live: async () => { if (talk) return stopTalk(); if (!settings.live) await setting("live", true); startTalk(); }, picture: () => shown.pick(),
    careful: { now: () => settings.ask === "all", set: async (on) => { if (await setting("ask", on ? "all" : "matters")) note(on ? "Now I ask before every step." : "Now I ask only before what matters."); } },
    main: { busy: () => (run && !run.alone ? run.session : ""), session: (to) => { if (to) (session = to), ($("found").hidden = true), (chat.hidden = false); return session; } },
  });
  let searching = 0;
  async function find(text) {
    const mine = ++searching;
    const found = $("found");
    if (!text.trim()) return (found.hidden = true), (chat.hidden = false);
    const { turns } = await (await fetch(`/api/history?find=${encodeURIComponent(text.trim())}`)).json();
    if (mine !== searching) return;
    found.replaceChildren(...(turns.length ? byDay(turns)[0] : [h("p.tip", null, "Nothing was said about that.")]));
    found.hidden = false;
    chat.hidden = true;
  }

  /** He did not say where. The question stands over the bar with its choices; he presses one, or says it. The next sentence takes it away. */
  function unchoose() {
    clearTimeout(choose.over), clearInterval(choose.sits), $("choose")?.remove(), document.body.toggleAttribute("data-chooses", false);
  }
  function choose({ rows, ...asks }, reply) {
    unchoose();
    const began = performance.now(), show_ = () => { // in the language in which he is being answered; so it waits for the first words
      const words = reply.node.querySelector(".said")?.textContent || "", bn = /[\u0980-\u09ff]/.test(words) ? "bn" : "en";
      if (bn === "en" && !words.includes("?") && performance.now() - began < 2500) return void (choose.over = setTimeout(show_, 120));
      document.body.append(h("aside", { id: "choose", role: "group", "aria-label": asks[bn] }, h("p", { dir: "auto" }, asks[bn]), h(".rows", null, ...rows.map((one) => pill("pri", one[bn], () => (unchoose(), send(one[bn]))))), round("x", "Close", unchoose)));
      const sit = () => $("choose")?.style.setProperty("bottom", `${innerHeight - $("bar").getBoundingClientRect().top + 14}px`); // over the bar, however high that is
      sit(), (choose.sits = setInterval(sit, 200)), document.body.toggleAttribute("data-chooses", true), (choose.over = setTimeout(unchoose, 150000));
    };
    choose.over = setTimeout(show_, 120);
  }

  // ── What Jinn is doing ────────────────────────────────────────────────
  let openCard = null; // the question on the screen, which a typed "yes" may answer too
  function makeSteps(reply) {
    const rows = {};
    return {
      start(event) {
        scene.pulse("tasks", false, 2);
        stage.step.start(event);
        been(event);
        const line = h(".step", null, h("i.st.go"), h("span", null, `${event.label}…`));
        reply.steps.append((rows[event.id] = line));
        line.tool = event.name;
        follow(atEnd());
      },
      end(event) {
        stage.step.end(event);
        if (event.ok) been(event.thing);
        if (event.cards?.length && !page.classList.contains("room")) board.deal(event.cards, stage.searching());
        if (event.show?.choose) choose(event.show.choose, reply);
        if (event.show?.folder) setTimeout(() => board.openFolder(event.show.folder), 500);
        if (event.show?.reload) setTimeout(() => (sessionStorage.setItem("jinn.changed", "1"), location.reload()), event.show.reload === true ? 6000 : event.show.reload * 1000); // its own design is new: time to say so first
        const lie = event.show?.thing;
        if (lie?.file) lie.model = `/api/file?session=${session}&n=${lie.file}&large=1`;
        if (event.show?.key) setTimeout(() => showKey(event.show.key), 500);
        if (event.show?.view) setTimeout(() => look(event.show.view, lie || true), 700);
        if (event.show?.copy) navigator.clipboard.writeText(event.show.copy).then(() => note("The path is copied.", true)).catch(() => {});
        if (event.show?.press) inside.push(event.show.press);
        if (event.show?.point) inside.point(event.show.point, event.show.say);
        if (event.show?.shut) inside.shut(event.show.shut);
        if (event.show?.windows) event.show.windows.forEach(({ do: what, of }) => inside.arrange(what, of));
        if (event.show?.layout) inside.layout(event.show.layout);
        if (event.show?.room) roomNext = event.show.room;
        if (event.show?.visit) visit(event.show.visit, event.show.close);
        if (event.show?.live !== undefined) (settings.live = event.show.live), talk && setTimeout(() => (stopTalk(), setTimeout(startTalk, 500)), 4200);
        if (event.show?.eyes !== undefined) showEyes(event.show.eyes);
        if (event.show?.setting) Object.assign(settings, event.show.setting), sheetKind === "settings" && go(sheet.querySelector(".page")?.dataset.page || "ready");
        if (event.show?.section) setTimeout(() => [...document.querySelectorAll(".rail .way")].find((n) => n.textContent.trim() === event.show.section)?.click(), 700);
        if (event.show?.gallery) setTimeout(() => rooms.gallery.open(event.show.gallery), 350);
        if (event.show?.agenda) window.jinn.agenda.did(event.show.agenda);
        if (event.show?.ready) window.jinn.ready.did(event.show.ready);
        if (event.show?.code && !room.code()) setTimeout(() => rooms.coder.open(), 350);
        if (event.show?.lu) setTimeout(() => rooms.lu.open(), 350);
        if (event.show?.tree) setTimeout(() => rooms.tree.open(event.show.tree), 350);
        if (event.show?.look && !room.show(event.show.look)) setTimeout(() => board.show(event.show.look), 350);
        if (event.show?.sculpt) look("bench", true).then(() => rooms.sculpt.open(event.show.sculpt));
        const line = rows[event.id];
        const near = atEnd();
        line.firstChild.className = `st ${event.ok ? "ok" : "no"}`;
        // “Downloads|বাঁ দিকের অর্ধেকে|in the left half”: the program's own shorthand, for him in words.
        event.items = event.items.map((i) => (/^[^|\n]+\|[^|\n]*\|[^|\n]+$/.test(i) ? i.split("|").filter((_, n) => n !== 1).join(": ") : /^(?:left|right|front|top|bottom|large|small|down|close|tidy|only|all \w+)[^|\n]*\|/.test(i) ? i.split("|").filter(Boolean).slice(0, 3).filter((p, n, all) => n !== 1 || all.length < 3).join(": ") : i));
        const one = event.items.length === 1 && !event.items[0].includes("\n");
        line.children[1].textContent = event.title + (one && event.items[0] !== event.title ? `: ${event.items[0].slice(0, 140)}` : "");
        if (event.items.length && !one) line.append(h("details", null, h("summary", null, `Show ${event.items.length} lines`), h(".", null, event.items.join("\n"))));
        if (line.tool === "run_command" && event.ok) terminal.show(event.title.replace(/^\$ /, ""), event.items.join("\n"));
        follow(near);
      },
      /** How far a long piece of work is. */
      progress(event) {
        const line = rows[event.id];
        if (line) line.children[1].textContent = `${event.title}…`;
        if (event.part !== undefined) window.jinn.flow?.part(event);
        if (event.visit) visit(event.visit);
        if (event.code) rooms.scribe.see(event.code, event.title);
      },
      /** It was done, but the server does not see it on this screen. */
      unseen(event) {
        const line = rows[event.id];
        if (line) (line.firstChild.className = "st no"), (line.children[1].textContent = event.title);
      },
      ask(event) {
        scene.mark("ask", true);
        dial.asks(true);
        stage.step.ask(true);
        const opened = performance.now();
        let answered = false;
        const answer = async (allow, always = false) => {
          if (answered) return;
          answered = true;
          const response = await post("/api/confirm", { id: event.id, allow, always }).catch(() => null);
          if (response?.status === 409) {
            answered = false; // a hand gesture pressed it: the question stays open
            if (!card.querySelector(".by-hand")) card.append(h("p.tip.by-hand", null, "A hand gesture cannot say yes. Use the mouse, or say it."));
            return;
          }
          if (question?.card === card) question = null;
          openCard = null;
          closeSheet();
          scene.mark("ask", false), window.jinn.doing.asks(false);
          dial.asks(false);
          stage.step.ask(false);
          sound(allow ? "yes" : "no");
          setState("tool", allow ? "Working" : "Leaving it");
          if (!response?.ok) note("That question is no longer open.", true);
        };
        const no = pill("sec", "Don’t", () => performance.now() - opened > 400 && answer(false)); // it came up by itself: the Enter that he was just typing elsewhere is no answer
        const yes = pill("pri", "Allow", () => performance.now() - opened > 400 && answer(true)); // a stray double click is no yes
        const every = event.always && pill("ghost", "Always allow this", () => performance.now() - opened > 400 && answer(true, true));
        const card = h(".ask", { role: "alertdialog", "aria-label": event.title }, h("h3", null, event.title), event.detail && h("pre", { dir: "auto" }, event.detail), h(".two", null, no, yes), every && h(".every", null, every), talk && tip(event.always ? "Say “yes”, “no” or “always”." : "Say “yes” or “no”."));
        openSheet("ask", card);
        openCard = { answer, card };
        no.focus({ preventScroll: true }); // Enter by accident means no
        askAloud(card, event.say, answer, event.always);
      },
      finish() {
        stage.step.finish();
        reply.steps.querySelectorAll(".st.go").forEach((mark) => (mark.className = "st no"));
        if (openCard) (openCard = null), sheetKind === "ask" && closeSheet();
        question = null;
        scene.mark("ask", false), window.jinn.doing.asks(false);
        dial.asks(false);
        scene.mark("shield", false);
      },
    };
  }

  // ── Good, or wrong and what would have been right ─────────────────────
  function addFeedback(reply, turn, text) {
    const save = async (good, correction) => {
      const response = await post("/api/feedback", { turn, good, correction }).catch(() => null);
      const learned = response?.ok && (await response.json()).learned;
      reply.tell(!response?.ok ? "Could not save that." : learned ? "Learned. Thank you." : good ? "Thank you." : "Kept. Jinn looks at it again in a quiet hour.");
    };
    reply.foot.append(
      round("copy", "Copy", (event) => navigator.clipboard.writeText(text).then(() => ((event.currentTarget || event.target).dataset.tip = "Copied"))),
      ...(turn ? [
        round("good", "Good answer", () => save(true)),
        round("bad", "Wrong: teach Jinn", () => {
          const right = h("textarea", { placeholder: "What should I have said or done?", "aria-label": "The right answer", maxlength: "2000" });
          const form = h(".", null, right, pill("pri", "Teach", () => (form.remove(), save(false, right.value))));
          reply.node.append(form);
          right.focus();
          follow();
        }),
      ] : []),
    );
  }

  // ── The words under the Orb: his while he talks, Jinn's while it speaks ──
  const caption = (() => {
    const box = $("caption"); // hidden from screen readers: the conversation holds the same words
    let parts = [];
    let fade = 0;
    let typing = 0;
    const put = (text, who, spoken = false) => {
      clearTimeout(fade), clearInterval(typing);
      const shown = text.length > 230 ? `… ${text.slice(-220).replace(/^\S*\s/, "")}` : text;
      parts = shown.split(/(?<=\s)/).map((word) => h("span", null, word));
      box.replaceChildren(...parts);
      box.dataset.who = who;
      box.classList.toggle("spoken", spoken);
      box.classList.toggle("on", Boolean(shown));
      if (talk) (talk.words = who === "saif" ? shown : ""), refresh();
    };
    return {
      /** His words while he talks: what stands there stays, and only what is new is written, letter after letter. */
      hear(text) {
        clearTimeout(fade), clearInterval(typing);
        const words = (text.length > 230 ? `… ${text.slice(-220).replace(/^\S*\s/, "")}` : text).split(/(?<=\s)/);
        if (box.dataset.who !== "saif" || !box.classList.contains("on")) box.replaceChildren(), (parts = []);
        let same = 0;
        while (same < words.length && same < parts.length && parts[same].dataset.word === words[same].trim()) same++;
        for (const old of parts.splice(same)) old.remove();
        box.dataset.who = "saif", box.classList.remove("spoken"), box.classList.add("on");
        const fresh = words.slice(same).map((word) => { const node = h("span.typed", null, ""); node.dataset.word = word.trim(); return [node, [...new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(word)].map((g) => g.segment)]; });
        for (const [node] of fresh) box.append(node), parts.push(node);
        if (talk) (talk.words = words.join("")), refresh();
        const letters = fresh.flatMap(([node, all]) => all.map((letter) => [node, letter]));
        const pace = Math.max(1, Math.ceil(letters.length / 34)); // all of it within half a second, however much it is
        typing = setInterval(() => { for (const [node, letter] of letters.splice(0, pace)) node.textContent += letter; letters.length || clearInterval(typing); }, 16);
      },
      say: (text) => put(text, "jinn", true),
      /** The answer when it is only written: it stays as long as reading it takes. */
      write(text) {
        put(text.replace(/\*\*|`/g, ""), "jinn");
        fade = setTimeout(() => box.classList.remove("on"), 3500 + text.length * 55);
      },
      /** His words leave the line one after the other and go into the Orb: from there the deed comes. */
      give(text) {
        if (small()) return;
        put(text, "saif");
        const { x, y, r } = scene.place();
        const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
        const mine = parts;
        const step = Math.min(38, 620 / mine.length);
        requestAnimationFrame(() => {
          for (const [i, word] of mine.entries()) {
            const at = word.getBoundingClientRect(), dx = x - at.left - at.width / 2, dy = y + r * 0.1 - at.top - at.height / 2;
            word.animate(still ? [{ opacity: 1 }, { opacity: 0 }] : [
              { transform: "none", opacity: 1 },
              { transform: `translate(${dx * 0.22}px, ${dy * 0.3 - 14}px) scale(0.82)`, opacity: 1, offset: 0.4 },
              { transform: `translate(${dx}px, ${dy}px) scale(0.06)`, opacity: 0 },
            ], { duration: 640, delay: 260 + i * step, easing: "cubic-bezier(0.55, 0.06, 0.7, 0.4)", fill: "both" });
          }
          setTimeout(() => scene.pulse("chat", true, 5), 700);
          fade = setTimeout(() => parts === mine && (box.classList.remove("on"), box.replaceChildren()), 940 + mine.length * step);
        });
      },
      /** Lights up the words as they are spoken. part: 0 to 1. */
      follow(part) {
        const upTo = part * parts.length + 0.6;
        parts.forEach((word, i) => word.classList.toggle("past", i < upTo));
      },
      hide(after = 0) {
        clearTimeout(fade);
        fade = setTimeout(() => box.classList.remove("on"), after);
      },
    };
  })();

  // ── Sound levels for the scene (jinn_scene.js) ────────────────────────
  const SOUND_FPS = 30;
  const TONES = [130, 230, 380, 620, 1000, 1650, 2700, 4400];
  /** How strong each tone is in one short piece of sound (Goertzel's method). */
  function tones(samples, from, to, rate) {
    return TONES.map((pitch) => {
      const k = 2 * Math.cos((2 * Math.PI * pitch) / rate);
      let a = 0;
      let b = 0;
      for (let i = from; i < to; i++) {
        const c = samples[i] + k * a - b;
        b = a;
        a = c;
      }
      return Math.sqrt(Math.max(0, a * a + b * b - k * a * b)) / (to - from);
    });
  }
  let voiceLevels = null;
  // What Jinn has really said aloud, and when: only this can come back into the microphone, not what merely stands on the screen.
  const mouth = [];
  function mouthed(text, from, long) {
    mouth.push({ text, from, to: from + long * 1000 });
    if (mouth.length > 40) mouth.shift();
  }
  let levelTimer = 0;
  let lastSpoke = -1e9; // when Jinn's own voice was last in the room
  function hearVoice() {
    const since = voiceLevels ? out.ctx.currentTime - voiceLevels.start : -1, heard = voiceLevels && since >= 0;
    const at = heard ? Math.floor(since * SOUND_FPS) : 0;
    scene.levels.voice = heard ? voiceLevels.loud[at] || 0 : 0;
    wakeMini();
    scene.levels.bands = heard ? voiceLevels.bands[at] || null : talk?.bands || null;
    if (heard) caption.follow(since / voiceLevels.long);
    scene.levels.mic = !talk || heard ? 0 : talk.level;
    if (heard) lastSpoke = performance.now();
    clearTimeout(levelTimer);
    if (voiceLevels || talk) levelTimer = setTimeout(hearVoice, 33);
  }

  // ── Little sounds, so voice mode can be followed without looking ──────
  let ear = null;
  const SOUNDS = {
    on: [[523, 0], [784, 0.09]],
    off: [[784, 0], [523, 0.09]],
    heard: [[660, 0]],
    ask: [[587, 0], [587, 0.13]],
    yes: [[659, 0], [988, 0.08]],
    no: [[392, 0]],
  };
  function sound(name) {
    if (!talk && name !== "off") return;
    ear ??= new AudioContext();
    clearTimeout(ear.rest), (ear.rest = setTimeout(() => ear.suspend(), 2500)); // left open it kept the sound system working all day
    if (ear.state === "suspended") ear.resume();
    for (const [pitch, at] of SOUNDS[name]) {
      const start = ear.currentTime + at + 0.01;
      const tone = ear.createOscillator();
      const volume = ear.createGain();
      tone.type = "sine";
      tone.frequency.setValueAtTime(pitch * 1.5, start);
      tone.frequency.exponentialRampToValueAtTime(pitch, start + 0.03);
      volume.gain.setValueAtTime(0, start);
      volume.gain.linearRampToValueAtTime(0.09, start + 0.004);
      volume.gain.exponentialRampToValueAtTime(0.0001, start + 0.12);
      tone.connect(volume).connect(ear.destination);
      tone.start(start);
      tone.stop(start + 0.14);
    }
  }

  // ── Yes or no, said aloud ─────────────────────────────────────────────
  let question = null; // the open question in voice mode
  const wordSet = (list) => new Set(list.normalize("NFC").split(" "));
  const YES = wordSet("হ্যাঁ হ্যা হাঁ হা জি জ্বি জ্বী হুম ওকে ঠিক আচ্ছা অবশ্যই করো কর করেন করুন দাও দেন এলাও অ্যালাও আলাও এলাউ অ্যালাউ আলাউ ইয়েস yes yeah yep yup ok okay sure allow allowed please do go");
  const NO = wordSet("না নাহ নাই নো নট ডিনাই ডিনাইড ডিনায় ডেনাই বাতিল থামো থামুন থাক লাগবেনা no nope not deny denied don't dont never cancel stop");
  // People do not answer with one word: "হ্যাঁ, তুমি অ্যালাও করতে পারো", "I'm giving you permission",
  // "why not", "সমস্যা নাই". Those are taken out first, so their "not" and "নাই" are no refusal.
  const FINE = /(?:কোনো |কোন )?(?:সমস্যা|অসুবিধা|প্রবলেম|problem|আপত্তি) ?(?:নাই|নেই|না)|\bno (?:problem|issues?|worries)\b|\bwhy not\b|\bi (?:do not|don ?'?t) mind\b|\bnot a problem\b/giu;
  const ALLOWS = /অনুমতি|পার?মিশ[নয]|সম্মতি|রাজি|অ্যাল[াো]?উ|এলাউ|এলাও|আলাও|অ্যাপ্রুভ|এগিয়ে যা|করে ফেল|করতে পার|করতে পারে|করে দাও|করে দে|চালিয়ে যা|\b(?:permission|permit\w*|permitted|approv\w*|go ahead|go on|proceed|do it|do that|do this|you can|you may|carry on|confirm\w*|accept\w*|agree\w*|allow\w*|correct|right|fine|sounds good|of course|absolutely|definitely)\b|লা[ওউ]|\b(?:al+aw|ela[wou])/iu;
  const REFUSES = /[ডদ][িে] ?ন ?[আা]?ই|ডেন আই|(?:দিব|দেব|দিচ্ছি|দিবো|করব|করবা|করবে|করবেন|কইরো|করো|কোরো|দিও|দিয়ো|লাগবে|চাই|দরকার|পাঠি?ও|পাঠাবা) ?না|\b(?:then i|the ni|den[iy]|di ?nai|den+ai|tonight|refus\w*|reject\w*|leave it|forget it|not now|don ?t|do not)\b/iu;
  const ALWAYS = new RegExp("\\balways\\b|every ?time|সব ?সময়|সবসময়|সর্বদা|প্রতিবার|অলওয়েজ".normalize("NFC"), "iu");
  /** true, false, or null when it was neither. A real no wins over everything. */
  function verdict(heard) {
    const said = heard.join(" ").normalize("NFC");
    const fine = FINE.test(said);
    FINE.lastIndex = 0;
    const rest = said.replace(FINE, " ");
    if (REFUSES.test(rest) || rest.split(" ").some((word) => NO.has(word))) return false;
    return fine || ALLOWS.test(rest) || heard.some((word) => YES.has(word)) ? true : null;
  }
  const CLEARLY = wordSet("হ্যাঁ হ্যা হাঁ হা জি জ্বি জ্বী ওকে ঠিক আচ্ছা অবশ্যই ইয়েস yes yeah yep yup ok okay sure allow");
  const PERMITS = /অনুমতি|পার?মিশ[নয]|সম্মতি|রাজি|অ্যাল[াো]?উ|অ্যালাও|এলাউ|এলাও|আলাও|করতে পার|\b(?:permission|permit\w*|approv\w*|go ahead|you can|you may|allow\w*|agree\w*)\b/iu;
  /** “ওটার নাম টেস্ট দাও” holds a “দাও” and is no yes: in a longer sentence the yes has to stand at its beginning. */
  function saidYes(heard) {
    const allow = verdict(heard);
    return allow === true && heard.length > 4 && !heard.slice(0, 3).some((word) => CLEARLY.has(word)) && !PERMITS.test(heard.join(" ")) ? null : allow;
  }
  async function askAloud(card, say, answer, always = false) {
    if (!talk || !say) return;
    const bangla = /[\u0980-\u09ff]/.test(say);
    const open = (question = { card, answer, bangla, always, say, ready: false, unclear: 0 });
    if (!(talk.live?.ready && await talk.live.ask(`${say} ${bangla ? "করব?" : "Is that all right?"}`))) await run?.speaker?.say(`${say} ${bangla ? "করব?" : "Is that all right?"}`);
    if (question !== open || !talk) return;
    open.ready = true;
    sound("ask");
    setState("listen", "Yes or no?");
  }
  async function decide(heard, sound) {
    const open = question;
    const allow = saidYes(heard);
    if (allow !== false && open.always && ALWAYS.test(heard.join(" ").normalize("NFC"))) return open.answer(true, true);
    if (allow !== null) return open.answer(allow);
    if (heard.length >= 5) {
      // Not an answer but something else he wants, for example another name: leave this and do that.
      const said = heard.join(" ");
      const live = talk?.live;
      await open.answer(false);
      if (live && talk?.live && toLive(talk, sound)) return;
      stop();
      return send(said, true);
    }
    if (++open.unclear > 2) return; // the buttons are still there
    open.ready = false;
    await run?.speaker?.say(open.bangla ? "বুঝিনি। করব, হ্যাঁ নাকি না?" : "I did not get that. Yes, or no?");
    if (question === open) (open.ready = true), sound("ask"), setState("listen", "Yes or no?");
  }

  // ── Server ────────────────────────────────────────────────────────────
  const post = (url, body, signal) =>
    fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });

  async function failure(response) {
    const body = await response.json().catch(() => ({}));
    return new Error(body.error || `HTTP ${response.status}`);
  }

  async function* events(response) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let pending = "";
    for (;;) {
      const { done, value } = await reader.read();
      pending += done ? decoder.decode() : decoder.decode(value, { stream: true });
      const lines = pending.split("\n");
      pending = done ? "" : lines.pop();
      for (const line of lines) if (line.trim()) yield JSON.parse(line);
      if (done) return;
    }
  }

  // ── Speaking: each sentence is spoken as soon as it is written ────────
  // Every piece is laid end to end on one clock, so between two sentences there is a breath and no
  // hole. Browsers only allow sound that starts from a key press or click, so it is opened then.
  const out = { ctx: null, gain: null, ends: 0, now: null }; // now: the piece that is heard at this moment
  const unlockSound = () => {
    if (!out.ctx) {
      out.ctx = new AudioContext({ latencyHint: "playback" });
      out.gain = out.ctx.createGain();
      out.gain.connect(out.ctx.destination);
    }
    if (out.ctx.state !== "running") out.ctx.resume().catch(() => {});
  };
  const volume = (to, long = 0.12) => out.gain && out.gain.gain.setTargetAtTime(to, out.ctx.currentTime, long / 3);

  /** Loudness and tones of a 16-bit WAV, for the Orb. */
  async function loudness(blob) {
    const data = await blob.arrayBuffer();
    const rate = new DataView(data).getUint32(24, true);
    let samples = Float32Array.from(new Int16Array(data.slice(44)), (v) => v / 32768);
    // The silence before and after the words goes: the breath between two sentences is made here, always the same.
    let from = 0, to = samples.length;
    while (from < to && Math.abs(samples[from]) < 0.012) from++;
    while (to > from && Math.abs(samples[to - 1]) < 0.012) to--;
    samples = samples.subarray(Math.max(0, from - Math.round(rate * 0.02)), Math.min(samples.length, to + Math.round(rate * 0.05)));
    const step = Math.floor(rate / SOUND_FPS);
    const loud = [];
    const bands = [];
    for (let i = 0; i + step <= samples.length; i += step) {
      let sum = 0;
      for (let j = i; j < i + step; j += 4) sum += samples[j] ** 2;
      loud.push(Math.min(1, Math.sqrt((sum * 4) / step) * 4.2));
      bands.push(tones(samples, i, i + step, rate));
    }
    // High tones are always weaker, so each one is measured against its own loudest moment.
    const most = TONES.map((_, t) => Math.max(1e-4, ...bands.map((b) => b[t])));
    return { loud, samples, rate, bands: bands.map((b) => b.map((v, t) => Math.sqrt(v / most[t]))) };
  }

  // When a voice is heard while Jinn speaks, Jinn first only speaks softer: a cough, a chair or its own
  // echo must not break the sentence. Only when words of his have been understood does it stop.
  let held = null;
  function hold() {
    if (held) return;
    held = { before: [page.dataset.orb, label], at: performance.now() };
    held.over = new Promise((resolve) => (held.end = resolve));
    volume(0.3);
    held.back = setTimeout(goOn, 6000); // never stay soft for nothing
  }
  function goOn() {
    if (!held) return;
    const { before, end, back } = held;
    clearTimeout(back);
    held = null;
    if (run || !talk) volume(1, 0.3); // after "stop" the rest of the sentence must not come up again for a moment
    else setTimeout(() => held || volume(1, 0.02), 100);
    if (run) setState(...before);
    else if (talk) rest();
    end();
  }

  // ── One mouth ─────────────────────────────────────────────────────────
  // Two voices can come from here: the one of this computer, and the one of Live. They have one mouth between them (29 Dec
  // 2026: "two voices come at the same time"). Whoever wants to speak waits until the other has ended, and Live, which is
  // answering him this moment, goes first. What Live was saying stays in this one row also when its line is laid anew.
  const lips = { playing: [], ends: 0 };
  const own = () => Boolean(out.ctx) && out.ends > out.ctx.currentTime + 0.05; // the voice of this computer is heard now
  async function quietLips(signal) {
    while (lips.playing.length && !signal.aborted) await new Promise((go) => setTimeout(go, 70));
  }
  /** While Live is on it says everything, so that there is one voice only. Gives false when Live is not there. */
  function liveSays(text) {
    const line = talk?.live?.ready && talk.live.line;
    if (!line || line.readyState !== 1) return false;
    line.send(JSON.stringify({ do: "text", text: `[program] Tell him this now, in his language, in one short sentence: ${text}` }));
    return true;
  }

  // How long making a voice takes, for each second of voice, on this laptop and right now. Learned from every piece.
  let effort = Math.min(1.5, Math.max(0.2, Number(recall("jinn.effort", "0.5")) || 0.5));
  const BREATH = { ".": 0.2, "!": 0.2, "?": 0.24, "।": 0.2, ",": 0.09, ";": 0.12, ":": 0.14 };
  async function play(ready, speaker, text) {
    const levels = await ready;
    if (speaker.signal.aborted) return;
    // A slow moment: a little more silence before the first word is better than a hole after every sentence.
    if (effort > 0.75 && speaker.next && out.ctx && out.ends < out.ctx.currentTime) await Promise.race([speaker.next.catch(() => {}), new Promise((go) => setTimeout(go, Math.min(800, (effort - 0.6) * 1800)))]);
    if (speaker.signal.aborted) return;
    unlockSound();
    if (out.ctx.state !== "running") await Promise.race([out.ctx.resume(), new Promise((go) => setTimeout(go, 1500))]);
    if (out.ctx.state !== "running") throw new Error("the sound could not be started");
    await quietLips(speaker.signal);
    if (speaker.signal.aborted) return;
    const buffer = out.ctx.createBuffer(1, levels.samples.length, levels.rate), source = out.ctx.createBufferSource();
    buffer.copyToChannel(levels.samples, 0);
    source.buffer = buffer;
    source.connect(out.gain);
    const start = Math.max(out.ctx.currentTime + 0.012, out.ends);
    out.ends = start + buffer.duration + (BREATH[text.trim().at(-1)] ?? 0.02);
    const finished = new Promise((resolve) => ((speaker.endSound = resolve), (source.onended = resolve)));
    try {
      source.start(start);
      const mine = (voiceLevels = { ...levels, start, long: buffer.duration });
      mouthed(text, performance.now() + (start - out.ctx.currentTime) * 1000, buffer.duration);
      music.room(true);
      hearVoice();
      setTimeout(() => talk && voiceLevels === mine && caption.say(text), Math.max(0, (start - out.ctx.currentTime) * 1000));
      if (!held) speaker.onStart();
      await finished;
      if (voiceLevels === mine) voiceLevels = null;
    } finally {
      if (speaker.signal.aborted) {
        const now = performance.now();
        mouth.forEach((one) => (one.to = Math.min(one.to, now)));
        out.gain.gain.cancelScheduledValues(0), volume(0, 0.05);
        source.stop(out.ctx.currentTime + 0.06);
        out.ends = 0, voiceLevels = null;
        setTimeout(() => volume(1, 0.02), 70);
      }
      if (!voiceLevels) music.room(false);
      if (talk?.learned > 100) remember("jinn.echoes", talk.echoes.toFixed(4));
    }
  }
  let online = settings.voice_online, toldVoice = -1e9; // whether the last sentence was read by the online voice
  function makeSpeaker(onStart) {
    const abort = new AbortController();
    let queue = Promise.resolve();
    let making = Promise.resolve();
    let pending = "";
    let waiting = 0; // pieces not yet spoken
    const speaker = { signal: abort.signal, onStart, endSound: null, error: null };

    let listed = 0, left = "", nth = 0, sizes = 0;
    // While one piece is heard the next one is made, and that takes half as long as it lasts, on a hot
    // laptop more. So the pieces grow: a long one right after a short beginning left 1.7 seconds of silence.
    const cut = (text) => {
      // How much longer than the last one a piece may be, so that it is ready in time: the slower the making, the less.
      const grow = Math.min(1.6, 0.92 / effort);
      const most = online ? 260 : nth ? Math.max(38, Math.min(270, (sizes || 60) * grow)) : effort > 0.28 ? 36 : 81; // the first piece is short where the voice takes its time: the sound begins sooner
      if (text.length <= most) return [text, ""];
      const ends = (rule) => [...text.slice(0, most).matchAll(rule)].map((m) => m.index + 1).filter((i) => i > 18).at(-1);
      const at = ends(/[.!?।,;:](?=\s)/gu) || ends(/\s(?=(?:and|or|but|because|so|which|while|then|আর|এবং|কিন্তু|তাই|তারপর)\s)/gu);
      if (at) return [text.slice(0, at).trim(), text.slice(at).trim()];
      // No comma to cut at. On a quick computer the whole sentence stays together; on a slow one a cut between two words,
      // best before a small one, is not heard, but a piece that is made too late is a hole of seconds.
      if (nth && effort > 0.6 && text.length > most * 1.3) {
        const gaps = [...text.slice(0, most).matchAll(/\s(?=(?:for|to|from|with|in|on|at|of|that|the|by|as|when|if|থেকে|জন্য|সঙ্গে|সাথে|যে)\s)/gu)].map((m) => m.index).filter((i) => i > most * 0.5), i = gaps.at(-1) ?? text.lastIndexOf(" ", most);
        if (i > 18) return [text.slice(0, i).trim(), text.slice(i).trim()];
      }
      return [text, ""];
    };
    const say = (text, last = false) => {
      // A long list is seen on the screen; only its beginning is read aloud.
      if (/^\s*(?:[\d০-৯]{1,3}[.)]|[-*•])\s/.test(text) && ++listed > 3) return;
      // Very short pieces are said together with the next one: a breath after every few words sounds broken.
      text = left ? `${left} ${text}` : text;
      left = "";
      if (!waiting) nth = 0;
      if (!last && text.length < (!waiting ? 20 : nth < 2 ? 30 : 55)) return void (left = text);
      if (!/[\p{L}\p{N}]/u.test(text)) return;
      const [now, later] = cut(text);
      sizes = now.length;
      speak(now), nth++;
      if (later) say(later, last);
    };
    const speak = (text, soft = false) => {
      // One after the other: side by side they took each other's processor, and the second sentence came before the first.
      // And not while he talks into it: then his words need the processor, and the next sentence is perhaps never said.
      let began = 0;
      const sound = making.catch(() => {}).then(() => !soft && held?.over).then(() => ((began = performance.now()), post("/api/speak", { text, ...voices() }, abort.signal))).then(async (response) => {
        if (!response.ok) throw await failure(response);
        const read = response.headers.get("X-Jinn-Voice") === "online", why = response.headers.get("X-Jinn-Why");
        if (online && !read && why && performance.now() - toldVoice > 6e5) (toldVoice = performance.now()), note(`This computer's own voice speaks now: ${why}`, true); // he asked nine times why the voice had changed (1 Jan 2027)
        online = read;
        const made = await loudness(await response.blob()), took = (performance.now() - began) / 1000, long = made.samples.length / made.rate;
        if (long > 1 && took > 0.25) (effort += (Math.min(1.5, took / long) - effort) * 0.4), remember("jinn.effort", effort.toFixed(2)); // quicker than that it was only kept from before
        return made;
      });
      sound.catch(() => {}); // reported below, in order
      making = sound;
      waiting++;
      if (waiting === 2) speaker.next = sound;
      queue = queue.then(async () => {
        try {
          if (abort.signal.aborted || speaker.error) return;
          speaker.soft = soft;
          await play(sound, speaker, text);
        } catch (error) {
          if (!abort.signal.aborted) speaker.error = error;
        } finally {
          waiting--;
        }
      });
    };
    speaker.add = (text) => {
      pending += text;
      // A sentence is complete once something follows it, so "3.5" is not cut, nor "1." in a list.
      for (let m; (m = pending.match(/^[\s\S]*?(?:(?<!(?:^|\n)\s*[\d০-৯]{1,2})[.!?।]+(?=\s)|\n)/)); ) {
        say(m[0].trim());
        pending = pending.slice(m[0].length);
      }
      // With nothing left to say, a long sentence starts at its first comma instead of its end.
      const part = waiting < 2 && pending.match(/^[\s\S]{28,}?[,;:](?=\s)/);
      if (part) {
        say(part[0].trim());
        pending = pending.slice(part[0].length);
      }
    };
    speaker.filler = (text) => !waiting && !pending && speak(text, true); // only into silence
    speaker.finish = () => {
      say(pending.trim(), true);
      pending = "";
      return queue;
    };
    speaker.say = (text) => {
      pending += `\n${text}`;
      return speaker.finish();
    };
    speaker.stop = () => {
      abort.abort();
      speaker.endSound?.();
    };
    return speaker;
  }

  // ── Music and videos: make room for voices ────────────────────────────
  const music = (() => {
    let state = { playing: false, earphones: false };
    let low = false;
    const ask = async (body) => {
      try {
        state = await (body ? post("/api/sounds", body) : fetch("/api/sounds")).then((response) => response.json());
      } catch {
        /* the server says elsewhere that it is gone */
      }
      return state;
    };
    // While he looks at his space, the record in Music turns only when music really plays, so that is asked too.
    setInterval(() => (talk || run || stage.now === "space") && !document.hidden && ask(), 2500);
    window.jinn.song = () => state.playing;
    return {
      now: () => ask(),
      /** Whether the microphone hears the music too. */
      get loud() {
        return state.playing && !state.earphones;
      },
      get playing() {
        return state.playing;
      },
      /** Turn it down while Jinn talks, and back up a moment after. */
      room(on) {
        clearTimeout(low);
        if (on) state.playing && ask({ low: true });
        else low = setTimeout(() => !voiceLevels && ask({ low: false }), 700);
      },
    };
  })();

  // ── The Orb and its glass, said in words ──────────────────────────────
  // Only Saif decides whether Jinn is in the glass or out of it.
  // The voices: button, list and words all use the same ones.
  const ENGLISH = [
    ["grace", "Grace", "A woman, natural", "", /\bgrace\b|গ্রেস/iu],
    ["linda", "Linda", "A woman, natural", "", /\blinda\b|লিন্ডা/iu],
    ["arthur", "Arthur", "A man, natural", "", /\barthur\b|আর্থার/iu],
    ["henry", "Henry", "A man, natural", "", /\bhenry\b|হেনরি/iu],
  ];
  const VOICES = [
    ["nodi", "Nodi", "A woman, the clearest", "নদী", /নদী|নদি|\bn[ao]di\b/iu],
    ["swara", "Swara", "A woman, the first voice", "সোয়ারা", /সোয়ারা|সোয়ার|সয়ারা|স্বরা|সোরা|\bs(?:w|o|ow|ou|oa)a?ra\b|(?:আগের|পুরোনো|পুরানো|পুরনো) (?:ভয়েস|গলা|কণ্ঠ)|\bold voice\b/iu],
    ["tara", "Tara", "A woman", "তারা", /তারা|\btara\b/iu],
    ["akash", "Akash", "A man", "আকাশ", /আকাশ|\bakash\b/iu],
    ["rafi", "Rafi", "A man", "রাফি", /রাফি|\brafi\b/iu],
  ].map((voice) => voice.map((x) => (typeof x === "string" ? x.normalize("NFC") : new RegExp(x.source.normalize("NFC"), x.flags))));
  const VOICE_WORD = new RegExp("(?:ভয়েস|গলা|কণ্ঠ|\\bvoice\\b)".normalize("NFC"), "iu");
  const VOICE_CHANGE = new RegExp("বদল|পাল্ট|চেঞ্জ|চেইঞ্জ|সিলেক্ট|সেট|দাও|দেও|করো|চালু|\\b(?:change|switch|use|select|set|pick)\\b".normalize("NFC"), "iu");
  const ANY_VOICE = new RegExp("(?:ভয়েস|কণ্ঠ|তোমার গলা).{0,16}(?:বদল|পাল্ট|চেঞ্জ|চেইঞ্জ|সিলেক্ট|সুইচ)|\\b(?:change|switch|select|pick)\\b.{0,12}\\bvoice\\b(?! (?:message|note|over))".normalize("NFC"), "iu");
  const VOICE_BAD = /\byour\b.{0,24}\bvoice\b.{0,24}\b(?:not (?:so |very |that )?(?:good|nice|clear)|bad|odd|weird|robotic|terrible)\b|\b(?:don.?t|do not) like your\b.{0,12}\bvoice\b/iu;
  // One person speaks: a man stays a man when the answer goes from Bangla to English, and when this computer has to
  // speak for Live (29 Dec 2026: "the man's voice turns into a woman's in the middle").
  const MEN = new Set(["arthur", "henry", "akash", "rafi", "Charon", "Orus", "Puck", "Fenrir"]);
  const PAIR = { arthur: "akash", akash: "arthur", henry: "rafi", rafi: "henry", grace: "nodi", nodi: "grace", linda: "tara", tara: "linda", swara: "grace" };
  function voices() {
    const man = settings.live || settings.voice_online ? MEN.has(settings.live_voice) : MEN.has(voiceBn);
    return { voice: MEN.has(voiceBn) === man ? voiceBn : man ? "akash" : "nodi", english: MEN.has(voiceEn) === man ? voiceEn : man ? "arthur" : "grace" };
  }
  function useVoice(id) {
    const english = ENGLISH.some((one) => one[0] === id);
    if (english) voiceEn = id;
    else voiceBn = id;
    if (MEN.has(voiceEn) !== MEN.has(voiceBn)) english ? (voiceBn = PAIR[id]) : (voiceEn = PAIR[id]);
    remember("jinn.voice.en", voiceEn), remember("jinn.voice.bn", voiceBn);
    refresh();
  }
  function voiceWords(said) {
    if (VOICE_BAD.test(said)) return `Then pick another one. In English there are ${ENGLISH.map((voice) => voice[1]).join(", ")}, in Bangla ${VOICES.map((voice) => voice[1]).join(", ")}. Say for example: use the Arthur voice. You can hear them all in Settings, Voice.`;
    if (!VOICE_WORD.test(said) || !VOICE_CHANGE.test(said) || said.split(/\s+/).length > 14) return "";
    const bangla = /[\u0980-\u09ff]/.test(said);
    const chosenOne = [...ENGLISH, ...VOICES].find((voice) => voice[4].test(said));
    if (!chosenOne && !ANY_VOICE.test(said)) return ""; // a sore throat, or a voice message
    if (!chosenOne) return bangla ? `কোন গলাটা চান? ${VOICES.map((voice) => voice[3]).join(", ")}, আর ইংরেজির জন্য ${ENGLISH.map((voice) => voice[1]).join(", ")}। নামটা বলে বলুন, যেমন আকাশের ভয়েস দাও।` : `Which one? For English ${ENGLISH.map((voice) => voice[1]).join(", ")}, for Bangla ${VOICES.map((voice) => voice[1]).join(", ")}. Say for example: use the Arthur voice.`;
    useVoice(chosenOne[0]);
    if (!chosenOne[3]) return bangla ? `ঠিক আছে, এখন থেকে আমার ইংরেজি গলা ${chosenOne[1]}।` : `All right. This is ${chosenOne[1]}, my English voice from now on.`;
    return bangla ? `ঠিক আছে, এখন থেকে ${chosenOne[3]}র গলায় কথা বলব।`.replace("আকাশর", "আকাশের") : `All right. My Bangla voice is ${chosenOne[1]} now.`;
  }

  // Where he was last: the thing an act touched, or the card he kept.
  let last_ = JSON.parse(recall("jinn.here", "null"));
  const been = (one) => one?.kind && remember("jinn.here", JSON.stringify((last_ = { at: one.at || "", kind: one.kind, file: one.file || "" })));
  function whereWeAre(bn) {
    if (stage.now !== "space") look("space");
    const { at = "", kind = "folder", file = "" } = last_ || {};
    setTimeout(() => stage.here({ at, kind, file }), 900); // first the map comes up
    const place = at ? at.split("/").join(bn ? "-এর ভেতরে " : ", then ") : bn ? "আপনার হোম ফোল্ডার" : "your home folder";
    return !last_ ? (bn ? "এখনো কোনো ফাইলে হাত দিইনি। এই হলো আপনার পুরো কম্পিউটার।" : "We have not touched a file yet. This is your whole computer.") : bn ? `আমরা এখানে: ${place}${file ? `। শেষ ধরেছিলাম ${file}` : ""}।` : `We are here: ${place}${file ? `. The last thing was ${file}` : ""}.`;
  }
  const HERE = /\bwhere (?:are we|am i|is (?:this|that|the) file)\b|কোথায় (?:আছি|আছে এটা|আমরা)|আমরা (?:এখন )?কোথায়|কোন (?:জায়গায়|ফোল্ডারে) আছি/i;
  const ASIDE = [[/^(?:jinn,? )?(?:go|step|move|stay) (?:to the side|aside|away)\b|সাইডে (?:যাও|থাকো|থাক)|সরে যাও/i, true], [/^(?:jinn,? )?(?:come (?:back|here|forward)|show yourself)\b|সামনে (?:আসো|এসো)|ফিরে (?:আসো|এসো)/i, false]];
  /** What it learned, only in numbers that were really measured. */
  function learnedWords(bn) {
    const own = grown?.school?.own || [], a = own[0], b = own.at(-1), taught = grown?.school?.taught || 0, passed = grown?.school?.passed || 0;
    const layer = b ? (bn ? ` কোন কথায় কোন কাজ, সেটার পরীক্ষায় এখন ${b.of}-এ ${b.right}।` : ` In the exam about what your wishes mean I now get ${b.right} of ${b.of}${own.length > 1 ? `, first it was ${a.right} of ${a.of}` : ""}.`) : "";
    return bn ? `এই যে, দিন ধরে যা শিখেছি। ${grown?.notes ?? 0}টা যাচাই করা নোট আছে, আর ${taught}টা পাঠের ${passed}টা কাজে লেগেছে।${layer}` : `Here it is, day by day. I have ${grown?.notes ?? 0} checked notes, and ${passed} of ${taught} lessons helped.${layer}`;
  }
  // ── What lies open inside Jinn is put down and taken up again by its name ──
  // "Minimize the download", he said on 28 Dec 2026, with a folder open here, and Jinn looked for a window of another
  // program. So this is asked first, by the page that knows what is open. Anything else goes on to the server.
  const tray = window.jinn.makeTray({ h, icon, still: matchMedia("(prefers-reduced-motion: reduce)").matches, small, changed: () => refresh() });
  /** What of the tray stands on the screen now. It is asked again and again, because words, hands and other buttons open things too. */
  function trayNow() {
    if (!tray.panel.isConnected) return;
    if (small()) tray.toggle(false), tray.quiet();
    const paper_ = (which) => !paper.hidden && paper.dataset.is === which && paper;
    $("near-talk")?.setAttribute("aria-pressed", String(page.classList.contains("talking")));
    tray.see({ space: stage.now === "space", mind: stage.now === "mind", plans: stage.now === "plans", bench: stage.now === "bench", talk: page.classList.contains("talking") && $("talk"), report: paper_("report"), manual: paper_("manual"), terminal: !$("terminal").hidden && $("terminal"), web: rooms.web.on && document.getElementById("web") });
  }
  setInterval(() => (trayNow(), document.body.contains(inside.bar) && inside.show()), 160);
  let lifted = false; // a window moves
  const panes = window.jinn.makePanes({
    h, note: (text) => note(text), small, still: matchMedia("(prefers-reduced-motion: reduce)").matches,
    area() { // the free room: beside the dock, the conversation and the plan of a task
      const { left, right, bottom } = scene.home(), plan = $("goal"), more = plan?.classList.contains("on") && !plan.hidden ? plan.offsetWidth + 24 : 0, x = left + (left ? 10 : 18) + more;
      const asks = sheetKind && sheetKind !== "note" && sheet.parentNode === bar ? bar.getBoundingClientRect().top - 10 : Infinity; // a question stands above the bar: the windows give way to it
      return { x, y: 18, w: Math.max(320, right - x - 18), h: Math.max(240, Math.min(bottom - 14, asks) - 18) };
    },
    down: (kind) => inside.put(kind), up: (kind) => inside.arrange("front", kind), shut: (kind) => inside.arrange("close", kind),
    moving: (on) => { if (lifted === on) return; (lifted = on), rooms.web.on && refresh(); if (!on) rooms.web.frame(); },
    changed: () => inside.show?.(),
  });
  const inside = (() => {
    const kept = [], ids = {};
    let count = 0;
    const HOLDS = { web: "web", folder: "shelf", file: "lens", pictures: "gallery", code: "coder", scribe: "scribe", lu: "lu", tree: "tree", report: "paper", terminal: "terminal", lesson: "coach" }; // the element of each kind
    for (let n = 2; n <= MANY; n++) (HOLDS[`folder${n}`] = `shelf${n}`), (HOLDS[`file${n}`] = `lens${n}`);
    const dock = window.jinn.makeDock({ h, icon, still: matchMedia("(prefers-reduced-motion: reduce)").matches, press: (one) => pressSign(one), close: (one) => closeSign(one), all: () => harbour() });
    const FOLDER = "folder|downloads?|documents?|pictures?|photos?|music|videos?|desktop|files?|ফোল্ডার|ডাউনলোড|ডকুমেন্ট|পিকচার|ছবি|মিউজিক|ভিডিও";
    /** Everything that is open here, the uppermost first: its name, the words for it, how it closes and how it comes back. */
    const open = () => {
      const view = stage.now, names = { space: "Space", mind: "Mind", bench: "Bench" };
      return [
        ...board.lenses.filter((lens) => lens.card).map((lens) => { const { card } = lens; return { kind: lens.kind, name: card.title || card.name, place: card.folder ? `${card.folder}/${card.name}` : card.name, words: `file|picture|photo|image|document|card|page|video|ফাইল|ছবি|কার্ড${/^html?$/.test(card.kind) ? "|web ?(?:page|site)|site|blog|portfolio|ওয়েব ?(?:সাইট|পেজ)|পেজ" : ""}`, close: () => lens.close(), gone: () => (lens.close(), !board.shelf.on && board.alone && setTimeout(() => board.lens.card || board.clear(), 260)), back: (kind) => board.lenses[nth(kind || lens.kind)].open(card, null) }; }), // closed by a word: the card that it lay on goes too
        rooms.gallery.on && { kind: "pictures", name: "Pictures", words: "pictures?|photos?|images?|screen ?shots?|gallery|folder|ছবি|স্ক্রিনশট|গ্যালারি", back: rooms.gallery.keep(), close: () => rooms.gallery.close() },
        rooms.coder.on && { kind: "code", name: "Edith", words: "code|edith|এডিথ|ইডিথ|coding(?: agent)?|agent|কোড(?:িং)?|এজেন্ট", back: rooms.coder.keep(), close: () => rooms.coder.close() },
        rooms.scribe.on && { kind: "scribe", name: rooms.scribe.name, words: "code (?:writing |window)|live code|কোডের জানালা|কোড লেখা", back: rooms.scribe.keep(), close: () => rooms.scribe.close() },
        rooms.lu.on && { kind: "lu", name: "LU", words: "lu|el ?you|এলইউ|এল ইউ|লু|local agent", back: rooms.lu.keep(), close: () => rooms.lu.close() },
        rooms.tree.on && { kind: "tree", name: rooms.tree.name, words: "tree|branches|mind ?map|ট্রি|গাছ|ডালপালা", back: rooms.tree.keep(), close: () => rooms.tree.close() },
        rooms.web.on && { kind: "web", name: rooms.web.now.title || "Web", url: rooms.web.now.url, words: "web(?: ?(?:page|site))?|browser|internet|page|site|youtube|ওয়েব|ব্রাউজার|ইন্টারনেট|পেজ", close: () => rooms.web.close(), back: () => rooms.web.open() },
        ...board.shelves.filter((shelf) => shelf.on).map((shelf) => { const place = shelf.path; return { kind: shelf.kind, name: place.split("/").at(-1) || "Home", place: place || "home", words: FOLDER, close: () => shelf.close(), back: (kind) => board.shelves[nth(kind || shelf.kind)].open(place || "home") }; }),
        coach.on && { kind: "lesson", name: "Hand training", words: "camera|instructions?|instruction (?:and camera )?section|lesson|training|hand training|gestures?|signs|ক্যামেরা|ট্রেনিং|পাঠ|নির্দেশনা", close: () => coach.close(), back: () => coach.open() },
        ["settings", "key"].includes(sheetKind) && { kind: "settings", name: "Settings", words: "settings?|sheet|সেটিংস|সেটিং", close: closeSheet, back: () => go("main") },
        !paper.hidden && { kind: "report", name: paper.getAttribute("aria-label") || "Report", words: "report|manual|paper|রিপোর্ট|ম্যানুয়াল", close: () => (paper.hidden = true), back: () => (paper.hidden = false) },
        !$("terminal").hidden && { kind: "terminal", name: "Terminal", words: "terminal|টার্মিনাল", close: showTerminal, back: showTerminal },
        page.classList.contains("talking") && { kind: "talk", name: "Conversation", words: "conversation|chat|talk|messages?|কথাবার্তা|চ্যাট|আলাপ", close: () => converse(false), back: () => converse(true) },
        names[view] && { kind: view, name: names[view], words: `${view}|map|brain|model|view|${{ space: "স্পেস|ম্যাপ", mind: "মাইন্ড|ব্রেইন", bench: "বেঞ্চ|মডেল" }[view]}`, close: () => look(view), back: () => stage.now === view || look(view) },
      ].filter(Boolean).map((one, i) => [one, panes.list.findIndex((p) => p.kind === one.kind), i]).sort((a, b) => (a[1] < 0 ? 99 : a[1]) - (b[1] < 0 ? 99 : b[1]) || a[2] - b[2]).map(([one]) => one); // the one that he touched last comes first
    };
    /** The dock shows what is open and what was put down, each in the place where it first stood. */
    let order = [];
    function show() {
      for (let i = kept.length - 1; i >= 0; i--) if (["space", "mind", "bench", "talk"].includes(kept[i].kind) && (kept[i].kind === "talk" ? page.classList.contains("talking") : stage.now === kept[i].kind)) kept.splice(i, 1); // it stands there again, however it was opened: no second sign for it
      const list = small() ? [] : open().filter((one) => one.kind !== "talk" && one.kind !== "settings" && !$(HOLDS[one.kind])?.classList.contains("tucking")), front = panes.front;
      for (const kind of Object.keys(ids)) if (!list.some((one) => one.kind === kind)) delete ids[kind];
      for (const one of list) ids[one.kind] ||= `${one.kind}${++count}`;
      const all = [...list.map((one) => ({ id: ids[one.kind], kind: root(one.kind), key: one.kind, name: one.name, state: one.kind === front || (!panes.list.length && one.kind === stage.now) ? "front" : "open" })), ...(small() ? [] : kept.map((k) => ({ id: k.id, kind: root(k.kind), key: k.kind, name: k.kind === "scribe" ? rooms.scribe.name : k.name, state: "down" })))].map((one) => (one.kind === "scribe" ? { ...one, work: rooms.scribe.state } : one));
      order = [...order.filter((id) => all.some((one) => one.id === id)), ...all.map((one) => one.id).filter((id) => !order.includes(id))];
      dock.see((shown_ = order.map((id) => all.find((one) => one.id === id))));
    }
    /** “Open the harbour”: what is open and what waits, as a tree. */
    let shown_ = [];
    async function harbour() {
      show();
      const { windows = [] } = await fetch("/api/space").then((r) => r.json()).catch(() => ({}));
      dock.harbour(shown_, windows, (w) => post("/api/space", { window: w.id }).then((r) => r.ok || note("That window is closed.", true)));
    }
    function pressSign(one) {
      if (one.state === "down") return void up(kept.find((k) => k.id === one.id));
      const now = open().find((o) => o.kind === one.key);
      if (!now) return;
      if (one.state === "front") return down(now);
      if (TILES.includes(one.kind)) panes.act("front", one.key);
      show();
    }
    function closeSign(one) {
      if (one.state === "down") return void (kept.splice(kept.findIndex((k) => k.id === one.id), 1), show());
      const now = open().find((o) => o.kind === one.key);
      gone_(now), (now?.gone || now?.close)?.(), setTimeout(show, 30);
    }
    /** A window that he closed by mistake comes back: Ctrl+Shift+T, or “bring it back”. */
    const closed = [], gone_ = (one) => one?.back && one.kind !== "settings" && (closed.push({ name: one.name, back: one.back, at: performance.now() }), closed.length > 8 && closed.shift());
    const reopen = () => { const one = closed.pop(); if (one) one.back(), setTimeout(show, 60); return one; };
    addEventListener("keydown", (event) => { if (event.ctrlKey && event.shiftKey && event.key.toLowerCase() === "t" && !small()) { event.preventDefault(); if (!reopen()) note("Nothing was closed that could come back."); } });
    /** Something new of this kind begins: the old one that waits in the dock is not kept beside it. */
    const fresh = (kind) => { for (let i = kept.length - 1; i >= 0; i--) if (kept[i].kind === kind) kept.splice(i, 1); };
    const drop = (one) => { const i = kept.findIndex((k) => k === one || (root(k.kind) === root(one.kind) && k.name === one.name && (k.place || "") === (one.place || ""))); if (i >= 0) kept.splice(i, 1); };
    /** A free place for one more folder or file. When four of them stand here, the one he left longest ago goes down. */
    function room_(kind) {
      const all = kind === "folder" ? board.shelves : board.lenses, on = (one) => (kind === "folder" ? one.on : one.card);
      const free = all.find((one) => !on(one));
      if (free) return free.kind;
      const last = panes.list.filter((p) => root(p.kind) === kind).at(-1)?.kind || all[0].kind;
      return put(last), last;
    }
    const CORNER = /(?:from|at|on|in)(?: the| my)? (?:(?:bottom|left|lower|down|corner|side|screen)[ -]?)+$|^নিচ(?:ের|ে)? ?(?:বাম|বাঁ)?(?: পাশের| দিকের)? /;
    /** A room that closes slowly is still there for a moment: until it is hidden nobody may take it for a new window. */
    const untuck = (node, n = 0) => setTimeout(() => (node.hidden || !node.isConnected || n > 3 ? node.classList.remove("tucking") : untuck(node, n + 1)), n ? 160 : 420);
    function down(one) {
      const { kind, name, back, words, place } = one, node = $(HOLDS[kind]), box = node?.getBoundingClientRect(), id = ids[kind] || `${kind}${++count}`;
      drop(one), delete ids[kind], tray.down(kind);
      if (node) node.classList.add("tucking"), untuck(node); // it is gone at once: its sign takes over
      one.close(), kept.push({ id, kind, name, back, words, place }), kept.length > 12 && kept.shift(), show(), panes.look(), dock.run(id, box);
    }
    function up(one) {
      if (!one) return;
      drop(one);
      const same = open().find((o) => o.kind === one.kind);
      if (same && ["folder", "file"].includes(root(one.kind))) one.kind = room_(root(one.kind)); // its place was taken meanwhile: it gets another
      else if (same) down(same); // two of one kind share one window: the one goes down, the other comes
      $(HOLDS[one.kind])?.classList.remove("tucking"), one.back(one.kind), (ids[one.kind] = one.id);
      setTimeout(() => { const node = $(HOLDS[one.kind]); show(), node && !node.hidden && dock.run(one.id, node.getBoundingClientRect(), true); }, 40);
    }
    /** Everything that is open goes down, or is closed. Nothing that was put down is lost. */
    const allDown = (but = []) => { const list = open().filter((o) => o.kind !== "talk" && !but.includes(o.kind)); list.reverse().forEach((o) => (o.kind === "settings" ? o.close() : down(o))); return list.length; };
    const allShut = () => { const list = open().filter((o) => o.kind !== "talk"); list.forEach(gone_), kept.splice(0); list.forEach((o) => (o.gone || o.close)()); setTimeout(show, 60); return list.length; };
    /** What the server asks for (windows_inside): a side, the front, the whole room, down, closed, everything tidy. */
    function arrange(what, kind = "") {
      if (what === "harbour") return void harbour();
      if (what === "harbour closed") return dock.shutHarbour();
      if (what === "all down") return allDown();
      if (what === "all closed") return allShut();
      if (what.startsWith("only")) { // “everything but the web”
        if (!open().some((o) => o.kind === kind)) up(kept.findLast((k) => k.kind === kind));
        const others = open().filter((o) => o.kind !== kind && o.kind !== "talk");
        return others.forEach((o) => (what === "only closed" || o.kind === "settings" ? (o.gone || o.close)() : down(o)));
      }
      if (what === "all up") return [...kept].slice(-6).forEach((k) => up(k));
      kind ||= panes.front || open()[0]?.kind || "";
      const waits = kept.findLast((k) => k.kind === kind || k.name === kind), now = open().find((o) => o.kind === kind);
      if (waits && !now && what !== "close") up(waits);
      const one = now || waits;
      if (what === "down") return now && down(now);
      if (what === "close") return now ? (gone_(now), (now.gone || now.close)()) : waits && closeSign({ id: waits.id, state: "down" });
      setTimeout(() => panes.act(what, one?.kind || kind), waits && !now ? 420 : 0);
    }
    /** Several windows at once, each where he wants it: {items: [{key} | {folder} | {file: card}], boxes: [[x, y, w, h] in parts of the room], rest}.
        What is not open yet is opened, what waits in the dock comes up, and what he did not name goes down into the dock. */
    let laying = 0;
    async function layout({ items, boxes, rest = "down", side = "" }) {
      const mine = ++laying, keys = [];
      if (small()) setShape("full"), await new Promise((go) => setTimeout(go, 700));
      if (panes.whole) panes.act("small");
      const has = (key) => open().some((o) => o.kind === key);
      for (const one of items) {
        let key = one.key || "";
        if (!key || !has(key)) {
          const waits = kept.findLast((k) => (one.id ? k.id === one.id : key ? k.kind === key && (!one.name || k.name === one.name) : k.place === (one.folder ?? (one.file ? [one.file.folder, one.file.name].filter(Boolean).join("/") : null))));
          if (waits) up(waits), (key = waits.kind);
          else if (one.folder) key = await board.openFolder(one.folder, keys);
          else if (one.file) key = await board.openFile(one.file);
          else if (key === "terminal") showTerminal();
          else if (key && (key === "web" || rooms[key === "code" ? "coder" : key]?.open)) await (key === "web" ? rooms.web : rooms[key === "code" ? "coder" : key]).open();
        }
        keys.push(key);
      }
      for (let i = 0; i < 40 && mine === laying && !keys.every(has); i++) await new Promise((go) => setTimeout(go, 80));
      if (mine !== laying) return;
      panes.look();
      if (rest === "down") for (const o of open()) if (!keys.includes(o.kind) && TILES.includes(root(o.kind))) down(o);
      panes.look();
      if (keys.length === 1 && rest === "stay") panes.act({ whole: "large", middle: "front", "": "front" }[side] || side.split(" ").at(-1), keys[0]);
      else panes.lay(keys, boxes, rest === "swap");
      show(), setTimeout(tell, 60);
    }
    const POLITE = /^(?:(?:ok(?:ay)?|jinn|jin|hey|please|now|just|stop|can you|could you|i said|i(?:'| a)?m asking you(?: to)?|i want you to|ওকে|আচ্ছা|জিন|এখন|প্লিজ)[, ]+)+/;
    const DOWN = /^(?:minimi[sz]e|minimum|minimis|minim|mini my[sz]e|many my[sz]e|hide|put (?:away|down)|tuck away|move away)(?: down)?\b(.*)$|^(.*?)(?:টা|টাকে|কে| ta| ke)? ?(?:মিনিমাইজ|minimi[sz]e|নামিয়ে|লুকিয়ে|লুকাও|হাইড|সরাও|সরিয়ে|namiye|lukao|sorao|shorao|soriye)(?: ?(?:করো|কর|করে|দাও|রাখো|দেন|করেন|koro|kore|dao|rakho))*$/;
    const SHUT = /^(?:close|shut|exit|quit|remove|clear|dismiss|get rid of)\b(.*)$|^(.*?)(?:টা|টাকে|কে| ta| ke)? ?(?:বন্ধ|ক্লোজ|কেটে|bondho|close|kete)(?: ?(?:করো|কর|করে|দাও|koro|kore|dao))*$/;
    const UP = /^(?:bring|get|take|put|open|show)(?: me)? (?:it|that|this|them|the (\w+)(?: folder)?) (?:back|up|again)$|^(?:restore|maximi[sz]e|un ?minimi[sz]e)\b ?(.*)$|^(.*?)(?:টা|টাকে)? ?(?:আবার আনো|ফিরিয়ে আনো|আবার দেখাও|আবার খোলো|abar ano|abar kholo)$/;
    const PLAIN = /^(?:it|this|that|the|a|an|my|your|currently|current|opened|top|front|from|off|window|windows|one|thing|on|in|inside|screen|which|is|are|open|here|of|jinn'?s?|folder|to|for me|please|now|এটা|ওটা|এইটা|উইন্ডো|জানালা|স্ক্রিনের|জিনের|ভেতরের|eta|ota|window|\s)*$/;
    const ELSEWHERE = /\b(?:left|right|top|bottom|front|sides?|all|every\w*|except|but|only|both|bame|baye|dane|samne|shamne|upore|niche|sob\w*|shob\w*|chara|bade|sajao|shajao|sajiye|shajiye)\b|বাম|বাঁ|ডান|সামনে|উপরে|নিচে|সব|ছাড়া|বাদে|শুধু|সাজা|সাজি|গুছি|পাশাপাশি/;
    /** Gives what to say, or nothing when it was meant for somebody else. */
    function hear(text) {
      const said = text.normalize("NFC").toLowerCase().replace(/[.!?।,]+/g, " ").replace(/\s+/g, " ").trim().replace(POLITE, "");
      if (ELSEWHERE.test(said)) return ""; // a side, the front, all of them, all but one: the server knows these words (panes.py)
      if (said.length > 60 || /\b(?:lock|shut ?down|delete|restart|and|then)\b|আর |তারপর/.test(said)) return "";
      const bn = /[\u0980-\u09ff]/.test(said), back = UP.exec(said);
      if (back && kept.length) {
        const what = (back[1] || back[2] || back[3] || "").trim(), one = PLAIN.test(what) ? kept.at(-1) : kept.find((k) => what.split(" ").some((w) => w.length > 2 && k.name.toLowerCase().startsWith(w.replace(/s$/, ""))));
        if (one) return up(one), bn ? `${one.name} আবার খুলেছি।` : `${one.name} is back.`;
      }
      if (back && closed.length && performance.now() - closed.at(-1).at < 120000 && PLAIN.test((back[1] || back[2] || back[3] || "").trim())) { const one = reopen(); return bn ? `${one.name} আবার খুলেছি।` : `${one.name} is open again.`; }
      const put = DOWN.exec(said), shut = !put && SHUT.exec(said), found = put || shut;
      if (!found) return "";
      const what = (found[1] ?? found[2] ?? "").trim().replace(CORNER, "").trim(), list = open();
      // What lies put down at the bottom left can be closed there too, one or all of it.
      if (shut && kept.length) {
        if (/^(?:them|these|those|all|everything|all of (?:them|it)|(?:all |the |these |three |two )*(?:tabs?|names?|buttons?|chips?)|সব(?:গুলো|টা)?|এগুলো|ওগুলো)$/.test(what)) return kept.splice(0), show(), bn ? "সব সরিয়েছি।" : "All of them are gone.";
        const gone = kept.filter((k) => what.split(/[ ,]+/).some((w) => w.length > 2 && (k.name.toLowerCase().startsWith(w.replace(/s$/, "")) || new RegExp(`^(?:${k.words})s?$`.normalize("NFC")).test(w))));
        const lies = list.some((o) => new RegExp(`(?:^|\\s)(?:${o.words})(?:s|টা|\\s|$)`.normalize("NFC")).test(what));
        if (gone.length && !lies) return gone.forEach(drop), show(), bn ? "বন্ধ করেছি।" : "Closed.";
        if (!list.length && PLAIN.test(what)) return drop(kept.at(-1)), show(), bn ? "বন্ধ করেছি।" : "Closed.";
      }
      if (/^(?:jinn|yourself|জিন|নিজেকে)$/.test(what)) return ""; // his own window: the desktop does that
      if (put && !list.length && PLAIN.test(what)) return setTimeout(goAway, 400), bn ? "টাস্কবারে নেমে গেলাম। ডাকলেই আসব।" : "I am down in the taskbar. Call me and I come."; // nothing lies open: he means Jinn
      const one = list.find((o) => new RegExp(`(?:^|\\s)(?:${o.words})(?:s|টা|\\s|$)`.normalize("NFC")).test(what) || what && o.name.toLowerCase() === what) || (PLAIN.test(what) && list[0]);
      if (!one) return "";
      if (put) return down(one), bn ? `${one.name} সরিয়ে রেখেছি। বাঁ পাশের ডকে আছে, চাপলে আবার আসবে।` : `${one.name} is put down. It waits in the dock at the left.`;
      return gone_(one), (one.gone || one.close)(), bn ? "বন্ধ করেছি।" : "Closed.";
    }
    /** While Jinn is still at work: a window is put away or brought back, and the work goes on. */
    const aside = (text) => (small() || !(open().length || kept.length) ? "" : hear(text));
    /** Any button of Jinn's own window by the words on it. What removes something, and a yes to a question, needs his hand or its own words. */
    const HEAVY = /^(?:remove|forget|delete|allow|yes|disconnect|really|get all|download)/i;
    function press(said) {
      const found = /^(?:click|press|tap|push|select|choose|open|turn on|turn off|switch on|switch off)(?: on)?(?: the)? (.+?)(?: button| tab| switch| option)?$/.exec(said) || /^(.+?) ?(?:এ|তে|টা|টায়)? ?(?:ক্লিক|চাপ|প্রেস|সিলেক্ট|click|press|select)(?: ?(?:করো|কর|দাও|ো|koro|dao))*$/.exec(said);
      if (!found) return "";
      return pressed(found[1], !/^open/.test(said)) ? (/[\u0980-\u09ff]/.test(said) ? "চেপেছি।" : "Pressed.") : "";
    }
    const plain = (t) => t.toLowerCase().replace(/[^\p{L}\p{M}\p{N} ]+/gu, " ").replace(/\s+/g, " ").trim();
    const buttons = () => [...document.querySelectorAll("button, [role=button], [role=switch], input[type=checkbox]")].filter((b) => !b.disabled && !b.closest(".ask, [inert]") && b.getClientRects().length && b.checkVisibility?.({ visibilityProperty: true, opacityProperty: true }) !== false);
    function pressed(name, loose) {
      const want = plain(name);
      if (want.length < 2) return false;
      const seen = buttons();
      const names = (b) => [b.getAttribute("aria-label"), b.querySelector(":scope > .t, :scope > span, :scope > div")?.firstChild?.textContent, b.firstChild?.nodeType === 3 ? b.firstChild.textContent : "", b.textContent.length < 40 ? b.textContent : "", b.dataset.tip?.split("|")[0]].filter(Boolean).map(plain);
      const one = seen.find((b) => names(b).includes(want)) || (loose && want.length > 3 && seen.find((b) => names(b).some((n) => n.startsWith(want))));
      if (!one || HEAVY.test(names(one)[0] || "")) return false;
      one.scrollIntoView({ block: "nearest" }), one.click(), one.animate?.([{ boxShadow: "0 0 0 3px #7cd8ff" }, { boxShadow: "0 0 0 14px #7cd8ff00" }], { duration: 520 });
      return true;
    }
    /** “Where is Views?”: a ring round the button itself, for eight seconds. What lies in the menu is shown in the menu. */
    function point(name, say_ = "") {
      const want = plain(name), at = () => buttons().find((b) => [b.getAttribute("aria-label"), b.textContent, b.dataset.tip?.split("|")[0]].filter(Boolean).map(plain).some((n) => n === want || n.startsWith(`${want} `)));
      const show_ = () => {
        const one = at();
        if (!one) return;
        const r = one.getBoundingClientRect(), ring = h("div.pointed", { role: "status", style: `left:${r.x - 8}px;top:${r.y - 8}px;width:${r.width + 16}px;height:${r.height + 16}px` }, h("span", null, say_ || name));
        document.querySelectorAll(".pointed").forEach((n) => n.remove()), ring.classList.toggle("low", r.y < 80), page.append(ring), setTimeout(() => ring.remove(), 8000);
      };
      if (at()) return show_();
      tray.toggle(true), setTimeout(show_, 650);
    }
    /** The brain presses a button of this window, and hears whether it was there. */
    let pressing = null;
    const push = (name) => ((pressing = { name, ok: pressed(name, true), at: Date.now() }), tell());
    /** Up and down in what lies on top. A web page is moved by the server, which holds it. */
    function move(said) {
      const down = /^(?:scroll|go|move)(?: a (?:bit|little))? down\b|নিচে (?:যাও|নামাও|স্ক্রল|নামো)|স্ক্রল (?:করো|ডাউন)/.test(said), up_ = /^(?:scroll|go|move)(?: a (?:bit|little))? up\b|উপরে (?:যাও|ওঠাও|স্ক্রল|ওঠো)/.test(said), top = /\b(?:to the top|very top)\b|একদম উপরে/.test(said), end = /\b(?:to the (?:bottom|end))\b|একদম নিচে/.test(said);
      if (!(down || up_ || top || end) || rooms.web.on) return "";
      const from = [panes.front && $(HOLDS[panes.front]), board.lens.card && board.lens.glass, sheetKind && sheet, !paper.hidden && paper, board.shelf.on && board.shelf.glass, !$("terminal").hidden && $("terminal"), stage.now === "mind" && $("yours"), page.classList.contains("talking") && $("talk")].filter(Boolean);
      const box = from.flatMap((n) => [n, ...n.querySelectorAll("*")]).find((n) => n.scrollHeight > n.clientHeight + 30 && /auto|scroll/.test(getComputedStyle(n).overflowY));
      if (!box) return from.length ? "✓" : ""; // all of it can be seen already
      box.scrollTo({ top: top ? 0 : end ? box.scrollHeight : box.scrollTop + (down ? 0.75 : -0.75) * box.clientHeight, behavior: "smooth" });
      return "✓";
    }
    /** Only while Jinn fills the screen. As the small bar everything he says means his desktop. */
    const TRAY = /^(?:(open|show|bring up)|(close|hide|shut))(?: me)?(?: the| your| all| my)*(?: view)? ?(?:tray|views|menu)$|^(?:ট্রে|মেনু|tray|menu)(?:টা)? ?(?:(খোলো|খুলো|দেখাও|open|kholo)|(বন্ধ|লুকাও|সরাও|close|bondho))(?: ?(?:করো|কর|koro))?$/;
    /** “Bangla mode”, “show everything in English”, “northern lights”, “clearer glass”. */
    function dress(said) {
      const bn = /[\u0980-\u09ff]/.test(said), S = window.jinn;
      const to = /^(?:(?:switch|change|set|turn|put|make|show)(?: the| your| my| everything| all)*(?: display| screen| page| interface| language| menu| mode)*(?: to| in| into)? )?(english|ইংলিশ|ইংরেজি|bangla|bengali|বাংলা)(?: (?:mode|মোড|মুড)(?:ে|ে যাও|টা)?)(?: ?(?:চালু|অন|on|করো|করে দাও|যাও|দাও|koro|e jao|jao))*$/.exec(said) || /^(?:switch|change|set|turn|put|make|show)(?: the| your| my| everything| all)*(?: display| screen| page| interface| language| menu)+(?: to| in| into) (english|bangla|bengali)$/.exec(said) || /^(?:ডিসপ্লে|স্ক্রিন|সব|সবকিছু|display|sob)(?:টা)? (ইংলিশে|ইংরেজিতে|বাংলায়|english e|banglay) ?(?:দেখাও|করো|করে দাও|রাখো|dekhao|koro)$/.exec(said);
      if (to) { const want = /^(?:eng|ইং)/.test(to[1]) ? "en" : "bn"; if (want === S.tongue.now) return want === "bn" ? "ডিসপ্লে বাংলাতেই আছে।" : "The display is in English already."; return setTimeout(() => S.tongue.set(want), 1500), want === "bn" ? "ডিসপ্লে বাংলা করছি।" : "The display turns English."; }
      const back = [["north", /northern lights|aurora|আকাশ আলো|আকাশের আলো|অরোরা/], ["silk", /silk(?: of light)?|liquid light|তরল আলো|সিল্ক/], ["", /(?:still|calm|quiet) water|শান্ত পানি|(?:no|without|remove|turn off)(?: the)? (?:aura|sky light)|(?:অরা|আকাশের আলো).*(?:সরাও|বন্ধ|বাদ)/]].find(([, rule]) => rule.test(said));
      if (back && said.split(" ").length < 8) return remember("jinn.back", back[0]), S.city?.back(back[0]), bn ? "বদলে দিয়েছি।" : "Changed.";
      const glass = /^(?:make (?:the )?)?(?:glass )?(clear(?:er)?|frosted|normal)(?: glass)?$|^(?:গ্লাস|কাচ)(?:টা)? (?:আরও |একটু )?(পরিষ্কার|ঘোলা|ঠিক)(?: করো| করে দাও)?$/.exec(said);
      if (glass && /glass|গ্লাস|কাচ/.test(said)) { const v = /clear|পরিষ্কার/.test(glass[0]) ? 0.55 : /frost|ঘোলা/.test(glass[0]) ? 1.6 : 1; return remember("jinn.glass", String(v)), S.glass?.set({ clear: v }), bn ? "বদলে দিয়েছি।" : "Changed."; }
      return "";
    }
    function obey(text) {
      if (small()) return "";
      const tray_ = TRAY.exec(text.normalize("NFC").toLowerCase().replace(/[.!?।,]+/g, " ").trim().replace(POLITE, ""));
      if (tray_) return tray.toggle(Boolean(tray_[1] || tray_[3])), "✓";
      const said = text.normalize("NFC").toLowerCase().replace(/[.!?।,]+/g, " ").replace(/\s+/g, " ").trim().replace(POLITE, "");
      if (said.length > 60) return "";
      const looks = dress(said);
      if (looks) return looks;
      return hear(text) || move(said) || press(said);
    }
    /** A throw up or down: a picture or file goes down to its name and comes back up, a list moves by a page. */
    let thrownDown = 0;
    function flick(up_) {
      const top_ = open()[0], file = top_ && ["file", "pictures"].includes(root(top_.kind));
      if (file) return up_ < 0 && ((thrownDown = performance.now()), down(top_));
      if (up_ > 0 && kept.length && performance.now() - thrownDown < 60000) return (thrownDown = 0), up(kept.at(-1)); // what he has just thrown down, also over a folder
      if (top_) return move(up_ > 0 ? "scroll down" : "scroll up");
      if (up_ > 0 && kept.length) up(kept.at(-1));
    }
    const kinds = () => open().map((o) => o.kind).filter(Boolean);
    /** Where each window lies, in hundredths of the free room, the one in front first, and whether two lie over each other. */
    function placed() {
      if (small() || !panes.room) return { windows: [], over: false }; // as the small bar there are none
      const all = panes.list, { x, y, w, h: high } = panes.room;
      return { windows: all.map(({ kind, box }) => ({ kind: root(kind), key: kind, x: Math.round(((box.x - x) / w) * 100), y: Math.round(((box.y - y) / high) * 100), w: Math.round((box.w / w) * 100), h: Math.round((box.h / high) * 100) })), over: panes.over };
    }
    /** What really stands here now, for the server: it says "open" and "closed" only from this. */
    const report = () => ({ small: small(), hidden: document.hidden, away: window.jinn.active === false, open: small() ? [] : [...open(), ...(room.on && room.lies ? [room.lies] : [])].filter((o) => o.kind).map(({ kind, name, place = "", url = "" }) => ({ kind: root(kind), key: kind, name, place, url })), kept: kept.map(({ id, kind, name, place = "" }) => ({ kind: root(kind), key: kind, id, name, place })), ...placed(), tray: tray.open, harbour: dock.harbours, pressed: pressing || undefined });
    /** For the brain: also the names of the buttons that he sees now. Names of his files are not buttons. */
    const all = () => ({ ...report(), buttons: small() ? [] : [...new Set(buttons().filter((b) => !b.closest(".tile, .card, .win, #chat, #found, #tucked, .places, .way, #output") && !HEAVY.test(b.textContent)).map((b) => (b.getAttribute("aria-label") || b.textContent || "").split(/[.|]/)[0].trim()).filter((t) => t.length > 1 && t.length < 32))].slice(0, 46), words: words() });
    /** Everything that can be read on this window, as it stands there: no guess from a picture. */
    function words() {
      if (small()) return "";
      const lies = [...board.lenses.map((l) => l.card && l.glass), coach.on && $("coach"), sheetKind && sheet, !paper.hidden && paper, rooms.web.on && $("web"), ...board.shelves.map((s) => s.on && s.glass), stage.now === "bench" && $("bench"), !$("terminal").hidden && $("terminal"), stage.now === "mind" && $("yours"), $("hearth"), $("side"), $("corner")];
      return lies.filter((n) => n && !n.hidden && n.getClientRects?.().length).map((n) => n.innerText.replace(/[ \t]+/g, " ").replace(/\n\s*\n+/g, "\n").trim().slice(0, 2600)).filter(Boolean).join("\n──\n").slice(0, 6000);
    }
    let told = "";
    const tell = () => { const now = report(), text = JSON.stringify(now); if (text !== told) (told = text), post("/api/screen", now).catch(() => (told = "")); };
    setInterval(tell, 500);
    /** The server asks for something to be closed, by its kind. */
    const shut = (kind) => { const one = open().find((o) => o.kind === kind); (one?.gone || one?.close)?.(), setTimeout(tell, 60); };
    /** The key beside every "Close": puts it down to the bottom left, as it is. */
    const put = (kind) => { const one = open().find((o) => o.kind === kind); if (one) down(one); };
    const keys = h("div", { id: "viewkeys" }, round("minus", "Put it down|It waits in the dock at the left edge. Or say “minimize”", () => put(stage.now), "large"), round("close", "Close", () => stage.now && look(stage.now), "large"));
    const PLACES_ = /\b(?:terminal|console|web|browser|manual|report|space|mind|bench|settings?|tray|calendar|conversation|edith|lu|trees?|desktop|taskbar)\b|টার্মিনাল|ব্রাউজার|ওয়েব|ম্যানুয়াল|রিপোর্ট|স্পেস|মাইন্ড|বেঞ্চ|সেটিংস|ট্রে|ক্যালেন্ডার|এডিথ|ইডিথ/;
    /** Whether a sentence speaks of a window and not of the files in the folder: “make the terminal large” opened the first file (30 Dec 2026). */
    const means = (said) => /window|উইন্ডো|জানালা/.test(said) || (/^(?:সব|sob|shob|all|every)/.test(said) && ELSEWHERE.test(said) && /সরাও|সরি|বন্ধ|সাজা|sor|shor|bond|close|hide|saj|shaj/.test(said)) || PLACES_.test(said) || [...open(), ...kept].some((o) => !["file", "folder", "pictures"].includes(root(o.kind)) && new RegExp(`(?:^|\\s)(?:${o.words})(?:s|টা| ta|\\s|$)`.normalize("NFC")).test(said));
    return { bar: dock.bar, means, show, fresh, aside, arrange, layout, room: room_, kept, up, drop, allDown, hear: obey, open, kinds, put, keys, flick, report: all, shut, push, point };
  })();
  function ownWords(text, reply, current) {
    const said = text.normalize("NFC");
    const tucked = current.did;
    if (tucked) return sayMyself(tucked === "✓" ? "" : tucked, reply, current);
    const aboutVoice = voiceWords(said);
    if (aboutVoice) return sayMyself(aboutVoice, reply, current);
    const bn = /[\u0980-\u09ff]/.test(said);
    if (said.length < 60 && /\b(?:open|show)\b.{0,14}\bmanual\b|ম্যানুয়াল.{0,8}(?:দেখাও|খোলো|খুলো|দাও)/i.test(said)) return showManual(), sayMyself(bn ? "এই যে ম্যানুয়াল।" : "Here is the manual.", reply, current);
    if (said.length < 130 && /\b(?:show|open)\b.{0,20}\b(?:learning|progress) report\b|what (?:did|have) you learn|(?:কী|কি) (?:কী |কি )?শিখ(?:লে|েছো|ছো|লা)|(?:শেখার|লার্নিং|প্রোগ্রেস) রিপোর্ট/i.test(said)) return showReport(-0.5), sayMyself(learnedWords(bn), reply, current);
    if (rooms.tree.hear(said.toLowerCase().replace(/[.,!?।“”"]/g, "").trim())) return sayMyself("", reply, current);
    if (rooms.gallery.hear(said.toLowerCase().replace(/[.,!?।]/g, "").trim())) return sayMyself("", reply, current);
    if (board.hear(said)) return sayMyself(bn ? "ঠিক আছে।" : "Okay.", reply, current);
    if (said.length < 50 && /\b(?:hide|show) (?:the |my )?hand\b|হাত(?:টা)? (?:লুকাও|দেখাও|দেখিও না)/i.test(said)) {
      const on = /show|দেখাও/i.test(said);
      remember("jinn.hand", on ? "on" : "off");
      return sayMyself(bn ? (on ? "হাতটা এখন দেখা যাবে।" : "হাত লুকালাম। এখন শুধু আলোটা থাকবে।") : on ? "You can see your hand now." : "Your hand is hidden. Only the light is left.", reply, current);
    }
    const bench_ = stage.now === "bench" && window.jinn.bench?.hear(said);
    if (bench_) return sayMyself(bench_, reply, current);
    if (said.length < 60 && HERE.test(said)) return sayMyself(whereWeAre(bn), reply, current);
    if (small() && said.length < 40 && COMES_IN.test(said.normalize("NFC").replace(/[.!?।]+$/, "").trim())) return setShape("full"), goHome(), sayMyself(bn ? "ভেতরে এলাম।" : "I am back inside.", reply, current);
    const side = said.length < 40 && ASIDE.find(([rule]) => rule.test(said));
    if (side) {
      if (stage.now) look(stage.now);
      stage.aside(side[1]);
      return sayMyself(side[1] ? (bn ? "আমি নিচের ছোট আলোটায় আছি।" : "I am in the small light below.") : bn ? "এই যে আমি।" : "Here I am.", reply, current);
    }
    return false;
  }
  function sayMyself(answer, reply, current) {
    reply.write(answer || "✓");
    reply.tell("On this PC");
    const done = current.speaker && answer ? current.speaker.say(answer) : Promise.resolve();
    done.then(() => run === current && ((run = null), rest(), refresh()));
    return true;
  }
  // ── What it has learned, in the Orb and in words ──────────────────────
  let grown = null;
  async function grow() {
    if (!document.hidden) {
      try {
        grown = await (await fetch("/api/growth")).json();
        scene.learn(grown);
        dial.knows(Object.entries(grown.fields).sort((a, b) => b[1] - a[1]).map(([name, count]) => [name, count, stage.colorOf(name)]));
        learns();
      } catch {
        /* shown elsewhere */
      }
    }
    setTimeout(grow, grown?.studying ? 15000 : 60000);
  }

  // ── At rest it still learns, and that can be seen ─────────────────────
  // A line under the Orb says what it is learning or what it has learned, in counted numbers. Every
  // lesson that passed its test flies into the Orb as light; one that did not help turns away.
  const lesson = h("button", { id: "learns", type: "button", "data-tip": "What Jinn has learned|Press to see the report, day by day", onclick: () => showReport(-0.5) });
  const STILL = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let heard_ = -1, motes = [], stream = 0;
  function learns() {
    if (!grown) return;
    const school = grown.school || {}, now_ = grown.studying, tell = learns.said || "";
    lesson.classList.toggle("now", Boolean(now_)), lesson.classList.toggle("none", !grown.notes && !now_);
    lesson.replaceChildren(h("i"), h("b", null, `${grown.notes.toLocaleString("en")} notes${grown.today?.notes ? `, ${grown.today.notes} new today` : ""}`), h("span", null, now_ ? `Learning now: ${now_}` : grown.waits || tell || (now_ ? `${now_}. ${grown.notes.toLocaleString("en")} notes so far` : school.taught ? `${school.taught} lessons between its models, ${school.passed} passed the test` : "")));
  }
  async function hearLessons() {
    setTimeout(hearLessons, grown?.studying ? 5000 : 20000);
    if (document.hidden || small() || stage.now) return;
    const { events: news = [] } = await fetch(`/api/school?after=${Math.max(0, heard_)}`).then((r) => r.json()).catch(() => ({}));
    if (news.length) {
      const first = heard_ < 0, last_ = news.at(-1);
      heard_ = last_.at, learns.said = last_.said || "";
      if (!first) for (const one of news.slice(-3)) arrive(one.kept === undefined ? one.ok : one.kept);
    }
    learns();
  }
  function arrive(good) {
    if (STILL) return;
    const from = Math.random() * 6.283;
    for (let i = 0; i < 16; i++) motes.push({ a: from + (Math.random() - 0.5) * 0.5, t: -i * 0.05, good });
    if (good) scene.recall(5);
  }
  scene.layers.push((dt) => {
    const quiet = !stage.now && !stage.busy && !board.any && !small(), show = quiet && scene.melted() < 0.2;
    if (lesson.hidden === quiet) lesson.hidden = !quiet;
    if (!show) return void (motes = []);
    const { x, y, r } = scene.home(), g = window.jinn.paint;
    if (grown?.studying && !STILL && (stream += dt) > 0.42) (stream = 0), motes.push({ a: Math.random() * 6.283, t: 0, slow: true, good: true });
    motes = motes.filter((m) => {
      if ((m.t += dt / (m.slow ? 3.4 : 1.5)) < 0) return true;
      const t = m.t, back = !m.good && t > 0.55, k = back ? 0.55 - (t - 0.55) * 0.7 : t, far = r * (2.1 - 2 * k * k), a = m.a + k * k * 1.9, alpha = Math.sin(Math.min(1, t) * Math.PI) * (m.slow ? 0.5 : 1);
      const at = [x + Math.cos(a) * far, y + Math.sin(a) * far * 0.8], tail = [x + Math.cos(a - 0.07) * (far + r * 0.07), y + Math.sin(a - 0.07) * (far + r * 0.07) * 0.8], color = m.slow ? "#7cd8ff" : m.good ? "#4fe6a0" : "#ff5b4d";
      g.fade(tail, at, color, 1.8, 0, alpha), g.node(at[0], at[1], m.slow ? 1.7 : 2.6, color, alpha);
      return t < 1;
    });
    if (motes.length) scene.busy = true;
  });

  // ── What it learned, day by day, and how everything is used ───────────
  const paper = h("section.glass", { id: "paper", role: "dialog", hidden: "" });
  function showPaper(title, ...inside) {
    if (small()) setShape("full");
    paper.setAttribute("aria-label", title);
    paper.replaceChildren(h("header", null, h("b", null, title), minus("report", "large"), round("close", "Close", () => (paper.hidden = true), "large")), h(".sheet", { tabindex: "0" }, ...inside));
    paper.hidden = false;
  }
  addEventListener("keydown", (event) => event.key === "Escape" && !paper.hidden && (event.stopPropagation(), (paper.hidden = true)), { capture: true });
  async function showManual() {
    if (!paper.hidden && paper.dataset.is === "manual") return void (paper.hidden = true);
    paper.dataset.is = "manual";
    showPaper("Manual", ...manualOf(await fetch("/api/manual").then((r) => r.text()).catch(() => "The manual could not be loaded.")));
  }
  function manualOf(text) {
    const out = [];
    for (const line of text.split("\n")) {
      if (/^# /.test(line)) continue;
      else if (/^## /.test(line)) out.push(h("section", null, h("h3", null, line.slice(3))));
      else if (line.trim() && out.length) out.at(-1).append(h("p", { dir: "auto" }, ...inline(line.replace(/^- /, ""))));
    }
    return [h(".chapters", null, ...out)];
  }
  /** What became of the work of that day, and what Live taught: counted from the log. */
  function worked_(work, live, days) {
    const all = days.filter((d) => d.work).slice(0, 14).reverse(), most = Math.max(1, ...all.map((d) => d.work.done + d.work.failed)), n = (v, word, tone = "") => h(`.count${tone ? `.${tone}` : ""}`, null, h("b", null, (v || 0).toLocaleString("en")), h("span", null, word));
    const sum = work && work.done + work.failed;
    return h("section.worked", null, h("h3", null, "What it did for you"),
      work ? h(".counts", null, n(work.done, "went well"), n(work.failed, "went wrong", "bad"), n(work.quick, "without any brain"), n(work.live, "learned from Live"), n(work.proven, "proven offline", "good"), n(work.helped, "answers helped by its own notes")) : h("p", null, "Nothing was asked on this day."),
      all.length > 1 ? h(".course", { role: "img", "aria-label": all.map((d) => `${d.day}: ${d.work.done} well, ${d.work.failed} wrong`).join("; ") }, ...all.map((d) => h("i", { "data-tip": `${new Date(`${d.day}T12:00`).toLocaleDateString("en", { day: "numeric", month: "short" })}|${d.work.done} went well, ${d.work.failed} went wrong` }, h("u", { style: `height:${(100 * d.work.failed) / most}%` }), h("s", { style: `height:${(100 * d.work.done) / most}%` })))) : "",
      sum && work.wrong.length ? h("details", null, h("summary", null, "What went wrong, and whether another way was found"), ...work.wrong.map((w) => h("p", { dir: "auto", "data-good": String(w.mended) }, w.asked, h("small", null, w.mended ? "Another way was found" : w.why === "tool failed" ? "Still open: a step failed" : w.why === "he asked again" ? "Still open: you asked again" : "Still open")))) : "",
      live?.live ? h("details", null, h("summary", null, `From Live: ${live.live} sentences of yours, ${live.quick + live.brain} of them work without the internet now`), ...live.lately.map((l) => h("p", { dir: "auto", "data-good": String(Boolean(l.way)) }, l.he, h("small", null, l.way === "quick" ? "Known at once, offline" : l.way === "brain" ? "Understood by the brain on this laptop" : "Not proven yet")))) : "");
  }
  async function showReport(which = 0) {
    if (which === 0 && !paper.hidden && paper.dataset.is === "report") return void (paper.hidden = true);
    paper.dataset.is = "report";
    const told = await fetch("/api/report").then((r) => r.json()).catch(() => null);
    if (!told) return note("The report could not be loaded.", true);
    which = Math.max(0, which);
    const one = told.days[which] || { day: "", notes: 0, fields: {}, passed: 0, failed: 0, lessons: [], exams: [] }, date = (d) => new Date(`${d}T12:00`).toLocaleDateString("en", { weekday: "short", day: "numeric", month: "short" });
    const every = told.days.flatMap((d) => d.exams).sort((a, b) => a.time - b.time), rows = {};
    for (const e of every) (rows[`${e.who}|${e.what}`] ||= []).push(e);
    showPaper("What Jinn has learned",
      h("p.now", null, h("i", { "data-on": String(Boolean(told.now)) }), told.now ? `Learning now: ${told.now}` : `Not learning at this moment. ${told.waits}.`, h("button.btn.sec.sm", { onclick: () => learnNow() }, told.now ? "Stop" : "Learn now")),
      h(".days", { role: "group", "aria-label": "Day" }, ...told.days.map((d, i) => h("button", { "aria-pressed": String(i === which), onclick: () => showReport(i || -0.5) }, date(d.day), h("small", null, `${d.notes} notes`)))),
      worked_(one.work, told.live, told.days),
      h(".two", null,
        h("section", null, h("h3", null, "Read and kept"), h("p", null, h("b.big", null, one.notes.toLocaleString("en")), " new notes. Every note is checked against its source before it is kept."), h(".bars", null, ...Object.entries(one.fields).sort((a, b) => b[1] - a[1]).map(([name, n]) => h(".bar", null, h("span", null, name), h("i", { style: `width:${(100 * n) / Math.max(...Object.values(one.fields))}%` }), h("em", null, n))))),
        h("section", null, h("h3", null, "The models teach each other"), one.passed + one.failed ? h("p", null, h("b.big", null, one.passed), ` lessons passed the test, ${one.failed} did not help and were thrown away.`) : h("p", null, "No lessons on this day."), h(".lessons", null, ...one.lessons.map((l) => h("p", { "data-good": String(l.good) }, h("time", null, time(l.time * 1000)), l.said))))),
      h("section", null, h("h3", null, "Exams, always the same kind of questions"), h("table", null, h("tr", null, ...["Who", "What is tested", "First", "Latest", "Change"].map((t) => h("th", null, t))), ...Object.values(rows).map((list) => { const a = list[0], b = list.at(-1), d = Math.round((100 * b.right) / b.of - (100 * a.right) / a.of); return h("tr", null, h("td", null, b.who), h("td", null, b.what), h("td", null, `${a.right} of ${a.of}`), h("td", null, list.length > 1 ? `${b.right} of ${b.of}` : "not yet"), h("td", { "data-way": list.length < 2 || !d ? "same" : d > 0 ? "up" : "down" }, list.length < 2 ? "" : d ? `${d > 0 ? "+" : ""}${d} points` : "the same")); })), h("p.tip", null, "A few points up or down can be chance. It counts when it stays up over several exams.")));
  }

  // ── The day behind the clock: the month, what happened on a day, and a timer ──
  const almanac = (() => {
    const box = h("section", { id: "day", class: "surface", "aria-label": "Calendar", hidden: "" });
    page.append(box);
    let month = new Date(), chosen = "", days = {};
    const key = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    async function open() {
      month = new Date(), chosen = key(month);
      draw(), (box.hidden = false), $("clock").setAttribute("aria-expanded", "true");
      const told = await fetch("/api/report").then((r) => r.json()).catch(() => ({ days: [] }));
      days = Object.fromEntries(told.days.map((d) => [d.day, d]));
      draw();
    }
    function close() { (box.hidden = true), $("clock")?.setAttribute("aria-expanded", "false"); }
    async function said(d) { // what he asked on that day, only from this laptop
      const end = new Date(d); end.setHours(24, 0, 0, 0);
      const { turns = [] } = await fetch(`/api/history?before=${Math.floor(end / 1000)}`).then((r) => r.json()).catch(() => ({}));
      const mine = turns.filter((t) => key(new Date(t.time * 1000)) === key(d)), what = box.querySelector(".what");
      if (!what || chosen !== key(d) || !mine.length) return;
      what.append(h("p", null, "Last things you said"), ...mine.slice(-3).map((t) => h("p", { dir: "auto" }, `${time(t.time * 1000)}  ${t.question.slice(0, 64)}`)), h("button.btn.sec.sm", { onclick: () => (close(), converse(true)) }, "Open the conversation"));
    }
    function draw() {
      const first = new Date(month.getFullYear(), month.getMonth(), 1), from = new Date(first), now = key(new Date());
      from.setDate(1 - first.getDay());
      const cells = Array.from({ length: 42 }, (_, i) => { const d = new Date(from); d.setDate(from.getDate() + i); return d; }), one = days[chosen], picked = new Date(`${chosen}T12:00`), go = (by) => () => ((month = new Date(month.getFullYear(), month.getMonth() + by, 1)), draw());
      box.replaceChildren(
        h("header", null, h("h3", null, month.toLocaleDateString([], { month: "long", year: "numeric" })), h("span", null, h("button", { "aria-label": "Month before", onclick: go(-1) }, "‹"), h("button", { "aria-label": "Next month", onclick: go(1) }, "›"))),
        h(".month", null, ...["S", "M", "T", "W", "T", "F", "S"].map((d) => h("i", null, d)), ...cells.map((d) => { const k = key(d); return h("button", { class: [d.getMonth() !== month.getMonth() && "out", k === now && "today", days[k] && "some"].filter(Boolean).join(" "), "aria-pressed": String(k === chosen), "aria-label": d.toDateString(), onclick: () => ((chosen = k), draw()) }, d.getDate()); })),
        h(".what", null, h("b", null, picked.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" })), ...window.jinn.agenda.on_day(picked), h("p", null, one ? `Jinn kept ${one.notes} new notes and passed ${one.passed} of ${one.passed + one.failed} lessons.` : picked > new Date() ? "This day is still to come." : "Nothing was learned on this day."), one && h("button.btn.sec.sm", { onclick: () => (close(), showReport(Object.keys(days).indexOf(chosen) || -0.5)) }, "See the report")),
        h(".timer", null, h("b", null, "Timer"), ...[5, 15, 25].map((n) => h("button", { onclick: () => (close(), window.jinn.agenda.timer(n)) }, `${n} min`))),
      );
      said(picked);
    }
    document.addEventListener("pointerdown", (event) => !box.hidden && !box.contains(event.target) && !$("clock").contains(event.target) && close(), { capture: true });
    addEventListener("keydown", (event) => event.key === "Escape" && !box.hidden && (event.stopPropagation(), close()), { capture: true });
    return { toggle: () => (box.hidden ? open() : close()), close: () => box.hidden || close() };
  })();
  /** Three ways to look at his space. */
  /** The computer itself: its system, and every disk and stick that is in it now. Pressing one opens it. */
  function machineBar(space) {
    let box = $("machine");
    if (!box) document.body.insertBefore((box = h("div", { id: "machine", role: "region", "aria-label": "This computer" })), $("corner"));
    const { computer, disks = [] } = space, size = (n) => (n > 9.95e11 ? `${(n / 1e12).toFixed(1)} TB` : `${Math.round(n / 1e9)} GB`);
    if (!computer) return;
    box.replaceChildren(h("div", null, h("b", null, computer.system), h("small", null, `${computer.processor.replace(/\((?:R|TM)\)|\d+th Gen |CPU.*$/g, "").replace(/\s+/g, " ").trim()}, ${computer.memory} GB${computer.graphics ? `, ${computer.graphics}` : ""}`)),
      ...disks.map((d) => h("button", { "data-tip": `${d.name}|${size(d.free)} free of ${size(d.size)}. Press to open it`, onclick: () => post("/api/space", { disk: d.path }).then((r) => r.ok || note("That disk is not there any more.", true)) },
        h("span", { dir: "auto" }, d.name), h("small", null, `${size(d.free)} free`), h("i", null, h("i", { style: `width:${Math.round(100 - (100 * d.free) / d.size)}%` })))));
  }
  function compass() {
    const eye = () => window.jinn.city?.eye || {}, box = h("div", { id: "compass", role: "region", "aria-label": "How you look at your space" });
    const way = (path, name, tip, act, on) => { const node = h("button", { type: "button", "data-tip": tip, "aria-label": name, onclick: () => (act(), show()) }); node.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>`; node.is = on; return node; };
    const all = [
      way("M4 12c0-2.200 3.600-4 8-4s8 1.800 8 4-3.600 4-8 4M12 16l3-2.600M12 16l3 2.400", "360°", "Turn round|Your space turns slowly all the way round. Or take the water with the mouse and turn it yourself", () => window.jinn.city.round(!eye().round), () => eye().round),
      way("M7 11V8a5 5 0 0 1 10 0v3M5.500 11h13v9h-13z", "Lock", "Hold still|Nothing turns or moves until you unlock it", () => { const on = !eye().lock; window.jinn.city.lock(on), all[1].setAttribute("aria-label", on ? "Unlock" : "Lock"); }, () => eye().lock),
      way("M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5", "All", "Everything in view|As it was at the beginning, turning and lock off. Or press twice on the water", () => (window.jinn.city.whole(), all[1].setAttribute("aria-label", "Lock")), () => false),
    ];
    const show = () => (all.forEach((b) => b.setAttribute("aria-pressed", String(Boolean(b.is())))), all[2].classList.toggle("idle", !eye().moved && !eye().round && !eye().lock)); // there is nothing to put back: its key is quiet
    box.append(...all), page.append(box), show();
    setInterval(() => stage.now === "space" && show(), 500);
  }

  // ── Looking along while he works, and news that nobody asked for ──────
  let looking = 0;
  let along = false, moved = -1e9;
  for (const kind of ["pointermove", "keydown", "wheel"]) addEventListener(kind, () => (moved = performance.now()), { passive: true, capture: true });
  let away = 0; // how often in a row nobody answered
  async function lookAlong() {
    clearTimeout(looking);
    looking = setTimeout(lookAlong, along ? 4000 : 6000);
    let now;
    try {
      now = await (await fetch(`/api/watch?here=${performance.now() - moved < 6500 && !document.hidden ? 1 : 0}&small=${small() ? 1 : 0}`)).json();
    } catch {
      if (connected && ++away === 2) setState("error", "Starting again"); // its server ended; the starter brings it back
      return;
    }
    if (away > 1) setState("idle", "Ready");
    away = 0;
    along = now.on;
    scene.mark("look", along);
    showEyes(now.eyes, now.sees);
    window.jinn.agenda.changed(now.agenda);
    if (now.hands) followHands();
    for (const text of [...now.tips.map((tip) => tip.text), ...now.news.map((one) => one[lastLanguage === "-bn" ? "bn" : "en"])]) {
      if (run) break; // never into another answer
      await tell(text);
    }
  }
  /** Jinn says something by itself. */
  async function tell(text) {
    chat.append(h(".message.note", null, h(".said", { dir: "auto" }, text)));
    follow();
    if (small()) unfold(true);
    if (!voiceOn || !talk) return void (small() || caption.write(text));
    if (liveSays(text)) return;
    const mine = (run = { abort: new AbortController(), text: "", answered: true, rows: [] });
    mine.speaker = makeSpeaker(() => run === mine && setState("speak", "Speaking"));
    refresh();
    await mine.speaker.say(text);
    if (run === mine) (run = null), rest(), refresh();
  }

  // ── Who sits here ─────────────────────────────────────────────────────
  // Off until he teaches it. It then looks for two seconds when a talk begins, or when somebody comes back to the window.
  let person = { learned: false, on: false, who: "" };
  async function lookWho() {
    if (!person.on || !person.learned) return;
    const now = await post("/api/face", { do: "look", language: lastLanguage === "-bn" ? "bn" : "en" }).then((r) => r.json()).catch(() => null);
    if (!now || now.error) return;
    person = now;
    page.classList.toggle("guest", now.who === "guest");
    guestSign();
    if (now.say && !run) (awaiting = now.who === "guest"), tell(now.say);
  }
  function guestSign() {
    $("guest")?.remove();
    if (person.who !== "guest") return;
    const box = h("aside.glass", { id: "guest", role: "status" }, h("i"), h("div", null, h("b", null, "Somebody else is here"), h("span", null, "Jinn talks with a guest, but opens and changes nothing")), pill("sec.sm", "It is me", async () => {
      person = await post("/api/face", { do: "me" }).then((r) => r.json()).catch(() => person);
      page.classList.remove("guest"), box.remove();
    }));
    page.append(box);
  }
  let gone = 0;
  addEventListener("blur", () => (gone = performance.now()));
  addEventListener("focus", () => gone && performance.now() - gone > 300000 && lookWho());
  /** One sentence by itself, also outside a conversation: the teacher's words. Never into an answer. */
  async function speakAlone(text, asked = false) {
    if (!(voiceOn || asked) || (run && !run.alone) || !text || liveSays(text)) return;
    run?.speaker.stop();
    unlockSound();
    const mine = (run = { abort: new AbortController(), text: "", answered: true, rows: [], alone: true });
    mine.speaker = makeSpeaker(() => run === mine && setState("speak", "Speaking"));
    refresh();
    await mine.speaker.say(text);
    if (run === mine) (run = null), rest(), refresh();
  }
  /** He teaches Jinn his face, and sees himself meanwhile (coach.js). */
  function teachFace() {
    closeSheet(), coach.face();
  }

  // ── The key to the online brain ───────────────────────────────────────
  const KEY_SAYS = { works: "Works", full: "Your key is fine, NVIDIA is full at the moment", refused: "The key is no longer accepted", missing: "No key yet", offline: "NVIDIA cannot be reached" };
  function showKey(state = "refused") {
    const said = h("p.tip", { role: "status" }), input = h("input.find", { type: "password", placeholder: "nvapi-…", "aria-label": "New key", autocomplete: "off", spellcheck: "false" });
    const go_ = pill("pri", "Try it and keep it", async () => {
      if (!input.value.trim()) return input.focus();
      go_.disabled = true, said.textContent = "Asking NVIDIA…";
      const now = await post("/api/online", { key: input.value }).then((r) => r.json()).catch(() => ({ said: "Jinn could not be reached." }));
      go_.disabled = false, said.textContent = now.said;
      if (!now.good) return sound("no");
      input.value = "", sound("yes");
      const health = await fetch("/api/health").then((r) => r.json()).catch(() => null);
      if (health?.models) (models = health.models), refresh();
      setTimeout(() => sheetKind === "key" && closeSheet(), 2600);
    });
    input.onkeydown = (event) => void (event.key === "Enter" && go_.click());
    const step = (n, ...what) => h("li", null, h("b", null, n), h("div", null, ...what));
    openSheet("key", h(".head", null, h("span", { role: "heading", "aria-level": "2" }, { missing: "A key for the online brain", refused: "The online brain needs a new key" }[state] || "Another key for the online brain"), round("close", "Close", closeSheet)),
      tip(!["missing", "refused"].includes(state) ? "Your key works now. Here you can put in another one; it is tried before it is kept." : state === "missing" ? "With it Jinn thinks with NVIDIA’s large model. It is free. Until then the brain on this laptop answers, more slowly." : "NVIDIA no longer accepts the key. A new one is free and takes a minute. Until then the brain on this laptop answers, more slowly."),
      h("ol.steps", null,
        step("1", h("span", null, "Open NVIDIA’s page and sign in"), pill("sec.sm", "Open the page", () => open("https://build.nvidia.com/nvidia/nemotron-3.5-super-vl-120b-a12b"))),
        step("2", h("span", null, "Press “Get API Key” or “Generate API Key”, and copy the key. If it asks how long the key may live, choose the longest")),
        step("3", h("span", null, "Paste it here"), h(".pair", null, input, pasteInto(input)))),
      h(".two", null, pill("sec", "Later", closeSheet), go_), said);
    setTimeout(() => input.focus(), 60);
  }
  async function keyWatch() { // a minute after the start, then now and then: before he needs it
    const now = await fetch("/api/online").then((r) => r.json()).catch(() => null);
    if (now && ["refused", "missing"].includes(now.state) && keyWatch.told !== now.state && !sheetKind && !run) (keyWatch.told = now.state), small() || showKey(now.state);
    if (now?.state === "works") keyWatch.told = "";
    setTimeout(keyWatch, 1800000);
  }

  // ── His hands, seen by the camera ─────────────────────────────────────
  // Only the joints come here, never a picture. He sees what Jinn sees of his hand, and what it means.
  const BONES = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [5, 9, 10, 11, 12], [9, 13, 14, 15, 16], [13, 17, 18, 19, 20], [0, 17]];
  const SHOWN = { point: "Pointing", pinch: "Click, or hold to drag", pinch2: "Right click", two: "Scrolling", three: "Larger or smaller", open: "Resting", fist: "Hold to stop", call: "Calling Jinn" };
  let following = false;
  async function followHands() {
    if (following) return;
    following = true;
    $("hand").hidden = false;
    refresh();
    let error = "";
    try {
      const response = await fetch("/api/hands");
      for await (const event of events(response)) event.type === "hands" ? drawHand(event) : (error = event.error || "");
    } catch {
      /* Jinn restarted */
    }
    following = false;
    handsAway();
    refresh();
    if (error && !(/could not|no picture/i.test(error) && await explain("camera"))) note(error, true);
  }
  /** Why a sense does not work, when it is known: a switch of Windows, or a part that was not fetched yet. Says it with the button that helps. */
  async function explain(sense) {
    const now = await fetch("/api/senses").then((r) => r.json()).catch(() => null), camera = sense === "camera", mouth_ = sense === "mouth", off = now?.[sense], missing = (camera ? now?.hands : mouth_ ? now?.voice : now?.ears) || [];
    if (!off && !missing.length) return false;
    if (mouth_ && !off) { // said once: it came over the settings that he had just opened, after every answer (30 Dec 2026)
      if (explain.told) return true;
      explain.told = true;
      if (sheetKind && sheetKind !== "note") return true;
    }
    const name = camera ? "camera" : "microphone";
    openSheet("sense", h(".head", null, h("span", { role: "heading", "aria-level": "2" }, off ? `Windows keeps the ${name} shut` : camera ? "My eyes for hands are not here yet" : mouth_ ? "My voice is not here yet" : "My ears are not here yet"), round("close", "Close", closeSheet)),
      off ? h("p.tip", null, off) : h("p.tip", null, `Still to be fetched: ${missing.join(", ")}. Until then ${camera ? "I cannot see your hands" : mouth_ ? "I can only write my answers" : "I cannot understand your voice"}.`),
      off && h("p.tip", null, "Then come back and try again. Windows does not ask by itself."),
      h(".two", null, off ? pill("pri", "Open that page of Windows", () => post("/api/senses", { open: camera ? "webcam" : "microphone" })) : pill("pri", "Models and set-up", () => go("models")),
        !mouth_ && pill("sec", "Try again", () => (closeSheet(), camera ? useHands(true) : talk || startTalk()))));
    return true;
  }
  let palm = null;
  let mouse = [innerWidth / 2, innerHeight / 2];
  // The light of his finger: a short ray that draws itself out as he moves, and a frame that glides
  // to what he points at. That thing answers a little, so he feels what he is holding.
  const ray = h("div", { id: "ray", "aria-hidden": "true", hidden: "" }), aim = h("div", { id: "aim", "aria-hidden": "true", hidden: "" });
  document.body.append(ray, aim);
  let light = [0, 0], aimed = null, rays = 0;
  function shine() {
    rays = 0;
    const on = following && !small();
    ray.hidden = !on;
    if (!on) return void ((aim.hidden = true), aimed?.classList.remove("aimed"), (aimed = null));
    const dx = mouse[0] - light[0], dy = mouse[1] - light[1], long = Math.hypot(dx, dy);
    light = [light[0] + dx * 0.2, light[1] + dy * 0.2];
    ray.style.transform = `translate3d(${mouse[0]}px, ${mouse[1]}px, 0) rotate(${Math.atan2(dy, dx)}rad) scaleX(${Math.min(1, 0.12 + long / 190)})`;
    if (long > 0.4) rays = requestAnimationFrame(shine);
    const over = document.elementFromPoint(...mouse)?.closest("button, a, .card, .win, input, textarea, select, summary, [role=button], video, audio");
    if (over !== aimed) {
      aimed?.classList.remove("aimed");
      aimed = over || null;
      aimed?.classList.add("aimed");
    }
    aim.hidden = !aimed;
    if (aimed) {
      const b = aimed.getBoundingClientRect();
      Object.assign(aim.style, { transform: `translate3d(${b.x - 6}px, ${b.y - 6}px, 0)`, width: `${b.width + 12}px`, height: `${b.height + 12}px` });
    }
  }
  /** Nothing of the hands stays on the screen when they are off: not the light, not the frame, not the thread. */
  function handsAway() {
    cancelAnimationFrame(rays), (rays = 0);
    aimed?.classList.remove("aimed"), (aimed = null), (palm = null);
    for (const node of [ray, aim, $("hand"), $("hand2"), $("tie")]) node && (node.hidden = true);
    if (duo) (duo = null), scene.turn(0, 0, false), stage.turn(0, 0, false);
    if ($("hand-says")) $("hand-says").textContent = "";
  }
  addEventListener("pointermove", () => following && (rays ||= requestAnimationFrame(shine)), { passive: true, capture: true });
  addEventListener("pointerdown", () => following && !aim.hidden && aim.animate([{ boxShadow: "0 0 0 0 #7cd8ffb0" }, { boxShadow: "0 0 0 22px #7cd8ff00" }], { duration: 420, easing: "ease-out" }), { capture: true });
  addEventListener("pointermove", (event) => (mouse = [event.clientX, event.clientY]), { passive: true, capture: true });
  let thrown = 0;
  /** One hand of light. free: it stands where the hand is, not at the pointer. */
  function drawPalm(box, hand, shows, awake, did, free) {
    const canvas = box.firstElementChild;
    const pen = canvas.getContext("2d");
    const { width, height } = canvas;
    pen.clearRect(0, 0, width, height);
    pen.lineCap = pen.lineJoin = "round";
    // It is drawn where he works: the tip of his finger lies on the pointer, as if he reached into the screen.
    const own = document.hasFocus() && !free;
    box.classList.toggle("near", Boolean(hand) && !small() && recall("jinn.hand", "on") !== "off");
    if (hand) {
      const palm_ = Math.hypot(hand[9][0] - hand[0][0], (hand[9][1] - hand[0][1]) * 0.75) || 0.2, grow = small() ? 0.44 * width / 0.62 : Math.min(620, 62 / palm_ * 1.35), tip = small() ? [hand[9][0], hand[9][1]] : hand[shows === "open" || shows === "fist" ? 9 : 8];
      const at = (i) => [width / 2 + (hand[i][0] - tip[0]) * grow, height / 2 + (hand[i][1] - tip[1]) * grow * 0.75];
      const color = !awake ? "#7f93b5" : did === "click" || did === "down" || shows.startsWith("pinch") ? "#ffbf5e" : "#7cd8ff";
      for (const [wide, alpha] of small() ? [[34, 1]] : [[16, 0.13], [7, 0.3], [2.6, 1]]) { // light, not a line: wide and faint, then thin and clear
        pen.strokeStyle = color, pen.globalAlpha = alpha, pen.lineWidth = wide;
        for (const bone of BONES) { pen.beginPath(); bone.forEach((i, n) => pen[n ? "lineTo" : "moveTo"](...at(i))); pen.stroke(); }
      }
      pen.globalAlpha = 1, pen.fillStyle = "#fff";
      for (let i = 0; i < 21; i++) if (!small() || [4, 8, 12, 16, 20].includes(i)) pen.beginPath(), pen.arc(...at(i), small() ? 20 : [4, 8, 12, 16, 20].includes(i) ? 4.6 : 2.4, 0, 7), pen.fill();
      if (!small() && shows.startsWith("pinch")) { const [x, y] = at(8); pen.strokeStyle = "#ffbf5e", pen.lineWidth = 2.4, pen.beginPath(), pen.arc(x, y, 26, 0, 7), pen.stroke(), pen.setLineDash([9, 7]), pen.strokeStyle = "#fbf1dc", pen.beginPath(), pen.arc(x, y, 34, performance.now() / 400, performance.now() / 400 + 6.2), pen.stroke(), pen.setLineDash([]); }
      if (!small()) box.style.transform = `translate3d(${(own && shows !== "open" ? mouse[0] : innerWidth * hand[9][0]) - 150}px, ${(own && shows !== "open" ? mouse[1] : innerHeight * hand[9][1]) - 150}px, 0)`;
    }
  }
  // Both hands together: what they did since the last look, for the thing that stands in front of him.
  let duo = null;
  function together(both) {
    const mine = both?.kind && !small() && document.hasFocus();
    if (!mine) return void (duo && ((duo = null), stage.now === "bench" ? window.jinn.bench.level() : (scene.turn(0, 0, false), stage.turn(0, 0, false))));
    if (duo?.id !== both.id) return void (duo = { ...both });
    const d = { x: both.x - duo.x, y: both.y - duo.y, spin: both.spin - duo.spin, grow: both.grow - duo.grow };
    duo = { ...both };
    if (coach.on) return;
    if (rooms.gallery.on) return rooms.gallery.two(d);
    if (rooms.tree.on) return rooms.tree.two(d);
    if (board.lens.card) return board.lens.two(d);
    if (stage.now === "bench") return window.jinn.bench.two(d, both.kind);
    const what = stage.now ? stage : scene;
    what.turn(d.x * 820, d.y * 620);
    if (d.grow) stage.now ? stage.closer(Math.exp(d.grow * 1.2)) : scene.zoom(Math.exp(d.grow * 1.2));
  }
  function drawHand(all) {
    if (!following) return; // the last pictures of the camera may come after he has switched it off
    const { hands = [], awake = false, shows = "", did = "", dark = false, event = [0], other = "", both = null } = all;
    coach.see(all);
    together(both);
    if (hands.length) scene.hand = performance.now() + 1500;
    if (event[0] !== thrown) {
      const first = !thrown && event[0] > 1;
      thrown = event[0];
      if (first || coach.on) { /* only the lesson looks at it */ }
      else if (event[1] === "swipe" && rooms.gallery.on) rooms.gallery.step(event[2] > 0 ? -1 : 1);
      else if (event[1] === "swipe" && board.lens.card) board.lens.next(event[2] > 0 ? -1 : 1); // the file before or after it
      else if (event[1] === "flick") inside.flick(event[2]);
      else if (!first && event[1] === "swipe" && !coach.on) board.any ? board.sweep(event[2]) : stage.now && look(stage.now);
      if (!first && event[1] === "spread") stage.now === "bench" ? window.jinn.bench.spread(event[2]) : stage.now && stage.closer(event[2] > 0 ? 1.5 : 0.62);
      if (!first && event[1] === "shake") sheetKind === "ask" ? sheet.querySelector(".ask .btn.sec")?.click() : run && (stop(), caption.write("Stopped")); // a shaken head: no, or enough
    }
    const pair = Boolean(both?.kind);
    drawPalm($("hand"), hands[0], shows, awake, did, pair);
    drawPalm($("hand2"), hands[1], other, awake, "", true);
    $("hand2").hidden = !hands[1] || small();
    // A thread of light between the hands, as long as they hold something together.
    const tie = $("tie");
    tie.hidden = !pair || !hands[1] || small();
    if (!tie.hidden) {
      const [a, b] = hands.map((one) => [innerWidth * one[9][0], innerHeight * one[9][1]]), long = Math.hypot(b[0] - a[0], b[1] - a[1]);
      tie.style.width = `${long}px`, tie.style.transform = `translate3d(${a[0]}px, ${a[1]}px, 0) rotate(${Math.atan2(b[1] - a[1], b[0] - a[0])}rad)`;
    }
    // An open hand moves the ball a little with it, as if there were air between them.
    const now = awake && hands[0] ? hands[0][9] : null;
    if (rooms.gallery.on) now && palm && shows === "open" ? rooms.gallery.drag(now[0] - palm[0]) : rooms.gallery.drag(0, false);
    else if (now && palm && shows === "open" && !small()) ({ bench: window.jinn.bench, mind: stage, space: stage }[stage.now] || scene).turn((now[0] - palm[0]) * 420, (now[1] - palm[1]) * 300);
    else if (palm) scene.turn(0, 0, false), stage.turn(0, 0, false);
    palm = shows === "open" ? now : null;
    $("hand-says").textContent = small() ? SHOWN[shows] || "" : coach.line(all); // what is understood, or what to change
    if ($("grasp")) $("grasp").querySelector("em").textContent = dark ? "too dark" : hands.length ? (hands[1] ? "both" : "on") : "show your hand";
  }
  // Drawn hands that show each sign, beside what it does. They come by themselves the first times.
  const SIGNS = [["11111", "Open hand", "Half a second wakes it. Then it rests"], ["01000", "Index finger", "Moves"], ["pinch", "Thumb to index", "Click. Hold to drag"], ["pinch2", "Thumb to middle", "Right click"], ["01100", "Two fingers", "Scroll"], ["01110", "Three fingers", "Larger, smaller"], ["throw", "Throw your open hand", "Sideways: window before, or cards away. Up: next"], ["10001", "Telephone", "Calls Jinn"], ["00000", "Fist, one second", "Stops"]];
  const BOTH = [["pinch pinch", "Both pinched", "Move: turns it. Twist: rolls it. Apart: larger"], ["pinch 11111 hold", "One holds, the other pinches too", "The part grows, shrinks and turns"], ["01000 pinch", "One points, the other pinches", "A steady click. Hold to drag"], ["11111 11111 throw", "Both open, thrown apart", "Takes it apart. Together: puts it together"]];
  function signPicture(kind) { signs.only = kind; const made = signs(); signs.only = ""; return made; }
  function signs() {
    const pairs = (kind) => { // two small hands beside each other, the second one as in a mirror
      const [left, right, more] = kind.split(" "), canvas = h("canvas", { width: "104", height: "104" }), pen = canvas.getContext("2d");
      pen.drawImage(draw(left), -4, 26, 62, 62), pen.save(), pen.translate(108, 26), pen.scale(-1, 1), pen.drawImage(draw(more === "hold" ? "pinch" : right), 0, 0, 62, 62), pen.restore();
      pen.strokeStyle = "#f6e7c8", pen.lineWidth = 3, pen.lineCap = "round";
      for (const [x, way] of [[40, -1], [64, 1]]) if (kind !== "01000 pinch") pen.beginPath(), pen.moveTo(x, 14), pen.lineTo(x + way * 22, 14), pen.moveTo(x + way * 15, 8), pen.lineTo(x + way * 22, 14), pen.lineTo(x + way * 15, 20), pen.stroke();
      return canvas;
    };
    const draw = (kind) => {
      const canvas = h("canvas", { width: "104", height: "104" }), pen = canvas.getContext("2d");
      const open = kind === "throw" ? "11111" : kind === "pinch" ? "11111" : kind === "pinch2" ? "11111" : kind;
      pen.scale(2, 2), pen.lineCap = pen.lineJoin = "round";
      if (kind === "throw") pen.translate(7, 0);
      const roots = [[15, 33], [18, 23], [24, 21], [30, 22], [35, 25]], tips = [[7, 23], [14, 6], [24, 3], [33, 6], [41, 13]], meet = kind === "pinch" ? [11, 14] : [15, 12];
      roots.forEach((root, i) => {
        const to = (kind === "pinch" && i < 2) || (kind === "pinch2" && (i === 0 || i === 2)) ? meet : open[i] === "1" ? tips[i] : [root[0] + (i ? 1 : 6), root[1] + (i ? 7 : -1)];
        const bend = to === meet ? [(root[0] + to[0]) / 2 + (i ? 3 : -3), (root[1] + to[1]) / 2] : [(root[0] + to[0]) / 2, (root[1] + to[1]) / 2];
        pen.strokeStyle = "#7cd8ff", pen.lineWidth = 1.9, pen.beginPath(), pen.moveTo(25, 45), pen.lineTo(...root), pen.lineTo(...bend), pen.lineTo(...to), pen.stroke();
        pen.fillStyle = to === meet ? "#ffbf5e" : "#fbf1dc", pen.beginPath(), pen.arc(...to, to === meet ? 3 : 2.1, 0, 7), pen.fill();
      });
      if (kind === "throw") for (const y of [14, 24, 34]) pen.strokeStyle = "#f6e7c890", pen.beginPath(), pen.moveTo(-5, y), pen.lineTo(3, y), pen.stroke();
      return canvas;
    };
    if (signs.only) return signs.only.includes(" ") ? pairs(signs.only) : draw(signs.only);
    const box = h("aside.surface", { "aria-label": "Signs of the hand" }, h("header", null, h("b", null, "Your hand does this"), pill("pri.sm", "Teach me live", () => (box.remove(), coach.open())), round("close", "Close", () => box.remove())), h("section", null, ...SIGNS.map(([kind, sign, does]) => h(".", null, draw(kind), h("span", null, h("b", null, sign), h("small", null, does))))), h("section", null, h("b.of", null, "Both hands together"), ...BOTH.map(([kind, sign, does]) => h(".", null, pairs(kind), h("span", null, h("b", null, sign), h("small", null, does)))), h("b.of", null, "Your head"), h("p.tip", null, "Shake it: no, or stop talking. Nodding never means yes: that you press or say.")));
    box.id = "signs";
    $("signs")?.remove();
    page.append(box);
  }
  async function useHands(on, quietly = false) {
    const response = await post("/api/hands", { on }).catch(() => null);
    if (!response?.ok && on && !quietly && await explain("camera")) return false;
    if (!response?.ok) return note((await response?.json().catch(() => null))?.error || "The camera could not be started.", true), false;
    if (on) {
      followHands();
      const times = Number(recall("jinn.signs", "0"));
      if (!times && !small() && !quietly) setTimeout(() => following && coach.open(), 900); // the first time he is taught, finger by finger
      else if (times < 3 && !small() && !quietly) signs();
      if (times < 3) remember("jinn.signs", String(times + 1));
    } else (following = false), handsAway(), $("signs")?.remove(), coach.close();
    return true;
  }
  /** Eyes and hands say in a word whether they are on. */
  function tellSense(id, name, on, tip) {
    const node = $(id);
    if (node.dataset.now === String(on)) return;
    node.dataset.now = String(on);
    node.setAttribute("aria-pressed", String(on));
    node.setAttribute("aria-label", `${tip.split("|")[0]}: ${on ? "on" : "off"}`);
    node.dataset.tip = tip;
    node.querySelector("svg").replaceWith(icon(name));
    node.querySelector("em").textContent = on ? "on" : "off";
  }
  function tick() {
    const now = new Date();
    const power = grown && tick.battery ? ` ${tick.battery}` : tick.battery || "";
    $("clock").replaceChildren(now.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }), h("small", null, `${now.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" })}${power && `, ${power.trim()}`}`));
    clearTimeout(tick.next);
    tick.next = setTimeout(tick, 60050 - (Date.now() % 60000));
    if (!document.hidden) fetch("/api/vitals").then((r) => r.json()).then((v) => {
      dial.vitals(v);
      city?.busy(v.processor);
      warn(v);
      const text = v.battery === null ? "" : `${v.battery}%${v.charging ? " charging" : ""}`;
      if (text !== tick.battery) (tick.battery = text), tick();
    }).catch(() => {});
  }
  // Red is only for what needs him now. It stands in the city too, over the middle of everything.
  let dismissed = "";
  function warn(v) {
    const wrong = v.memory >= 92 ? ["memory", `Memory ${v.memory}% full`, "Close a program you do not need, or everything becomes slow."] : v.battery !== null && v.battery <= 15 && !v.charging ? ["battery", `Battery ${v.battery}%`, "Plug the laptop in."] : null;
    const box = $("alert");
    if (!wrong) dismissed = "";
    city?.alert("", wrong ? undefined : "");
    if (!wrong || dismissed === wrong[0]) return void (box.hidden = true);
    if (box.dataset.what === wrong[1] && !box.hidden) return;
    box.dataset.what = wrong[1];
    box.replaceChildren(h("i"), h("div", null, h("b", null, wrong[1]), h("span", null, wrong[2])), round("close", "Close", () => ((dismissed = wrong[0]), (box.hidden = true))));
    box.hidden = false;
  }
  async function survey() { // the city follows his real folders
    if (!survey.now || !document.hidden) await fetch("/api/space").then((r) => r.json()).then((space) => { if (String(survey.now) !== (survey.now = JSON.stringify(space.folders))) stage.land(space); machineBar(space); }).catch(() => {});
    setTimeout(survey, survey.now ? 45000 : 1500);
  }
  function showEyes(on, sees = "") {
    tellSense("eye", on ? "eye" : "eyeoff", on, on ? "Jinn’s eyes are open|It reads the window you work in. Press to close them" : "Jinn’s eyes are closed|It does not look at your screen. Press to open them, then ask “what is this?”");
    if ($("eye")) $("eye").querySelector("em").textContent = !on ? "closed" : sees ? `on ${sees.slice(0, 14)}` : "open"; // what it reads now, so that he can see that it works
    settings.eyes = on;
  }

  // ── Asking and answering ──────────────────────────────────────────────
  // He may mean the part in his hand. The server decides; this only says when its picture is worth drawing.
  const ABOUT_IT = new RegExp("\\b(?:this|that|it|part|piece|thing|holding|hold|pointed|pointing|selected|chosen|clicked)\\b|এটা|এইটা|ওটা|পার্ট|অংশ|জিনিস|পয়েন্ট|ধর|সিলেক্ট".normalize("NFC"), "i");
  /** live: Gemini Live handed this wish on. What was answered online it says itself; the rest Jinn says. Gives the turn. */
  /** How long he waited, in numbers only and on this computer only: from his last word to Jinn's first sound. */
  let pace = null, fillers = 0;
  const FILLERS = {
    soon: [["Let me think.", "One moment.", "Let me see."], ["একটু ভাবছি।", "এক মুহূর্ত।", "দেখছি।"]],
    long: [["I am still working on it.", "Still on it, this takes a little."], ["এখনো কাজ করছি।", "একটু সময় লাগছে, থামিনি।"]],
  };
  async function send(text, spoken = false, live = false, half = false) {
    // He had begun to speak over the last words of an answer, and that answer had then ended by itself: nobody gave the voice back, and
    // the next answer was written but never heard (found on 31 Dec 2026 by walking through the ear).
    if (held && !live) goOn();
    const mine_ = spoken && !live ? pace : null;
    pace = null;
    // It must never look as if it had stopped: a word when the answer takes longer than a breath, one more when it takes long.
    const bangla = /[\u0980-\u09ff]/.test(text), told = ++fillers, waiting = [];
    unchoose();
    const current = { abort: new AbortController(), speaker: null, text, answered: false, session };
    room.began(text);
    // First of all: does he mean what lies open here? Only then may anything make room for the answer. Until 28 Dec 2026
    // the folder was cleared away first, and then nobody knew any more which folder he meant.
    const picture = live ? {} : shown.use(); // what he pasted belongs to exactly this
    current.did = !live && !picture.picture && person.who !== "guest" ? inside.hear(text) : "";
    run = current;
    chat.querySelector(".hello")?.remove();
    if (day(Date.now()) !== newestDay) chat.append(h("p.day", null, (newestDay = day(Date.now()))));
    if (!current.did && sheetKind && sheetKind !== "ask") closeSheet();
    if (small()) showing = true;
    caption.give(text);
    if (stage.now === "" && !current.did && !board.shelf.on && !board.lens.card) board.clear(); // a folder or file that he looks at stays while he talks
    scene.pulse("chat", true, 4);
    const mine = live ? h("i") : addUser(text);
    const reply = addReply();
    current.rows = [mine, reply.node];
    const steps = makeSteps(reply);
    setState(chosen().id === "deep" ? "hard" : "normal", "Thinking");
    window.jinn.doing.begin(text);
    current.abort.signal.addEventListener("abort", () => (window.jinn.doing.end(), window.jinn.feel.search()));
    if (voiceOn && !live && !(room.on && !spoken)) current.speaker = makeSpeaker(() => { // in the learning room he reads; “Read it to me” stands under each answer
      if (current.speaker?.soft) return; // that was only "let me think"
      current.answered = true;
      if (mine_ && !mine_.told) {
        mine_.told = true;
        const from = (at) => Math.round((at || 0) - mine_.ended);
        post("/api/pace", { heard: from(mine_.heard), first: from(mine_.first || performance.now()), sound: from(performance.now()) }).catch(() => {});
      }
      if (run === current) setState("speak", "Speaking");
      if (waits) setTimeout(sendWaiting, 1200);
    });
    let answer = "";
    let finished = false;
    let problem = null;
    current.since = performance.now(), wakeMini.beat();
    waiting.push(setInterval(() => run === current && !answer ? refresh() : 0, 500));
    if (spoken && current.speaker) {
      const say = (words) => run === current && !answer && !question && current.speaker?.filler(words[Number(bangla)][told % words[0].length]);
      waiting.push(setTimeout(say, 1400, FILLERS.soon), setTimeout(say, 9000, FILLERS.long), setTimeout(say, 24000, FILLERS.long));
    }
    current.abort.signal.addEventListener("abort", () => (waiting.forEach(clearTimeout), window.jinn.goal?.paused()));
    let maybeMusic = false; // it opened something that may be playing now
    if (person.who !== "guest" && !live && !picture.picture && ownWords(text, reply, current)) return;
    // What goes through the gate on the map is this question itself, on its way to the large model.
    const goes = chosen().online ? setTimeout(() => run === current && window.jinn.city?.online("out"), 350) : 0;
    const home = () => (clearTimeout(goes), window.jinn.city?.online(""));
    try {
      const response = await post("/api/chat", { ...picture, text, session: current.session, level: room.on ? room.level : undefined, kind: room.on ? room.kind : undefined, root: room.on ? room.root : undefined, model: chosen().id, spoken, half, here: inside.report(), bench: stage.now === "bench" && !small() ? window.jinn.bench?.about(text.length < 260 && ABOUT_IT.test(text)) : undefined }, current.abort.signal);
      if (!response.ok) throw await failure(response);
      for await (const event of events(response)) {
        wakeMini.beat(); // something really came: the eye shows that the work goes on
        if (event.type === "alive") continue;
        if (event.type === "delta" && !answer && goes) window.jinn.city?.online("in");
        if (event.type === "done" || event.type === "error" || event.type === "tool") home();
        if (event.type === "mood") {
          window.jinn.feel.set(event.name, event.strong);
        } else if (event.type === "delta") {
          if (!answer) window.jinn.doing.think("Writing the answer");
          if (maybeMusic && current.speaker && !answer && (await music.now()).playing) {
            current.speaker.stop(); // he is listening to the song, so the answer is only written
            current.speaker = null;
          }
          if (!answer) waiting.splice(0).forEach(clearTimeout), setTimeout(refresh);
          answer += event.text;
          reply.write(answer, false);
          if (Math.random() < 0.25) scene.pulse("chat", false);
          if (mine_) mine_.first ||= performance.now();
          current.speaker?.add(event.text);
        } else if (event.type === "done") {
          finished = true;
          window.jinn.doing.end(), window.jinn.feel.search();
          current.turn = event.turn;
          // Live is told every answer and says it itself. Only when nothing may go online is it kept from Live, and then this computer says it.
          if (live && voiceOn && settings.share !== true && !event.online && answer.trim() && !maybeMusic) (current.speaker = makeSpeaker(() => run === current && setState("speak", "Speaking"))), current.speaker.add(answer);
          if (!small() && !room.on && !page.classList.contains("talking")) { // short answers stand under the Orb; a long one needs a page
            if (answer.length > 420 || /```|\$\$|\n\s*(?:[-*]|\d+[.)])\s/.test(answer)) converse(true);
            else if (!voiceOn) caption.write(answer.trim());
          }
          awaiting = /[?？]\s*$/.test(answer.trim());
          reply.tell(event.model === "instant" ? `At once · ${event.seconds} s` : `${event.online ? "Online" : "On this PC"} · ${event.seconds} s`);
          reply.foot.title = event.model;
          if (event.knew) scene.recall(event.knew);
          steps.finish();
          addFeedback(reply, event.turn, answer);
          setTimeout(() => room.answered(current.session, answer, reply.foot, event.mended), 30);
        } else if (event.type === "tool") {
          if (["search_in_browser", "open_website", "click_on_page", "media_control", "play_video"].includes(event.name)) maybeMusic = true;
          if (event.name === "watch_screen") setTimeout(lookAlong, 1500);
          setState("tool", event.label);
          window.jinn.doing.tool(event), window.jinn.feel.search(event.name);
          steps.start(event), room.step(event, reply);
        } else if (event.type === "scan") {
          stage.scan(event), window.jinn.doing.scan(event);
        } else if (event.type === "goal") {
          if (!small() && !room.plan(event)) window.jinn.goal.show(event);
          if (event.say) setState("tool", event.say);
        } else if (event.type === "progress") {
          steps.progress(event), window.jinn.doing.progress(event);
        } else if (event.type === "unseen") {
          steps.unseen(event), window.jinn.feel.set("sorry");
        } else if (event.type === "result") {
          steps.end(event), room.step(event, reply);
          window.jinn.feel.search("", event.ok), event.ok || event.title === "Not allowed" || window.jinn.feel.set("sorry");
          window.jinn.doing.result(event);
          setState("normal", "Thinking");
        } else if (event.type === "confirm") {
          setState("listen", "Your answer?");
          window.jinn.doing.asks(true);
          steps.ask(event);
        } else if (event.type === "preparing") {
          setState("tool", event.label);
        } else if (event.type === "thinking") {
          setState("hard", "Thinking deeply"), window.jinn.doing.think("Thinking deeply");
        } else if (event.type === "private") {
          home();
          setState("normal", "Private, thinking on this PC"), window.jinn.doing.think("Private, thinking on this PC");
          scene.mark("shield", true);
        } else if (event.type === "fallback") {
          answer = answer.slice(0, event.keep);
          reply.write(answer);
          if (event.key === "refused" || event.key === "missing") showKey(event.key);
          else if (!$("netline")) note(`${event.message}. The brain on this laptop answers instead.`, true); // the line at the top says it already
        } else if (event.type === "error") {
          throw new Error(event.message);
        }
      }
      if (!finished) throw new Error("The connection closed before the answer was complete");
    } catch (error) {
      problem = error;
    }

    if (!finished) steps.finish();
    if (current.abort.signal.aborted) {
      if (!finished) {
        reply.tell("Stopped");
        if (!answer) reply.said.textContent = "Stopped.";
      }
      return;
    }
    home();
    if (problem) {
      current.speaker?.stop();
      reply.node.classList.add("trouble");
      reply.write(`${answer ? `${answer}\n\n` : ""}${problem.message}.`.replace("..", "."));
      reply.tell(h("button.btn.sec.sm", { onclick: () => run || send(text) }, "Try again"));
      run = null;
      setState("error", "That did not work"), window.jinn.doing.end(false), window.jinn.feel.search(), window.jinn.feel.set("sorry");
      idleTimer = setTimeout(rest, talk ? 1500 : 4000);
      refresh();
      return;
    }
    if (current.speaker) {
      await current.speaker.finish();
      if (current.speaker.error && !(/not installed/.test(current.speaker.error.message) && await explain("mouth"))) note(`The voice failed: ${current.speaker.error.message}`, true);
    }
    if (run === current) {
      run = null;
      rest();
      refresh();
      if (roomNext) { const { id, say, addons } = roomNext; (roomNext = null), addons ? room.needs(addons) : await room.enter(id, say); } else sendWaiting();
    }
    return current.turn;
  }

  // ── Live: talking through Gemini, without waiting ─────────────────────
  // The page only carries sound: what he says goes out while he talks, what comes back is played at once.
  // A question of Jinn before something serious is still heard by the ears of this computer.
  function goLive(mine, again = 0) {
    const line = new WebSocket(`ws://${location.host}/api/live`), live = { line, ready: false, his: null, own: null, asked: new Set(), left: mine.live?.left || new Map(), turn: mine.live?.turn || null, job: mine.live?.job || null, held: mine.live?.held || [] };
    line.binaryType = "arraybuffer";
    mine.live = live;
    const hush = () => { lips.playing.splice(0).forEach((s) => { s.onended = null; try { s.stop(); } catch { /* over already */ } }), (lips.ends = 0), (voiceLevels = null), music.room(false); };
    live.hush = hush;
    const over = (why) => {
      if (talk !== mine || mine.live !== live) return;
      hush();
      const held = live.held.splice(0);
      mine.live = null; // the ears of this computer go on, with what he said meanwhile
      mine.back = true, $("netline") || note(`${why}. Jinn listens and speaks on this computer. Live comes back by itself.`, true), setState("listen", "Listening");
      live.turn = null;
      held.forEach((chunk) => chunk instanceof Float32Array && talk === mine && hearFrame(mine, chunk));
    };
    // A line that breaks is laid again without a word; what he says meanwhile is kept and sent then. The other voice
    // takes over only when Google stays away (29 Dec 2026: "in Live it suddenly talks with the offline voice").
    line.onclose = () => {
      if (talk !== mine || mine.live !== live || live.ended) return;
      live.ready = false;
      if (!window.jinn.netUp) return over("No internet"); // no use in trying: the ears of this computer go on at once
      if (again >= 5) return over("Live cannot be reached");
      setTimeout(() => talk === mine && mine.live === live && goLive(mine, again + 1), Math.min(4000, 250 * 2 ** again));
    };
    line.onmessage = async ({ data }) => {
      if (talk !== mine) return line.close();
      if (data instanceof ArrayBuffer) return (mine.waits = null), sing(new Int16Array(data));
      const now = JSON.parse(data);
      if (now.type === "you" || now.type === "wish" || now.type === "over") mine.waits = null; // he is being answered
      if (now.type === "ready") {
        (live.ready = true), (again = 0), run || setState("listen", "Live");
        if (!mine.warm) (mine.warm = true), quickly(mine, Array.from({ length: frames(0.5) }, () => new Float32Array(FRAME)), "bn").catch(() => {}); // the small ear is slow the first time, and then his first sentence was cut at a breath
        const held = live.held.splice(0);
        const lost = mine.waits; // his last sentence was still without an answer when the line broke: it is said again for him, else he would have to do it (31 Dec 2026)
        mine.waits = null;
        if (lost && performance.now() - lost.at < 25000) held[0] === "start" ? held.splice(1, 0, ...lost.heard) : held.unshift("start", ...lost.heard, "end");
        const half = live.turn?.sent && !held.some((one) => typeof one === "string"); // he is in the middle of a sentence, and the new line knows nothing of its beginning
        if (held.length && held[0] !== "start" || half) pour(live, "start");
        (half ? live.turn.heard : held).forEach((chunk) => pour(live, chunk));
      } else if (now.type === "mood") window.jinn.feel.set(now.name, now.strong);
      else if (now.type === "again") (live.ready = false), live.asked.forEach((id) => live.left.set(id, true)), live.asked.clear(); // the new line does not know these calls
      else if (now.type === "end") over(now.why.replace(/[.?]$/, "")), (live.ended = true), line.close();
      else if (now.type === "hush") hush(), (live.own = null);
      else if (now.type === "amiss") live.own?.reply?.tell("Live only said so. Now it is really done"), (live.own = null);
      else if (now.type === "he") {
        live.own = null;
        live.his ||= { text: "", node: null };
        live.his.text += now.text, (live.said_ = (live.said_ || "") + now.text);
        live.his.node ? (live.his.node.querySelector(".said, p, div")?.replaceChildren(live.his.text.trim())) : (chat.querySelector(".hello")?.remove(), (live.his.node = addUser(live.his.text.trim())));
        caption.hear(live.his.text.trim());
        live.mute = stops(wordsOf(live.his.text)); // also what Jinn itself is saying or doing, and no "okay, I stop" after it
        if (live.mute) hush(), stop();
        if (/[\u0980-\u09ff]/.test(now.text)) lastLanguage = "-bn"; else if (/[a-z]{3}/i.test(now.text)) lastLanguage = "-en";
      } else if (now.type === "you") {
        live.added = `${live.added || ""}${live.said_ || ""}`;
        if (settle() !== null) live.added = "";
        if (live.mute) return;
        live.his = null;
        live.own ||= { text: "", reply: addReply() };
        live.own.text += now.text, live.own.reply.write(live.own.text), live.own.reply.tell("Live");
      } else if (now.type === "over") added(), (live.own = live.his = null), (live.mute = false), live.said?.();
      else if (now.type === "wish") {
        live.asked.add(now.id);
        const words = live.his?.text || "";
        if (question) {
          const about = (mine.live || live).job, yes = settle();
          if (yes !== null && (about && alike(about.wish, now.wish) || wordsOf(words).length < 7)) return void line.send(JSON.stringify({ do: "done", id: now.id, here: true })); // only his yes or no, which Google handed on as a wish
          if (yes !== true && about) (mine.gone ||= new Set()).add(about.id); // it is replaced by this one, so nobody is told that it did not work
          if (yes === null && question) await question.answer(false), stop(); // he wants something else now
        }
        live.his = null, (live.added = "");
        const now_ = mine.live || live, going = run && now_.job; // what is being done for his last wish
        let turn = null;
        if (going && alike(going.wish, now.wish)) turn = await going.done; // the same once more: it goes on, and both hear what came of it
        else {
          // Every new sentence used to break off what was being done: he said “click it” and then “well?”, and the click was gone (31 Dec 2026).
          if (going && !INSTEAD.test(`${words} ${now.wish}`)) await Promise.race([going.done, new Promise((go) => setTimeout(go, 20000))]);
          if (talk !== mine) return;
          if (run) stop();
          if (inside.hear(now.wish)) return void (line.readyState === 1 && line.send(JSON.stringify({ do: "done", id: now.id, here: true })));
          live.wish = now.id;
          const job = { id: now.id, wish: now.wish, done: send(now.wish, true, true).catch(() => null) };
          (mine.live || live).job = job;
          turn = await job.done;
          for (const one of [mine.live, live]) if (one?.job === job) one.job = null;
        }
        const here = mine.live || live, to = here.ready ? here.line : line; // the line may have been laid anew meanwhile
        if (talk !== mine || mine.gone?.delete(now.id) && !live.asked.has(now.id)) return;
        if (live.asked.delete(now.id) && to === line && to.readyState === 1) return line.send(JSON.stringify({ do: "done", id: now.id, turn }));
        const yes = live.later === now.id, left = here.left.delete(now.id);
        if (yes) live.later = null;
        if (!yes && !left && to === line) return;
        // Google throws a call away when he speaks during it. The work went on all the same, so what came of it is told as soon as both are quiet.
        for (let n = 0; n < 60 && (mine.live?.turn || lips.playing.length || performance.now() - (mine.calm || 0) < 1800); n++) await new Promise((go) => setTimeout(go, 300));
        if (talk === mine && mine.live?.ready) mine.live.line.send(JSON.stringify({ do: yes ? "later" : "after", turn, wish: now.wish }));
      } else if (now.type === "never mind") now.ids.forEach((id) => live.asked.delete(id) && live.left.set(id, true));
    };
    /** His yes or no to an open question, out of the words that Google wrote down. true, false, or null: it was neither. */
    function settle() {
      const open = question, words = wordsOf(live.said_ || "");
      live.said_ = "";
      if (!open || !words.length) return null;
      // While Jinn is still asking, only a word counts that is not in the question itself.
      const mine_ = live.early ? words.filter((w) => !live.early.includes(w)) : words, allow = saidYes(mine_);
      if (allow === null) return null;
      open.answer(allow, allow && open.always && ALWAYS.test(mine_.join(" ")) || undefined);
      return allow;
    }
    /** “Make a file”, and while Jinn asks for his yes: “its name is test”. Live had heard the name and asked for the right one, but the program still
        waited with the old wish, and his yes would have made the wrong file (31 Dec 2026). So Live hands on the whole wish anew. */
    function added() {
      const more = `${live.added || ""}${live.said_ || ""}`.trim();
      live.added = "";
      if (settle() !== null || !question || wordsOf(more).length < 2 || live.mute || line.readyState !== 1) return;
      line.send(JSON.stringify({ do: "text", text: `[program] The program still waits for his yes to exactly this: “${question.say}”. Meanwhile he said: “${more.slice(0, 300)}”. If that changes or adds to his wish, call do_on_computer now with the whole wish as it is now, without a word before. If it was only a remark, stay silent.` }));
    }
    /** A question before something serious, in the same voice as everything else. */
    live.ask = (say) => new Promise((go) => {
      if (!live.asked.delete(live.wish)) return go(false);
      live.later = live.wish;
      line.send(JSON.stringify({ do: "ask", id: live.wish, say, bangla: lastLanguage !== "-en" }));
      const quiet = () => (lips.playing.length ? setTimeout(quiet, 120) : ((live.said = null), go(true)));
      live.said = () => setTimeout(quiet, 150);
      setTimeout(() => live.said && ((live.said = null), go(true)), 7000);
    });
    function sing(pcm) {
      if (!voiceOn || live.mute) return;
      unlockSound();
      if (own()) run?.speaker?.stop(), (out.ends = 0); // Live answers him now: the other voice stops in the middle of its word
      const samples = Float32Array.from(pcm, (v) => v / 32768), buffer = out.ctx.createBuffer(1, samples.length, 24000), source = out.ctx.createBufferSource();
      buffer.copyToChannel(samples, 0), (source.buffer = buffer), source.connect(out.gain);
      const start = Math.max(out.ctx.currentTime + (lips.playing.length ? 0.01 : 0.06), lips.ends);
      lips.ends = start + buffer.duration, source.start(start);
      played.push({ at: start, wave: thin(samples, 24000 / THIN) });
      const step = Math.floor(24000 / SOUND_FPS), loud = [], bands = [];
      for (let i = 0; i + step <= samples.length; i += step) { let sum = 0; for (let j = i; j < i + step; j += 4) sum += samples[j] ** 2; loud.push(Math.min(1, Math.sqrt((sum * 4) / step) * 4.2)), bands.push(tones(samples, i, i + step, 24000).map((v) => Math.min(1, Math.sqrt(v) * 6))); }
      const levels = { loud, bands, samples, rate: 24000, start, long: buffer.duration };
      if (!lips.playing.length) music.room(true), setState("speak", "Speaking"), hearVoice();
      lips.playing.push(source);
      setTimeout(() => lips.playing.includes(source) && ((voiceLevels = levels), hearVoice()), Math.max(0, (start - out.ctx.currentTime) * 1000));
      source.onended = () => { lips.playing.splice(lips.playing.indexOf(source), 1); if (voiceLevels === levels) voiceLevels = null; if (!lips.playing.length) music.room(false), run || setState("listen", "Live"); };
    }
  }
  const INSTEAD = /(?:^|[\s,।])(?:না|নাহ|থামো|থাম|বাদ|বাতিল|ভুল|বরং|no|not that|stop|instead|cancel|wrong|leave it|forget it)(?=[\s,।.!]|$)/iu;
  /** Two wishes that mean the same: he asks again because nothing has come yet. */
  function alike(a, b) {
    const one = new Set(wordsOf(a)), two = new Set(wordsOf(b)), both = [...one].filter((w) => two.has(w)).length;
    return both > 0 && both / Math.max(one.size, two.size) >= 0.7;
  }
  /** One piece of sound for Live. Google is told when he begins and when he has finished; it is not left to guess it from a pause.
      Until 31 Dec 2026 every silence of 0.9 seconds ended his turn: “in the Downloads folder…”, a breath, and Jinn answered the half of it.
      Now the same three things decide as without Live: his last word, the melody of his voice, and the length of the pause. And before Google
      hears that somebody speaks, it is certain that somebody does: a knock used to break off Jinn's sentence and the work it was doing. */
  function liveFrame(mine, chunk, loudness, limit, base, speaking) {
    const live = mine.live;
    let turn = live.turn;
    if (!turn) {
      mine.before.push(chunk);
      if (mine.before.length > frames(0.6)) mine.before.shift();
      mine.loud = loudness > limit ? mine.loud + 1 : Math.max(0, mine.loud - 1);
      if (mine.loud < (speaking ? 4 : 2)) return;
      live.turn = { heard: mine.before.splice(0), voiced: mine.loud, quiet: 0, checks: 0, sent: false, asks: false, melody: null, wait: frames(1.3), over: speaking };
      mine.loud = 0;
      return;
    }
    turn.heard.push(chunk);
    if (turn.heard.length > frames(turn.sent ? 24 : 4)) turn.heard.shift();
    if (loudness > (speaking ? limit : base * 0.7)) turn.voiced++, (turn.quiet = 0), (turn.melody = null), (turn.wait = frames(1.3));
    else turn.quiet++;
    if (!turn.sent) {
      if (++turn.checks % 3 === 0 && !turn.asks && (!turn.over || turn.heard.length > frames(0.7))) surely(mine, live, turn);
      if (turn.quiet > frames(0.9) && !turn.asks) live.turn = null; // a knock, a cough, a chair
      return;
    }
    pour(live, chunk);
    if (turn.quiet === frames(0.3)) finished(mine, turn);
    if (turn.quiet >= turn.wait) (live.turn = null), (mine.waits = { heard: turn.heard, at: performance.now() }), (mine.calm = performance.now()), pour(live, "end"), run || setState("easy", "Understanding");
  }
  async function surely(mine, live, turn) {
    turn.asks = true;
    let voice = 1; // when the check itself does not work he is heard rather than not
    try {
      const response = await fetch("/api/voice", { method: "POST", headers: { "Content-Type": "audio/wav" }, body: toWav(turn.heard.slice(-frames(2))) });
      if (response.ok) voice = (await response.json()).voice;
    } catch { /* see above */ }
    turn.asks = false;
    if (!turn.sent && isOwn(turn.heard)) return void (mine.live?.turn === turn && (mine.live.turn = null));
    const now = mine.live; // the line may have been laid anew meanwhile, and takes the turn along
    if (talk !== mine || !now || now.turn !== turn || turn.sent || voice < 0.15) return;
    turn.sent = true;
    if (now.ready) mine.waits = null;
    now.hush(), (now.own = null);
    now.said_ = "", now.early = question && !question.ready ? wordsOf(question.say) : null;
    pour(now, "start"), turn.heard.forEach((part) => pour(now, part));
    run || setState("listen", "Listening");
  }
  async function finished(mine, turn) {
    const at = turn.voiced, words = quickly(mine, turn.heard.slice(-frames(5)), lastLanguage === "-en" ? "en" : "bn").catch(() => null); // Google writes his words down only after the end, so the small ear tells the last one
    try {
      const response = await fetch("/api/turn", { method: "POST", headers: { "Content-Type": "audio/wav" }, body: toWav(turn.heard.slice(-frames(8))) });
      if (response.ok) turn.melody = (await response.json()).finished;
    } catch { /* the usual pause is used */ }
    if (turn.voiced !== at) return; // he goes on already
    const m = turn.melody;
    turn.wait = frames(1.8); // not before the last word is known: “in the folder” can sound as if it were all
    const said = ((await words)?.heard || "").trim();
    if (turn.voiced !== at) return;
    turn.wait = frames(pauseFor(said, m)), (turn.said = said);
  }
  /** How many seconds of silence end his turn, out of his last word and the melody of his voice. */
  function pauseFor(said, m) {
    const usual = m === null ? 1.3 : m > 0.8 ? 0.6 : m > 0.45 ? 1 : 1.8;
    const plain = said.replace(/\s+তো[\s.।,!?]*$/u, ""); // “খুলে দাও তো” is whole, “আমি তো” is not
    if (plain !== said && COMPLETE.test(plain)) said = plain;
    if (DANGLING.test(said)) return Math.max(usual, 2.7); // “the file that is in…”: more is coming
    if (COMPLETE.test(said) || /[?？]$/.test(said)) return Math.min(usual, (m ?? 0) > 0.3 ? 0.65 : 0.95);
    // “in my picture folder”, “the Downloads folder”, “tomorrow I”: nobody ends there. “আমি কালকে…”, a breath, “সিলেট যেতে চাই” was cut after 1.7 seconds and Sylhet was lost (31 Dec 2026).
    return HANGS.test(said.replace(/[\s.।,!…]+$/u, "")) ? Math.max(usual, 2.3) : usual;
  }
  // Is it only Jinn's own voice, out of the loudspeaker and back into the microphone? It is known what is played at each moment, so the rise and
  // fall of the two is laid over each other: an echo goes up and down exactly as what was played, a little later; his voice does not. How loud it
  // is does not matter then. The waves themselves were compared until 31 Dec 2026: a hundredth of a second of unrest in the clock, and an echo in
  // twelve was taken for him, while three of four times that he spoke into Jinn's words were taken for the echo. Now it is one in a hundred, and one in five.
  const THIN = 4000, STEP = THIN / 100; // points of a second that are kept; loudness is told a hundred times a second
  const thin = (sound, step) => { const less = new Float32Array(Math.floor(sound.length / step)); for (let i = 0; i < less.length; i++) { let sum = 0; for (let j = 0; j < step; j++) sum += sound[i * step + j]; less[i] = sum / step; } return less; };
  const rise = (wave) => { const row = new Float32Array(Math.floor(wave.length / STEP)); for (let i = 0; i < row.length; i++) { let sum = 0; for (let j = 0; j < STEP; j++) sum += wave[i * STEP + j] ** 2; row[i] = Math.log(Math.sqrt(sum / STEP) + 3e-3); } return row; };
  const played = []; // { at: when it began on the clock of the sound, wave }
  /** How well what was heard follows what was played in that time and up to `reach` before it. 1: like an echo. */
  function follows(heard, was) {
    const a = rise(heard), b = rise(was), n = a.length, middle = a.reduce((x, y) => x + y, 0) / n;
    let own = 0, best = 0;
    for (let i = 0; i < n; i++) (a[i] -= middle), (own += a[i] * a[i]);
    for (let late = 0; late + n <= b.length; late++) {
      let sum = 0, both = 0, other = 0;
      for (let i = 0; i < n; i++) sum += b[late + i];
      for (let i = 0; i < n; i++) { const v = b[late + i] - sum / n; (both += a[i] * v), (other += v * v); }
      if (other / n > 0.05) best = Math.max(best, both / Math.sqrt(own * other)); // where nothing was played there is no echo
    }
    return best;
  }
  function isOwn(chunks) {
    const now = out.ctx?.currentTime || 0, heard = thin(Float32Array.from(chunks.slice(-frames(1.3)).flatMap((c) => [...c])), RATE / THIN), n = heard.length;
    while (played.length && played[0].at + played[0].wave.length / THIN < now - 4) played.shift();
    if (!played.length || n < THIN * 0.4) return false;
    const reach = THIN * 0.6, from = now - (n + reach) / THIN, was = new Float32Array(n + reach); // what came out in that time, and in the 0.6 seconds before it
    for (const { at, wave } of played) for (let i = Math.max(0, Math.round((from - at) * THIN)), k = Math.round((at - from) * THIN) + i; i < wave.length && k < was.length; i++, k++) if (k >= 0) was[k] = wave[i];
    return follows(heard, was) > 0.88;
  }
  /** Sound, or the word that he begins or ends. */
  function pour(live, part) {
    if (live.ready && live.line.readyState === 1) return live.line.send(typeof part === "string" ? JSON.stringify({ do: part }) : Int16Array.from(part, (v) => Math.max(-1, Math.min(1, v)) * 32767).buffer);
    live.held.push(typeof part === "string" ? part : part.slice()); // the line is being laid: nothing he says is lost
    if (live.held.length > frames(40)) live.held.splice(live.held.findIndex((one) => typeof one !== "string"), 1);
  }
  /** What the ears of this computer had caught, while they waited for a yes or a no, belongs to Live when it was something else. */
  function toLive(mine, sound) {
    const live = mine.live;
    if (!live || !sound?.length) return false;
    pour(live, "start"), sound.forEach((part) => pour(live, part)), pour(live, "end");
    return true;
  }

  function stop() {
    talk?.live?.hush?.();
    if (!run) return;
    const current = run;
    run = null;
    scene.mark("shield", false);
    scene.mark("ask", false);
    dial.asks(false);
    current.speaker?.stop();
    current.abort.abort();
    stage.step.stop();
    goOn();
    setState(talk ? "listen" : "idle", talk ? "Listening" : "Ready");
  }

  let waits = ""; // typed while Jinn was working
  function sendWaiting() {
    if (waits && field.value.trim() === waits) submit();
    waits = "";
  }
  // ── A picture for Jinn: pasted, dropped or chosen. It goes along with the next thing he writes or says ──
  const shown = (() => {
    let picture = "", online = true;
    const box = h("div", { id: "shown", role: "group", "aria-label": "Picture for Jinn", hidden: "" });
    const choose = h("input", { type: "file", accept: "image/*", hidden: "", onchange: () => (take(choose.files[0]), (choose.value = "")) });
    async function take(file) {
      if (!file) return;
      try {
        const image = await createImageBitmap(file), k = Math.min(1, 2600 / Math.max(image.width, image.height)), canvas = h("canvas", { width: String(Math.round(image.width * k)), height: String(Math.round(image.height * k)) });
        canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
        picture = canvas.toDataURL("image/png");
        if (picture.length > 7e6) picture = canvas.toDataURL("image/jpeg", 0.92);
        show();
      } catch { note("That is no picture I can open.", true); }
    }
    function show() {
      box.hidden = !picture;
      if (!picture) return box.replaceChildren(), refresh();
      const where = h("button.where", { "aria-pressed": String(online), "data-tip": "Who looks at it|Online is quick; when a password, code or bank thing is in the picture, Jinn keeps it here by itself. On this PC takes about half a minute", onclick: () => ((online = !online), show()) }, online ? "Online, quick" : "On this PC, private");
      box.replaceChildren(h("img", { src: picture, alt: "The picture for Jinn" }), h("div", null, h("b", null, "Say or write what about it"), h("small", null, "“What is wrong here?”, “click here”")), where, round("close", "Take the picture away", () => ((picture = ""), show())));
      refresh(), talk || field.focus();
    }
    addEventListener("paste", (event) => { const one = [...(event.clipboardData?.items || [])].find((i) => i.type.startsWith("image/")); if (one) event.preventDefault(), take(one.getAsFile()); });
    addEventListener("dragover", (event) => event.dataTransfer?.types.includes("Files") && (event.preventDefault(), page.classList.add("over")));
    addEventListener("dragleave", (event) => event.relatedTarget || page.classList.remove("over"));
    addEventListener("drop", (event) => { page.classList.remove("over"); const one = [...(event.dataTransfer?.files || [])].find((f) => f.type.startsWith("image/")); if (one) event.preventDefault(), take(one); });
    window.jinn.pasteImage = (data) => fetch(data).then((r) => r.blob()).then(take).catch(() => {}); // from the window's own clipboard
    return { box, choose, pick: () => choose.click(), get has() { return Boolean(picture); }, use() { const told = picture ? { picture, picture_online: online } : {}; if (picture) (picture = ""), show(); return told; } };
  })();
  async function submit() {
    if (dictation.on) await dictation.end();
    if (!field.value.trim() && shown.has && !talk && !run) field.value = lastLanguage === "-bn" ? "এটা দেখো, কী আছে এখানে?" : "Look at this. What is it?";
    const text = field.value.trim();
    if (text && openCard?.card.isConnected) {
      const allow = verdict(wordsOf(text)); // he types "yes" instead of pressing the button
      if (allow !== null) return (field.value = ""), fit(), openCard.answer(allow);
    }
    if (!text || talk) return;
    if (run) {
      if (stops(wordsOf(text))) return stop(), (field.value = ""), fit(), caption.write(/[\u0980-\u09ff]/.test(text) ? "থামলাম।" : "Stopped."); // at once, whatever it is doing
      const did = !run.answered && inside.aside(text);
      if (did) return (field.value = ""), fit(), caption.write(did);
      if (!run.answered && waits !== text) {
        waits = text;
        return note("Jinn is still working. This goes out when it is done. Enter again sends it now.");
      }
      stop(); // it was only still speaking, or he does not want to wait
    }
    waits = "";
    field.value = "";
    fit();
    if (voiceOn) unlockSound();
    send(text);
  }

  const micProblem = (error) =>
    ({
      NotAllowedError: "The microphone is blocked. Allow it for this page.",
      NotFoundError: "No microphone was found.",
      NotReadableError: "The microphone could not be opened. Another program may be using it alone.",
      OverconstrainedError: "The chosen microphone is not there any more.",
    })[error.name] || error.message;

  // ── Voice mode: the microphone stays open and nothing has to be pressed ──
  // Speech is found by loudness against the room's own noise. After a short silence the
  // words are recognised at once, while still waiting to see whether more is coming.
  const RATE = 16000;
  const FRAME = 512;
  const TAP = `registerProcessor("jinn-tap", class extends AudioWorkletProcessor {
    constructor() { super(); this.b = new Float32Array(${FRAME}); this.n = 0; }
    process([input]) {
      const x = input[0];
      if (x) for (let i = 0; i < x.length; i++) {
        this.b[this.n++] = x[i];
        if (this.n === ${FRAME}) { this.port.postMessage(this.b); this.b = new Float32Array(${FRAME}); this.n = 0; }
      }
      return true;
    }
  });`;
  const frames = (seconds) => Math.round((seconds * RATE) / FRAME);

  function toWav(chunks) {
    const size = chunks.length * FRAME;
    const view = new DataView(new ArrayBuffer(44 + size * 2));
    [..."RIFF"].forEach((c, i) => view.setUint8(i, c.charCodeAt(0)));
    view.setUint32(4, 36 + size * 2, true);
    [..."WAVEfmt "].forEach((c, i) => view.setUint8(8 + i, c.charCodeAt(0)));
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, RATE, true);
    view.setUint32(28, RATE * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    [..."data"].forEach((c, i) => view.setUint8(36 + i, c.charCodeAt(0)));
    view.setUint32(40, size * 2, true);
    let at = 44;
    for (const chunk of chunks) for (const x of chunk) (view.setInt16(at, Math.max(-1, Math.min(1, x)) * 32767, true), (at += 2));
    return new Blob([view], { type: "audio/wav" });
  }

  const orders = new Set(); // what was heard and is a whole command already: then nobody has to wait for more
  async function recognise(chunks, signal) {
    const response = await fetch(`/api/listen?language=${question ? "both" : `auto${lastLanguage}`}`, {
      method: "POST",
      headers: { "Content-Type": "audio/wav" },
      body: toWav(chunks),
      signal,
    });
    if (!response.ok) throw await failure(response);
    const { text, command } = await response.json();
    if (command) (orders.add(text.normalize("NFC")), orders.size > 30 && orders.delete(orders.values().next().value));
    if (text && !question) lastLanguage = /[\u0980-\u09ff]/.test(text) ? "-bn" : "-en";
    return text;
  }

  // ── Writing with the voice (dictate.js): nothing is sent and nothing is done by it ──
  const askEar = async (chunks, language) => {
    const response = await fetch(`/api/listen?language=${language}`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: toWav(chunks) });
    if (!response.ok) throw await failure(response);
    const found = await response.json();
    return found.text ?? found.heard ?? "";
  };
  /** A microphone, opened as the ears like it. each: called with every piece of sound. */
  async function openEar(each) {
    const plain = { echoCancellation: true, noiseSuppression: false, autoGainControl: false, channelCount: 1 }, chosen = recall("jinn.mic", "");
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { ...plain, ...(chosen ? { deviceId: { ideal: chosen } } : {}) } }).catch((error) => { if (error.name === "NotAllowedError") throw error; return navigator.mediaDevices.getUserMedia({ audio: true }); });
    const audio = new AudioContext({ sampleRate: RATE, latencyHint: "playback" }), shut = () => (stream.getTracks().forEach((track) => track.stop()), audio.close().catch(() => {}));
    try {
      const code = URL.createObjectURL(new Blob([TAP], { type: "text/javascript" }));
      await audio.audioWorklet.addModule(code), URL.revokeObjectURL(code);
      const tap = new AudioWorkletNode(audio, "jinn-tap", { numberOfOutputs: 0 });
      tap.port.onmessage = ({ data }) => each(data);
      audio.createMediaStreamSource(stream).connect(tap);
      if (audio.state === "suspended") await audio.resume();
      stream.getAudioTracks()[0].onended = () => (dictation.end(), note("The microphone was disconnected.", true));
      return { shut, name: stream.getAudioTracks()[0]?.label || "" };
    } catch (error) { shut(); throw error; }
  }
  const dictation = window.jinn.makeDictation({
    field, rate: RATE / FRAME, open: openEar, fit: () => fit(),
    listen: (chunks, tongue) => askEar(chunks, `auto${tongue && `-${tongue}`}`),
    glimpse: (chunks, tongue) => askEar(chunks.slice(-frames(12)), `quick-${tongue || (lastLanguage === "-en" ? "en" : "bn")}`),
    level: (loud) => $("write").style.setProperty("--loud", loud.toFixed(2)),
    changed: () => refresh(), note: (text) => note(text),
    problem: async (error) => { if (!(await explain("microphone"))) note(micProblem(error), true); },
  });
  const dictate = () => (dictation.on ? dictation.end() : talk || run ? note("Jinn is listening or working now. When that is over, press it again.") : dictation.start(lastLanguage.slice(1)));

  async function startTalk() {
    if (dictation.on) await dictation.end();
    if (talk) return stopTalk();
    const mine = { stream: null, audio: null, level: 0, recent: [], echo: 0.01, echoes: Number(recall("jinn.echoes", "0.03")) || 0.03, learned: recall("jinn.echoes", "") ? 130 : 0, before: [], loud: 0, peak: 0.01, bands: null, turn: null };
    talk = mine;
    if (sheetKind && sheetKind !== "ask") closeSheet();
    unlockSound();
    sound("on");
    if (!voiceOn) {
      voiceOn = true; // a conversation needs both sides
      remember("jinn.voice", "on");
    }
    refresh();
    try {
      const wanted = {
        // The ears were trained on real rooms: a cleaned voice loses the soft letters, and "find files" became "fine fries".
        // Automatic gain would turn up a television in the next room whenever Saif is quiet.
        audio: { echoCancellation: true, noiseSuppression: false, autoGainControl: false, channelCount: 1, ...(recall("jinn.mic", "") ? { deviceId: { ideal: recall("jinn.mic", "") } } : {}) },
      };
      mine.stream = await navigator.mediaDevices.getUserMedia(wanted).catch((error) => {
        if (error.name === "NotAllowedError") throw error;
        return navigator.mediaDevices.getUserMedia({ audio: true }); // some drivers refuse the wishes, not the microphone
      });
      mine.audio = new AudioContext({ sampleRate: RATE, latencyHint: "playback" });
      const code = URL.createObjectURL(new Blob([TAP], { type: "text/javascript" }));
      await mine.audio.audioWorklet.addModule(code);
      URL.revokeObjectURL(code);
      if (talk !== mine) return closeTalk(mine); // turned off while starting
      const tap = new AudioWorkletNode(mine.audio, "jinn-tap", { numberOfOutputs: 0 });
      tap.port.onmessage = (event) => talk === mine && hearFrame(mine, event.data);
      mine.audio.createMediaStreamSource(mine.stream).connect(tap);
      mine.ready = true;
      if (settings.live && person.who !== "guest") window.jinn.netUp ? goLive(mine) : (mine.back = true); // without internet the ears of this computer listen, and Live comes when it is back
      mine.stream.getAudioTracks()[0].onended = () => talk === mine && (stopTalk(), note("The microphone was disconnected.", true));
      requestAnimationFrame(drawWave);
      if (!run) rest();
      hearVoice();
      refresh();
      lookWho();
      fetch("/api/senses").then((r) => r.json()).then((now) => talk === mine && !mine.live && now.ears.length && (stopTalk(), explain("microphone"))).catch(() => {});
    } catch (error) {
      if (talk === mine) stopTalk();
      if (!(await explain("microphone"))) note(micProblem(error), true);
    }
  }

  function closeTalk(mine) {
    if (mine.live) mine.live.hush(), mine.live.line.close(), (mine.live = null);
    mine.turn?.guess?.abort.abort();
    mine.stream?.getTracks().forEach((track) => track.stop());
    mine.audio?.close();
    mine.audio = null;
  }

  function stopTalk() {
    const mine = talk;
    if (!mine) return;
    talk = null;
    question = null;
    caption.hide();
    closeTalk(mine);
    sound("off");
    goOn();
    if (!run) setState("idle", "Ready");
    refresh();
  }

  /** How loud Jinn itself was in the last third of a second: an echo comes a little late. */
  function playing() {
    if (!voiceLevels || !out.ctx) return 0;
    const at = Math.floor((out.ctx.currentTime - voiceLevels.start) / (voiceLevels.long / voiceLevels.loud.length || 1));
    return Math.max(0, ...voiceLevels.loud.slice(Math.max(0, at - Math.ceil(0.35 / (voiceLevels.long / voiceLevels.loud.length || 1))), Math.max(0, at + 1)));
  }
  /** One turn of his: everything he says until he has really finished. */
  const newTurn = () => ({
    heard: [], // the part not yet turned into words
    tail: [], // the last eight seconds, to judge by his voice whether he has finished
    parts: [], // earlier parts, already being turned into words
    voiced: 0,
    row: 0,
    count: 0, // moments since it began
    asked: -99, // the moment the small ear was asked last
    clear: 0, // moments louder than any echo of Jinn
    fresh: 0, // loud moments in `heard`
    quiet: 0,
    wait: frames(2),
    guess: null,
    said: null, // the words so far, once known
    melody: null, // 0 to 1: does it sound finished?
    checks: 0,
    listens: 0,
    sure: false, // it is a person, not a knock
    over: false, // he started while Jinn was speaking
  });

  function hearFrame(mine, chunk) {
    let sum = 0;
    for (const x of chunk) sum += x * x;
    const loudness = Math.sqrt(sum / chunk.length);
    // A room is never perfectly silent. Nothing but zeros is a microphone that is muted by a key, a switch or Windows.
    if (sum === 0 && mine.nothing !== true) {
      if ((mine.nothing = (mine.nothing || 0) + 1) > frames(4)) (mine.nothing = true), explain("microphone").then((said) => said || talk !== mine || note(`“${mine.stream?.getAudioTracks()[0]?.label || "The microphone"}” gives pure silence. Is it muted by a key or a switch? Another one can be chosen in Settings, Voice.`, true));
    } else if (sum) mine.nothing = 0;
    mine.level += (Math.min(1, loudness * 7) - mine.level) * 0.5;
    const heardTones = tones(chunk, 0, chunk.length, RATE);
    mine.peak = Math.max(0.004, mine.peak * 0.995, ...heardTones);
    mine.bands = heardTones.map((v) => Math.min(1, Math.sqrt(v / mine.peak)));
    // His answer to a yes/no question only counts after the question was asked.
    if (question && !question.ready && !mine.live?.ready) {
      goOn();
      return dropTurn(mine);
    }

    const speaking = performance.now() - lastSpoke < 350; // also between two sentences
    // The room's own noise is what is left in the quietest moments of the last four seconds. Jinn's own voice out of
    // the loudspeakers is no noise of the room: counted as one it raised the limit so far that "stop" was never heard
    // (28 Dec 2026). It has a measure of its own, and he only has to be louder than that.
    // And it is known what Jinn plays at each moment, so also how loud its echo must be now: "echoes" learns how much of
    // it comes back into this microphone. Before, every louder word of its own seemed to be him, and Jinn faltered.
    const played = speaking ? playing() : 0;
    if (played > 0.12 && !mine.turn) mine.echoes = Math.max(0.002, mine.echoes * (loudness / played > mine.echoes ? (mine.learned < frames(4) ? 1.06 : 1.012) : (mine.learned < frames(4) ? 0.985 : 0.997))), mine.learned++;
    if (speaking) mine.echo += (loudness - mine.echo) * 0.02;
    else mine.recent.push(loudness);
    if (mine.recent.length > frames(4)) mine.recent.shift();
    const floor = [...mine.recent].sort((a, b) => a - b)[mine.recent.length >> 3] ?? 0.003;
    // Three times the noise meant shouting beside a fan. Now a little above it is enough: whether it is a voice at all
    // is heard by the server a moment later (isVoice), so a noise that gets through here says nothing.
    const base = Math.max(mine.recent.length < frames(0.8) ? 0.024 : 0.0045, Math.min(0.045, floor * 1.75 + 0.0015)), over = Math.max(base, mine.learned > frames(1.5) ? Math.min(0.2, mine.echoes * played * 1.2) : Math.min(0.09, mine.echo * 1.7));
    // Until the line to Google stands what he says is kept and sent then, so that one brain and one voice answer.
    if (mine.live && (!question || mine.live.ready)) { // also his yes or no: the large ear of this computer needed ten seconds for it, and what he said during the question was lost
      if (mine.turn) { // begun while a question was open, and that is answered: from here on Live hears him, with the beginning of this sentence
        const { heard, sure, stopped } = mine.turn;
        dropTurn(mine);
        if (sure && !stopped && heard.length) mine.live.turn = { heard, voiced: 1, quiet: 0, checks: 0, sent: false, asks: false, melody: null, wait: frames(1.3), over: false };
      }
      return liveFrame(mine, chunk, loudness, speaking || lips.playing.length ? over : base, base, speaking);
    }
    let turn = mine.turn;
    const limit = turn ? base * 0.7 : speaking ? over : base;
    // One hit on a key can be louder than a vowel. Until speech has begun its peak is cut down.
    let calm = 0;
    if (!turn) for (const x of chunk) calm += Math.min(x * x, limit * limit * 16);
    const loud = (turn ? loudness : Math.sqrt(calm / chunk.length)) > limit;
    if (!turn) {
      mine.before.push(chunk);
      if (mine.before.length > frames(0.7)) mine.before.shift();
      mine.loud = loud ? mine.loud + 1 : Math.max(0, mine.loud - 1);
      if (mine.loud < (speaking ? 5 : 4)) return;
      turn = mine.turn = newTurn();
      turn.over = speaking;
      turn.began = performance.now() - mine.before.length * (FRAME / RATE) * 1000;
      if (speaking) {
        hold(); // Jinn gives way at the first sound of him, and goes on when it was nothing
        setTimeout(() => held && !turn.sure && goOn(), 1400);
      }
      turn.heard = mine.before.splice(0);
      turn.tail = turn.heard.slice();
      turn.voiced = turn.fresh = mine.loud;
      mine.loud = 0;
      return;
    }
    turn.heard.push(chunk);
    turn.tail.push(chunk);
    turn.count++;
    // Louder than Jinn's own voice can come back just now? Then it is his. An echo is heard so badly that its words do not always tell.
    const softer = held?.silent && performance.now() - held.silent > 350 ? 0 : held && performance.now() - held.at > 350 ? 0.35 : 1;
    if (loudness > Math.max(base, played * softer * mine.echoes * 1.35)) turn.clear++, turn.row++;
    else turn.row = 0;
    // From here on it is him. What was caught before was Jinn's own sentence, and the ears would write it in front of his words.
    if (turn.over && !turn.cut && turn.row === 3) (turn.cut = true), (turn.heard = turn.heard.slice(-frames(0.4))), (turn.tail = turn.tail.slice(-frames(0.4))), (turn.asked = -99);
    if (turn.tail.length > frames(8)) turn.tail.shift();
    if (!turn.sure && turn.heard.length > frames(2)) turn.heard.shift(); // only noise so far
    if (!turn.sure && ++turn.checks % 4 === 0 && !turn.asking) isVoice(mine, turn);
    if (loud) {
      turn.voiced++;
      turn.fresh++;
      turn.quiet = 0;
      turn.wait = frames(2);
      turn.guess?.abort.abort();
      turn.guess = turn.last = null;
      // While he goes on talking his words appear too. Only the small ears are asked: until 29 Dec 2026 it was the large one,
      // and then the finished sentence had to wait up to four seconds behind these glimpses of it.
      if (turn.sure && !turn.over && !question && turn.fresh > (turn.peeked || 0) + frames(1.2)) {
        turn.peeked = turn.fresh;
        const so = turn.parts.length;
        quickly(mine, turn.heard.slice(), lastLanguage === "-bn" ? "bn" : "en").then(async (found) => {
          if (!found?.heard || talk !== mine || mine.turn !== turn || run || turn.parts.length !== so || question || turn.said) return;
          caption.hear(`${(await Promise.all(turn.parts)).join(" ")} ${found.heard}`.trim());
        }, () => {});
      }
    } else turn.quiet++;

    if (run && !question && turn.fresh >= frames(0.26) && !turn.asking && turn.count > turn.asked + frames(held?.silent ? 0.9 : 0.16) && turn.quiet < frames(0.5)) overhear(mine, turn);
    if (turn.quiet === frames(0.3) && turn.fresh >= frames(0.2)) {
      guessWords(mine, turn);
      judgeTurn(mine, turn);
    }
    // Long talk is turned into words in parts, at a breath, while he goes on.
    if (turn.heard.length > frames(27) || (turn.quiet === frames(0.45) && turn.heard.length > frames(3.2))) nextPart(turn);
    if (turn.quiet >= (turn.sure ? turn.wait : frames(0.8))) finishTurn(mine, turn);
  }

  /** One small ear, one question at a time: many at once made each of them five times slower, and "stop" came last. */
  let waiting_ = 0;
  function quickly(mine, chunks, which) {
    if (waiting_) return Promise.resolve(null); // the next moment asks again, with newer sound
    waiting_++;
    const asked = fetch(`/api/listen?language=quick-${which}`, { method: "POST", headers: { "Content-Type": "audio/wav" }, body: toWav(chunks) });
    return asked.then((response) => response.ok && talk === mine ? response.json() : null, () => null).finally(() => waiting_--);
  }
  /** His own words silence Jinn at once; it listens then. "Stop" ends everything. Gives whether it is over. */
  function firm(text, turn) {
    const all = wordsOf(text);
    if (stops(all)) { // no waiting for the end of his sentence
      halt(turn);
      return true;
    }
    if (his(all, turn).filter((word) => !FILLER.has(word)).length < 2) return false;
    give();
    return false;
  }
  /** He said stop. What he says after it in the same breath still counts: "no wait, tell me about cats instead". */
  function halt(turn) {
    if (turn) turn.stopped = true;
    if (talk) talk.stopped = performance.now();
    stop();
  }
  function give() {
    if (!run) return;
    hold();
    clearTimeout(held.back); // it stays quiet until he has finished
    if (held.silent) return;
    held.silent = performance.now();
    volume(0, 0.08);
    setState("listen", "Listening");
  }
  /** Does he talk while Jinn talks or works, and does he say "stop"? Asked again and again while the words are being said. */
  const NEARLY = wordSet("স্টাফ স্টপস স্টপ থামু থামোন ইথামোন থামব থামতো থামত থামাতো থামোতো থামাত স্ট্যাম্প স্টপো স্তব্ধ tambo tamov thamo tamo thamu tamoto stopped stops stopping chup chupa"); // what these ears wrote for "stop", "থামো" and "চুপ" on 28 Dec 2026
  const nearlyStop = (words) => words.length < 4 && words.some((word) => NEARLY.has(word));
  /** "… এক ছেলে থাকতো জিন থামো": Jinn's own sentence, badly heard, and then his word at the end of it. */
  function endsInStop(words, own) {
    const line = [...words];
    while (line.length > 1 && BESIDE.has(line.at(-1))) line.pop();
    const last = line.pop() || "", before = line.at(-1);
    if (own.includes(last) || !/^(?:stop|stopp|থাম|থামো|থামুন|চুপ|স্টপ)$/.test(last) && !NEARLY.has(last)) return false;
    return !before || BESIDE.has(before) || own.some((word) => like(before, word));
  }
  async function overhear(mine, turn) {
    turn.asking = true, turn.asked = turn.count;
    const jinns = /[\u0980-\u09ff]/.test(mouth.at(-1)?.text || "") ? "bn" : "en";
    // The Bengali ear is the quickest and knows both words for stop. While Jinn speaks English the other one tells what else he says.
    const which = jinns === "bn" || (turn.listens = (turn.listens || 0) + 1) % 2 ? "bn" : "en";
    const found = await quickly(mine, turn.tail.slice(-frames(which === "bn" ? 1.6 : 2.4)), which);
    turn.asking = false;
    if (!found?.voice || !run || question || talk !== mine || mine.turn !== turn) return;
    const words = wordsOf(found.heard);
    if (words.length < 6 && stops(words) || nearlyStop(words) || endsInStop(words, spoken(4000))) return void halt(turn);
    if (music.loud) return; // the singer is not Saif
    // An ear of the other language writes nonsense for Jinn's own echo, so only the ear of Jinn's language may say "that is somebody else".
    if (which === jinns && turn.clear > frames(0.12) && his(words, turn).length > 1) turn.sure = true, give();
  }
  function guessWords(mine, turn) {
    const abort = new AbortController();
    const guess = (turn.guess = turn.last = { abort, text: recognise(turn.heard.slice(), abort.signal) });
    guess.text.then(
      async (text) => {
        if (turn.last === guess && turn.quiet) {
          turn.said = text.normalize("NFC");
          setWait(turn);
        }
        if (run && !question && talk === mine && text && firm(text, turn)) return;
        if (!turn.sure || question || talk !== mine || !text) return;
        const before = (await Promise.all(turn.parts.filter((part) => part !== guess.text))).join(" ");
        if (!run || held) caption.hear(`${before} ${text}`.trim());
      },
      () => {}, // reported when it is used
    );
  }

  function nextPart(turn) {
    if (turn.fresh >= frames(0.2)) turn.parts.push(turn.guess?.text || recognise(turn.heard));
    Object.assign(turn, { heard: [], guess: null, fresh: 0, peeked: 0 });
  }

  // A pause is not the end. Three things tell whether he has finished: his last word, the
  // melody of his voice, and how long he himself tends to think in the middle of a sentence.
  const word = (list) => new RegExp(`(?:^|[\\s,-])(?:${list})[\\s.!,…]*$`.normalize("NFC"), "i");
  const DANGLING = word(
    "একটু|একবার|গিয়ে|অথবা|কারণ|আর|এবং|কিন্তু|তারপর|তারপরে|এরপর|যে|যেন|যদি|মানে|তো|ধরো|যেমন|একটা|একটি|নামে|মধ্যে|ভিতরে|থেকে|জন্য|সাথে|দিয়ে|করে|হলে|আমার|তোমার|সেই|এই|ওই|আমি|তুমি|and|but|or|then|so|because|if|that|the|a|an|to|of|in|on|with|for|from|my|your|is|are|i|like|um|uh|called|named",
  );
  const COMPLETE = word(
    "করো|করবা|করবে|করেন|করুন|করি|বলো|বলেন|বলুন|বলবা|দাও|দেন|দিও|দেখাও|খোলো|খুলো|বানাও|বানাবা|লেখো|লিখো|লিখবা|রাখো|রাখবা|চালাও|যাও|আছে|আছো|আছেন|নেই|নাই|নাও|চাই|হবে|হয়েছে|কী|কি|কেন|কত|কোথায়|কবে|কয়টা বাজে|পারো|পারবা|পারবে|দিবা|দিবে|দিবেন|দেবে|দেবেন|দিয়ো|দিয়েন|নিবা|নিও|নিয়ো|আনো|আনবা|যাবা|আসো|আসবা|শোনো|শোনাও|দেখো|দেখবা|পড়ো|পড়বা|খুলবা|পাঠাও|পাঠাবা|সাজাও|সরাও|কমাও|বাড়াও|থামো|জানাও|বুঝাও|খুঁজো|ঠিক আছে|ধন্যবাদ|হয়|যায়|খায়|দেয়|নেয়|চায়|পায়|লাগে|লাগবে|ছিল|ছিলো|ছিলাম|গেছে|গেছি|হলো|পারি|জানি|জানো|জানেন|কেমন|কোনটা|কোনটি|কার|কাকে|কীভাবে|কিভাবে|কয়টা|কতটা|কতক্ষণ|কেন না|না|নয়|দরকার|কত তারিখ|নাকি|please|thanks|thank you|now|okay|me",
  );
  const HANGS = new RegExp("\\s\\S*(?:ের|ার|টার|টা|টি|গুলো|গুলা|কে|তে|য়|(?<![বছ])ে)$".normalize("NFC"), "u");
  let patience = Math.min(2, Math.max(1, Number(recall("jinn.patience2", "1")) || 1));
  function learnPatience(cutOff) {
    patience = cutOff ? Math.min(2, patience * 1.25) : Math.max(1, patience * 0.985);
    remember("jinn.patience2", patience.toFixed(3));
  }
  function setWait(turn) {
    if (question) return (turn.wait = frames(0.6));
    const { said, melody } = turn;
    if (said && !turn.parts.length && orders.has(said)) return (turn.wait = frames(0.6));
    let seconds = melody === null ? 1.5 : melody > 0.8 ? 0.9 : melody > 0.45 ? 1.35 : 2.1; // shorter since 28 Dec 2026: "our conversation is slow"
    if (said && (DANGLING.test(said) || window.jinn.unfinished(said, awaiting))) seconds = 3;
    else if (said && (COMPLETE.test(said) || /[?？]$/.test(said))) {
      // In a long request a finished clause is often followed by another one.
      seconds = turn.parts.length ? 1.2 : (melody ?? 0) > 0.4 ? 0.65 : 1.1;
    }
    turn.wait = frames(seconds * (seconds < 1 ? 1 : patience));
  }
  async function judgeTurn(mine, turn) {
    turn.melody = turn.said = null;
    setWait(turn);
    if (question) return;
    try {
      const response = await fetch("/api/turn", { method: "POST", headers: { "Content-Type": "audio/wav" }, body: toWav(turn.tail) });
      if (!response.ok || mine.turn !== turn || turn.quiet === 0) return;
      turn.melody = (await response.json()).finished;
      setWait(turn);
    } catch {
      /* the longer standard pause is used */
    }
  }

  // A knock or the laptop being moved is loud too, so the server checks that it is a person.
  async function isVoice(mine, turn) {
    if (turn.asks) return;
    turn.asks = true;
    try {
      const response = await fetch("/api/voice", { method: "POST", headers: { "Content-Type": "audio/wav" }, body: toWav(turn.heard.slice(-frames(3))) });
      if (!response.ok || (await response.json()).voice < 0.15) return;
    } catch {
      return; // the words themselves are still checked when he stops
    } finally {
      turn.asks = false;
    }
    if (talk !== mine || mine.turn !== turn || turn.sure) return;
    if (music.loud && run && !question) return; // the singer is not Saif; only his "Jinn" counts, see finishTurn
    turn.sure = true;
    if (run && !question) hold();
    else if (!run) setState("listen", "Listening");
  }

  function dropTurn(mine) {
    mine.turn?.guess?.abort.abort();
    Object.assign(mine, { turn: null, before: [], loud: 0 });
  }

  const FILLER = wordSet("হ্যাঁ হ্যা হুম হু আমি আহ ya yeah yep okay ok ওকে আচ্ছা uh um hmm mm mhm oh ah");
  // "Stop" also comes as "okay, stop", "stop it", "stop talking", "জিন থামো তো", and between words of Jinn's own
  // that the microphone caught as well. "Stop the music" is a wish and goes on to the brain.
  const STOPS = wordSet("stop stopp stoop stopped wait enough quiet silence shush থামো থামুন থাম থামেন থামাও চুপ স্টপ দাঁড়াও দাঁড়ান বন্ধ"), BESIDE = wordSet("jinn jin gene jean gin জিন ok okay ওকে please now it that talking speaking just oh hey no no, be that's thats right করো কর করেন করুন হও তো একটু এখন এবার আচ্ছা না");
  function stops(words) {
    if (!words.length || words.length > 14) return false;
    // "Stop", and then something the ears made of a noise ("Stop ব্যস্ত ছিলাম", 28 Dec 2026): still only stop. "Stop the music" is a wish.
    if (/^(?:stop|থামো|থামুন|চুপ)$/.test(words[0]) && words.length < 9 && (/[a-z]/.test(words[0]) ? words.slice(1).some((w) => /[\u0980-\u09ff]/.test(w)) && !words.slice(1).some((w) => /[a-z]/.test(w)) : false) && !words.some((w) => /^(?:গান|মিউজিক|টাইমার|অ্যালার্ম|ট্রেনিং|হাত|ক্যামেরা|ভিডিও)/.test(w))) return true;
    const own = new Set(spoken(2500)), rest = words.filter((word) => STOPS.has(word) || !own.has(word)); // without Jinn's own words
    return rest.length < 7 && rest.some((word) => STOPS.has(word)) && rest.every((word) => STOPS.has(word) || BESIDE.has(word)) && (rest.length === words.length || !own.has(rest.find((word) => STOPS.has(word))));
  }
  const wordsOf = (text) => text.normalize("NFC").toLowerCase().match(/[\p{L}\p{M}\p{N}]+/gu) || [];
  /** The words Jinn said aloud since that moment. An echo cannot hold any others. */
  const spoken = (ago) => mouth.filter((one) => one.to > performance.now() - ago && one.from < performance.now()).flatMap((one) => wordsOf(one.text));
  const heardFrom = (turn) => performance.now() - (turn?.began || performance.now() - 2000) + 700;
  /** Nearly the same word: one letter in three may be wrong. */
  function like(x, y) {
      if (Math.min(x.length, y.length) < 3 || Math.abs(x.length - y.length) > 2) return false;
      let row = [...Array(y.length + 1).keys()];
      for (let i = 1; i <= x.length; i++) row = row.reduce((next, up, j) => (next.push(j ? Math.min(up + 1, next[j - 1] + 1, row[j - 1] + (x[i - 1] !== y[j - 1])) : i), next), []);
      return row[y.length] <= Math.max(1, Math.floor(Math.max(x.length, y.length) / 3));
  }
  /** What is left of these words without a piece of Jinn's own voice at the beginning and at the end. [from, to] */
  function notOwn(words, own, loud = false) {
    const line = ` ${own.join(" ")} `, known = new Set(own), said = (from, to) => line.includes(` ${words.slice(from, to).join(" ")} `);
    let a = 0, b = words.length;
    for (let n = words.length; n > 1; n--) if (said(0, n)) { a = n; break; }
    for (let n = words.length - a; n > 1; n--) if (said(b - n, b)) { b -= n; break; }
    // An echo is heard badly, so its words need not be in the same order: most of them being Jinn's is enough.
    const left = words.slice(a, b);
    if (loud) return left.length && !(b - a < words.length && left.length < 2) ? [a, b] : [0, 0]; // louder than an echo can be: he may use Jinn's words
    if (left.length && left.filter((word) => known.has(word) || own.some((one) => like(word, one))).length / left.length >= 0.7 && left.length > 1) return [0, 0, true];
    return left.length ? [a, b] : [0, 0];
  }
  /** His words among those heard while Jinn talked. */
  function his(words, turn) {
    const own = spoken(heardFrom(turn));
    return own.length ? words.slice(...notOwn(words, own, turn?.clear > frames(0.4)).slice(0, 2)) : words;
  }

  let lastEnd = -1e9; // when his last question was over
  async function finishTurn(mine, turn) {
    const { sure, parts } = turn, ended = performance.now() - turn.quiet * (FRAME / RATE) * 1000; // when his last word was over
    if (turn.fresh >= frames(0.2) || (sure && !parts.length)) parts.push(turn.guess?.text || recognise(turn.heard));
    turn.guess = null;
    dropTurn(mine);
    if (sure && !music.loud && !turn.stopped) sound("heard");
    if (sure && !run) setState("easy", "Understanding");
    let text = "";
    try {
      text = (await Promise.all(parts)).filter(Boolean).join(" ").trim();
    } catch (error) {
      note(error.message, true);
    }
    if (talk !== mine) return; // turned off meanwhile
    if (!turn.stopped && turn.began < mine.stopped) return; // he has said "stop" since
    let heard = wordsOf(text);
    if (turn.stopped) { // Jinn is quiet already. Is there a wish behind the "stop"?
      const places = [...text.normalize("NFC").matchAll(/[\p{L}\p{M}\p{N}]+/gu)], first = heard.findIndex((word) => !STOPS.has(word) && !BESIDE.has(word) && !NEARLY.has(word));
      if (first < 0 || heard.length - first < 2) return run ? undefined : rest();
      text = text.normalize("NFC").slice(places[first].index), (heard = wordsOf(text));
    }
    const own = spoken(heardFrom(turn));
    // Too soft for him, or one lone word: that was Jinn's own voice, misheard.
    let echo = turn.over && own.length > 0 && !stops(heard) && !nearlyStop(heard) && (turn.clear < frames(0.2) || heard.length === 1 && turn.clear < frames(0.4) && !orders.has(text.normalize("NFC")));
    if (!echo && own.length && heard.length > 1 && !question) { // a piece of Jinn's own sentence got into his: "It is 11.55 p.m. Tell me a story Let me see"
      const [from, to, loose] = notOwn(heard, own, turn.clear > frames(0.4));
      echo = to === 0 && !(loose && orders.has(text.normalize("NFC"))); // "open downloads" is a wish also while Jinn talks about them
      // Cut in the text itself, so that its commas and capitals stay.
      if (!echo && to && (from || to < heard.length)) {
        const places = [...text.normalize("NFC").matchAll(/[\p{L}\p{M}\p{N}]+/gu)];
        text = text.normalize("NFC").slice(places[from].index, to < places.length ? places[to].index : undefined).trim(), (heard = wordsOf(text));
      }
    }
    if (question) return heard.length && question.ready ? decide(heard, turn.tail) : undefined;
    if (mine.live) return void (sure && !echo && toLive(mine, turn.tail)); // the question was answered meanwhile. These ears wrote nonsense, and it became a wish of his (31 Dec 2026)
    // Music from the loudspeakers is in the microphone too, so then he starts with "Jinn".
    if (music.loud && !/^(?:(?:hey|hi|ok|okay|হেই|ওকে|এই|শোনো|আচ্ছা) )?(?:jinn|jin|gene|jean|gin|জিন|জ্বিন|জীন)(?: |$)/u.test(heard.join(" ")) && !stops(heard)) {
      return run ? undefined : rest();
    }
    // One or two letters are the rest of a breath, not a request.
    const filler = heard.every((word) => FILLER.has(word)) && !awaiting; // breath and hum become "হ্যাঁ" and "yeah"
    const nothing = filler || !heard.length || (heard.length === 1 && heard[0].length < 3 && !YES.has(heard[0]) && !NO.has(heard[0]));
    if (nothing || echo) {
      if (mine.turn?.sure) return; // he is already saying something else
      return run ? goOn() : rest();
    }
    const did = run && !run.answered && !turn.over && inside.aside(text);
    if (did) return caption.write(did), goOn(); // only the window was meant: what he waits for is not broken off
    if (run) {
      const { text: before, answered, rows } = run, enough = stops(heard) || nearlyStop(heard) || turn.over && endsInStop(heard, own);
      stop();
      if (enough) return;
      if (music.loud) learnPatience(false);
      // Only a pause in the middle of his question? Then it goes on soon. A command of its own, or something said much later, is new.
      const AND = /^(?:and|or|but|because|which|that|with|also|then|আর|এবং|কিন্তু|কারণ|তারপর|মানে|যে|সাথে)$/;
      if (!answered && !orders.has(text.normalize("NFC")) && (AND.test(heard[0]) || turn.began - lastEnd < 2600)) {
        text = `${before} ${text}`;
        rows.forEach((row) => row.remove());
        learnPatience(true);
      }
    } else if (mine.turn?.sure) {
      mine.turn.parts.unshift(text); // he went on while this was being written down, and saw nothing of it
      return;
    } else learnPatience(false);
    if (!run && stops(heard) && (heard.length < 4 || heard[0] === "stop")) return rest(); // he only made sure that it is quiet
    // Half a sentence is no order. It is kept, and what he says next is put behind it; only when nothing more comes does
    // Jinn hear it as it is, and is told that it may be only half.
    if (rest_ && performance.now() - rest_.at < 15000) text = `${rest_.text} ${text}`.trim();
    clearTimeout(rest_?.timer), (rest_ = null);
    caption.hear(text);
    lastEnd = ended;
    if (window.jinn.unfinished(text, awaiting)) {
      const half = (rest_ = { text, at: performance.now() });
      setState("listen", "Go on, I am listening");
      half.timer = setTimeout(() => {
        if (rest_ !== half || talk !== mine || run) return;
        if (mine.turn) return void (half.timer = setTimeout(() => rest_ === half && !run && !mine.turn && talk === mine && ((rest_ = null), send(text, true, false, true)), 4000)); // he speaks again already
        (rest_ = null), send(text, true, false, true);
      }, 2200);
      return;
    }
    pace = { ended, heard: performance.now() };
    send(text, true);
  }
  let rest_ = null; // what he has begun to say

  // ── Settings, one page at a time. Changes count at once. ──────────────
  const setting = async (name, value) => {
    const response = await post("/api/settings", { name, value }).catch(() => null);
    if (response?.ok) settings = await response.json();
    else note("That could not be saved.", true);
    return Boolean(response?.ok);
  };
  async function tryVoice(id, text) {
    useVoice(id);
    if (run || talk) return; // never into an answer; the next sentence already has the new voice
    unlockSound();
    const response = await post("/api/speak", { text, voice: voiceBn, english: voiceEn, here: true }).catch(() => null);
    if (!response?.ok) return note("That voice is not installed.", true);
    if ((voiceBn !== id && voiceEn !== id) || run || talk) return; // he has already picked another one
    const { signal } = new AbortController();
    play(loudness(await response.blob()), { signal, onStart() {} }, text).catch(() => note("The voice could not be played.", true));
  }
  const ASK = { matters: "Only when it matters", all: "Every step" };
  /** Which microphone. A computer often has several, and the first one is not always the one he talks into. */
  function microphones() {
    const box = h(".", null, tip("Looking for microphones…"));
    navigator.mediaDevices?.enumerateDevices().then((all) => {
      const found = all.filter((one) => one.kind === "audioinput" && one.deviceId && !["default", "communications"].includes(one.deviceId));
      if (!found.length) return box.replaceChildren(tip("Start a talk once, then every microphone stands here by its name."));
      box.replaceChildren(choices("Microphone", [["", "The one the system uses", talk?.stream?.getAudioTracks()[0]?.label || ""], ...found.map((one, i) => [one.deviceId, one.label || `Microphone ${i + 1}`, ""])], recall("jinn.mic", ""), (id) => {
        remember("jinn.mic", id);
        if (talk) stopTalk(), setTimeout(startTalk, 500);
      }));
    }, () => box.replaceChildren(tip("The microphones could not be listed.")));
    return box;
  }
  const pages = {
    ready: readyPage,
    async main() {
      const [memory, learned] = await Promise.all([fetch("/api/memory").then((r) => r.json()), fetch("/api/learned").then((r) => r.json())]).catch(() => [{ facts: [] }, { lessons: [] }]);
      return [
        opens("Your AI", `${chosen().name}. ${chosen().online ? "Private things stay on this laptop" : "Everything stays on this laptop"}`, () => go("ai")),
        opens("Voice", `${ENGLISH.find((one) => one[0] === voiceEn)?.[1] || ""} and ${VOICES.find((one) => one[0] === voiceBn)?.[1] || ""}, ${voiceOn ? "speaks its answers" : "answers are only written"}`, () => go("voice")),
        opens("Ask before", ASK[settings.ask], () => go("ask")),
        opens("What Jinn learned", `${learned.lessons.length} ${learned.lessons.length === 1 ? "lesson" : "lessons"} from you, ${grown?.notes ?? 0} notes from its own study`, () => go("learned")),
        opens("Memory", `${memory.facts.length} things about you`, () => go("memory")),
        opens("Your words", "When you say this, you mean that", () => go("words")),
        opens("Models and set-up", "Brains, ears, voices, hands: what is here, and what can be added", () => go("models")),
        opens("Screen and hands", `${settings.eyes ? "Sees your screen" : "Does not look at your screen"}, hand control ${following ? "on" : "off"}`, () => go("body")),
        opens("This laptop", "Battery, memory, videos", () => go("laptop")),
        opens("What you can say", "Commands that run at once", () => go("say")),
        opens("About", "", () => go("about"), VERSION),
      ];
    },
    ai: () => [
      choices("Your AI", models.map((model, i) => [model.id, model.name, model.about, i ? "" : "Suggested"]), chosen().id, (id) => {
        choice = id;
        remember("jinn.model", id);
        refresh();
        if (!chosen().online) post("/api/wake", { model: id }).catch(() => {});
      }),
      tip(settings.share ? "Files and the screen may be read online when you ask about them. Banks, passwords, codes, identity papers, chats and mail never. Change it under Screen and hands." : "Names and contents of files, the screen and your messages never go online, whatever you choose here."),
      lab("The online brain"),
      later("NVIDIA", (async () => {
        const now = await fetch("/api/online").then((r) => r.json()).catch(() => ({ state: "offline" })), state = h("small", null, KEY_SAYS[now.state] || "");
        return h(".ln", null, h(".", null, "NVIDIA", state), h("span.r", null, h("button.btn.sec.sm", { onclick: async () => { state.textContent = "Asking…"; const then = await post("/api/online", {}).then((r) => r.json()).catch(() => ({ state: "offline" })); state.textContent = KEY_SAYS[then.state] || ""; } }, "Check now"), h("button.btn.sec.sm", { onclick: () => showKey(now.state) }, "New key")));
      })()),
      later("Google Gemini", geminiRow()),
      later("Claude as a friend", claudeRow()),
      tip("When Jinn cannot do something with all it knows, it says so and asks whether it may ask its master, Claude. Your yes is one question of your Claude plan, at most 20 a day. What comes right is learned, so the next time it needs nobody. Or say “show the master your mistakes”."),
      lab("Helpers on this computer"),
      later("n8n and OmniRoute", helperRows()),
    ],
    voice: () => [
      toggle("Live: talk without waiting", "Through Google’s Gemini Live. Quick and natural, but your voice goes to Google while this is on, and with a free key Google may use it to improve its products. Files, the screen and messages still stay here", settings.live, async (on) => {
        if (on && !(await fetch("/api/health").then((r) => r.json()).catch(() => ({}))).gemini) return note("Live needs a free Gemini key first. The steps are here.", false), showGemini();
        await setting("live", on);
        if (talk) stopTalk(), setTimeout(startTalk, 500);
        go("voice");
      }),
      toggle("One voice for everything", "While the internet is there, every answer is read by the voice below, also what you typed. Only the words go to Google. Without internet the voices of this computer speak", settings.voice_online, async (on) => (await setting("voice_online", on), go("voice"))),
      (settings.live || settings.voice_online) && lab("Voice while online"),
      (settings.live || settings.voice_online) && choices("Voice while online", [["Charon", "Charon", "Deep, calm", ""], ["Orus", "Orus", "Firm", ""], ["Puck", "Puck", "Lively", ""], ["Fenrir", "Fenrir", "Excited", ""], ["Kore", "Kore", "Clear, a woman", ""], ["Aoede", "Aoede", "Light, a woman", ""], ["Leda", "Leda", "Young, a woman", ""], ["Zephyr", "Zephyr", "Bright, a woman", ""]], settings.live_voice, (value) => setting("live_voice", value)),
      toggle("Speak answers", "", voiceOn, (on) => {
        voiceOn = on;
        remember("jinn.voice", on ? "on" : "off");
        if (!on) run?.speaker?.stop();
      }),
      lab("English voice without internet"),
      choices("English voice", ENGLISH.map(([id, name, about]) => [id, name, about]), voiceEn, (id) => tryVoice(id, "I am Jinn. It is 4:18 PM, and your battery is at 82 percent.")),
      lab("Bangla voice without internet"),
      choices("Bangla voice", VOICES.map(([id, name, about, bangla]) => [id, `${name} · ${bangla}`, about]), voiceBn, (id) => tryVoice(id, "আমি জিন। এখন থেকে এই গলায় কথা বলব।")),
      lab("Microphone"),
      microphones(),
      lab("When you pause"),
      h(".ln", null, words("Jinn waits", "Before it takes your sentence as finished"), h("span.r", null, segments("Jinn waits", [["1", "Short"], ["1.3", "Normal"], ["1.8", "Long"]], patience < 1.15 ? "1" : patience < 1.55 ? "1.3" : "1.8", (value) => {
        patience = Number(value);
        remember("jinn.patience2", value);
      }))),
      tip("Your voice becomes text on this laptop. The recording is never sent anywhere."),
    ],
    look: () => {
      const { tongue, city, glass } = window.jinn, back = remembered("jinn.back") === "still" ? "" : remembered("jinn.back") || "";
      return [
        lab("Language of the display"),
        choices("Language of the display", [["en", "English", "Everything on the screen in English", ""], ["bn", "বাংলা", "Bangla, with the English words that everybody uses", ""]], tongue.now, (value) => tongue.set(value)),
        tip("Jinn always answers in the language you speak to it."),
        lab("Behind everything"),
        choices("Behind everything", [["", "Still water", "Only the night over the water", ""], ["silk", "Silk of light", "Soft bands of light over the water", ""], ["north", "Northern lights", "Light that stands in the sky", ""]], back, (value) => (remember("jinn.back", value), city?.back(value))),
        lab("Glass"),
        h(".ln", null, words("Glass", "How much is seen through it"), h("span.r", null, segments("Glass", [["0.55", "Clear"], ["1", "Normal"], ["1.6", "Frosted"]], remembered("jinn.glass") || "1", (value) => (remember("jinn.glass", value), glass?.set({ clear: Number(value) }))))),
      ];
    },
    ask: () => [
      choices("Ask before", [["matters", ASK.matters, "Sending, deleting, moving, commands, downloads, restarting.", "Suggested"], ["all", ASK.all, "Slower. Also before every click, every program and every page."]], settings.ask, (value) => setting("ask", value)),
      lab("Commands in the terminal"),
      choices("Commands in the terminal", [["ask", "Ask before each one", "The question shows the exact command.", ""], ["free", "Run them at once", "Still asks before deleting, administrator rights, sending code away and running something from the internet.", ""]], settings.shell || "ask", (value) => setting("shell", value)),
      lab("Beside that"),
      toggle("New files in Documents/Jinn", "Pages and programs are made there without asking", settings.own_folder, (on) => setting("own_folder", on)),
      h(".ln", null, words("“Always” that you gave", "Jinn asks again for all of it"), h("span.r", null, h("button.btn.sec.sm", { onclick: () => post("/api/confirm", { forget: true }).then(() => note("Jinn asks again for everything that matters.", true)) }, "Ask again"))),
      tip("You can always say or press Stop."),
    ],
    async learned() {
      const { lessons, waiting, today } = await (await fetch("/api/learned")).json();
      const last = grown?.exams.at(-1);
      return [
        tip(today),
        lab("From you"),
        ...(lessons.length ? lessons.map((lesson) => {
          const line = h(".ln", null, words(lesson.answer, `When you say “${lesson.question.slice(0, 90)}”`), h("span.r", null, h("button.btn.sec.sm", { onclick: () => post("/api/learned", { drop: lesson.id }).then(() => line.remove()) }, "Forget")));
          return line;
        }) : [tip("Nothing yet. Press the thumb down under an answer and say what would have been right, or just tell Jinn that something was wrong.")]),
        waiting > 0 && tip(`${waiting} ${waiting === 1 ? "mistake waits" : "mistakes wait"} for a quiet hour, when Jinn works out what you wanted.`),
        lab("From its own study"),
        grown && h(".level", { style: `--level: ${grown.level}` }),
        grown && tip(`${grown.notes} of ${grown.goal} checked notes. ${last ? `Last test: Python ${last.python} of ${last.of}, maths ${last.math} of ${last.of}.` : ""} ${grown.studying ? `Studying now: ${grown.studying}` : "It studies when the laptop is plugged in and you have not used Jinn for four minutes."}`),
      ];
    },
    async memory() {
      const { facts, about = {}, found, days } = await (await fetch("/api/memory")).json();
      if (!facts.length) return [tip("Nothing yet. Say “remember that…” or “মনে রাখো…”. It stays on this laptop.")];
      const groups = new Map();
      for (const fact of facts) { const b = about[fact]?.branch || "Not sorted yet"; groups.has(b) || groups.set(b, []); groups.get(b).push(fact); }
      const row = (fact) => {
        const line = h(".ln", null, words(fact, about[fact]?.from || ""), h("span.r", null, h("button.btn.sec.sm", { onclick: () => post("/api/memory", { forget: fact }).then(() => line.remove()) }, "Forget")));
        return line;
      };
      return [
        ...[...groups].sort((a, b) => (a[0] === "Not sorted yet") - (b[0] === "Not sorted yet")).flatMap(([name, list]) => [lab(name), ...list.map(row)]),
        tip(`Jinn sorts this by itself while you are away, and lifts out what you tell about yourself. ${found ? `In its own test it finds ${Math.round(found * 100)} of 100 facts by other words. ` : ""}${days ? `${days} days have a line in its diary.` : ""}`),
      ];
    },
    body: async () => (person = await fetch("/api/face").then((r) => r.json()).catch(() => person)) && [
      lab("Your screen"),
      toggle("See my screen", "So you can ask “what is this?” and say “click Save”. Never kept", settings.eyes, async (on) => (await setting("eyes", on)) && showEyes(on)),
      toggle("Good eyes and quick brains online", "Your screen, files and pictures may be seen by Google Gemini or NVIDIA when you ask about them. Banks, passwords, codes, cards, identity papers, chats and mail always stay on this computer", settings.share, async (on) => (settings.share = (await setting("share", on)) ? on : !on)),
      toggle("Learn from what I do", "Follows which program, page and button you use, to know what you are trying to do and to help when you are stuck. Never what you type, never passwords or banks. Only on this computer, for 30 days", settings.follow, async (on) => (settings.follow = (await setting("follow", on)) ? on : !on)),
      toggle("Go on learning when Jinn is closed", "Practises your own wishes with the other brains, thinks over what went wrong and reads about what you do. Only on the charger, quietly, until you open Jinn again", settings.learn_closed, async (on) => (settings.learn_closed = (await setting("learn_closed", on)) ? on : !on)),
      toggle("Look along", "Also warns you of mistakes while you work", along, async (on) => {
        await post("/api/watch", { on, language: lastLanguage === "-bn" ? "bn" : "en" });
        along = on;
      }),
      lab("Your hands"),
      toggle("Hand control", "The camera looks for hands only. No picture is kept or sent", following, useHands),
      ...[["Open hand, half a second", "Wakes it. Later an open hand rests"], ["Index finger", "Moves the pointer"], ["Thumb and index together", "Click. Twice: double click. Hold: drag"], ["Thumb and middle finger", "Right click"], ["Two fingers, up or down", "Scrolls"], ["Three fingers, up or down", "Larger or smaller"], ["Both hands pinched", "A picture, a file, a model: apart makes it larger, together smaller"], ["One holds, the other pinches too", "The part you hold grows, shrinks and turns"], ["One points, the other pinches", "A steady click. Hold: drag"], ["Both open, thrown apart or together", "On the workbench: takes it apart, puts it together"], ["A shaken head", "No, or stop talking"], ["Open hand, thrown sideways", "The next picture or file. On your desktop: the window before"], ["Open hand, thrown down, thrown up", "Puts a picture or file down, brings it back. On your desktop: a page on, a page back"], ["Thumb and little finger", "Calls Jinn, like a telephone"], ["Fist, one second", "Stops it"]].map(([sign, does]) => row(sign, does, "")),
      h(".two", null, pill("sec", "Show the signs", () => (closeSheet(), signs())), pill("pri", "Hand training", () => (closeSheet(), coach.open()))),
      tip("In the training Jinn also learns how you make each sign, and uses that from then on. Say “hand control on” or “hand control off”. A gesture can never answer Jinn’s own questions with yes."),
      lab("Your face"),
      ...(!person.installed ? [tip("The part that knows faces is not installed.")] : [
        person.learned && toggle("Know who is here", "Looks for two seconds when a talk begins. Somebody else is asked who he is, and may talk, but nothing is opened or changed for him", person.on, async (on) => { if (await setting("face", on)) (person.on = on), on || post("/api/face", { do: "me" }).then((r) => r.json()).then((now) => ((person = { ...now, on }), page.classList.remove("guest"), guestSign())); }),
        opens(person.learned ? "Learn my face again" : "Teach Jinn my face", "You see yourself, and Jinn says what to do", teachFace),
        person.learned && opens("Forget my face", "Deletes the numbers", () => post("/api/face", { do: "forget" }).then((r) => r.json()).then((now) => ((person = now), go("body")))),
        tip("Good manners, not a lock: a good photo of you could fool it. When Jinn is not sure, it treats whoever is there as you."),
      ]),
    ].filter(Boolean),
    async laptop() {
      const now = await (await fetch("/api/vitals")).json();
      const has = (value) => (value === null ? "None" : `${value}%`);
      return [
        row("Battery", now.charging ? "Plugged in" : "", has(now.battery)),
        row("Memory in use", now.memory > 85 ? "Nearly full. Close a program you do not need" : "", has(now.memory)),
        row("Processor", "", has(now.processor)),
        lab("Web pages open"),
        choices("Web pages", [["inside", "Inside Jinn", "In Jinn’s own window, moved with the mouse or your hands.", "Suggested"], ["brave", "In a Brave window", "A window of its own beside Jinn. WhatsApp and Gmail always open there."]], settings.browser, (value) => setting("browser", value)),
        ...(inWindow && navigator.userAgent.includes("Windows") ? [lab("If the picture flickers"), choices("How the window is drawn", [["", "The usual way", "Direct3D", "Suggested"], ["opengl", "Another way", "OpenGL. Try this first when it flickers"], ["soft", "The calm way", "Without the graphics chip and without the moving room. Works everywhere, costs more processor"]], settings.drawing || "", async (way) => (await setting("drawing", way)) && (note("The window starts again."), tellWindow("again")))] : []),
        lab("When something does not work"),
        opens("Copy a report", "The state of every part and the last error messages, without your words and without keys. Paste it to whoever helps you", async () => {
          note("Collecting…", true);
          const told = await fetch("/api/senses?report=1").then((r) => r.json()).catch(() => null), ear = await navigator.mediaDevices?.enumerateDevices().catch(() => []) || [];
          const gl = window.jinn.gl, chip = gl && gl.getExtension("WEBGL_debug_renderer_info"), lost = JSON.parse(sessionStorage.getItem("jinn.lost") || "[]").length;
          const seen = [`Page: ${innerWidth}x${innerHeight} at ${devicePixelRatio}, ${window.jinn.scene.fps} pictures a second, graphics lost ${lost} times`, `Drawn by: ${gl ? gl.getParameter(chip ? chip.UNMASKED_RENDERER_WEBGL : gl.RENDERER) : "no graphics chip"}`, `Voices: ${voiceEn}, ${voiceBn}`, `Microphones: ${ear.filter((d) => d.kind === "audioinput").map((d) => d.label || "?").join(" | ") || "none"}`, navigator.userAgent];
          const text = `${seen.join("\n")}\n${told?.text || "The server did not answer"}`;
          await navigator.clipboard.writeText(text).then(() => note("The report is copied. Paste it with Ctrl+V.", true), () => note("It could not be copied.", true));
        }),
        lab("YouTube opens in"),
        choices("Songs and long videos", [["ask", "Ask me", "Where you say it, there it opens. When you do not say it, Jinn asks and shows the choices.", "Suggested"], ["his", "Your own browser", "Signed in as you."], ["jinn", "Inside Jinn", "In Jinn’s own window."], ["firefox", "Firefox", "In a Firefox window of its own."]], settings.youtube, (value) => setting("youtube", value)),
      ];
    },
    async words() {
      const { words: mine } = await (await fetch("/api/words")).json();
      const said = h("input.find", { placeholder: "When I say…", "aria-label": "What you say", dir: "auto" }), means = h("input.find", { placeholder: "I mean…", "aria-label": "What you mean", dir: "auto" });
      const keep = async () => { const response = await post("/api/words", { said: said.value, means: means.value }).catch(() => null); if (!response?.ok) return note((await response?.json().catch(() => null))?.error || "That could not be saved.", true), sheetKind === "settings" || go("words"); go("words"); };
      means.onkeydown = (event) => void (event.key === "Enter" && keep());
      return [
        tip("Bangla, English and Bangla in English letters (“gaan ta bondho koro”) are understood by themselves. Here you add names and words of your own, or what Jinn’s ears keep writing wrongly."),
        h(".pair", null, said, means, pill("pri.sm", "Add", keep)),
        ...(mine.length ? mine.map((one) => h(".ln", null, words(one.means, `When you say “${one.said}”`), h("span.r", null, h("button.btn.sec.sm", { onclick: () => post("/api/words", { drop: one.said }).then(() => go("words")) }, "Forget")))) : [tip("Nothing yet. You can also say it: “when I say laptob I mean laptop”, or “আমি কেরাইট বললে KWrite বুঝবা”.")]),
      ];
    },
    models: async () => modelsPage(await (await fetch("/api/store")).json()),
    say: () => [
      tip("These need no AI, so they happen at once. English or Bangla, typed or spoken."),
      ...[["Next short · swipe up", "পরের শর্ট"], ["Scroll down · scroll up", "নিচে স্ক্রল করো"], ["Refresh the page · go back", "পেজটা রিফ্রেশ করো"], ["Full screen · new tab", "ফুল স্ক্রিন"], ["Pause · play · next song", "গান থামাও"], ["Volume up · mute", "ভলিউম কমাও"], ["Open downloads", ""], ["Click Save · skip the ad", "Save-এ ক্লিক করো"], ["Hand control on · off", "হাতের ইশারা চালু করো"], ["Go home · space · mind · bench · web · settings", "হোমে যাও, মাইন্ডে যাও, বেঞ্চে যাও"], ["Show my screenshots one by one", "স্ক্রিনশটগুলো একটা একটা করে দেখাও"], ["Draw a 3D model of a house", "একটা গাড়ির থ্রিডি মডেল বানাও"], ["Open your eyes · close your eyes", "চোখ খোলো, চোখ বন্ধ করো"], ["Teach me the hand signs", "হাতের ইশারা শেখাও"], ["When I say X I mean Y", "আমি X বললে Y বুঝবা"], ["Lock the screen", "স্ক্রিন লক করো"], ["Restart my laptop", "ল্যাপটপ রিস্টার্ট দাও"]].map(([english, bangla]) => row(english, bangla, "")),
      inWindow && lab("Call Jinn from anywhere"),
      inWindow && opens("Set a key", "In KDE’s shortcuts, give “Jinn” a key. It then shows and hides this bar.", () => post("/api/keys", {})),
    ],
    about: () => [
      row("Jinn", "Made by Saif", VERSION),
      row("Thinks with", models.map((model) => model.name).filter((name) => name !== "Auto").join(", "), ""),
      row("Hears with", "Indic-Transcribe-Flex, Parakeet, a Bangla Zipformer, Smart Turn. All on this laptop. CED tells a cough from a word", ""),
      row("Speaks with", "Supertonic 3 in English, Piper and Swara in Bangla. All on this laptop", ""),
      row("Sees hands with", "MediaPipe by Google. Rules after handctl by vaibhavssulakhe-26, MIT licence, and your own measuring tool", ""),
      row("Knows faces with", "YuNet and SFace from OpenCV Zoo, MIT and Apache licence. All on this laptop", ""),
      row("Bar and quick commands", "After OpenSky, © 2026 Saad Kamal and Opensky contributors, MIT licence", ""),
      opens("Workflows", "n8n on this laptop", () => open("http://127.0.0.1:5678/")),
    ],
  };
  const TITLES = { look: "Language and look", main: "Settings", ready: "Is everything ready?", ai: "Your AI", voice: "Voice", ask: "Ask before", learned: "What Jinn learned", memory: "Memory", words: "Your words", models: "Models and set-up", body: "Screen and hands", laptop: "This laptop", say: "What you can say", about: "About" };
  /** A line that needs an answer from far away: the page opens at once, and the line fills itself when it is there. */
  function later(name, row) {
    const place = h(".ln", null, h(".", null, name, h("small", null, "Looking…")));
    row.then((node) => place.replaceWith(node), () => (place.querySelector("small").textContent = "No answer. Open this page again"));
    return place;
  }
  // ── The settings in the large window: every page at the left, the open one at the right ──
  // Seven pages that he may need, and the rest folded away under More.
  const NAV = [
    ["", [["ready", "pulse"], ["look", "eye"], ["voice", "speaker"], ["ai", "mind"], ["body", "hand"], ["ask", "shield"], ["memory", "heart"]]],
    ["More", [["learned", "spark"], ["words", "pen"], ["models", "load"], ["laptop", "laptop"], ["say", "talk"], ["about", "info"]]],
  ];
  // What he may look for, and where it stands: [page, what stands there, other words for it]
  const FIND = [
    ["look", "Language of the display", "english bangla bengali বাংলা ইংরেজি ভাষা language"], ["look", "Behind everything", "background water sky wallpaper পেছনে পানি আকাশ"], ["look", "Glass", "clear frosted গ্লাস কাচ"],
    ["ready", "Microphone", "mic মাইক মাইক্রোফোন test permission allow"], ["ready", "Camera", "ক্যামেরা permission allow"], ["ai", "NVIDIA", "key চাবি online api brain ব্রেন"], ["ai", "Google Gemini", "key চাবি online"], ["ai", "Your Claude account", "ask claude"],
    ["voice", "Live: talk without waiting", "gemini fast quick দ্রুত লাইভ"], ["voice", "Speak answers", "mute silent চুপ আওয়াজ"], ["voice", "English voice", "grace ইংরেজি গলা ভয়েস"], ["voice", "Bangla voice", "nodi বাংলা গলা ভয়েস"], ["voice", "Microphone", "mic মাইক"], ["voice", "When you pause", "wait slow অপেক্ষা থামা"],
    ["body", "See my screen", "eyes চোখ স্ক্রিন"], ["body", "Good eyes and quick brains online", "privacy share google"], ["body", "Look along", "mistakes warn ভুল"], ["body", "Hand control", "gesture হাত ক্যামেরা camera"], ["body", "Your face", "face মুখ চেহারা"],
    ["ask", "Ask before", "permission confirm অনুমতি জিজ্ঞেস"], ["ask", "New files in Documents", "folder ফোল্ডার"], ["memory", "Memory", "forget remember মনে ভুলে"], ["learned", "What Jinn learned", "lessons শেখা"], ["words", "Your words", "name spelling শব্দ নাম"],
    ["models", "Models and set-up", "download install missing ডাউনলোড ollama gemma qwen"], ["laptop", "Battery", "ব্যাটারি memory processor"], ["laptop", "Web pages open", "browser brave ব্রাউজার"], ["laptop", "If the picture flickers", "flicker blink opengl ঝিলমিল"], ["laptop", "Copy a report", "error help problem সমস্যা"], ["laptop", "Songs and long videos play in", "youtube firefox গান ভিডিও"], ["say", "What you can say", "commands কমান্ড"], ["about", "About", "version licence"],
  ];
  let moreOpen = false;
  function rail(now) {
    const search = h("input.find", { placeholder: "Find a setting", "aria-label": "Find a setting", dir: "auto", spellcheck: "false" }), list = h(".list");
    const line = (name, sign) => h("button.way", { "aria-current": name === now ? "page" : undefined, onclick: () => name === now && !search.value || go(name) }, icon(sign), h("span", null, TITLES[name]));
    const all = () => list.replaceChildren(...NAV.flatMap(([title, ways]) => (title ? [h("details", ways.some(([name]) => name === now) || moreOpen ? { open: "", ontoggle: (event) => (moreOpen = event.target.open) } : { ontoggle: (event) => (moreOpen = event.target.open) }, h("summary", null, title), ...ways.map(([name, sign]) => line(name, sign)))] : ways.map(([name, sign]) => line(name, sign)))));
    const looking = () => FIND.filter(([page_, title, more]) => { const all_ = `${title} ${more} ${TITLES[page_]}`.normalize("NFC").toLowerCase(); return search.value.normalize("NFC").toLowerCase().trim().split(/\s+/).every((word) => all_.includes(word)); }).filter(([page_, title]) => title !== "If the picture flickers" || inWindow && navigator.userAgent.includes("Windows"));
    const to = async ([name, title]) => {
      await go(name);
      const found = [...sheet.querySelectorAll(".page .lab, .page .ln, .page h3")].find((node) => node.textContent.startsWith(title));
      if (found) found.scrollIntoView({ block: "center" }), found.classList.add("here");
    };
    search.oninput = () => {
      if (!search.value.trim()) return all();
      const found = looking();
      list.replaceChildren(...(found.length ? found.map((one) => h("button.way.found", { onclick: () => to(one) }, h("span", null, one[1], h("small", null, TITLES[one[0]])))) : [h("p", null, "Nothing by that name")]));
    };
    search.onkeydown = (event) => {
      if (event.key === "Enter" && search.value.trim()) { const first = looking()[0]; if (first) to(first); }
      if (event.key === "Escape" && search.value) event.stopPropagation(), (search.value = ""), all();
    };
    all();
    return h("nav.rail", { "aria-label": "Settings" }, search, list);
  }

  // ── Is everything ready? One look at what Jinn needs, each with the button that helps ──
  async function readyPage() {
    const get = (url) => fetch(url).then((r) => r.json()).catch(() => null);
    const headline = h("h3", null, "Looking…"), about = h("p.tip", null, ""), list = h(".ready");
    const lines = {}, state = {};
    const count = () => {
      const bad = Object.values(state).filter((s) => s === "bad").length, work = Object.values(state).filter((s) => s === "busy").length;
      headline.textContent = bad ? `${bad === 1 ? "One thing needs" : `${bad} things need`} you` : work ? "Almost there" : "Everything is ready";
      about.textContent = bad ? "The rest works already. Press the button beside it, and it is done." : work ? "What is missing is on its way. You can close this meanwhile." : "Press the microphone and just speak.";
    };
    /** One line: how it is (ok, bad, off, busy), its sign, its name, what is to say about it, and what can be done. */
    const line = (id, how, sign, name, text, ...does) => {
      state[id] = how;
      const node = h(".need", { "data-how": how }, h("i.sign", null, icon(sign)), h(".", null, h("b", null, name), h("small", null, text)), h("span.r", null, ...does));
      lines[id] ? lines[id].replaceWith(node) : list.append(node);
      return (lines[id] = node);
    };
    const button = (text, onclick, kind = "sec") => h(`button.btn.${kind}.sm`, { onclick }, text);
    const parts = (store_, group_) => (store_?.parts || []).filter((p) => p.group === group_ && p.need);
    /** Ears, voices, the eyes for hands: files that are here or not. */
    const files = (store_, group_, sign, name, good, without, ...more) => {
      const missing = parts(store_, group_).filter((p) => !p.there), doing = missing.map((p) => store_.doing[p.id]).filter((d) => d && !d.error);
      if (!missing.length) return line(group_, "ok", sign, name, good, ...more);
      if (doing.length) { const done = doing.reduce((n, d) => n + d.done, 0), of = doing.reduce((n, d) => n + (d.of || 0), 0); return line(group_, "busy", sign, name, `On its way${of ? `, ${Math.round((100 * done) / of)} of 100` : ""}`); }
      return line(group_, "bad", sign, name, `Not here yet. Until then ${without}`, button(`Get ${large(missing.reduce((n, p) => n + p.size, 0))}`, async () => { for (const p of missing) await post("/api/store", { what: p.id, do: "fetch" }).catch(() => {}); fill(); }, "pri"));
    };
    const microphone = (now) => {
      if (now?.microphone) return line("mic", "bad", "mic", "Microphone", now.microphone, button("Open that page", () => post("/api/senses", { open: "microphone" }), "pri"), button("Try again", () => fill()));
      return line("mic", recall("jinn.mic.heard", "") ? "ok" : "off", "mic", "Microphone", recall("jinn.mic.heard", "") ? `It hears you${recall("jinn.mic.heard", "").length > 3 ? ` through ${recall("jinn.mic.heard", "")}` : ""}` : "Not tried yet. Say a word and see that it arrives", button("Try it", () => tryMicrophone(line, fill), recall("jinn.mic.heard", "") ? "sec" : "pri"));
    };
    async function fill() {
      const [now, store_, health] = await Promise.all([get("/api/senses"), get("/api/store"), get("/api/health")]);
      if (!now && !store_) return (headline.textContent = "Jinn does not answer"), (about.textContent = "Close this window and start Jinn again.");
      const online = health?.online_model || health?.gemini, here = health?.ollama && health?.model_ready;
      line("brain", online || here ? "ok" : "bad", "mind", "Brain", online ? `Thinks online${here ? ", and on this computer when the internet is away" : ". Without internet it has no brain yet"}` : here ? "Thinks on this computer. A free key makes it quicker" : "It has none yet. A free key is the quickest way", online ? button("Change", () => go("ai")) : button(here ? "Add a key" : "Add a free key", () => showKey(), here ? "sec" : "pri"));
      microphone(now);
      files(store_, "ears", "ear", "Ears", settings.live ? "While Live is on, Google hears you. Without it your words become text here" : "Your words become text here, not on the internet", "I cannot understand your voice");
      files(store_, "voice", "speaker", "Voice", `${ENGLISH.find((one) => one[0] === voiceEn)?.[1]} speaks English, ${VOICES.find((one) => one[0] === voiceBn)?.[1]} speaks Bangla`, "I can only write my answers", button("Hear it", () => tryVoice(voiceEn, "Hello Saif. This is how I sound.")));
      if (now?.camera) line("hands", "bad", "hand", "Camera", now.camera, button("Open that page", () => post("/api/senses", { open: "webcam" }), "pri"), button("Try again", () => fill()));
      else files(store_, "hands", "hand", "Camera", following ? "Hand control is on. No picture is kept or sent" : "Ready. It looks for hands only, and only when you turn it on", "I cannot see your hands", button(following ? "Turn off" : "Turn on", async () => { await useHands(!following); if (sheetKind === "settings") fill(); }));
      line("screen", settings.eyes ? "ok" : "off", "eye", "Your screen", settings.eyes ? "It sees the window you work in. Ask “what is this?”" : "It does not look. Turn it on to ask about what you see", button(settings.eyes ? "Turn off" : "Turn on", async () => { if (await setting("eyes", !settings.eyes)) showEyes(settings.eyes); fill(); }));
      count();
      clearTimeout(readyPage.soon);
      if (Object.values(state).includes("busy")) readyPage.soon = setTimeout(() => list.isConnected && fill(), 1500);
    }
    await fill();
    return [h(".top", null, headline, about, pill("pri", "Step by step with Jinn", () => (closeSheet(), window.jinn.ready.open()))), list];
  }
  /** He says a word and sees it arrive. Nothing is recorded; only the loudness is looked at. */
  async function tryMicrophone(line, again) {
    if (talk) stopTalk();
    const bars = h(".hearing", { "aria-hidden": "true" }, ...Array.from({ length: 28 }, () => h("i"))), said = h("small", { role: "status" }, "Allow it, if you are asked…");
    const node = line("mic", "busy", "mic", "Microphone", "");
    node.querySelector("small").replaceWith(said, bars);
    let stream, context;
    const end = (heard) => {
      stream?.getTracks().forEach((track) => track.stop()), context?.close().catch(() => {});
      if (heard) remember("jinn.mic.heard", heard), sound("yes");
      if (node.isConnected) again();
    };
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: recall("jinn.mic", "") ? { deviceId: { ideal: recall("jinn.mic", "") } } : true });
      context = new AudioContext();
      const look_ = context.createAnalyser(), wave = new Float32Array(1024), levels = Array(28).fill(0), began = performance.now(), name = stream.getAudioTracks()[0].label.replace(/^Default - |\s*\([0-9a-f]{4}:[0-9a-f]{4}\)$/gi, "");
      look_.fftSize = 1024, context.createMediaStreamSource(stream).connect(look_), await context.resume();
      said.textContent = "Say something…";
      let voice = 0, quiet = 0.01;
      const beat = setInterval(() => {
        look_.getFloatTimeDomainData(wave);
        const loud = Math.sqrt(wave.reduce((sum, x) => sum + x * x, 0) / wave.length), past = performance.now() - began;
        if (past < 500) quiet = Math.max(0.004, Math.min(0.03, loud * 1.6));
        levels.push(loud), levels.shift();
        [...bars.children].forEach((bar_, i) => (bar_.style.height = `${Math.min(100, 8 + (levels[i] / 0.12) * 92)}%`));
        if (past > 500 && loud > Math.max(0.012, quiet * 1.7)) voice++;
        if (voice > 11) said.textContent = "I hear you.", node.dataset.how = "ok";
        if (voice > 11 && past > 1600 || past > 9000 || !node.isConnected) {
          clearInterval(beat);
          if (voice > 11) return void setTimeout(() => end(name || "yes"), 900);
          end(""), node.isConnected && note(levels.every((l) => l === 0) ? `“${name}” gives pure silence. Is it muted by a key or a switch? Another one can be chosen under Voice.` : `“${name}” is open, but I heard no voice. Come closer, or choose another one under Voice.`, true);
        }
      }, 60);
    } catch (error) {
      end("");
      if (!(await explain("microphone"))) note(micProblem(error), true);
    }
  }
  /** The first time: what Jinn needs is shown once, by itself, when something is missing. */
  async function firstTime() {
    if (recall("jinn.met", "") || small()) return;
    const now = await fetch("/api/senses").then((r) => r.json()).catch(() => null);
    if (!now) return;
    remember("jinn.met", "yes");
    if ((now.ears.length || now.voice.length || now.microphone || !recall("jinn.mic.heard", "")) && !sheetKind && !run && !talk) window.jinn.ready.open();
  }

  async function go(name) {
    if (!small() && name === "main") name = "ready";
    const nodes = await pages[name]();
    if (sheetKind === "ask") return; // a question goes first
    if (!small()) {
      const top = h(".head", null, h("span", { role: "heading", "aria-level": "2" }, TITLES[name]), minus(""), round("close", "Close", closeSheet));
      return openSheet("settings", rail(name), h("section.page", { "data-page": name }, top, ...nodes));
    }
    openSheet("settings", h(".head", null, name !== "main" && round("back", "Back", () => go("main")), h("span", { role: "heading", "aria-level": "2" }, TITLES[name]), minus(""), round("close", "Close", closeSheet)), ...nodes);
  }

  /** His own Claude account. The sign-in is Claude's own page; Jinn only opens it and waits. then: what he wanted to do. */
  function showClaude(account, card, then) {
    const state = h("p.tip", { role: "status" }), step = (n, ...what) => h("li", null, `${n}. `, ...what);
    const start = pill("pri", "Connect my Claude account", async () => {
      start.disabled = true, state.textContent = "Claude’s page opens in your browser. Sign in there and allow it. I wait here.";
      const response = await post("/api/claude", { login: true }).catch(() => null);
      if (!response?.ok) return (start.disabled = false), (state.textContent = (await response?.json().catch(() => null))?.error || "That did not start.");
      for (let i = 0; i < 200 && state.isConnected; i++) {
        await new Promise((done) => setTimeout(done, 3000));
        const now = (await fetch("/api/claude").then((r) => r.json()).catch(() => ({}))).account;
        if (now?.signed) return closeSheet(), sound("yes"), note("Your Claude account is connected."), then?.();
        if (now && !now.signing && i > 2) break;
      }
      start.disabled = false, state.textContent = "It is not connected yet. Press once more to open the page again.";
    });
    const copy = card && pill("sec", "Copy the question instead", async () => {
      const said = await post("/api/judge", { id: card.id, claude: true }).then((r) => r.json()).catch(() => null);
      if (said?.text) await navigator.clipboard.writeText(said.text).catch(() => {}), closeSheet(), tools.outside("https://claude.ai/new"), note("The question is copied. Paste it into Claude.");
    });
    openSheet("key", h(".head", null, h("span", { role: "heading", "aria-level": "2" }, "Connect your Claude account"), round("close", "Close", closeSheet)),
      account.here ? h("ol.steps", null, step(1, "Press the button. Claude’s own page opens in your browser."), step(2, "Sign in with your account and allow it."), step(3, "Come back. “Ask Claude” works from then on.")) : h("p.tip", null, "For this, Claude Code has to be on this computer. It is Anthropic’s own small program and comes with your Claude plan. Install it once, then press Ask Claude again."),
      h("p.tip", null, "Jinn never sees your password. Every “Ask Claude” is one question that counts towards the limit of your Claude plan. Nothing is sent without your press, and Claude sees only the card."),
      state, h(".two", null, copy, account.here ? start : pill("pri", "How to install it", () => tools.outside(account.setup || "https://code.claude.com/docs/en/setup"))));
  }
  /** The tunnel to Claude: ideas for cards on which Jinn is stuck. */
  async function claudeRow() {
    const now = await fetch("/api/claude").then((r) => r.json()).catch(() => ({})), account = now.account || {};
    const mine = h(".ln", null, h(".", null, "Your Claude account", h("small", null, account.signed ? `Connected${account.plan ? ` (${account.plan})` : ""}. “Ask Claude” in the Mind answers on the card` : account.here ? "For “Ask Claude” in the Mind. You sign in on Claude’s own page" : "Needs Claude Code on this computer")), h("span.r", null, account.signed ? h("button.btn.sec.sm", { "data-tip": "Sign out|This signs Claude Code out on this whole computer", onclick: () => post("/api/claude", { logout: true }).then(() => go("ai")) }, "Sign out") : h("button.btn.pri.sm", { onclick: () => showClaude(account) }, "Connect")));
    const flip = async (on) => { const response = await post("/api/claude", { on }).catch(() => null), said = await response?.json().catch(() => ({})); if (!response?.ok) return note(said?.error || "That did not work.", true); note(on ? "Connected. Close the Claude app completely, start it again, then say there: help Jinn with its questions." : "Disconnected."), go("ai"); };
    return h(".", null, mine, h(".ln", null, h(".", null, "Claude as a friend", h("small", null, now.connected ? "Connected. In the Claude app say “help Jinn with its questions”. It lays ideas on your cards, you decide" : now.app ? "The Claude app on this computer may read what Jinn is stuck on and lay ideas on your cards. It sees nothing else" : "The Claude app was not found here. “Ask Claude” on a card copies the question instead")), h("span.r", null, now.connected ? h("button.btn.sec.sm", { onclick: () => flip(false) }, "Disconnect") : now.app && h("button.btn.pri.sm", { onclick: () => flip(true) }, "Connect"))));
  }
  /** Google's Gemini, a second free brain online. */
  /** Programs beside Jinn that make it better: n8n for work that repeats, OmniRoute for further free models. */
  async function helperRows() {
    const now = await fetch("/api/helpers").then((r) => r.json()).catch(() => null);
    if (!now) return tip("Jinn could not be reached.");
    const omni = now.omniroute, runs = ["works", "refused", "empty"].includes(omni.state);
    const says = omni.said || (omni.state === "works" ? (omni.models > 1 ? `Runs, ${omni.models} models` : "Runs and answers. It chooses the model itself") : omni.state === "empty" ? "Runs. Connect a provider in its page, then its models answer here" : omni.state === "refused" ? "Runs, but asks for a key" : "Further free models, when the first ones are full. Needs Docker and about 540 MB");
    const state = h("small", null, says);
    return h(".", null,
      h(".ln", null, words("n8n", now.n8n.works ? "Runs. Jinn gathers sources with it and can build workflows" : "Not running here"), h("span.r", null, now.n8n.works && h("button.btn.sec.sm", { onclick: () => post("/api/outside", { url: now.n8n.url }) }, "Open"))),
      h(".ln", null, h(".", null, "OmniRoute", state), h("span.r", null, runs ? h("button.btn.sec.sm", { onclick: () => post("/api/outside", { url: omni.url }) }, "Open") : h("button.btn.sec.sm", { onclick: async (e) => { e.target.disabled = true, state.textContent = "Being fetched and started. That can take ten minutes"; await post("/api/helpers", { set_up: "omniroute" }).catch(() => {}); } }, "Set up"))),
      runs && tip(`The password for its page stands in ${omni.file}. What each provider gives for nothing is up to that provider; nothing there is unlimited.`));
  }
  async function geminiRow() {
    const now = await fetch("/api/gemini").then((r) => r.json()).catch(() => ({ state: "offline" })), state = h("small", null, now.has ? now.said || now.model : "A second free brain, for when NVIDIA is full");
    const ask = async (body) => { state.textContent = "Asking…"; const then = await post("/api/gemini", body).then((r) => r.json()).catch(() => ({ said: "Jinn could not be reached." })); state.textContent = then.said || then.model; const health = await fetch("/api/health").then((r) => r.json()).catch(() => null); if (health?.models) models = health.models; };
    return h(".ln", null, h(".", null, "Google Gemini", state), h("span.r", null, now.has && h("button.btn.sec.sm", { onclick: () => ask({}) }, "Check now"), now.has && h("button.btn.sec.sm", { onclick: () => ask({ forget: true }).then(() => go("ai")) }, "Remove"), h("button.btn.sec.sm", { onclick: () => showGemini() }, now.has ? "New key" : "Add a key")));
  }
  function showGemini() {
    const said = h("p.tip", { role: "status" }), input = h("input.find", { type: "password", placeholder: "The key", "aria-label": "Gemini key", autocomplete: "off", spellcheck: "false" });
    const go_ = pill("pri", "Try it and keep it", async () => {
      if (!input.value.trim()) return input.focus();
      go_.disabled = true, said.textContent = "Asking Google…";
      const now = await post("/api/gemini", { key: input.value }).then((r) => r.json()).catch(() => ({ said: "Jinn could not be reached." }));
      go_.disabled = false, said.textContent = now.said;
      if (!now.good) return sound("no");
      input.value = "", sound("yes");
      const health = await fetch("/api/health").then((r) => r.json()).catch(() => null);
      if (health?.models) (models = health.models), refresh();
      setTimeout(() => sheetKind === "key" && go("ai"), 1800);
    });
    input.onkeydown = (event) => void (event.key === "Enter" && go_.click());
    const step = (n, ...what) => h("li", null, h("b", null, n), h("div", null, ...what));
    openSheet("key", h(".head", null, h("span", { role: "heading", "aria-level": "2" }, "A free key for Gemini"), round("close", "Close", closeSheet)),
      tip("With a free key Google may use what is sent to improve its products, and people there may read it. Banks, passwords, codes, chats and mail never go online, with any brain."),
      h("ol.steps", null, step("1", h("span", null, "Open Google AI Studio and sign in"), pill("sec.sm", "Open the page", () => tools.outside("https://aistudio.google.com/apikey"))), step("2", h("span", null, "Press “Create API key” and copy it")), step("3", h("span", null, "Paste it here"), h(".pair", null, input, pasteInto(input)))),
      h(".two", null, pill("sec", "Later", closeSheet), go_), said);
    setTimeout(() => input.focus(), 60);
  }
  /** One word, only to see that it arrives: how loud it is, nothing else. Gives the name of the microphone, or "". */
  async function hearOnce(where) {
    const bars = h(".hearing", { "aria-hidden": "true" }, ...Array.from({ length: 28 }, () => h("i")));
    where?.append(bars), talk && stopTalk();
    let stream = null, context = null;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: recall("jinn.mic", "") ? { deviceId: { ideal: recall("jinn.mic", "") } } : true }), context = new AudioContext();
      const look_ = context.createAnalyser(), wave = new Float32Array(1024), began = performance.now(), name = stream.getAudioTracks()[0].label || "yes"; let loud = 0;
      context.createMediaStreamSource(stream).connect(look_);
      while (performance.now() - began < 9000) {
        look_.getFloatTimeDomainData(wave); const level = Math.sqrt(wave.reduce((s, v) => s + v * v, 0) / wave.length);
        bars.append(bars.firstElementChild), (bars.lastElementChild.style.height = `${Math.min(30, 3 + level * 260)}px`), (loud = level > 0.012 ? loud + 1 : Math.max(0, loud - 0.4));
        if (loud > 8) return remember("jinn.mic.heard", name), name;
        await new Promise((done) => setTimeout(done, 40));
      }
    } catch { /* refused, or there is none: then nothing was heard */ } finally { stream?.getTracks().forEach((t) => t.stop()), context?.close().catch(() => {}), bars.remove(); }
    return "";
  }
  const pasteInto = (input) => pill("sec", "Paste", async () => { input.value = "", input.focus(); if (inWindow) tellWindow("paste"); else window.jinn.paste(await navigator.clipboard.readText().catch(() => "")); });
  /** What Jinn is made of on this computer: every part with its size, where it comes from, and one button. */
  const large = (bytes) => (bytes > 9e8 ? `${(bytes / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(bytes / 1e6))} MB`);
  function modelsPage(now) {
    const GROUPS = { brain: "Brains on this computer", ears: "Ears", voice: "Voices", hands: "Camera", more: "More" }, missing = now.parts.filter((p) => p.need && !p.there && !now.doing[p.id]);
    const send = async (what, do_) => { const response = await post("/api/store", { what, do: do_ }).catch(() => null), then = await response?.json().catch(() => null); if (!response?.ok) return note(then?.error || "That did not work.", true); again(then); };
    const FITS = { best: "Best for this computer", large: "Too large for this computer" };
    const line = (id, name, about, size, there, page, fits) => {
      const doing = now.doing[id], busy = doing && !doing.error && doing.say !== "Ready";
      const node = h(".ln.part", null, h(".", null, name, FITS[fits] && h(`span.fits.${fits}`, null, FITS[fits]), h("small", null, about), doing?.error ? h("small.bad", null, doing.error) : busy ? h("small", null, `${doing.say}, ${large(doing.done)}${doing.of ? ` of ${large(doing.of)}` : ""}`) : "", busy ? h(".line", null, h("i", { style: `width:${doing.of ? (100 * doing.done) / doing.of : 3}%` })) : ""),
        h("span.r", null, page && h("button.btn.sec.sm", { onclick: () => tools.outside(page) }, "Page"), busy ? h("button.btn.sec.sm", { onclick: () => send(id, "stop") }, "Stop") : there ? h("button.btn.sec.sm", { onclick: (event) => (event.currentTarget.dataset.sure ? send(id, "remove") : ((event.currentTarget.dataset.sure = "1"), (event.currentTarget.textContent = "Really?"))) }, "Remove") : h("button.btn.pri.sm", { onclick: () => send(id, "fetch") }, `Get ${size ? large(size) : ""}`)));
      if (there) node.classList.add("there");
      return node;
    };
    const other = h("input.find", { placeholder: "Name of a model, for example llama3.2:3b", "aria-label": "Name of a model of Ollama", spellcheck: "false" });
    other.onkeydown = (event) => void (event.key === "Enter" && other.value.trim() && send(other.value.trim(), "fetch"));
    clearTimeout(modelsPage.soon);
    const again = (then) => { if (sheetKind === "settings" && sheet.querySelector(".store")) { const box = sheet.querySelector(".page") || sheet, at = box.scrollTop; sheet.querySelector(".store").replaceWith(h(".store", null, ...modelsPage(then)[0].childNodes)), (box.scrollTop = at); } };
    if (Object.values(now.doing).some((d) => !d.error && d.say !== "Ready")) modelsPage.soon = setTimeout(() => document.activeElement === other || fetch("/api/store").then((r) => r.json()).then(again).catch(() => {}), 1200);
    return [h(".store", null,
      missing.length ? h(".first", null, h("p", null, `${missing.length} ${missing.length === 1 ? "part is" : "parts are"} still missing, ${large(missing.reduce((sum, p) => sum + p.size, 0))} together. ${large(now.free)} are free.`), pill("pri", "Get all of them", async () => { for (const p of missing) await send(p.id, "fetch"); })) : tip(`Everything that Jinn needs is here. ${large(now.free)} are free on the disk.`),
      !now.ollama && h("p.tip.bad", null, now.ollama_program ? "Ollama is installed but does not run. Start it, then open this page again." : "The brains on this computer need Ollama, a free program.", now.ollama_program ? "" : pill("sec.sm", "Get Ollama", () => tools.outside("https://ollama.com/download"))),
      now.computer && tip(`This computer: ${now.computer.processor}, ${now.computer.memory} GB of memory, ${now.computer.graphics ? `${now.computer.graphics} with ${now.computer.graphics_memory} GB` : "no graphics card of its own"}. ${Object.entries(now.computer.tuned).map(([m, t]) => `${m.split(":")[0]} runs best ${t.num_gpu === 0 ? `on ${t.num_thread} processor threads` : "on the graphics card"}: ${t.speed} words a second`).join(". ") || "Jinn measures by itself, while you do not use it, how each brain runs fastest here"}.`),
      ...Object.entries(GROUPS).flatMap(([group_, title]) => [lab(title), ...now.parts.filter((p) => p.group === group_).map((p) => line(p.id, p.name, `${p.about}. ${p.licence}`, p.size, p.there, p.page, p.fits)), ...(group_ === "brain" ? [...now.others.map((m) => (/^jinn-/.test(m.name) ? h(".ln.part.there", null, h(".", null, "Jinn’s own brain", h("small", null, `${m.name}. Trained on what you taught it, only on this computer. It cannot be fetched again`)), h("span.r", null, large(m.size))) : line(m.name, m.name, "Your own choice, from Ollama", m.size, true, ""))), ...Object.keys(now.doing).filter((id) => !now.parts.some((p) => p.id === id) && !now.others.some((m) => m.name === id)).map((id) => line(id, id, "From Ollama", 0, false, "")), h(".pair", null, other, pill("sec.sm", "Add", () => other.value.trim() && send(other.value.trim(), "fetch"))), tip("Any free model from ollama.com/library. On 16 GB of memory take models up to about 5 GB. A new brain appears under “Your AI”.")] : [])]))];
  }

  // ── Every place of Jinn by its name ───────────────────────────────────
  const PAPERS = ["report", "manual"], SHEETS = { settings: "main", models: "models", voice: "voice", words: "words" };
  function goHome(all = false) {
    almanac.close(), inside.arrange("harbour closed"), window.jinn.agenda?.close();
    if (!all) inside.allDown(); // nothing of his is lost on the way home: it waits in the dock
    rooms.gallery.close(), rooms.tree.close(), rooms.coder.close(), rooms.lu.close(), rooms.scribe.close(), rooms.web.close(), rooms.sculpt.close(), coach.close();
    if (stage.now) look(stage.now);
    board.clear(), (paper.hidden = true);
    if (sheetKind === "settings") closeSheet();
    $("signs")?.remove();
    if (!$("terminal").hidden) showTerminal();
    if (page.classList.contains("talking")) converse(false);
    stage.aside(false);
  }
  const COMES_IN = new RegExp("^(?:(?:please|now|jinn) )*(?:come|get|go)(?: back)? (?:in|inside)(?: (?:your|jinn).{0,24})?(?: please| now)?$|^(?:জিন |এখন |আবার )*(?:জিনের |তোমার )?(?:ভেতরে|ভিতরে) (?:আসো|আয়|যাও|চলো|ফিরে আসো)$".normalize("NFC"), "iu");
  /** Down into the taskbar, as any window. The microphone stays with him, so a word brings it back. */
  const goAway = () => (inWindow ? tellWindow("down") : setShape("small"));
  const comeBack = () => inWindow && document.hidden && tellWindow("up");
  function visit(name, close = false, desk = false) {
    if (name === "away") return close ? comeBack() : void setTimeout(goAway, 700);
    if (name === "outside") return setTimeout(() => setShape(close ? "full" : "small"), 300);
    if (small() && name !== "small") setShape("full");
    if (name !== "tray") tray.toggle(false); // what opens now is not covered by the list it was chosen from
    comeBack();
    if (name === "desk") return close ? room.leave() : room.on ? room.go("home") : room.enter();
    if (name === "learn") return close ? room.go("home") : room.go("learn");
    // With the desk open every place opens beside its rail.
    if (room.on && !desk && !close && !["terminal", "tray", "settings", "models", "voice", "words", "manual", "report", "calendar", "hands", "face", "small", "outside"].includes(name)) return room.go(name === "talk" ? "chat" : name);
    if (name === "home") return goHome();
    if (name === "tray") return tray.toggle(!close);
    if (["work", "code", "lu", "research", "trees", "log"].includes(name)) return close ? undefined : tray.enter(name);
    if (["space", "mind", "bench", "plans"].includes(name)) return close ? stage.now === name && look(name) : stage.now !== name ? look(name) : void inside.allDown([name]);
    if (name === "talk") return converse(!close);
    if (name === "terminal") return $("terminal").hidden === close ? undefined : showTerminal();
    if (PAPERS.includes(name)) return close ? void (paper.hidden = true) : ((paper.hidden = true), name === "manual" ? showManual() : showReport(-0.5));
    if (SHEETS[name]) return close ? closeSheet() : go(SHEETS[name]);
    if (name === "hands") return close ? coach.close() : coach.open();
    if (name === "face") return close ? undefined : coach.face();
    if (name === "web") return close ? rooms.web.close() : rooms.web.open();
    if (name === "calendar") return almanac.toggle();
    if (name === "small") return setTimeout(() => setShape(close ? "full" : "small"), 300);
  }

  // ── Views of the room: his space, Jinn's mind, the workbench ──────────
  async function look(name, what) {
    if (small()) setShape("full");
    const next = stage.now === name && what === undefined ? "" : name;
    if (next) inside.allDown([name]), board.clear(); // the windows wait in the dock: a view needs the whole room
    if (next === "mind") stage.mind(grown = await (await fetch("/api/growth")).json());
    if (stage.now === "bench" && next !== "bench") window.jinn.bench?.close();
    stage.view(next);
    page.dataset.view = next;
    board.space(next === "space");
    showMind(next === "mind"), window.jinn.plans?.show(next === "plans", typeof what === "string" ? what : "");
    if (next === "bench") {
      for (const file of window.jinn.bench ? [] : ["three.js", "bench.js"]) await new Promise((ok, no) => page.append(h("script", { src: `/ui/${file}`, onload: ok, onerror: no })));
      window.jinn.bench.open({ h, round, note, post, picture: () => rooms.sculpt.open(), ask: (text) => send(text) }, typeof what === "object" ? what : undefined);
    }
    refresh();
  }
  // The brain has him in it: on the left what waits for his verdict and how good each of them is,
  // on the right what they ask, answer and decide, in their own words.
  let stories = [], only = "";
  const NAMED = { gemma: "Gemma 4", qwen: "Qwen 3.5", nemotron: "Nemotron", jinn: "Jinn’s own layer", saif: "You" };
  function showMind(on) {
    $("talks").hidden = $("yours").hidden = !on;
    pastOf(on);
    if (!on || !grown) return;
    only = "";
    fetch("/api/school?after=0&lately=1").then((r) => r.json()).then(({ lately = [] }) => {
      stories = lately.slice(-60).reverse(), drawTalks();
      if (stage.now === "mind" && stories.length) again();
    }).catch(() => {});
    drawTalks(), drawMarks(), nextCard(), followSchool();
  }
  let turnOf = 0;
  /** Nothing happens now: the last real lessons are told again, each with its time. */
  function again() {
    const told = stories.filter((s) => s.answers).slice(0, 8);
    if (told.length && stage.now === "mind" && stage.still && !document.hidden) {
      const one = told[turnOf++ % told.length];
      stage.lesson({ ...one, again: `Again, from ${stamp(one.time)}` });
    }
    clearTimeout(again.timer);
    if (stage.now === "mind") again.timer = setTimeout(again, 2600);
  }
  const stamp = (at) => { const d = new Date(at * 1000), today = d.toDateString() === new Date().toDateString(); return today ? time(at * 1000) : d.toLocaleString([], { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }); };
  function drawTalks() {
    const box = $("talks"), list = stories.filter((s) => !only || s.to === only || s.from === only || s.answers?.[only] || (only === "saif" && s.by === "Saif"));
    const story = (s) => h("article", { "data-ok": String(s.ok) },
      h("small", null, s.time ? stamp(s.time) : "", s.field ? `, ${s.field}` : "", s.title ? `, ${s.title}` : ""),
      s.ask ? h("b", { dir: "auto" }, s.ask) : h("b", null, s.said),
      ...Object.entries(s.answers || {}).map(([who, one]) => h("p", { "data-ok": String(one.ok) }, h("i", null, NAMED[who] || who), h("span", { dir: "auto" }, one.said || "nothing"))),
      s.ask && s.right && h("p.right", null, h("i", null, "Right"), h("span", { dir: "auto" }, s.right)),
      s.ask && s.by && h("p", null, h("i", null, "Decided by"), h("span", null, s.by === "Saif" ? "you" : s.by)),
      s.rule && h("p", null, h("i", null, s.kind === "study" ? "The note" : `${NAMED[s.from] || "The"} rule`), h("span", { dir: "auto" }, s.rule)),
      s.ask && s.ok !== undefined && h("p.end", null, s.kind === "check" ? (s.kept ? "Checked against the source, and kept in the Mind." : "Checked against the source. The Mind knew it already.") : s.kept ? "It helped with the next task, so it stays in the brain." : s.ok ? "It was right. The brain knew this already." : s.kind === "judge" ? "It has to learn this." : "It did not help with the next task, so it was thrown away."));
    box.replaceChildren(...[
      h("header", null, h("h3", null, "What they say to each other"), h("button.btn.sec.sm", { onclick: learnNow }, grown.studying ? "Stop" : "Learn now")),
      h("p.state", null, h("i", { "data-on": String(Boolean(grown.studying)) }), grown.studying ? `Now: ${grown.studying}` : `Resting. ${grown.waits || "It learns when you are away"}.`),
      h(".who", { role: "group", "aria-label": "Whose" }, ...[["", "All"], ["gemma", "Gemma"], ["qwen", "Qwen"], ["nemotron", "Nemotron"], ["saif", "You"]].map(([id, name]) => h("button", { "aria-pressed": String(only === id), onclick: () => ((only = id), drawTalks()) }, name))),
      h(".list", null, ...(list.length ? list.slice(0, 40).map(story) : [h("p.none", null, "Nothing here yet. Press Learn now, or answer a card on the left.")])),
    ].filter(Boolean));
  }
  /** How good each of them is: always the same questions, never studied. */
  function drawMarks() {
    const school = grown.school || {}, rows = [
      ["jinn", "Jinn’s own layer", (school.own || []).map((e) => ({ ...e })), "takes the right tool"],
      ...(school.models || []).filter((m) => !m.teacher).map((m) => [m.id, m.name, m.tools || [], "takes the right tool"]),
      ["study", "Python", (grown.exams || []).map((e) => ({ time: e.time, right: e.python, of: e.of })), "programs that run"], ["study", "Maths", (grown.exams || []).map((e) => ({ time: e.time, right: e.math, of: e.of })), "sums"],
    ].filter((r) => r[2].length);
    const box = $("yours").querySelector(".marks");
    box.replaceChildren(h("h3", null, "Is it getting better?"), ...rows.map(([, name, list, what]) => {
      const a = list[0], b = list.at(-1), d = Math.round((100 * b.right) / b.of - (100 * a.right) / a.of);
      return h(".mark", null, h("b", null, name), h("span", null, `${b.right} of ${b.of}`), h("em", { "data-way": !d || list.length < 2 ? "same" : d > 0 ? "up" : "down" }, list.length < 2 ? "first exam" : d ? `${d > 0 ? "+" : ""}${d} points` : "the same"), h("small", null, what), list.length > 1 && line(list.slice(-14).map((e) => e.right / e.of)));
    }), h("p.tip", null, "Exams are never studied. A few points can be chance."));
  }
  async function keepVerdict(body, box) {
    box.querySelectorAll("button, textarea").forEach((b) => (b.disabled = true));
    const response = await post("/api/judge", body).catch(() => null), said = await response?.json().catch(() => ({}));
    if (!response?.ok) return note(said?.error || "That could not be saved.", true), box.querySelectorAll("button, textarea").forEach((b) => (b.disabled = false)), null;
    return said;
  }
  const drafts = {};
  async function nextCard() {
    const told = await fetch("/api/judge").then((r) => r.json()).catch(() => null), box = $("yours").querySelector(".verdicts");
    if (!told) return box.replaceChildren(h("p", null, "The questions could not be loaded."));
    const one = told.cards[0], head = h("header", null, h("h3", null, "You are the judge"), h("small", null, told.waiting ? `${told.waiting} waiting, ${told.judged} done` : `${told.judged} done`, told.checked ? `, ${told.checked} checked online` : ""));
    /** In his own words: what he writes counts more than any choice. */
    const own = (hint) => {
      const text = h("textarea", { rows: "3", dir: "auto", maxlength: "1200", placeholder: hint, "aria-label": "Your own answer" });
      text.value = drafts[one.id] || "", (text.oninput = () => void (drafts[one.id] = text.value)); // what he has begun stays, also when Claude's idea comes in between
      const keep = h("button.btn.pri.sm", { onclick: async () => {
        if (!text.value.trim()) return text.focus();
        const said = await keepVerdict({ id: one.id, own: text.value }, box);
        if (said) delete drafts[one.id], sound("yes"), note([said.meant ? `Learned. I take it as: ${said.meant.toLowerCase()}.` : "Learned, in your words.", said.bangla && `বুঝেছি: “${said.bangla}”`].filter(Boolean).join(" ")), nextCard();
      } }, "Teach it this");
      text.onkeydown = (event) => void (event.key === "Enter" && (event.ctrlKey || event.metaKey) && keep.click());
      const claude = !one.idea && h("button.btn.sec.sm", { "data-tip": "Ask Claude|One press is one question over your own Claude account, and counts towards the limit of your plan. Claude sees only this card", onclick: async () => {
        const account = (await fetch("/api/claude").then((r) => r.json()).catch(() => ({}))).account || {};
        if (!account.signed) return showClaude(account, one, () => claude.click());
        claude.textContent = "Claude is thinking…";
        const said = await keepVerdict({ id: one.id, claude: true, send: true }, box);
        if (said) sound("yes"), nextCard();
        else claude.textContent = "Ask Claude";
      } }, "Ask Claude");
      return h(".own", null, one.found && h("p.idea", { dir: "auto" }, h("b", null, "Found online, not settled"), one.found), one.idea && h("p.idea", { dir: "auto" }, h("b", null, "Claude’s idea"), one.idea), h("small", null, one.idea ? "Now say it in your own words. Only yours is learned" : "Or tell it yourself: Bangla, English or Banglish"), text, h(".two", null, keep, claude || ""));
    };
    const about = one && (one.why || one.book) && h("p.why", { dir: "auto" }, [one.why, one.book && `The page says: ${one.book}`].filter(Boolean).join(". "));
    if (!one) {
      const more = h("button.btn.sec", { onclick: async () => { more.disabled = true, more.textContent = "They are thinking. This can take a minute"; await keepVerdict({ more: true }, box); nextCard(); } }, "Ask them something new");
      return box.replaceChildren(head, h("p", null, "Nothing waits for you. New questions come by themselves while Jinn learns."), more);
    }
    if (one.kind === "wish") {
      const pick = async (tool) => { if (await keepVerdict({ id: one.id, tool }, box)) nextCard(); };
      return box.replaceChildren(head, h("small", null, "You once said this. What should Jinn do?"), h("p.q", { dir: "auto" }, one.question), about || "",
        ...one.choices.map((c) => h("button.choice", { onclick: () => pick(c.tool) }, c.label)), h("button.choice", { onclick: () => pick("talk") }, "Only answer me"), own("What did you mean? For example: open my Downloads folder and show the newest file"), h("button.skip", { onclick: () => keepVerdict({ id: one.id, skip: true }, box).then(nextCard) }, "None of these, next"));
    }
    const answer = (a) => {
      const row = h(".answer", { "data-ok": String(a.ok) }, h("small", null, a.name), h("p", { dir: "auto" }, a.said || "It said nothing."));
      if (a.ok !== undefined) return a.again && row.append(h("small", null, "After your correction"), h("p", { dir: "auto" }, a.again)), row;
      const send = async (body) => { const said = await keepVerdict({ id: one.id, who: a.who, ...body }, row); if (said) (a.ok = body.ok), (a.again = said.again), row.replaceWith(answer(a)), one.answers.every((x) => x.ok !== undefined) && done(); };
      const wrong = () => {
        const text = h("textarea", { rows: 2, dir: "auto", placeholder: "What is right? (you may leave this empty)" }), share = h("input", { type: "checkbox" });
        row.querySelector(".verdict").replaceWith(h(".fix", null, text, h("label", null, share, "Nemotron may see this correction"), h(".verdict", null, h("button.no", { onclick: () => send({ ok: false, right: text.value, share: share.checked }) }, "Wrong, let it try again"))));
        text.focus();
      };
      row.append(h(".verdict", null, h("button.yes", { onclick: () => send({ ok: true }) }, "Right"), h("button.no", { onclick: wrong }, "Wrong")));
      return row;
    };
    const done = () => (box.querySelector(".skip")?.remove(), box.append(h("button.btn", { onclick: nextCard }, "Next question")));
    box.replaceChildren(head, h("p.q", { dir: "auto" }, one.question), about || "", ...one.answers.map(answer), own("What is right, in your own words?"), h("button.skip", { onclick: () => keepVerdict({ id: one.id, skip: true }, box).then(nextCard) }, "Skip this one"));
  }
  async function learnNow() {
    const response = await post("/api/school", { on: !grown.studying }).catch(() => null);
    const said = await response?.json().catch(() => ({}));
    note(response?.ok ? said.said : said?.error || "That could not be started.", !response?.ok);
    if (response?.ok) followSchool();
  }
  function line(points) { // a small curve that is drawn while he looks
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 264 46"), svg.setAttribute("class", "line"), svg.setAttribute("aria-hidden", "true");
    const xs = points.map((_, i) => (points.length < 2 ? 258 : 6 + (i * 252) / (points.length - 1))), ys = points.map((v) => 40 - v * 34);
    if (points.length > 1) {
      const path = document.createElementNS(svg.namespaceURI, "path");
      path.setAttribute("d", xs.map((x, i) => `${i ? "L" : "M"}${x.toFixed(1)} ${ys[i].toFixed(1)}`).join(""));
      path.setAttribute("pathLength", "1");
      svg.append(path);
    }
    const dot = document.createElementNS(svg.namespaceURI, "circle");
    dot.setAttribute("cx", xs.at(-1)), dot.setAttribute("cy", ys.at(-1)), dot.setAttribute("r", "4");
    svg.append(dot);
    return svg;
  }
  function showModel(id) { // the words of this one alone
    only = only === id || id === "jinn" ? "" : id;
    drawTalks();
  }
  // The past: he pulls the time back and sees how the net grew, note by note.
  function pastOf(on) {
    const box = $("when");
    box.hidden = !on || !grown?.times?.length;
    if (box.hidden) return stage.until(Infinity);
    const times = grown.times, many = times.length, range = h("input", { type: "range", min: "1", max: String(many), step: "1", value: String(many), "aria-label": "The mind at an earlier time" }), said = h("span");
    let playing = 0;
    const tell = (n) => {
      const at = new Date(times[Math.min(many, Math.ceil(n)) - 1] * 60000), older = grown.notes - many;
      said.textContent = n >= many ? `Now, ${grown.notes.toLocaleString("en")} notes` : `${at.toLocaleString([], { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" })}, ${(older + Math.ceil(n)).toLocaleString("en")} notes`;
      stage.until(n >= many ? Infinity : n);
    };
    const halt = () => (cancelAnimationFrame(playing), (playing = 0), (play.textContent = "Watch it grow"));
    const play = h("button.btn.sec.sm", { onclick: () => {
      if (playing) return halt();
      const from = performance.now(), start = Number(range.value) >= many ? 1 : Number(range.value), long = 9000 * (1 - start / many) + 1200;
      play.textContent = "Stop";
      stage.whole();
      const step = (now) => {
        const x = Math.min(1, (now - from) / long), n = start + (many - start) * (x * x * (3 - 2 * x));
        range.value = String(Math.round(n)), tell(n);
        x < 1 && stage.now === "mind" ? (playing = requestAnimationFrame(step)) : halt();
      };
      playing = requestAnimationFrame(step);
    } }, "Watch it grow");
    range.oninput = () => (halt(), tell(Number(range.value)));
    box.replaceChildren(play, range, said);
    tell(many);
  }
  let schooling = false;
  let taught = 0; // the last lesson that was shown
  async function followSchool() { // while the models teach each other, every lesson is seen when it happens
    if (schooling) return;
    schooling = true;
    let quiet = 0;
    while (stage.now === "mind") {
      const { events: news = [], studying } = await (await fetch(`/api/school?after=${taught}`)).json().catch(() => ({}));
      for (const one of news) {
        taught = Math.max(taught, one.at);
        stage.lesson(one);
        if (one.kind !== "begin" && one.kind !== "note") stories.unshift(one);
      }
      if (news.length) drawTalks();
      quiet = news.length || studying ? 0 : quiet + 1;
      if (news.some((one) => one.kept)) stage.mind((grown = await (await fetch("/api/growth")).json())), drawMarks();
      await new Promise((go) => setTimeout(go, quiet > 20 ? 4000 : 900));
    }
    schooling = false;
  }

  // ── What was found, as cards in front of him ──────────────────────────
  // A card is taken with the mouse or a pinched hand. Pressed: it opens. Thrown away: not this one.
  // Laid on the Orb: this one, and then "this file" means it. Throwing a card never touches the file.
  const board = (() => {
    const box = h("section", { "aria-label": "Files", hidden: "" });
    box.id = "board";
    const hint = h("p.hint", null, "");
    let cards = [], frame = 0, last = 0, timer = 0, more = 0;
    const act = async (card, what) => {
      const response = await post("/api/file", { session, n: card.n, do: what }).catch(() => null);
      if (!response?.ok) note((await response?.json().catch(() => null))?.error || "That did not work.", true);
      return Boolean(response?.ok);
    };
    /** The body of its kind, and as soon as it is there what the file really looks like: the picture,
        the first page, the first frame, the first lines. */
    function face(one) {
      const canvas = h("canvas", { width: 200, height: 200 }), box = h(".face", null, canvas);
      forms.draw(one.kind, canvas.getContext("2d"), 100, 100, 186, 1.3);
      box.style.setProperty("--own", forms.color(one.kind));
      const from = `/api/file?session=${session}&n=${one.n}`;
      const real = (node) => (box.append(node), box.classList.add("real"));
      setTimeout(() => { // first they fly, then they are looked into: both at once stutters
        if (one.face === "picture") { const img = h("img", { alt: "", draggable: "false" }); img.onload = () => real(img); img.src = from; }
        if (one.face === "text") fetch(from).then((r) => (r.ok ? r.text() : "")).then((text) => text.trim() && real(h("pre", { dir: "auto" }, text))).catch(() => {});
      }, 900);
      return box;
    }
    function put(card) {
      const lean = card.held || card.kept || card.seen ? 0 : ((innerWidth / 2 - card.x - W / 2) / innerWidth) * 34; // they stand round him in a bow
      card.node.style.transform = `perspective(1100px) translate3d(${card.x}px, ${card.y}px, 0) rotateY(${lean}deg) rotate(${card.turn * 0.4}deg) scale(${card.big})`;
      card.node.style.opacity = card.alpha;
    }
    function move(now) {
      frame = 0;
      const dt = Math.min(0.033, (now - last) / 1000 || 0.016);
      last = now;
      let alive = false;
      scene.half = now + 120;
      for (const card of cards) {
        if (card.wait > 0) { card.wait -= dt; alive = true; continue; }
        const k = card.held ? 900 : card.gone ? 0 : 150, d = card.held ? 55 : card.gone ? 0.6 : 21; // a spring, not a timetable
        for (const [at, v, to] of [["x", "vx", "tx"], ["y", "vy", "ty"]]) {
          card[v] += ((card[to] - card[at]) * k - card[v] * d) * dt;
          card[at] += card[v] * dt;
        }
        const lean = Math.max(-14, Math.min(14, card.vx * 0.012));
        card.turn += (lean - card.turn) * Math.min(1, dt * 10);
        const big = card.gone ? 0.7 : card.kept ? 0.62 : card.held ? 1.06 : 1;
        card.big += (big - card.big) * Math.min(1, dt * 11);
        card.alpha += ((card.gone ? 0 : 1) - card.alpha) * Math.min(1, dt * (card.gone ? 5 : 12));
        put(card);
        if (card.gone && card.alpha < 0.03) { card.node.remove(); card.dead = true; }
        if (card.held || card.gone || Math.abs(card.vx) + Math.abs(card.vy) > 1 || Math.abs(card.tx - card.x) + Math.abs(card.ty - card.y) > 0.4 || card.alpha < 0.99 || Math.abs(card.turn) > 0.05) alive = true;
      }
      cards = cards.filter((card) => !card.dead);
      if (!cards.length) (box.hidden = true), stage.cards(false);
      else if (alive) frame = requestAnimationFrame(move);
    }
    const go = () => (frame ||= ((last = performance.now()), requestAnimationFrame(move)));
    const W = 196, H = 176;
    function lay() {
      const { left, right, bottom } = scene.home();
      const open = cards.filter((c) => !c.gone && !c.kept), kept = cards.filter((c) => c.kept);
      const perRow = Math.max(1, Math.min(innerWidth > 1500 ? 6 : 5, Math.floor((right - left - 60) / (W + 14)))), rows = Math.ceil(open.length / perRow);
      const middle = (left + right) / 2, top = Math.max(34, bottom * 0.4 - (rows * (H + 14)) / 2);
      open.forEach((card, i) => {
        if (card.held) return;
        const row = Math.floor(i / perRow), inRow = Math.min(perRow, open.length - row * perRow), place = (i % perRow) - (inRow - 1) / 2;
        card.tx = middle + place * (W + 14) - W / 2;
        card.ty = top + row * (H + 14) + place * place * 5;
      });
      kept.forEach((card, i) => card.held || ((card.tx = middle - W / 2 + (i - (kept.length - 1) / 2) * (W * 0.66)), (card.ty = bottom - H * 0.86)));
      hint.textContent = !cards.length ? "" : kept.length && !open.length ? "Jinn has it. Say “open this”, “move this to…”, “read this”" : `Press to see it large. Throw it away: not this one. Down onto Jinn: this one${more ? `. And ${more} more in the conversation` : ""}`;
      go();
    }
    function throwAway(card, vx = 900, vy = -300) {
      Object.assign(card, { gone: true, held: false, vx, vy });
      card.node.style.pointerEvents = "none";
      lay();
    }
    function keep(card) {
      card.kept = true;
      been({ kind: card.kind, file: card.name, at: (card.folder || "").split("/").slice(0, 2).join("/") });
      card.node.classList.add("kept");
      scene.pulse("tasks", true, 4);
      act(card, "keep");
      lay();
    }
    function hold(card) {
      let from = null, way = [];
      card.node.addEventListener("pointerdown", (event) => {
        if (event.button || event.target.closest("button")) return;
        from = [event.clientX - card.x, event.clientY - card.y, event.clientX, event.clientY];
        way = [[event.timeStamp, event.clientX, event.clientY]];
        card.held = true;
        card.tx = card.x, card.ty = card.y;
        card.node.style.zIndex = 5;
        card.node.setPointerCapture(event.pointerId);
        go();
      });
      card.node.addEventListener("pointermove", (event) => {
        if (!from) return;
        card.tx = event.clientX - from[0], card.ty = event.clientY - from[1];
        way.push([event.timeStamp, event.clientX, event.clientY]);
        way = way.filter((w) => event.timeStamp - w[0] < 90);
        page.classList.toggle("onorb", event.clientY > innerHeight - 118 && Math.abs(event.clientX - innerWidth / 2) < 330 && Math.hypot(event.clientX - from[2], event.clientY - from[3]) > 30);
      });
      const drop = (event) => {
        if (!from) return;
        const [first, end] = [way[0], way.at(-1)], dt = Math.max(16, end[0] - first[0]) / 1000;
        const vx = (end[1] - first[1]) / dt, vy = (end[2] - first[2]) / dt, far = Math.hypot(event.clientX - from[2], event.clientY - from[3]);
        const onOrb = page.classList.contains("onorb");
        from = null;
        card.held = false;
        card.node.style.zIndex = "";
        page.classList.remove("onorb");
        if (event.type === "pointercancel") return lay();
        if (far < 7) return void openCard_(card);
        if (Math.hypot(vx, vy) > 950) return throwAway(card, vx, vy);
        if (onOrb) return keep(card);
        if (card.kept) card.kept = false, card.node.classList.remove("kept"), act(card, "drop");
        lay();
      };
      card.node.addEventListener("pointerup", drop);
      card.node.addEventListener("pointercancel", drop);
      card.node.addEventListener("keydown", (event) => {
        if (event.target !== card.node) return;
        if (event.key === "Enter") openCard_(card);
        else if (event.key === "Delete") throwAway(card);
        else if (event.key === " ") event.preventDefault(), keep(card);
      });
    }
    /** One of the cards that lie here: it takes the place of the one before it. */
    const openCard_ = (card) => (card.kind !== "folder" && lenses.find((l) => l.card && !l.list && l.card.node.isConnected) || { open: (one) => openFile(one) }).open(card);
    function deal(list, wait = 0, title = "") {
      if (small()) return;
      for (const kind of panes.list.map((p) => p.kind)) if (["folder", "file"].includes(root(kind))) inside.put(kind); // they wait in the dock: the cards need the room
      clear(true);
      clearTimeout(timer);
      more = Math.max(0, list.length - 10);
      timer = setTimeout(() => {
        box.hidden = false;
        stage.cards(true);
        cards = list.slice(0, 10).map((one, i) => {
          const kind = forms.of(one.kind), [fx, fy] = stage.spotOf(one.folder || "");
          const node = h("article.card", { tabindex: "0", "aria-label": `${one.name}, in ${one.folder || "home"}`, "data-kind": kind },
            face(one),
            h("b", { dir: "auto" }, one.name), h("small", null, `${one.folder || "Home"}, ${one.size || one.when}`),
            h("nav", null, round("next", "Open", () => act(card, "open")), round("find", "Show it in its folder", () => act(card, "folder")), round("close", "Not this one|The file itself stays where it is", () => throwAway(card))));
          const card = { ...one, node, x: fx - W / 2, y: fy - H / 2, vx: 0, vy: 0, tx: 0, ty: 0, turn: 0, big: 0.12, alpha: 0, wait: i * 0.055 };
          node.style.opacity = 0;
          hold(card);
          return card;
        });
        box.replaceChildren(...cards.map((c) => c.node), hint);
        lay();
      }, wait * 1000);
    }
    // One of them large, to see whether it is the one: the picture, the pages, the words, the sound,
    // the film, the web page as it looks. Then: this one, smaller again, or not this one.
    /** The whole place of a file or folder, to read and to copy. A press copies all of it. */
    function wholePath(where) {
      if (!where) return null;
      const copy = () => navigator.clipboard.writeText(where).then(() => { box_path.classList.add("done"), (says.textContent = "Copied"), setTimeout(() => (box_path.classList.remove("done"), (says.textContent = "Copy path")), 1500); }).catch(() => note("It could not be copied.", true));
      const says = h("em", null, "Copy path"), box_path = h("button.path", { title: where, "aria-label": `Copy the path ${where}`, onclick: copy }, h("bdi", { dir: "ltr" }, where), says);
      return box_path;
    }
    const makeLens = (n) => {
      const kind_ = n ? `file${n + 1}` : "file", glass = h("section.glass.lens", { id: n ? `lens${n + 1}` : "lens", role: "dialog", hidden: "" });
      let card = null, from_ = null, zoom = 1, at = [0, 0], page_ = 1, held = null, view = null;
      const place = () => view && (view.style.transform = `translate3d(${at[0]}px, ${at[1]}px, 0) scale(${zoom})`);
      const larger = (by) => {
        if (!view) return void glass.style.setProperty("--words", (zoom = Math.max(0.8, Math.min(2.6, zoom * by))));
        zoom = Math.max(1, Math.min(8, zoom * by));
        if (zoom === 1) at = [0, 0];
        place();
      };
      async function fill() {
        const window_ = glass.querySelector(".window"), one = card, from = `/api/file?session=${session}&n=${one.n}&large=1`, kind = forms.of(one.kind);
        (zoom = 1), (at = [0, 0]), (view = null), glass.style.removeProperty("--words");
        const sign = () => { const c = h("canvas", { width: 520, height: 520 }); forms.draw(one.kind, c.getContext("2d"), 260, 260, 480, 1.3); window_.replaceChildren(c); };
        window_.dataset.kind = kind;
        sign();
        if (one.kind === "folder") {
          const { cards: list = [] } = await (await post("/api/file", { session, folder: one.folder ? `${one.folder}/${one.name}` : one.name })).json().catch(() => ({}));
          if (card === one && list.length) window_.replaceChildren(h(".list", null, ...list.slice(0, 60).map((f) => { const c = h("canvas", { width: 56, height: 56 }); forms.draw(f.kind, c.getContext("2d"), 28, 28, 52, 1.3); return h("span", null, c, h("b", { dir: "auto" }, f.name), h("small", null, f.size || f.when)); })));
        } else if (one.kind !== "folder" && kind === "video" || kind === "audio") {
          const player = h(kind, { controls: "", src: from, preload: "metadata" });
          player.onerror = () => card === one && window_.replaceChildren(h("p", null, "This one cannot be played here. Press Open."));
          if (kind === "audio") window_.append(player);
          else window_.replaceChildren(player);
        } else if (kind === "model3d") { // a thing in three dimensions goes to the workbench
          close(), shelves.forEach((s) => s.close());
          return void look("bench", { model: from, kind: one.kind, name: one.name.replace(/\.[^.]+$/, ""), credit: "Your own file" });
        } else if (kind === "html") (glass.dataset.page = one.made ? "own" : "his"), window_.replaceChildren(h("iframe", { src: from, sandbox: one.made ? "allow-scripts" : "", title: one.title || one.name })); // a page that Jinn made moves; a strange one is only looked at
        else if (one.face === "picture") {
          const img = h("img", { alt: one.name, draggable: "false" });
          img.onload = () => card === one && (window_.replaceChildren(img), (view = img));
          img.src = `${from}&page=${page_}`;
          const pages = glass.querySelector(".pages");
          pages.hidden = kind !== "pdf";
          if (kind === "pdf") { const total = +(await fetch(`${from}&count=1`).then((r) => r.text()).catch(() => 1)) || 1; one.pages = total; pages.querySelector("span").textContent = `Page ${page_} of ${total}`; pages.hidden = total < 2; }
        } else if (one.face === "text") {
          const text = await fetch(from).then((r) => (r.ok ? r.text() : "")).catch(() => "");
          if (card === one && text.trim()) window_.replaceChildren(/^(?:md|markdown)$/.test(one.kind) ? h(".written", { dir: "auto", tabindex: "0" }, ...written(text)) : h("pre", { dir: "auto", tabindex: "0" }, text));
        }
      }
      function open(one, list = null) {
        from_ = list;
        if (one.kind === "folder") return void openFolder(one.folder ? `${one.folder}/${one.name}` : one.name);
        scene.half = performance.now() + 600;
        if (card) card.seen = false;
        card = one, card.seen = true, page_ = 1;
        const turn = (by) => ((page_ = Math.max(1, Math.min(card.pages || 1, page_ + by))), fill());
        const { left, right, bottom } = scene.home(), box = spot(one);
        glass.setAttribute("aria-label", one.title || one.name);
        const site = /^html?$/.test(one.kind);
        glass.replaceChildren(
          h("header", null, h("b", { dir: "auto" }, one.title || one.name), h("small", null, `${one.folder || "Home"}, ${one.size || ""} ${one.when || ""}`), minus(kind_), round("close", "Smaller again|It goes back to the others", () => close())),
          wholePath(one.path),
          h(".window"),
          h("footer", null, h(".pages", { hidden: "" }, round("back", "Page before", () => turn(-1)), h("span"), round("next", "Next page", () => turn(1))),
            from_ ? pill("sec", "Back to the folder", () => close()) : one.node.isConnected && pill("sec", "Not this one", () => { const c = card; close(); throwAway(c); }), pill("sec", "Open", () => act(card, "open")), pill("pri", "This one", () => mine())),
          ...(from_ || one.node.isConnected && cards.length > 1 ? [round("back", "The one before", () => next(-1), "glass.side.before"), round("next", "The next one", () => next(1), "glass.side.after")] : []));
        glass.hidden = false;
        Object.assign(glass.style, { left: `${(left + right) / 2}px`, top: `${bottom * 0.47}px`, width: `${Math.min(right - left - 60, site ? 1420 : 980)}px`, height: `${Math.min(bottom * (site ? 0.9 : 0.86), site ? 1100 : 760)}px` });
        const to = glass.getBoundingClientRect();
        glass.wide = site;
        glass.animate([{ transform: `translate(-50%, -50%) translate(${box.x + box.width / 2 - to.x - to.width / 2}px, ${box.y + box.height / 2 - to.y - to.height / 2}px) scale(${box.width / to.width}, ${box.height / to.height})`, opacity: 0.3 }, { transform: "translate(-50%, -50%)", opacity: 1 }], { duration: 420, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" });
        box_.classList.add("behind");
        fill();
      }
      function close() {
        if (!card) return;
        const box = spot(card), to = glass.getBoundingClientRect(), leaving = glass.cloneNode(true);
        glass.querySelector("video, audio")?.pause();
        card.seen = false, card = null, view = null, glass.hidden = true;
        if (!lenses.some((l) => l.card)) box_.classList.remove("behind");
        leaving.removeAttribute("id"), leaving.className = "glass leaving", leaving.querySelector(".window")?.replaceChildren(), page.append(leaving);
        leaving.animate([{ transform: "translate(-50%, -50%)", opacity: 1 }, { transform: `translate(-50%, -50%) translate(${box.x + box.width / 2 - to.x - to.width / 2}px, ${box.y + box.height / 2 - to.y - to.height / 2}px) scale(${box.width / to.width}, ${box.height / to.height})`, opacity: 0 }], { duration: 260, easing: "ease-in" }).onfinish = () => leaving.remove();
      }
      const box_ = box;
      /** This is the one he wants: from now on “this file” means it. */
      function mine() {
        const c = card, whole = from_;
        close();
        if (!whole && c.node.isConnected) return keep(c);
        act(c, "keep").then((ok) => ok && note(`Jinn has ${c.name}. Say what to do with it.`));
        been({ kind: c.kind, file: c.name, at: (c.folder || "").split("/").slice(0, 2).join("/") });
      }
      glass.addEventListener("wheel", (event) => { if (!view) return; event.preventDefault(); larger(event.deltaY < 0 ? 1.14 : 1 / 1.14); }, { passive: false });
      glass.addEventListener("pointerdown", (event) => { if (view && event.target.closest(".window")) held = [event.clientX - at[0], event.clientY - at[1], event.clientX, event.timeStamp], glass.setPointerCapture(event.pointerId); });
      glass.addEventListener("pointermove", (event) => { if (held && zoom > 1) (at = [event.clientX - held[0], event.clientY - held[1]]), place(); });
      glass.addEventListener("pointerup", (event) => { if (held && zoom === 1 && Math.abs(event.clientX - held[2]) > 110) next(event.clientX < held[2] ? 1 : -1); held = null; });
      glass.addEventListener("dblclick", () => larger(zoom > 1 ? 0.01 : 2.4));
      function next(by) {
        const list = from_ || cards.filter((c) => !c.gone), i = list.indexOf(card), one = list[(i + by + list.length) % list.length];
        if (one && one !== card) open(one, from_);
      }
      addEventListener("keydown", (event) => {
        if (!card || /INPUT|TEXTAREA/.test(event.target.tagName) || lens.glass !== glass) return; // the keys are for the file in front
        const does = { Escape: close, ArrowRight: () => next(1), ArrowLeft: () => next(-1), Delete: () => { const c = card; if (from_) return next(1); next(1); if (card === c) close(); throwAway(c); }, "+": () => larger(1.25), "-": () => larger(0.8) }[event.key];
        if (does) event.preventDefault(), event.stopPropagation(), does();
      }, { capture: true });
      /** Both hands: larger, smaller, and along with them. */
      const two = (d) => { if (d.grow) larger(Math.exp(d.grow * 1.35)); if (view && zoom > 1) (at = [at[0] + d.x * innerWidth * 1.1, at[1] + d.y * innerHeight * 1.1]), place(); };
      return { kind: kind_, glass, open, close, next, two, larger, get card() { return card; }, act, keep: mine, get list() { return from_; }, not() { const c = card; next(1); if (from_) return; if (card === c) close(); throwAway(c); } };
    };
    /** Where a file lies on the screen: its card or its tile. One that was asked for by name comes out of the middle. */
    const spot = (one) => { const r = one.node?.isConnected && one.node.getBoundingClientRect(); return r && r.width ? r : { x: innerWidth / 2 - 40, y: innerHeight / 2 - 30, width: 80, height: 60 }; };
    const lenses = Array.from({ length: MANY }, (_, n) => makeLens(n));
    /** Of several, the one that he touched last. Whatever speaks of “the file” or “the folder” means that one. */
    const front = (all, on) => new Proxy({}, { get: (_, what) => { const open_ = all.filter(on), first = open_.length > 1 && panes.list.find((p) => open_.some((o) => o.kind === p.kind)); return ((first && open_.find((o) => o.kind === first.kind)) || open_[0] || all[0])[what]; } });
    const lens = front(lenses, (one) => one.card);
    // A folder of his, in Jinn's own way: the places at the side, the way at the top, and everything
    // in it with its real face. All of it large enough and far enough apart for a hand in the air.
    const makeShelf = (n) => {
      const kind_ = n ? `folder${n + 1}` : "folder", glass = h("section.glass.shelf", { id: n ? `shelf${n + 1}` : "shelf", "aria-label": "Folder", hidden: "" });
      const EMBLEM = [[/^download/i, "packed"], [/^document/i, "text"], [/^picture|^photo/i, "picture"], [/^music/i, "audio"], [/^video/i, "video"], [/^desktop/i, "app"], [/develop|project|code/i, "code"], [/book/i, "book"]];
      const sign = (kind, size) => { const c = h("canvas", { width: size * 1.5, height: size * 1.5, style: `width:${size}px;height:${size}px` }); forms.draw(kind, c.getContext("2d"), size * 0.75, size * 0.75, size * 1.4, 1.3); return c; };
      let path = "", told_full = "", items = [], past = [], how = recall("jinn.sort", "new"), looks = null, asked = 0;
      const files = () => items.filter((one) => one.kind !== "folder");
      const whole = (one) => (one.folder ? `${one.folder}/${one.name}` : one.name);
      async function open(to, { back = false } = {}) {
        const mine = ++asked;
        if (small()) setShape("full");
        if (!box.hidden) clearCards();
        // To another folder he sees the way: the glass opens, the light runs over the water from the one to the other.
        const top = to === "home" ? "" : to.split("/")[0], was = path.split("/")[0], began = performance.now(), trip = !STILL && Boolean(top) && top !== was && !small() && !panes.list.some((p) => p.kind !== kind_); // beside other windows it opens at once
        if (trip) {
          fold(was), stage.trip(was, top);
        } else stage.enter(top), stage.cards(true);
        const reply = await post("/api/file", { session, folder: to || "home" }).catch(() => null), told = await reply?.json().catch(() => null);
        if (trip && reply?.ok) await new Promise((go) => setTimeout(go, Math.max(0, TRIP - (performance.now() - began))));
        if (mine !== asked) return;
        glass.classList.remove("away"), glass.getAnimations().forEach((a) => a.id === "fold" && a.cancel());
        if (trip) stage.enter(top), stage.cards(true);
        if (!reply?.ok) return note(told?.error || "That folder could not be opened.", true), close();
        if (!glass.hidden && !back) past.push(path);
        if (glass.hidden) past = [];
        path = told.path, items = told.cards, told_full = told.full || "";
        been({ kind: "folder", file: "", at: path.split("/").slice(0, 2).join("/") });
        draw(told.places, trip && reply?.ok ? top : "");
      }
      const TRIP = 1420; // folding up, the way over the water, and the arrival (city.js draws them in the same time)
      /** The folder he leaves goes back into its house on the map: he sees what it was, and where the light sets out. */
      function fold(name) {
        if (glass.hidden) return;
        const r = glass.getBoundingClientRect(), began = performance.now(), one = glass.animate([{ transform: "translate(-50%, -50%)", opacity: 1 }, { transform: "translate(-50%, -50%)", opacity: 1 }], { duration: 9e6 });
        one.id = "fold";
        glass.style.pointerEvents = "none";
        const step = () => { // the map turns meanwhile, so the house is looked for again in every picture
          if (one.playState === "idle") return void (glass.style.pointerEvents = "");
          const k = Math.min(1, (performance.now() - began) / 400), e = k * k * (3 - 2 * k), [x, y] = city?.find(name) ? city.head(name) : [r.x + r.width / 2, r.y + r.height];
          one.effect.setKeyframes([{ transform: `translate(-50%, -50%) translate(${(x - r.x - r.width / 2) * e}px, ${(y - r.y - r.height / 2) * e}px) scale(${1 - 0.95 * e}, ${1 - 0.97 * e})`, opacity: k < 0.7 ? 1 : 1 - (k - 0.7) / 0.3, filter: `brightness(${1 + e * 1.6})` }, { opacity: 0 }].slice(0, 1).flatMap((f) => [f, f]));
          if (k < 1) requestAnimationFrame(step);
          else glass.classList.add("away"), (glass.style.pointerEvents = "");
        };
        step();
      }
      function draw(places, from = "") {
        const steps = path ? path.split("/") : [], first = glass.hidden;
        looks?.disconnect();
        looks = new IntersectionObserver((seen) => seen.forEach((one) => one.isIntersecting && (looks.unobserve(one.target), one.target.see?.())), { root: null, rootMargin: "120px" });
        const sorted = [...items].sort((a, b) => (b.kind === "folder") - (a.kind === "folder") || (how === "name" ? a.name.localeCompare(b.name) : how === "kind" ? a.kind.localeCompare(b.kind) || a.name.localeCompare(b.name) : 0));
        items = sorted;
        // Folders lie first, small and by themselves; the files after them under what they share: the day, the kind or the letter.
        const DAY = 864e5, today = new Date().setHours(0, 0, 0, 0), KINDS = { picture: "Pictures", video: "Films", audio: "Sound", pdf: "PDF", text: "Texts", table: "Tables", code: "Code", packed: "Packed", app: "Programs", html: "Web pages", slides: "Slides", book: "Books", model3d: "3D" };
        const under = (one) => {
          if (one.kind === "folder") return "Folders";
          if (how === "name") return (one.name[0] || "").toUpperCase().replace(/[^\p{L}]/u, "0–9");
          if (how === "kind") return KINDS[forms.of(one.kind)] || "Other files";
          const age = (today - new Date(one.when).setHours(0, 0, 0, 0)) / DAY;
          return age <= 0 ? "Today" : age <= 1 ? "Yesterday" : age < 7 ? "This week" : age < 31 ? "This month" : "Earlier";
        };
        const groups = new Map();
        for (const one of sorted) { const name = under(one); groups.has(name) || groups.set(name, []), groups.get(name).push(one); }
        const find = h("input", { type: "search", placeholder: "Find in this folder", "aria-label": "Find in this folder", oninput: () => { const word = find.value.trim().toLowerCase(); for (const one of items) one.node.hidden = Boolean(word) && !one.name.toLowerCase().includes(word); glass.querySelectorAll(".band").forEach((band) => (band.hidden = groups.get(band.dataset.of).every((one) => one.node.hidden))); } });
        let turn_ = 0;
        const grid = h(".grid", { role: "group", "aria-label": "What lies in this folder" }, ...[...groups].flatMap(([name, list]) => [h("h4.band", { "data-of": name }, h("span", { dir: "auto" }, name), h("small", null, list.length.toLocaleString("en"))), ...list.map((one) => (one.node = tile(one, turn_++)))]));
        const folders_ = items.filter((one) => one.kind === "folder").length, files_ = items.length - folders_, count_ = [folders_ && `${folders_.toLocaleString("en")} ${folders_ === 1 ? "folder" : "folders"}`, files_ && `${files_.toLocaleString("en")} ${files_ === 1 ? "file" : "files"}`].filter(Boolean).join(" and ");
        glass.replaceChildren(
          h("nav.places", { "aria-label": "Places" }, h("button.place", { "aria-pressed": String(!path), "aria-label": "Home", onclick: () => open("home") }, icon("home"), h("span", null, "Home")),
            ...places.map((p) => h("button.place", { "aria-pressed": String(steps[0] === p.name), "aria-label": `${p.name}${p.files ? `, ${p.files} files` : ""}`, onclick: () => open(p.name) }, sign(EMBLEM.find(([rule]) => rule.test(p.name))?.[1] || "folder", 30), h("span", { dir: "auto" }, p.name), h("small", null, p.files ? p.files.toLocaleString("en") : "")))),
          h(".inside", null,
            wholePath(told_full),
            h("header", null, round("back", "Back", goBack, "large"), h(".way", null, h("button", { onclick: () => open("home") }, "Home"), ...steps.map((step_, i) => h("button", { dir: "auto", "aria-current": i === steps.length - 1 ? "page" : undefined, onclick: () => i < steps.length - 1 && open(steps.slice(0, i + 1).join("/")) }, step_))),
              h(".sort", { role: "group", "aria-label": "Order" }, ...[["new", "Newest"], ["name", "Name"], ["kind", "Kind"]].map(([id, label]) => h("button", { "aria-pressed": String(how === id), onclick: () => (remember("jinn.sort", (how = id)), id === "new" ? open(path || "home", { back: true }) : draw(places)) }, label))), find,
              minus(kind_, "large"), round("close", "Close the folder", () => close(), "large")),
            items.length ? grid : h("p.empty", null, "Nothing lies in this folder yet."),
            h("footer", null, h("span", null, count_ ? `${count_}. Press one to open it.` : ""), pill("sec", "Open in the file manager", () => post("/api/file", { session, do: "outside", path: path || "home" }).catch(() => {})))));
        const deep = steps.length - (draw.deep ?? 0);
        draw.deep = steps.length;
        if (!first && !STILL) glass.querySelector(".grid")?.animate([{ opacity: 0, transform: `scale(${deep > 0 ? 0.93 : deep < 0 ? 1.06 : 1})` }, { opacity: 1, transform: "none" }], { duration: 300, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" }); // deeper comes from behind, back comes from before
        glass.hidden = false;
        box_place();
        if (from && city?.find(from)) { // the light has arrived: the folder opens out of its own house
          const r = glass.getBoundingClientRect(), [x, y] = city.head(from);
          glass.animate([{ opacity: 0.2, transform: `translate(-50%, -50%) translate(${x - r.x - r.width / 2}px, ${y - r.y - r.height / 2}px) scale(0.05, 0.03)`, filter: "brightness(2.4)" }, { opacity: 1, offset: 0.35 }, { opacity: 1, transform: "translate(-50%, -50%)", filter: "brightness(1)" }], { duration: 560, easing: "cubic-bezier(0.18, 0.86, 0.22, 1)" });
        } else if (first) glass.animate([{ opacity: 0, transform: "translate(-50%, -47%) scale(0.94)" }, { opacity: 1, transform: "translate(-50%, -50%)" }], { duration: 380, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" });
      }
      function box_place() {
        const { left, right, bottom } = scene.home(), wide = Math.min(right - left - 48, 1320), to = { x: (left + right) / 2 - wide / 2, y: bottom * 0.5 - (bottom - 44) / 2, w: wide, h: bottom - 44 };
        const put = () => Object.assign(glass.style, { left: `${(left + right) / 2}px`, top: `${bottom * 0.5}px`, width: `${wide}px`, height: `${bottom - 44}px` });
        if (STILL || glass.hidden || !page.classList.contains("gliding")) return put();
        // The conversation went or came: the folder takes the new room. Its size is changed once, not in every frame; the
        // eye sees the edge run out to the new place while every file walks to where it now lies.
        const old = glass.getBoundingClientRect(), mine = (glide.n = (glide.n || 0) + 1), EASE = "cubic-bezier(0.22, 0.9, 0.24, 1)";
        const parts = () => [glass.querySelector(".places"), ...glass.querySelectorAll(".inside > :not(.grid), .band, .tile")].filter(Boolean);
        const walk = (ms) => {
          const seen = parts().map((n) => [n, n.getBoundingClientRect()]).filter(([, r]) => r.bottom > -40 && r.top < innerHeight + 40).slice(0, 140);
          put();
          for (const [n, r] of seen) { const q = n.getBoundingClientRect(), dx = r.x - q.x, dy = r.y - q.y; if (Math.abs(dx) + Math.abs(dy) > 1) n.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }], { duration: ms, easing: EASE }); }
        };
        const cut = (a, b) => `inset(${Math.max(0, a.y - b.y)}px ${Math.max(0, b.x + b.w - a.x - a.w)}px ${Math.max(0, b.y + b.h - a.y - a.h)}px ${Math.max(0, a.x - b.x)}px round 20px)`;
        const from = { x: old.x, y: old.y, w: old.width, h: old.height };
        if (to.w >= from.w) walk(560), glass.animate([{ clipPath: cut(from, to) }, { clipPath: "inset(0px 0px 0px 0px round 20px)" }], { duration: 560, easing: EASE });
        else glass.animate([{ clipPath: "inset(0px 0px 0px 0px round 20px)" }, { clipPath: cut(to, from) }], { duration: 300, easing: EASE }).onfinish = () => mine === glide.n && walk(360);
      }
      const glide = {};
      function tile(one, i) {
        const kind = forms.of(one.kind), look = h(".look", null, sign(one.kind, one.kind === "folder" ? 46 : 84));
        if (one.kind !== "folder") look.append(h("em", null, one.kind.slice(0, 5)));
        const node = h(`button.tile${one.kind === "folder" ? ".fold" : ""}`, { "data-kind": kind, "aria-label": one.name, style: `--i:${Math.min(i, 26)}`, onclick: () => (one.kind === "folder" ? open(whole(one)) : openFile(one, files())) }, look, h("b", { dir: "auto" }, one.name), h("small", null, one.kind === "folder" ? "Folder" : `${one.size}, ${one.when}`));
        if (one.face === "picture") (node.see = () => { const img = h("img", { alt: "", draggable: "false", decoding: "async" }); img.onload = () => (look.append(img), look.classList.add("real")); img.src = `/api/file?session=${session}&n=${one.n}`; }), looks.observe(node);
        return node;
      }
      function goBack() {
        if (past.length) return open(past.pop() || "home", { back: true });
        if (path) return open(path.split("/").slice(0, -1).join("/") || "home", { back: true });
        close();
      }
      function close() {
        asked++;
        if (glass.hidden) return;
        looks?.disconnect();
        glass.hidden = true, glass.replaceChildren(), items = [], past = [], path = "";
        if (!shelves.some((s) => s.on)) stage.cards(false);
      }
      addEventListener("resize", () => {
        glass.hidden || box_place();
        if (!n) for (const lens of lenses) if (!lens.glass.hidden) { const { left, right, bottom } = scene.home(), site = lens.glass.wide; Object.assign(lens.glass.style, { left: `${(left + right) / 2}px`, top: `${bottom * 0.47}px`, width: `${Math.min(right - left - 60, site ? 1420 : 980)}px`, height: `${Math.min(bottom * (site ? 0.9 : 0.86), site ? 1100 : 760)}px` }); }
      });
      addEventListener("keydown", (event) => { if (!glass.hidden && !lens.card && shelf.glass === glass && event.key === "Escape") event.stopPropagation(), goBack(); }, { capture: true });
      return { kind: kind_, glass, open, close, back: goBack, files, get path() { return path; }, get on() { return !glass.hidden; }, get items() { return items; } };
    };
    const shelves = Array.from({ length: MANY }, (_, n) => makeShelf(n)), shelf = front(shelves, (one) => one.on);
    /** A folder that he asks for stands beside the others. One that is open already comes forward, one inside the folder in front opens there. */
    async function openFolder(to, but = []) {
      const want = to === "home" ? "" : to.replace(/^\/+|\/+$/g, ""), there = shelves.find((s) => s.on && s.path === want);
      if (there) return await there.open(to, { back: true }), panes.act("front", there.kind), there.kind;
      const waits = inside.kept.findLast((k) => root(k.kind) === "folder" && k.place === (want || "home"));
      if (waits) return inside.up(waits), waits.kind;
      const now = !but.length && shelves.find((s) => s.on && s.path && want.startsWith(`${s.path}/`) && s.kind === panes.front);
      const one = now || shelves[nth(inside.room("folder"))];
      return await one.open(to), one.kind;
    }
    /** A file out of a folder takes the place of the last one from there; one asked for by name stands beside the others. */
    async function openFile(one, list = null, beside = !list) {
      if (one.kind === "folder") return openFolder(one.folder ? `${one.folder}/${one.name}` : one.name);
      const same = lenses.find((l) => l.card && l.card.name === one.name && (l.card.folder || "") === (one.folder || ""));
      if (same) return panes.act("front", same.kind), same.kind;
      const waits = inside.kept.findLast((k) => root(k.kind) === "file" && k.place === [one.folder, one.name].filter(Boolean).join("/"));
      if (waits && beside) return inside.up(waits), waits.kind;
      if (waits) inside.drop(waits);
      const to = (!beside && lenses.find((l) => l.card && l.list)) || lenses[nth(inside.room("file"))];
      return to.open(one.node ? one : { ...one, node: document.createElement("i") }, list), to.kind;
    }
    const clearCards = () => { cards.forEach((c) => c.node.remove()), (cards = []), (box.hidden = true); };
    /** What he says about the cards that lie before him, answered at once, without a model. */
    const COUNT = [["first", "one", "প্রথম", "১ম"], ["second", "two", "দ্বিতীয়", "দুই নম্বর", "২য়"], ["third", "three", "তৃতীয়", "তিন নম্বর"], ["fourth", "four", "চতুর্থ", "চার নম্বর"], ["fifth", "five", "পঞ্চম", "পাঁচ নম্বর"], ["sixth", "six", "ষষ্ঠ"], ["seventh", "সপ্তম"], ["eighth", "অষ্টম"], ["ninth", "নবম"], ["tenth", "দশম"]].map((words) => words.map((w) => w.normalize("NFC")));
    function hear(text) {
      const said = text.normalize("NFC").toLowerCase().replace(/[.,!?।]/g, "").trim();
      const lie = shelf.on ? shelf.items : cards.filter((c) => !c.gone);
      if (said.split(/\s+/).length > 8 || !lie.length && !shelf.on || inside.means(said)) return false;
      if (shelf.on && !lens.card) {
        if (/^(?:go )?back$|^go up$|আগেরটায়|পেছনে যাও|পিছনে যাও|ফিরে যাও/.test(said)) return shelf.back(), true;
        if (/^close(?: (?:it|this|the folder|folder))?$|বন্ধ কর/.test(said)) return shelf.close(), true;
        const named = lie.find((one) => { const name = one.name.toLowerCase().replace(/\.[a-z0-9]{1,5}$/, "").replace(/[-_.]+/g, " "); return name.length > 2 && said.includes(name); });
        if (named && /open|show|big|large|see|খোলো|খুলো|দেখাও|বড়|যাও/.test(said)) return named.node.click(), true;
      }
      const which = COUNT.findIndex((words) => words.some((w) => new RegExp(`(?:^| )${w}`, "u").test(said))), one = which >= 0 ? lie[which] : /\blast\b|শেষ/.test(said) ? lie.at(-1) : null, on = one || lens.card;
      const does = [
        [/not (?:this|that|it)|wrong (?:one|file)|এটা না|এইটা না|ওটা না|লাগবে না|বাদ দাও|সরাও|সরিয়ে দাও/, () => (one && one !== lens.card && !shelf.on ? throwAway(one) : lens.card ? lens.not() : lie.length === 1 && throwAway(lie[0]), Boolean(on || lie.length === 1))],
        [/^(?:make (?:it|this) )?small(?:er)?(?: again)?$|zoom out|ছোট কর/, () => lens.card && (lens.close(), true)],
        [/zoom in|^(?:even )?(?:bigger|larger)$|আরও? বড়|আরো বড়/, () => (lens.card ? lens.larger(1.5) : on ? openFile(on) : lie.length === 1 && openFile(lie[0]), Boolean(on || lie.length === 1))],
        [/this (?:is it|one)$|that(?:'s| is) (?:it|the one)|^(?:yes )?this one|এটাই|এইটাই|এটা লাগবে|এইটা লাগবে/, () => on && (on === lens.card ? lens.keep() : shelf.on ? act(on, "keep") : keep(on), true)],
        [/(?:show|make|see|look at).*(?:big|large)|enlarge|বড় কর|বড় করে/, () => (one ? openFile(one, shelf.on ? shelf.files() : null) : lens.card ? lens.larger(1.5) : lie[0] && openFile(lie[0], shelf.on ? shelf.files() : null), true)],
        [/^(?:show (?:me )?)?(?:the )?next(?: one| file)?$|^পরেরটা/, () => lens.card && (lens.next(1), true)],
        [/^(?:show (?:me )?)?(?:the )?(?:previous|last)(?: one| file)?$|^আগেরটা/, () => lens.card && (lens.next(-1), true)],
        [/^show (?:me )?(?:the )?\w+(?: one| file)?$|দেখাও$/, () => one && (openFile(one, shelf.on ? shelf.files() : null), true)],
        [/^open (?:it|this|that|the \w+(?: one| file)?)$|খোলো$|খুলে দাও$/, () => on && (act(on, "open"), true)],
      ].find(([rule]) => rule.test(said));
      return does ? Boolean(does[1]()) : false;
    }
    function clear(more_ = false) {
      lenses.forEach((l) => l.close());
      shelves.forEach((s) => s.close());
      clearTimeout(timer);
      cards.forEach((c) => c.node.remove());
      cards = [];
      hint.textContent = "";
      if (!box.hidden && !more_) stage.cards(false);
      box.hidden = true;
    }
    // His space: the open windows as cards at the top; the folders themselves are drawn on the stage.
    function space(on) {
      const row = $("windows");
      row.hidden = !on;
      if (!on) return;
      fetch("/api/space").then((r) => r.json()).then(({ windows }) => row.replaceChildren(...windows.map((w) => h("button.win", { "data-tip": `${w.title}|${w.small ? "Hidden. Press to bring it here" : "Press to bring it to the front"}`, onclick: () => post("/api/space", { window: w.id }) }, h("i", null, w.program.slice(0, 1)), h("span", null, w.program), h("small", null, w.title))))).catch(() => {});
    }
    return {
      deal, clear, space, hear, shelf, lens, shelves, lenses, openFolder, openFile,
      get alone() { return cards.length === 1; },
      /** One file, opened large in front of him inside Jinn: a report, a picture, a page. */
      show(card) {
        if (small()) setShape("full");
        if (cards.length) clearCards();
        stage.cards(true), openFile(card);
      },
      /** An open hand thrown to one side: every card that was not kept flies that way. */
      sweep(by) {
        if (lens.card) return lens.next(by > 0 ? -1 : 1); // one lies large: the next one comes
        cards.filter((c) => !c.kept).forEach((card, i) => setTimeout(() => throwAway(card, by * (1500 + i * 90), -200 + i * 40), i * 28));
      },
      get any() { return cards.length > 0 || shelf.on; },
      build() {
        page.insertBefore(box, $("corner")), [...shelves, ...lenses].forEach((one) => page.insertBefore(one.glass, $("corner")));
        scene.layers.push(() => { // a thread of light from every card to the house it comes from
          if (box.hidden || !city) return;
          for (const c of cards) {
            if (c.gone || c.wait > 0 || !c.folder || !city.find(c.folder)) continue;
            const to = city.head(c.folder), x = c.x + W / 2, y = c.y + H, a = 0.5 * c.alpha * (c.held ? 1.6 : 1);
            if (to[2]) window.jinn.paint.fade([x, y], [x, y + 16], "#7cd8ff", 1.2, a, a), window.jinn.paint.fade([x, y + 16], to, "#7cd8ff", 1.2, a, a * 0.5, "#4fe6a0"), window.jinn.paint.node(to[0], to[1], 2.6, "#4fe6a0", a);
          }
        });
        const watch = new MutationObserver(() => cards.length && setTimeout(lay, 350));
        watch.observe(page, { attributes: true, attributeFilter: ["class", "data-shape", "data-dock"] });
        addEventListener("resize", () => cards.length && lay());
        // While something lies here that can be thrown, a throw of the hand is meant for this room alone.
        let told = false;
        setInterval(() => {
          // Jinn fills the screen: then every sign is for what lies in Jinn. Until 28 Dec 2026 the pictures were forgotten here, and a throw changed the window instead.
          const mine = following && document.hasFocus() && !small() && !rooms.web.on;
          if (mine !== told) post("/api/hands", { page: (told = mine) }).catch(() => {});
        }, 400);
        document.addEventListener("click", async (event) => { // a folder in his space is pressed: it opens out
          if (event.target !== page || small()) return;
          const name = stage.now === "space" && !page.dataset.dragged && stage.folderAt(event.clientX, event.clientY);
          if (name) {
            openFolder(name);
          } else if (cards.length && !page.dataset.dragged) clear();
          const model = !page.dataset.dragged && stage.modelAt(event.clientX, event.clientY);
          if (model) showModel(model);
          else if (stage.now === "mind" && !page.dataset.dragged) {
            const at = stage.noteAt(event.clientX, event.clientY);
            if (at === null || stage.mindEye.big < 1.5) stage.fly(event.clientX, event.clientY); // first closer, then the single note
            else note(await (await fetch(`/api/note?n=${at}`)).json().then((n) => n.text).catch(() => ""));
          }
        });
      },
    };
  })();

  // ── The bar ───────────────────────────────────────────────────────────
  function fit() {
    field.style.height = "26px";
    const whole = field.scrollHeight, most = small() ? 132 : 240;
    field.style.height = `${Math.min(whole, most)}px`;
    field.classList.toggle("more", whole > most + 4), field.form.classList.toggle("tall", whole > 60);
  }
  /** What goes on, in words, for how long, and whether anything still comes. */
  function told() {
    const secs = run?.since && !run.answered ? Math.floor((performance.now() - run.since) / 1000) : 0, still = scene.asks || page.dataset.orb === "speak" ? 0 : Math.floor(wakeMini.quiet());
    if (still >= 25) return `Nothing has come for ${still} s. Stop, or wait`;
    if (still >= 8) return `Waiting: ${label.toLowerCase()}, ${secs} s`;
    const doing = window.jinn.doing;
    if (doing.words && page.dataset.orb !== "speak") return `${doing.words}… ${secs > 0 ? doing.time : ""}`.trim();
    return label + (/[?.]$/.test(label) ? "" : "…") + (secs > 0 ? ` ${secs} s` : "");
  }
  function refresh() {
    rooms.web.cover(Boolean(sheetKind) || tray.open || lifted); // a question or a page of the settings lies over the web for a moment
    const typed = Boolean(field.value.trim());
    const ready = Boolean(talk?.ready);
    const open = Boolean(sheetKind) || shown.has || (small() && showing);
    page.classList.toggle("open", open);
    page.classList.toggle("dot", dot && small() && !open && !openCard && !dictation.on); // to ask something or show an answer it opens by itself
    // Where windows stand, or the workbench with its shelf, the line of what Jinn does is written in the bar itself: over them it would lie on his things.
    const crowded = stage.now === "bench" || [...document.querySelectorAll(".pane")].some((n) => !n.hidden && n.offsetWidth);
    page.classList.toggle("crowded", crowded);
    page.classList.toggle("wide", typed || Boolean(run) || Boolean(talk));
    page.classList.toggle("heard", Boolean(talk?.words) || Boolean(talk && run));
    if (small()) chat.hidden = !showing || (sheetKind && sheetKind !== "note");
    else if ($("found").hidden) chat.hidden = false;
    field.hidden = Boolean(talk);
    field.placeholder = run && (small() || crowded) ? told() : !connected ? "Jinn is starting…" : room.hinted && !typed ? room.hinted : "Ask Jinn…";
    $("wave").hidden = !talk;
    $("words").hidden = !talk || !(talk.words || run || !ready);
    const since = run && !run.answered && run.since ? (performance.now() - run.since) / 1000 : 0; // he sees that it works, and for how long
    $("words").textContent = !ready ? "Allow the microphone…" : since > 0.9 ? told() : talk?.words || label;
    $("words").classList.toggle("busy", since > 0.9);
    $("mark").hidden = !run || page.dataset.orb === "speak";
    $("clip").hidden = Boolean(run) || small() && Boolean(talk);
    $("gear").hidden = Boolean(talk) || Boolean(run) || typed;
    $("fold").hidden = !small() || !showing || Boolean(sheetKind) || Boolean(run) || Boolean(talk);
    $("mic").hidden = Boolean(talk || run) || typed;
    $("write").hidden = Boolean(talk || run) || small() && typed && !dictation.on;
    $("write").classList.toggle("on", dictation.on), $("write").classList.toggle("hears", dictation.hearing), $("write").classList.toggle("reads", dictation.reading), $("write").setAttribute("aria-pressed", String(dictation.on));
    $("send").hidden = Boolean(talk || (run && !typed)) || !typed;
    $("stop").hidden = !run;
    $("end").hidden = !talk;
    if ($("grasp")) tellSense("grasp", "hand", following, "Hand control|Work with your hand in front of the camera. No picture is kept or sent");
    trayNow();
    tellRegion();
  }

  // ── Terminal: commands he types himself, run for real ─────────────────
  const terminal = { run: null, history: [], at: 0, show: () => {} };
  function buildTerminal() {
    const output = $("output");
    const input = $("command-line");
    const prompt = $("where");
    const run = (text) => !terminal.run && (terminal.history.push(text), (terminal.at = terminal.history.length), execute(text));
    const paper_ = window.jinn.makeTerminal({ h, icon, output, prompt, input, run });
    const execute = async (command) => {
      if (/^(?:clear|cls)$/.test(command)) return paper_.empty();
      const mine = (terminal.run = new AbortController()), block = paper_.block("you", command, prompt.textContent.replace(/ ?[$❯]$/, "") || "~");
      let code = null;
      try {
        const response = await post("/api/terminal", { text: command, session }, mine.signal);
        if (!response.ok) throw await failure(response);
        for await (const event of events(response)) {
          if (event.type === "out") block.write(event.text);
          else (prompt.textContent = event.folder), (code = event.code || 0);
        }
        block.end(code ?? 1, code === null ? "stopped" : "");
      } catch (error) {
        if (!mine.signal.aborted) block.write(`${error.message}\n`);
        block.end(1, mine.signal.aborted ? "stopped by you" : "did not run");
      }
      terminal.run = null;
    };
    /** A command that Jinn ran, where he can see it. */
    terminal.show = (command, text) => {
      if (!small() && $("terminal").hidden) ($("terminal").hidden = false);
      const block = paper_.block("jinn", command, prompt.textContent.replace(/ ?[$❯]$/, "") || "~");
      block.write(`${text}\n`), block.end(0, "done");
      refresh();
    };
    $("shell").addEventListener("submit", (event) => {
      event.preventDefault();
      const command = input.value.trim();
      if (!command || terminal.run) return;
      input.value = "", paper_.paint();
      run(command);
    });
    input.addEventListener("keydown", (event) => {
      if (event.ctrlKey && event.key === "c" && terminal.run) terminal.run.abort();
      const step = { ArrowUp: -1, ArrowDown: 1 }[event.key];
      if (!step) return;
      event.preventDefault();
      terminal.at = Math.max(0, Math.min(terminal.history.length, terminal.at + step));
      input.value = terminal.history[terminal.at] || "";
      paper_.paint();
    });
  }
  const showTerminal = () => {
    $("terminal").hidden = !$("terminal").hidden;
    if (!$("terminal").hidden) $("command-line").focus();
    refresh();
  };
  // ── Putting it together ───────────────────────────────────────────────
  function build() {
    const put = (id, name, title, onclick, kind) => {
      const node = round(name, title, onclick, kind);
      node.id = id;
      $("command").append(node);
    };
    const sense = (id, name, word, onclick) => {
      const node = h("button.knot.sense", { "data-tip": "", onclick, "aria-pressed": "false" }, icon(name), h("span", null, word), h("em"));
      node.id = id;
      $("side").append(node);
      return node;
    };
    sense("eye", "eyeoff", "Eyes", async () => {
      const on = $("eye").getAttribute("aria-pressed") !== "true";
      if (!(await setting("eyes", on))) return;
      showEyes(on);
      note(on ? "Eyes on. Jinn sees the window you work in. Ask “what is this?” or “explain this”." : "Eyes off. Jinn does not look at your screen.");
    });
    showEyes(false);
    sense("grasp", "hand", "Hands", () => useHands(!following));
    tellSense("grasp", "hand", false, "Hand control|Work with your hand in front of the camera. No picture is kept or sent");
    $("side").append(h("button", { id: "clock", type: "button", "aria-label": "Time and calendar", "aria-expanded": "false", onclick: () => almanac.toggle() }));
    compass();
    tick();
    put("gear", "gear", "Settings", () => (sheetKind === "settings" ? closeSheet() : go("main")));
    put("fold", "close", "Close the answer", () => unfold(false));
    put("clip", "picture", "Give Jinn a picture|Or paste a screenshot with Ctrl+V, or drop it here", () => shown.pick());
    $("command").before(shown.box), page.append(shown.choose);
    put("mic", "mic", "Talk with Jinn|Then just speak. Nothing more to press", () => startTalk(), "mic");
    put("write", "dictate", "Write what I say|Speak, look it over, change it, then send", () => dictate(), "write");
    put("send", "send", "Send|Enter", submit, "white");
    put("stop", "stop", "Stop|Esc", stop, "white.square");
    put("end", "close", "End the talk|Esc", () => stopTalk());
    // Every view lies in the tray (tray.js), and the same word opens it when he says it.
    $("corner").append(tray.key), page.insertBefore(tray.panel, $("corner"));
    const corner = tray.add;
    // The conversation and the small bar are used all day, so they stand beside the tray, one press away.
    const aside = (id, sign, word, title, onclick) => h(`button.near`, { id, "aria-label": word, "data-tip": title, onclick }, icon(sign), h("span", null, word));
    $("corner").append(h(".pair", null, aside("near-talk", "talk", "Talk", "Conversation|Everything that was said", () => converse(!page.classList.contains("talking"))),
      inWindow && aside("near-small", "small", "Small", "Small bar|Lies over your other programs", () => setShape("small"))));
    corner("talk", "Desk", "Desk|All chats, and every place of Jinn beside them. Say “open the desk”", () => (room.on ? room.leave() : room.enter()), "desk");
    corner("space", "Space", "Your space|Folders and open windows. Say “show my space”", () => look("space"), "space");
    corner("mind", "Mind", "Jinn’s mind|What it knows, and who teaches whom. Say “show your mind”", () => look("mind"), "mind");
    corner("plans", "Plans", "Your plans|Timers, alarms, reminders and tasks, each kind in its own place. Say “show my tasks”", () => look("plans"), "plans");
    corner("bench", "Bench", "Workbench|Any thing in 3D, taken apart with your hands. Say “draw a 3D car”", () => look("bench"), "bench");
    corner("globe", "Web", "The web|Inside Jinn. Say “open the web” or “search for …”", () => (rooms.web.on ? rooms.web.close() : rooms.web.open()), "web");
    corner("report", "Report", "What Jinn has learned|Day by day, with the marks of every exam", () => showReport(), "report"); // the page of today
    corner("book", "Manual", "Manual|How everything is used and tested", showManual, "manual");
    corner("find", "Research", "Research|Say “research …” with a question", () => send("Show my research"), "research");
    corner("branch", "Trees", "Trees|Subjects, books and thoughts as branches. Say “make a tree of physics”", () => (rooms.tree.on ? rooms.tree.close() : send("Show my trees")), "trees");
    corner("pen", "Edith", "Edith|The coding agent. Say “Edith, fix … in my project …” or “add … to my project …”", () => (rooms.coder.on ? rooms.coder.close() : rooms.coder.open()), "code");
    corner("lamp", "LU", "LU|The agent that works alone in the background, also at a set hour. Say “LU, …”", () => (rooms.lu.on ? rooms.lu.close() : rooms.lu.open()), "lu");
    corner("pulse", "Log", "Log|What was done, learned and went wrong. It writes itself", () => send("Open your log"), "log");
    corner("terminal", "Terminal", "Terminal|Type commands yourself", showTerminal, "terminal");
    const waysIn = () => {
      const { tongue } = window.jinn, kind = (en, bn) => tongue.of(en, bn), say = (text) => () => send(text);
      return [
        ...[["talk", "Desk", "chats window ডেস্ক চ্যাট", () => room.enter()], ["learn", "Learn", "teach lesson course শেখা পাঠ", () => room.go("learn")], ["space", "Space", "map folders স্পেস ম্যাপ", () => look("space")], ["plans", "Plans", "tasks reminders timers alarms to do পরিকল্পনা কাজ টাইমার অ্যালার্ম", () => look("plans")], ["mind", "Mind", "brain memory মাইন্ড ব্রেইন", () => look("mind")], ["pen", "Edith", "code project work এডিথ কোড", () => rooms.coder.open()], ["globe", "Web", "browser internet ওয়েব ব্রাউজার", () => rooms.web.open()], ["report", "Report", "learned রিপোর্ট", () => showReport()], ["bench", "Bench", "3d model বেঞ্চ মডেল", () => look("bench")], ["lamp", "LU", "agent এজেন্ট", () => rooms.lu.open()], ["find", "Research", "রিসার্চ", say("Show my research")], ["branch", "Trees", "mind map ট্রি গাছ", say("Show my trees")], ["book", "Manual", "help ম্যানুয়াল সাহায্য", showManual], ["pulse", "Log", "লগ", say("Open your log")], ["terminal", "Terminal", "command টার্মিনাল", showTerminal], ["talk", "Conversation", "chat কথাবার্তা চ্যাট", () => converse(true)], ["folder", "Harbour", "dock windows ঘাট", () => inside.arrange("harbour")]].map(([sign, name, more, go_], i) => ({ sign, name, more, kind: kind("Room", "ঘর"), go: go_, first: i < 6 })),
        ...FIND.map(([page_, title, more]) => ({ sign: "gear", name: title, more, kind: kind("Setting", "সেটিং"), go: () => go(page_) })),
        ...(window.jinn.city?.tops || []).map((f) => ({ sign: "folder", name: f.name, his: true, more: "", kind: kind("Folder", "ফোল্ডার"), go: () => board.openFolder(f.name) })),
        ...room.chats(),
        ...inside.open().map((o) => ({ sign: "small", name: o.name, his: true, more: "", kind: kind("Open now", "এখন খোলা"), go: () => inside.arrange("front", o.kind) })),
        ...inside.kept.map((o) => ({ sign: "small", name: o.name, his: true, more: "", kind: kind("In the Harbour", "ঘাটে"), go: () => inside.up(o) })),
      ];
    };
    window.jinn.palette = window.jinn.makePalette({ h, icon, small, sources: waysIn, ask: (text) => send(text) });
    $("terminal").querySelector("header").append(minus("terminal"), round("close", "Close", showTerminal));
    const search = h("input.find", { placeholder: "Search everything that was said", "aria-label": "Search the conversation", hidden: "" });
    search.oninput = () => find(search.value).catch(() => {});
    $("talk").querySelector("header").after(search);
    $("talk").querySelector("header").append(
      round("find", "Search", () => {
        search.hidden = !search.hidden;
        if (search.hidden) find((search.value = ""));
        else search.focus();
      }),
      round("close", "Hide the conversation", () => converse(false)),
    );
    // The ball can be taken with the mouse, or with a pinched hand: turned, and made larger or smaller.
    let grip = null;
    document.addEventListener("pointerdown", (event) => {
      const free = event.target === page || event.target === document.documentElement, home = !stage.now && !small() && !scene.inside(event.clientX, event.clientY);
      if (free && (stage.now === "mind" || stage.now === "space" || home) && event.button < 3) {
        const slides = stage.now === "space" && (event.button || event.shiftKey);
        grip = [event.clientX, event.clientY, slides ? { turn: (x, y, on = true) => on && window.jinn.city?.slide(x, y) } : stage, 0, home];
        return page.classList.add("grip");
      }
      if (small() || event.button || (event.target !== page && event.target !== document.documentElement) || !scene.inside(event.clientX, event.clientY)) return;
      grip = [event.clientX, event.clientY, scene, 0];
      page.classList.add("grip");
    });
    document.addEventListener("pointermove", (event) => {
      if (!grip) return void (page.style.cursor = !small() && event.target === page && scene.inside(event.clientX, event.clientY) ? "grab" : "");
      const [x, y, what, far, home] = grip, way = far + Math.hypot(event.clientX - x, event.clientY - y);
      if (home && way > 26 && !stage.now) look("space"); // he takes hold of the room: it opens, and he walks round in it
      what.turn(event.clientX - x, event.clientY - y);
      grip = [event.clientX, event.clientY, what, way, home];
    });
    for (const kind of ["pointerup", "pointercancel"]) document.addEventListener(kind, () => {
      if (!grip) return;
      grip[2].turn(0, 0, false);
      page.dataset.dragged = grip[3] > 6 ? "1" : "";
      grip = null;
      page.classList.remove("grip");
    });
    document.addEventListener("contextmenu", (event) => stage.now === "space" && event.target === page && event.preventDefault());
    document.addEventListener("dblclick", (event) => stage.now === "space" && event.target === page && !stage.folderAt(event.clientX, event.clientY) && window.jinn.city?.whole());
    document.addEventListener("wheel", (event) => {
      if ((stage.now === "mind" || stage.now === "space") && event.target === page) return event.preventDefault(), stage.closer(Math.exp(-Math.sign(event.deltaY) * 0.12));
      if (small() || event.target !== page || !scene.inside(event.clientX, event.clientY)) return;
      event.preventDefault();
      scene.zoom(Math.exp(-Math.sign(event.deltaY) * 0.08));
    }, { passive: false });
    const orb = $("mini");
    let down = null;
    orb.onpointerdown = (event) => (down = event);
    orb.onpointermove = (event) => {
      if (!down || !small() || Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY) < 5) return;
      down = null;
      tellWindow("drag"), post("/api/bar", { region, screen: [screen.width, screen.height] }).catch(() => {}); // where he lets go of it, it settles at the nearest edge
    };
    orb.oncontextmenu = (event) => small() && (event.preventDefault(), window.jinn.dot(!dot));
    orb.onclick = () => {
      if (!down) return; // it was moved, not pressed
      down = null;
      if (page.classList.contains("dot")) return window.jinn.dot(false);
      if (small()) return setShape("full");
      if (rooms.web.on || rooms.gallery.on || rooms.tree.on || rooms.coder.on || rooms.lu.on) return void goHome();
      if (stage.now || board.any) { // out of whatever is open, back to him
        if (stage.now) look(stage.now);
        board.clear();
        return void stage.aside(false);
      }
      sound(stage.aside() ? "no" : "yes");
    };
    $("command").addEventListener("submit", (event) => {
      event.preventDefault();
      submit();
    });
    field.addEventListener("input", () => (fit(), refresh()));
    field.addEventListener("keydown", (event) => {
      if (event.key !== "Enter" || event.shiftKey || event.isComposing) return;
      event.preventDefault();
      submit();
      refresh();
    });
    bar.addEventListener("pointerdown", (event) => sheetKind === "note" && !sheet.contains(event.target) && closeSheet());
    document.addEventListener("pointerdown", (event) => sheetKind === "settings" && !bar.contains(event.target) && !sheet.contains(event.target) && closeSheet());
    document.addEventListener("keydown", (event) => {
      if (event.key === "k" && event.ctrlKey) return event.preventDefault(), field.focus();
      if (event.key !== "Escape") return;
      if (openCard) openCard.answer(false);
      else if (sheetKind) closeSheet();
      else if (run) stop();
      else if (talk) stopTalk();
      else if (small() && showing) unfold(false);
      else if (room.peek) room.unlook();
      else if (room.on && ["learn", "addons", "made", "project"].includes(room.where)) room.go("home");
      else if (coach.on) coach.close();
      else if (rooms.sculpt.on) rooms.sculpt.close();
      else if (rooms.gallery.on) rooms.gallery.close();
      else if (rooms.coder.on) rooms.coder.close();
      else if (rooms.lu.on) rooms.lu.close();
      else if (rooms.scribe.on) rooms.scribe.close();
      else if (rooms.tree.on) rooms.tree.close();
      else if (rooms.web.on) rooms.web.close();
      else if (board.any) board.clear();
      else if (stage.now) look(stage.now);
    });
    window.jinn.escape = (event) => {
    if (window.jinn.palette?.on) return window.jinn.palette.close(), true;
    if ($("harbour")) return inside.arrange("harbour closed"), true;
      if (small() || document.querySelector("[role=alertdialog], #ringing") || !$("agenda")?.hidden && $("agenda")) return false; // these have their own way
      if (panes.menu) return panes.closeMenu(), true;
      if (tray.open) return tray.toggle(false), true;
      if (openCard) return openCard.answer(false), true;
      if (sheetKind) return closeSheet(), true;
      if (dictation.on) return dictation.end(), true;
      if (run || talk || coach.on || rooms.sculpt.on) return false; // the page stops what is going on
      if (/INPUT|TEXTAREA/.test(event.target.tagName) && event.target !== field) return event.target.blur(), true;
      if (window.jinn.plans?.back()) return true;
      if (!panes.front) return false;
      return inside.arrange("close", panes.front), note("Closed. Ctrl+Shift+T brings it back."), true;
    };
    addEventListener("blur", () => small() && sheetKind === "settings" && closeSheet());
    buildTerminal();
    tips();
    board.build();
  }

  // ── What a button does, said beside it ────────────────────────────────
  function tips() {
    const box = h(".surface", { role: "tooltip" });
    box.id = "tip";
    box.hidden = true;
    page.append(box);
    let soon = 0, over = null, last = 0;
    const hide = () => {
      clearTimeout(soon);
      if (!box.hidden) last = performance.now();
      over = null;
      box.hidden = true;
      if (small()) field.placeholder = run ? `${label}…` : "Ask Jinn…";
    };
    const show = (node) => {
      const [what, more] = node.dataset.tip.split("|");
      const state = node.hasAttribute("aria-pressed") && (node.dataset.for !== undefined || node.classList.contains("sense")) ? (node.getAttribute("aria-pressed") === "true" ? "On" : "Off") : "";
      if (small()) return void (field.placeholder = [what, more].filter(Boolean).join(". ")); // there is no room beside the bar: its own line says it
      box.replaceChildren(h("b", null, what, state && h("em", { class: state.toLowerCase() }, state)), more ? h("span", null, more) : "");
      box.hidden = false;
      const at = node.getBoundingClientRect(), mine = box.getBoundingClientRect();
      box.style.left = `${Math.max(8, Math.min(innerWidth - mine.width - 8, at.left + at.width / 2 - mine.width / 2))}px`;
      box.style.top = `${at.top > innerHeight / 2 ? at.top - mine.height - 9 : at.bottom + 9}px`;
    };
    const come = (event) => {
      const node = event.target.closest?.("[data-tip]");
      if (node === over) return;
      hide();
      if (!node || !node.dataset.tip || event.buttons) return;
      over = node;
      soon = setTimeout(() => node.isConnected && show(node), performance.now() - last < 400 ? 60 : 320);
    };
    document.addEventListener("pointerover", come);
    document.addEventListener("focusin", (event) => event.target.matches?.(":focus-visible") && come(event));
    for (const kind of ["pointerdown", "focusout", "scroll", "blur"]) addEventListener(kind, hide, true);
    document.addEventListener("pointerleave", hide);
  }

  function greet() {
    const hour = new Date().getHours();
    const hello = hour < 5 ? "Still up" : hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
    hearth.greet(hello);
    firstTime();
    const ideas = ["Play a song on YouTube", "What is in my Downloads?", "আমার ল্যাপটপের অবস্থা কী?"];
    chat.append(h(".hello", null, h("h2", null, `${hello}, Saif.`), h("p", null, "Say it in English or Bangla."), h(".chips", null, ...ideas.map((idea) => h("button", { onclick: () => run || send(idea) }, idea)))));
    follow();
  }

  // ── The words under the Orb while nothing happens: a greeting, and what he can do now ──
  const hearth = (() => {
    const title = h("h1", null, ""), about = h("p", null, ""), chips = h(".chips"), box = h("section", { id: "hearth", "aria-label": "Welcome", hidden: "" }, title, about, chips);
    page.insertBefore(box, $("corner"));
    let greeted = false;
    /** It gives way at once to everything that happens, and comes back when it is quiet again. */
    const look_ = () => {
      const free = greeted && !small() && !talk && !run && !sheetKind && !stage.now && !stage.busy && !board.any && !rooms.web.on && paper.hidden && coach.on !== true && !field.value && !page.classList.contains("talking") && !$("caption").classList.contains("on");
      if (box.hidden === free) box.hidden = !free, (window.jinn.hearth = free); // the dial keeps its lowest word to itself then
    };
    setInterval(look_, 350);
    async function greet(hello) {
      title.textContent = `${hello}, Saif`;
      const hour = new Date().getHours(), now = await fetch("/api/senses").then((r) => r.json()).catch(() => null), missing = now && (now.microphone ? "Windows keeps the microphone shut." : now.ears.length ? "My ears are not here yet." : now.voice.length ? "My voice is not here yet." : "");
      about.replaceChildren(missing || "Press the microphone and speak, in English, Bangla or both.");
      const ideas = [hour < 11 ? "What is the weather today?" : hour < 18 ? "What is in my Downloads?" : "Play a song on YouTube", "আমার ল্যাপটপের অবস্থা কী?", "What can you do?"];
      chips.replaceChildren(...(missing ? [h("button.go", { onclick: () => go("ready") }, "Get it ready")] : []), ...ideas.map((idea) => h("button", { onclick: () => run || send(idea) }, idea)));
      greeted = true, look_();
    }
    return { greet, look: look_ };
  })();

  async function connect(again = 0) {
    let health;
    try {
      health = await (await fetch("/api/health")).json();
    } catch {
      setTimeout(connect, 1500, again + 1);
      return again === 4 && setState("error", "Not connected");
    }
    connected = (health.ollama && health.model_ready) || Boolean(health.online_model);
    models = health.models || models;
    if (!connected) {
      setState("error", "No brain");
      return note(health.ollama ? `The model ${health.model} is not installed.` : "Ollama is not running, and no online key was found.", true);
    }
    settings = await (await fetch("/api/settings")).json().catch(() => settings);
    await earlier().catch(() => {});
    person = await fetch("/api/face").then((r) => (r.ok ? r.json() : person)).catch(() => person);
    keyWatch.on || ((keyWatch.on = true), setTimeout(keyWatch, 25000));
    greet();
    if (recall("jinn.desk", "") === "1" && !room.on) small() ? (setShape.room = true) : room.enter();
    room.chips();
    scene.pulse("chat", true, 3);
    scene.pulse("tasks", true, 3);
    setState("wake", "Waking up");
    idleTimer = setTimeout(() => setState("idle", "Ready"), 1600);
  }

  window.jinn.shape = (next) => setShape(next, false); // called by the window
  window.jinn.focus = () => field.focus();
  window.jinn.visit = visit;
  // The internet: shown while it is away, said once, and Live goes and comes with it (netline.js).
  window.jinn.watchNet({
    h, bangla: () => lastLanguage === "-bn" || (!lastLanguage && window.jinn.tongue?.now === "bn"),
    speak: (text) => (talk || !document.hidden) && setTimeout(() => speakAlone(text), 300),
    changed: (now) => {
      if (small()) note(now.say[lastLanguage === "-en" ? 1 : 0], now.down);
      if (now.down && talk?.live) talk.live.line.close();
      if (!now.down && talk?.back && !talk.live && settings.live) setTimeout(() => talk?.back && !talk.live && ((talk.back = false), goLive(talk)), now.lasted > 12 ? 4500 : 600); // after the sentence that says so
    },
  });
  // Cutting and pasting: with the right mouse button, with the Paste button, and with Ctrl+V on any keyboard.
  let lastField = null;
  const FIELD = "input:not([type=range], [type=checkbox], [type=file]), textarea";
  addEventListener("focusin", (event) => event.target.matches?.(FIELD) && (lastField = event.target));
  window.jinn.paste = (text) => {
    let at = document.activeElement?.matches?.(FIELD) ? document.activeElement : lastField;
    if (!at?.isConnected || at.hidden || !at.getClientRects().length) at = field.hidden ? null : field;
    if (!at) return;
    at.focus();
    if (at.tagName === "INPUT") text = text.trim().replace(/\s+/g, " ");
    if (!document.execCommand("insertText", false, text)) at.setRangeText(text, at.selectionStart, at.selectionEnd, "end"), at.dispatchEvent(new Event("input", { bubbles: true }));
  };
  // Copying: with Ctrl+C on any keyboard, with the right mouse button, and Ctrl+A takes only the part he is in.
  const READ = "#talk, #yours, #talks, #sheet, #paper, #alert, .lens, .shelf, #coach, #day, #facing, #sculpt, #signs, #guest, #output, #bench, #caption, .glass";
  let lastDown = null;
  addEventListener("pointerdown", (event) => (lastDown = event.target), { passive: true, capture: true });
  const take = (node) => { const all = document.createRange(); all.selectNodeContents(node); const now = getSelection(); now.removeAllRanges(), now.addRange(all); };
  const chosen_ = () => String(getSelection()).trim();
  addEventListener("keydown", (event) => {
    if (!event.ctrlKey || event.altKey || event.shiftKey || event.target.matches?.(FIELD) || event.code !== "KeyA") return;
    const part = lastDown?.isConnected && (lastDown.closest(".message, article, .answer") || lastDown.closest(READ));
    if (part) event.preventDefault(), take(part);
  });
  if (inWindow) {
    addEventListener("keydown", (event) => { // a Bangla keyboard has no C: the key itself counts
      const wish = event.ctrlKey && !event.altKey && !event.shiftKey && { KeyC: "copy", KeyX: "cut" }[event.code], field_ = event.target.matches?.(FIELD);
      if (wish && (field_ ? event.target.selectionStart !== event.target.selectionEnd : wish === "copy" && chosen_())) event.preventDefault(), event.stopPropagation(), tellWindow(wish);
      else if (field_ && event.ctrlKey && !event.altKey && event.code === "KeyA") event.preventDefault(), event.target.select();
    }, { capture: true });
    addEventListener("contextmenu", (event) => {
      if (event.target.closest(FIELD) || !event.target.closest(READ) || event.target.closest("button, canvas")) return;
      event.preventDefault();
      if (!chosen_() || !getSelection().containsNode(event.target, true)) take(event.target.closest(".said, p, li, td, pre, h1, h2, h3, #caption, #output > *") || event.target); // nothing marked: the paragraph under the mouse
      if (chosen_()) tellWindow("words");
    });
    // Every Ctrl+V goes through the window: it knows pictures too, and it works with any keyboard and wherever he is.
    addEventListener("keydown", (event) => { if (event.ctrlKey && !event.altKey && !event.shiftKey && event.code === "KeyV") event.preventDefault(), event.stopPropagation(), tellWindow("paste"); }, { capture: true });
    addEventListener("contextmenu", (event) => { const at = event.target.closest?.(FIELD); if (at) event.preventDefault(), at.focus(), tellWindow("edit"); });
  }
  const tools = {
    show: () => inside.show(), arrives: (kind) => inside.fresh(kind), // for a window that opens itself anew
    h, round, pill, icon, note, post, events, get session() { return session; }, small, inWindow, tellWindow, setShape, sound, openSheet, closeSheet, useHands, visit, sign: signPicture,
    act: (card, what) => post("/api/file", { session, n: card.n, do: what }).then((r) => r.ok || note("That did not work.", true)).catch(() => {}),
    minus,
    outside: (url) => (inWindow ? post("/api/outside", { url }).catch(() => {}) : open(url, "_blank", "noreferrer")),
    bn: () => lastLanguage === "-bn", known: () => (person = { ...person, learned: true, on: true, who: "owner" }), say: speakAlone, ask: (text) => send(text),
  };
  page.insertBefore(inside.keys, $("corner")), $("side").prepend(inside.bar), (inside.bar.hidden = true);
  rooms.give(tools), coach.give(tools), window.jinn.agenda.give({ ...tools, note, plans: (group = "", id = "") => (stage.now === "plans" ? window.jinn.plans.open(group, id) : look("plans", group).then(() => id && window.jinn.plans.open(group, id))) }), window.jinn.plans.give({ ...tools, note }), window.jinn.ready.give({ ...tools, note, paste: pasteInto, ask: (text) => send(text),
    voices: (lang) => (lang === "bn" ? { voice: voiceBn } : { voice: voiceEn }), play: (sound_) => new Audio(URL.createObjectURL(sound_)).play().catch(() => {}),
    /** Live on or off, as its switch in the settings does it. */
    live: async (on) => { const ok = await setting("live", on); if (ok !== false && on && !talk) setTimeout(() => $("mic")?.click(), 600); return ok; }, hear: hearOnce });
  build();
  if (recall("jinn.panel", "")) page.classList.add("talking");
  scene.bare(); // its body are the rings now; the glass is gone
  setShape(inWindow ? recall("jinn.shape", "full") : "full");
  wakeMini();
  { const back = remembered("jinn.back"), clear = Number(remembered("jinn.glass")) || 1; if (back) window.jinn.city?.back(back); if (clear !== 1) window.jinn.glass?.set({ clear }); }
  grow();
  document.body.insertBefore(lesson, $("board")), page.insertBefore(paper, $("corner"));
  survey();
  setTimeout(hearLessons, 2500);
  if (sessionStorage.getItem("jinn.reverted")) sessionStorage.removeItem("jinn.reverted"), setTimeout(() => note("That change of my design did not run, so the old one is back.", true), 1500);
  lookAlong();
  connect();
})();
