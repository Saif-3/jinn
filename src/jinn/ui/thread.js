/* The voice, seen: three soft bands that swell over the bar while somebody talks. Warm when it is
   Saif, light when it is Jinn, each moved by the real tones of that voice. When nobody talks there
   is nothing. The bar itself glows a little with it, so that it is also felt where he writes. */
(() => {
  "use strict";
  const { scene } = window.jinn, canvas = document.getElementById("thread"), pen = canvas.getContext("2d"), bar = document.getElementById("bar");
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const HIS = [[255, 224, 166], [255, 178, 120], [255, 240, 214]], OWN = [[124, 216, 255], [128, 140, 255], [214, 242, 255]];
  let frame = 0, last = 0, clock = 0, loud = 0, seen = 0, who = 0, told = -1;
  const tones = new Float32Array(8);
  const state = () => document.body.dataset.orb || "idle";
  function draw(now) {
    frame = 0;
    if (document.body.dataset.shape === "small") return;
    const dt = Math.min(0.05, (now - last) / 1000 || 0.016), is = state(), { mic, voice, bands } = scene.levels, on = is === "listen" || is === "speak" || voice > 0.02;
    last = now, clock += dt * (0.7 + loud * 1.6);
    const to = Math.max(mic, voice);
    loud += (to - loud) * Math.min(1, dt * (to > loud ? 16 : 5));
    seen += ((on ? 0.35 + Math.min(1, loud * 1.8) * 0.65 : 0) - seen) * Math.min(1, dt * 5);
    who += ((voice > 0.02 || is === "speak" ? 1 : 0) - who) * Math.min(1, dt * 7);
    for (let i = 0; i < 8; i++) { const t = to > 0.01 && bands ? bands[i] : 0; tones[i] += (t - tones[i]) * Math.min(1, dt * (t > tones[i] ? 18 : 6)); }
    const glow = Math.round(seen * loud * 40) / 40;
    if (glow !== told) bar.style.setProperty("--voice", (told = glow)), bar.style.setProperty("--hue", who > 0.5 ? "124 216 255" : "255 214 150");
    const ratio = Math.min(devicePixelRatio || 1, 1.5), w = canvas.clientWidth, h = canvas.clientHeight;
    if (canvas.width !== Math.round(w * ratio) || canvas.height !== Math.round(h * ratio)) (canvas.width = Math.round(w * ratio)), (canvas.height = Math.round(h * ratio));
    pen.setTransform(ratio, 0, 0, ratio, 0, 0), pen.clearRect(0, 0, w, h);
    if (seen > 0.01 && w) {
      pen.globalCompositeOperation = "lighter";
      const base = h - 3;
      for (let n = 0; n < 3; n++) {
        const c = HIS[n].map((v, i) => Math.round(v + (OWN[n][i] - v) * who)), pace = clock * (1.3 + n * 0.45) * (n % 2 ? -1 : 1), high = (h - 8) * (0.24 + 0.76 * Math.min(1, loud * 1.5)) * (1 - n * 0.2), points = [];
        for (let x = 0; x <= w; x += 7) {
          const u = x / w, edge = Math.sin(Math.PI * u) ** 1.7, side = Math.abs(u - 0.5) * 2, k = side * 6.99, i = Math.floor(k), tone = tones[i] + ((tones[i + 1] ?? 0) - tones[i]) * (k - i); // low tones in the middle, high ones outside
          const swell = calm ? 0.5 : 0.5 + 0.5 * Math.sin(u * (8 + n * 3.1) + pace * 2 + Math.sin(u * 5 - pace));
          points.push([x, base - edge * high * (0.22 + 0.4 * swell + 0.6 * tone * (0.5 + 0.5 * swell))]);
        }
        const fill = pen.createLinearGradient(0, 0, w, 0), a = seen * (0.5 - n * 0.1);
        for (const [at, k] of [[0, 0], [0.2, 0.6], [0.5, 1], [0.8, 0.6], [1, 0]]) fill.addColorStop(at, `rgba(${c}, ${a * k * 0.42})`);
        pen.beginPath(), pen.moveTo(0, base);
        points.forEach(([x, y], i) => { const [px, py] = points[i - 1] || [x, y]; pen.quadraticCurveTo(px, py, (px + x) / 2, (py + y) / 2); });
        pen.lineTo(w, base), pen.closePath(), pen.fillStyle = fill, pen.fill();
        const line = pen.createLinearGradient(0, 0, w, 0);
        for (const [at, k] of [[0, 0], [0.22, 0.7], [0.5, 1], [0.78, 0.7], [1, 0]]) line.addColorStop(at, `rgba(${c}, ${Math.min(1, a * k * 1.9)})`);
        pen.beginPath(), points.forEach(([x, y], i) => { const [px, py] = points[i - 1] || [x, y]; i ? pen.quadraticCurveTo(px, py, (px + x) / 2, (py + y) / 2) : pen.moveTo(x, y); });
        pen.strokeStyle = line, pen.lineWidth = 1.7 - n * 0.4, pen.stroke();
      }
      pen.globalCompositeOperation = "source-over";
    }
    if (on || seen > 0.01) wake();
  }
  const wake = () => (frame ||= requestAnimationFrame(draw));
  new MutationObserver(wake).observe(document.body, { attributes: true, attributeFilter: ["data-orb", "data-shape"] });
  addEventListener("resize", wake);
  window.jinn.thread = { wake };
})();
