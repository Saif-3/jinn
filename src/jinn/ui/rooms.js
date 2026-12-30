/* The rooms that lie in front of the Orb: his pictures one by one, the web inside Jinn, and the bench's
   place for a picture that becomes a thing. Each fills the free part of the window, comes from where he
   called it and goes back there. Everything moves by springs, so it can be taken hold of at any moment. */
(() => {
  "use strict";
  const { scene, stage } = window.jinn;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let kit = null; // h, round, pill, note, post, events, session, small, inWindow, tellWindow, setShape, act (given by app.js)
  const EASE = "cubic-bezier(0.2, 0.9, 0.25, 1)";

  /** The free part of the room, as a box in the middle of it. */
  function free(gap = 24, most = 1500) {
    const { left, right, bottom } = scene.home(), wide = Math.min(right - left - gap * 2, most);
    return { x: (left + right) / 2 - wide / 2, y: 20, w: wide, h: bottom - 34 };
  }
  const put = (node, b) => Object.assign(node.style, { left: `${b.x}px`, top: `${b.y}px`, width: `${b.w}px`, height: `${b.h}px` });
  const come = (node) => calm || node.animate([{ opacity: 0, transform: "translateY(26px) scale(0.96)" }, { opacity: 1, transform: "none" }], { duration: 420, easing: EASE });
  function leave(node, done) {
    if (calm) return done();
    node.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(18px) scale(0.97)" }], { duration: 230, easing: "ease-in" }).onfinish = done;
  }

  // ── His pictures, one after the other ─────────────────────────────────
  // They lie in a row that runs through the room; the one in the middle is large. Taken with the mouse or
  // an open hand the row follows, thrown it runs on to the next one.
  const gallery = (() => {
    let box = null, row, strip, words, list = [], at = 0, to = 0, speed = 0, frame = 0, last = 0, held = null, zoom = 1, pan = [0, 0], show = 0, slides = new Map();
    const from = (one, large) => `/api/file?session=${kit.session}&n=${one.n}${large ? "&large=1&page=1" : ""}`;
    const film = (one) => /^(?:mp4|webm|mkv|mov)$/.test(one.kind);
    function make() {
      const { h, round, pill } = kit;
      box = h("section.glass.room", { id: "gallery", "aria-label": "Pictures", tabindex: "-1", hidden: "" });
      row = h(".row"), strip = h(".strip", { role: "listbox", "aria-label": "All pictures" }), words = h("p.words");
      box.append(
        h("header", null, words, h(".tools", null, (box.play = pill("sec.sm", "Play", () => slideshow(!show))), pill("sec.sm", "Show in its folder", () => list[now()] && kit.act(list[now()], "folder")), kit.minus("pictures", "large"), round("close", "Close", close, "large"))),
        row, round("back", "The one before", () => step(-1), "glass.side.before"), round("next", "The next one", () => step(1), "glass.side.after"), strip);
      document.body.insertBefore(box, document.getElementById("corner"));
      row.addEventListener("pointerdown", (event) => {
        if (event.button || event.target.closest("video")) return;
        held = { x: event.clientX, y: event.clientY, at: to, far: 0, pan: [...pan], times: [[event.timeStamp, event.clientX]] };
        row.setPointerCapture(event.pointerId);
      });
      row.addEventListener("pointermove", (event) => {
        if (!held) return;
        const dx = event.clientX - held.x, dy = event.clientY - held.y;
        held.far = Math.max(held.far, Math.hypot(dx, dy));
        if (zoom > 1) return (pan = [held.pan[0] + dx, held.pan[1] + dy]), go();
        held.times.push([event.timeStamp, event.clientX]), (held.times = held.times.filter((t) => event.timeStamp - t[0] < 90));
        at = limit(held.at - dx / wide(), true), (to = at), (speed = 0), go();
      });
      const drop = (event) => {
        if (!held) return;
        const [first, end] = [held.times[0], held.times.at(-1)], v = (end[1] - first[1]) / Math.max(16, end[0] - first[0]), was = held;
        held = null;
        if (was.far < 6) { // pressed: one at the side comes, the middle one becomes larger
          const slide = document.elementFromPoint(event.clientX, event.clientY)?.closest?.(".slide");
          if (slide && Number(slide.dataset.i) !== now()) return jump(Number(slide.dataset.i));
          return;
        }
        if (zoom === 1) to = limit(Math.abs(v) > 0.45 ? Math.round(was.at) - Math.sign(v) : Math.round(at)), go();
      };
      row.addEventListener("pointerup", drop), row.addEventListener("pointercancel", drop);
      row.addEventListener("dblclick", () => larger(zoom > 1 ? 0.01 : 2.4));
      row.addEventListener("wheel", (event) => {
        event.preventDefault();
        if (event.ctrlKey) return larger(event.deltaY < 0 ? 1.16 : 1 / 1.16);
        if (performance.now() - (wheel.last || 0) < 240) return;
        (wheel.last = performance.now()), step(Math.sign(event.deltaY || event.deltaX));
      }, { passive: false });
      addEventListener("resize", () => box.hidden || (lay(), go()));
      addEventListener("keydown", (event) => {
        if (box.hidden || /INPUT|TEXTAREA/.test(event.target.tagName)) return;
        const does = { Escape: close, ArrowRight: () => step(1), ArrowLeft: () => step(-1), Home: () => jump(0), End: () => jump(list.length - 1), "+": () => larger(1.3), "-": () => larger(0.77), " ": () => slideshow(!show) }[event.key];
        if (does) event.preventDefault(), event.stopPropagation(), does();
      }, { capture: true });
    }
    const wheel = {};
    const now = () => Math.max(0, Math.min(list.length - 1, Math.round(to)));
    const wide = () => row.clientWidth * 0.74;
    const limit = (x, soft) => { const end = list.length - 1; return soft ? (x < 0 ? x * 0.3 : x > end ? end + (x - end) * 0.3 : x) : Math.max(0, Math.min(end, x)); };
    const lay = () => put(box, free(24, 1700));
    function open(found) {
      if (!found?.length) return;
      if (kit.small()) kit.setShape("full");
      if (!box) make();
      list = found, at = to = speed = 0, zoom = 1, pan = [0, 0];
      slides.forEach((s) => s.remove()), slides.clear();
      const fresh = box.hidden;
      box.hidden = false, lay();
      stage.cards(true);
      const looks = (strip.looks?.disconnect(), (strip.looks = new IntersectionObserver((seen) => seen.forEach((one) => one.isIntersecting && (strip.looks.unobserve(one.target), (one.target.firstChild.src = one.target.dataset.src))), { root: strip, rootMargin: "300px" })));
      strip.replaceChildren(...list.map((one, i) => { const b = kit.h("button", { role: "option", "aria-label": one.name, "data-src": from(one, false), onclick: () => jump(i) }, kit.h("img", { alt: "", draggable: "false", decoding: "async" })); looks.observe(b); return b; }));
      if (fresh) come(box);
      box.focus({ preventScroll: true });
      tell(), go();
    }
    function close() {
      if (!box || box.hidden) return;
      slideshow(false);
      row.querySelectorAll("video").forEach((v) => v.pause());
      leave(box, () => { (box.hidden = true), slides.forEach((s) => s.remove()), slides.clear(), strip.replaceChildren(), stage.cards(false); });
    }
    function tell() {
      const i = now(), one = list[i];
      if (tell.i === i && tell.list === list) return;
      (tell.i = i), (tell.list = list);
      words.replaceChildren(kit.h("b", { dir: "auto" }, one.name), kit.h("small", null, `${i + 1} of ${list.length}, ${one.when}`));
      strip.querySelector("[aria-selected=true]")?.setAttribute("aria-selected", "false");
      const mine = strip.children[i];
      mine?.setAttribute("aria-selected", "true");
      if (mine) strip.scrollTo({ left: mine.offsetLeft - strip.clientWidth / 2 + mine.offsetWidth / 2, behavior: calm ? "auto" : "smooth" });
    }
    function step(by) { if (box?.hidden !== false) return false; zoom = 1, pan = [0, 0]; const next = limit(Math.round(to) + by); if (next === Math.round(to)) speed += by * 2.2; to = next; tell(), go(); return true; }
    function jump(i) { (zoom = 1), (pan = [0, 0]), (to = limit(i)); if (Math.abs(to - at) > 6) at = to - Math.sign(to - at) * 3; tell(), go(); }
    function larger(by) { zoom = Math.max(1, Math.min(7, zoom * by)); if (zoom < 1.05) (zoom = 1), (pan = [0, 0]); go(); }
    /** Both hands hold the picture: pulled apart it grows, brought together it shrinks, and it goes where they go. */
    function two(d) {
      if (!box || box.hidden) return;
      if (d.grow) larger(Math.exp(d.grow * 1.35));
      if (zoom > 1) (pan = [pan[0] + d.x * innerWidth * 1.1, pan[1] + d.y * innerHeight * 1.1]), go();
    }
    function slideshow(on) { clearInterval(show), (show = 0), box && (box.play.textContent = on ? "Pause" : "Play"); if (on) show = setInterval(() => (now() >= list.length - 1 ? jump(0) : step(1)), 3600); }
    /** An open hand in the air pulls the row along; let go, it settles on the nearest one. */
    function drag(dx, held_ = true) {
      if (!box || box.hidden) return;
      if (!held_) return void (drag.on && ((drag.on = false), (to = limit(Math.round(at))), tell(), go()));
      drag.on = true, (at = to = limit(at - dx * 1.9, true)), (speed = 0), go();
    }
    const go = () => { frame ||= ((last = performance.now()), requestAnimationFrame(draw)); };
    function draw(time) {
      frame = 0;
      if (box.hidden) return;
      const dt = Math.min(0.033, Math.max(0.001, (time - last) / 1000));
      last = time;
      if (!held && !drag.on) { speed += ((to - at) * 130 - speed * 21) * dt, at += speed * dt; if (calm) (at = to), (speed = 0); }
      scene.half = time + 200;
      const w = wide();
      for (let i = Math.max(0, Math.floor(at) - 2); i <= Math.min(list.length - 1, Math.ceil(at) + 2); i++) if (!slides.has(i)) {
        const one = list[i], s = kit.h(".slide", { "data-i": i });
        const img = kit.h("img", { alt: one.name, draggable: "false", decoding: "async" });
        img.onload = () => s.classList.add("in"), img.src = from(one, !film(one));
        s.append(img), row.append(s), slides.set(i, s);
      }
      slides.forEach((s, i) => {
        const d = i - at, far = Math.min(3, Math.abs(d)), mine = i === now() && far < 0.5;
        if (far >= 2.9) return s.remove(), void slides.delete(i);
        const big = (1 - 0.2 * Math.min(1, far) - 0.06 * Math.max(0, far - 1)) * (mine ? zoom : 1);
        s.style.transform = `translate3d(${d * w * (1 - 0.1 * Math.min(1, far)) + (mine ? pan[0] : 0)}px, ${mine ? pan[1] : 0}px, ${-140 * far}px) rotateY(${Math.max(-1, Math.min(1, d)) * -16}deg) scale(${big})`;
        s.style.opacity = String(Math.max(0, 1 - far * 0.42)), (s.style.zIndex = String(20 - Math.round(far * 4)));
        s.classList.toggle("mid", mine);
        if (mine && film(list[i]) && !s.film && Math.abs(speed) < 0.2) (s.film = kit.h("video", { controls: "", preload: "metadata", src: `/api/file?session=${kit.session}&n=${list[i].n}&large=1` })), s.append(s.film);
        if (!mine && s.film) s.film.pause();
      });
      if (Math.abs(to - at) > 0.0006 || Math.abs(speed) > 0.004) go(); else at = to;
    }
    return {
      open, close, step, drag, larger, two,
      /** What brings it back as it is now. */
      keep() { const was = list, i = now(); return () => { open(was), jump(i); }; },
      get on() { return Boolean(box && !box.hidden); },
      hear(said) {
        if (!box || box.hidden) return false;
        const does = [
          [/^(?:show (?:me )?)?(?:the )?(?:next|another)(?: one| picture| photo| image)?$|^পরের(?:টা|টায় যাও| ছবি)?(?: দেখাও)?$|^আরেকটা$|^porer ?ta$/, () => step(1)],
          [/^(?:show (?:me )?)?(?:the )?(?:previous|before|last)(?: one| picture| photo| image)?$|^go back$|^আগের(?:টা|টায় যাও| ছবি)?(?: দেখাও)?$|^ager ?ta$/, () => step(-1)],
          [/first|প্রথম/, () => jump(0)], [/^(?:the )?very last|শেষ/, () => jump(list.length - 1)],
          [/bigger|larger|zoom in|বড়/, () => larger(1.7)], [/smaller|zoom out|ছোট/, () => larger(0.01)],
          [/slide ?show|play|চালাও/, () => slideshow(true)], [/pause|থামাও/, () => slideshow(false)],
          [/^close|বন্ধ|enough|^done$|বের হও/, () => close()],
        ].find(([rule]) => rule.test(said));
        return does && said.split(" ").length < 7 ? (does[1](), true) : false;
      },
    };
  })();

  // ── The web, inside ───────────────────────────────────────────────────
  // This page draws the frame; the web page itself is a real one that Jinn's window lays into the hole
  // (web_room.py). When a question of Jinn has to lie over it, a still picture takes its place meanwhile.
  const web = (() => {
    let box = null, hole, field, tabs, bar_, state = { tabs: [] }, shown = false, over = false, still = null, wish = "";
    const tell = (what, more) => kit.tellWindow("web", { do: what, ...more });
    const address = (said) => { const text = said.trim(); return /^[\w-]+(?:\.[\w-]+)+(?:[/:?#].*)?$/.test(text) && !/\s/.test(text) ? `https://${text}` : /^https?:\/\//i.test(text) ? text : `https://search.brave.com/search?q=${encodeURIComponent(text)}`; };
    const START = [["YouTube", "https://www.youtube.com/"], ["Wikipedia", "https://en.wikipedia.org/"], ["GitHub", "https://github.com/"], ["BBC বাংলা", "https://www.bbc.com/bengali"], ["Maps", "https://www.openstreetmap.org/"], ["Prothom Alo", "https://www.prothomalo.com/"]];
    function make() {
      const { h, round, pill } = kit;
      box = h("section.glass.room", { id: "web", "aria-label": "The web", hidden: "" });
      const key = (name, title, onclick) => { const b = round(name, title, onclick, "large"); b.title = title, delete b.dataset.tip; return b; };
      field = h("input", { type: "text", placeholder: "Search or type an address", "aria-label": "Address or search", spellcheck: "false", autocomplete: "off" });
      field.onkeydown = (event) => { if (event.key === "Enter" && field.value.trim()) field.blur(), go(address(field.value)); };
      field.onfocus = () => field.select();
      tabs = h(".tabs", { role: "tablist" }), hole = h(".hole"), bar_ = h("i.load");
      box.append(h("header", null, (box.back = key("back", "Back", () => tell("back"))), (box.next = key("next", "Forward", () => tell("forward"))), key("refresh", "Load again", () => tell("reload")), h("label", null, bar_, field), pill("sec.sm", "Open in my browser", () => state.url && kit.outside(state.url)), kit.minus("web", "large"), key("close", "Close the web", close)), tabs, hole);
      document.body.insertBefore(box, document.getElementById("corner"));
      new ResizeObserver(() => frame()).observe(hole);
      addEventListener("resize", () => box.hidden || put(box, free(18, 1900)));
      new MutationObserver(() => box.hidden || setTimeout(() => put(box, free(18, 1900)), 420)).observe(document.body, { attributes: true, attributeFilter: ["class", "data-dock"] });
    }
    function frame() {
      if (!shown || !box || box.hidden) return;
      const b = hole.getBoundingClientRect();
      if (b.width > 60 && b.height > 60) tell("frame", { box: [b.x, b.y, b.width, b.height], on: !over && !home(), url: wish }), (wish = "");
    }
    const home = () => !state.url && !wish && !state.loading;
    function start() { // nothing is open yet: a few doors
      const { h } = kit;
      hole.replaceChildren(h(".doors", null, h("h3", null, "Where to?"), h(".all", null, ...START.map(([name, url]) => h("button", { onclick: () => go(url) }, h("i", null, name.slice(0, 1)), name))), h("p", null, "Type above, or say “search for …”. What you sign in to here stays here, apart from your other browsers.")));
    }
    function open(url = "") {
      if (!kit.inWindow) return kit.note("The web opens inside Jinn’s own window. Here it opens in this browser.", false), url && kit.outside(url);
      if (kit.small()) kit.setShape("full");
      if (!box) make();
      if (url) wish = state.tabs.length ? "" : url;
      if (url && state.tabs.length) tell("open", { url });
      if (!box.hidden) return void frame();
      box.hidden = false, put(box, free(18, 1900)), stage.cards(true);
      if (home()) start(); else hole.replaceChildren();
      come(box);
      setTimeout(() => { (shown = true), frame(), url || field.focus(); }, calm ? 0 : 440);
    }
    function go(url) {
      hole.replaceChildren();
      state.loading = true;
      if (state.tabs.length) tell("open", { url }), frame();
      else (wish = url), frame();
    }
    function close() {
      if (!box || box.hidden) return;
      shown = false, tell("frame", { box: [0, 0, 90, 90], on: false });
      leave(box, () => { (box.hidden = true), stage.cards(false); });
    }
    /** What the window says: titles, tabs, a question about a download, or a still picture of the page. */
    function told(now) {
      const { h, round, pill } = kit;
      if (now.show && (!box || box.hidden)) return open();
      if (now.still) { if (over) (still = h("img.still", { src: now.still, alt: "" })), hole.replaceChildren(still); return; }
      if (now.downloaded) return kit.note(`${now.downloaded} is in your Downloads.`);
      if (now.download) {
        const { n, name, size, from } = now.download, answer = (yes) => (tell("download", { n, yes }), kit.closeSheet(), yes && kit.note(`${name} is coming.`));
        return kit.openSheet("download", h(".ask", { role: "alertdialog" }, h("h3", null, "Download this file?"), h("pre", { dir: "auto" }, `${name}\n${size > 0 ? `${(size / 1e6).toFixed(1)} MB` : "size unknown"}, from ${from || "this page"}\n→ Downloads`), h(".two", null, pill("sec", "Don’t", () => answer(false)), pill("pri", "Download", () => answer(true)))));
      }
      if (!now.tabs) return;
      state = now;
      if (!box) return;
      if (document.activeElement !== field) field.value = /^(?:about:|$)/.test(state.url || "") ? "" : state.url;
      box.back.disabled = !state.back, (box.next.disabled = !state.forward), bar_.classList.toggle("on", Boolean(state.loading));
      tabs.replaceChildren(...state.tabs.map((t) => h(".tab", { "aria-selected": String(t.on), role: "tab" }, h("button", { onclick: () => tell("tab", { tab: t.tab }) }, t.sound && "♪ ", t.title || "New page"), h("button.x", { "aria-label": `Close ${t.title}`, onclick: () => tell("drop", { tab: t.tab }) }, "×"))), h("button.plus", { "aria-label": "New tab", title: "New tab", onclick: () => (tell("new", { url: "" }), field.focus()) }, "+"));
      if (home() && shown && !hole.querySelector(".doors")) start(), frame();
      else if (!home() && hole.querySelector(".doors")) hole.replaceChildren(), frame();
    }
    return {
      open, close, told, go, frame,
      get now() { return { title: state.title || state.tabs?.find((t) => t.on || t.now)?.title || "", url: state.url || "" }; },
      get on() { return Boolean(box && !box.hidden); },
      /** Something of Jinn's has to lie over the page. */
      cover(on) {
        if (on === over || !shown || !box || box.hidden) return void (over = on);
        over = on;
        if (on) tell("still"), setTimeout(() => over && frame(), 90);
        else frame(), setTimeout(() => still && (still.remove(), (still = null)), 60);
      },
    };
  })();
  window.jinn.web = web;

  // ── A picture becomes a thing ─────────────────────────────────────────
  const sculpt = (() => {
    let box = null, picture = null, made = [];
    const WAYS = [
      ["like", "A real model like it", "It is recognised, and a library of 740,000 open models brings the best one, with its real parts", "Best for everyday things"],
      ["parts", "Built part by part", "Described and built from simple shapes. Rougher, but every part has a name and tells what it does", ""],
      ["build", "Exactly this one", "Hunyuan3D makes the very body in the picture, and the bench cuts it into pieces. Free for a few times a day", "The picture goes to Hugging Face"],
    ];
    const SEES = [["", "This computer", "The picture stays here. One to three minutes"], ["1", "Online", "NVIDIA or Gemini sees this one picture. A few seconds"]];
    async function open(given) {
      const { h, round } = kit;
      box?.remove();
      box = h("section.glass", { id: "sculpt", role: "dialog", "aria-label": "From a picture to a thing" });
      (document.getElementById("bench") || document.body).append(box);
      picture = given && typeof given === "object" ? { n: given.n, name: given.name, src: `/api/file?session=${kit.session}&n=${given.n}` } : null;
      draw(), come(box);
      made = (await fetch("/api/sculpt").then((r) => r.json()).catch(() => ({ made: [] }))).made;
      if (box?.isConnected && !box.works) draw();
    }
    const close = () => box && leave(box, () => { box?.remove(), (box = null); });
    function take(file) {
      if (!file?.type.startsWith("image/")) return kit.note("That is not a picture.", true);
      const reader = new FileReader();
      reader.onload = () => ((picture = { data: reader.result, name: file.name.replace(/\.[^.]+$/, ""), src: reader.result }), draw());
      reader.readAsDataURL(file);
    }
    function draw() {
      const { h, round, pill } = kit;
      const file = h("input", { type: "file", accept: "image/*", hidden: "", onchange: () => take(file.files[0]) });
      const drop = h("button.drop", { onclick: () => file.click(), "aria-label": "Choose a picture" }, picture ? h("img", { src: picture.src, alt: picture.name || "" }) : h("span", null, h("b", null, "Lay a picture here"), "or press to choose one. One thing, seen whole, on a plain ground works best"));
      drop.ondragover = (event) => (event.preventDefault(), drop.classList.add("near")), (drop.ondragleave = () => drop.classList.remove("near")), (drop.ondrop = (event) => (event.preventDefault(), take(event.dataTransfer.files[0])));
      let who = draw.who ?? "";
      const look = h(".seg", { role: "radiogroup", "aria-label": "Who looks at it" }, ...SEES.map(([id, name, tip]) => h("button", { role: "radio", "aria-checked": String(id === who), "data-tip": `${name}|${tip}`, onclick: (event) => ((draw.who = who = id), [...look.children].forEach((b) => b.setAttribute("aria-checked", String(b === event.currentTarget)))) }, name)));
      box.replaceChildren(h("header", null, h("b", null, "From a picture"), round("close", "Close", close, "large")),
        h(".two", null, h("div", null, drop, file, h(".who", null, h("span", null, "Who looks at it"), look)),
          h(".ways", null, ...WAYS.map(([id, name, about, more]) => h("button.way", { disabled: picture ? undefined : "", onclick: () => work(id) }, h("b", null, name), h("span", null, about), more && h("small", null, more))))),
        made.length ? h(".made", null, h("span", null, "Built before"), ...made.slice(0, 8).map((one) => h("button.bit", { onclick: () => (window.jinn.bench.lay({ ...one, cut: true }), close()) }, one.name))) : "");
    }
    async function work(way) {
      const { h, pill } = kit, stop = new AbortController(), say = h("b", { role: "status" }, "One moment"), line = h("i");
      box.works = true;
      box.querySelector(".ways").replaceChildren(h(".doing", null, say, h(".line", null, line), pill("sec.sm", "Stop", () => (stop.abort(), (box.works = false), draw()))));
      try {
        const response = await kit.post("/api/sculpt", { session: kit.session, way, online: draw.who === "1", n: picture.n, picture: picture.data, name: picture.name || "" }, stop.signal);
        if (!response.ok) throw new Error((await response.json()).error);
        for await (const now of kit.events(response)) {
          if (now.error) throw new Error(now.error);
          if (now.say) say.textContent = now.say;
          line.style.width = `${(now.part || 0) * 100}%`;
          if (now.thing) { await window.jinn.bench.lay(now.thing); close(), setTimeout(() => window.jinn.bench.spread(1), calm ? 0 : 2300); return; }
        }
      } catch (error) {
        if (stop.signal.aborted || !box) return;
        box.works = false, draw(), kit.note(error.message || "That did not work.", true);
      }
    }
    return { open, close, get on() { return Boolean(box); } };
  })();

  window.jinn.rooms = { gallery, web, sculpt, give: (tools) => (kit = tools) };
})();
