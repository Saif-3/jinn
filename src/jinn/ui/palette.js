/* Ctrl+K: one line to reach everything. What he types is looked for among the views, the settings, what is open or waits in the
   Harbour, and his folders. What is not found is said to Jinn, so Enter always does something. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  window.jinn.makePalette = ({ h, icon, sources, ask, small }) => {
    const t = (en, bn) => window.jinn.tongue?.of(en, bn) ?? en, plain = (s) => s.normalize("NFC").toLowerCase().trim();
    let box = null, rows = [], at = 0, all = [];
    const input = h("input", { id: "palette-find", dir: "auto", spellcheck: "false", autocomplete: "off", role: "combobox", "aria-expanded": "true", "aria-controls": "palette-list", placeholder: t("Go anywhere, or say what to do", "যেখানে যেতে চাও, বা যা করতে চাও"), "aria-label": "Go anywhere" }), list = h("div", { id: "palette-list", role: "listbox" });
    function close() { box?.remove(), (box = null); }
    function mark(i) { at = Math.max(0, Math.min(rows.length - 1, i)); rows.forEach((r, k) => r.node.setAttribute("aria-selected", String(k === at))); rows[at]?.node.scrollIntoView({ block: "nearest" }); }
    /** Words that begin with what he types come first, then those that hold it. */
    function score(one, want) { const names = [one.name, window.jinn.tongue?.tr(one.name) || "", one.more || ""].map(plain), parts = want.split(/\s+/); return parts.every((p) => names.some((n) => n.includes(p))) ? (names[0].startsWith(want) || names[1].startsWith(want) ? 3 : names.some((n) => n.split(/\s+/).some((w) => w.startsWith(parts[0]))) ? 2 : 1) : 0; }
    function draw() {
      const want = plain(input.value), found = (want ? all.map((one) => [score(one, want), one]).filter(([s]) => s).sort((a, b) => b[0] - a[0]).map(([, one]) => one) : all.filter((one) => one.first)).slice(0, 9);
      if (want) found.push({ name: `“${input.value.trim()}”`, sign: "talk", kind: t("Say it to Jinn", "জিনকে বলো"), go: () => ask(input.value.trim()), his: true });
      rows = found.map((one, i) => ({ one, node: h("button.go_", { role: "option", tabindex: "-1", onclick: () => run(i), onpointermove: () => at !== i && mark(i) }, h("i", null, icon(one.sign)), h("span", one.his ? { "data-his": "", dir: "auto" } : { dir: "auto" }, one.name), h("small", null, one.kind)) }));
      list.replaceChildren(...rows.map((r) => r.node)), mark(0);
    }
    function run(i) { const one = rows[i]?.one; close(), one?.go(); }
    async function open() {
      if (small()) return;
      if (box) return close();
      all = sources(), (input.value = "");
      box = h("div", { id: "palette", role: "dialog", "aria-label": "Go anywhere", onpointerdown: (event) => event.target === box && close() }, h(".slab", null, h(".top_", null, icon("find"), input, h("kbd", null, "Esc")), list));
      document.body.append(box), draw(), input.focus();
    }
    input.oninput = draw;
    input.onkeydown = (event) => { const step = { ArrowDown: 1, ArrowUp: -1 }[event.key]; if (step) event.preventDefault(), mark(at + step); else if (event.key === "Enter" && !event.isComposing) event.preventDefault(), run(at); else if (event.key === "Escape") event.stopPropagation(), close(); };
    addEventListener("keydown", (event) => { if ((event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey && event.key.toLowerCase() === "k") event.preventDefault(), event.stopPropagation(), open(); }, { capture: true });
    return { open, close, get on() { return Boolean(box); } };
  };
})();
