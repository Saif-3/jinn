/* Draws the usual signs of buttons as small pictures of 32 by 32 points for src/jinn/icons.py. All of them are drawn here by hand
   from their general form (a microphone, a bell, a cross); nothing is taken from an icon library.
   node scripts/make_icons.js > src/jinn/icons.json   (needs playwright) */
const { chromium } = require("playwright");
// "f:" filled, otherwise a line two points wide on a field of 24 by 24. Several forms of one sign stand in one list.
const SIGNS = {
  microphone: ["M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3ZM5.5 11.500a6.500 6.500 0 0 0 13 0M12 18v3", "M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3ZM5.5 11.500a6.500 6.500 0 0 0 13 0M12 18v3M8.500 21h7", "f:M12 2.500a3.300 3.300 0 0 0-3.300 3.300v5.400a3.300 3.300 0 0 0 6.600 0V5.800A3.300 3.300 0 0 0 12 2.500Z|M5.5 11.200a6.500 6.500 0 0 0 13 0M12 17.700v3.500"],
  voice: ["M4 10v4M8 6.500v11M12 4v16M16 7.500v9M20 10v4", "M3 10v4M7.500 6v12M12 9v6M16.500 4v16M21 10v4", "M2.500 10.500v3M6 7v10M9.500 9.500v5M13 4v16M16.500 8v8M20 10.500v3", "M4 9.500v5M8 6v12M12 8.500v7M16 3.500v17M20 9.500v5", "M2 10v3M6 6v11M10 3v18M14 8v7M18 5v13M22 10v3", "M6 10v4M9 4v16M12 8v8M15 6v12M18 10v4"],
  send: ["M12 20V4.500M5.500 11 12 4.500l6.500 6.500", "M21 3 10.500 13.500M21 3l-6.500 18-4-7.500L3 9.500Z", "f:M3 20.500 21.500 12 3 3.500v6.500L15.500 12 3 14Z", "M4 12h15.500M13 5.500 19.500 12 13 18.500", "f:M3.500 4 21 12 3.500 20l3-8Z"],
  plus: ["M12 5v14M5 12h14", "M12 7.500v9M7.500 12h9M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z"],
  close: ["M6 6l12 12M18 6 6 18", "M8.500 8.500l7 7M15.500 8.500l-7 7M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z"],
  search: ["M10.500 17.500a7 7 0 1 0 0-14 7 7 0 0 0 0 14ZM15.500 15.500 21 21"],
  menu: ["M4 6.500h16M4 12h16M4 17.500h16", "f:M4 5h16v2.300H4ZM4 10.900h16v2.300H4ZM4 16.700h16V19H4Z"],
  more: ["f:M4.800 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4ZM12 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4ZM19.200 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z", "f:M12 2.800a2 2 0 1 0 0 4 2 2 0 0 0 0-4ZM12 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4ZM12 17.200a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z"],
  gear: ["M12 15.200a3.200 3.200 0 1 0 0-6.400 3.200 3.200 0 0 0 0 6.400ZM10 3h4l.6 2.700 1.700 1 2.600-.8 2 3.400-2 1.900v1.900l2 1.900-2 3.400-2.600-.8-1.700 1L14 21h-4l-.6-2.700-1.700-1-2.600.8-2-3.400 2-1.900v-1.900L3.100 9l2-3.400 2.600.8 1.700-1Z"],
  sliders: ["M4 7h9M17.500 7H20M4 17h3M11.500 17H20M15.200 4.800v4.400M9.300 14.800v4.400"],
  bell: ["M6 16.500V11a6 6 0 0 1 12 0v5.500l1.500 1.500h-15ZM10 21h4"],
  camera: ["M3 7.500h4l2-3h6l2 3h4V19H3ZM12 16.500a3.800 3.800 0 1 0 0-7.600 3.800 3.800 0 0 0 0 7.600Z"],
  video: ["M3 6.500h12v11H3ZM15 10.500l6-3.500v10l-6-3.500Z", "M2.500 5.500h13v13h-13ZM18.500 10.500l3.500-3v9l-3.500-3", "f:M3 6h13v12H3ZM17 10.500l4.500-3.500v10L17 13.500Z"],
  picture: ["M4 4.500h16v15H4ZM4 16l5-5 4.500 4.500 2.500-2.500 4 4M15.500 8.500h.01"],
  phone: ["M7.500 3 4 4.500C3.300 13 11 20.700 19.500 20l1.500-3.500-5-2.500-2 2a12 12 0 0 1-6-6l2-2ZM6.500 3.500", "M6 3.500h3.500l1.500 5-2.200 1.600a11.500 11.500 0 0 0 5 5l1.700-2.100 5 1.500V18a2.500 2.500 0 0 1-2.700 2.500C10.500 20 4 13.500 3.500 6.200A2.500 2.500 0 0 1 6 3.500Z"],
  clip: ["M20 11.500 12 19.500a5 5 0 0 1-7-7l8.500-8.500a3.300 3.300 0 0 1 4.700 4.700L9.700 17.200a1.700 1.700 0 0 1-2.400-2.400l7.700-7.700"],
  smile: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM8 14.500a5 5 0 0 0 8 0M9 9.500h.01M15 9.500h.01"],
  home: ["M4 11 12 4l8 7v9h-5.500v-6h-5v6H4Z", "M2.500 12.500 12 4l9.500 8.500M5.500 10.500V20h13v-9.500M9.500 20v-6h5v6"],
  back: ["M14.500 5 8 12l6.500 7", "M20 12H5M11 5.500 4.500 12l6.500 6.500"],
  forward: ["M9.500 5 16 12l-6.500 7"],
  reload: ["M19.500 12A7.500 7.500 0 1 1 17 6.500M20 3.500v5h-5", "M20 11a8 8 0 0 0-14.500-3.500M4 13a8 8 0 0 0 14.500 3.500M5 3.500v4.500h4.500M19 20.500V16h-4.500"],
  play: ["f:M7 4.500v15l12.500-7.500Z", "M7 4.500v15l12.500-7.500Z"], pause: ["f:M6.500 4.500h3.800v15H6.500ZM13.700 4.500h3.800v15h-3.800Z", "M8.500 5v14M15.500 5v14"], stop: ["f:M6 6h12v12H6Z"],
  speaker: ["M4 9.500v5h4l5 4v-13l-5 4ZM16.500 9a4.300 4.300 0 0 1 0 6M19 6a8.500 8.500 0 0 1 0 12"],
  heart: ["M12 20S3.500 15 3.500 9A4.400 4.400 0 0 1 12 7a4.400 4.400 0 0 1 8.500 2C20.500 15 12 20 12 20Z"],
  star: ["M12 3l2.800 5.800 6.200.9-4.500 4.400 1.100 6.300L12 17.300l-5.600 3.100 1.100-6.300L3 9.700l6.200-.9Z"],
  like: ["M7 10.500V20H3.500v-9.500ZM7 10.500l4.500-7c1.700 0 2.500 1.200 2.200 2.800L13.200 9.500h5.300c1.500 0 2.400 1.300 2 2.700l-1.800 6c-.3 1.100-1.200 1.800-2.300 1.800H7"],
  dislike: ["M7 13.500V4H3.500v9.500ZM7 13.500l4.500 7c1.700 0 2.500-1.200 2.200-2.800l-.5-3.200h5.300c1.500 0 2.400-1.300 2-2.700l-1.800-6C18.400 4.700 17.500 4 16.400 4H7"],
  download: ["M12 4v11M7 10.500l5 5 5-5M4.500 20h15", "M12 3v12M7 10.500l5 5 5-5M3.500 15v5.500h17V15"], upload: ["M12 15.500V4.500M7 9.500l5-5 5 5M4.500 20h15", "M12 15V3M7 8l5-5 5 5M3.500 15v5.500h17V15"],
  share: ["M6 14.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5ZM18 7.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5ZM18 21.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5ZM8.300 10.800l7.400-4.400M8.300 13.200l7.400 4.400"],
  trash: ["M4.500 6.500h15M9.500 6.500V4h5v2.500M6.500 6.500l1 14h9l1-14M10 10.500v6M14 10.500v6"],
  copy: ["M9 9h11v11.500H9ZM15 9V4H4v11.500h5", "M8.500 8.500V4H20v11.500h-4.500M4 8.500h11.500V20H4Z", "f:M8 7h12v14H8ZM4 3h12v1.900H5.900V17H4Z"], pencil: ["M4 20l1.200-4.800L16 4.500l3.500 3.500L8.800 18.800ZM13.500 7l3.500 3.500"],
  compose: ["M11 5H4.500v14.500H19V13M9.500 14.500l.8-3L18 3.800l2.200 2.200-7.700 7.700Z"],
  person: ["M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4.500 20.500a7.500 7.500 0 0 1 15 0", "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM5 21v-2a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v2", "M12 15a6 6 0 1 0 0-12 6 6 0 0 0 0 12ZM3 20.500a10.500 10.500 0 0 1 18 0", "f:M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 20c0-3.500 4-5.500 8-5.500s8 2 8 5.500Z"], bookmark: ["M6.500 4h11v16.500L12 16.500l-5.500 4Z"],
  check: ["M4.500 12.500 10 18 19.500 6.500"], "chevron down": ["M5 9l7 7 7-7"], "chevron up": ["M5 15.500l7-7 7 7"], "full screen": ["M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5"], "side panel": ["M3.500 5h17v14h-17ZM9.500 5v14"],
};
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 32, height: 32 } });
  const out = await p.evaluate((SIGNS) => {
    const c = document.createElement("canvas"), pen = c.getContext("2d", { willReadFrequently: true }), all = {};
    for (const [name, forms] of Object.entries(SIGNS)) all[name] = forms.map((form) => {
      c.width = c.height = 192, pen.setTransform(8, 0, 0, 8, 0, 0), pen.lineCap = pen.lineJoin = "round", pen.lineWidth = 1.5;
      const [first, line] = form.startsWith("f:") ? [form.slice(2).split("|")[0], form.split("|")[1]] : ["", form];
      if (first) pen.fill(new Path2D(first)); if (line) pen.stroke(new Path2D(line));
      const big = pen.getImageData(0, 0, 192, 192).data; let x0 = 192, y0 = 192, x1 = 0, y1 = 0;
      for (let y = 0; y < 192; y++) for (let x = 0; x < 192; x++) if (big[(y * 192 + x) * 4 + 3] > 90) (x0 = Math.min(x0, x)), (x1 = Math.max(x1, x)), (y0 = Math.min(y0, y)), (y1 = Math.max(y1, y));
      const w = x1 - x0 + 1, h = y1 - y0 + 1, k = 32 / Math.max(w, h), d = document.createElement("canvas"), q = d.getContext("2d"); d.width = d.height = 32, q.imageSmoothingQuality = "high";
      q.drawImage(c, x0, y0, w, h, (32 - w * k) / 2, (32 - h * k) / 2, w * k, h * k);
      const small = q.getImageData(0, 0, 32, 32).data; let hex = "";
      for (let i = 0; i < 1024; i += 4) hex += [0, 1, 2, 3].reduce((v, j) => v * 2 + (small[(i + j) * 4 + 3] > 100 ? 1 : 0), 0).toString(16);
      return hex;
    });
    return all;
  }, SIGNS);
  console.log(JSON.stringify(out)), await b.close();
})();
