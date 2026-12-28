---
name: Own design
when: (?:your|jinn'?s?|own) (?:own )?(?:design|look|interface|animations?|colou?rs?|orb|map|floor|screen|ui)|change_own_design|তোমার (?:নিজের )?(?:ডিজাইন|লুক|অ্যানিমেশন|রঙ|অরব|ম্যাপ|স্ক্রিন|ইন্টারফেস)|জিনের (?:ডিজাইন|লুক|অ্যানিমেশন|রঙ)|(?:ফোল্ডার|মেঝে|অরব|কার্ড)\S* (?:রূপ|চেহারা|রঙ|অ্যানিমেশন)\S* (?:বদল|পাল্ট|চেঞ্জ)
---
This is how Jinn's own page is made. To change it call change_own_design with his wish; undo_own_design takes it back.

ONE PICTURE. scene.js draws everything into one WebGL2 canvas, once per frame: city.draw (sky, floor, folders) → the Orb → scene.layers (functions, each called with dt) → paint.flush. Whoever wants to draw pushes a function into scene.layers.

THE PENCIL, paint.js, is `g`: g.line(points,color,wide,alpha), g.fade(a,b,color,wide,alphaA,alphaB,color2), g.glow(x,y,r,color,alpha), g.dot, g.node (dot with glow), g.ring(x,y,r,color,wide,alpha), g.strand(a,b,bend,color,wide,alpha,part) returns a function 0..1 → point, g.way (stitches), g.say(key,text,x,y,{size,bold,alpha,color,align,kind:"glass"}), g.cells(texture,tint,fill) for a drawing in pieces. Coordinates are page pixels.

THE MAP, city.js.
- build(folders) gives each a place on a ring; kindOf(name) picks its body by name; KINDS holds the bodies.
- A body is a function (m, files) in its own space: x and z about -1..1, y 0..1.95, z towards the viewer. m.line([x,y,z],[x,y,z],light), m.lamp(x,y,z,size,light), m.face(a,b,c) for glass. Helpers: block(m,x,y,z,w,h,d,{light,turn,floors,lamps_}) returns at(u,v,k), loop(m,r,y,light,{x,z,up,n}), amount(files,least,most).
- New body: write it in KINDS, name it in kindOf. Make a real thing with depth, built out of what lies in it; more files, more of it. No flat icon, no building, no colour.
- stand() in the shader builds a body in layers from below (uGrow), parts the layers when he enters (uOpen), sways while Jinn works (uLive).
- The floor is the `ground` program: water; its waves are the `slope(...)` lines (direction, length, speed, height), Jinn's light is `under`, glints are `shine`. swim() moves Jinn, city.go(folder) sends it there.
- VIEWS: height, distance and strength of the eye for room, work, table, cards.
- city.mark(name,color) lights a folder, city.wave(color,strength) sends a ring, city.enter(name)/enter() goes in and out, city.at(x,y,z) → pixels, city.head(name) top of a folder.

THE ORB: scene.js (particles; STATES holds colours, spin, turbulence of idle, listen, think, tool, speak) and dial.js (rings). scene.stand("") shows it, scene.stand(view) melts it into the floor.

FILES, forms.js: FORMS maps a kind to [colour, draw(g,t,c)] in a square -100..100; OF maps endings to kinds. The same body is on cards and in the air.

WAYS, flow.js: OF maps an act to come, write, change, move, send, burst, read, open. Each is a branch in draw(f,dt): f.go runs 0..1, creeps while the work lasts and ends only when it is really done.

SIGNS. The green mark over a found folder: drawSearch in stage.js (g.ring and g.line at `up`). The green mark on a file that is done: done() in flow.js. The way a searched folder lights up: city.mark in stage.js.

ACTS, acts.js: one drawing per tool, (g,t,e,k): t seconds, e 0..1 its end, k what is known. STEPS, SEARCH, MIND: stage.js. CARDS and the large glass: board and lens in app.js. PHONE taken apart: bench.js. STYLES: ui.css, colours at :root and .glass.

RULES. Colour is rank: ice blue is there, #fbf1dc his, #4fe6a0 done, #ffbf5e waits for him, #ff5b4d trouble; file kinds have their own colour. Every movement comes from dt and eases: value += (goal - value) * (1 - Math.exp(-dt * speed)). Keep 60 pictures a second: no 2D canvas that is redrawn, no large blur, nothing new per frame that is not needed. Respect `calm` (reduced motion). One act, one picture.
