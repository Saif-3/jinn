/* Jinn watches his hands and teaches him while he does it: which finger is wrong, whether the hand is too
   far away or half outside, when a sign is understood, when it clicked. One sign after the other, each
   tried out on something real. The same eyes help with the face: he sees himself, a frame shows where his
   head should be, and one short sentence says what to change. Pictures of him only pass through. */
(() => {
  "use strict";
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let kit = null;
  const BONES = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [5, 9, 10, 11, 12], [9, 13, 14, 15, 16], [13, 17, 18, 19, 20], [0, 17]];
  const FINGERS = [["thumb", "বুড়ো আঙুল"], ["index finger", "তর্জনী"], ["middle finger", "মাঝের আঙুল"], ["ring finger", "অনামিকা"], ["little finger", "কনিষ্ঠা"]];
  const say = (en, bn) => (kit?.bn() ? bn : en);

  // ── What a hand shows, measured as hands.py does it ───────────────────
  function measure(p, tall = 0.75) {
    const far = (a, b) => Math.hypot(p[a][0] - p[b][0], (p[a][1] - p[b][1]) * tall), palm = Math.max(1e-4, far(0, 9), 1.25 * far(5, 17));
    const raw = [8, 12, 16, 20].map((tip) => far(tip, 0) / far(tip - 2, 0)), out = raw.map((v) => v / mine_.straight);
    const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
    return { raw, palm, out, long: out.map((v) => v > 1), pinch: far(4, 8) / palm, pinch2: far(4, 12) / palm, thumb: far(4, 5) / palm, box: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] };
  }
  /** What is wrong with where the hand is, or nothing. */
  function place(m, dark) {
    if (dark) return say("It is too dark. Turn a light on", "খুব অন্ধকার, আলো জ্বালান");
    if (!m) return say("Hold your hand up in front of the camera", "হাতটা ক্যামেরার সামনে তুলুন");
    if (m.palm < 0.085) return say("Your hand is too far away. Come closer", "হাত অনেক দূরে, একটু কাছে আনুন");
    if (m.palm > 0.42) return say("Too close. Move your hand back a little", "বেশি কাছে, হাত একটু পেছনে নিন");
    const [l, t, r, b] = m.box;
    if (l < 0.015) return say("Half of your hand is outside. Move it to the right", "হাতের অর্ধেক বাইরে, ডানে সরান");
    if (r > 0.985) return say("Half of your hand is outside. Move it to the left", "হাতের অর্ধেক বাইরে, বাঁয়ে সরান");
    if (t < 0.01) return say("Your fingertips are outside. Lower your hand", "আঙুলের ডগা বাইরে, হাত নামান");
    if (b > 1.04) return say("Raise your hand a little", "হাতটা একটু উপরে তুলুন");
    return "";
  }
  /** Which fingers do not fit the sign: list of finger numbers, and one sentence. want: "01000", "pinch" or "pinch2". */
  function wrong(m, want) {
    if (want === "pinch" || want === "pinch2") {
      const gap = want === "pinch" ? m.pinch : m.pinch2, i = want === "pinch" ? 1 : 2;
      if (gap < mine_.pinch) return [[], ""];
      return [[0, i], gap > 0.6 ? say(`Bring your thumb to your ${FINGERS[i][0]}`, `বুড়ো আঙুলটা ${FINGERS[i][1]}র কাছে আনুন`) : say("Nearly. Let the two tips touch", "প্রায় হয়েছে, দুই ডগা ছোঁয়ান")];
    }
    const bad = [];
    for (let i = 1; i < 5; i++) if (m.long[i - 1] !== (want[i] === "1")) bad.push(i);
    if (want === "10001" && m.thumb < 0.55) bad.unshift(0);
    if (!bad.length) return [[], ""];
    const i = bad[0], out = want[i] === "1";
    return [bad, bad.length > 2 ? (want === "00000" ? say("Close your whole hand", "পুরো হাতটা মুঠো করুন") : want === "11111" ? say("Open your whole hand, fingers apart", "পুরো হাতটা খুলুন, আঙুল ছড়িয়ে") : say(`Only ${want === "01000" ? "the index finger" : want === "01100" ? "index and middle finger" : "these fingers"} stretched, the others folded`, `শুধু ${want === "01000" ? "তর্জনী" : want === "01100" ? "তর্জনী আর মাঝের আঙুল" : "এই আঙুলগুলো"} সোজা, বাকিগুলো ভাঁজ`)) : say(`${out ? "Stretch" : "Fold"} your ${FINGERS[i][0]}`, `${FINGERS[i][1]} ${out ? "সোজা করুন" : "ভাঁজ করুন"}`)];
  }
  let pair_ = {};
  // ── His own way of making the signs ──────────────────────────────────
  // The lesson and the work are judged by the same program (hands.py). When a sign of his is nearly right again and again,
  // the measure moves to him, not he to the measure, and it is kept for all later work.
  let mine_ = { pinch: 0.25, straight: 1.13, throw: 0.24 }, tried = [], path_ = [], opens = [], folds = [];
  function learn(now, m, step) {
    if (now.mine) mine_ = now.mine;
    if (!m) return void (path_ = []);
    const t = performance.now(), hand = now.hands[0], waited = t - since;
    if (step.want === "11111" && now.awake && m.long.every(Boolean)) opens.push(Math.min(...m.raw)), opens.length > 60 && opens.shift();
    if (step.want === "00000" && !m.long.some(Boolean)) folds.push(Math.max(...m.raw)), folds.length > 60 && folds.shift();
    if (step.want.startsWith("pinch")) {
      const gap = step.want === "pinch2" ? m.pinch2 : m.pinch;
      tried.push([t, gap]), (tried = tried.filter((x) => t - x[0] < 3500));
      const nearest = Math.min(...tried.map((x) => x[1]));
      if (waited > 4000 && nearest > mine_.pinch && nearest < 0.4 && tried.filter((x) => x[1] < nearest * 1.2).length > 3) take({ pinch: nearest * 1.18 });
    }
    if (step.want === "11111" && step.practice) {
      path_.push([t, hand[9][0], hand[9][1]]), (path_ = path_.filter((x) => t - x[0] < 260));
      const far = Math.max(Math.abs(path_.at(-1)[1] - path_[0][1]), Math.abs(path_.at(-1)[2] - path_[0][2]) / 1.12);
      if (far > 0.12) tried.push([t, far]);
      tried = tried.filter((x) => t - x[0] < 6000);
      const best = Math.max(0, ...tried.map((x) => x[1]));
      if (waited > 5000 && best > 0.135 && best < mine_.throw) take({ throw: best * 0.88 });
    }
  }
  function take(what) {
    tried = [], (mine_ = { ...mine_, ...what }), kit.sound("yes");
    kit.post("/api/hands", { learn: what }).catch(() => {});
    speak(say("I learned how you do it. Once more, please.", "আপনি কীভাবে করেন শিখে নিলাম। আরেকবার করুন।"), true);
  }
  const middle = (list) => [...list].sort((a, b) => a - b)[list.length >> 1];
  const NAMES = { point: ["Pointing: the pointer follows", "দেখাচ্ছেন: পয়েন্টার চলছে"], pinch: ["Pinched: click, or hold to drag", "চিমটি: ক্লিক, ধরে রাখলে টানা"], pinch2: ["Right click", "রাইট ক্লিক"], two: ["Two fingers: scrolling", "দুই আঙুল: স্ক্রল"], three: ["Three fingers: larger or smaller", "তিন আঙুল: বড় ছোট"], open: ["Open hand: resting", "খোলা হাত: বিশ্রাম"], fist: ["Fist: hold to stop", "মুঠো: ধরে রাখলে থামে"], call: ["Telephone: calls Jinn", "টেলিফোন: জিনকে ডাকে"] };
  /** One line beside the hand, whatever he does: what is understood, or what to change. */
  function line({ hands = [], sides = [], awake, shows, both, other, dark, tall }) {
    const m = hands[0] && measure(hands[0], tall), off = place(m, dark), side = sides[0] ? say(`${sides[0]} hand`, sides[0] === "Left" ? "বাঁ হাত" : "ডান হাত") : "";
    if (off) return off;
    if (!awake) return m.long.every(Boolean) ? say("Hold it open… it wakes up", "খোলা রাখুন… জেগে উঠছে") : say(`${side}: open it to begin`, `${side}: শুরু করতে হাত খুলুন`);
    if (both?.kind === "whole") return say("Both hands hold it: turn, twist, stretch", "দুই হাতে ধরা: ঘোরান, মোচড়ান, টানুন");
    if (both?.kind === "part") return say("The other hand: larger, or turn it", "অন্য হাত: বড় করে, ঘোরায়");
    if (hands[1] && other === "pinch" && shows === "point") return say("Clicked with the other hand", "অন্য হাতে ক্লিক");
    if (hands[1] && shows === "pinch") return say("Now pinch with the other hand too", "এবার অন্য হাতেও চিমটি দিন");
    if (NAMES[shows]) return `${side ? `${side}. ` : ""}${say(...NAMES[shows])}`;
    return say(`${side}: no sign yet. Stretch or fold the fingers clearly`, `${side}: ইশারাটা স্পষ্ট না। আঙুল পুরো সোজা বা পুরো ভাঁজ করুন`);
  }

  // ── The lessons ───────────────────────────────────────────────────────
  // ok(now, m, self): is it done? practice: what stands in the room to try it on.
  const STEPS = [
    { want: "11111", en: ["Wake it up", "Hold your open hand up for half a second. From then on Jinn follows it."], bn: ["জাগানো", "খোলা হাত আধা সেকেন্ড ধরে রাখুন। এরপর থেকে জিন হাত দেখে চলবে।"], ok: (n) => n.awake },
    { want: "01000", en: ["Move the pointer", "Stretch only your index finger and bring the light into the ring."], bn: ["পয়েন্টার চালানো", "শুধু তর্জনী সোজা রেখে আলোটা গোল দাগের ভেতরে আনুন।"], practice: "ring", ok: (n, m, s) => n.shows === "point" && s.inRing() },
    { want: "pinch", en: ["Click", "Point at the button, then touch thumb and index finger together, and let go."], bn: ["ক্লিক", "বাটনের উপর তর্জনী রেখে বুড়ো আঙুল আর তর্জনী ছুঁইয়ে ছেড়ে দিন।"], practice: "button", ok: (n, m, s) => s.clicked },
    { want: "pinch", en: ["Drag", "Pinch on the ball, keep the fingers together, carry it into the cup, then open."], bn: ["টেনে নেওয়া", "বলের উপর চিমটি দিয়ে ধরে রাখুন, বাটিতে নিয়ে আঙুল খুলুন।"], practice: "ball", ok: (n, m, s) => s.dropped },
    { want: "01100", en: ["Scroll", "Index and middle finger stretched, then move the hand up and down."], bn: ["স্ক্রল", "তর্জনী আর মাঝের আঙুল সোজা রেখে হাত উপরে নিচে নিন।"], practice: "list", ok: (n, m, s) => s.scrolled > 160 },
    { want: "pinch2", en: ["Right click", "Point at the button, then touch your thumb with the middle finger."], bn: ["রাইট ক্লিক", "বাটনের উপর তর্জনী রেখে বুড়ো আঙুল আর মাঝের আঙুল ছোঁয়ান।"], practice: "menu", ok: (n, m, s) => s.right },
    { want: "11111", en: ["Next picture, next file", "Open hand, then one quick throw to the side. Go through three pictures."], bn: ["পরের ছবি, পরের ফাইল", "খোলা হাত, তারপর একপাশে দ্রুত ঝটকা। এভাবে তিনটা ছবি পার করুন।"], practice: "pictures", ok: (n, m, s) => s.turned >= 3 },
    { want: "11111", en: ["Put it down, get it back", "Open hand, then a quick throw downwards. The picture goes to the bottom left. A throw upwards brings it back."], bn: ["নামিয়ে রাখা, ফিরিয়ে আনা", "খোলা হাত, তারপর নিচের দিকে দ্রুত ঝটকা। ছবি নিচে বাঁয়ে নেমে যায়। উপরে ঝটকা দিলে ফেরে।"], practice: "pictures", ok: (n, m, s) => s.down && s.up },
    { want: "pinch pinch", two: true, en: ["Both hands: make a picture large", "Pinch with both hands, as if you held the picture at two corners. Pull them apart until it is large."], bn: ["দুই হাতে ছবি বড় করা", "দুই হাতেই চিমটি দিন, যেন ছবির দুই কোণা ধরেছেন। টেনে দূরে নিলে ছবি বড় হয়।"], practice: "pictures", ok: (n, m, s) => s.scale > 1.9 },
    { want: "pinch pinch", two: true, en: ["Both hands: small again", "Pinch with both hands apart, and bring them together."], bn: ["দুই হাতে আবার ছোট করা", "দুই হাত দূরে রেখে চিমটি দিন, তারপর কাছে আনুন।"], practice: "large", ok: (n, m, s) => s.scale < 1.15 },
    { want: "pinch pinch", two: true, en: ["Both hands: turn and stretch", "Pinch with both hands and pull them apart. On the bench that brings everything closer; twisting turns it."], bn: ["দুই হাতে ঘোরানো আর টানা", "দুই হাতেই চিমটি দিয়ে হাত দুটো দূরে টানুন। বেঞ্চে এতে জিনিস কাছে আসে, মোচড়ালে ঘোরে।"], ok: (n, m, s) => s.stretched > 0.25 },
    { want: "11111 11111", two: true, en: ["Both hands: take apart", "Both hands open and close together, then quickly apart. A thing on the bench comes apart."], bn: ["দুই হাতে খুলে ফেলা", "দুই খোলা হাত কাছাকাছি রেখে দ্রুত দুই দিকে নিন। বেঞ্চের জিনিস খুলে যায়।"], ok: (n, m, s) => s.threw === "spread" },
    { want: "00000", en: ["Stop", "Make a fist and hold it for a second. The hand control rests until you open your hand again."], bn: ["থামানো", "এক সেকেন্ড মুঠো করে রাখুন। আবার হাত খোলা পর্যন্ত জিন হাত দেখবে না।"], ok: (n) => !n.awake },
  ];
  let box = null, yard = null, pen, mirror = null, at = 0, held = 0, since = 0, spoke = "", spokeAt = 0, self = null, words, tip, dots, sign, meter, first_ = [0], stretch0 = null;

  async function open(from = 0) {
    if (box) return;
    const { h, round, pill } = kit;
    if (kit.small()) kit.setShape("full");
    if (!(await kit.useHands(true, true))) return;
    kit.post("/api/hands", { show: true }).catch(() => {});
    const canvas = h("canvas", { width: "480", height: "360", "aria-label": "What the camera sees" });
    pen = canvas.getContext("2d");
    words = h("div.said", { "aria-live": "polite" }), tip = h("p.tip"), dots = h(".dots"), sign = h(".sign"), meter = h("i");
    box = h("aside.surface", { id: "coach", "aria-label": "Lesson for your hands" },
      h("header", null, h("b", null, say("Your hands, step by step", "হাতের ইশারা, ধাপে ধাপে")), round("close", "Close", close)),
      h(".mirror", null, canvas, h("span.now")), h(".line", null, meter), h(".task", null, sign, words), tip,
      h("footer", null, pill("sec.sm", say("Before", "আগেরটা"), () => go(at - 1)), dots, pill("sec.sm", say("Skip", "পরেরটা"), () => go(at + 1))));
    yard = h("section", { id: "yard", "aria-label": "To try it out" });
    document.body.append(yard, box);
    calm || box.animate([{ opacity: 0, transform: "translateX(40px)" }, { opacity: 1, transform: "none" }], { duration: 420, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" });
    go(from);
  }
  function close() {
    if (!box) return;
    kit.post("/api/hands", { show: false }).catch(() => {});
    box.remove(), yard.remove(), (box = yard = null);
  }
  function go(n) {
    if (n >= STEPS.length) return finish();
    at = Math.max(0, n), held = 0, tried = [], since = performance.now(), first_ = null, stretch0 = null;
    const { h } = kit, step = STEPS[at], [title, about] = kit.bn() ? step.bn : step.en;
    self = { right: false, turned: 0, scale: 1, down: false, up: false, clicked: false, dropped: false, scrolled: 0, threw: "", stretched: 0, inRing: () => false };
    words.replaceChildren(h("h3", null, title), h("p", null, about));
    sign.replaceChildren(kit.sign(step.want));
    dots.replaceChildren(...STEPS.map((_, i) => h("button", { class: i < at ? "done" : i === at ? "on" : "", "aria-label": (kit.bn() ? STEPS[i].bn : STEPS[i].en)[0], "data-tip": (kit.bn() ? STEPS[i].bn : STEPS[i].en)[0], onclick: () => go(i) })));
    practice(step.practice);
    speak(about, true);
  }
  function finish() {
    const { h, pill } = kit;
    // Between his straight and his folded finger lies the measure for "stretched".
    if (opens.length > 8 && folds.length > 4 && middle(opens) - middle(folds) > 0.12) kit.post("/api/hands", { learn: { straight: (middle(opens) + middle(folds)) / 2 } }).catch(() => {});
    practice();
    words.replaceChildren(h("h3", null, say("You can do it all", "সব শিখে গেছেন")), h("p", null, say("Try it on the bench: take a car apart with your hands.", "এবার বেঞ্চে চেষ্টা করুন: হাত দিয়ে একটা গাড়ি খুলে দেখুন।"))), sign.replaceChildren(), (tip.textContent = "");
    dots.replaceChildren(...STEPS.map(() => h("i.done")));
    words.append(pill("sec.sm", say("Usual measures again", "সাধারণ মাপে ফিরি"), () => kit.post("/api/hands", { learn: null }).catch(() => {})), pill("sec.sm", say("From the start", "আবার শুরু থেকে"), () => go(0)), pill("pri.sm", say("To the bench", "বেঞ্চে চলুন"), () => (close(), kit.visit("bench"))));
    speak(say("You can do it all now.", "সব শিখে গেছেন।"), true), (at = STEPS.length);
  }
  /** Something real to try the sign on. */
  function practice(kind) {
    yard.replaceChildren();
    const { h } = kit, mine = self, W = innerWidth - 520, x = 130 + Math.random() * (W - 300), y = 150 + Math.random() * (innerHeight - 430);
    if (kind === "ring") {
      const ring = h(".ring", { style: `left:${x}px;top:${y}px` });
      let on = 0;
      const track = (event) => { if (!ring.isConnected) return removeEventListener("pointermove", track); const b = ring.getBoundingClientRect(), near = Math.hypot(event.clientX - b.x - b.width / 2, event.clientY - b.y - b.height / 2) < b.width / 2; ring.classList.toggle("in", near), (on = near ? on || performance.now() : 0); };
      addEventListener("pointermove", track, { passive: true });
      mine.inRing = () => on && performance.now() - on > 350, yard.append(ring);
    } else if (kind === "button") yard.append(h("button.btn.pri.target", { style: `left:${x}px;top:${y}px`, onclick: (event) => ((mine.clicked = true), event.currentTarget.classList.add("hit")) }, say("Click me", "আমাকে ক্লিক করুন")));
    else if (kind === "ball") {
      const cup = h(".cup", { style: `left:${W - 80}px;top:${innerHeight * 0.52}px` }), ball = h(".ball", { style: `left:${x * 0.5 + 60}px;top:${y}px` });
      let from = null;
      ball.onpointerdown = (event) => { const b = ball.getBoundingClientRect(); (from = [event.clientX - b.x, event.clientY - b.y]), ball.setPointerCapture(event.pointerId), ball.classList.add("held"); };
      ball.onpointermove = (event) => from && ((ball.style.left = `${event.clientX - from[0]}px`), (ball.style.top = `${event.clientY - from[1]}px`));
      ball.onpointerup = () => { from = null, ball.classList.remove("held"); const a = ball.getBoundingClientRect(), b = cup.getBoundingClientRect(); if (Math.hypot(a.x + a.width / 2 - b.x - b.width / 2, a.y + a.height / 2 - b.y - b.height / 2) < b.width * 0.75) (mine.dropped = true), cup.classList.add("full"), ball.remove(); };
      yard.append(cup, ball);
    } else if (kind === "menu") {
      const menu = h(".menu", { style: `left:${x + 40}px;top:${y + 74}px`, hidden: "" }, h("p", null, say("That is the right click", "এটাই রাইট ক্লিক")));
      yard.append(h("button.btn.sec.target", { style: `left:${x}px;top:${y}px`, oncontextmenu: (event) => (event.preventDefault(), (mine.right = true), (menu.hidden = false)) }, say("Right click me", "আমাকে রাইট ক্লিক করুন")), menu);
    } else if (kind === "pictures" || kind === "large") { // drawn here, so that nothing of his has to be opened
      const row = h(".album", null, ...["#2f8dff,#0b2a5c", "#ffbf5e,#7a3b10", "#3fd6a0,#0b4a3a", "#ff7a90,#5c1230", "#b59bff,#2a1c66"].map((c, i) => h(".photo", { style: `background:linear-gradient(160deg,${c})` }, h("b", null, String(i + 1)))));
      const frame_ = h(".frame", { style: `left:${Math.max(70, W / 2 - 300)}px` }, row);
      let place_ = 0;
      mine.scale = kind === "large" ? 2.4 : 1;
      mine.show = () => { row.style.transform = `translateX(${-place_ * 100}%)`; [...row.children].forEach((p, i) => ((p.style.transform = i === place_ ? `scale(${mine.scale})` : ""), (p.style.zIndex = i === place_ ? "1" : ""), (p.style.opacity = i === place_ ? "1" : "0.25"))); frame_.classList.toggle("away", mine.down && !mine.up); };
      mine.turn = (by) => ((place_ = (place_ + by + 5) % 5), mine.turned++, mine.show());
      yard.append(frame_), mine.show();
    } else if (kind === "list") {
      const list = h(".scrolls", { style: `left:${Math.max(90, W / 2 - 200)}px` }, ...Array.from({ length: 40 }, (_, i) => h("p", null, `${i + 1}`)));
      let before = 0;
      list.onscroll = () => { mine.scrolled += Math.abs(list.scrollTop - before), (before = list.scrollTop); };
      yard.append(list);
    }
  }

  // ── Every picture of the camera ───────────────────────────────────────
  // Two pictures take turns: a picture that is still being unpacked shows nothing, and that was the blinking of 28 Dec 2026.
  let image = new Image(), coming = null;
  function newShot(data) {
    if (coming) return; // the one before is not ready yet; the next one comes in a moment
    const next = (coming = new Image());
    next.onload = () => ((image = next), (coming = null));
    next.onerror = () => (coming = null);
    next.src = `data:image/jpeg;base64,${data}`;
  }
  function see(now) {
    if (!box || at > STEPS.length) return;
    if (now.shot) newShot(now.shot);
    const step = STEPS[at], hands = now.hands || [], m = hands[0] && measure(hands[0], now.tall), wants = (step?.want || "").split(" ");
    let bad = [], text = place(m, now.dark), fits = false;
    if (step && !text) {
      if (step.two && !hands[1]) text = say("I see one hand. Show the other one too", "একটা হাত দেখছি, অন্যটাও দেখান");
      else {
        const all = hands.slice(0, step.two ? 2 : 1).map((hand, i) => wrong(measure(hand, now.tall), wants[i] || wants[0]));
        bad = all.map((a) => a[0]);
        const first = all.findIndex((a) => a[1]);
        text = first < 0 ? "" : step.two ? `${say(`${now.sides?.[first] || ""} hand`, now.sides?.[first] === "Left" ? "বাঁ হাত" : "ডান হাত")}: ${all[first][1]}` : all[first][1];
        fits = first < 0;
        if (step.want === "pinch" && now.awake && now.shows === "point") (text = say("Good. Now bring the two tips together", "ভালো। এবার দুই ডগা ছোঁয়ান")), (bad = [[]]);
        if (fits) text = step.want === "00000" ? say("Hold it…", "ধরে রাখুন…") : step.want === "01100" ? say("Good. Now up and down", "ভালো। এবার উপরে নিচে নিন") : step.practice === "ball" ? say("You have it. Carry it into the cup", "ধরেছেন। বাটিতে নিয়ে যান") : step.practice === "pictures" && !step.two ? (step.ok(now, m, { turned: 3 }) ? say("Good. Now throw it to the side", "ভালো। এবার একপাশে ঝটকা দিন") : self.down ? say("Now throw it up, it comes back", "এবার উপরে ঝটকা দিন, ফিরে আসবে") : say("Good. Now throw it down", "ভালো। এবার নিচের দিকে ঝটকা দিন")) : step.practice === "large" ? say("Good. Now bring them together", "ভালো। এবার দুই হাত কাছে আনুন") : step.two ? say("Good. Now pull them apart", "ভালো। এবার দুই হাত দূরে নিন") : say("Good, hold it", "ভালো, ধরে রাখুন");
      }
      if (!now.awake && at && step.want !== "00000") text = say("Jinn's eye for your hand sleeps. Open your hand first", "হাত দেখা বন্ধ আছে, আগে হাতটা খুলুন");
    }
    if (step && now.event && (first_ ??= now.event[0]) !== now.event[0]) {
      (self.threw = now.event[1]), (first_ = now.event[0]);
      if (now.event[1] === "swipe") self.turn?.(now.event[2] > 0 ? -1 : 1);
      if (now.event[1] === "flick" && self.show) (now.event[2] < 0 ? (self.down = true) : self.down && (self.up = true)), self.show();
    }
    if (step?.two && self.show && now.both?.kind) { if (now.both.id === pair_.id) (self.scale = Math.max(1, Math.min(4, self.scale * Math.exp((now.both.grow - pair_.grow) * 1.35)))), self.show(); pair_ = { ...now.both }; }
    if (step) learn(now, m, step);
    if (step?.two && now.both?.kind === "whole") (stretch0 ??= now.both.grow), (self.stretched = Math.abs(now.both.grow - stretch0));
    else stretch0 = null;
    draw(now, bad, fits);
    if (!step) return;
    tip.textContent = text, (tip.dataset.good = String(fits));
    const done = performance.now() - since > 700 && step.ok(now, m, self);
    held = done ? held + 1 : 0;
    meter.style.width = `${Math.min(100, done ? held * 25 : fits ? 45 : 0)}%`;
    if (held === 4) {
      kit.sound("yes"), (words.querySelector("h3").textContent = say("That is it!", "একদম ঠিক!"));
      const mine = at;
      setTimeout(() => box && at === mine && go(at + 1), 900);
    } else if (text && !fits && performance.now() - since > 5000) speak(text);
  }
  function speak(text, now = false) { // a correction is spoken only when it lasts, and never one over the other
    if (!now && (text === spoke || performance.now() - spokeAt < 6000)) return;
    (spoke = text), (spokeAt = performance.now()), kit.say(text);
  }
  function draw({ hands = [], sides = [], shows = "", awake }, bad, fits) {
    const { width: W, height: H } = pen.canvas;
    pen.clearRect(0, 0, W, H);
    if (image.complete && image.naturalWidth) (pen.globalAlpha = 0.9), pen.drawImage(image, 0, 0, W, H), (pen.globalAlpha = 1);
    else (pen.fillStyle = "#0a1526"), pen.fillRect(0, 0, W, H);
    pen.lineCap = pen.lineJoin = "round";
    hands.forEach((hand, n) => {
      const spot = (i) => [hand[i][0] * W, hand[i][1] * H];
      BONES.forEach((bone, f) => {
        const off = f < 5 && bad[n]?.includes(f);
        for (const [wide, alpha] of [[11, 0.22], [4, 1]]) { pen.strokeStyle = off ? "#ff7b5c" : fits ? "#4fe6a0" : awake ? "#7cd8ff" : "#a9b8d6", (pen.globalAlpha = alpha), (pen.lineWidth = wide), pen.beginPath(), bone.forEach((i, k) => pen[k ? "lineTo" : "moveTo"](...spot(i))), pen.stroke(); }
      });
      pen.globalAlpha = 1, (pen.fillStyle = "#fff");
      for (const i of [4, 8, 12, 16, 20]) pen.beginPath(), pen.arc(...spot(i), 5, 0, 7), pen.fill();
      const [x, y] = spot(0), name = say(sides[n] || "", sides[n] === "Left" ? "বাঁ" : "ডান");
      (pen.font = "600 19px Anek, sans-serif"), (pen.textAlign = "center"), (pen.lineWidth = 5), (pen.strokeStyle = "#000a"), pen.strokeText(name, x, Math.min(H - 8, y + 26)), pen.fillText(name, x, Math.min(H - 8, y + 26));
    });
    box.querySelector(".now").textContent = NAMES[shows] && awake ? say(...NAMES[shows]) : "";
  }

  // ── His face, with himself in the picture ─────────────────────────────
  async function face() {
    const { h, pill, round } = kit;
    if (kit.small()) kit.setShape("full");
    document.getElementById("facing")?.remove();
    const canvas = h("canvas", { width: "480", height: "360", "aria-label": "You, as the camera sees you" }), brush = canvas.getContext("2d"), told = h("h3", { "aria-live": "polite" }, say("The camera starts", "ক্যামেরা চালু হচ্ছে")), points = h(".dots", null, ...[0, 1, 2, 3].map(() => h("i"))), foot = h(".two"), stop = new AbortController();
    const end = () => (stop.abort(), room.remove());
    const room = h("section.glass", { id: "facing", role: "dialog", "aria-label": "Learning your face" }, h("header", null, h("b", null, say("Learning your face", "আপনার মুখ চেনা")), round("close", "Close", end)), h(".mirror", null, canvas), told, points, foot, h("p.tip", null, say("You see yourself as in a mirror. Only numbers are kept, on this computer. No picture is stored or sent.", "আয়নার মতো নিজেকে দেখছেন। শুধু কিছু সংখ্যা এই কম্পিউটারে থাকে, কোনো ছবি রাখা বা পাঠানো হয় না।")));
    document.body.append(room);
    const pic = new Image();
    let step = 0, last = "", lastAt = 0;
    const talk = (text) => { if (text !== last || performance.now() - lastAt > 7000) (last = text), (lastAt = performance.now()), kit.say(text); };
    const paint = ({ box: b, good, have = 0 }) => {
      const W = 480, H = 360;
      brush.clearRect(0, 0, W, H);
      if (pic.naturalWidth) brush.drawImage(pic, 0, 0, W, H);
      brush.save(), (brush.fillStyle = "#030914a6"), brush.beginPath(), brush.rect(0, 0, W, H), brush.ellipse(W / 2, H * 0.5, 104, 138, 0, 0, 7, true), brush.fill("evenodd"), brush.restore();
      brush.lineWidth = 4, (brush.strokeStyle = good ? "#4fe6a0" : "#ffbf5e"), brush.beginPath(), brush.ellipse(W / 2, H * 0.5, 104, 138, 0, 0, 7), brush.stroke();
      if (good) (brush.lineWidth = 9), (brush.strokeStyle = "#4fe6a0"), brush.beginPath(), brush.ellipse(W / 2, H * 0.5, 114, 148, 0, -Math.PI / 2, -Math.PI / 2 + (Math.min(6, have + 1) / 6) * 6.283), brush.stroke();
      if (b) { const [x, y, w, h_] = b; (brush.lineWidth = 2), (brush.strokeStyle = "#ffffffb0"), brush.strokeRect((1 - x - w) * W, y * H, w * W, h_ * H); } // the box comes from the picture that is no mirror
      const way = step === 1 ? -1 : step === 2 ? 1 : 0;
      if (way && !good) { const x = W / 2 + way * 150; (brush.strokeStyle = "#fff"), (brush.lineWidth = 6), (brush.lineCap = "round"), brush.beginPath(), brush.moveTo(x - way * 18, H / 2), brush.lineTo(x + way * 18, H / 2), brush.moveTo(x + way * 4, H / 2 - 15), brush.lineTo(x + way * 19, H / 2), brush.lineTo(x + way * 4, H / 2 + 15), brush.stroke(); }
    };
    try {
      const response = await kit.post("/api/face", { do: "learn" }, stop.signal);
      for await (const now of kit.events(response)) {
        const text = (kit.bn() && now.bn) || now.say;
        if (now.type === "see") {
          if (now.shot) await new Promise((go) => { (pic.onload = pic.onerror = go), (pic.src = `data:image/jpeg;base64,${now.shot}`); });
          if (now.say !== undefined) told.textContent = text, paint(now), now.good || talk(text);
          else paint(paint.last || {});
          if (now.say !== undefined) paint.last = now;
        } else if (now.type === "step") (step = now.n), (told.textContent = text), talk(text), [...points.children].forEach((d, i) => d.classList.toggle("on", i < now.n)), now.n && kit.sound("heard");
        else if (now.type === "end") {
          (told.textContent = text), kit.say(text), kit.sound(now.good ? "yes" : "no");
          [...points.children].forEach((d) => d.classList.toggle("on", now.good));
          if (now.good) kit.known();
          foot.append(pill("sec", say("Close", "বন্ধ"), end), now.good ? "" : pill("pri", say("Try again", "আবার চেষ্টা"), () => (end(), face())));
        }
      }
    } catch { if (!stop.signal.aborted) told.textContent = say("The camera could not be started.", "ক্যামেরা চালু করা গেল না।"); }
  }

  window.jinn.coach = { open, close, see, line, face, measure, wrong, give: (tools) => (kit = tools), get on() { return Boolean(box); }, get step() { return at; } };
})();
