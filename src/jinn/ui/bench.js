/* The workbench: a thing on the table that he takes apart with the mouse or with his hands.
   Parts are taken, moved, laid aside, put back, added, and made larger or smaller. What lies on
   the table is a list of parts; the phone below is one such list, and Jinn's brain can write
   others. It comes together out of particles, and can be seen in three ways: as it is, as lines
   that show what lies behind, and as the particles themselves. It is a drawing to learn from, not the plan of one real model.
   Drawn with three.js (MIT licence, see LICENSES/three.txt). Loaded only when it is opened. */
(() => {
  "use strict";
  const T = window.THREE;
  const { scene: room, stage } = window.jinn;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Millimetres. z points to him: the screen of the phone is in front. apart: how far a part goes when it is opened.
  const PHONE = {
    name: "Phone",
    asked: "smartphone",
    about: "How a phone is built, in general. Not one real model.",
    parts: [
      { name: "Front glass", about: "Hard glass. It protects the display and lets the light through.", shape: "slab", size: [72, 150, 0.7], round: 10, at: [0, 0, 4.2], apart: [0, 0, 128], color: "#0d1626", glass: 0.35, screen: true },
      { name: "Display", about: "Millions of small lights, red, green and blue. It also feels the finger.", shape: "slab", size: [69, 147, 0.9], round: 9, at: [0, 0, 3.3], apart: [0, 0, 94], color: "#13294f", screen: true },
      { name: "Frame", about: "Aluminium. It holds everything and carries the heat away. The buttons sit in its side.", shape: "frame", size: [74, 152, 7], round: 11, at: [0, 0, 0], apart: [0, 0, 52], color: "#8e9db8", metal: 0.95 },
      { name: "Battery", about: "Stores the energy. The largest and heaviest part. Lithium: never bend or pierce a real one.", shape: "slab", size: [40, 82, 4], round: 3, at: [-10, -18, -0.4], apart: [-16, -6, 0], color: "#1f2b3f", mark: "4500 mAh" },
      { name: "Mainboard", about: "The board that ties all parts together. The chips sit on it.", shape: "board", size: [26, 118, 1], round: 2, at: [21, 10, 0.2], apart: [20, 2, 4], color: "#0e5a48" },
      { name: "Main chip", about: "Processor, graphics and AI in one. Everything is calculated here, so it becomes the warmest part.", shape: "chip", size: [15, 15, 1.4], round: 1, at: [21, 34, 1.5], apart: [46, 14, 14], color: "#20262f", mark: "SoC" },
      { name: "Memory", about: "RAM: what is open now. It forgets when the power goes.", shape: "chip", size: [12, 9, 1.1], round: 0.8, at: [21, 19, 1.4], apart: [50, 5, 14], color: "#262c36", mark: "RAM" },
      { name: "Storage", about: "Flash: photos, apps and files. It keeps them without power.", shape: "chip", size: [12, 14, 1.1], round: 0.8, at: [21, 2, 1.4], apart: [50, -3, 14], color: "#262c36", mark: "FLASH" },
      { name: "Modem", about: "Talks to the mobile network.", shape: "chip", size: [10, 10, 1.1], round: 0.8, at: [21, -15, 1.4], apart: [50, -10, 14], color: "#262c36", mark: "5G" },
      { name: "Power chip", about: "Shares out the energy and watches the charging.", shape: "chip", size: [7, 7, 1], round: 0.6, at: [21, -29, 1.3], apart: [48, -17, 14], color: "#262c36", mark: "PMIC" },
      { name: "Main camera", about: "Lens, a small motor that focuses, and the sensor that catches the light.", shape: "lens", size: [15, 15, 7], at: [-22, 58, -1.6], apart: [-34, 20, -20], color: "#1a212c" },
      { name: "Wide camera", about: "The same with a wider look.", shape: "lens", size: [11, 11, 5.6], at: [-22, 40, -1.4], apart: [-36, 12, -20], color: "#1a212c" },
      { name: "Front camera", about: "For calls and for knowing the face.", shape: "lens", size: [6, 6, 3], at: [0, 68, 1.4], apart: [0, 22, 26], color: "#1a212c", front: true },
      { name: "Speaker", about: "A thin skin that moves air. A second one sits at the ear.", shape: "slab", size: [22, 11, 4], round: 2, at: [20, -64, -0.4], apart: [24, -14, 0], color: "#39445a", holes: true },
      { name: "Vibration motor", about: "A weight that shakes: the small knock you feel.", shape: "slab", size: [16, 9, 3.4], round: 2, at: [-22, -66, -0.4], apart: [-26, -16, 0], color: "#b7803f", metal: 0.8 },
      { name: "USB-C port", about: "Power and data. The plug fits both ways.", shape: "port", size: [10, 7, 3.2], at: [0, -71, 0], apart: [0, -26, 4], color: "#b9c4d6", metal: 0.95 },
      { name: "SIM tray", about: "Holds the card that knows your number.", shape: "slab", size: [9, 15, 1.4], round: 1.6, at: [-31, 14, 0.4], apart: [-44, 8, 10], color: "#aab6cb", metal: 0.9, mark: "SIM" },
      { name: "Charging coil", about: "Copper wire. It takes energy from a pad through the air.", shape: "coil", size: [42, 42, 0.8], at: [0, -8, -2.9], apart: [0, 0, -52], color: "#c98146", metal: 0.85 },
      { name: "Back cover", about: "Glass or plastic, so that radio waves can pass. Metal would stop them.", shape: "slab", size: [72, 150, 0.9], round: 10, at: [0, 0, -4], apart: [0, 0, -96], color: "#31508f", glass: 0.9 },
    ],
  };
  // What can be added depends on what lies there. Sizes are for a thing as long as a phone.
  const BATTERY = { name: "Larger battery", about: "More hours, but more weight.", shape: "slab", size: [46, 96, 5], round: 3, color: "#1f2b3f", mark: "6000 mAh" }, FAN = { name: "Fan", about: "Moves the heat away.", shape: "fan", size: [20, 20, 3], color: "#5e6d88" };
  const SPARE = [
    [/phone|mobile|tablet|ipad/i, [{ name: "Extra chip", about: "A chip of your own. Make it larger or smaller.", shape: "chip", size: [13, 13, 1.4], round: 1, color: "#3a2f6b", mark: "AI" }, BATTERY, { name: "Extra camera", about: "One more eye.", shape: "lens", size: [15, 15, 7], color: "#1a212c" }, FAN]],
    [/laptop|notebook|computer|\bpc\b|macbook|server|console/i, [{ name: "Memory", about: "More RAM: more programs open at once.", shape: "board", size: [66, 28, 1.2], round: 1, color: "#0e5a48", mark: "16 GB" }, { name: "Storage", about: "An M.2 drive for files and programs.", shape: "board", size: [22, 70, 1.4], round: 1, color: "#1d3a63", mark: "1 TB" }, { ...BATTERY, size: [92, 34, 5], mark: "80 Wh" }, FAN]],
    [/\b(?:car|truck|bus|van|jeep|taxi|vehicle|suv|racer)\b/i, [{ name: "Spoiler", about: "Presses the back wheels onto the road at speed.", shape: "slab", size: [58, 9, 2.4], round: 2, color: "#20262f" }, { name: "Roof box", about: "Room for the luggage. It costs a little fuel.", shape: "slab", size: [34, 60, 11], round: 6, color: "#2a3446" }, { name: "Extra lamp", about: "Sees further at night.", shape: "lens", size: [12, 12, 6], color: "#dfe9ff" }, { ...BATTERY, size: [60, 90, 8], mark: "75 kWh" }]],
    [/bike|cycle|scooter/i, [{ name: "Extra lamp", about: "To see and to be seen.", shape: "lens", size: [11, 11, 6], color: "#dfe9ff" }, { ...BATTERY, name: "Battery", about: "Makes it electric.", size: [14, 42, 9], mark: "36 V" }, { name: "Rack", about: "Carries a bag.", shape: "slab", size: [16, 36, 1.6], round: 2, color: "#5e6d88" }]],
    [/house|building|home|hut|tower|cabin|castle/i, [{ name: "Solar panel", about: "Makes power from the sun. South and tilted is best.", shape: "board", size: [44, 26, 1.4], round: 1, color: "#143a78", mark: "400 W" }, { name: "Water tank", about: "Rain is kept for the garden.", shape: "slab", size: [18, 24, 18], round: 7, color: "#3b6a86" }, FAN]],
    [/drone|plane|aircraft|helicopter|robot/i, [{ name: "Camera", about: "Sees from above.", shape: "lens", size: [12, 12, 7], color: "#1a212c" }, { ...BATTERY, size: [26, 50, 8], mark: "5000 mAh" }, { ...FAN, name: "Rotor", about: "One more to lift with.", size: [30, 30, 2.4] }]],
  ];
  const spare = () => (SPARE.find(([kind]) => kind.test(`${thing.name} ${thing.asked || ""}`)) || [0, []])[1].map((s) => { const k = view.size / 150; return { ...s, size: s.size.map((v) => v * k), round: (s.round || 0) * k }; });

  let app = null; // { h, round, note, post }
  let view = null; // renderer, scene, camera …
  let parts = [];
  let thing = PHONE;
  let apart = 0, apartTo = 0;
  let held = null, over = null, chosen = null;
  let frame = 0, last = 0, still = 0;
  const turn = { x: 0.34, y: -0.78, z: 0, tx: 0.34, ty: -0.78, tz: 0, far: 330, to: 330 };
  const ui = {};
  const HINT = "Pull a part to move it, with the right button to turn it. Pull beside it to turn everything. Wheel: larger or smaller. Press a part and ask “what is this?”";

  // ── Shapes ────────────────────────────────────────────────────────────
  function outline(w, h, r, Kind = T.Shape) {
    const s = new Kind(), x = -w / 2, y = -h / 2;
    r = Math.min(r, w / 2, h / 2);
    s.moveTo(x + r, y), s.lineTo(x + w - r, y), s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0), s.lineTo(x + w, y + h - r), s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2);
    s.lineTo(x + r, y + h), s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI), s.lineTo(x, y + r), s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5);
    return s;
  }
  function solid(shape, deep, bevel = 0.25) {
    bevel = Math.min(bevel, deep / 3);
    const body = new T.ExtrudeGeometry(shape, { depth: deep - bevel * 2, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 2, curveSegments: 10 });
    body.translate(0, 0, -deep / 2 + bevel);
    return body;
  }
  const stuff = (color, metal = 0.15, rough = 0.5, more = {}) => new T.MeshStandardMaterial({ color, metalness: metal, roughness: rough, ...more });
  const mesh = (body, look, x = 0, y = 0, z = 0) => {
    const m = new T.Mesh(body, look);
    m.position.set(x, y, z);
    return m;
  };
  function plate(text, w, h, color = "#dbe8ff") {
    const c = document.createElement("canvas");
    c.width = 256, c.height = Math.max(32, Math.round((256 * h) / w));
    const p = c.getContext("2d");
    p.fillStyle = color, p.textAlign = "center", p.textBaseline = "middle";
    p.font = `600 ${Math.min(c.height * 0.5, 400 / text.length)}px Anek, "Noto Sans", sans-serif`;
    p.fillText(text, 128, c.height / 2);
    const t = new T.CanvasTexture(c);
    t.colorSpace = T.SRGBColorSpace;
    return new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false }));
  }
  function screenPicture() {
    const c = document.createElement("canvas");
    c.width = 360, c.height = 768;
    const p = c.getContext("2d"), fade = p.createLinearGradient(0, 0, 200, 768);
    fade.addColorStop(0, "#0b1b45"), fade.addColorStop(0.55, "#1b4fb8"), fade.addColorStop(1, "#4a2f9e");
    p.fillStyle = fade, p.fillRect(0, 0, 360, 768);
    const glow = p.createRadialGradient(180, 330, 0, 180, 330, 150);
    glow.addColorStop(0, "#ffffffee"), glow.addColorStop(0.2, "#8fd6ffaa"), glow.addColorStop(1, "#66d7ff00");
    p.fillStyle = glow, p.fillRect(0, 130, 360, 400);
    p.strokeStyle = "#cfeaff", p.lineWidth = 4, p.beginPath(), p.arc(180, 330, 92, 0, 7), p.stroke();
    p.fillStyle = "#fff", p.textAlign = "center", p.font = "600 58px Anek, sans-serif", p.fillText("Jinn", 180, 580);
    const t = new T.CanvasTexture(c);
    t.colorSpace = T.SRGBColorSpace;
    return t;
  }
  const MAKE = {
    slab(p, g) {
      const [w, h, d] = p.size;
      const look = stuff(p.color, p.metal ?? 0.1, p.metal ? 0.32 : 0.45, p.glass ? { transparent: p.glass < 1, opacity: p.glass, roughness: 0.08, metalness: 0.2 } : {});
      g.add(mesh(solid(outline(w, h, p.round ?? 2), d), look));
      if (p.screen && !p.glass) {
        const face = new T.Mesh(new T.PlaneGeometry(w - 4, h - 4), new T.MeshBasicMaterial({ map: screenPicture(), toneMapped: false }));
        face.position.z = d / 2 + 0.06;
        g.add(face);
      }
      if (p.holes) for (let i = 0; i < 12; i++) g.add(mesh(new T.CylinderGeometry(0.55, 0.55, 0.3, 10).rotateX(Math.PI / 2), stuff("#0a0f18"), -w / 3 + (i % 6) * (w / 7.5), i < 6 ? 1.4 : -1.4, d / 2));
    },
    frame(p, g) {
      const [w, h, d] = p.size, s = outline(w, h, p.round);
      s.holes.push(outline(w - 4.4, h - 4.4, p.round - 2, T.Path));
      g.add(mesh(solid(s, d, 0.9), stuff(p.color, p.metal, 0.28)));
      for (const [y, long] of [[34, 22], [12, 12]]) g.add(mesh(solid(outline(1.2, long, 0.5), 2.6), stuff(p.color, 0.95, 0.2), w / 2 + 0.2, y, 0));
    },
    board(p, g) {
      const [w, h, d] = p.size;
      g.add(mesh(solid(outline(w, h, p.round ?? 2), d), stuff(p.color, 0.1, 0.55)));
      const gold = stuff("#d8b25a", 0.9, 0.3), dark = stuff("#1b2027"), pale = stuff("#c8cfd9", 0.5, 0.4);
      const r = (n) => ((n = Math.sin(n * 91.7) * 43758.5), n - Math.floor(n));
      for (let i = 0; i < 26; i++) { const x = (r(i) - 0.5) * (w - 4), y = (r(i + 50) - 0.5) * (h - 6); g.add(mesh(new T.BoxGeometry(1 + r(i + 9) * 1.6, 0.8 + r(i + 7), 0.7), [gold, dark, pale][i % 3], x, y, d / 2 + 0.3)); }
      for (let i = 0; i < 9; i++) g.add(mesh(new T.BoxGeometry(0.25, h * (0.2 + r(i + 3) * 0.4), 0.08), stuff("#2fae86", 0.4, 0.4), (i / 8 - 0.5) * (w - 3), (r(i + 21) - 0.5) * h * 0.5, d / 2 + 0.02));
    },
    chip(p, g) {
      const [w, h, d] = p.size;
      g.add(mesh(solid(outline(w, h, p.round ?? 0.8), d, 0.18), stuff(p.color, 0.35, 0.42)));
      const pin = new T.BoxGeometry(0.5, 0.9, 0.25), gold = stuff("#d8b25a", 0.95, 0.25);
      for (let i = 0; i < 7; i++) for (const s of [-1, 1]) g.add(mesh(pin, gold, -w / 2 + ((i + 0.5) * w) / 7, s * (h / 2 + 0.2), -d / 3));
      g.add(mesh(new T.CylinderGeometry(0.4, 0.4, 0.1, 12).rotateX(Math.PI / 2), stuff("#8fa3c2"), -w / 2 + 1.6, h / 2 - 1.6, d / 2));
    },
    lens(p, g) {
      const [w, , d] = p.size, r = w / 2, way = p.front ? 1 : -1;
      g.add(mesh(solid(outline(w, w, w * 0.22), d * 0.55), stuff(p.color, 0.4, 0.5)));
      const tube = new T.CylinderGeometry(r * 0.82, r * 0.86, d * 0.5, 40).rotateX(Math.PI / 2);
      g.add(mesh(tube, stuff("#56637c", 0.95, 0.22), 0, 0, way * d * 0.4));
      g.add(mesh(new T.CylinderGeometry(r * 0.64, r * 0.64, d * 0.52, 40).rotateX(Math.PI / 2), stuff("#05070b", 0.2, 0.15), 0, 0, way * d * 0.41));
      const eye = mesh(new T.SphereGeometry(r * 0.52, 28, 16), stuff("#1c3b86", 0.5, 0.04), 0, 0, way * d * 0.56);
      eye.scale.z = 0.35;
      g.add(eye);
    },
    port(p, g) {
      const [w, h, d] = p.size, s = outline(w, d, d / 2);
      s.holes.push(outline(w - 1.2, d - 1.2, (d - 1.2) / 2, T.Path));
      const shell = solid(s, h, 0.2);
      shell.rotateX(Math.PI / 2);
      g.add(mesh(shell, stuff(p.color, 0.95, 0.25)), mesh(new T.BoxGeometry(w - 3.4, h - 1, 0.6), stuff("#10151d")));
    },
    coil(p, g) {
      const r = p.size[0] / 2, wire = stuff(p.color, p.metal ?? 0.85, 0.35);
      for (let i = 0; i < 9; i++) g.add(mesh(new T.TorusGeometry(r - i * r * 0.065, r * 0.024, 8, 64), wire));
      g.add(mesh(new T.CylinderGeometry(r * 1.04, r * 1.04, 0.3, 48).rotateX(Math.PI / 2), stuff("#141a24"), 0, 0, 0.5));
    },
    fan(p, g) {
      const [w, , d] = p.size, s = outline(w, w, 2), hole = new T.Path();
      hole.absarc(0, 0, w * 0.45, 0, Math.PI * 2, true);
      s.holes.push(hole);
      g.add(mesh(solid(s, d), stuff(p.color, 0.5, 0.4)));
      const blades = new T.Group();
      for (let i = 0; i < 9; i++) { const b = mesh(new T.BoxGeometry(w * 0.34, w * 0.09, 0.35), stuff("#c5d3ea", 0.3, 0.4)); b.position.x = w * 0.23; b.rotation.x = 0.6; const arm = new T.Group(); arm.rotation.z = (i / 9) * Math.PI * 2; arm.add(b); blades.add(arm); }
      blades.add(mesh(new T.CylinderGeometry(w * 0.13, w * 0.13, d * 0.9, 24).rotateX(Math.PI / 2), stuff("#2b3546")));
      g.add(blades);
      g.userData.spins = blades;
    },
    ball: (p, g) => g.add(mesh(new T.SphereGeometry(0.5, 32, 20).scale(...p.size), stuff(p.color, p.metal ?? 0.1, 0.4, p.glass ? { transparent: true, opacity: p.glass } : {}))),
    rod: (p, g) => g.add(mesh(new T.CylinderGeometry(0.5, 0.5, 1, 40).scale(p.size[0], p.size[1], p.size[2]), stuff(p.color, p.metal ?? 0.3, 0.4, p.glass ? { transparent: true, opacity: p.glass } : {}))),
    disc: (p, g) => g.add(mesh(new T.CylinderGeometry(0.5, 0.5, 1, 56).rotateX(Math.PI / 2).scale(...p.size), stuff(p.color, p.metal ?? 0.3, 0.4, p.glass ? { transparent: true, opacity: p.glass } : {}))),
    ring: (p, g) => g.add(mesh(new T.TorusGeometry(0.42, 0.09, 14, 56).scale(p.size[0], p.size[1], p.size[2] * 5), stuff(p.color, p.metal ?? 0.6, 0.35))),
  };
  function build(spec, free = false) {
    const group = new T.Group();
    if (spec.body) group.add(...spec.body.map((mesh) => { const m = new T.Mesh(mesh.geometry, mesh.material.clone()); m.material.userData = { real: true }; return m; }));
    else (MAKE[spec.shape] || MAKE.slab)(spec, group);
    if (spec.mark) {
      const sign = plate(spec.mark, spec.size[0] * 0.8, Math.min(spec.size[1], spec.size[0]) * 0.4);
      sign.position.z = spec.size[2] / 2 + 0.12;
      group.add(sign);
    }
    ghosts(group, spec);
    const part = { spec, group, free, home: new T.Vector3(...(spec.at || [0, 0, 0])), way: new T.Vector3(...(spec.apart || [0, 0, 40])), away: new T.Vector3(), pos: new T.Vector3(), speed: new T.Vector3(), big: 1, bigTo: 1, out: false, lift: 0, ghost: 1, spinTo: new T.Quaternion() };
    group.traverse((one) => (one.userData.part = part));
    return part;
  }

  // ── Lines and particles ───────────────────────────────────────────────
  const look = { solid: 0, to: 1, wire: 0, wireTo: 0, dust: 1, dustTo: 0, form: 0, formTo: 1 }; // how much of each is seen
  const uniforms = { uForm: { value: 0 }, uTime: { value: 0 }, uDust: { value: 1 }, uSize: { value: 2 } };
  let dustLook = null, lineLook = null;
  /** Every body also gets its edges, and points strewn evenly over its skin. */
  function ghosts(group, spec) {
    dustLook ||= new T.ShaderMaterial({
      uniforms, transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      vertexShader: `attribute vec3 far; attribute float when; uniform float uForm, uTime, uSize; varying float v;
        void main() { float t = smoothstep(when * 0.55, when * 0.55 + 0.45, uForm); vec3 p = mix(far, position, t);
          p += (1.0 - t) * vec3(sin(uTime * 1.3 + when * 40.0), cos(uTime + when * 31.0), sin(uTime * 0.8 + when * 23.0)) * 6.0;
          p += normal * sin(uTime * 2.0 + when * 60.0) * 0.12; vec4 m = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * m;
          gl_PointSize = uSize * (300.0 / -m.z) * (0.7 + 0.6 * when); v = 0.45 + 0.55 * t; }`,
      fragmentShader: `uniform float uDust; varying float v; void main() { float d = length(gl_PointCoord - 0.5); if (d > 0.5) discard; gl_FragColor = vec4(mix(vec3(0.49, 0.85, 1.0), vec3(1.0, 0.96, 0.88), v * 0.4), (1.0 - d * 1.6) * v * uDust * 1.25); }`,
    });
    lineLook ||= new T.LineBasicMaterial({ color: "#7cd8ff", transparent: true, opacity: 0.12, depthWrite: false, blending: T.AdditiveBlending });
    const bodies = [];
    group.updateMatrixWorld(true);
    group.traverse((one) => one.isMesh && one.geometry.attributes.normal && (one.material.userData.real || !one.material.map) && bodies.push(one));
    const large = spec.size[0] * spec.size[1] + spec.size[1] * spec.size[2] + spec.size[0] * spec.size[2], many = Math.round(Math.min(2600, 220 + large * 0.24));
    const areas = [], tris = [], a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3(), n = new T.Vector3();
    let whole = 0;
    for (const one of bodies) {
      const g = one.geometry, at = g.attributes.position, index = g.index, count = index ? index.count : at.count, step = Math.max(1, Math.floor(count / 3 / 700));
      const turned = one.matrixWorld.clone().premultiply(group.matrixWorld.clone().invert());
      for (let i = 0; i + 2 < count; i += 3 * step) {
        const [x, y, z] = [0, 1, 2].map((k) => (index ? index.getX(i + k) : i + k));
        a.fromBufferAttribute(at, x).applyMatrix4(turned), b.fromBufferAttribute(at, y).applyMatrix4(turned), c.fromBufferAttribute(at, z).applyMatrix4(turned);
        whole += b.clone().sub(a).cross(n.copy(c).sub(a)).length() * step;
        areas.push(whole), tris.push([a.clone(), b.clone(), c.clone()]);
      }
      if (count < 9000 && g.type !== "TorusGeometry") {
        const lines = new T.LineSegments(new T.EdgesGeometry(g, 28), lineLook);
        lines.position.copy(one.position), lines.rotation.copy(one.rotation), lines.scale.copy(one.scale);
        lines.renderOrder = 2;
        one.parent.add(lines);
      }
    }
    const p = [], f = [], w = [], m = [];
    for (let i = 0; i < many && tris.length; i++) {
      const wish = Math.random() * whole;
      let lo = 0, hi = areas.length - 1;
      while (lo < hi) { const mid = (lo + hi) >> 1; areas[mid] < wish ? (lo = mid + 1) : (hi = mid); }
      const [x, y, z] = tris[lo];
      let u = Math.random(), v = Math.random();
      if (u + v > 1) (u = 1 - u), (v = 1 - v);
      const at = x.clone().addScaledVector(y.clone().sub(x), u).addScaledVector(z.clone().sub(x), v), out = y.clone().sub(x).cross(z.clone().sub(x)).normalize();
      p.push(at.x, at.y, at.z), m.push(out.x, out.y, out.z);
      const round = Math.random() * 6.28, far = 60 + Math.random() * 150; // they rise from the plate it stands on
      f.push(Math.cos(round) * far, -110 + Math.random() * 26, Math.sin(round) * far), w.push(Math.random());
    }
    const cloud = new T.BufferGeometry();
    for (const [name, list, size] of [["position", p, 3], ["normal", m, 3], ["far", f, 3], ["when", w, 1]]) cloud.setAttribute(name, new T.Float32BufferAttribute(list, size));
    const points = new T.Points(cloud, dustLook);
    points.frustumCulled = false, points.renderOrder = 3;
    group.add(points);
    group.userData.skins = [];
    group.traverse((one) => { if (one.isMesh) { const mat = one.material; mat.userData.sign = Boolean(mat.map) && !mat.userData.real; mat.userData.full ??= mat.opacity; group.userData.skins.push(mat); } });
  }
  function seen(kind) { // as it is, lines, or particles
    ui.kind = kind;
    Object.assign(look, { to: kind === "solid" ? 1 : kind === "lines" ? 0.05 : 0, wireTo: kind === "solid" ? 0.14 : kind === "lines" ? 0.85 : 0.06, dustTo: kind === "dust" ? 0.95 : 0 });
    ui.ways.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.kind === kind)));
    go();
  }
  /** The plate under the thing: rings and marks, turning slowly while something moves. */
  function plateUnder() {
    const c = document.createElement("canvas");
    c.width = c.height = 1024;
    const p = c.getContext("2d");
    p.translate(512, 512);
    const ring = (r, wide, color, from = 0, to = 6.2832) => (p.strokeStyle = color, p.lineWidth = wide, p.beginPath(), p.arc(0, 0, r, from, to), p.stroke());
    const glow = p.createRadialGradient(0, 0, 0, 0, 0, 500);
    glow.addColorStop(0, "#7cd8ff55"), glow.addColorStop(0.4, "#2f8dff22"), glow.addColorStop(1, "#2f8dff00");
    p.fillStyle = glow, p.fillRect(-512, -512, 1024, 1024);
    ring(486, 3, "#7cd8ffb0"), ring(470, 10, "#7cd8ff22"), ring(330, 2, "#7cd8ff70"), ring(210, 5, "#7cd8ffcc"), ring(196, 1.5, "#7cd8ff60");
    for (let i = 0; i < 5; i++) ring(400, 16, "#2f8dff66", i * 1.2566, i * 1.2566 + 0.7);
    p.strokeStyle = "#f6e7c8b0", p.lineWidth = 3;
    for (let i = 0; i < 4; i++) p.save(), p.rotate(i * 1.5708 + 0.4), p.setLineDash([14, 9]), p.beginPath(), p.arc(0, 0, 268, 0, 0.9), p.stroke(), p.restore();
    p.strokeStyle = "#7cd8ff90", p.lineWidth = 2;
    for (let i = 0; i < 120; i++) p.save(), p.rotate((i / 120) * 6.2832), p.beginPath(), p.moveTo(452, 0), p.lineTo(i % 10 ? 440 : 424, 0), p.stroke(), p.restore();
    const t = new T.CanvasTexture(c);
    t.colorSpace = T.SRGBColorSpace;
    const plate = new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, blending: T.AdditiveBlending, toneMapped: false }));
    plate.rotation.x = -Math.PI / 2;
    return plate;
  }

  /** The floor of the workshop: a wide drawing sheet of fine squares that is lost in the dark, and the shadow of the thing on it. */
  function floor() {
    const draw_ = (size, paint) => { const c = document.createElement("canvas"); c.width = c.height = size; paint(c.getContext("2d"), size); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace, t.anisotropy = 8; return t; };
    const sheet = draw_(2048, (p, n) => {
      for (let i = 0; i <= 64; i++) { const at = (i / 64) * n, main = i % 8 === 0; p.strokeStyle = main ? "#7cd8ff66" : "#5aa2ff24", p.lineWidth = main ? 2.2 : 1.2, p.beginPath(), p.moveTo(at, 0), p.lineTo(at, n), p.moveTo(0, at), p.lineTo(n, at), p.stroke(); }
      for (let i = 0; i <= 8; i++) for (let k = 0; k <= 8; k++) { p.fillStyle = "#cfeeffb0", p.beginPath(), p.arc((i / 8) * n, (k / 8) * n, 4.5, 0, 7), p.fill(); }
      const fade = p.createRadialGradient(n / 2, n / 2, n * 0.08, n / 2, n / 2, n * 0.5);
      fade.addColorStop(0, "#000"), fade.addColorStop(0.45, "#000a"), fade.addColorStop(1, "#0000"), (p.globalCompositeOperation = "destination-in"), (p.fillStyle = fade), p.fillRect(0, 0, n, n);
    });
    const dark = draw_(256, (p, n) => { const g = p.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); g.addColorStop(0, "#000814e0"), g.addColorStop(0.5, "#00081480"), g.addColorStop(1, "#00081400"), (p.fillStyle = g), p.fillRect(0, 0, n, n); });
    const flat = (map, wide, y, more) => { const m = new T.Mesh(new T.PlaneGeometry(wide, wide), new T.MeshBasicMaterial({ map, transparent: true, depthWrite: false, toneMapped: false, ...more })); (m.rotation.x = -Math.PI / 2), (m.position.y = y); return m; };
    const group = new T.Group();
    group.add(flat(sheet, 4.6, -0.012, { blending: T.AdditiveBlending, opacity: 0.8 }), flat(dark, 0.62, -0.006, {}));
    return group;
  }

  // ── Real models (.glb, .gltf, .stl, .obj) ─────────────────────────────
  const DULL = /^(?:object|mesh|node|polygon|cube|cylinder|sphere|plane|group|default|material|untitled|obj|sm|geo|part|lambert|phong|blinn|initialshadinggroup|scene|root|sketchfab|model|collada|visual|mat|none|null)?[\W_\d]*(?:material|mat|\d|sg|group|_|\W)*$/i;
  async function fromModel(what) {
    const data = await (await fetch(what.model)).arrayBuffer(), kind = what.kind || "glb";
    let root;
    if (kind === "stl") root = new T.Mesh(new T.STLLoader().parse(data), new T.MeshStandardMaterial({ color: "#9fb6d6", metalness: 0.5, roughness: 0.45 }));
    else if (kind === "obj") root = new T.OBJLoader().parse(new TextDecoder().decode(data));
    else root = (await new Promise((ok, no) => new T.GLTFLoader().parse(data, "", ok, no))).scene;
    root.updateMatrixWorld(true);
    let bodies = [];
    root.traverse((one) => {
      if (!one.isMesh || !one.geometry.attributes.position) return;
      const g = one.geometry.clone();
      for (const name of Object.keys(g.attributes)) if (!["position", "normal", "uv", "color"].includes(name)) g.deleteAttribute(name);
      g.morphAttributes = {};
      g.applyMatrix4(one.matrixWorld);
      if (!g.attributes.normal) g.computeVertexNormals();
      let named = "";
      for (let up = one; up && !named; up = up.parent) if (up.name && !DULL.test(up.name)) named = up.name;
      const mats = Array.isArray(one.material) ? one.material : [one.material];
      if (!named && mats[0]?.name && !DULL.test(mats[0].name)) named = mats[0].name;
      const mat = mats[0]?.isMeshStandardMaterial ? mats[0] : new T.MeshStandardMaterial({ color: mats[0]?.color || "#9fb6d6", map: mats[0]?.map || null, metalness: 0.35, roughness: 0.5 });
      mat.side = T.DoubleSide;
      for (const kind of ["map", "normalMap", "roughnessMap", "metalnessMap"]) if (mat[kind]) (mat[kind].anisotropy = Math.min(8, view.pen.capabilities.getMaxAnisotropy())), (mat[kind].needsUpdate = true); // pictures on slanted sides stay sharp
      bodies.push({ g, mat, named });
    });
    if (!bodies.length) throw new Error("there is nothing solid in it");
    if (bodies.length < 4) bodies = bodies.flatMap(pieces);
    if (bodies.length < 4) {
      const points = bodies.reduce((sum, one) => sum + one.g.attributes.position.count, 0);
      bodies = bodies.filter((one) => one.g.attributes.position.count > points * 0.004).flatMap((one) => cut(one, Math.round(((what.pieces || 13) * one.g.attributes.position.count) / points)));
    } // welded into one: it is cut where it narrows and bends
    if (what.tint?.length) bodies.forEach((one, i) => (one.mat = new T.MeshStandardMaterial({ color: what.tint[i % what.tint.length], metalness: 0.15, roughness: 0.55, side: T.DoubleSide })));
    const whole = new T.Box3();
    for (const one of bodies) one.g.computeBoundingBox(), (one.box = one.g.boundingBox.clone()), (one.middle = one.box.getCenter(new T.Vector3())), (one.long = one.box.getSize(new T.Vector3()).length()), whole.union(one.box);
    const size = whole.getSize(new T.Vector3()), middle = whole.getCenter(new T.Vector3()), k = 150 / Math.max(size.x, size.y, size.z);
    bodies.sort((a, b) => b.long - a.long);
    const kept = bodies.slice(0, 64).map((one) => ({ ...one, all: [one] })); // small screws stay on the part they belong to
    for (const one of bodies.slice(64)) kept.reduce((best, p) => (p.box.distanceToPoint(one.middle) + p.middle.distanceTo(one.middle) * 0.1 < best[1] ? [p, p.box.distanceToPoint(one.middle) + p.middle.distanceTo(one.middle) * 0.1] : best), [kept[0], Infinity])[0].all.push(one);
    const seen_ = {};
    const list = kept.map((one, i) => {
      const at = one.middle.clone().sub(middle).multiplyScalar(k), way = at.clone();
      if (way.length() < 6) way.set(0, 0, i % 2 ? 1 : -1).multiplyScalar(8);
      way.setLength(way.length() * 0.95 + 26 + (i % 5) * 5);
      let name = (one.named || "Part").replace(/^(?:geometry|node|root|scene|object|world|group|default)[\s_.-]*\d*$/i, "Part").replace(/([a-z])([A-Z])/g, "$1 $2").replace(/[_.-]+/g, " ").replace(/\b(?:lambert|phong|sg|mat|material|mesh|geo|low|high|poly|\d{3,})\b/gi, "").replace(/\s+/g, " ").trim().slice(0, 34) || "Part";
      name = name[0].toUpperCase() + name.slice(1).toLowerCase();
      seen_[name] = (seen_[name] || 0) + 1;
      if (seen_[name] > 1 || name === "Part") name = `${name} ${seen_[name]}`;
      const body = one.all.map(({ g, mat }) => { g.translate(-one.middle.x, -one.middle.y, -one.middle.z), g.scale(k, k, k), g.computeBoundingSphere(); return { geometry: g, material: mat }; });
      const s = one.box.getSize(new T.Vector3()).multiplyScalar(k);
      return { name, about: "", shape: "model", body, size: [s.x, s.y, s.z], at: at.toArray(), apart: way.toArray() };
    });
    return { ...what, from: what.model, model: "", parts: list, about: [`${list.length} parts`, what.credit].filter(Boolean).join(". ") };
  }
  /** One body that is really several: everything that does not touch becomes a part of its own. */
  function pieces({ g, mat, named }) {
    const at = g.attributes.position, index = g.index ? g.index.array : Uint32Array.from({ length: at.count }, (_, i) => i);
    if (index.length > 2.4e6) return [{ g, mat, named }];
    const spots = new Map(), same = new Uint32Array(at.count), up = [];
    g.computeBoundingBox();
    const fine = 1e4 / (g.boundingBox.getSize(new T.Vector3()).length() || 1);
    for (let i = 0; i < at.count; i++) { const key = `${Math.round(at.getX(i) * fine)},${Math.round(at.getY(i) * fine)},${Math.round(at.getZ(i) * fine)}`; let id = spots.get(key); if (id === undefined) spots.set(key, (id = up.length)), up.push(id); same[i] = id; }
    const top = (i) => { while (up[i] !== i) (up[i] = up[up[i]]), (i = up[i]); return i; };
    for (let i = 0; i < index.length; i += 3) { const a = top(same[index[i]]); up[top(same[index[i + 1]])] = a, up[top(same[index[i + 2]])] = a; }
    const groups = new Map();
    for (let i = 0; i < index.length; i += 3) { const id = top(same[index[i]]); let list = groups.get(id); if (!list) groups.set(id, (list = [])); list.push(index[i], index[i + 1], index[i + 2]); }
    if (groups.size < 2 || groups.size > 4000) return [{ g, mat, named }];
    return [...groups.values()].map((list) => {
      const own = new T.BufferGeometry(), old = new Map(), order = [];
      const idx = list.map((i) => { let n = old.get(i); if (n === undefined) old.set(i, (n = order.length)), order.push(i); return n; });
      for (const [name, from] of Object.entries(g.attributes)) { const w = from.itemSize, data = new Float32Array(order.length * w); order.forEach((i, n) => { for (let c = 0; c < w; c++) data[n * w + c] = from.getComponent(i, c); }); own.setAttribute(name, new T.Float32BufferAttribute(data, w)); }
      own.setIndex(idx);
      return { g: own, mat, named };
    });
  }

  /** One closed body cut into pieces, as one would with a saw: where it is thin and where its skin bends inwards.
      A walk over the skin is long across such places, so pieces that are far apart by that walk grow until they meet. */
  function cut({ g, mat, named }, many) {
    const at = g.attributes.position, index = g.index ? g.index.array : Uint32Array.from({ length: at.count }, (_, i) => i), count = index.length / 3;
    if (count < 200 || count > 400000 || many < 2) return [{ g, mat, named }];
    g.computeBoundingBox();
    const size = g.boundingBox.getSize(new T.Vector3()).length() || 1, fine = 2e4 / size, spots = new Map(), same = new Uint32Array(at.count);
    for (let i = 0; i < at.count; i++) { const key = `${Math.round(at.getX(i) * fine)},${Math.round(at.getY(i) * fine)},${Math.round(at.getZ(i) * fine)}`; let id = spots.get(key); if (id === undefined) spots.set(key, (id = spots.size)); same[i] = id; }
    const middle = new Float32Array(count * 3), way = new Float32Array(count * 3), area = new Float32Array(count), a = new T.Vector3(), b = new T.Vector3(), c = new T.Vector3(), n = new T.Vector3();
    for (let f = 0; f < count; f++) {
      a.fromBufferAttribute(at, index[f * 3]), b.fromBufferAttribute(at, index[f * 3 + 1]), c.fromBufferAttribute(at, index[f * 3 + 2]);
      middle.set([(a.x + b.x + c.x) / 3, (a.y + b.y + c.y) / 3, (a.z + b.z + c.z) / 3], f * 3);
      n.copy(b).sub(a).cross(c.sub(a)), (area[f] = n.length() / 2), n.normalize(), way.set([n.x, n.y, n.z], f * 3);
    }
    const edges = new Map(), near = new Int32Array(count * 3).fill(-1), cost = new Float32Array(count * 3), points = spots.size;
    for (let f = 0; f < count; f++) for (let k = 0; k < 3; k++) {
      const p = same[index[f * 3 + k]], q = same[index[f * 3 + ((k + 1) % 3)]], key = Math.min(p, q) * points + Math.max(p, q), other = edges.get(key);
      if (other === undefined) { edges.set(key, f * 3 + k); continue; }
      const o = Math.floor(other / 3), d = [0, 1, 2].map((i) => middle[o * 3 + i] - middle[f * 3 + i]), long = Math.hypot(...d) || 1e-6;
      const turn = 1 - (way[f * 3] * way[o * 3] + way[f * 3 + 1] * way[o * 3 + 1] + way[f * 3 + 2] * way[o * 3 + 2]), inward = way[f * 3] * d[0] + way[f * 3 + 1] * d[1] + way[f * 3 + 2] * d[2] > 1e-9;
      const price = long / size + (inward ? 0.22 * Math.min(1, turn * 1.6) : 0.004 * Math.min(1, turn));
      (near[f * 3 + k] = o), (near[other] = f), (cost[f * 3 + k] = cost[other] = price);
    }
    const far = new Float64Array(count).fill(Infinity), whose = new Int32Array(count).fill(-1);
    const heap = []; // smallest first
    const push = (v, f) => { let i = heap.length; heap.push([v, f]); while (i) { const up = (i - 1) >> 1; if (heap[up][0] <= heap[i][0]) break; [heap[up], heap[i]] = [heap[i], heap[up]], (i = up); } };
    const pop = () => { const top = heap[0], end = heap.pop(); if (heap.length) { heap[0] = end; let i = 0; for (;;) { const l = i * 2 + 1, r = l + 1; let m = i; if (l < heap.length && heap[l][0] < heap[m][0]) m = l; if (r < heap.length && heap[r][0] < heap[m][0]) m = r; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]], (i = m); } } return top; };
    const grow = (f, name) => { (far[f] = 0), (whose[f] = name), push(0, f); while (heap.length) { const [v, x] = pop(); if (v > far[x]) continue; for (let k = 0; k < 3; k++) { const y = near[x * 3 + k]; if (y < 0) continue; const w = v + cost[x * 3 + k]; if (w < far[y]) (far[y] = w), (whose[y] = whose[x]), push(w, y); } } };
    let first = 0; for (let f = 1; f < count; f++) if (middle[f * 3 + 1] > middle[first * 3 + 1]) first = f;
    grow(first, 0), far.fill(Infinity), whose.fill(-1); // the first walk only finds an end to begin with
    grow(first, 0);
    for (let name = 1; name < many; name++) { let best = -1, most = 0; for (let f = 0; f < count; f++) if (far[f] !== Infinity && far[f] > most) (most = far[f]), (best = f); if (best < 0 || most < 0.03) break; grow(best, name); }
    const whole = area.reduce((s, v) => s + v, 0), lists = new Map();
    for (let f = 0; f < count; f++) { const id = Math.max(0, whose[f]); let one = lists.get(id); if (!one) lists.set(id, (one = { faces: [], area: 0 })); one.faces.push(f), (one.area += area[f]); }
    for (const [id, one] of [...lists]) if (one.area < whole * 0.006 && lists.size > 2) { // a crumb goes to the neighbour it touches most
      const touch = new Map(); for (const f of one.faces) for (let k = 0; k < 3; k++) { const y = near[f * 3 + k]; if (y >= 0 && whose[y] !== id) touch.set(whose[y], (touch.get(whose[y]) || 0) + 1); }
      const to = [...touch].sort((x, y) => y[1] - x[1])[0]?.[0]; if (to === undefined || !lists.has(to)) continue;
      lists.get(to).faces.push(...one.faces), (lists.get(to).area += one.area), one.faces.forEach((f) => (whose[f] = to)), lists.delete(id);
    }
    return [...lists.values()].map(({ faces }) => {
      const own = new T.BufferGeometry(), old = new Map(), order = [], idx = [];
      for (const f of faces) for (let k = 0; k < 3; k++) { const i = index[f * 3 + k]; let m = old.get(i); if (m === undefined) old.set(i, (m = order.length)), order.push(i); idx.push(m); }
      for (const [name, from] of Object.entries(g.attributes)) { const w = from.itemSize, data = new Float32Array(order.length * w); order.forEach((i, m) => { for (let q = 0; q < w; q++) data[m * w + q] = from.getComponent(i, q); }); own.setAttribute(name, new T.Float32BufferAttribute(data, w)); }
      own.setIndex(idx);
      return { g: own, mat: mat.clone(), named };
    });
  }

  // ── What he says to it ────────────────────────────────────────────────
  function hear(text) {
    const said = text.normalize("NFC").toLowerCase().replace(/[.,!?।]/g, " ").replace(/\s+/g, " ").trim(), bn = /[\u0980-\u09ff]/.test(said);
    if (said.split(" ").length > 12) return "";
    const named = parts.filter((p) => said.includes(p.spec.name.toLowerCase())).sort((a, b) => b.spec.name.length - a.spec.name.length)[0] || parts.find((p) => p.spec.name.toLowerCase().split(" ").some((w) => w.length > 3 && said.split(" ").includes(w)));
    const part = named || (/\b(?:it|this|that)\b|এটা|এইটা|ওটা/.test(said) ? chosen : null);
    const by = /\b(?:half|180)\b|উল্টা/.test(said) ? Math.PI : /\b(?:little|bit)\b|একটু/.test(said) ? 0.4 : Math.PI / 2, way = /left|বামে|বাঁয়ে/.test(said) ? [-by, 0] : /\bup\b|উপরে/.test(said) ? [0, -by] : /down|নিচে/.test(said) ? [0, by] : [by, 0];
    const does = [
      [/put (?:it |everything |all )?(?:back )?together|assemble|জোড়া লাগাও|জোড়া দাও|একসাথে কর/, () => (parts.forEach((p) => !p.free && (p.away.set(0, 0, 0), p.spinTo.identity(), p.out && putBack(p))), (turn.tz = 0), opened(0), bn ? "জোড়া লাগিয়ে দিলাম।" : "It is together again.")],
      [/(?:take|pull|open) (?:it |everything |all )?apart|explode|খুলে ফেল|আলাদা কর|সব খোল/, () => (opened(1), bn ? "খুলে দিলাম।" : "It is apart.")],
      [/put (?:it|the .+|this) back|ফেরত|আগের জায়গায়/, () => part && (part.out ? putBack(part) : (part.away.set(0, 0, 0), part.spinTo.identity(), go()), bn ? "জায়গামতো বসালাম।" : `${part.spec.name} is in its place again.`)],
      [/take (?:out|away)|remove|take .+ out|বের কর|সরাও|সরিয়ে/, () => part && (aside(part), bn ? "বের করে রাখলাম।" : `${part.spec.name} is out.`)],
      [/only|closely|focus|শুধু|কাছ থেকে/, () => part && (choose(part), closely(true), bn ? "শুধু এটা দেখাচ্ছি।" : `Only the ${part.spec.name}.`)],
      [/bigger|larger|enlarge|zoom in|বড় কর/, () => (part ? (choose(part), larger(part, 1.6)) : ((turn.to *= 0.7), go()), bn ? "বড় করলাম।" : "Larger.")],
      [/smaller|zoom out|ছোট কর/, () => (part ? larger(part, 1 / 1.6) : ((turn.to *= 1.4), go()), bn ? "ছোট করলাম।" : "Smaller.")],
      [/another (?:one|model)|different (?:one|model)|(?:better|next) model|আরেকটা মডেল|অন্য (?:মডেল|একটা)|আরেকটা দেখাও/, () => thing.asked && (another(), bn ? "আরেকটা আনছি।" : "I am getting another one.")],
      [/(?:keep|start) (?:it )?(?:turning|spinning)|(?:turn|spin|rotate) (?:it )?(?:by itself|all the time|forever)|ঘুরতে থাক/, () => part && ((part.turns = true), choose(part), go(), bn ? "ঘুরতে থাকবে।" : "It keeps turning.")],
      [/stop (?:turning|spinning)|ঘোরা (?:বন্ধ|থামাও)/, () => (parts.forEach((p) => (p.turns = false)), choose(chosen), bn ? "থামালাম।" : "Stopped.")],
      [/turn|rotate|spin|ঘোরাও|ঘুরাও/, () => (part ? (choose(part), spin(part, ...way)) : ((turn.ty += way[0]), (turn.tx += way[1]), go()), bn ? "ঘোরালাম।" : "Turned.")],
      [/particles|কণা/, () => (seen("dust"), bn ? "কণায় দেখাচ্ছি।" : "As particles.")], [/\blines?\b|লাইন/, () => (seen("lines"), bn ? "লাইনে দেখাচ্ছি।" : "As lines.")], [/as it is|normal|আগের মতো/, () => (seen("solid"), closely(false), bn ? "আগের মতো।" : "As it is.")],
      [/what is|what's|which|show|কী|কি|দেখাও/, () => named && (choose(named), named.spec.about)], // without a text of its own, the brain looks at it and explains
    ].find(([rule]) => rule.test(said));
    return (does && does[1]()) || "";
  }

  /** The library has many of the same thing. He looks through them until one is good. */
  async function another() {
    const asked = thing.asked;
    if (!asked) return;
    ui.other.disabled = true, ui.other.textContent = "Looking…";
    const next = await app.post("/api/thing", { thing: asked, after: thing.id }).then((r) => r.json()).catch(() => null);
    ui.other.disabled = false, ui.other.textContent = "Another model";
    if (!next?.model) return app.note(next?.error || "The library could not be reached.", true);
    await lay(next);
    setTimeout(() => opened(0.72), calm ? 0 : 2300);
  }

  // ── The table ─────────────────────────────────────────────────────────
  async function lay(what) {
    if (what.model) {
      ui.name.textContent = what.name, ui.about.textContent = "Loading the model…";
      try { what = await fromModel(what); } catch (error) { console.warn("Bench:", error.message); app.note(`That model could not be read: ${error.message}`, true); what = thing.parts ? thing : PHONE; }
    }
    for (const p of parts) view.table.remove(p.group);
    thing = what;
    parts = what.parts.map((spec) => build(spec));
    // Every part at its own place before anything is measured. Measured all in one heap, a suit of thirteen pieces
    // counted as one piece, and the plate came to float small behind its knees (28 Dec 2026).
    view.table.rotation.set(0, 0, 0), (view.tilt.rotation.z = 0);
    parts.forEach((p) => (p.pos.copy(p.home), p.group.position.copy(p.home), view.table.add(p.group)));
    view.tilt.updateMatrixWorld(true);
    const box = new T.Box3().setFromObject(view.table), size = box.getSize(new T.Vector3()), middle = box.getCenter(new T.Vector3());
    view.size = Math.max(size.x, size.y, size.z) || 150;
    // It stands on the plate: the plate lies under its lowest point, below its middle, and is wide enough for its feet.
    view.under = { y: box.min.y - view.size * 0.004, wide: Math.max(Math.hypot(size.x, size.z) * 0.56, view.size * 0.4) };
    measure();
    turn.to = turn.far = view.size * 2.3;
    turn.tz = 0;
    held = over = null;
    choose(null), closely(false);
    apart = 0;
    Object.assign(look, { solid: 0, wire: 0, dust: 1, form: 0, formTo: 1 }); // it comes together out of particles
    look.until = calm ? 0 : performance.now() + 1500;
    seen("solid");
    view.plate.scale.setScalar(view.under.wide * 2);
    view.plate.position.set(middle.x, view.under.y, middle.z);
    view.ground.scale.setScalar(view.under.wide * 2), view.ground.position.copy(view.plate.position);
    ui.name.textContent = what.name;
    ui.about.textContent = what.about || "";
    ui.other.hidden = !what.asked;
    names(), tray();
    opened(what === PHONE ? 0 : 0.0);
  }
  // How much room it needs, together and opened, whichever way it is turned. A suit of armour stands
  // taller than a phone lies, and opened it is twice as large: on 28 Dec 2026 its head was cut off.
  function measure() {
    view.need = [0, 1].map((open) => {
      let wide = view.under.wide * 0.9, high = Math.abs(view.under.y);
      for (const p of parts) {
        if (p.free || p.out) continue;
        const at = p.home.clone().addScaledVector(p.way, open), s = p.spec.size, r = Math.hypot(s[0], s[2]) / 2;
        wide = Math.max(wide, Math.hypot(at.x, at.z) + r), high = Math.max(high, Math.abs(at.y) + s[1] / 2);
      }
      return { wide, high };
    });
  }
  /** The free part of the picture: between the head line, the tray and the card of a part. */
  function room_() {
    const W = view.wide || 1000, H = view.tall || 700, top = 84, bottom = 104, names_ = apartTo > 0.3 && W > 1200 ? 150 : 0, right = (chosen && W > 900 ? 300 : 24) + names_, left = (ui.list && !ui.list.hidden && W > 1100 ? 240 : 24) + names_;
    return { x: ((left + W - right) / 2 / W) * 2 - 1, y: 1 - ((top + H - bottom) / 2 / H) * 2, w: Math.max(0.3, (W - left - right) / W), h: Math.max(0.3, (H - top - bottom) / H) };
  }
  /** From how far the camera sees all of it inside that room. */
  function away(open) {
    if (!view.need) return view.size * 2.3;
    const tan = Math.tan((view.camera.fov * Math.PI) / 360), free = room_(), [a, b] = view.need, wide = a.wide + (b.wide - a.wide) * open, high = a.high + (b.high - a.high) * open;
    const lean = Math.abs(Math.sin(turn.x)), tall = high * Math.abs(Math.cos(turn.x)) + wide * lean;
    return Math.max(tall / (tan * free.h), wide / (tan * view.camera.aspect * free.w)) * 0.93 + wide * 0.42;
  }
  const target = (p) => (p.free ? p.away : new T.Vector3().copy(p.home).addScaledVector(p.way, apart).add(p.away));
  function opened(x) {
    apartTo = Math.max(0, Math.min(1, x));
    ui.range.value = String(Math.round(apartTo * 100));
    ui.open.textContent = apartTo > 0.5 ? "Put together" : "Take apart";
    go();
  }
  function choose(part) {
    chosen = part;
    ui.card.hidden = !part;
    if (!part && ui.only) closely(false);
    if (part) {
      ui.title.textContent = part.spec.name;
      ui.text.textContent = part.spec.about || "";
      ui.large.textContent = `${Math.round(part.bigTo * 100)}%`;
      ui.selfturn.setAttribute("aria-pressed", String(Boolean(part.turns)));
    }
    names();
    tray();
    go();
  }
  function larger(part, by) {
    part.bigTo = Math.max(0.3, Math.min(5, part.bigTo * by));
    if (part === chosen) ui.large.textContent = `${Math.round(part.bigTo * 100)}%`;
    go();
  }
  /** Turn one part by itself, round the way he looks at it. */
  function spin(part, dx, dy) {
    const eye = view.camera.quaternion, up = new T.Vector3(0, 1, 0).applyQuaternion(eye), side = new T.Vector3(1, 0, 0).applyQuaternion(eye), world_ = view.table.quaternion;
    const q = new T.Quaternion().setFromAxisAngle(up, dx).multiply(new T.Quaternion().setFromAxisAngle(side, dy));
    part.spinTo.premultiply(world_.clone().invert().multiply(q).multiply(world_)).normalize();
    go();
  }
  /** The same round its own axis, x 1: over the top, y 1: like a globe, z 1: like a wheel. */
  const AXES = [new T.Vector3(1, 0, 0), new T.Vector3(0, 1, 0), new T.Vector3(0, 0, 1)];
  function spinBy(part, x, y, z = 0) {
    [x, y, z].forEach((by, i) => by && part.spinTo.premultiply(new T.Quaternion().setFromAxisAngle(AXES[i], by)));
    part.spinTo.normalize(), go();
  }
  /** What two hands do together. whole: they carry everything; part: one holds a part, the other shapes it. */
  function two(d, kind) {
    const part = kind === "part" ? held || chosen : null;
    if (part) {
      if (d.grow) larger(part, Math.exp(d.grow * 1.5));
      if (d.spin) {
        const eye = new T.Vector3(0, 0, 1).applyQuaternion(view.camera.quaternion), q = new T.Quaternion().setFromAxisAngle(eye, -d.spin), base = view.table.getWorldQuaternion(new T.Quaternion());
        part.spinTo.premultiply(base.clone().invert().multiply(q).multiply(base)).normalize();
      }
    } else {
      turn.to = Math.max(view.size * 0.7, Math.min(view.size * 4, turn.to * Math.exp(-d.grow * 1.4)));
      turn.ty += d.x * 4.6, turn.tx += d.y * 3.8, turn.tz -= d.spin;
    }
    go();
  }
  /** Nearly upright again: quite upright. */
  const level = () => { const round = Math.round(turn.tz / 6.2832) * 6.2832; if (Math.abs(turn.tz - round) < 0.16) (turn.tz = round), go(); };

  // ── What he points at, told to the brain ──────────────────────────────
  /** Two small drawings for the eye of the model: the whole with this part glowing, and the part alone.
      Drawn from the model itself; nothing else of the screen is in it. */
  function picture(part) {
    const W = 448, keep = parts.map((p) => [p, p.group.visible, p.group.position.clone(), p.group.quaternion.clone(), p.group.scale.x, p.group.userData.skins.map((m) => [m, m.opacity, m.transparent, m.depthWrite, m.visible, m.emissive?.clone(), m.emissiveIntensity])]);
    const was = { x: view.table.rotation.x, y: view.table.rotation.y, z: view.tilt.rotation.z, dust: uniforms.uDust.value, wire: lineLook.opacity, at: view.camera.position.clone(), aspect: view.camera.aspect, stand: view.stand.visible, far: view.camera.far };
    const paper = document.createElement("canvas"), pen = paper.getContext("2d");
    paper.width = W * 2, paper.height = W;
    pen.fillStyle = "#e9eef6", pen.fillRect(0, 0, W * 2, W);
    view.pen.setPixelRatio(1), view.pen.setSize(W, W, false);
    view.stand.visible = false, uniforms.uDust.value = 0, lineLook.opacity = 0, view.camera.aspect = 1;
    view.table.rotation.set(0.34, -0.78, 0), (view.tilt.rotation.z = 0);
    for (const [p] of keep) {
      if (!p.free) p.group.position.copy(p.home), p.group.quaternion.identity(), p.group.scale.setScalar(1);
      p.group.visible = !p.out || p === part;
    }
    const shot = (left, only) => {
      for (const [p, , , , , skins] of keep) {
        if (only) p.group.visible = p === part;
        for (const [m] of skins) {
          const mine = p === part;
          m.visible = true, m.opacity = mine || only ? 1 : 0.3 * (m.userData.full ?? 1), m.transparent = !mine, m.depthWrite = mine;
          if (m.emissive) m.emissive.set(mine && !only ? "#ff9a1f" : "#000000"), (m.emissiveIntensity = mine && !only ? 0.9 : 0);
        }
      }
      view.table.updateMatrixWorld(true);
      const box = new T.Box3().setFromObject(only ? part.group : view.table), middle = box.getCenter(new T.Vector3()), size = box.getSize(new T.Vector3()).length();
      view.camera.position.set(middle.x, middle.y, middle.z + Math.max(3, size * 1.75));
      view.camera.near = 0.5, view.camera.updateProjectionMatrix();
      view.pen.render(view.world, view.camera);
      pen.drawImage(view.canvas, left, 0, W, W);
    };
    try {
      shot(0, false), shot(W, true);
      return paper.toDataURL("image/jpeg", 0.86);
    } catch { return ""; } finally { // everything as it was, and drawn again before anybody can see a difference
      for (const [p, seen, at, way, big, skins] of keep) {
        p.group.visible = seen, p.group.position.copy(at), p.group.quaternion.copy(way), p.group.scale.setScalar(big);
        for (const [m, o, t, d, v, e, k] of skins) (m.opacity = o), (m.transparent = t), (m.depthWrite = d), (m.visible = v), e && m.emissive.copy(e), k !== undefined && (m.emissiveIntensity = k);
      }
      view.table.rotation.set(was.x, was.y, 0), (view.tilt.rotation.z = was.z), (uniforms.uDust.value = was.dust), (lineLook.opacity = was.wire);
      view.stand.visible = was.stand, view.camera.position.copy(was.at), (view.camera.aspect = was.aspect), (view.camera.near = 1), view.camera.updateProjectionMatrix();
      view.wide = 0; // the size of the canvas is set again
      cancelAnimationFrame(frame), draw(last + 1), go();
    }
  }
  /** Where a part belongs, in words. */
  function place(p) {
    const s = view.size / 2, at = p.home, side = Math.hypot(at.x, at.z) / s, up = at.y / s;
    return `${up > 0.45 ? "high up" : up < -0.45 ? "low down" : "half way up"}, ${side > 0.6 ? "far out at the edge" : side > 0.28 ? "between the middle and the edge" : "near the middle"} of it`;
  }
  /** What lies here and what he holds. With a picture when he asks about the part. */
  function about(asks) {
    if (!view || ui.box.hidden) return undefined;
    const part = chosen, said = { thing: thing.name || "a thing", count: parts.length, apart: apartTo > 0.4, own: /your own file/i.test(thing.credit || thing.about || ""), names: [...new Set(parts.map((p) => p.spec.name))].slice(0, 24) };
    if (part) {
      const long = Math.max(...part.spec.size) / view.size;
      said.part = { name: part.spec.name, about: part.spec.about || "", place: place(part), size: long > 0.75 ? "nearly as large as the whole" : long > 0.3 ? "a large part" : long > 0.1 ? "a middle-sized part" : "a small part" };
      if (asks) said.picture = picture(part);
    }
    return said;
  }

  /** Only this part, large and by itself; the rest is a shadow meanwhile. */
  function closely(on) {
    ui.only = on && chosen ? chosen : null;
    ui.close.setAttribute("aria-pressed", String(Boolean(ui.only)));
    go();
  }
  function turning(on = !ui.turns) {
    ui.turns = on;
    ui.turnkey.setAttribute("aria-pressed", String(on));
    ui.hint.textContent = on ? "Pull a part: it turns by itself, all the way round. Pull beside it: the whole thing turns" : HINT;
  }
  function aside(part) { // onto the tray, out of the phone
    part.out = true, part.turns = false;
    if (chosen === part) choose(null);
    tray();
    go();
  }
  function putBack(part) {
    part.out = false;
    part.away.set(0, 0, 0);
    part.bigTo = 1;
    part.spinTo.identity();
    part.group.visible = true;
    part.pos.copy(target(part)).add(new T.Vector3(view.size * 0.5, -view.size * 0.3, view.size * 0.3));
    tray();
    choose(part);
  }
  function add(spec) {
    const part = build(spec, true);
    part.away.set((Math.random() - 0.5) * 30, view.size * 0.12, view.size * (0.12 + apartTo * 0.5));
    part.pos.copy(part.away).add(new T.Vector3(view.size * 0.6, -view.size * 0.3, 0));
    parts.push(part);
    view.table.add(part.group);
    choose(part);
  }
  /** Every part by its name: pressed, it is chosen; its small wheel lets it turn. */
  function names() {
    const { h } = app, shown = parts.filter((p) => !p.out);
    if (ui.list.count !== shown.length + thing.name) {
      ui.list.count = shown.length + thing.name;
      ui.list.replaceChildren(h("b", null, "Parts", h("small", null, String(shown.length))), h(".all", null, ...shown.map((p) => (p.line = h(".one", null, h("button", { onclick: () => choose(chosen === p ? null : p), onpointerenter: () => ((over = p), go()), onpointerleave: () => over === p && ((over = null), go()) }, h("i", { style: `background:${p.spec.color || "#8fb4e8"}` }), p.spec.name), h("button.wheel", { "aria-label": `Turn ${p.spec.name}`, "data-tip": "Turns by itself", onclick: () => ((p.turns = !p.turns), choose(p)) }, "⟳"))))));
    }
    for (const p of shown) p.line?.classList.toggle("on", p === chosen), p.line?.lastChild.setAttribute("aria-pressed", String(Boolean(p.turns)));
  }
  // ── Names beside the parts, as on an exploded drawing ─────────────────
  /** The parts that get a name in the picture: one of each kind, the largest first, not more than fit. */
  function tagged() {
    const seen_ = new Set(), list = parts.filter((p) => !p.out && !seen_.has(p.spec.name) && seen_.add(p.spec.name));
    return list.sort((p, q) => Math.max(...q.spec.size) - Math.max(...p.spec.size)).slice(0, Math.min(16, Math.floor(((view.tall || 700) - 210) / 17)));
  }
  function drawTags(box) {
    const { h } = app, now_ = ui.only || look.solid < 0.02 && ui.kind === "solid" ? 0 : Math.max(0, Math.min(1, (apart - 0.28) / 0.25));
    ui.tags.style.opacity = ui.ties.style.opacity = now_;
    ui.tags.inert = now_ < 0.5;
    if (now_ < 0.02) return 0;
    const key = parts.filter((p) => !p.out).length + thing.name + Math.round((view.tall || 0) / 40);
    if (ui.tags.key !== key) {
      ui.tags.key = key;
      ui.tags.list = tagged();
      ui.tags.replaceChildren(...ui.tags.list.map((p) => (p.tag = h("button", { onclick: () => choose(chosen === p ? null : p), onpointerenter: () => ((over = p), go()), onpointerleave: () => over === p && ((over = null), go()) }, h("i", { style: `background:${p.spec.color || "#8fb4e8"}` }), p.spec.name))));
      ui.ties.replaceChildren(...ui.tags.list.map((p) => ((p.tie = document.createElementNS("http://www.w3.org/2000/svg", "path")), (p.tagY = undefined), p.tie)));
      ui.tags.list.forEach((p) => (p.tagW = p.tag.offsetWidth));
    }
    const list = ui.tags.list, right_ = chosen ? 312 : 26, left_ = ui.list.hidden || box.width <= 1100 ? 26 : 252;
    for (const p of list) { const at = p.group.getWorldPosition(new T.Vector3()).project(view.camera); (p.sx = ((at.x + 1) / 2) * box.width), (p.sy = ((1 - at.y) / 2) * box.height); }
    const xs = list.map((p) => p.sx), mid = [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)] ?? box.width / 2, low = Math.min(...xs), high = Math.max(...xs);
    let sides = [list.filter((p) => p.sx < mid), list.filter((p) => p.sx >= mid)], moving = 0;
    sides.forEach((side, s) => {
      side.sort((p, q) => p.sy - q.sy);
      const top = 104, bottom = box.height - 128, gap = Math.min(40, (bottom - top) / Math.max(1, side.length)), ys = side.map((p) => Math.max(top, Math.min(bottom, p.sy)));
      for (let i = 1; i < ys.length; i++) ys[i] = Math.max(ys[i], ys[i - 1] + gap);
      const over_ = (ys.at(-1) ?? 0) - bottom;
      if (over_ > 0) for (let i = ys.length - 1; i >= 0; i--) ys[i] = Math.min(ys[i], bottom - (ys.length - 1 - i) * gap);
      side.forEach((p, i) => {
        const x = s ? Math.min(box.width - right_ - p.tagW, high + 92) : Math.max(left_, low - 92 - p.tagW), before = p.tagY;
        p.tagY = before === undefined ? ys[i] : before + (ys[i] - before) * 0.2, p.tagX = p.tagX === undefined || before === undefined ? x : p.tagX + (x - p.tagX) * 0.2;
        moving += Math.abs(ys[i] - p.tagY) + Math.abs(x - p.tagX);
        const on = p === chosen || p === over, edge = s ? p.tagX - 6 : p.tagX + p.tagW + 6, knee = edge + (s ? -22 : 22);
        p.tag.style.transform = `translate(${p.tagX.toFixed(1)}px, ${(p.tagY - 16).toFixed(1)}px)`, p.tag.classList.toggle("on", on);
        p.tie.setAttribute("d", `M${p.sx.toFixed(1)} ${p.sy.toFixed(1)} L${knee.toFixed(1)} ${p.tagY.toFixed(1)} L${edge.toFixed(1)} ${p.tagY.toFixed(1)}`), p.tie.classList.toggle("on", on);
      });
    });
    return moving / 400;
  }
  function tray() {
    const { h } = app;
    const chip = (text, tip, onclick, kind = "") => h(`button.bit${kind}`, { onclick, "data-tip": tip }, text);
    const out = parts.filter((p) => p.out);
    ui.tray.replaceChildren(
      h("span", null, out.length ? "Laid aside" : "Drop a part here to take it out"), ...out.map((p) => chip(p.spec.name, "Put it back|Goes to its place again", () => putBack(p), ".out")),
      ...((list) => (list.length || chosen ? [h("i"), h("span", null, "Add"), ...list.map((s) => chip(`+ ${s.name}`, s.about, () => add(s))), chosen && chip(`+ Another ${chosen.spec.name.toLowerCase()}`, "Copy|One more of the part that you have chosen", () => add({ ...chosen.spec }))].filter(Boolean) : []))(spare()),
    );
  }

  // ── Mouse and hands ───────────────────────────────────────────────────
  // A pinched hand is the mouse here as everywhere else, so both do the same.
  const ray = () => view.ray;
  function under(event) {
    const box = view.canvas.getBoundingClientRect();
    ray().setFromCamera(new T.Vector2(((event.clientX - box.left) / box.width) * 2 - 1, 1 - ((event.clientY - box.top) / box.height) * 2), view.camera);
    const hits = ray().intersectObjects(parts.filter((p) => !p.out).map((p) => p.group), true).filter((one) => one.object.userData.part);
    const hit = hits.find((one) => !(one.object.userData.part.spec.glass < 1)) || hits[0]; // through glass one takes what lies behind it
    return hit && { part: hit.object.userData.part, point: hit.point };
  }
  function listen(canvas) {
    let from = null;
    const overTray = (event) => { const b = ui.tray.getBoundingClientRect(); return event.clientY > b.top - 24 && event.clientX > b.left && event.clientX < b.right; };
    canvas.addEventListener("pointerdown", (event) => {
      if (event.button === 1) return;
      const hit = under(event);
      from = { x: event.clientX, y: event.clientY, far: 0, spins: event.button === 2 || event.shiftKey || ui.turns || ui.only };
      canvas.setPointerCapture(event.pointerId);
      if (!hit) return void (from.turn = [turn.tx, turn.ty]);
      held = hit.part;
      const face = view.camera.getWorldDirection(new T.Vector3());
      from.plane = new T.Plane().setFromNormalAndCoplanarPoint(face, hit.point);
      from.grip = view.table.worldToLocal(hit.point.clone()).sub(held.pos);
      from.start = held.pos.clone();
      choose(held);
      go();
    });
    canvas.addEventListener("contextmenu", (event) => event.preventDefault());
    canvas.addEventListener("pointermove", (event) => {
      if (!from) {
        const hit = under(event)?.part || null;
        if (hit !== over) (over = hit), (canvas.style.cursor = hit ? "grab" : ""), go();
        return;
      }
      from.far = Math.max(from.far, Math.hypot(event.clientX - from.x, event.clientY - from.y));
      if (!held) {
        turn.ty = from.turn[1] + (event.clientX - from.x) * 0.0085;
        turn.tx = from.turn[0] + (event.clientY - from.y) * 0.0085; // all the way round, also over the top
        return go();
      }
      if (from.spins) {
        spin(held, (event.clientX - (from.lx ?? from.x)) * 0.011, (event.clientY - (from.ly ?? from.y)) * 0.011);
        from.lx = event.clientX, from.ly = event.clientY;
        return;
      }
      canvas.style.cursor = "grabbing";
      under(event);
      const at = ray().ray.intersectPlane(from.plane, new T.Vector3());
      if (at && from.far > 4) held.goal = view.table.worldToLocal(at).sub(from.grip);
      ui.tray.classList.toggle("near", overTray(event));
      go();
    });
    const drop = (event) => {
      const mine = held;
      const was = from;
      held = from = null;
      canvas.style.cursor = "";
      ui.tray.classList.remove("near");
      if (!mine || !was) return;
      const at = mine.goal;
      mine.goal = null;
      if (!at || event.type === "pointercancel") return go();
      if (overTray(event)) return aside(mine);
      if (mine.free) return mine.away.copy(at), go();
      mine.away.set(0, 0, 0);
      const home = target(mine);
      if (at.distanceTo(home) > view.size * 0.1) mine.away.copy(at).sub(home); // near its place it clicks in, elsewhere it stays
      else if (2 * Math.acos(Math.min(1, Math.abs(mine.spinTo.w))) < 0.6) mine.spinTo.identity(); // nearly the right way round: quite right
      go();
    };
    canvas.addEventListener("pointerup", drop);
    canvas.addEventListener("pointercancel", drop);
    canvas.addEventListener("dblclick", (event) => { const hit = under(event); hit ? larger(hit.part, hit.part.bigTo > 1.4 ? 1 / hit.part.bigTo : 2) : opened(apartTo > 0.5 ? 0 : 1); });
    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      const by = -Math.sign(event.deltaY), on = under(event)?.part || (event.ctrlKey && held);
      if (on) larger(on, Math.exp(by * 0.09)); // over a part: that part
      else if (event.ctrlKey) opened(apartTo + by * 0.07); // two hands pulled apart take the thing apart
      else (turn.to = Math.max(view.size * 0.7, Math.min(view.size * 4, turn.to * Math.exp(-by * 0.09)))), go();
    }, { passive: false });
  }

  // ── Drawing, only while something moves ───────────────────────────────
  const go = () => { still = 0; frame ||= requestAnimationFrame(draw); };
  function draw(now) {
    frame = 0;
    if (!view || ui.box.hidden || !lineLook) return; // nothing lies there yet
    const dt = Math.max(0.001, Math.min(0.04, (now - last) / 1000 || 0.016)); // a frame's own time may lie before the last one
    last = now;
    const ease = (k) => (calm ? 1 : 1 - Math.exp(-dt * k));
    const box = ui.box.getBoundingClientRect(), ratio = (view.fine ? 2 : Math.max(1, Math.min(devicePixelRatio || 1, 1.5)) * view.quality);
    let moving = Math.abs(turn.tz - turn.z) + Math.abs(apartTo - apart) + Math.abs(turn.tx - turn.x) + Math.abs(turn.ty - turn.y) + Math.abs(turn.to - turn.far) / 200;
    apart += (apartTo - apart) * ease(5.5);
    turn.x += (turn.tx - turn.x) * ease(12);
    turn.y += (turn.ty - turn.y) * ease(12);
    turn.z += (turn.tz - turn.z) * ease(12);
    view.tilt.rotation.z = turn.z;
    turn.far += (turn.to - turn.far) * ease(9);
    view.table.rotation.set(turn.x, turn.y, 0);
    view.stand.rotation.x = turn.x; // the plate leans with it, but keeps its own turning
    view.plate.rotation.z += dt * (calm ? 0 : 0.12);
    const coming = now < (look.until || 0);
    look.form += ((coming ? Math.min(1, 1 - (look.until - now) / 1500) : look.formTo) - look.form) * (coming ? 1 : ease(6));
    look.solid += ((coming ? 0 : look.to) - look.solid) * ease(coming ? 30 : 3.4);
    look.wire += ((coming ? 0.05 : look.wireTo) - look.wire) * ease(4);
    look.dust += ((coming ? 0.95 : look.dustTo) - look.dust) * ease(coming ? 30 : 2.6);
    moving += (coming ? 1 : 0) + Math.abs(look.to - look.solid) + Math.abs(look.dustTo - look.dust) + (look.dust > 0.05 && !calm ? 0.01 : 0);
    uniforms.uForm.value = look.form, uniforms.uDust.value = look.dust, uniforms.uTime.value = now / 1000, uniforms.uSize.value = (ui.kind === "dust" ? 2.7 : 2.1) * ratio;
    lineLook.opacity = look.wire;
    parts.forEach((p) => p.group.userData.skins.forEach((m) => { const o = m.userData.full * look.solid * p.ghost; m.opacity = o; m.transparent = m.userData.sign || o < 0.995; m.depthWrite = !m.userData.sign && look.solid > 0.5 && p.ghost > 0.5; m.visible = o > 0.01; }));
    if (view.wide !== box.width || view.tall !== box.height || view.ratio !== ratio) {
      Object.assign(view, { wide: box.width, tall: box.height, ratio });
      view.pen.setPixelRatio(ratio);
      view.pen.setSize(box.width, box.height, false);
      view.camera.aspect = box.width / box.height;
      view.camera.updateProjectionMatrix();
    }
    { const free = room_(), d = (away(apart) * turn.far) / (view.size * 2.3), tan = Math.tan((view.camera.fov * Math.PI) / 360), k = ease(5);
      view.eye ||= new T.Vector3(0, 0, d);
      const to = [-free.x * d * tan * view.camera.aspect, -free.y * d * tan, d];
      moving += Math.abs(to[0] - view.eye.x) / 60 + Math.abs(to[1] - view.eye.y) / 60 + Math.abs(d - view.eye.z) / 200;
      view.eye.set(view.eye.x + (to[0] - view.eye.x) * k, view.eye.y + (to[1] - view.eye.y) * k, view.eye.z + (d - view.eye.z) * k);
      view.camera.position.copy(view.eye); }
    parts.forEach((p) => {
      const to = p.goal && p === held ? p.goal : target(p), k = p === held ? 620 : 120, d = p === held ? 46 : 19;
      if (p.out) { p.bigTo = 0.01; if (p.big < 0.03) p.group.visible = false; }
      if (calm) p.pos.copy(to), p.speed.set(0, 0, 0);
      else for (let n = 0; n < 2; n++) p.speed.addScaledVector(to.clone().sub(p.pos).multiplyScalar(k).addScaledVector(p.speed, -d), dt / 2), p.pos.addScaledVector(p.speed, dt / 2);
      p.big += (p.bigTo - p.big) * ease(10);
      p.group.position.copy(p.pos);
      p.group.scale.setScalar(Math.max(0.001, p.big));
      const off = p.group.quaternion.angleTo(p.spinTo);
      calm ? p.group.quaternion.copy(p.spinTo) : p.group.quaternion.slerp(p.spinTo, ease(14));
      if (p.turns && !calm) (spinBy(p, 0, dt * 0.9)), (moving += 1); // one that he lets turn by itself
      const ghost = ui.only && ui.only !== p ? 0.07 : 1;
      p.ghost += (ghost - p.ghost) * ease(7), (moving += off + Math.abs(ghost - p.ghost));
      const glow = p === held ? 0.3 : p === chosen ? 0.2 : p === over ? 0.12 : 0;
      p.lift += (glow - p.lift) * ease(12);
      p.group.traverse((m) => m.material?.emissive && (m.material.emissive.set("#3aa8ff"), (m.material.emissiveIntensity = p.lift)));
      if (p.group.userData.spins && !calm) (p.group.userData.spins.rotation.z += dt * 9), (moving += p.group.visible ? 1 : 0);
      moving += p.speed.length() / 200 + Math.abs(p.bigTo - p.big) + Math.abs(glow - p.lift);
    });
    view.pen.render(view.world, view.camera);
    moving += drawTags(box);
    if (chosen) { // the line from the part to its name
      const at = chosen.group.getWorldPosition(new T.Vector3()).project(view.camera), x = ((at.x + 1) / 2) * box.width, y = ((1 - at.y) / 2) * box.height, card = ui.card.getBoundingClientRect();
      ui.line.setAttribute("d", `M${x} ${y} L${card.left - box.left - 26} ${card.top - box.top + 26} L${card.left - box.left - 6} ${card.top - box.top + 26}`);
      ui.spot.setAttribute("cx", x), ui.spot.setAttribute("cy", y);
    }
    ui.spot.style.opacity = chosen ? 1 : 0, ui.line.style.opacity = chosen && !(Number(ui.tags.style.opacity) > 0.5 && chosen.tag?.isConnected) ? 1 : 0; // its own name is lit already
    if (held) { const at = held.group.getWorldPosition(new T.Vector3()).project(view.camera); ui.grip.style.transform = `translate(${((at.x + 1) / 2) * box.width}px, ${((1 - at.y) / 2) * box.height}px)`; }
    ui.grip.classList.toggle("on", Boolean(held));
    view.count++;
    if (now - view.since > 1200) { // drawn more coarsely when the laptop cannot keep up
      const fps = (view.count * 1000) / (now - view.since);
      window.jinn.bench.fps = Math.round(fps);
      if (view.count > 30 && fps < 34 && view.quality > 0.8) view.quality -= 0.1;
      else if (fps > 55 && view.quality < 1.25) view.quality += 0.125; // room to spare: finer edges
      view.count = 0, view.since = now;
    }
    still = moving > 0.003 || held ? 0 : still + 1;
    // At rest it is drawn once more with four times the points: then every edge is smooth and every small part sharp.
    if (view.fine) return void ((view.fine = false), (view.count = 0), (view.since = now));
    if (still === 14) view.fine = true;
    if (still < 15) frame = requestAnimationFrame(draw);
    else view.count = 0, view.since = now;
  }

  function begin() {
    const { h, round } = app;
    ui.box = h("section", { "aria-label": "Workbench" });
    ui.box.id = "bench";
    const canvas = h("canvas", { "aria-label": "A thing that can be taken apart" });
    ui.lines = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    ui.lines.innerHTML = '<g class="ties"></g><path fill="none" stroke="#7cd8ff" stroke-width="1.6"/><circle r="4" fill="#fff" stroke="#7cd8ff" stroke-width="3"/><g class="grip"><circle r="30" fill="none" stroke="#7cd8ff" stroke-width="2.4"/><circle r="38" fill="none" stroke="#f6e7c8" stroke-width="3" stroke-dasharray="9 7"/></g>';
    [ui.ties, ui.line, ui.spot, ui.grip] = ui.lines.children; // the ring of light round his hand while it holds something
    ui.name = h("b"), ui.about = h("small");
    ui.range = h("input", { type: "range", min: "0", max: "100", value: "0", "aria-label": "How far apart" });
    ui.range.oninput = () => opened(ui.range.value / 100);
    ui.open = h("button.btn.pri.sm", { onclick: () => opened(apartTo > 0.5 ? 0 : 1) }, "Take apart");
    ui.title = h("h3"), ui.text = h("p"), ui.large = h("span.num", null, "100%");
    ui.card = h("aside.surface", { "aria-live": "polite" }, ui.title, ui.text, h(".tools", null,
      h("button.rnd", { "data-tip": "Smaller|Or turn the wheel over the part", onclick: () => larger(chosen, 1 / 1.25) }, "−"), ui.large, h("button.rnd", { "data-tip": "Larger|Three fingers up do the same", onclick: () => larger(chosen, 1.25) }, "+"),
      h("button.btn.sec.sm", { onclick: () => aside(chosen) }, "Take out"), h(".turner", { role: "group", "aria-label": "Turn this part" }, h("span", null, "Turn it"),
        ...[["↶", "To the left", 0, -1], ["↷", "To the right", 0, 1], ["⤒", "Over the top", -1, 0], ["⤓", "Downwards", 1, 0], ["⟳", "Like a wheel", 0, 0, -1]].map(([sign, tip, x, y, z = 0]) => h("button.rnd", { "data-tip": tip, "aria-label": tip, onclick: () => spinBy(chosen, x * 0.3927, y * 0.3927, z * 0.3927) }, sign)),
        (ui.selfturn = h("button.btn.sec.sm", { "aria-pressed": "false", "data-tip": "By itself|This part turns slowly all the way round until you press again", onclick: () => ((chosen.turns = !chosen.turns), choose(chosen)) }, "Keep turning")), h("button.btn.sec.sm", { "data-tip": "As it was", onclick: () => ((chosen.turns = false), chosen.spinTo.identity(), choose(chosen), go()) }, "Upright")),
      (ui.close = h("button.btn.sec.sm", { "aria-pressed": "false", "data-tip": "Only this one|Turn it all the way round", onclick: () => closely(!ui.only) }, "Look closely")), round("close", "Let go of it", () => choose(null))));
    ui.tray = h(".tray"), ui.tags = h(".tags", { "aria-label": "Names of the parts" });
    if (app.ask) ui.text.after(h("button.btn.pri.sm.asks", { onclick: () => app.ask("What is this part, and what does it do?") }, "Tell me about it"));
    ui.ways = h(".seg", { role: "radiogroup", "aria-label": "How it is shown" }, ...[["solid", "As it is"], ["lines", "Lines"], ["dust", "Particles"]].map(([kind, word]) => h("button", { role: "radio", "data-kind": kind, onclick: () => seen(kind) }, word)));
    ui.top = h("header", null, h("div", null, ui.name, ui.about), h("label", null, h("span", null, "Together"), ui.range, h("span", null, "Apart")), ui.open, ui.ways, (ui.turnkey = h("button.btn.sec.sm", { "aria-pressed": "false", "data-tip": "Turn parts|Then pulling a part turns it. The right mouse button does the same", onclick: () => turning() }, "Turn parts")), h("button.btn.sec.sm", { onclick: () => lay(thing) }, "Start again"));
    ui.hint = h("p.hint", null, HINT);
    ui.list = h("nav.parts", { "aria-label": "Parts" });
    ui.other = h("button.btn.sec.sm", { "data-tip": "Another model|The next best one of the same thing", onclick: another }, "Another model");
    ui.top.append(ui.other, h("button.btn.sec.sm", { "data-tip": "From a picture|A photo or drawing of one thing becomes something to take apart", onclick: () => app.picture?.() }, "From a picture"));
    ui.box.append(canvas, ui.lines, ui.tags, ui.top, ui.list, ui.card, ui.hint, ui.tray);
    document.body.insertBefore(ui.box, document.getElementById("bar"));
    const pen = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
    pen.toneMapping = T.ACESFilmicToneMapping;
    pen.toneMappingExposure = 1.15;
    const world = new T.Scene(), table = new T.Group(), stand = new T.Group(), plate = plateUnder(), ground = floor();
    stand.add(ground, plate);
    const soft = new T.PMREMGenerator(pen);
    world.environment = soft.fromScene(new T.RoomEnvironment(), 0.04).texture;
    world.environmentIntensity = 1.35;
    const lamp = new T.DirectionalLight("#cfe4ff", 1.6);
    lamp.position.set(60, 120, 160);
    // Two lights from behind, one cool and one warm: every edge stands out against the dark.
    const cool = new T.DirectionalLight("#4fa8ff", 2.6), warm = new T.DirectionalLight("#ffc58a", 1.7);
    cool.position.set(-190, 60, -140), warm.position.set(200, -20, -110);
    const tilt = new T.Group(); // both hands twist it like a steering wheel, whichever way it is turned
    tilt.add(stand, table);
    world.add(lamp, cool, warm, tilt);
    view = { canvas, pen, world, tilt, table, stand, plate, ground, camera: new T.PerspectiveCamera(34, 1, 1, 4000), ray: new T.Raycaster(), size: 150, quality: 1, count: 0, since: 0 };
    canvas.addEventListener("webglcontextlost", (event) => event.preventDefault());
    listen(canvas);
    addEventListener("resize", go);
    new ResizeObserver(go).observe(ui.box);
  }

  window.jinn.bench = {
    fps: 0,
    hear, lay, two, level, about,
    spread: (by) => opened(by > 0 ? 1 : 0), // both hands thrown apart, or pushed together
    open(tools, what) {
      app = tools;
      if (!view) begin(), lay(what || PHONE);
      else if (what) lay(what);
      ui.box.hidden = false;
      room.rest(true); // the Orb sleeps meanwhile: two such pictures at once are too much for this laptop
      setTimeout(() => opened(0.72), calm ? 0 : 2300);
      go();
    },
    close() {
      if (!ui.box) return;
      ui.box.hidden = true;
      cancelAnimationFrame(frame);
      frame = 0;
      room.rest(false);
    },
    /** For the open palm: turns what lies there. */
    turn(dx, dy) {
      turn.ty += dx * 0.01;
      turn.tx += dy * 0.01;
      go();
    },
    parts: () => parts.map((p) => ({ name: p.spec.name, out: p.out, big: +p.bigTo.toFixed(2), moved: p.away.length() > 0.5, free: p.free })),
    where(name) { // for the tests: where a part is on the screen
      const p = parts.find((one) => one.spec.name === name), at = p.group.getWorldPosition(new T.Vector3()).project(view.camera), b = ui.box.getBoundingClientRect();
      return [b.left + ((at.x + 1) / 2) * b.width, b.top + ((1 - at.y) / 2) * b.height];
    },
  };
})();
