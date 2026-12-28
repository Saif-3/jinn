/* Jinn's page kit: movement. Everything also works without it. */
(() => {
  "use strict";
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const all = (q, from = document) => [...from.querySelectorAll(q)];
  const root = document.documentElement;
  const css = (name) => getComputedStyle(root).getPropertyValue(name).trim();
  const nav = document.querySelector(".nav");
  if (!calm) root.classList.add("motion");
  // Words one after another
  for (const box of all("[data-words]")) {
    let i = 0;
    const split = (node) => {
      for (const child of [...node.childNodes]) {
        if (child.nodeType === 3) child.replaceWith(...child.textContent.split(/(\s+)/).filter(Boolean).map((part) => {
          if (/^\s+$/.test(part)) return document.createTextNode(part);
          const word = document.createElement("span");
          word.className = "w";
          word.style.setProperty("--i", i++);
          word.textContent = part;
          return word;
        }));
        else if (child.nodeType === 1 && child.tagName !== "BR") split(child);
      }
    };
    if (!calm) split(box);
  }
  for (const group of all("[data-each]")) [...group.children].forEach((child, i) => { child.dataset.in ||= "up"; child.style.setProperty("--i", i % 6); });
  for (const line of all("[data-draw] :is(path, line, circle, rect, polyline, ellipse)")) line.setAttribute("pathLength", 1);
  if (calm) for (const svg of all("svg.moving")) svg.pauseAnimations?.();
  // Numbers that count, text that types itself
  const count = (node) => {
    const to = parseFloat(node.dataset.count), digits = (node.dataset.count.split(".")[1] || "").length, start = performance.now();
    const step = (now) => {
      const t = Math.min(1, (now - start) / 1500);
      node.textContent = (to * (1 - (1 - t) ** 4)).toLocaleString(root.lang || undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
      if (t < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };
  const type = async (node) => {
    const lines = node.dataset.type.split("|");
    if (calm) return (node.textContent = lines[0]);
    const cut = (text) => (Intl.Segmenter ? [...new Intl.Segmenter().segment(text)].map((x) => x.segment) : [...text]);
    for (let n = 0; ; n = (n + 1) % lines.length) {
      const letters = cut(lines[n]);
      for (let i = 0; i <= letters.length; i++) (node.textContent = letters.slice(0, i).join("")), await wait(34 + Math.random() * 46);
      if (lines.length === 1) return;
      await wait(1900);
      for (let i = letters.length; i >= 0; i--) (node.textContent = letters.slice(0, i).join("")), await wait(16);
      await wait(260);
    }
  };
  const wait = (ms) => new Promise((done) => setTimeout(done, ms));
  const seen = new IntersectionObserver((list) => {
    for (const { isIntersecting, target } of list) {
      if (!isIntersecting) continue;
      seen.unobserve(target);
      target.classList.add("is-in");
      if (target.dataset.count) count(target);
      if (target.dataset.type) type(target);
      if ("draw" in target.dataset) setTimeout(() => target.classList.add("is-drawn"), 2300);
    }
  }, { threshold: 0.15, rootMargin: "0px 0px -7% 0px" });
  all("[data-in], [data-words], [data-draw], [data-count], [data-type]").forEach((node) => seen.observe(node));
  // A list that shows one row after another, as if the product were working
  for (const list of all("[data-live]")) {
    const rows = [...list.children];
    let at = 0;
    if (!calm) setInterval(() => { if (document.hidden) return; rows.forEach((row, i) => row.classList.toggle("is-now", i === at)); at = (at + 1) % rows.length; }, +list.dataset.live || 1400);
  }
  for (const pin of all(".pin")) {
    const go = [...pin.querySelector(".go").children], stay = [...pin.querySelector(".stay").children];
    const mark = (n) => { go.forEach((x, i) => x.classList.toggle("is-now", i === n)); stay.forEach((x, i) => x.classList.toggle("is-now", i === Math.min(n, stay.length - 1))); };
    mark(0);
    const eye = new IntersectionObserver((list) => list.forEach((x) => x.isIntersecting && mark(go.indexOf(x.target))), { rootMargin: "-45% 0px -45% 0px" });
    go.forEach((x) => eye.observe(x));
  }
  for (const band of all(".band > div")) {
    const words = [...band.children];
    const copy = () => band.append(...words.map((x) => { const y = x.cloneNode(true); y.setAttribute("aria-hidden", "true"); return y; }));
    for (let n = 0; n < 12 && band.scrollWidth < Math.max(innerWidth, 1400) * 1.1; n++) copy();
    band.append(...[...band.children].map((x) => { const copy = x.cloneNode(true); copy.setAttribute("aria-hidden", "true"); return copy; }));
  }
  // Letters as large as the line allows
  const fills = all("[data-fill]");
  const fill = () => {
    for (const x of fills) {
      const room = x.closest(".wrap").clientWidth, size = parseFloat(getComputedStyle(x).fontSize);
      if (x.scrollWidth) x.style.fontSize = `${Math.min((size * room) / x.scrollWidth, innerHeight * 0.44)}px`;
    }
  };
  if (fills.length) fill(), document.fonts?.ready.then(fill), document.fonts?.addEventListener("loadingdone", fill), addEventListener("resize", fill);
  // Steps on the left, their picture on the right; they go on by themselves until he takes over
  for (const box of all("[data-turns]")) {
    const tabs = all("button", box), views = all("figure", box);
    let at = 0, his = false, visible = false;
    const show = (n) => { at = n; tabs.forEach((x, i) => x.setAttribute("aria-pressed", String(i === n))); views.forEach((x, i) => x.classList.toggle("on", i === n)); };
    tabs.forEach((x, i) => x.addEventListener("click", () => { his = true; show(i); }));
    new IntersectionObserver(([x]) => (visible = x.isIntersecting)).observe(box);
    if (!calm) setInterval(() => !his && visible && !document.hidden && show((at + 1) % tabs.length), 4200);
  }
  // Scrolling: one pass a frame
  const bar = document.body.appendChild(Object.assign(document.createElement("div"), { className: "bar" }));
  const steps = all(".steps"), drift = calm ? [] : all("[data-drift]");
  let due = false;
  const scrolled = () => {
    due = false;
    const y = scrollY, h = innerHeight;
    nav?.classList.toggle("is-scrolled", y > 12);
    bar.style.transform = `scaleX(${y / Math.max(1, root.scrollHeight - h)})`;
    for (const box of steps) { const r = box.getBoundingClientRect(); box.style.setProperty("--seen", Math.max(0, Math.min(1, (h * 0.62 - r.top) / r.height))); }
    for (const box of drift) { const r = box.getBoundingClientRect(); if (r.bottom > -200 && r.top < h + 200) box.style.translate = `0 ${((r.top + r.height / 2 - h / 2) * -(+box.dataset.drift || 0.12)).toFixed(1)}px`; }
  };
  addEventListener("scroll", () => (due ||= (requestAnimationFrame(scrolled), true)), { passive: true });
  addEventListener("resize", scrolled);
  scrolled();
  // The pointer: light on tiles, buttons that lean towards it, pictures that turn
  const mouse = { x: 0.5, y: 0.5 };
  addEventListener("pointermove", (event) => {
    mouse.x = event.clientX / innerWidth; mouse.y = event.clientY / innerHeight;
    const lit = event.target.closest?.(".tile, .btn");
    if (lit) { const r = lit.getBoundingClientRect(); lit.style.setProperty("--x", `${event.clientX - r.left}px`); lit.style.setProperty("--y", `${event.clientY - r.top}px`); }
  }, { passive: true });
  if (!calm && matchMedia("(hover: hover)").matches) {
    for (const node of all("[data-tilt]")) {
      node.style.transition = "transform 0.5s cubic-bezier(0.2, 0.8, 0.2, 1)";
      node.addEventListener("pointermove", (event) => { const r = node.getBoundingClientRect(); node.style.transform = `perspective(1100px) rotateY(${((event.clientX - r.left) / r.width - 0.5) * 9}deg) rotateX(${((event.clientY - r.top) / r.height - 0.5) * -9}deg)`; });
      node.addEventListener("pointerleave", () => (node.style.transform = ""));
    }
    for (const node of all(".btn")) {
      node.addEventListener("pointermove", (event) => { const r = node.getBoundingClientRect(); node.style.transform = `translate(${(event.clientX - r.left - r.width / 2) * 0.16}px, ${(event.clientY - r.top - r.height / 2) * 0.26}px)`; });
      node.addEventListener("pointerleave", () => (node.style.transform = ""));
    }
  }
  // Living backgrounds: <canvas data-scene="aurora | steam | rain | waves | grid | stars | flow">
  const HEAD = "#version 300 es\nprecision highp float;uniform vec2 R,M;uniform float T;uniform vec3 A,B,G;out vec4 o;float h(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5453);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}float f(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return v;}vec3 L(vec3 c,float k){return G.r+G.g+G.b>1.5?(c-G)*min(k*1.6,1.):c*k;}";
  const SCENES = {
    aurora: "vec2 q=u*vec2(1.6,1.);float w=f(q*1.4+vec2(T*.05,T*.03));float c=f(vec2(q.x*2.2+w*1.6,q.y*.55-T*.05));float k=smoothstep(.38,.85,c)*smoothstep(-.1,.75,s.y);col=mix(G,mix(A,B,w),k*.85);",
    steam: "vec2 q=vec2(u.x*2.3-M.x*.25,u.y*1.05-T*.13);float w=f(q*1.25+vec2(0.,T*.02));float c=f(q*vec2(1.5,.8)+1.5*vec2(w,w*.5));float k=pow(smoothstep(.33,.8,c),1.15)*smoothstep(1.15,.1,s.y)*smoothstep(-.1,.3,s.y)*smoothstep(-.1,.75,s.x);col=mix(G,mix(A,B,s.y),k*.9);",
    flow: "vec2 q=u*1.5+(M-.5)*.18;float w=f(q+T*.05);float c=f(q*1.6+2.2*vec2(w,f(q-T*.04)));float t=pow(1.-abs(2.*c-1.),9.);col=mix(G,mix(A,B,w*1.3),t*.75+smoothstep(.55,.95,c)*.35);",
    waves: "col=G;for(float i=0.;i<7.;i++){float y=.18+i*.085+.06*sin(u.x*(2.1+i*.23)+T*(.35+i*.05)+i)+.03*n(vec2(u.x*3.+T*.3,i));float d=abs(s.y-y);col+=L(mix(A,B,i/6.),(.0045/(d+.006))*.32);}",
    grid: "vec2 g=u*22.;vec2 c=abs(fract(g)-.5);float d=length((u-(M-.5)*vec2(R.x/R.y,1.)));float l=smoothstep(.47,.5,max(c.x,c.y));float dot_=smoothstep(.13,.05,length(fract(g)-.5));float p=.5+.5*sin(length(floor(g))*.55-T*1.7);col=G+L(mix(A,B,p),l*.05+dot_*(.10+.65*exp(-d*d*9.)+.35*pow(p,9.)))+L(mix(A,B,s.x),.22*smoothstep(.35,.95,f(u*1.2+T*.03)));",
    stars: "col=G;for(float i=1.;i<4.;i++){vec2 g=u*(9.*i)+vec2(T*.05*i,(M.y-.5)*.4*i);vec2 id=floor(g);float r=h(id+i*7.);vec2 c=fract(g)-.5-.3*vec2(h(id+3.)-.5,h(id+9.)-.5);col+=L(mix(G.r+G.g+G.b>1.5?A:vec3(1.),mix(A,B,r),.6),smoothstep(.09*r,.0,length(c))*step(.62,r)*(.55+.45*sin(T*(1.+r*2.)+r*40.)));}col+=L(mix(A,B,s.x),.16*smoothstep(.3,.95,f(u*1.3+T*.02)));",
    rain: "col=G;for(float i=1.;i<4.;i++){vec2 g=vec2(u.x*(26.*i)+u.y*2.,u.y*(1.6+i*.5)+T*(1.5+i*.45)+h(vec2(floor(u.x*26.*i+u.y*2.),i))*9.);float r=h(floor(g)+i);float l=smoothstep(.5,.0,abs(fract(g.x)-.5)*4.)*smoothstep(0.,.9,fract(g.y))*step(.72,r);col+=L(mix(A,B,r),l*.26/i);}col+=L(B,.22*smoothstep(.45,.9,f(u*1.1+T*.03)));",
  };
  for (const canvas of all("canvas[data-scene]")) {
    const gl = canvas.getContext("webgl2", { antialias: false, powerPreference: "low-power" });
    const body = SCENES[canvas.dataset.scene] || SCENES.flow;
    if (!gl) continue;
    const program = gl.createProgram();
    for (const [kind, text] of [[gl.VERTEX_SHADER, "#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}"], [gl.FRAGMENT_SHADER, `${HEAD}void main(){vec2 s=gl_FragCoord.xy/R;vec2 u=(gl_FragCoord.xy-.5*R)/R.y;vec3 col;${body}col+=(h(gl_FragCoord.xy)-.5)/170.;o=vec4(col,1);}`]]) {
      const shader = gl.createShader(kind);
      gl.shaderSource(shader, text); gl.compileShader(shader); gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) continue;
    gl.useProgram(program); gl.bindVertexArray(gl.createVertexArray());
    const at = Object.fromEntries(["R", "M", "T", "A", "B", "G"].map((k) => [k, gl.getUniformLocation(program, k)]));
    const paint = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
    const rgb = (value) => { paint.fillStyle = value; paint.clearRect(0, 0, 1, 1); paint.fillRect(0, 0, 1, 1); return [...paint.getImageData(0, 0, 1, 1).data].slice(0, 3).map((x) => x / 255); };
    const colours = [rgb(css("--accent")), rgb(css("--accent2")), rgb(css("--bg"))];
    const size = () => { const scale = Math.min(1, 1100 / canvas.clientWidth); canvas.width = Math.max(2, canvas.clientWidth * scale); canvas.height = Math.max(2, canvas.clientHeight * scale); };
    size(); new ResizeObserver(size).observe(canvas);
    let visible = true, mx = 0.5, my = 0.5;
    new IntersectionObserver(([x]) => { visible = x.isIntersecting; if (visible) requestAnimationFrame(draw); }).observe(canvas);
    let waiting = false;
    const draw = (now) => {
      waiting = false;
      mx += (mouse.x - mx) * 0.05; my += (1 - mouse.y - my) * 0.05;
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(at.R, canvas.width, canvas.height); gl.uniform2f(at.M, mx, my); gl.uniform1f(at.T, calm ? 12 : now / 1000 + 12);
      gl.uniform3fv(at.A, colours[0]); gl.uniform3fv(at.B, colours[1]); gl.uniform3fv(at.G, colours[2]);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (visible && !calm && !waiting) (waiting = true), requestAnimationFrame(draw);
    };
  }
})();
