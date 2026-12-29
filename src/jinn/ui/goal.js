/* The plan of a whole task, beside the Orb while Jinn works at it: every step with its state, the sentence about what it does
   now, and at the end what the examiner found. It goes by itself when the task is done, and stays while something is open. */
(() => {
  "use strict";
  const { scene, stage } = window.jinn;
  let card = null, title, list, line, away = 0, last = "";
  const el = (tag, cls = "", text = "") => { const e = document.createElement(tag); cls && (e.className = cls); text && (e.textContent = text); return e; };
  const lay = () => { const { left } = scene.home(); card.style.left = `${left + 24}px`; };
  function make() {
    card = el("section", "glass"), card.id = "goal", card.setAttribute("aria-label", "The plan");
    title = el("b"), title.dir = "auto", list = el("ol"), line = el("p"), line.dir = "auto", line.setAttribute("aria-live", "polite");
    const shut = el("button", "shut", "×");
    shut.type = "button", shut.setAttribute("aria-label", "Close"), shut.addEventListener("click", hide);
    card.append(shut, title, list, line), document.body.append(card), addEventListener("resize", () => card.hidden || lay());
  }
  function hide() { clearTimeout(away), card && card.classList.remove("on"), setTimeout(() => card && !card.classList.contains("on") && (card.hidden = true), 260); }
  function show(event) {
    if (stage.small?.()) return;
    card || make(), clearTimeout(away);
    if (event.state === "dropped") return hide();
    const bn = /[\u0980-\u09ff]/.test(event.wish);
    title.textContent = event.wish;
    const now = JSON.stringify(event.plan);
    if (now !== last) {
      last = now;
      const old = [...list.children].map((li) => li.dataset.state);
      list.replaceChildren(...event.plan.map((p, i) => {
        const li = el("li", p.state, p.step);
        li.dir = "auto", li.dataset.state = p.state, p.proof && (li.title = p.proof);
        if (old[i] !== undefined && old[i] !== p.state && p.state === "done") li.classList.add("fresh");
        li.append(el("i", "", { open: bn ? "বাকি" : "open", now: bn ? "চলছে" : "now", done: bn ? "হয়েছে" : "done", failed: bn ? "হয়নি" : "not done" }[p.state] || ""));
        return li;
      }));
    }
    const missing = event.missing?.length ? (bn ? "যাচাইয়ে বাকি পেয়েছি: " : "The check found missing: ") + event.missing.map((m) => m.split(":")[0]).join("; ") : "";
    line.textContent = missing || event.question || event.say || { working: line.textContent, paused: bn ? "থেমে আছে। “চালিয়ে যাও” বলুন।" : "Paused. Say “go on”.", done: bn ? "সব হয়েছে, যাচাই করা।" : "All done, and checked.", partly: bn ? "একটা অংশ বাকি।" : "A part is still open.", failed: bn ? "পুরোটা হয়নি।" : "It did not work out." }[event.state] || "";
    card.dataset.state = event.state, card.hidden = false, lay();
    requestAnimationFrame(() => card.classList.add("on"));
    if (event.state === "done") away = setTimeout(hide, 14000);
  }
  window.jinn.goal = { show, hide, paused: () => card && !card.hidden && card.dataset.state === "working" && ((card.dataset.state = "paused"), (line.textContent = /[\u0980-\u09ff]/.test(title.textContent) ? "থেমে আছে। “চালিয়ে যাও” বলুন।" : "Paused. Say “go on”.")) };
})();
