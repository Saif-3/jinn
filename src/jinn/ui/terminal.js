/* The terminal: every command is a block of its own, with who gave it, where, how long it took and how it ended. What
   the program says is coloured by its own colours when it sends some, and otherwise by what stands there: errors,
   warnings, places, numbers. The text itself is never changed. */
(() => {
  "use strict";
  window.jinn = window.jinn || {};
  const WINDOWS = /Win/.test(navigator.platform);
  const ANSI = ["#7f93b5", "#ff8472", "#58d6a3", "#ffcf6e", "#6fb1ff", "#c3a6ff", "#7cd8ff", "#dfe9ff"];
  const span = (kind, text) => { const node = document.createElement("span"); node.className = kind, node.textContent = text; return node; };

  /** A command with its parts told apart: the program, its switches, words in quotes, places, signs. */
  function command(text) {
    const out = [];
    let first = true;
    for (const [piece] of text.matchAll(/\s+|"(?:\\.|[^"])*"?|'[^']*'?|[|&;<>]+|[^\s|&;<>"']+/g)) {
      if (/^\s+$/.test(piece)) { out.push(piece); continue; }
      if (/^[|&;<>]+$/.test(piece)) { out.push(span("t-sign", piece)), (first = !/[<>]/.test(piece)); continue; }
      const kind = /^["']/.test(piece) ? "t-text" : /^\w+=/.test(piece) && first ? "t-name" : first ? "t-prog" : /^-/.test(piece) ? "t-flag" : /^\$/.test(piece) ? "t-name" : /[/\\~]|\.\w{1,6}$/.test(piece) ? "t-path" : /^\d+$/.test(piece) ? "t-num" : "";
      out.push(kind ? span(kind, piece) : piece);
      if (first && !/^(?:sudo|time|env)$/.test(piece) && !/^\w+=/.test(piece)) first = false;
    }
    return out;
  }

  const TONES = [
    [/^\s*(?:error|fatal|failed|failure|traceback|exception|panic|e:|npm err!|\[error\])|\b(?:command not found|no such file|permission denied|not recognized as|cannot find|segmentation fault|\w*Error:)/i, "bad"],
    [/^\s*(?:warn|warning|deprecated|\[warn(?:ing)?\]|w:|hint:|note:)|\bwarning:/i, "warn"],
    [/^\s*(?:ok|done|success|passed|✓|✔|complete[d]?)\b|\b(?:successfully|\d+ passed|up to date|build succeeded)\b/i, "good"],
    [/^\s*(?:#|\/\/|={3,}|-{3,})/, "soft"],
  ];
  const WORDS = /(https?:\/\/[^\s"'<>)]+)|((?:~|\.{0,2})?\/[\w.@~+-]+(?:\/[\w.@~+-]+)*\/?|[A-Z]:\\[^\s"'<>|]+)|("(?:[^"\n]{1,80})"|'(?:[^'\n]{1,80})')|(\b\d+(?:[.,]\d+)*(?:\s?(?:%|[KMGT]i?B?\b|ms\b|s\b))?)/g;
  function plain(text, into) {
    let at = 0;
    for (const m of text.matchAll(WORDS)) {
      if (m.index > at) into.append(text.slice(at, m.index));
      into.append(span(m[1] ? "t-link" : m[2] ? "t-path" : m[3] ? "t-text" : "t-num", m[0]));
      at = m.index + m[0].length;
    }
    into.append(text.slice(at));
  }
  /** One line of what a program says. */
  function line(raw, state) {
    const row = document.createElement("div");
    raw = raw.replace(/\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, "").replace(/\x1b\[[0-9;?]*[A-LN-Zac-ln-z]/g, "");
    if (raw.includes("\r")) raw = raw.replace(/\r+$/, "").split("\r").at(-1); // a line that is written over again and again: its last form
    if (/\x1b\[/.test(raw) || state.color || state.bold) { // the program's own colours
      for (const [i, part] of raw.split(/\x1b\[([0-9;]*)m/).entries()) {
        if (i % 2) for (const [k, code] of (part || "0").split(";").map(Number).entries()) {
          if (code === 0) state.color = "", state.bold = false;
          else if (code === 1) state.bold = true;
          else if (code === 22) state.bold = false;
          else if (code === 39) state.color = "";
          else if (code >= 30 && code <= 37) state.color = ANSI[code - 30];
          else if (code >= 90 && code <= 97) state.color = ANSI[code - 90];
          else if (code === 38 || code === 48) { const all = part.split(";").map(Number); if (code === 38) state.color = all[k + 1] === 2 ? `rgb(${all.slice(k + 2, k + 5)})` : ANSI[all[k + 2] % 8] || ""; break; }
        }
        else if (part) { const node = span("", part); if (state.color) node.style.color = state.color; if (state.bold) node.style.fontWeight = 700; row.append(node); }
      }
      return row;
    }
    const files = /^([-dlbcps][rwxsStT-]{9}[.+@]?)(\s+\d+\s+)(\S+\s+\S+)(\s+[\d.,]+[KMGTP]?)(\s+\w{3}\s+\d+\s+[\d:]+)(\s)(.+)$/.exec(raw);
    if (files) { // a list of files with their rights
      row.append(span("t-dim", files[1] + files[2] + files[3]), span("t-num", files[4]), span("t-dim", files[5]), files[6], span(files[1][0] === "d" ? "t-dir" : files[1][0] === "l" ? "t-link" : /x/.test(files[1]) ? "t-run" : "t-file", files[7]));
      return row;
    }
    const tone = TONES.find(([rule]) => rule.test(raw));
    if (tone) row.className = tone[1];
    plain(raw, row);
    return row;
  }

  const TRY = WINDOWS ? [["Get-ChildItem", "What lies in this folder"], ["systeminfo", "About this computer"], ["ipconfig", "The network"], ["Get-Process | Sort-Object CPU -Descending | Select-Object -First 8", "What works hardest"]]
    : [["ls -la", "What lies in this folder"], ["df -h", "How full the disks are"], ["free -h", "The memory"], ["ps aux --sort=-%cpu | head -8", "What works hardest"]];

  window.jinn.makeTerminal = ({ h, icon, output, prompt, input, run, stop }) => {
    const near = () => output.scrollHeight - output.scrollTop - output.clientHeight < 70, down = () => (output.scrollTop = output.scrollHeight);
    const spent = (ms) => (ms < 950 ? `${Math.max(1, Math.round(ms / 10) * 10)} ms` : ms < 60000 ? `${(ms / 1000).toFixed(1)} s` : `${Math.floor(ms / 60000)} min ${Math.round((ms % 60000) / 1000)} s`);
    function empty() {
      output.replaceChildren(h(".t-empty", null, h("b", null, "Your computer, in words"), h("p", null, "Type a command below. What Jinn runs for you appears here too."), h(".", null, ...TRY.map(([text, what]) => h("button", { onclick: () => run(text) }, h("code", null, ...command(text)), h("small", null, what))))));
    }
    function block(who, text, place) {
      output.querySelector(".t-empty")?.remove();
      const began = performance.now(), body = h(".t-out"), state = {}, mark = h("span.t-state", null, h("i.st.go"), "running"), stick = true;
      const node = h("article.t-block", { "data-who": who }, h("header", null, h("span.t-who", null, who === "jinn" ? "Jinn" : "You"), h("span.t-place", { dir: "ltr" }, place), mark, h("button.t-copy", { "data-tip": "Copy|The command and what came of it", "aria-label": "Copy", onclick: () => copy() }, icon("copy"))), h("pre.t-cmd", null, h("i", null, "❯"), h("code", null, ...command(text))), body);
      let open = null, tail = "", count = 0;
      output.append(node);
      while (output.children.length > 60) output.firstChild.remove();
      if (stick) down();
      async function copy() {
        await navigator.clipboard.writeText(`${text}\n${body.textContent && [...body.children].map((l) => l.textContent).join("\n")}`).catch(() => {});
        node.querySelector(".t-copy").classList.add("yes"), setTimeout(() => node.querySelector(".t-copy")?.classList.remove("yes"), 1100);
      }
      return {
        node,
        write(more) {
          const follow = near(), rows = (tail + more).split("\n");
          tail = rows.pop();
          open?.remove(), (open = null);
          const made = rows.map((row) => line(row, state));
          count += made.length;
          body.append(...made);
          if (tail) body.append((open = line(tail, { ...state })));
          while (body.children.length > 1500) body.firstChild.remove();
          if (follow) down();
        },
        end(code, word = "") {
          const follow = near();
          mark.replaceChildren(h(`i.st.${code ? "no" : "ok"}`), word || (code ? `ended with ${code}` : spent(performance.now() - began)));
          node.dataset.end = code ? "bad" : "good";
          if (!body.childElementCount) body.append(h(".t-none", null, code ? "It said nothing more." : "Done. It had nothing to say."));
          if (follow) down();
        },
      };
    }
    // What he types is coloured while he types: the same words lie coloured under the field.
    const ghost = h("code.t-ghost", { "aria-hidden": "true" });
    input.before(ghost);
    const paint = () => { ghost.replaceChildren(...command(input.value)), (ghost.style.transform = `translateX(${-input.scrollLeft}px)`), input.classList.toggle("has", Boolean(input.value)); };
    for (const kind of ["input", "scroll", "keyup"]) input.addEventListener(kind, paint);
    empty();
    return { block, empty, paint, stop };
  };
  window.jinn.ink = { command, line };
})();
