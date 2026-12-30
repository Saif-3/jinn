/* Opens every page, card and window of Jinn in a browser and measures them: grounds that are not glass, words that are cut or lie on
   each other, keys that are too small or have no name. Run with a copy of Jinn on port 8797 (31 December 2026). */
module.exports = async ({ p, say }) => {
  const api = (b) => p.evaluate((b) => fetch("/api/agenda", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) }).then((r) => r.json()), b);
  for (const x of (await p.evaluate(() => fetch("/api/agenda").then((r) => r.json()))).rows) await api({ do: "removed", id: x.id });
  for (const t of ["write the report", "call Rafi tomorrow at 5 pm", "clean the room", "read chapter 4", "pay the bill"]) await api({ do: "add", text: t });
  await p.reload(); await p.waitForTimeout(5500);
  const D = "./audit/"; const only = (process.env.ONLY || "").split(",").filter(Boolean);
  await p.evaluate(() => jinn.ready.close());
  const look = () => p.evaluate(() => {
    const out = [], W = innerWidth, H = innerHeight, seen = (n) => n.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && n.getClientRects().length;
    const alpha = (c) => { const m = /rgba?\(([^)]+)\)/.exec(c) || /color\(srgb ([^)]+)\)/.exec(c); if (!m) return 0; const v = m[1].split(/[ ,\/]+/).map(Number); return v.length > 3 ? v[3] : 1; };
    const name = (n) => { let s = n.tagName.toLowerCase() + (n.id ? "#" + n.id : "") + (n.classList.length ? "." + [...n.classList].slice(0, 2).join(".") : ""); const up = n.parentElement?.closest("[id]"); return (up ? up.id + " > " : "") + s; };
    const panes = (jinn.glass?.shown || []).map((s) => s.node);
    for (const n of document.body.querySelectorAll("*")) {
      if (!seen(n) || n.closest("svg, #words3d, #output, pre, code, textarea, iframe, .xterm")) continue;
      const r = n.getBoundingClientRect(), css = getComputedStyle(n); if (r.width < 1 || r.height < 1 || r.right < 0 || r.bottom < 0 || r.left > W || r.top > H) continue;
      const solid = Math.max(alpha(css.backgroundColor), /gradient/.test(css.backgroundImage) ? 0.9 : 0);
      if (r.width > 170 && r.height > 70 && solid > 0.62 && !/^(BUTTON|IMG|CANVAS|VIDEO|INPUT)$/.test(n.tagName) && !(r.width >= W && r.height >= H)) out.push(["solid", name(n), `${css.backgroundColor} ${css.backgroundImage.slice(0, 50)} ${r.width | 0}x${r.height | 0}${n.hasAttribute("data-over") ? " over" : ""}`]);
      const own = [...n.childNodes].some((c) => c.nodeType === 3 && c.data.trim());
      if (own) {
        const size = parseFloat(css.fontSize); if (size < 12.5) out.push(["small text", name(n), `${size}px “${n.textContent.trim().slice(0, 30)}”`]);
        if (n.scrollWidth > n.clientWidth + 2 && css.overflow !== "visible" && css.textOverflow !== "ellipsis" && n.clientWidth) out.push(["cut", name(n), `“${n.textContent.trim().slice(0, 40)}”`]);
        if ((r.right > W + 2 || r.left < -2) && css.position !== "absolute") out.push(["outside", name(n), `${r.left | 0}..${r.right | 0} “${n.textContent.trim().slice(0, 30)}”`]);
      }
      if (n.tagName === "BUTTON" && (r.height < 26 || r.width < 22) && !n.closest("#dock, .dots")) out.push(["small button", name(n), `${r.width | 0}x${r.height | 0} “${(n.textContent || n.ariaLabel || "").trim().slice(0, 24)}”`]);
      if (n.tagName === "BUTTON" && !(n.textContent.trim() || n.getAttribute("aria-label") || n.title)) out.push(["nameless button", name(n), ""]);
    }
    // Two pieces of text that lie on each other
    const texts = []; const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) { const t = walk.currentNode, n = t.parentElement; if (!t.data.trim() || !n || !seen(n) || n.closest("#words3d, script, style, textarea, pre, code, option")) continue; const q = document.createRange(); q.selectNodeContents(t); const r = q.getBoundingClientRect(); if (r.width < 4 || r.top > H || r.bottom < 0) continue; const cx = r.left + r.width / 2, cy = r.top + r.height / 2, top = document.elementFromPoint(Math.min(W - 1, Math.max(0, cx)), Math.min(H - 1, Math.max(0, cy))); texts.push({ n, r, t: t.data.trim().slice(0, 26), hit: top && (top === n || n.contains(top) || top.contains(n)) }); }
    for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) { const a = texts[i], b = texts[j]; if (a.n === b.n || a.n.contains(b.n) || b.n.contains(a.n) || !(a.hit && b.hit)) continue; const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top); if (w > 6 && h > 6) out.push(["overlap", name(a.n) + " × " + name(b.n), `“${a.t}” “${b.t}”`]); }
    return out;
  });
  const sum = new Map();
  const at = async (where) => { if (only.length && !only.includes(where)) return; const rows = await look(); for (const [k, n, w] of rows) { const key = k + " | " + n; if (!sum.has(key)) sum.set(key, [where, w]); } await p.screenshot({ path: D + where.replace(/\W+/g, "-") + ".jpg", type: "jpeg", quality: 70 }); };
  const js = (f, a) => p.evaluate(f, a).catch((e) => console.log("JS", e.message.slice(0, 120)));
  const go = async (where, what, wait = 2600) => { if (only.length && !only.includes(where)) return; typeof what === "string" ? await say(what, wait) : (await js(what), await p.waitForTimeout(wait)); await js(() => document.querySelector("#sheet[data-kind=setup] .rnd, #sheet .rnd.bare")); await at(where); };
  await at("home");
  await go("tray", () => document.querySelector("#tray").click(), 900); await js(() => document.querySelector("#tray").click());
  await go("space", "show the space"); await go("plans", "show my plans"); await go("plan", () => jinn.plans.open("work"), 1800);
  await go("mind", "open your mind", 3500); await go("bench", "open the workbench", 5000);
  await js(() => {}); await go("report", "show me the report"); await go("manual", "open the manual"); await go("web", "open the web"); await go("edith", "open Edith"); await go("lu", "open LU"); await go("log", "open your log"); await go("trees", "show my trees"); await go("research", "show my research");
  await go("folder", "open downloads", 3500); await go("talk", "open the conversation"); await go("terminal", "open your terminal"); await go("harbour", "open the harbour"); await say("go home", 1500);
  await go("palette", () => dispatchEvent(new KeyboardEvent("keydown", { key: "k", ctrlKey: true, bubbles: true })), 900); await p.keyboard.press("Escape");
  await go("calendar", () => document.querySelector("#clock").click(), 1200); await p.keyboard.press("Escape");
  await js(() => document.querySelector("#gear").click()); await p.waitForTimeout(1200);
  const n = await p.evaluate(() => document.querySelectorAll("#sheet nav button").length); for (let i = 0; i < n; i++) { await js((i) => document.querySelectorAll("#sheet nav button")[i]?.click(), i); await p.waitForTimeout(650); await at("settings " + i); }
  await p.keyboard.press("Escape"); await p.waitForTimeout(400); await p.keyboard.press("Escape");
  await go("setup", () => jinn.ready.open(false), 2200); await js(() => jinn.ready.close());
  const kinds = {}; for (const [k, [w, d]] of sum) { const [a, b] = k.split(" | "); (kinds[a] ||= []).push(`${w}: ${b}  ${d}`); }
  for (const [k, l] of Object.entries(kinds)) { console.log(`== ${k} ${l.length}`); l.slice(0, 45).forEach((x) => console.log("  " + x.slice(0, 210))); }
};
