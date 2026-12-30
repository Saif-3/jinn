/* The first start, one thing at a time (ready.py knows how far it is). A card says the one step that comes next and does it when he
   agrees; a light goes round the thing that he has to press; at the end Jinn speaks, listens to itself and asks every brain. */
(() => {
  "use strict";
  let kit = null, card = null, now = null, ring = null, soon = 0, said = "", proof = null, busy = false;
  const bn = () => window.jinn.tongue?.now === "bn", say = (b, e) => (bn() ? b : e), pick = (two) => (bn() ? two.bn : two.en), aloud = (b, e) => (bn() || kit.bn() ? b : e); // what is shown follows the display, what is said follows him
  const post = (url, body) => kit.post(url, body), get = (url) => fetch(url).then((r) => r.json()).catch(() => null);
  const SIGN = { key: "spark", live: "talk", mic: "ear", parts: "speaker", brain: "mind", hands: "hand", eyes: "eye", test: "pulse" };

  async function look(speak = false) {
    clearTimeout(soon);
    now = await get("/api/ready");
    if (!now || !card) return;
    draw();
    if (speak && said !== now.now + bn()) (said = now.now + bn()), kit.say?.(aloud(now.say.bn, now.say.en));
    soon = setTimeout(() => card && !busy && !card.contains(document.activeElement?.matches?.("input") ? document.activeElement : null) && look(true), now.busy ? 2500 : 6000);
  }
  /** A light round the thing that he has to press. */
  function light(node) {
    ring?.remove(), (ring = null);
    if (!node?.isConnected || !node.offsetWidth) return;
    ring = kit.h("i", { id: "here", "aria-hidden": "true" }), document.body.append(ring);
    const put = () => { if (!ring || !node.isConnected) return ring?.remove(), void (ring = null); const r = node.getBoundingClientRect(); Object.assign(ring.style, { left: `${r.x - 7}px`, top: `${r.y - 7}px`, width: `${r.width + 14}px`, height: `${r.height + 14}px` }), requestAnimationFrame(put); };
    put();
  }
  const wait = async (work) => { busy = true; try { await work(); } finally { busy = false; } return look(true); };
  const fetchAll = () => wait(async () => {
    if (now.now === "brain" && !now.ollama) return void kit.ask(say("Ollama ইনস্টল করো", "install Ollama"));
    for (const id of now.fetch) { const r = await post("/api/store", { what: id, do: "fetch" }); if (!r.ok) return kit.note((await r.json().catch(() => ({}))).error || say("হলো না", "That did not work"), true); }
  });

  function ways() {
    const { h, pill } = kit, skip = (id) => pill("sec", say("বাদ দাও", "Leave it out"), () => wait(() => post("/api/ready", { skip: id })));
    switch (now.now) {
      case "key": {
        const input = h("input", { id: "ready-key", type: "password", autocomplete: "off", spellcheck: "false", placeholder: say("কি-টা এখানে পেস্ট করুন", "Paste the key here"), "aria-label": say("জেমিনির কি", "Gemini key") }), told = h("p.told", { role: "status" });
        const keep = pill("pri", say("রাখো", "Keep it"), async () => { if (!input.value.trim()) return input.focus(); keep.disabled = true, told.textContent = say("গুগলকে জিজ্ঞেস করছি…", "Asking Google…"); const r = await post("/api/gemini", { key: input.value }).then((x) => x.json()).catch(() => null); keep.disabled = false, told.textContent = r?.said || say("হলো না", "That did not work"); if (r?.good) (input.value = ""), kit.sound?.("yes"), look(true); });
        input.onkeydown = (event) => { if (event.key === "Enter") keep.click(); };
        return [h(".pair", null, pill("sec", say("পাতাটা খোলো", "Open the page"), () => (kit.outside("https://aistudio.google.com/apikey"), light(input))), input, kit.paste(input), keep), told, h("p.small_", null, say("কি-টা শুধু এই কম্পিউটারে থাকে। ফ্রি কি দিয়ে পাঠানো কথা গুগল নিজের কাজে ব্যবহার করতে পারে; পাসওয়ার্ড, ব্যাংক আর কোড কখনো যায় না।", "The key stays on this computer. With a free key Google may use what is sent; passwords, banks and codes never go.")), h(".pair", null, pill("sec", say("কি ছাড়াই চলুক", "Go on without a key"), () => wait(() => post("/api/ready", { skip: "key" }))))];
      }
      case "live": return [h(".pair", null, pill("pri", say("লাইভ চালু করো", "Turn Live on"), () => wait(async () => { await kit.live(true); })), skip("live"))];
      case "mic": return [h(".pair", null, pill("pri", say("চেষ্টা করুন", "Try it"), () => wait(async () => { const heard = await kit.hear(card.querySelector(".step_")); if (heard) await post("/api/ready", { mic: heard }), kit.sound?.("yes"); else kit.note(say("কিছু শুনিনি। মাইক্রোফোন লাগানো আছে তো?", "I heard nothing. Is a microphone connected?"), true); })))];
      case "parts": case "brain": case "hands": return now.busy ? [bar(), h("p.small_", null, say("এর মধ্যে আপনি আমাকে ব্যবহার করতে পারেন।", "Meanwhile you can use me already."))] : [h(".pair", null, pill("pri", say("নামাও", "Fetch it"), fetchAll), now.now === "parts" ? "" : skip(now.now))];
      case "eyes": return [h(".pair", null, pill("pri", say("চালু করো", "Turn it on"), () => wait(() => post("/api/settings", { name: "eyes", value: true }))), skip("eyes"))];
      case "test": return [proof ? proof : "", h(".pair", null, pill("pri", say(proof ? "আবার পরীক্ষা করো" : "পরীক্ষা শুরু করো", proof ? "Test again" : "Begin the test"), test))];
      default: return [proof ? proof : "", h(".pair", null, pill("pri", say("শুরু করি", "Let us begin"), () => close()))];
    }
  }
  function bar() { const { h } = kit, node = h(".going", null, h("i", { style: `width:${now.busy.part}%` })); return h(".", null, h("p.told", null, `${now.busy.names.join(", ")}: ${now.busy.part.toLocaleString(bn() ? "bn-BD" : "en")}%`), node); }

  /** The voice says a sentence, the ear has to understand it, and every brain has to answer. Nothing is called good that did not happen. */
  async function test() {
    const { h } = kit, rows = h("ul.proof"), line = (name) => { const li = h("li", { "data-how": "busy" }, h("i"), h("b", null, name), h("span", null, "…")); rows.append(li); return (good, words) => ((li.dataset.how = good ? "ok" : "bad"), (li.lastChild.textContent = words)); };
    (busy = true), (proof = rows), draw();
    const results = {}, secs = (t) => `${((performance.now() - t) / 1000).toFixed(1)} s`;
    for (const [lang, name, text, words] of [["bn", say("বাংলা গলা আর কান", "Bangla voice and ear"), "আমি এখন তৈরি, চলো কাজ শুরু করি", ["তৈরি", "কাজ", "শুরু"]], ["en", say("ইংরেজি গলা আর কান", "English voice and ear"), "I am ready now, let us start the work", ["ready", "start", "work"]]]) {
      const tell = line(name), began = performance.now();
      try {
        const wav = await post("/api/speak", { text, ...kit.voices(lang) }); if (!wav.ok) throw new Error((await wav.json()).error);
        const sound = await wav.blob(); kit.play?.(sound);
        const heard = await fetch(`/api/listen?language=${lang}`, { method: "POST", body: sound }).then((r) => r.json()); if (heard.error) throw new Error(heard.error);
        const got = String(heard.text || heard.heard || "").normalize("NFC").toLowerCase(), right = words.filter((w) => got.includes(w.normalize("NFC"))).length;
        (results[lang] = right > 1), tell(right > 1, right > 1 ? `“${got}”, ${secs(began)}` : say(`বলেছি “${text}”, শুনেছি “${got || "কিছু না"}”`, `I said “${text}” and heard “${got || "nothing"}”`));
      } catch (error) { (results[lang] = false), tell(false, error.message || say("হয়নি", "failed")); }
    }
    const tell = line(say("মগজ", "Brains")), told = await post("/api/ready", { brains: true }).then((r) => r.json()).catch(() => ({ brains: [] }));
    const names = { gemini: "Gemini" }, brains = told.brains || [];
    (results.brain = brains.some((b) => b.good)), tell(results.brain, brains.length ? brains.map((b) => `${names[b.id] || b.name}: ${b.good ? `${b.seconds} s` : say("উত্তর নেই", "no answer")}`).join(", ") : say("কোনো মগজ নেই", "There is no brain yet"));
    results.good = Object.values(results).every(Boolean);
    await post("/api/ready", { tested: results }).catch(() => {});
    (busy = false), kit.sound?.(results.good ? "yes" : "no");
    if (!results.good) kit.say?.(aloud("একটা জিনিস এখনো ঠিক হয়নি, লাল লাইনটা দেখুন।", "One thing is not right yet. Look at the red line."));
    look(results.good);
  }

  function draw() {
    const { h, round, icon } = kit, i = now.steps.findIndex((s) => s.id === now.now), typed = card.querySelector("#ready-key")?.value || "", typing = document.activeElement?.id === "ready-key";
    card.replaceChildren(
      h("header", null, h("span", null, say("প্রথম সেটআপ", "First set-up")), h(".dots", { role: "img", "aria-label": say(`${now.steps.length} ধাপের ${i + 1}`, `Step ${i + 1} of ${now.steps.length}`) }, ...now.steps.map((s) => h("i", { "data-how": s.how, "data-now": String(s.id === now.now), title: pick(s) }))), round("close", say("পরে করব", "Later"), close)),
      h(".step_", null, h("i.sign", null, icon(SIGN[now.now] || "good")), h(".", null, h("h3", null, pick(now.title)), h("p", null, pick(now.say)))),
      ...ways(), now.error ? h("p.told.bad", null, now.error) : "");
    const key = card.querySelector("#ready-key"); if (key && typed) key.value = typed; if (key && typing) key.focus();
    now.now && !busy ? light(card.querySelector(".pair .pri, .pair button")) : light(null);
  }
  function open(speak = true) {
    if (!card) (card = kit.h("section", { id: "ready", role: "dialog", "aria-label": "Set-up" })), document.body.append(card), matchMedia("(prefers-reduced-motion: reduce)").matches || card.animate([{ opacity: 0, transform: "translate(-50%, 24px)" }, { opacity: 1, transform: "translate(-50%, 0)" }], { duration: 420, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" });
    said = "", look(speak);
  }
  function close() { clearTimeout(soon), card?.remove(), (card = null), light(null), (proof = null); }

  window.jinn.ready = {
    give(tools) { kit = tools; }, open, close, get on() { return Boolean(card); },
    /** What Jinn was told by voice: open, close, show the place, or press the thing of this step. */
    did(what) { if (what.do === "close") return close(); if (what.live) kit.live(true); if (!card) open(false); else look(false); if (what.do === "act") setTimeout(() => card?.querySelector(".pair .pri")?.click(), 500); },
  };
})();
