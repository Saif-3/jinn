/* Jinn's game board: Game({cols, rows, speed, start, key, tick, draw}). It brings the canvas, the score,
   the start and play-again button, the keys, touch, pause and the best score. */
function Game(rules) {
  "use strict";
  const { cols = 20, rows = 20 } = rules;
  const host = document.querySelector("main.app") || document.body.appendChild(Object.assign(document.createElement("main"), { className: "app" }));
  host.insertAdjacentHTML("beforeend", `<div class="row spread"><span>Score <b class="number" style="font-size:1.4rem" data-score>0</b></span><small data-best></small></div><div class="play"><canvas width="${cols * 32}" height="${rows * 32}" tabindex="0" aria-label="Game board"></canvas><div class="over"><strong>${document.title || "Ready?"}</strong><small data-say>Arrow keys or WASD</small><button type="button" class="main">Start</button></div></div><div class="pad">${["", "Up", "", "Left", "Down", "Right"].map((k) => (k ? `<button type="button" data-key="${k}" aria-label="${k}">${{ Up: "↑", Left: "←", Down: "↓", Right: "→" }[k]}</button>` : "<span></span>")).join("")}</div>`);
  const board = host.querySelector(".play canvas"), over = host.querySelector(".over"), pen = board.getContext("2d");
  const css = getComputedStyle(document.documentElement), store = `best-${document.title}`;
  const colour = (name) => ({ accent: css.getPropertyValue("--accent"), second: css.getPropertyValue("--accent2"), ink: css.getPropertyValue("--ink"), soft: css.getPropertyValue("--soft"), line: css.getPropertyValue("--line"), good: "oklch(0.78 0.17 150)", bad: "oklch(0.7 0.19 25)", gold: "oklch(0.84 0.16 85)" })[name] || name || css.getPropertyValue("--accent");
  let best = 0, last = 0, behind = 0, running = false, score = 0;
  try { best = +localStorage.getItem(store) || 0; } catch {}
  const game = {
    cols, rows, speed: rules.speed || 8, time: 0, keys: new Set(),
    get score() { return score; },
    set score(value) { score = value; host.querySelector("[data-score]").textContent = value; },
    get running() { return running; },
    random: (n) => Math.floor(Math.random() * n),
    inside: (x, y) => x >= 0 && y >= 0 && x < cols && y < rows,
    cell(x, y, name, round = 0.28) { pen.fillStyle = colour(name); pen.beginPath(); pen.roundRect(x * 32 + 1.5, y * 32 + 1.5, 29, 29, 29 * round); pen.fill(); },
    dot(x, y, name, size = 0.42) { pen.fillStyle = colour(name); pen.beginPath(); pen.arc(x * 32 + 16, y * 32 + 16, 32 * size, 0, 7); pen.fill(); },
    box(x, y, wide, high, name) { pen.fillStyle = colour(name); pen.beginPath(); pen.roundRect(x * 32, y * 32, wide * 32, high * 32, 6); pen.fill(); },
    text(words, x, y, name = "ink", size = 1) { pen.fillStyle = colour(name); pen.font = `600 ${size * 32}px Inter, system-ui, sans-serif`; pen.textAlign = "center"; pen.textBaseline = "middle"; pen.fillText(words, x * 32 + 16, y * 32 + 16); },
    over(words = "Game over") {
      running = false;
      if (score > best) { best = score; try { localStorage.setItem(store, best); } catch {} }
      show(words, `Score ${score}${score && score === best ? ", your best so far" : ""}`, "Play again");
    },
  };
  const show = (title, say, button) => { over.hidden = false; over.querySelector("strong").textContent = title; over.querySelector("[data-say]").textContent = say; over.querySelector("button").textContent = button; host.querySelector("[data-best]").textContent = best ? `Best ${best}` : ""; };
  const paint = () => { pen.clearRect(0, 0, board.width, board.height); rules.draw?.(game); };
  const start = () => { game.score = 0; game.time = 0; game.speed = rules.speed || 8; rules.start?.(game); running = true; over.hidden = true; last = performance.now(); behind = 0; board.focus({ preventScroll: true }); paint(); requestAnimationFrame(loop); };
  const loop = (now) => {
    if (!running) return;
    behind = Math.min(behind + (now - last) / 1000, 0.25); last = now;
    while (running && behind >= 1 / game.speed) { behind -= 1 / game.speed; game.time += 1 / game.speed; rules.tick?.(game); }
    paint();
    if (running) requestAnimationFrame(loop);
  };
  const names = { ArrowUp: "Up", ArrowDown: "Down", ArrowLeft: "Left", ArrowRight: "Right", w: "Up", s: "Down", a: "Left", d: "Right", " ": "Space", Enter: "Enter" };
  const press = (name) => { if (running) rules.key?.(game, name); };
  addEventListener("keydown", (event) => {
    const name = names[event.key] || names[event.key.toLowerCase()] || event.key;
    if (/^Arrow| /.test(event.key)) event.preventDefault();
    if (!running) { if (["Enter", "Space"].includes(name) && event.target.tagName !== "BUTTON") start(); return; }
    game.keys.add(name); press(name);
  });
  addEventListener("keyup", (event) => game.keys.delete(names[event.key] || names[event.key.toLowerCase()] || event.key));
  host.querySelector(".pad").addEventListener("pointerdown", (event) => { const key = event.target.closest("[data-key]")?.dataset.key; if (key) press(key); });
  board.addEventListener("pointerdown", (event) => { const r = board.getBoundingClientRect(); if (running) rules.click?.(game, Math.floor(((event.clientX - r.left) / r.width) * cols), Math.floor(((event.clientY - r.top) / r.height) * rows)); });
  over.querySelector("button").addEventListener("click", start);
  rules.start?.(game); paint();
  return game;
}
